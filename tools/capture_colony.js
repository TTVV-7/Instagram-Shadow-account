// Records Mars Tycoon footage (World Drive's Mars colony: colony-view.js's overhead city-builder
// view, mars-colony.js's quarry) for a Reel, frame by frame through the dev capture hook
// (worldDriveCapture.start/step), in the browser-only test colony (?coins=, colony.js's testing).
//
// Needs World Drive's dev server (Neptune-digital-twin with the capture hook):
//   npx vite --config vite.drive.config.js --port 5199 --strictPort
// Usage: node tools/capture_colony.js <outDir> <phase>
//   phase "early": a young colony. Quarry smash (chase), quarry smash (low side), the haul driven
//     home, the overhead view turning, a building placed from the bottom bar.
//   phase "grown": a big colony late in the game (pink terraformed sky), the overhead view pulling back.
// RIDE=monster-truck (default). SIZE=540x960 at DPR 2 (1080x1920 frames).
// Writes <outDir>/clip-<n>/%05d.jpg (30 fps) and <outDir>/montage.json.

const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, phase = 'early' ] = process.argv.slice( 2 );
const FPS = 30;
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
const RIDE = process.env.RIDE || 'monster-truck';
const ONLY = process.env.ONLY ? process.env.ONLY.split( ',' ) : null;
const HIDE = `body * { visibility: hidden !important; } canvas { visibility: visible !important; }`;
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );

// A young colony: the lander, two solar arrays, an ice drill and a smelter, money to build more.
const now = Date.now();
const EARLY = {
	at: now, trip: now - 3600000, spent: 400, rocks: {}, filled: [],
	stock: { cash: 900, steel: 260, ore: 40, water: 60 },
	places: [ { k: 'solar', x: 3, y: 3 }, { k: 'solar', x: 3, y: 4 }, { k: 'drill', x: 1, y: 7 }, { k: 'smelter', x: 6, y: 4 } ],
};

// A grown colony: every cell built (shots-colony-late.mjs's Capital of Mars, Neptune scripts).
function grown() {

	const ICE = [ [ 1, 7 ], [ 2, 7 ], [ 1, 8 ], [ 2, 8 ], [ 7, 1 ], [ 8, 1 ], [ 8, 2 ], [ - 1, - 1 ], [ - 1, 0 ], [ 10, 8 ], [ 10, 9 ], [ - 2, - 2 ], [ 11, 9 ], [ - 2, 11 ], [ - 3, 11 ], [ 12, - 3 ], [ 11, - 3 ] ];
	const ice = new Set( ICE.map( ( [ x, y ] ) => `${ x },${ y }` ) );
	const onHQ = ( x, y ) => x >= 4 && x <= 5 && y >= 4 && y <= 5;
	const plan = [ 'reactor', 'solar', 'solar', 'habitat', 'habitat', 'greenhouse', 'electrolyser', 'smelter', 'silo', 'lab', 'methane', 'hauler', 'digger', 'depot', 'habitat', 'solar' ];
	const places = [];
	let k = 0;
	for ( let y = 12; y >= - 3; y -- ) for ( let x = - 3; x <= 12; x ++ ) {

		if ( onHQ( x, y ) || ( x + y ) % 5 === 0 ) continue;
		if ( ice.has( `${ x },${ y }` ) ) places.push( { k: 'drill', x, y } );
		else if ( x === 6 && y === 7 ) places.push( { k: 'spaceport', x, y } );
		else if ( ( x === 2 && y === 2 ) || ( x === 8 && y === 10 ) ) places.push( { k: 'terraformer', x, y } );
		else places.push( { k: plan[ k ++ % plan.length ], x, y } );

	}

	return {
		at: now, trip: now - 3600000, spent: 91000, rocks: {}, people: 140, filled: [], orders: 40,
		stock: { cash: 48200, steel: 3900, ore: 2100, water: 3300, oxygen: 1800, food: 1500, fuel: 760, metals: 420, science: 340, terra: 860 },
		places, techs: [ 'drills', 'truck', 'shields', 'sabatier', 'hydroponics', 'furnaces', 'robots', 'stacked', 'breeders', 'rovers', 'atmosphere' ], land: 3,
		outposts: { polar: { mk: 2, stock: { water: 1240 } }, canyon: { mk: 1, stock: { ore: 640, metals: 55 } } },
		cargo: [], exported: 500, terraformed: 12000,
	};

}

( async () => {

	fs.mkdirSync( outDir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	const [ w, h ] = ( process.env.SIZE || '540x960' ).split( 'x' ).map( Number );
	const context = await browser.newContext( { viewport: { width: w, height: h }, deviceScaleFactor: 2 } );
	const colony = phase === 'grown' ? grown() : EARLY;
	await context.addInitScript( ( { colony, ride, terra, haul } ) => {

		localStorage.setItem( 'world-drive.vehicle', ride );
		localStorage.setItem( 'world-drive.pads', 'off' );
		localStorage.setItem( 'world-drive.mars-weather', 'off' );
		localStorage.setItem( 'world-drive.colony-test', JSON.stringify( colony ) );
		localStorage.setItem( 'world-drive.colony-test-terra', String( terra ) );
		if ( haul ) localStorage.setItem( 'world-drive.colony-haul', JSON.stringify( haul ) );

	}, { haul: phase === 'haul' ? [ 'r3', 'r7', 'r12', 'r20', 'r25' ] : null, colony, ride: RIDE, terra: phase === 'grown' ? Number( process.env.TERRA ?? 150000 ) : 0 } );
	const page = await context.newPage();
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.route( /^https?:\/\/(?!127\.0\.0\.1|localhost)/, r => r.abort() );
	await page.route( '**/api/**', r => r.fulfill( { status: 204, body: '' } ) );
	await page.goto( BASE + '?coins=8000&pro=1&feats=all' );
	await page.waitForFunction( () => window.drive?.mode === 'globe', null, { timeout: 120000 } );
	// The orrery's Worlds button, then Mars.
	await page.evaluate( () => document.querySelector( '#notice' )?.remove() );
	await page.locator( '#globe-ui .worlds-open' ).click( { force: true } );
	await page.locator( '#orrery[open] .orrery-worlds [role=radio]' ).first().waitFor( { timeout: 60000 } );
	await page.locator( '#orrery .orrery-worlds [role=radio][data-world="mars"]' ).click( { force: true } );
	if ( await page.evaluate( () => !! document.querySelector( '#orrery' )?.open ) ) await page.locator( '#orrery .orrery-drive' ).click( { force: true } );
	await page.waitForFunction( () => window.drive.world === 'mars', null, { timeout: 120000 } );
	await page.waitForFunction( () => ! window.drive.globe.flight, null, { timeout: 90000 } );
	log( 'on Mars' );

	const clips = [];
	let n = 0;
	const hide = on => page.evaluate( ( [ on, css ] ) => {

		let el = document.getElementById( 'rec-hide' );
		if ( on && ! el ) { el = document.createElement( 'style' ); el.id = 'rec-hide'; el.textContent = css; document.head.append( el ); }
		if ( ! on && el ) el.remove();

	}, [ on, HIDE ] );
	// One clip: `seconds` of frames, each() before each step (f, frames).
	async function rec( label, seconds, each = async () => {}, { shot = null, settle = 2 } = {} ) {

		const frames = Math.round( seconds * FPS );
		const take = n ++;
		if ( ONLY && ! ONLY.includes( label ) ) { log( 'skip', label ); return; }
		const dir = path.join( outDir, `clip-${ take }` );
		fs.rmSync( dir, { recursive: true, force: true } );
		fs.mkdirSync( dir, { recursive: true } );
		await page.evaluate( s => window.worldDriveCapture.shot( s ), shot );
		await page.evaluate( () => window.worldDriveCapture.start() );
		for ( let i = 0; i < 3; i ++ ) await page.evaluate( () => window.worldDriveCapture.step( 0 ) );
		await page.waitForTimeout( settle * 1000 );
		for ( let f = 0; f < frames; f ++ ) {

			await each( f, frames );
			await page.evaluate( () => window.worldDriveCapture.step() );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 60000 } );

		}

		await page.evaluate( () => window.worldDriveCapture.stop() );
		await page.evaluate( () => window.worldDriveCapture.shot( null ) );
		clips.push( { label, dir: `clip-${ take }`, seconds: frames / FPS } );
		log( 'clip', take, label, `${ seconds } s` );

	}

	const keys = new Set();
	const press = async ( key, on ) => {

		if ( on && ! keys.has( key ) ) { keys.add( key ); await page.keyboard.down( key ); }
		if ( ! on && keys.has( key ) ) { keys.delete( key ); await page.keyboard.up( key ); }

	};
	const release = async () => { for ( const k of [ ...keys ] ) await press( k, false ); };
	const land = async where => {

		await page.evaluate( where => window.drive.goToColony( where ), where );
		await page.waitForFunction( () => window.drive.mode === 'driving' || window.drive.colonyView?.isOpen, null, { timeout: 300000 } );
		await page.waitForTimeout( 8000 );

	};
	const haul = () => page.evaluate( () => JSON.parse( localStorage.getItem( 'world-drive.colony-haul' ) || '[]' ).length );

	if ( phase === 'early' ) {

		// 1. The quarry: floored and boosted into the rocks (the game's own chase camera).
		await land( 'quarry' );
		await hide( true );
		await rec( 'smash-chase', Number( process.env.SMASH_S ?? 7 ), async f => {

			if ( f === 0 ) await press( 'w', true );
			if ( f === 20 ) await press( 'Shift', true );

		} );
		await release();
		log( 'haul after smash 1', await haul() );
		// 2. Again from a low camera beside the way (a flyby), for a second angle on the smash.
		await land( 'quarry' );
		await hide( true );
		await rec( 'smash-flyby', 5, async f => {

			if ( f === 0 ) await press( 'w', true );
			if ( f === 15 ) await press( 'Shift', true );

		}, { shot: { kind: 'flyby', side: 14, height: 3, forward: 70, lookUp: 0.8 } } );
		await release();
		log( 'haul after smash 2', await haul() );
		// 3. Home with the ore: dropped near the lander, the overhead view shut, driven into its ring.
		await land( 'colony' );
		await page.evaluate( () => window.drive.colonyView?.isOpen && window.drive.colonyView.close() );
		await page.locator( '#pause .resume' ).click( { timeout: 3000 } ).catch( () => {} );
		await page.waitForFunction( () => window.drive.mode === 'driving', null, { timeout: 30000 } ).catch( () => {} );
		await page.waitForTimeout( 3000 );
		await hide( true );
		await rec( 'haul-home', 6, async ( f ) => {

			const speed = await page.evaluate( () => Math.abs( window.drive.driver.speed ) );
			await press( 'w', speed < 9 );

		}, { shot: { kind: 'chase', back: 14, height: 6, turn: 0.6, lookAhead: 6 } } );
		await release();
		log( 'haul left', await haul(), 'stock', JSON.stringify( await page.evaluate( () => window.drive.colonyNow()?.stock ) ) );
		// 4. The overhead view, turning slowly over the young colony (its own UI kept: the city builder).
		await hide( false );
		await page.evaluate( () => window.drive.openColonyView() );
		await page.waitForFunction( () => window.drive.colonyView?.isOpen, null, { timeout: 30000 } );
		await page.evaluate( () => Object.assign( window.drive.colonyView.view, { east: 0, north: - 5, heading: 0, pitch: 55, aim: 190, dist: 190 } ) );
		await page.waitForTimeout( 6000 );
		await rec( 'overhead-turn', 4, async ( f, frames ) => {

			const k = f / frames;
			await page.evaluate( k => Object.assign( window.drive.colonyView.view, { heading: 0 + 40 * k, aim: 190 - 60 * k } ), k );

		} );
		// 5. A building placed: the habitat? (locked at Lv1) a regolith digger from the bottom bar, its
		// ghost moved over the grid, clicked down.
		await page.evaluate( () => Object.assign( window.drive.colonyView.view, { east: 0, north: - 5, heading: 40, pitch: 58, aim: 140, dist: 140 } ) );
		await page.waitForTimeout( 3000 );
		const pickName = process.env.BUILD || 'Regolith digger';
		const cell = JSON.parse( process.env.CELL || '[7,7]' );
		// Where on screen that cell's middle is (colony-view's cellUnder, searched over the screen).
		const target = await page.evaluate( ( [ cx, cy ] ) => {

			const v = window.drive.colonyView;
			let best = null;
			for ( let y = 120; y < innerHeight - 200; y += 6 ) for ( let x = 20; x < innerWidth - 20; x += 6 ) {

				const c = v.cellUnder( x, y );
				if ( c && c.x === cx && c.y === cy ) { best = best ?? { x0: x, y0: y, x1: x, y1: y }; best.x1 = Math.max( best.x1, x ); best.y1 = Math.max( best.y1, y ); best.x0 = Math.min( best.x0, x ); best.y0 = Math.min( best.y0, y ); }

			}

			return best && { x: ( best.x0 + best.x1 ) / 2, y: ( best.y0 + best.y1 ) / 2 };

		}, cell );
		log( 'cell on screen', JSON.stringify( target ) );
		const from = { x: w * 0.25, y: h * 0.62 };
		await page.mouse.move( from.x, from.y );
		await rec( 'place-building', 5, async ( f ) => {

			if ( f === 12 ) await page.locator( '#colony-view .cv-kind', { hasText: pickName } ).click();
			if ( f > 20 && f <= 70 && target ) {

				const k = ( f - 20 ) / 50, e = k * k * ( 3 - 2 * k );
				await page.mouse.move( from.x + ( target.x - from.x ) * e, from.y + ( target.y - from.y ) * e );

			}

			if ( f === 84 && target ) { await page.mouse.down(); await page.mouse.up(); }

		} );
		log( 'places', JSON.stringify( await page.evaluate( () => window.drive.colonyNow()?.places?.length ) ) );

	} else if ( phase === 'haul' ) {

		// Home with a truckload (rocks seeded onto the truck): dropped 85 m south of the lander facing
		// it, the overhead view (which opens on landing) shut by its Drive button, driven into the ring.
		await land( 'colony' );
		await page.waitForFunction( () => window.drive.colonyView?.isOpen, null, { timeout: 30000 } ).catch( () => {} );
		await page.locator( '#colony-view .cv-drive' ).click( { force: true } ).catch( e => log( 'no drive button', e.message ) );
		await page.waitForFunction( () => window.drive.mode === 'driving' && ! window.drive.colonyView?.isOpen, null, { timeout: 30000 } ).catch( () => log( 'still not driving' ) );
		await page.waitForTimeout( 4000 );
		log( 'offer', JSON.stringify( await page.evaluate( () => window.drive.marsColony?.offer?.() ) ) );
		await hide( true );
		await rec( 'haul-home', Number( process.env.HAUL_S ?? 8 ), async () => {

			const at = await page.evaluate( () => ( { speed: Math.abs( window.drive.driver.speed ), d: window.drive.marsColony?.offer?.()?.d ?? 0 } ) );
			await press( 'w', at.d > 32 ? at.speed < 13 : at.speed < 6 );

		}, { shot: { kind: 'crane', fromBack: 22, fromHeight: 9, toBack: 16, toHeight: 7, seconds: 6, lookUp: 1 } } );
		await release();
		log( 'haul left', await haul(), 'stock', JSON.stringify( await page.evaluate( () => window.drive.colonyNow()?.stock ) ) );

	} else if ( phase === 'smash2' ) {

		// Another run at the quarry: a drone easing down from high behind to a low chase as it hits.
		await land( 'quarry' );
		await hide( true );
		await rec( 'smash-crane', Number( process.env.SMASH_S ?? 8 ), async f => {

			if ( f === 0 ) await press( 'w', true );
			if ( f === 12 ) await press( 'Shift', true );
			if ( f === 100 ) await press( 'd', true );
			if ( f === 118 ) await press( 'd', false );

		}, { shot: { kind: 'crane', fromBack: 60, fromHeight: 30, toBack: 11, toHeight: 3.5, seconds: 3.2, lookUp: 1 } } );
		await release();

	} else {

		// The grown colony from above: a slow pull back and turn (UI kept), then without the UI.
		await land( 'colony' );
		if ( ! await page.evaluate( () => window.drive.colonyView?.isOpen ) ) await page.evaluate( () => window.drive.openColonyView() );
		await page.waitForFunction( () => window.drive.colonyView?.isOpen, null, { timeout: 30000 } );
		await page.evaluate( () => Object.assign( window.drive.colonyView.view, { east: 40, north: 40, heading: 200, pitch: 30, aim: 120, dist: 120 } ) );
		await page.waitForTimeout( 12000 );
		await rec( 'grown-pullback', 5, async ( f, frames ) => {

			const k = f / frames, e = k * k * ( 3 - 2 * k );
			await page.evaluate( e => Object.assign( window.drive.colonyView.view, { heading: 200 + 50 * e, pitch: 30 + 18 * e, aim: 120 + 200 * e } ), e );

		} );
		await hide( true );
		await page.evaluate( () => Object.assign( window.drive.colonyView.view, { east: 40, north: 40, heading: 140, pitch: 24, aim: 200, dist: 200 } ) );
		await page.waitForTimeout( 6000 );
		await rec( 'grown-clean', 5, async ( f, frames ) => {

			const k = f / frames;
			await page.evaluate( k => Object.assign( window.drive.colonyView.view, { heading: 140 + 35 * k, aim: 200 + 80 * k } ), k );

		} );

	}

	const old = fs.existsSync( path.join( outDir, 'montage.json' ) ) ? JSON.parse( fs.readFileSync( path.join( outDir, 'montage.json' ), 'utf8' ) ).clips : [];
	const merged = [ ...old.filter( c => ! clips.some( d => d.dir === c.dir ) ), ...clips ];
	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ w * 2, h * 2 ], phase, clips: merged }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.stack );
	process.exit( 1 );

} );

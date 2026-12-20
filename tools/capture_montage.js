// Records a World Drive stunt montage: several places in one page load (one Google Maps session),
// a few seconds of full-boost driving at each, with the game's own stunt call-outs on screen.
// Uses World Drive's dev-only capture hook (window.worldDriveCapture) to step the game one video
// frame at a time, and grabs the whole page so the call-outs ("Wall bounce", "WHAM!", "Big air")
// and the map credit are in the frames. The speed panel, key hints and top bar are hidden.
//
// Needs World Drive's dev server (Neptune-digital-twin checkout, branch with the hook):
//   npx vite --config vite.drive.config.js --port 5199 --strictPort            (Earth: uses google_api)
//   env -u google_api npx vite --config vite.drive.config.js --port 5199 ...   (Moon only)
//
// Usage: node tools/capture_montage.js <outDir> <spot>[@ride][,<spot>[@ride]...] [secondsPerPlace] [seed]
//   spots: World Drive spot ids, e.g. furka,sydney,lions-gate,arc  or  moon-huygens,moon-tycho
//   @ride: drive that ride there, e.g. moon-tycho@monster-truck, sydney@hovercraft (ids in World Drive's
//   src/drive-app/catalog.js and vehicles.js). Showcase mode: the page is opened with World Drive's own
//   local test switches ?pro=1 (Supporter Pass: every Pass and level ride and look) and ?feats=all
//   (every achievement: the construction rides), which only work on localhost, never on worlddrive.app.
// Writes <outDir>/clip-<n>/%05d.jpg (30 fps, 540x960) and <outDir>/montage.json.

const { chromium } = require( 'playwright' );
const { liveFeed } = require( './live_feeds.js' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, spotsArg, secondsArg = '5', seedArg = '1' ] = process.argv.slice( 2 );
if ( ! outDir || ! spotsArg ) {

	console.error( 'usage: node tools/capture_montage.js <outDir> <spot,spot,...> [secondsPerPlace] [seed]' );
	process.exit( 2 );

}

const FPS = 30;
const PLAN = spotsArg.split( ',' ).map( entry => {

	const [ spot, ride = null ] = entry.split( '@' );
	return { spot, ride };

} );
const SPOTS = PLAN.map( p => p.spot );
const SHOWCASE = 'pro=1&feats=all';
// spot 'custom': a start of our own, CUSTOM_QS='at=lat,lon&heading=deg&name=...&region=...' (places.js's dropped pin).
const url = spot => spot === 'custom' ? `${ BASE }?${ SHOWCASE }&${ process.env.CUSTOM_QS }` : `${ BASE }?${ SHOWCASE }&spot=${ encodeURIComponent( spot ) }`;
const SECONDS = Number( secondsArg );
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
// Spot id → the name on its globe-panel button, from World Drive's own place lists.
const SRC = process.env.WORLD_DRIVE_SRC || '/home/user/neptune-digital-twin';
const NAMES = {};
for ( const file of [ 'src/drive-app/places.js', 'src/drive-app/moon-places.js' ] ) {

	const text = fs.existsSync( path.join( SRC, file ) ) ? fs.readFileSync( path.join( SRC, file ), 'utf8' ) : '';
	for ( const m of text.matchAll( /id: '([a-z0-9-]+)', name: '((?:[^'\\]|\\.)+)'/g ) ) NAMES[ m[ 1 ] ] = m[ 2 ].replace( /\\'/g, '\'' );
	for ( const m of text.matchAll( /moon\( '([a-z0-9-]+)', '((?:[^'\\]|\\.)+)'/g ) ) NAMES[ `moon-${ m[ 1 ] }` ] = m[ 2 ].replace( /\\'/g, '\'' );

}

let seed = Number( seedArg ) || 1;
const rand = () => ( seed = ( seed * 16807 ) % 2147483647 ) / 2147483647;

// Hide the driving dashboard; keep the stunt call-outs (.dhud-flash/.dhud-tricks/.dhud-pops) and credit.
const CSS = `.dhud-cluster, .dhud-keys, .dhud-touch, #drive-ui .topbar, #drive-ui .feed-chips, #drive-ui [class$="-chip"], #drive-ui .live-chip, .live-tags, #toast, #best-card, #drive-ui .get-out, #drive-ui .rocket-launch, #drive-ui .horn, #level-up, #drive-ui .place, #drive-ui .keys, #drive-ui .keys-toggle, .xp-hud { display: none !important; }`;

// A wild line: full boost, hard steering into whatever is beside the road, hops. Returns
// [ frame, 'down'|'up', key ] events for one clip.
function stuntScript( frames ) {

	const ev = [ [ 0, 'down', 'w' ], [ 0, 'down', 'Shift' ] ];
	// STRAIGHT=s: full boost straight ahead for that long first (e.g. at a landmark ahead).
	let f = Math.round( FPS * ( Number( process.env.STRAIGHT ?? 0 ) + 0.3 + rand() * 0.4 ) );
	while ( f < frames - 10 ) {

		const r = rand();
		if ( r < 0.6 ) {

			const key = rand() < 0.5 ? 'a' : 'd';
			const len = Math.round( FPS * ( 0.3 + rand() * 0.6 ) );
			ev.push( [ f, 'down', key ], [ f + len, 'up', key ] );
			f += len + Math.round( FPS * ( 0.2 + rand() * 0.4 ) );

		} else {

			ev.push( [ f, 'down', 'Space' ], [ f + 5, 'up', 'Space' ] );
			f += Math.round( FPS * ( 0.5 + rand() * 0.5 ) );

		}

	}

	return ev.sort( ( a, b ) => a[ 0 ] - b[ 0 ] );

}

// PLANE=1: plane mode instead. F turns the ride into a plane, W + Space climb, Z loops, E rolls, then
// T bails out into the freefall (W dives) and the parachute opens by itself near the ground.
function planeScript( frames ) {

	const s = t => Math.round( t * frames );
	const tap = ( f, key ) => [ [ f, 'down', key ], [ f + 2, 'up', key ] ];
	return [
		[ 0, 'down', 'w' ], ...tap( s( 0.04 ), 'f' ), [ s( 0.08 ), 'down', 'Space' ], [ s( 0.3 ), 'up', 'Space' ],
		[ s( 0.32 ), 'down', 'd' ], [ s( 0.38 ), 'up', 'd' ], ...tap( s( 0.4 ), 'z' ), ...tap( s( 0.52 ), 'e' ),
		...tap( s( 0.58 ), 't' ),
	].sort( ( a, b ) => a[ 0 ] - b[ 0 ] );

}

async function releaseAll( page ) {

	for ( const k of [ 'w', 'a', 'd', 'Shift', 'Space' ] ) await page.keyboard.up( k );

}

( async () => {

	fs.mkdirSync( outDir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	// DPR: the screen's pixel ratio (a phone's is 2-3; at 1 the globe's satellite lights are too faint to see).
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: Number( process.env.DPR ?? 2 ) } );
	// The ride is World Drive's saved pick (panel.js's 'world-drive.vehicle'), read as the page starts.
	let ride = PLAN[ 0 ].ride;
	await page.addInitScript( ( { day, weather } ) => {

		// Trick mode on (walls bounce and throw the car up; since Nov 23 the default is to slide along them).
		try { localStorage.setItem( 'world-drive.tricks', 'on' ); } catch {}
		// DAY=1: day and night off (the game's fixed daytime sun), so every place is in daylight.
		if ( day ) try { localStorage.setItem( 'world-drive.daylight', 'off' ); } catch {}
		const r = window.name.startsWith( 'ride:' ) ? window.name.slice( 5 ) : '';
		if ( r ) try { localStorage.setItem( 'world-drive.vehicle', r ); } catch {}
		// WEATHER='{...}' (worker/drive/weather.js's answer shape): that weather, as a supporter with Live weather on.
		if ( weather ) {

			window.worldDriveWeatherTest = { supporter: true };
			try { localStorage.setItem( 'world-drive.weather', 'on' ); localStorage.setItem( 'world-drive.weather-effects', 'on' ); } catch {}

		}

	}, { day: !! process.env.DAY, weather: !! process.env.WEATHER } );
	// The Worker and Turnstile aren't on the dev server: answer them here (as capture_course.js does).
	const json = ( route, body ) => route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( body ) } );
	await page.route( '**/api/**', async route => {

		if ( await liveFeed( route ) ) return;

		const p = new URL( route.request().url() ).pathname;
		if ( p.startsWith( '/api/weather' ) ) return process.env.WEATHER ? json( route, { ...JSON.parse( process.env.WEATHER ), until: Date.now() + 3600e3 } ) : route.fulfill( { status: 204, body: '' } );
		if ( p === '/api/config' ) return json( route, { mapsOn: true } );
		if ( p === '/api/visit' ) return json( route, { mapsKey: process.env.google_api, left: 3, visit: 'reel' } );
		if ( p === '/api/challenges' ) return json( route, { now: Date.now(), challenges: [] } );
		return route.fulfill( { status: 404, body: '' } );

	} );
	await page.route( '**/challenges.cloudflare.com/**', route => route.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile = { render( el, o ) { setTimeout( () => o.callback( "reel" ), 50 ); return 1; }, reset() {}, remove() {} };' } ) );
	const open = async ( spot, r ) => {

		await page.evaluate( v => { window.name = v; }, r ? `ride:${ r }` : '' ).catch( () => {} );
		await page.goto( url( spot ), { waitUntil: 'load', timeout: 90000 } );
		await page.addStyleTag( { content: CSS } );

	};
	const t0 = Date.now();
	await page.goto( 'about:blank' );
	await open( SPOTS[ 0 ], ride );
	const clips = [];

	for ( let i = 0; i < SPOTS.length; i ++ ) {

		const spot = SPOTS[ i ];
		if ( i > 0 && PLAN[ i ].ride !== ride ) {

			// A different ride: a fresh page load picks it up (on Earth, one more Maps session).
			await releaseAll( page );
			ride = PLAN[ i ].ride;
			await open( spot, ride );

		} else if ( i > 0 ) {

			// Back to the globe, then the spot's button on the panel (same page, same Maps session).
			await releaseAll( page );
			await page.evaluate( () => window.worldDriveCapture.stop() );
			await page.keyboard.press( 'm' );
			await page.waitForTimeout( 6000 );
			const name = NAMES[ spot ] ?? null;
			const button = name ? page.getByRole( 'button', { name, exact: true } ) : null;
			if ( button && await button.count() ) await button.first().click();
			else await open( spot, ride );

		}

		const drive = page.getByRole( 'button', { name: 'Drive here' } );
		await drive.waitFor( { timeout: 180000 } );
		await page.waitForTimeout( 12000 );
		await drive.click();
		// The drop in and the ground loading, in real time (not recorded).
		await page.waitForFunction( () => /km\/h/.test( document.body.innerText ), null, { timeout: 120000 } ).catch( () => {} );
		await page.waitForTimeout( 20000 );
		const place = await page.evaluate( () => document.querySelector( '#drive-ui .place' )?.textContent?.trim() ?? '' );

		const dir = path.join( outDir, `clip-${ i }` );
		fs.mkdirSync( dir, { recursive: true } );
		const frames = Math.round( SECONDS * FPS );
		// CALM=still: parked, no keys. CALM=1: no boost, a slow arc, to show what's beside the start (e.g. the Moon and Mars hardware).
		const calm = [ [ 0, 'down', 'w' ], [ Math.round( frames * 0.15 ), 'down', 'a' ], [ Math.round( frames * 0.7 ), 'up', 'a' ] ];
		const events = process.env.PLANE ? planeScript( frames ) : process.env.CALM === 'still' ? [] : process.env.CALM ? calm : stuntScript( frames );
		let next = 0;
		await page.evaluate( () => window.worldDriveCapture.start() );
		for ( let f = 0; f < frames; f ++ ) {

			while ( next < events.length && events[ next ][ 0 ] <= f ) {

				const [ , action, key ] = events[ next ++ ];
				await ( action === 'down' ? page.keyboard.down( key ) : page.keyboard.up( key ) );

			}

			await page.evaluate( () => { window.worldDriveCapture.step(); } );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 88, timeout: 60000 } );

		}

		const credit = await page.evaluate( () => window.worldDriveCapture.credit() );
		clips.push( { spot, ride: PLAN[ i ].ride, place, frames, credit } );
		console.log( `${ spot } (${ place }): ${ frames } frames, ${ Math.round( ( Date.now() - t0 ) / 1000 ) } s` );

	}

	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.message );
	process.exit( 1 );

} );

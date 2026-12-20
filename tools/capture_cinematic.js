// Records CINEMATIC World Drive footage for Reels: planned, smooth camera shots instead of the stunt
// montage's wild driving (tools/capture_montage.js). Each place is a list of shots; each shot is a
// camera move from World Drive's dev capture hook (worldDriveCapture.shot: orbit, crane, chase,
// flyby) and a calm way of driving (park, cruise, roll, boost, fly). A take where the ride hits
// something (a sudden loss of speed on the ground) ends there, and the shot keeps what came before.
//
// Needs World Drive's dev server (Neptune-digital-twin, a branch with the capture hook and its
// shot()), Earth with the google_api Maps key, the Moon and planets without it:
//   npx vite --config vite.drive.config.js --port 5199 --strictPort
//
// Usage: node tools/capture_cinematic.js <outDir> <plan.json>
// plan.json: { "size": [1080, 1920], "places": [ { "spot": "golden-gate", "ride": "ufo", "shots": [
//   { "kind": "orbit", "seconds": 3, "hideRide": true, "radius": 260, "height": 140, "degPerSec": 6 },
//   { "kind": "crane", "seconds": 3.5, "drive": "cruise", "fromBack": 160, "fromHeight": 80 },
//   { "kind": "chase", "seconds": 4, "drive": "fly" } ] } ] }
// Shot options are worldDriveCapture.shot's (src/drive-app/main.js, captureShot). drive: park
// (no keys), cruise (W), roll (W on and off: a gentle pace, for the Moon), boost (W + Shift), fly (F into a plane, a steady climb, a long gentle bank).
// GPU=1 uses the machine's GPU (a Mac); otherwise SwiftShader, software (a cloud container).
// Writes <outDir>/clip-<n>/%05d.jpg (30 fps) and <outDir>/montage.json (clips in order, with seconds).

const { chromium } = require( 'playwright' );
const { liveFeed } = require( './live_feeds.js' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, planPath ] = process.argv.slice( 2 );
if ( ! outDir || ! planPath ) {

	console.error( 'usage: node tools/capture_cinematic.js <outDir> <plan.json>' );
	process.exit( 2 );

}

const FPS = 30;
const plan = JSON.parse( fs.readFileSync( planPath, 'utf8' ) );
const [ W, H ] = plan.size ?? [ 1080, 1920 ];
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
const url = spot => `${ BASE }?pro=1&feats=all&spot=${ encodeURIComponent( spot ) }`;
// While recording, nothing but the picture and the map's credit (which a video of it must show):
// no dashboard, hints, bars, place label, toasts or call-outs.
const CSS = `body * { visibility: hidden !important; } canvas, #attribution, #attribution *, #moon-credit, #moon-credit * { visibility: visible !important; }`;

// [ frame, 'down'|'up', key ] for a way of driving over `frames`.
function driving( kind, frames ) {

	const at = t => Math.round( t * frames );
	const tap = ( f, key ) => [ [ f, 'down', key ], [ f + 2, 'up', key ] ];
	if ( kind === 'cruise' ) return [ [ 0, 'down', 'w' ] ];
	// roll: W on and off (8 of every 20 frames) for a steady, gentle pace (low gravity, bumpy ground).
	if ( kind === 'roll' ) return Array.from( { length: Math.ceil( frames / 20 ) }, ( _, i ) => [ [ i * 20, 'down', 'w' ], [ i * 20 + 8, 'up', 'w' ] ] ).flat();
	if ( kind === 'boost' ) return [ [ 0, 'down', 'w' ], [ at( 0.15 ), 'down', 'Shift' ] ];
	if ( kind === 'fly' ) return [ [ 0, 'down', 'w' ], [ 0, 'down', 'Shift' ], ...tap( 2, 'f' ), [ at( 0.1 ), 'down', 'Space' ], [ at( 0.45 ), 'up', 'Space' ], [ at( 0.55 ), 'down', 'd' ], [ at( 0.95 ), 'up', 'd' ] ];
	return [];

}

const KEYS = [ 'w', 'a', 'd', 'Shift', 'Space' ];

( async () => {

	fs.mkdirSync( outDir, { recursive: true } );
	const args = process.env.GPU ? [ '--ignore-gpu-blocklist', '--enable-gpu-rasterization' ] : [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ];
	const browser = await chromium.launch( { args } );
	const page = await browser.newPage( { viewport: { width: W, height: H }, deviceScaleFactor: Number( process.env.DPR ?? 1 ) } );
	// LS_SEED='{"key":"value",...}': localStorage set before the game starts (e.g. Moon base buildings
	// owned: {"world-drive.coins":"{\"owned\":[\"base-greenhouse\"]}"}), for a shot of a built-up base.
	await page.addInitScript( seed => {

		for ( const [ k, v ] of Object.entries( seed ) ) try { localStorage.setItem( k, v ); } catch {}
		// Calm driving: walls slide the ride along (no trick bounces).
		try { localStorage.setItem( 'world-drive.tricks', 'off' ); } catch {}
		const r = window.name.startsWith( 'ride:' ) ? window.name.slice( 5 ).split( '|' )[ 0 ] : '';
		if ( r ) try { localStorage.setItem( 'world-drive.vehicle', r ); } catch {}
		// A place's weather (plan's "weather"): the dev server's seam for a supporter, Live weather on.
		if ( window.name.includes( '|weather' ) ) {

			window.worldDriveWeatherTest = { supporter: true };
			try { localStorage.setItem( 'world-drive.weather', 'on' ); localStorage.setItem( 'world-drive.weather-effects', 'on' ); } catch {}

		}

	}, JSON.parse( process.env.LS_SEED || '{}' ) );
	// The dev server has no Worker: /api/weather answers with the place's weather, or nothing (204).
	let weatherNow = null;
	// The real game's live feeds (satellites, aurora, launches...) from worlddrive.app (live_feeds.js).
	await page.route( '**/api/**', async route => { if ( ! await liveFeed( route ) ) await route.fallback(); } );
	await page.route( '**/api/weather*', route => weatherNow
		? route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( { ...weatherNow, until: Date.now() + 3600e3 } ) } )
		: route.fulfill( { status: 204, body: '' } ) );
	const clips = [];
	let n = 0;
	const t0 = Date.now();
	for ( const place of plan.places ) {

		await page.goto( 'about:blank' );
		weatherNow = place.weather ?? null;
		await page.evaluate( v => { window.name = v; }, `${ place.ride ? `ride:${ place.ride }` : '' }${ place.weather ? '|weather' : '' }` );
		await page.goto( url( place.spot ), { waitUntil: 'load', timeout: 90000 } );
		const drive = page.getByRole( 'button', { name: 'Drive here' } );
		await drive.waitFor( { timeout: 180000 } );
		await page.waitForTimeout( 12000 );
		await drive.click();
		await page.waitForFunction( () => /km\/h/.test( document.body.innerText ), null, { timeout: 120000 } ).catch( () => {} );
		// The ground's tiles, sharp all round, before anything is recorded (in real time).
		await page.waitForTimeout( Number( place.settle ?? 25 ) * 1000 );
		const name = await page.evaluate( () => document.querySelector( '#drive-ui .place' )?.textContent?.trim() ?? '' );
		await page.addStyleTag( { content: CSS } );

		for ( const shot of place.shots ) {

			const frames = Math.round( ( shot.seconds ?? 4 ) * FPS );
			const events = driving( shot.drive ?? 'park', frames ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
			const dir = path.join( outDir, `clip-${ n }` );
			fs.mkdirSync( dir, { recursive: true } );
			await page.evaluate( ( [ s, hide ] ) => window.worldDriveCapture.shot( s, { hideRide: hide } ), [ shot, !! shot.hideRide ] );
			// A moment for the shot's first view's tiles (not recorded).
			await page.evaluate( () => window.worldDriveCapture.start() );
			for ( let i = 0; i < 3; i ++ ) await page.evaluate( () => window.worldDriveCapture.step( 0 ) );
			await page.waitForTimeout( Number( shot.settle ?? 6 ) * 1000 );
			let next = 0;
			let kept = frames;
			const speeds = [];
			for ( let f = 0; f < frames; f ++ ) {

				while ( next < events.length && events[ next ][ 0 ] <= f ) {

					const [ , action, key ] = events[ next ++ ];
					await ( action === 'down' ? page.keyboard.down( key ) : page.keyboard.up( key ) );

				}

				const ride = await page.evaluate( () => { window.worldDriveCapture.step(); return window.worldDriveCapture.ride(); } );
				// Hit something: on the ground, a third of its speed gone in a third of a second.
				speeds.push( Math.abs( ride.speed ) );
				const before = speeds[ speeds.length - 11 ];
				if ( shot.drive && shot.drive !== 'park' && ! ride.air && before > 8 && Math.abs( ride.speed ) < before * 0.66 ) {

					kept = Math.max( 0, f - 6 );
					console.log( `  hit something at ${ ( f / FPS ).toFixed( 1 ) } s: keeping ${ ( kept / FPS ).toFixed( 1 ) } s` );
					break;

				}

				await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 60000 } );

			}

			for ( const k of KEYS ) await page.keyboard.up( k );
			await page.evaluate( () => window.worldDriveCapture.stop() );
			for ( const f of fs.readdirSync( dir ) ) if ( Number( f.slice( 0, 5 ) ) >= kept ) fs.unlinkSync( path.join( dir, f ) );
			const credit = await page.evaluate( () => window.worldDriveCapture.credit() );
			clips.push( { spot: place.spot, ride: place.ride ?? null, place: name, kind: shot.kind, frames: kept, seconds: kept / FPS, credit } );
			console.log( `${ place.spot } ${ shot.kind }: ${ ( kept / FPS ).toFixed( 1 ) } s, ${ Math.round( ( Date.now() - t0 ) / 1000 ) } s in` );
			n ++;

		}

		await page.evaluate( () => window.worldDriveCapture.shot( null ) );

	}

	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ W, H ], clips }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.message );
	process.exit( 1 );

} );

// Records World Drive's globe → "Drive here" → drop-in, frame by frame with the dev capture hook, so a
// Reel can show picking a place on the globe and landing there. Whole page (the globe panel and its
// pin card are the point), toasts and pop-ups hidden.
// Usage: node tools/capture_dropin.js <outDir> <spot> [secondsBefore=1] [secondsAfter=6]
// Writes <outDir>/clip-0/%05d.jpg (30 fps, 540x960) and <outDir>/montage.json.
const { chromium } = require( 'playwright' );
const { liveFeed } = require( './live_feeds.js' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, spot, beforeArg = '1', afterArg = '6' ] = process.argv.slice( 2 );
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
const FPS = 30;
const CSS = `#toast, #best-card, #level-up, .live-tags, #loading, #drive-ui .keys { visibility: hidden !important; }`;
// PICK='Golden Gate': start on the whole globe (spot 'globe'), then click that quick-pick button on camera.

( async () => {

	const dir = path.join( outDir, 'clip-0' );
	fs.mkdirSync( dir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	// DPR: the screen's pixel ratio (a phone's is 2-3; at 1 the globe's satellite lights are too faint to see).
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: Number( process.env.DPR ?? 2 ) } );
	await page.addInitScript( ( [ ride, day ] ) => {

		// DAY=1: the game's fixed daytime sun. Left out, the real time of day, as players see it (the
		// night side's city lights, and the satellites lit against the dark).
		if ( day ) try { localStorage.setItem( 'world-drive.daylight', 'off' ); } catch {}
		if ( ride ) try { localStorage.setItem( 'world-drive.vehicle', ride ); } catch {}

	}, [ process.env.RIDE || '', !! process.env.DAY ] );
	const json = ( route, body ) => route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( body ) } );
	await page.route( '**/api/**', async route => {

		if ( await liveFeed( route ) ) return;

		const p = new URL( route.request().url() ).pathname;
		if ( p === '/api/config' ) return json( route, { mapsOn: true } );
		if ( p === '/api/visit' ) return json( route, { mapsKey: process.env.google_api, left: 3, visit: 'reel' } );
		if ( p === '/api/challenges' ) return json( route, { now: Date.now(), challenges: [] } );
		return route.fulfill( { status: 404, body: '' } );

	} );
	await page.route( '**/challenges.cloudflare.com/**', route => route.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile = { render( el, o ) { setTimeout( () => o.callback( "reel" ), 50 ); return 1; }, reset() {}, remove() {} };' } ) );
	const qs = spot === 'custom' ? process.env.CUSTOM_QS : spot === 'globe' ? '' : `spot=${ encodeURIComponent( spot ) }`;
	await page.goto( `${ BASE }?pro=1&feats=all&${ qs }`, { waitUntil: 'load', timeout: 90000 } );
	await page.addStyleTag( { content: CSS } );
	const drive = page.getByRole( 'button', { name: 'Drive here' } );
	if ( process.env.PICK ) await page.getByRole( 'button', { name: process.env.PICK } ).first().waitFor( { timeout: 180000 } );
	else await drive.waitFor( { timeout: 180000 } );
	await page.waitForTimeout( 15000 );
	console.log( 'satellites known:', await page.evaluate( () => fetch( '/api/satellites/all' ).then( r => r.status ) ) );
	await page.evaluate( () => window.worldDriveCapture.start() );
	let f = 0;
	const shoot = async () => {

		await page.evaluate( () => { window.worldDriveCapture.step(); } );
		await page.screenshot( { path: path.join( dir, `${ String( f ++ ).padStart( 5, '0' ) }.jpg` ), quality: 88, timeout: 60000 } );

	};
	for ( let i = 0; i < Number( beforeArg ) * FPS; i ++ ) await shoot();
	if ( process.env.PICK ) {

		await page.getByRole( 'button', { name: process.env.PICK } ).first().click();
		// The globe's flight to the pin, until its card's Drive here shows (at most 4 s).
		for ( let i = 0; i < 4 * FPS && ! await drive.isVisible(); i ++ ) {

			await shoot();
			if ( i % 10 === 9 ) await page.waitForTimeout( 800 );

		}
		for ( let i = 0; i < 12; i ++ ) await shoot();

	}
	await drive.click();
	const after = Number( afterArg ) * FPS;
	for ( let i = 0; i < after; i ++ ) {

		await shoot();
		// Every 10th frame, a beat of real time for the tiles to stream in.
		if ( i % 10 === 9 ) await page.waitForTimeout( Number( process.env.TILE_MS ?? 1500 ) );

	}

	const credit = await page.evaluate( () => window.worldDriveCapture.credit() );
	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips: [ { spot, frames: f, credit } ] }, null, '\t' ) );
	await browser.close();
	console.log( 'done', f, 'frames' );

} )().catch( err => {

	console.error( 'FAIL', err.message );
	process.exit( 1 );

} );

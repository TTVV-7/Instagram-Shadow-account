// Records World Drive's plane flying in formation with a real airliner (live planes, planes.js) over
// the real ocean's waves (waves.js), for a Reel. The cloud container can't reach adsb.lol or NOAA, so
// /api/planes and /api/waves are answered with real answers kept in Neptune's
// scripts/fixtures/live-feeds-sf.json (adsb.lol and NOAA WW3 off San Francisco), trimmed by the
// Worker's own planesOf and wavesOf. The planes come only once `release` is asked for, so the
// airliner starts where it really was then; the ride is flown beside it with the capture hook's
// follow() (Neptune's src/drive-app/main.js, dev server only).
//
// Usage: node tools/capture_formation.js <outDir> <plan.json>
// plan: { size, at: "lat,lon", heading, name, daylight: ISO time, waves: "real"|"extreme", hex,
//   shots: [ { name, wait (s of game time after the airliner appears, before this shot), seconds,
//     follow: { offset, to, seconds } | null, place: { offset } (one-off put beside), camera: shot spec,
//     keys: [[t (s), 'down'|'up', key]] } ] }
// Writes <outDir>/clip-<n>/%05d.jpg (30 fps) and <outDir>/montage.json.

const { chromium } = require( 'playwright' );
const { liveFeed } = require( './live_feeds.js' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, planPath ] = process.argv.slice( 2 );
const NEPTUNE = process.env.NEPTUNE || '/home/user/Neptune-digital-twin';
const FPS = 30;
const plan = JSON.parse( fs.readFileSync( planPath, 'utf8' ) );
const [ W, H ] = plan.size ?? [ 1080, 1920 ];
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
const CSS = `body * { visibility: hidden !important; } canvas, #attribution, #attribution *, #moon-credit, #moon-credit * { visibility: visible !important; }`;
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );

( async () => {

	const { planesOf, wavesOf } = await import( path.join( NEPTUNE, 'worker/drive/live-feeds.js' ) );
	const FIX = JSON.parse( fs.readFileSync( path.join( NEPTUNE, 'scripts/fixtures/live-feeds-sf.json' ), 'utf8' ) );
	fs.mkdirSync( outDir, { recursive: true } );
	const args = process.env.GPU ? [ '--ignore-gpu-blocklist', '--enable-gpu-rasterization' ] : [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ];
	const browser = await chromium.launch( { args } );
	const page = await browser.newPage( { viewport: { width: W, height: H } } );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.addInitScript( ( [ daylight, ride, extreme ] ) => {

		try {

			localStorage.setItem( 'world-drive.tricks', 'off' );
			if ( ride ) localStorage.setItem( 'world-drive.vehicle', ride );
			localStorage.setItem( 'world-drive.planes', 'on' );
			if ( extreme ) localStorage.setItem( 'world-drive.extreme-waves', 'on' );

		} catch {}
		window.worldDrivePlanesTest = { supporter: true };
		if ( daylight ) window.worldDriveDaylightTest = { at: daylight };

	}, [ plan.daylight ?? null, plan.ride ?? null, plan.waves === 'extreme' ] );
	let released = false;
	// The real game's live feeds (satellites, aurora, launches...) from worlddrive.app (live_feeds.js).
	await page.route( '**/api/**', async route => { if ( ! await liveFeed( route ) ) await route.fallback(); } );
	await page.route( '**/api/planes*', route => route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( released ? { ...planesOf( FIX.adsb, 37.75, - 122.25 ), at: Date.now() } : { planes: [], at: Date.now() } ) } ) );
	await page.route( '**/api/waves*', route => route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( wavesOf( FIX.erddap ) ) } ) );
	await page.route( '**/api/weather*', route => route.fulfill( { status: 204, body: '' } ) );

	const url = `${ BASE }?pro=1&feats=all&at=${ encodeURIComponent( plan.at ) }&heading=${ plan.heading ?? 0 }&name=${ encodeURIComponent( plan.name ?? 'Dropped pin' ) }`;
	await page.goto( url, { waitUntil: 'load', timeout: 90000 } );
	const drive = page.getByRole( 'button', { name: 'Drive here' } );
	await drive.waitFor( { timeout: 180000 } );
	await page.waitForTimeout( 12000 );
	await drive.click();
	await page.waitForFunction( () => /km\/h/.test( document.body.innerText ), null, { timeout: 120000 } ).catch( () => {} );
	log( 'dropped in' );
	await page.waitForTimeout( Number( plan.settle ?? 20 ) * 1000 );
	// Into the plane (T), and up.
	await page.keyboard.press( 't' );
	await page.waitForTimeout( 1500 );
	await page.keyboard.down( 'w' );
	await page.keyboard.down( 'Space' );
	await page.waitForTimeout( 8000 );
	await page.keyboard.up( 'Space' );
	await page.keyboard.up( 'w' );
	log( 'ride', JSON.stringify( await page.evaluate( () => window.worldDriveCapture.ride() ) ) );
	if ( process.env.DEBUG_SHOT ) await page.screenshot( { path: path.join( outDir, 'debug-takeoff.jpg' ) } );
	await page.addStyleTag( { content: CSS } );

	await page.setViewportSize( { width: ( plan.ffSize ?? [ 270 ] )[ 0 ], height: ( plan.ffSize ?? [ 270, 480 ] )[ 1 ] } );
	// The planes, and the airliner's first sight (game clock: frames are stepped from here).
	released = true;
	await page.evaluate( () => window.worldDriveCapture.start() );
	let t = 0;
	const step = ( ms, follow ) => page.evaluate( ms => { window.worldDriveCapture.step( ms ); }, ms );
	for ( let i = 0; i < 900; i ++ ) {

		await step( 100 );
		t += 0.1;
		const seen = await page.evaluate( hex => window.drive.livePlanes.shown.some( p => p.hex === hex ), plan.hex );
		if ( seen ) break;
		if ( i % 20 === 0 ) await page.waitForTimeout( 500 );

	}

	log( 'airliner seen after', t.toFixed( 1 ), 's' );
	let clock = 0;
	const clips = [];
	let n = 0;
	for ( const shot of plan.shots ) {

		// Fast on to the shot's time, flying beside the airliner if it says.
		// Fast on at a small size (far fewer pixels to draw in software), then back for the shot.
		const ffSize = plan.ffSize ?? [ 270, 480 ];
		const far = ( shot.wait ?? clock ) - clock > 1;
		if ( far ) await page.setViewportSize( { width: ffSize[ 0 ], height: ffSize[ 1 ] } );
		while ( clock < ( shot.wait ?? clock ) - 1e-6 ) {

			const ms = Math.min( 100, ( shot.wait - clock ) * 1000 );
			await step( ms );
			clock += ms / 1000;

		}

		if ( shot.follow !== undefined ) await page.evaluate( ( [ hex, f ] ) => window.worldDriveCapture.follow( f ? hex : null, f ?? {} ), [ plan.hex, shot.follow ] );
		if ( far ) await page.setViewportSize( { width: W, height: H } );
		if ( shot.camera ) await page.evaluate( s => window.worldDriveCapture.shot( s ), shot.camera );
		// A few frames for the camera's tiles, then real time for them to come in.
		for ( let i = 0; i < 3; i ++ ) { await step( 1000 / FPS ); clock += 1 / FPS; }
		await page.waitForTimeout( Number( shot.settle ?? 8 ) * 1000 );
		const frames = Math.round( shot.seconds * FPS );
		const dir = path.join( outDir, `clip-${ n }` );
		fs.mkdirSync( dir, { recursive: true } );
		const events = ( shot.keys ?? [] ).map( ( [ s, a, k ] ) => [ Math.round( s * FPS ), a, k ] ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
		let next = 0;
		for ( let f = 0; f < frames; f ++ ) {

			while ( next < events.length && events[ next ][ 0 ] <= f ) {

				const [ , a, k ] = events[ next ++ ];
				await ( a === 'down' ? page.keyboard.down( k ) : page.keyboard.up( k ) );

			}

			await step( 1000 / FPS );
			clock += 1 / FPS;
			if ( shot.tilesEvery && f % shot.tilesEvery === 0 ) await page.waitForTimeout( 400 );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 60000 } );

		}

		for ( const [ , , k ] of events ) await page.keyboard.up( k );
		const credit = await page.evaluate( () => window.worldDriveCapture.credit() );
		const ride = await page.evaluate( () => window.worldDriveCapture.ride() );
		clips.push( { name: shot.name, frames, seconds: frames / FPS, credit } );
		log( `${ shot.name }: ${ frames } frames, clock ${ clock.toFixed( 1 ) } s, ride y ${ ride.y.toFixed( 0 ) }` );
		n ++;

	}

	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ W, H ], clips }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.stack );
	process.exit( 1 );

} );

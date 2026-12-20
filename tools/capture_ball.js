// Records the ball arena on Ceres (World Drive's ball-roll.js / ball-arena.js) for a Reel: a drop in
// on Ceres (the car starts inside the dome at the kickoff), then takes on the game's own clock (the
// dev capture hook's step), each take optionally placed first with ballRoll.place().
//
// Needs World Drive's dev server with the capture hook (see capture_montage.js), on 5199.
// Usage: node tools/capture_ball.js <outDir> <plan.json>
// plan: { ride, spot ('Cerealia Facula'), takes: [ { seconds, place: { car: {p,v,f,u}, ball: {p} } | null,
//   keys: [ [ t (s), 'down'|'up', key ] ] } ] }
// Writes <outDir>/clip-<n>/%05d.jpg (30 fps, 540x960 at DPR 2) and <outDir>/montage.json.

const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );

const [ outDir, planPath ] = process.argv.slice( 2 );
const plan = JSON.parse( fs.readFileSync( planPath, 'utf8' ) );
const FPS = 30;
const BASE = process.env.WORLD_DRIVE_URL || 'http://localhost:5199/';
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );
const CSS = `.dhud-cluster, .dhud-keys, .dhud-touch, #drive-ui .topbar, .live-tags, #toast, #best-card, #drive-ui .get-out, #drive-ui .rocket-launch, #drive-ui .horn, #level-up, #drive-ui .place, #drive-ui .feed-chips, #drive-ui [class$="-chip"], #drive-ui .keys, #drive-ui .keys-toggle, .xp-hud { display: none !important; }`;

( async () => {

	fs.mkdirSync( outDir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: Number( process.env.DPR ?? 2 ) } );
	await page.addInitScript( ride => {

		localStorage.setItem( 'world-drive.vehicle', ride );
		localStorage.setItem( 'world-drive.pads', 'off' );
		localStorage.setItem( 'world-drive.tricks', 'on' );

	}, plan.ride || 'hypercar' );
	await page.route( '**/api/**', r => r.fulfill( { status: 404, body: '' } ) );
	await page.route( '**/challenges.cloudflare.com/**', route => route.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile = { render( el, o ) { setTimeout( () => o.callback( "reel" ), 50 ); return 1; }, reset() {}, remove() {} };' } ) );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.goto( `${ BASE }?pro=1&feats=all`, { waitUntil: 'load', timeout: 90000 } );
	await page.waitForFunction( () => window.drive?.mode === 'globe', null, { timeout: 90000 } );
	await page.locator( '#globe-ui .worlds-open' ).click( { force: true } );
	await page.locator( '#orrery[open] .orrery-worlds [role=radio]' ).first().waitFor( { timeout: 60000 } );
	await page.locator( '#orrery .orrery-worlds [role=radio][data-world="ceres"]' ).click( { force: true } );
	if ( await page.evaluate( () => !! document.querySelector( '#orrery' )?.open ) ) await page.locator( '#orrery .orrery-drive' ).click( { force: true } );
	await page.waitForFunction( () => window.drive?.world === 'ceres', null, { timeout: 120000 } );
	await page.waitForFunction( () => window.drive?.globe && ! window.drive.globe.flight, null, { timeout: 60000 } );
	await page.locator( '#globe-ui .spots button', { hasText: plan.spot || 'Cerealia Facula' } ).first().click( { force: true } );
	await page.waitForFunction( () => window.drive?.globe && ! window.drive.globe.flight, null, { timeout: 60000 } );
	await page.locator( '.pin-card .go' ).click( { force: true } );
	await page.waitForFunction( () => window.drive.mode === 'driving', null, { timeout: 240000 } );
	await page.waitForFunction( () => window.drive.ballRoll.state.inside && window.drive.ballRoll.state.model, null, { timeout: 200000 } );
	await page.addStyleTag( { content: CSS } );
	await page.waitForTimeout( 8000 );
	log( 'in the arena' );

	const clips = [];
	for ( let i = 0; i < plan.takes.length; i ++ ) {

		const take = plan.takes[ i ];
		await page.evaluate( () => window.worldDriveCapture.start() );
		if ( take.place ) await page.evaluate( w => window.drive.ballRoll.place( w ), take.place );
		// A few frames to settle the camera (not recorded).
		for ( let f = 0; f < ( take.settle ?? 20 ); f ++ ) await page.evaluate( () => { window.worldDriveCapture.step(); } );
		if ( take.place ) await page.evaluate( w => window.drive.ballRoll.place( w ), take.place );
		const dir = path.join( outDir, `clip-${ i }` );
		fs.mkdirSync( dir, { recursive: true } );
		const frames = Math.round( take.seconds * FPS );
		const events = ( take.keys || [] ).map( ( [ t, a, k ] ) => [ Math.round( t * FPS ), a, k ] ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
		let next = 0;
		for ( let f = 0; f < frames; f ++ ) {

			while ( next < events.length && events[ next ][ 0 ] <= f ) {

				const [ , a, k ] = events[ next ++ ];
				await ( a === 'down' ? page.keyboard.down( k ) : page.keyboard.up( k ) );

			}

			await page.evaluate( () => { window.worldDriveCapture.step(); } );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 88, timeout: 60000 } );

		}

		for ( const k of [ 'w', 'a', 'd', 's', 'Shift', 'Space' ] ) await page.keyboard.up( k );
		const s = await page.evaluate( () => { const st = window.drive.ballRoll.state; return { ball: st.ball?.p, score: st.score ?? null, goals: st.goals ?? null }; } );
		log( `take ${ i }: ${ frames } frames`, JSON.stringify( s ) );
		clips.push( { spot: 'ceres-arena', place: 'Ceres', frames, credit: await page.evaluate( () => window.worldDriveCapture.credit() ) } );
		await page.evaluate( () => window.worldDriveCapture.stop() );
		await page.waitForTimeout( 3000 );

	}

	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.message );
	process.exit( 1 );

} );

// Record driving into a dust devil on Mars, frame by frame on a fake clock.
// Usage: node tools/capture_devil.js <outDir> [spot or "lat, lon"] [seconds=6]   env: RIDE, SCOUT=n, FROM=s (record from then on), DEVILS=[[away m, degrees off ahead, radius, height]..], STORM=0..1, KEYS=json
const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );
const [ outDir, SPOT = 'Bradbury Landing', secondsArg = '6' ] = process.argv.slice( 2 );
const FPS = 30, BASE = process.env.BASE || 'http://localhost:5199', SCOUT = Number( process.env.SCOUT || 0 );
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );
( async () => {

	const { pickWorld } = await import( path.resolve( __dirname, '../../Neptune-digital-twin/scripts/worlds-ui.mjs' ) );
	const dir = path.join( outDir, 'clip-0' );
	fs.rmSync( dir, { recursive: true, force: true } );
	fs.mkdirSync( dir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader' ] } );
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: SCOUT ? 0.7 : 2 } );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.addInitScript( ride => {

		localStorage.setItem( 'world-drive.vehicle', ride );
		localStorage.setItem( 'world-drive.pads', 'off' );
		localStorage.setItem( 'world-drive.tricks', 'on' );
		const realRAF = window.requestAnimationFrame.bind( window ), realNow = performance.now.bind( performance );
		let manual = false, T = 0, q = [];
		performance.now = () => manual ? T : realNow();
		window.requestAnimationFrame = cb => { if ( ! manual ) return realRAF( t => manual ? q.push( cb ) : cb( t ) ); q.push( cb ); return q.length; };
		window.__cap = { start() { T = realNow(); manual = true; }, step( dt ) { T += dt * 1000; const c = q; q = []; for ( const f of c ) f( T ); return c.length; } };

	}, process.env.RIDE || 'dune-buggy' );
	await page.route( /^https?:\/\/(?!localhost|127\.0\.0\.1)/, r => r.abort() );
	await page.route( '**/api/**', r => r.fulfill( { status: 204, body: '' } ) );
	await page.goto( `${ BASE }/?pro=1&feats=all` );
	await page.addStyleTag( { content: '#notice{display:none!important}' } );
	await page.waitForFunction( () => window.drive?.mode === 'globe', null, { timeout: 120000, polling: 300 } );
	await pickWorld( page, 'mars' );
	await page.waitForFunction( () => window.drive.world === 'mars' && ! window.drive.globe.flight, null, { timeout: 120000, polling: 300 } );
	if ( /^-?[\d.]+, ?-?[\d.]+$/.test( SPOT ) ) {

		const search = page.locator( '#globe-ui .search input' );
		await search.fill( SPOT );
		await search.press( 'Enter' );

	} else await page.locator( '#globe-ui .spots button', { hasText: SPOT } ).click( { force: true } );
	await page.waitForFunction( () => ! window.drive.globe.flight, null, { timeout: 60000, polling: 300 } );
	await page.locator( '.pin-card .go' ).click( { force: true } );
	await page.waitForFunction( () => window.drive.mode === 'driving', null, { timeout: 240000, polling: 300 } );
	await page.evaluate( () => window.drive.renderer.domElement.classList.add( 'reel-view' ) );
	await page.addStyleTag( { content: 'body *:not(.reel-view):not(#moon-credit):not(#moon-credit *){visibility:hidden!important}.reel-view{visibility:visible!important}' } );
	await page.waitForTimeout( SCOUT ? 6000 : 12000 );
	await page.evaluate( ( { storm, devils } ) => {

		const { driver, marsWeather } = window.drive, R = 3389500 * Math.PI / 180, h = driver.heading * Math.PI / 180;
		// Three devils fixed on the ground ahead: the first one's driven right through.
		let made = null;
		const list = devils;
		marsWeather.force( { storm, devils: car => {

			made ??= list.map( ( [ away, off, radius, height ], n ) => { const a = h + off * Math.PI / 180; return { id: `reel-${ n }`, lat: car.lat + away * Math.cos( a ) / R, lon: car.lon + away * Math.sin( a ) / ( R * Math.cos( car.lat * Math.PI / 180 ) ), radius, height, strength: 1, spin: n % 2 ? 1 : - 1, age: 0.5 }; } );
			return made.map( d => ( { ...d, away: Math.hypot( ( d.lat - car.lat ) * R, ( d.lon - car.lon ) * R * Math.cos( car.lat * Math.PI / 180 ) ) } ) );

		} } );
		window.__cap.start();

	}, { storm: Number( process.env.STORM ?? 0 ), devils: JSON.parse( process.env.DEVILS || '[[95,0,16,800],[330,16,26,1300],[700,-14,34,1600]]' ) } );
	for ( let i = 0; i < 60; i ++ ) await page.evaluate( () => window.__cap.step( 1 / 30 ) );
	const frames = Math.round( Number( secondsArg ) * FPS );
	const ev = JSON.parse( process.env.KEYS || '[[0,"down","w"],[0,"down","Shift"],[3.4,"down","Space"],[3.6,"up","Space"]]' );
	let e = 0, k = 0;
	const vs = [], t0 = Date.now();
	for ( let f = 0; f < frames; f ++ ) {

		while ( e < ev.length && ev[ e ][ 0 ] * FPS <= f + 0.01 ) { const [ , kind, key ] = ev[ e ++ ]; await page.keyboard[ kind ]( key ); }
		const v = await page.evaluate( () => { window.__cap.step( 1 / 30 ); const d = window.drive.driver; return `${ d.speed.toFixed( 0 ) }${ d.grounded ? '' : '^' }`; } );
		if ( f % 15 === 0 ) vs.push( v );
		if ( SCOUT ? f % SCOUT === 0 : f >= Number( process.env.FROM ?? 0 ) * FPS ) await page.screenshot( { path: path.join( dir, `${ String( k ++ ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 90000 } );

	}
	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips: [ { spot: 'mars', place: 'Mars', frames, credit: '' } ] } ) );
	log( 'done', frames, `${ Math.round( ( Date.now() - t0 ) / 1000 ) } s`, vs.join( ' ' ) );
	await browser.close();

} )().catch( e => { console.error( e ); process.exit( 1 ); } );

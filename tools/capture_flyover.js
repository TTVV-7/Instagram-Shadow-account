// City Drive from the air: stills to pick the best view (SCOUT=1), or a flyover recorded frame by frame.
// Usage: node tools/capture_flyover.js <plan.json> <outDir> [id,id...]
// plan: { "views": [ { "id", "city": "vancouver" | "place": [lat,lon], "name", "at": [lat,lon] (looked at),
//   "from": [bearing0, bearing1] (where the camera stands, degrees), "dist": [m0, m1], "up": [m0, m1],
//   "lookUp": m, "draw": [from s, to s], "weather": "clear"|"rain"|"storm"|"snow"|"fog", "time": hour, "seconds" } ] }
const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );
const [ planFile, outDir, only ] = process.argv.slice( 2 );
const plan = JSON.parse( fs.readFileSync( planFile ) );
const FPS = 30, BASE = process.env.BASE || 'http://localhost:5199', SCOUT = !! process.env.SCOUT;
const HIDE = 'body>*:not(#app):not(#hud):not(#credit),#app>*:not(canvas),.dhud-cluster,.drive-hud,.drive-hint,.steer-stick,#hud>*:not(#credit){display:none!important}#credit,#credit .credit-chip{font-size:9px!important}';
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );

( async () => {

	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	// One page per city: loading it takes a minute, moving round in it doesn't.
	let page = null, url = null;
	for ( const v of plan.views.filter( v => ! only || only.split( ',' ).includes( v.id ) ) ) {

		const next = v.city ? `${ BASE }/city/?pro=1&feats=all&city=${ v.city }` : `${ BASE }/city/?pro=1&feats=all&place=${ v.place.join( ',' ) }&name=${ encodeURIComponent( v.name ) }`;
		if ( next !== url ) {

		await page?.close();
		url = next;
		page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: SCOUT ? 0.6 : 2 } );
		await page.addInitScript( () => { try { localStorage.setItem( 'world-drive.gold-streets', 'off' ); } catch {} } );
		page.on( 'pageerror', e => log( 'pageerror', e.message ) );
		await page.addInitScript( () => {

			const realRAF = window.requestAnimationFrame.bind( window ), realNow = performance.now.bind( performance );
			let manual = false, T = 0, q = [];
			performance.now = () => manual ? T : realNow();
			window.requestAnimationFrame = cb => { if ( ! manual ) return realRAF( t => manual ? q.push( cb ) : cb( t ) ); q.push( cb ); return q.length; };
			window.__cap = { start() { if ( ! manual ) { T = realNow(); manual = true; } }, step( dt ) { T += dt * 1000; const c = q; q = []; for ( const f of c ) f( T ); } };

		} );
		await page.route( '**/challenges.cloudflare.com/**', r => r.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile={render(){},reset(){},getResponse(){return "x"}}' } ) );
		await page.goto( url );
		await page.waitForFunction( () => window.cityDrive?.city && ! document.getElementById( 'menu' ).hidden, null, { timeout: 900000, polling: 500 } );
		await page.addStyleTag( { content: HIDE } );
		await page.evaluate( () => {

			const c = window.cityDrive, draw = c.renderer.render.bind( c.renderer );
			c.renderer.render = ( ...a ) => {

				if ( ! window.__draw ) return;
				const k = window.__cam;
				if ( k && a[ 1 ] === c.camera ) {

					c.camera.position.set( - k[ 0 ], k[ 2 ], k[ 1 ] ); c.camera.lookAt( - k[ 3 ], k[ 5 ], k[ 4 ] );
					c.camera.far = 30000; c.camera.updateProjectionMatrix(); c.camera.updateMatrixWorld();
					c.sky?.dome?.position.copy( c.camera.position );

				}

				draw( ...a );

			};

		} );

		}
		const at = await page.evaluate( ( { at, weather, time } ) => {

			const c = window.cityDrive, { data } = c.city;
			window.__draw = false;
			const e = ( at[ 1 ] - data.origin[ 1 ] ) * 111320 * Math.cos( data.origin[ 0 ] * Math.PI / 180 ), n = ( at[ 0 ] - data.origin[ 0 ] ) * 110574;
			c.driveAt( e, n, 0 );
			c.daytime.hold( time ?? 14.9 );
			c.weather.pick( weather ?? 'clear' );
			return { e, n };

		}, v );
		const cam = k => {

			const s = k * k * ( 3 - 2 * k ) * 0.35 + k * 0.65, mix = ( [ a, b ] ) => a + ( b - a ) * s;
			const br = mix( v.from ) * Math.PI / 180, d = mix( v.dist );
			return [ at.e + Math.sin( br ) * d, at.n + Math.cos( br ) * d, mix( v.up ), at.e, at.n, v.lookUp ?? 20 ];

		};
		// Let everything round the spot load in real time, the camera already there.
		await page.evaluate( c => { window.__cam = c; }, cam( 0 ) );
		await page.waitForTimeout( 8000 );
		await page.evaluate( () => { window.__cap.start(); window.cityDrive.weather.settle?.(); } );
		for ( let i = 0; i < 60; i ++ ) await page.evaluate( () => window.__cap.step( 1 / 30 ) );
		await page.waitForTimeout( 4000 );
		const dir = path.join( outDir, v.id );
		fs.mkdirSync( dir, { recursive: true } );
		const frames = SCOUT ? 3 : Math.round( v.seconds * FPS ), t0 = Date.now();
		// "draw": [from, to] seconds: the same move, only this part recorded (to cut between weathers).
		const [ a, b ] = SCOUT || ! v.draw ? [ 0, Infinity ] : v.draw;
		for ( let f = 0; f < frames; f ++ ) {

			if ( f < Math.round( a * FPS ) || f >= b * FPS ) continue;

			const k = frames > 1 ? f / ( frames - 1 ) : 0;
			await page.evaluate( c => { window.__cam = c; window.__draw = true; window.__cap.step( 1 / 30 ); }, cam( k ) );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 120000 } );

		}

		log( v.id, frames, 'frames', Math.round( ( Date.now() - t0 ) / 1000 ), 's' );

	}

	await browser.close();

} )().catch( e => { console.error( e ); process.exit( 1 ); } );

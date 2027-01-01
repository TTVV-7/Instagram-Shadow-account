// capture_hero.js: capture_flyover with keyed camera moves (dives, rolls, fly-throughs), pins tracked in 3D
// and a sky matte pass. view: "keys": [[t, bearing, dist, up, lookUp, roll deg, fov]] or "eye": [[t, e, n, up,
// lookE, lookN, lookUp, roll, fov]] (metres from "at"), "pins": [[name, lat, lon, height]], "matte": true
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
					c.camera.rotateZ( ( k[ 6 ] || 0 ) * Math.PI / 180 ); c.camera.fov = k[ 7 ] || 60;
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
		// Catmull-Rom through the keys, so the move has no corners.
		const spline = ( keys, t ) => {

			let i = 0;
			while ( i < keys.length - 2 && t > keys[ i + 1 ][ 0 ] ) i ++;
			const p1 = keys[ i ], p2 = keys[ i + 1 ], p0 = keys[ i - 1 ] ?? p1, p3 = keys[ i + 2 ] ?? p2;
			const h = p2[ 0 ] - p1[ 0 ] || 1, u = Math.max( 0, Math.min( 1, ( t - p1[ 0 ] ) / h ) ), u2 = u * u, u3 = u2 * u;
			return p1.slice( 1 ).map( ( _, j ) => {

				const k = j + 1;
				const m1 = p0 === p1 ? 0 : ( p2[ k ] - p0[ k ] ) / ( p2[ 0 ] - p0[ 0 ] ) * h;
				const m2 = p3 === p2 ? 0 : ( p3[ k ] - p1[ k ] ) / ( p3[ 0 ] - p1[ 0 ] ) * h;
				return ( 2 * u3 - 3 * u2 + 1 ) * p1[ k ] + ( u3 - 2 * u2 + u ) * m1 + ( - 2 * u3 + 3 * u2 ) * p2[ k ] + ( u3 - u2 ) * m2;

			} );

		};
		const cam = t => {

			if ( v.eye ) { const [ e, n, up, le, ln, lu, roll, fov ] = spline( v.eye, t ); return [ at.e + e, at.n + n, up, at.e + le, at.n + ln, lu, roll, fov ]; }
			const [ br, d, up, lu, roll, fov ] = spline( v.keys, t ), r = br * Math.PI / 180;
			return [ at.e + Math.sin( r ) * d, at.n + Math.cos( r ) * d, up, at.e, at.n, lu, roll, fov ];

		};
		const pins = await page.evaluate( list => {

			const { data } = window.cityDrive.city;
			return ( list ?? [] ).map( ( [ name, lat, lon, h ] ) => [ name, ( lon - data.origin[ 1 ] ) * 111320 * Math.cos( data.origin[ 0 ] * Math.PI / 180 ), ( lat - data.origin[ 0 ] ) * 110574, h ] );

		}, v.pins );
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
		const meta = {};
		for ( let f = 0; f < frames; f ++ ) {

			if ( f < Math.round( a * FPS ) || f >= b * FPS ) continue;

			const t = SCOUT ? v.seconds * f / 2 : f / FPS;
			const name = String( f ).padStart( 5, '0' );
			await page.evaluate( c => { window.__cam = c; window.__draw = true; window.__cap.step( 1 / 30 ); }, cam( t ) );
			await page.screenshot( { path: path.join( dir, `${ name }.jpg` ), quality: 92, timeout: 120000 } );
			if ( pins.length ) meta[ name ] = await page.evaluate( pins => {

				const c = window.cityDrive.camera;
				return Object.fromEntries( pins.map( ( [ n, e, north, h ] ) => {

					const p = c.position.clone().set( - e, h, north ).project( c );
					return [ n, p.z < 1 ? [ ( p.x + 1 ) / 2, ( 1 - p.y ) / 2 ] : null ];

				} ) );

			}, pins );
			if ( v.matte ) {

				// The same instant again with the sky painted one flat colour.
				await page.evaluate( () => {

					const m = window.cityDrive.sky.dome.material;
					window.__frag = m.fragmentShader;
					m.fragmentShader = 'void main() { gl_FragColor = vec4( 1.0, 0.0, 1.0, 1.0 ); }';
					m.needsUpdate = true;
					window.__cap.step( 0 );

				} );
				await page.screenshot( { path: path.join( dir, `${ name }.matte.png` ), timeout: 120000 } );
				await page.evaluate( () => { const m = window.cityDrive.sky.dome.material; m.fragmentShader = window.__frag; m.needsUpdate = true; } );

			}

		}

		fs.writeFileSync( path.join( dir, 'pins.json' ), JSON.stringify( meta ) );
		log( v.id, frames, 'frames', Math.round( ( Date.now() - t0 ) / 1000 ), 's' );

	}

	await browser.close();

} )().catch( e => { console.error( e ); process.exit( 1 ); } );

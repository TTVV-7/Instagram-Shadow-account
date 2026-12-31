// Record several City Drive shots of one place from one page load, frame by frame on a fake clock.
// Usage: node tools/capture_city_shots.js <plan.json> <outDir> [shot,shot...]
// env: SCOUT=n (draw only every nth frame, small: quick look), BASE, DPR=2, CSS (extra css)
// plan: { "place": [lat, lon], "name": "Seattle", "shots": [ { "id", "at": [lat, lon], "heading": deg,
//   "ramp": m (start this far back from the stunt ramp nearest "at", lined up; "nth" the next ones),
//   "snap": true (nearest street, the way along it nearest to heading), "ride", "time": hour, "weather": "snow",
//   "seconds", "settle": s, "heat": points at the start, "follow": s (steer along the streets this long; a number of s),
//   "path": "track.json" (a track an earlier recording left: the ride is put along it frame by frame, so an older
//   version of the game films the very same drive, for a before and after),
//   "cam": [ [ t, east, north, up, looking at east, north, up ] ... ] (a camera of its own, from the air say, eased
//   between; metres from the place's middle),
//   "draw": [ from s, to s ] (only this part is recorded), "look": [ [ t, yaw ] ... ], "keys": [ [ t, "down"|"up"|"tap", key ] ... ] } ] }
const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );
const [ planFile, outDir, only ] = process.argv.slice( 2 );
const plan = JSON.parse( fs.readFileSync( planFile ) );
const FPS = 30, BASE = process.env.BASE || 'http://localhost:5199', SCOUT = Number( process.env.SCOUT || 0 );
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );
const HIDE = 'body>*:not(#app):not(#hud):not(#credit),#app>*:not(canvas),.dhud-cluster,.drive-hud,.drive-hint,.steer-stick,#hud>*:not(#credit){display:none!important}#credit,#credit .credit-chip{font-size:9px!important}';

// The free look (the game's own drag to look): [ [ t, yaw degrees ] ... ], eased between; null = left alone.
const camAt = ( keys, t ) => {

	if ( ! keys ) return null;
	let a = keys[ 0 ];
	for ( const b of keys ) { if ( b[ 0 ] > t ) { const k = Math.max( 0, ( t - a[ 0 ] ) / ( b[ 0 ] - a[ 0 ] || 1 ) ); return a.slice( 1 ).map( ( v, i ) => v + ( b[ i + 1 ] - v ) * k ); } a = b; }
	return a.slice( 1 );

};
const lookAt = ( keys, t ) => {

	if ( ! keys ) return null;
	let a = keys[ 0 ];
	for ( const b of keys ) { if ( b[ 0 ] > t ) { const k = Math.max( 0, ( t - a[ 0 ] ) / ( b[ 0 ] - a[ 0 ] || 1 ) ); return a[ 1 ] + ( b[ 1 ] - a[ 1 ] ) * k * k * ( 3 - 2 * k ); } a = b; }
	return a[ 1 ];

};

( async () => {

	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: SCOUT ? 0.7 : Number( process.env.DPR ?? 2 ) } );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.addInitScript( () => {

		try { localStorage.setItem( 'world-drive.tricks', 'on' ); localStorage.setItem( 'world-drive.gold-streets', 'off' ); } catch {}
		let s = 12345;
		Math.random = () => ( s = ( s * 16807 ) % 2147483647 ) / 2147483647;
		const realRAF = window.requestAnimationFrame.bind( window ), realNow = performance.now.bind( performance );
		let manual = false, T = 0, q = [];
		performance.now = () => manual ? T : realNow();
		window.requestAnimationFrame = cb => {

			if ( ! manual ) return realRAF( t => manual ? q.push( cb ) : cb( t ) );
			q.push( cb );
			return q.length;

		};
		window.__cap = {
			seed( n ) { s = n; },
			start() { if ( ! manual ) { T = realNow(); manual = true; } },
			step( dt ) { T += dt * 1000; const c = q; q = []; for ( const f of c ) f( T ); return c.length; },
		};

	} );
	await page.route( '**/challenges.cloudflare.com/**', r => r.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile={render(){},reset(){},getResponse(){return "x"}}' } ) );
	// plan.city: one of the listed cities (its own ramps and dive site), in place of plan.place.
	await page.goto( plan.city ? `${ BASE }/city/?pro=1&feats=all&city=${ plan.city }${ plan.query ?? '' }` : `${ BASE }/city/?pro=1&feats=all&place=${ plan.place.join( ',' ) }&name=${ encodeURIComponent( plan.name ) }${ plan.query ?? '' }` );
	await page.waitForFunction( () => window.cityDrive?.city && ! document.getElementById( 'menu' ).hidden, null, { timeout: 900000, polling: 500 } );
	log( plan.name, 'built' );
	await page.addStyleTag( { content: HIDE + ( process.env.CSS ?? '' ) } );
	await page.evaluate( () => {

		const { renderer } = window.cityDrive, draw = renderer.render.bind( renderer );
		window.__draw = true;
		renderer.render = ( ...a ) => {

			if ( ! window.__draw ) return;
			const c = window.__cam, cam = window.cityDrive.camera;
			if ( c && a[ 1 ] === cam ) { cam.position.set( - c[ 0 ], c[ 2 ], c[ 1 ] ); cam.lookAt( - c[ 3 ], c[ 5 ], c[ 4 ] ); cam.updateMatrixWorld(); window.cityDrive.sky?.dome?.position.copy( cam.position ); }
			draw( ...a );

		};
		const { data } = window.cityDrive.city;
		window.__en = ( [ lat, lon ] ) => [ ( lon - data.origin[ 1 ] ) * 111320 * Math.cos( data.origin[ 0 ] * Math.PI / 180 ), ( lat - data.origin[ 0 ] ) * 110574 ];
		// The nearest street point, and the way along it nearest to `want` (degrees), as { e, n, h }.
		window.__street = ( e, n, want, reach = 80 ) => {

			let best = null;
			for ( const road of data.roads ) {

				if ( road[ 2 ] === 'path' || road[ 1 ] < 5 ) continue;
				const l = road[ 0 ];
				for ( let i = 2; i < l.length; i += 2 ) {

					const ax = l[ i - 2 ] / 10, ay = l[ i - 1 ] / 10, dx = l[ i ] / 10 - ax, dy = l[ i + 1 ] / 10 - ay, len = Math.hypot( dx, dy );
					if ( len < 1 ) continue;
					const t = Math.max( 0, Math.min( 1, ( ( e - ax ) * dx + ( n - ay ) * dy ) / len / len ) );
					const x = ax + dx * t, y = ay + dy * t, d = Math.hypot( x - e, y - n );
					let h = Math.atan2( dx, dy ) * 180 / Math.PI, off = Math.abs( ( ( h - want + 540 ) % 360 ) - 180 );
					if ( off > 90 ) { h += 180; off = 180 - off; }
					const cost = d + off * 0.4;
					if ( d < reach && ( ! best || cost < best.cost ) ) best = { cost, e: x, n: y, h: ( h + 360 ) % 360, width: road[ 1 ] };

				}

			}

			return best;

		};

	} );
	const rides = await page.evaluate( () => [ ...document.querySelectorAll( '#ride option' ) ].map( o => o.value ) );
	log( 'rides', rides.join( ' ' ) );
	for ( const shot of plan.shots.filter( s => ! only || only.split( ',' ).includes( s.id ) ) ) {

		const dir = path.join( outDir, shot.id, 'clip-0' );
		fs.rmSync( dir, { recursive: true, force: true } );
		fs.mkdirSync( dir, { recursive: true } );
		const ride = rides.includes( shot.ride ) ? shot.ride : 'monster-truck';
		await page.evaluate( r => { document.getElementById( 'ride' ).value = r; window.cityDrive.chase.reset(); }, ride );
		const put = await page.evaluate( ( { at, en, heading, snap, turn, ramp, nth } ) => {

			let [ e, n ] = en ?? window.__en( at ), h = heading;
			// "ramp": how far back (m) from the stunt ramp nearest `at` to start, lined up with it.
			if ( ramp ) {

				const spots = window.cityDrive.city.stunts.spots.filter( s => s.where !== 'pier' ).sort( ( a, b ) => Math.hypot( a.e - e, a.n - n ) - Math.hypot( b.e - e, b.n - n ) );
				const r = spots[ nth ?? 0 ], deg = r.heading * 180 / Math.PI;
				e = r.e - Math.sin( r.heading ) * ramp; n = r.n - Math.cos( r.heading ) * ramp;
				window.cityDrive.driveAt( e, n, deg );
				return { e, n, h: deg, ramp: [ r.e, r.n, r.where ], away: Math.round( Math.hypot( r.e - window.__en( at )[ 0 ], r.n - window.__en( at )[ 1 ] ) ) };

			}

			const s = snap ? window.__street( e, n, h ) : null;
			if ( s ) ( { e, n, h } = s );
			h += turn ?? 0;
			window.cityDrive.driveAt( e, n, h );
			return { e, n, h };

		}, shot );
		await page.waitForFunction( () => window.cityDrive.driver.active, null, { timeout: 120000, polling: 200 } );
		// "ground": the camera's heights are above the ground under what it looks at, not from the sea.
		if ( shot.cam && shot.ground ) { const hs = await page.evaluate( c => c.map( k => window.cityDrive.city.heightAt( k[ 4 ], k[ 5 ] ) ), shot.cam ); shot.cam = shot.cam.map( ( k, i ) => [ k[ 0 ], k[ 1 ], k[ 2 ], k[ 3 ] + hs[ i ], k[ 4 ], k[ 5 ], k[ 6 ] + hs[ i ] ] ); }
		await page.evaluate( ( { time, weather } ) => {

			const c = window.cityDrive;
			c.daytime.hold( time ?? 14.9 );
			c.weather.pick( weather ?? 'clear' );

		}, shot );
		// Everything near the start loads in real time (not drawn), then the clock's ours.
		await page.evaluate( () => { window.__draw = false; } );
		await page.waitForTimeout( 6000 );
		await page.evaluate( seed => { window.__cap.start(); window.__cap.seed( seed ); window.cityDrive.weather.settle?.(); }, shot.seed ?? 7 );
		for ( let i = 0; i < Math.round( ( shot.settle ?? 2 ) * FPS ); i ++ ) await page.evaluate( () => window.__cap.step( 1 / 30 ) );
		await page.waitForTimeout( 1500 );
		log( shot.id, ride, 'at', JSON.stringify( put ) );
		const frames = Math.round( shot.seconds * FPS );
		const ev = ( shot.keys ?? [ [ 0, 'down', 'w' ], [ 0, 'down', 'Shift' ] ] ).flatMap( ( [ t, kind, key ] ) => kind === 'tap' ? [ [ t, 'down', key ], [ t + 0.17, 'up', key ] ] : [ [ t, kind, key ] ] ).sort( ( a, b ) => a[ 0 ] - b[ 0 ] );
		const held = new Set();
		const press = async ( key, down ) => { if ( held.has( key ) === down ) return; down ? held.add( key ) : held.delete( key ); await page.keyboard[ down ? 'down' : 'up' ]( key ); };
		if ( shot.heat ) await page.evaluate( p => window.cityDrive.chase.heat( p ), shot.heat );
		const t0 = Date.now(), track = [], path_ = shot.path ? JSON.parse( fs.readFileSync( shot.path ) ) : null;
		let e = 0, k = 0;
		for ( let f = 0; f < frames; f ++ ) {

			while ( e < ev.length && ev[ e ][ 0 ] * FPS <= f + 0.01 ) { const [ , kind, key ] = ev[ e ++ ]; await press( key, kind === 'down' ); }
			const [ from, to ] = shot.draw ?? [ 0, Infinity ];
			const draws = SCOUT ? f % SCOUT === 0 : f >= from * FPS && f < to * FPS;
			const now = await page.evaluate( ( { follow, draws, yaw, pitch, put, cam } ) => {

				window.__cam = cam;

				const d = window.cityDrive.driver;
				if ( yaw !== null ) { d.look.yaw = yaw; d.look.pitch = pitch; }
				if ( put ) Object.assign( d, { east: put.e, north: put.n, heading: put.h, course: put.h, view: put.h, speed: put.v } );
				let steer = 0;
				if ( follow ) {

					// Aim at the street a little way ahead of the ride.
					const deg = 180 / Math.PI, h = d.heading * ( Math.abs( d.heading ) > 7 ? 1 : deg );
					const look = 8 + Math.abs( d.speed ) * 0.45;
					const s = window.__street( d.east + Math.sin( h / deg ) * look, d.north + Math.cos( h / deg ) * look, h, 40 );
					if ( s ) {

						const want = Math.atan2( s.e - d.east, s.n - d.north ) * deg;
						const off = ( ( want - h + 540 ) % 360 + 360 ) % 360 - 180;
						steer = off > 2.5 ? 1 : off < - 2.5 ? - 1 : 0;

					}

				}

				window.__draw = draws;
				window.__cap.step( 1 / 30 );
				return { steer, e: + d.east.toFixed( 2 ), n: + d.north.toFixed( 2 ), y: + ( d.y ?? 0 ).toFixed( 1 ), v: + d.speed.toFixed( 1 ), h: d.heading, g: d.grounded, cops: window.cityDrive.chase.cars.length, near: Math.min( 999, ...window.cityDrive.chase.cars.map( c => Math.round( Math.hypot( c.e - d.east, c.n - d.north ) ) ) ) };

			}, { follow: f / FPS < ( shot.follow ?? 0 ), draws, yaw: lookAt( shot.look, f / FPS ), pitch: shot.pitch ?? 0, put: path_ ? path_[ Math.max( 0, Math.min( f, path_.length ) - 1 ) ] : null, cam: camAt( shot.cam, f / FPS ) } );
			if ( f / FPS < ( shot.follow ?? 0 ) ) { await press( 'd', now.steer > 0 ); await press( 'a', now.steer < 0 ); } else if ( shot.follow && f === Math.round( shot.follow * FPS ) ) { await press( 'a', false ); await press( 'd', false ); }
			track.push( now );
			if ( draws ) await page.screenshot( { path: path.join( dir, `${ String( k ++ ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 90000 } );

		}

		for ( const key of [ ...held ] ) await press( key, false );
		fs.writeFileSync( path.join( outDir, shot.id, 'track.json' ), JSON.stringify( track ) );
		fs.writeFileSync( path.join( outDir, shot.id, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips: [ { spot: 'city', place: plan.name, frames: k, credit: 'City Drive · © OpenStreetMap, Overture Maps' } ] } ) );
		log( `${ shot.id }: ${ frames } frames, ${ Math.round( ( Date.now() - t0 ) / 1000 ) } s; ` + track.filter( ( _, i ) => i % 15 === 0 ).map( p => `${ p.v }${ p.g ? '' : '^' }` ).join( ' ' ) + ` cops ${ track.filter( ( _, i ) => i % 15 === 0 ).map( p => p.near ).join( ' ' ) }` );

	}

	await browser.close();

} )().catch( e => { console.error( e ); process.exit( 1 ); } );

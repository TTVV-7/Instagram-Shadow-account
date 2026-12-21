// Record a City Drive beta (/city/?place=lat,lon) stunt clip, frame by frame on a fake clock.
// Usage: node tools/capture_city.js <outDir> <lat,lon> <heading> <name> [seconds=6] [seed=1]
// env: RIDE=monster-truck, STRAIGHT=s (boost straight first), BASE=http://localhost:5199, DPR=2, HIDE=1
const { chromium } = require( 'playwright' );
const fs = require( 'fs' );
const path = require( 'path' );
const [ outDir, ll, hdg = '0', name = 'Here', secondsArg = '6', seedArg = '1' ] = process.argv.slice( 2 );
const FPS = 30, BASE = process.env.BASE || 'http://localhost:5199';
let seed = Number( seedArg ) || 1;
const rand = () => ( seed = ( seed * 16807 ) % 2147483647 ) / 2147483647;
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );

function stuntScript( frames ) {

	const ev = [ [ 0, 'down', 'w' ], [ 0, 'down', 'Shift' ] ];
	let f = Math.round( FPS * ( Number( process.env.STRAIGHT ?? 0 ) + 0.3 + rand() * 0.4 ) );
	while ( f < frames - 10 ) {

		if ( rand() < 0.6 ) {

			const key = rand() < 0.5 ? 'a' : 'd', len = Math.round( FPS * ( 0.3 + rand() * 0.6 ) );
			ev.push( [ f, 'down', key ], [ f + len, 'up', key ] );
			f += len + Math.round( FPS * ( 0.2 + rand() * 0.4 ) );

		} else {

			ev.push( [ f, 'down', 'Space' ], [ f + 5, 'up', 'Space' ] );
			f += Math.round( FPS * ( 0.5 + rand() * 0.5 ) );

		}

	}
	return ev.sort( ( a, b ) => a[ 0 ] - b[ 0 ] );

}

( async () => {

	const dir = path.join( outDir, 'clip-0' );
	fs.rmSync( dir, { recursive: true, force: true } );
	fs.mkdirSync( dir, { recursive: true } );
	const browser = await chromium.launch( { args: [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ] } );
	const page = await browser.newPage( { viewport: { width: 540, height: 960 }, deviceScaleFactor: Number( process.env.DPR ?? 2 ) } );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	await page.addInitScript( ( ride ) => {

		try { localStorage.setItem( 'world-drive.tricks', 'on' ); localStorage.setItem( 'world-drive.vehicle', ride ); } catch {}
		const realRAF = window.requestAnimationFrame.bind( window ), realNow = performance.now.bind( performance );
		let manual = false, T = 0, q = [];
		performance.now = () => manual ? T : realNow();
		window.requestAnimationFrame = cb => {

			if ( ! manual ) return realRAF( t => manual ? q.push( cb ) : cb( t ) );
			q.push( cb );
			return q.length;

		};
		window.__cap = {
			start() { T = realNow(); manual = true; },
			step( dt ) { T += dt * 1000; const c = q; q = []; for ( const f of c ) f( T ); return c.length; },
		};

	}, process.env.RIDE || 'monster-truck' );
	const json = ( route, body ) => route.fulfill( { status: 200, contentType: 'application/json', body: JSON.stringify( body ) } );
	await page.route( '**/challenges.cloudflare.com/**', r => r.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile={render(){},reset(){},getResponse(){return "x"}}' } ) );
	const [ lat, lon ] = ll.split( ',' );
	const url = `${ BASE }/city/?pro=1&feats=all&place=${ lat },${ lon }&name=${ encodeURIComponent( name ) }${ process.env.NOAT ? "" : `&at=0,0,${ hdg }` }`;
	log( 'open', url );
	await page.goto( url );
	await page.waitForFunction( () => window.cityDrive?.city && ! document.getElementById( 'menu' ).hidden, null, { timeout: 600000 } );
	const rides = await page.evaluate( () => [ ...document.querySelectorAll( '#ride option' ) ].map( o => o.value ) );
	const want = process.env.RIDE || 'monster-truck';
	await page.selectOption( '#ride', rides.includes( want ) ? want : rides[ 0 ] );
	log( 'menu up; ride', rides.includes( want ) ? want : rides[ 0 ], 'of', rides.length );
	await page.evaluate( () => document.getElementById( 'go' ).click() );
	await page.waitForFunction( () => window.cityDrive.driver.active, null, { timeout: 120000 } );
	if ( process.env.HIDE_CSS ) await page.addStyleTag( { content: process.env.HIDE_CSS } );
	// Let things near the start settle in real time first.
	await page.waitForTimeout( 15000 );
	await page.screenshot( { path: path.join( outDir, 'start.jpg' ), quality: 85 } );
	await page.evaluate( () => window.__cap.start() );
	for ( let i = 0; i < 4; i ++ ) await page.evaluate( () => window.__cap.step( 0.001 ) );
	const frames = Math.round( Number( secondsArg ) * FPS );
	const ev = stuntScript( frames );
	let e = 0;
	const t0 = Date.now();
	for ( let f = 0; f < frames; f ++ ) {

		while ( e < ev.length && ev[ e ][ 0 ] <= f ) {

			const [ , kind, key ] = ev[ e ++ ];
			if ( kind === 'down' ) await page.keyboard.down( key ); else await page.keyboard.up( key );

		}
		await page.evaluate( () => window.__cap.step( 1 / 30 ) );
		await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 60000 } );

	}
	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ 540, 960 ], clips: [ { spot: 'city', place: name, frames, credit: 'City Drive beta · © OpenStreetMap, Overture Maps' } ] }, null, '\t' ) );
	log( `${ name }: ${ frames } frames, ${ Math.round( ( Date.now() - t0 ) / 1000 ) } s` );
	await browser.close();

} )().catch( e => { console.error( e ); process.exit( 1 ); } );

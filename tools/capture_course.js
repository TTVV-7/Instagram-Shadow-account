// Records a run of one of World Drive's flying courses (the Golden Gate's hoops: challenge-rules.js's
// FLIGHT_COURSES) for a Reel, the plane flown through every hoop by an autopilot that steers it at
// the next hoop each frame (heading eased, height eased), on the game's own clock (the capture
// hook's step), so the run is smooth however slowly software rendering draws it.
//
// The dev server has no Worker, so its answers are stubbed: /api/config (Maps on), /api/visit (the
// google_api key from the environment), /api/challenges (the course, as the Worker lists it), its
// board (`board` in the plan, else empty) and a posted time; the rest 404.
//
// Usage: node tools/capture_course.js <outDir> <plan.json>
// plan: { size, course: 'golden-gate', kmh, turn (deg/s), daylight (ISO time), board: [rows],
//   ui: true (all the UI) | 'hud' (the run's HUD alone: clock and hoop count) | false (canvas only),
//   ride (a vehicle id: the plane's body), shots: [ { name, from (the hoop index to start at: when it's next), near (m: and that close to it), fps (60 for slow motion), seconds, camera (shot spec or
//     null for the game's own chase), settle } ], finish: { seconds } (the finish card, UI shown) }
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
const KEY = process.env.google_api;
const log = ( ...a ) => console.log( new Date().toISOString().slice( 11, 19 ), ...a );
// Only the 3D picture (and the map's credit), or that and the run's own HUD.
const CANVAS_ONLY = `body * { visibility: hidden !important; } canvas, #attribution, #attribution *, #moon-credit, #moon-credit * { visibility: visible !important; }`;

( async () => {

	if ( ! KEY ) throw new Error( 'No google_api in the environment' );
	const { FLIGHT_COURSES, courseChallenge } = await import( path.join( NEPTUNE, 'src/drive-app/challenge-rules.js' ) );
	const course = FLIGHT_COURSES.find( c => c.id === ( plan.course ?? 'golden-gate' ) );
	const row = courseChallenge( course, Date.now() );
	const challenge = { id: 9001, period: 'course', key: row.period, world: row.world, kind: row.kind, place: row.place, region: row.region, route: course.route, startsAt: row.startsAt, endsAt: row.endsAt, total: ( plan.board ?? [] ).length, top: plan.board ?? [], race: null, me: null };
	fs.mkdirSync( outDir, { recursive: true } );
	const args = process.env.GPU ? [ '--ignore-gpu-blocklist', '--enable-gpu-rasterization' ] : [ '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist' ];
	const browser = await chromium.launch( { args } );
	const page = await browser.newPage( { viewport: { width: W, height: H } } );
	page.on( 'pageerror', e => log( 'pageerror', e.message ) );
	page.on( 'console', m => { if ( m.type() === 'error' ) log( 'console', m.text().slice( 0, 200 ) ); } );
	await page.addInitScript( ( [ daylight, ride ] ) => {

		try {

			localStorage.setItem( 'world-drive.tricks', 'off' );
			localStorage.setItem( 'world-drive.ghost', 'off' );
			if ( ride ) localStorage.setItem( 'world-drive.vehicle', ride );

		} catch {}
		if ( daylight ) window.worldDriveDaylightTest = { at: daylight };

	}, [ plan.daylight ?? null, plan.ride ?? null ] );
	const json = ( route, body, status = 200 ) => route.fulfill( { status, contentType: 'application/json', body: JSON.stringify( body ) } );
	await page.route( '**/api/**', async route => {

		if ( await liveFeed( route ) ) return;

		const url = new URL( route.request().url() );
		const p = url.pathname;
		if ( p === '/api/config' ) return json( route, { mapsOn: true } );
		if ( p === '/api/visit' ) return json( route, { mapsKey: KEY, left: 3, visit: 'reel' } );
		if ( p === '/api/challenges' ) return json( route, { now: Date.now(), challenges: [ challenge ] } );
		if ( p === '/api/challenges/board' ) return json( route, { challenge, rows: plan.board ?? [], total: ( plan.board ?? [] ).length } );
		if ( p === '/api/challenges/time' ) return json( route, { ok: true, rank: plan.rank ?? 1, best: true } );
		return route.fulfill( { status: 404, body: '' } );

	} );

	// Turnstile (the robot check) can't be reached from here: a stand-in that passes at once.
	await page.route( '**/challenges.cloudflare.com/**', route => route.fulfill( { status: 200, contentType: 'text/javascript', body: 'window.turnstile = { render( el, o ) { setTimeout( () => o.callback( "reel" ), 50 ); return 1; }, reset() {}, remove() {} };' } ) );
	await page.goto( `${ BASE }?pro=1&feats=all&worlds=0`, { waitUntil: 'load', timeout: 90000 } );
	await page.waitForFunction( () => window.drive?.openChallenges, null, { timeout: 180000 } ).catch( async err => {

		await page.screenshot( { path: path.join( outDir, 'debug-fail.jpg' ) } );
		log( 'page says:', ( await page.evaluate( () => document.body.innerText ) ).slice( 0, 400 ), 'drive:', await page.evaluate( () => Object.keys( window.drive ?? {} ).join( ',' ) ) );
		throw err;

	} );
	await page.waitForTimeout( 8000 );
	await page.evaluate( () => window.drive.openChallenges() );
	const start = page.locator( 'button.ch-start' ).first();
	await start.waitFor( { timeout: 60000 } );
	await start.click();
	log( 'start clicked' );
	// Dropped in: the run counting down.
	await page.waitForFunction( () => window.drive.challenges.run?.phase === 'countdown', null, { timeout: 240000 } );
	log( 'countdown' );
	// Tiles in at the start, in real time.
	await page.waitForTimeout( Number( plan.settle ?? 25 ) * 1000 );
	if ( process.env.DEBUG_SHOT ) await page.screenshot( { path: path.join( outDir, 'debug-start.jpg' ) } );

	await page.evaluate( ( [ kmh, turn ] ) => {

		// The autopilot: at the next hoop (or, close to it, the one after, so it's through it straight),
		// the heading turned at most `turn` deg/s, the height eased to the hoop's.
		window.reelPilot = dt => {

			const run = window.drive.challenges.run;
			const d = window.drive.driver;
			if ( ! run || run.phase !== 'racing' ) return null;
			const next = run.gates.findIndex( g => ! g.passed );
			if ( next < 0 ) return { next };
			const g = run.gates[ next ];
			const at = { x: - d.east, z: d.north };
			const dist = Math.hypot( g.x - at.x, g.z - at.z );
			// Through the hoop's middle: aim at a point just past it along its facing.
			const want = Math.atan2( - ( g.x - at.x ), g.z - at.z ) * 180 / Math.PI;
			let by = ( ( want - d.heading ) % 360 + 540 ) % 360 - 180;
			const most = turn * dt * ( dist < 120 ? 2 : 1 );
			by = Math.max( - most, Math.min( most, by ) );
			d.heading = d.course = ( d.heading + by + 360 ) % 360;
			d.steer = Math.max( - 1, Math.min( 1, - by / most ) ) * 0.6;
			const gy = g.y - ( d.height ?? 1.5 ) / 2;
			const k = Math.min( 1, dt * ( dist < 300 ? 2.5 : 0.8 ) );
			d.y += ( gy - d.y ) * k;
			d.vy = 0;
			d.speed = kmh / 3.6;
			return { next, dist };

		};

	}, [ plan.kmh ?? 300, plan.turn ?? 35 ] );

	const step = ms => page.evaluate( ms => {

		window.reelPilot?.( ms / 1000 );
		window.worldDriveCapture.step( ms );

	}, ms );
	const next = () => page.evaluate( () => {

		const run = window.drive.challenges.run;
		if ( ! run ) return null;
		const d = window.drive.driver;
		const next = run.gates.findIndex( g => ! g.passed );
		const g = run.gates[ next ];
		return { phase: run.phase, next, clock: run.clock, ms: run.ms, dist: g ? Math.hypot( g.x + d.east, g.z - d.north ) : null };

	} );
	await page.evaluate( () => window.worldDriveCapture.start() );
	if ( plan.ui !== true ) await page.addStyleTag( { content: CANVAS_ONLY + ( plan.ui === 'hud' ? ' .ch-hud, .ch-hud *, .ch-count { visibility: visible !important; }' : '' ) } );
	const ffSize = plan.ffSize ?? [ 270, 480 ];
	const clips = [];
	let n = 0;
	for ( const shot of plan.shots ) {

		// Fast on (small, in steps of the game's clock) to the hoop the shot starts at.
		await page.setViewportSize( { width: ffSize[ 0 ], height: ffSize[ 1 ] } );
		for ( let i = 0; i < 6000; i ++ ) {

			const s = await next();
			// (near: and within so many m of that hoop.)
			if ( s?.phase === 'racing' && ( s.next > shot.from || ( s.next === shot.from && ( shot.near === undefined || s.dist <= shot.near ) ) ) ) break;
			if ( s?.phase === 'done' ) break;
			await step( 1000 / FPS );
			if ( i % 60 === 0 ) await page.waitForTimeout( 300 );

		}

		log( `${ shot.name }: at hoop ${ ( await next() ).next }, clock ${ ( await next() ).clock.toFixed( 1 ) }` );
		await page.setViewportSize( { width: W, height: H } );
		await page.evaluate( s => window.worldDriveCapture.shot( s ), shot.camera ?? null );
		await step( 1000 / FPS );
		await page.waitForTimeout( Number( shot.settle ?? 10 ) * 1000 );
		// fps: frames a second of game time (60: half-speed slow motion played at 30).
		const fps = shot.fps ?? FPS;
		const frames = Math.round( shot.seconds * fps );
		const dir = path.join( outDir, `clip-${ n }` );
		fs.mkdirSync( dir, { recursive: true } );
		for ( let f = 0; f < frames; f ++ ) {

			await step( 1000 / fps );
			if ( shot.tilesEvery && f % shot.tilesEvery === 0 ) await page.waitForTimeout( 400 );
			await page.screenshot( { path: path.join( dir, `${ String( f ).padStart( 5, '0' ) }.jpg` ), quality: 92, timeout: 60000 } );

		}

		const credit = await page.evaluate( () => window.worldDriveCapture.credit() );
		clips.push( { name: shot.name, frames, fps, seconds: frames / fps, credit } );
		log( `${ shot.name }: ${ frames } frames, then`, JSON.stringify( await next() ) );
		n ++;

	}

	// On to the finish, and the finish card (the UI shown) as a still.
	if ( plan.finish ) {

		await page.setViewportSize( { width: ffSize[ 0 ], height: ffSize[ 1 ] } );
		for ( let i = 0; i < 9000; i ++ ) {

			const s = await next();
			if ( ! s || s.phase === 'done' ) break;
			await step( 1000 / FPS );
			if ( i % 60 === 0 ) await page.waitForTimeout( 300 );

		}

		const s = await next();
		log( 'finished', JSON.stringify( s ) );
		await page.setViewportSize( { width: W, height: H } );
		await page.addStyleTag( { content: 'body * { visibility: visible !important; }' } );
		await page.evaluate( () => window.worldDriveCapture.stop() );
		await page.waitForTimeout( 8000 );
		await page.screenshot( { path: path.join( outDir, 'finish.png' ) } );
		fs.writeFileSync( path.join( outDir, 'finish.json' ), JSON.stringify( s ) );

	}

	fs.writeFileSync( path.join( outDir, 'montage.json' ), JSON.stringify( { fps: FPS, size: [ W, H ], clips }, null, '\t' ) );
	await browser.close();

} )().catch( err => {

	console.error( 'FAIL', err.stack );
	process.exit( 1 );

} );

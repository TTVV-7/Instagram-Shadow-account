// The real game's live feeds for a recording on the dev server (which has no Worker): satellites,
// aurora, launches, quakes/storms (events), fires, Moon/Mars orbiters, sea ice and ships, answered
// by worlddrive.app's own Worker, so the globe and sky look as they do for players right now.
// Planes and weather stay pass-only there (they answer 204 without an account), so recordings keep
// their own answers for those. Usage: if ( await liveFeed( route ) ) return;  (in a page.route('**/api/**')).
const LIVE = process.env.LIVE_FEEDS_FROM ?? 'https://worlddrive.app';
const FEEDS = [ '/api/satellites', '/api/satellites/all', '/api/aurora', '/api/launches', '/api/events', '/api/fires', '/api/orbiters', '/api/seaice', '/api/ships' ];

async function liveFeed( route ) {

	if ( ! LIVE ) return false;
	const url = new URL( route.request().url() );
	if ( ! FEEDS.includes( url.pathname ) ) return false;
	try {

		const res = await fetch( LIVE + url.pathname + url.search, { headers: { Accept: 'application/json' } } );
		const body = Buffer.from( await res.arrayBuffer() );
		await route.fulfill( { status: res.status, contentType: res.headers.get( 'content-type' ) ?? 'application/json', body } );

	} catch {

		await route.fulfill( { status: 204, body: '' } );

	}

	return true;

}

module.exports = { liveFeed };

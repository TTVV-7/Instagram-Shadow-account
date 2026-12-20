# Reel · Sat Dec 19, 2026 (Vancouver) · World Drive · FORMAT B (A/B test) · Hong Kong + Venice hook, then plane, snow, Ceres ball arena
Account: @printyours.ca · Format: FORMAT B feature tour, Reel 1080x1920, 21.5 s (18.5 s of shots + 3 s animated end card). ElevenLabs "Luke - Upbeat Gaming Commentator" (XwoZPZxbynR76suxXMHd), eleven_v4, one take, split by its word timings so each name lands on its shot. Music seed 1219 + whooshes. All real in-game footage (Google 3D Earth, Ceres), no Blender. Map credit kept.
Variation: new landmark pair (Hong Kong's Victoria Harbour, Venice's St Mark's Square) and features not shown on the last B day (Dec 16 had globe pick, real airliner, waves, Moon base): car turning into a plane, weather (snowstorm), the rebuilt Ceres ball arena (PR 221/228/229). The latest Reel's comments named no place.
Status: POSTED Dec 19 (Vancouver) with Tom's yes (Claude's cut, the only cut) → https://www.instagram.com/reel/DhJ3PObge2o/ · YouTube Short https://www.youtube.com/watch?v=abx7VUnVDPU (public at 9:20 PM Vancouver). TikTok: not connected.

## Shots (all new clips, recorded tonight)
1. Hook 0.9 s: Venice, pickup thrown over the rooftops toward the lagoon (360 spin, big air) · cap/venice2 (45.43420,12.33640 hdg 95, seed 7)
2. Victoria Harbour, Hong Kong: wall bounce + 180 spin on the Tsim Sha Tsui promenade, island skyline behind · cap/hk3 (22.29360,114.17100 hdg 120, seed 17)
3. St Mark's Square, Venice: full boost at the Campanile, wall bounce · cap/venice3 (45.43405,12.33760 hdg 88, seed 9)
4. Car → plane over Victoria Harbour (PLANE=1: F, wings out, skyline) · cap/hkplane (22.29380,114.17150 hdg 200)
5. Times Square snowstorm (heavy snow via the new WEATHER= switch in capture_montage.js, muscle car, daytime) · cap/snow2
6. Ceres ball arena: hypercar from the kickoff, boost + jump, GOAL! · cap/ball take 0 (new tools/capture_ball.js)
7. Payoff: same St Mark's run, backflip off the Campanile, lands on its roof · cap/venice3
Dropped: Hong Kong Central x2 (one on a hillside with the HUD showing, one dark under walkways), Venice first take (HUD showing), Times Square snow at night (car stuck on debris), 2nd plane take (stuck among TST buildings), 2 staged ball takes (no goal).

## Caption
I turned the whole Earth into a driving game 🌍

Hong Kong, Venice… then turn your car into a plane, drive through a snowstorm in Times Square and score goals in a dome on Ceres.

Free in your browser, no download → worlddrive.app (link in bio)

What should I add next? 👇

Follow for a new place every day.

#worlddrive #indiegame #browsergame #googleearth #gamedev #hongkong #venice

## Voiceover
I turned the whole Earth into a driving game. Hong Kong... Venice... And it's not just driving. Turn your car into a plane. Drive through a snowstorm in New York. Score goals in a dome on Ceres. And it's all free, right in your browser.

## Skill checks (second opinion; task rules win)
- hookscore: "I turned the whole Earth into a driving game." 43 WEAK; alt "crash into any city on Earth" 46. Kept the Dec 16 B line.
- caption.py: first line 46 chars lands whole; flags 7 hashtags (task wants 6-8) and two asks.
- ig-human detect: VO 47.2 (flagged: even sentence rhythm), caption 71.2.
- beats.py: opening beat 4.0 s with both names; no word echo loop (the cut loops visually: hook and payoff are both Venice).

## Astra
Not signed in tonight: two device codes posted (00:05 and 00:20 UTC), both expired. Only Claude's cut.

## Tool changes (IG repo)
- capture_montage.js: HUD hidden with display:none (new HUD children set their own visibility, so the old visibility:hidden showed the speedometer, chips, XP bar); WEATHER='{...}' env for staged weather.
- capture_cinematic.js: DPR env.
- capture_ball.js (new): Ceres ball arena takes on the capture clock, optional ballRoll.place().

import json
F="/root/r/f/"
def c(d,start,sec,cap,place): return {"dir":F+d,"clip":0,"start":start,"seconds":sec,"caption":cap,"place":place}
A="Amalfi Coast · Italy"; B="Bolintin-Deal · Romania"
spec={"cuts":[c("furore/f2",0.2,2.6,"YOU ASKED.",A), c("fbr/fb",0.0,2.0,"FURORE|BRIDGE.",A), c("cliff/g1",0.3,1.8,"VERY BAD|DRIVING.","Amalfi cliff road"),
 c("sp/pc",0.2,2.0,"POSITANO.",A), c("sa/am",0.2,2.2,"AMALFI|CATHEDRAL.",A), c("bolintin/c2",0.4,1.8,"BOLINTIN-|DEAL.",B),
 c("sb/ch",0.0,2.5,"THE|CHURCH.",B), c("sb/th",0.6,1.5,"TOWN|HALL.",B), c("sb/ca",0.3,1.9,"CASTLE|HOUSE.",B), c("bolintin/c4",0.0,3.0,"YOUR TURN.",B)],
"chats":[{"from":0.0,"to":2.6,"who":"A COMMENT ON OUR REEL","text":"take the pickup to the Amalfi coast. very bad driving on cliff roads is what the people need 😂","y":1470,"type_seconds":0.5},
 {"from":10.6,"to":13.6,"who":"ANOTHER COMMENT","text":"Bolintin deal | Romania","y":1520,"type_seconds":0.4}],
"subs":[[2.7,4.4,"Cliff roads.",1640],[4.45,5.9,"Very bad driving, as ordered.",1640],[18.4,20.5,"Free, right in your browser.",1640],[21.0,22.9,"This is worlddrive.app.",1500]],
"voiceover":"/root/r/el/voiceover.mp3","voice_delay":0,"whooshes":True,"booms":[1.9,19.4],"music_seed":1226,
"end_seconds":4.5,"animated_end_card":True,"tagline":"Comment what you want to see next.","url_from":18.4}
json.dump(spec,open('/root/r/spec2.json','w'),indent=1,ensure_ascii=False)

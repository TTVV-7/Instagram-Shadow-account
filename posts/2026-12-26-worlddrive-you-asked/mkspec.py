import json
F="/root/r/f/"
def c(d,start,sec,cap,place): return {"dir":F+d,"clip":0,"start":start,"seconds":sec,"caption":cap,"place":place}
spec={"cuts":[c("furore/f2",0.2,3.4,"YOU ASKED.","Amalfi Coast · Italy"),
 c("cliff/g1",0.0,2.6,"VERY BAD|DRIVING.","Amalfi cliff road"),
 c("bolintin/c2",0.0,3.0,"BOLINTIN-|DEAL.","Romania"),
 c("sub/sub",0.4,2.4,"GO UNDER.","Vancouver harbour"),
 c("ny/fly",1.0,2.3,"TAKE OFF.","New York"),
 c("ny/rain",0.4,2.3,"RAIN AT|NIGHT.","Times Square"),
 c("bolintin/c4",0.0,3.2,"YOUR TURN.","Bolintin-Deal · Romania")],
"chats":[{"from":0.0,"to":3.4,"who":"A COMMENT ON OUR REEL","text":"take the pickup to the Amalfi coast. very bad driving on cliff roads is what the people need 😂","y":1470,"type_seconds":0.5},
 {"from":6.1,"to":8.9,"who":"ANOTHER COMMENT","text":"Bolintin deal | Romania","y":1520,"type_seconds":0.4}],
"subs":[[3.4,3.65,"Done.",1640],[3.7,5.5,"Very bad driving, as ordered.",1640],[8.95,9.3,"Done.",1640],[9.3,10.8,"You can dive under the sea.",1640],[11.5,12.5,"Take off.",1640],[13.8,15.4,"Or drive in the rain at night.",1640],[16.1,17.7,"It's free, right in your browser.",1640],[17.8,19.2,"This is worlddrive.app.",1500]],
"voiceover":"/root/r/vo/voiceover.mp3","voice_delay":0,"whooshes":True,"booms":[2.1,4.5,16.2],"music_seed":1226,
"end_seconds":3.8,"animated_end_card":True,"tagline":"Comment what you want to see next.","url_from":16.0}
json.dump(spec,open('/root/r/spec.json','w'),indent=1,ensure_ascii=False)

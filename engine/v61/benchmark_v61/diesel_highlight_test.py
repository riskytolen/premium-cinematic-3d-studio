from diesel59 import Scene,Image,np
from highlight61 import HighlightDirector,Cue
from pathlib import Path
import json
p=Path(__file__).parent;s=Scene();h=HighlightDirector({'piston':[s.piston],'crankshaft':[s.crank],'exhaust_valve':[s.valves[1][0]]},[Cue('piston',4.,4.5,'piston'),Cue('crankshaft',8.1,8.8,'poros engkol'),Cue('exhaust_valve',10.,10.8,'katup buang')]);out=[]
for name,t in [('piston',4.2),('crankshaft',8.4),('exhaust_valve',10.35)]:
 s.state(t);h.state(t,False);a=s.capture();h.state(t,True);b=s.capture();d=np.max(abs(a.astype('int16')-b.astype('int16')),axis=2);out.append({'target':name,'time':t,'changed_pixels':int((d>8).sum()),'active':h.state(t),'actor_count':len(h.registry[name]),'native':[1080,1920]});Image.fromarray(a).save(p/f'diesel_{name}_off.jpg',quality=94);Image.fromarray(b).save(p/f'diesel_{name}_on.jpg',quality=94)
 h.state(t,False);assert np.array_equal(a,s.capture())
(p/'Diesel_Highlight_Test.json').write_text(json.dumps({'cue_source':'manual demo timestamps, no narration','tests':out,'restore_exact':True},indent=2));print(out)

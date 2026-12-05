"""Conservative topic routing: hints only; no arbitrary asset generation."""
import re
PROFILES={
 'mechanical':{'terms':['roda gigi','gear','gearbox','mesin','mekanisme','motor'],'camera':[[[2.5,-6.7,10.3],[0,0,.6],43],[[3.8,-5.4,9.7],[0,.1,.72],42],[[4.8,-4.5,9.3],[0,.15,.82],41]],'motion':'counterrotating gears; illustrative geometry'},
 'anatomy':{'terms':['jantung','heart','anatomi','organ'],'camera':[[[2,-12.7,2.4],[0,0,.5],38],[[.2,-12.1,2],[0,0,.48],37],[[-2.2,-11.8,1.7],[0,0,.45],37]],'motion':'regional deformation; not clinical'},
 'architecture':{'terms':['gedung','bangunan','rumah','building','arsitektur','konstruksi'],'camera':[[[8,-12,9.2],[0,0,2.3],45],[[10,-10.8,8.7],[0,0,2.25],44],[[11.4,-8.8,8.2],[0,0,2.25],43]],'motion':'roof lowering'},
 'product':{'terms':['parfum','perfume','produk','product','botol'],'camera':[[[1.1,-9.2,3.4],[0,0,1.55],37],[[1.7,-8.4,3.1],[0,0,1.55],36],[[1.8,-8.0,2.8],[0,0,1.55],35]],'motion':'package rotation; fictional label'},
 'dam':{'terms':['bendungan','dam','spillway','pintu air'],'motion':'frozen V5.6 reference; not CFD'}}
def route(topic):
 s=topic.casefold();hits={k:[w for w in v['terms'] if re.search(r'(?<!\w)'+re.escape(w)+r'(?!\w)',s)] for k,v in PROFILES.items()};hits={k:v for k,v in hits.items() if v};return {'topic':topic,'profile':next(iter(hits)) if len(hits)==1 else None,'status':'MATCH' if len(hits)==1 else 'REVIEW_REQUIRED','hits':hits}

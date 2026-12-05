"""Reproduce the active multi-theme references on the current runtime."""
import json,subprocess,sys
from pathlib import Path
D=Path(__file__).resolve().parent
rows=[]
for t in ['mechanical','anatomy','architecture','product']:
 p=subprocess.run([sys.executable,str(D/'render57.py'),t,'--reproduce'],capture_output=True,text=True,check=True);r=json.loads(p.stdout.strip().splitlines()[-1]);assert r['pass'];rows.append(r);print(json.dumps(r),flush=True)
# Also reproduce the unchanged mandatory V5.6 anchor.
p=subprocess.run([sys.executable,str(D/'benchmark_v56/check_reference.py')],capture_output=True,text=True,check=True);dam=json.loads(p.stdout);assert dam['result']=='PASS';report={'status':'PASS','scope':'Identical scene reproduction only, not proof of new-topic quality parity.','themes':rows,'dam':dam};(D/'Reproduction_V57.json').write_text(json.dumps(report,indent=2));print('15/15 samples PASS',flush=True)

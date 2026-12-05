import json, sys
PROFILES={
 "mechanical": ("mesin diesel piston gear roda gigi crankshaft injector motor turbin jet engine lift eskalator", [3,4,37,49]),
 "anatomy": ("jantung ginjal tubuh organ darah mata human anatomy heart kidney", [5,38]),
 "architecture": ("terowongan bendungan jembatan gedung bangunan konstruksi tunnel dam bridge building", [2,19,37,48]),
 "fluid": ("air tsunami fluida lava sungai laut gunung volcano water flood", [39,49,51]),
 "character": ("karakter manusia hewan gait character walking", [40]),
 "product": ("produk parfum promosi botol kendaraan packaging product perfume", [5,15,36,37]),
}
def route(theme):
    tokens=set(theme.casefold().split())
    import re
    tokens=set(re.findall(r"\w+",theme.casefold()))
    hits={k:len(tokens & set(v[0].split())) for k,v in PROFILES.items()}
    selected=[k for k,v in hits.items() if v>0]
    return {"theme":theme,"profiles":selected or ["custom"],"reference_prefixes":sorted(set([0,6,12,14,15,16,18,20,27,32]+[i for k in selected for i in PROFILES[k][1]])),"advisory":True,"scores":hits}
if __name__=="__main__": print(json.dumps(route(" ".join(sys.argv[1:])),ensure_ascii=False,indent=2))

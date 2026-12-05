import argparse, hashlib, io, json, zipfile, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT/"assets/benchmark-lock.json").read_text(encoding="utf-8"))
def sha(b): return hashlib.sha256(b).hexdigest()
def inspect(z, chain, destination=None):
    names=z.namelist()
    if len(set(names))!=len(names): raise ValueError("Duplicate ZIP entries")
    for name in names:
        path=pathlib.PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
            raise ValueError("Unsafe archive path: "+name)
    count=0
    if "SHA256SUMS.txt" in names:
        for line in z.read("SHA256SUMS.txt").decode().splitlines():
            if not line.strip(): continue
            expected,name=line.split(maxsplit=1); name=name.strip().lstrip("*")
            if sha(z.read(name))!=expected: raise ValueError("Hash mismatch: "+name)
            count+=1
    # CRC check includes entries outside manifest.
    bad=z.testzip()
    if bad: raise ValueError("Bad ZIP CRC: "+bad)
    print(json.dumps({"archive":chain,"verified_members":count,"crc":"PASS"}))
    if destination:
        destination.mkdir(parents=True,exist_ok=False)
        for item in z.infolist():
            target=destination.joinpath(*pathlib.PurePosixPath(item.filename).parts)
            if item.is_dir(): target.mkdir(parents=True,exist_ok=True)
            else:
                target.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as src,target.open("wb") as dst:
                    import shutil
                    shutil.copyfileobj(src,dst)
    for n in names:
        if n.endswith(".zip") and "Production" in n:
            with zipfile.ZipFile(io.BytesIO(z.read(n))) as child:
                sub=destination.parent/(destination.name+"__"+pathlib.Path(n).stem) if destination else None
                inspect(child,chain+[n],sub)
def main():
    a=argparse.ArgumentParser()
    a.add_argument("action",choices=["verify","extract"])
    a.add_argument("--library",required=True,type=pathlib.Path)
    a.add_argument("--output",type=pathlib.Path)
    args=a.parse_args()
    if args.action=="extract" and (args.output is None or args.output.exists()):
        a.error("extract requires a new --output directory")
    for x in LOCK["required_archives"]:
        path=args.library/x["name"]
        with path.open("rb") as f:
            actual=hashlib.file_digest(f,"sha256").hexdigest()
        if actual!=x["sha256"]: raise ValueError("Outer archive hash mismatch: "+str(path))
    # verify all before writing any files
    for x in LOCK["required_archives"]:
        with zipfile.ZipFile(args.library/x["name"]) as z: inspect(z,[x["name"]])
    if args.action=="extract":
        for x in LOCK["required_archives"]:
            with zipfile.ZipFile(args.library/x["name"]) as z:
                inspect(z,[x["name"]],args.output/pathlib.Path(x["name"]).stem)
    print("PASS: archive integrity; render reproduction still required.")
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,KeyError,zipfile.BadZipFile) as e:
        print("BLOCKED:",e,file=sys.stderr); sys.exit(1)

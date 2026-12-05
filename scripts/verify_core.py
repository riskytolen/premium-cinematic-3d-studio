"""Verify the integrated source and selected benchmark evidence, without claiming render parity."""
import argparse, hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
def verify(root):
    lock=json.loads((root/"benchmarks/core-lock.json").read_text(encoding="utf-8"))
    records=lock["files"]+lock["previews"]
    results=[]; missing=[]
    for item in records:
        p=root/item["path"]
        if not p.is_file():
            missing.append(item["path"]); continue
        with p.open("rb") as f: actual=hashlib.file_digest(f,"sha256").hexdigest()
        results.append({"path":item["path"],"pass":actual==item["sha256"] and p.stat().st_size==item["bytes"]})
    bad=[x["path"] for x in results if not x["pass"]]
    status="CORE_INTEGRITY_PASS" if not bad and not missing else "CORE_INTEGRITY_FAIL"
    return {"status":status,"expected":len(records),"verified":sum(x["pass"] for x in results),"missing":missing,"mismatch":bad,
            "production_gate":"REPRODUCTION_AND_RELEVANT_MOTION_REVIEW_REQUIRED",
            "active_motion":lock["active_motion"],"candidate_status":lock["candidate_status"],"v60_status":lock["v60_status"]}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--root",type=pathlib.Path,default=ROOT);args=a.parse_args()
    report=verify(args.root)
    print(json.dumps(report,indent=2))
    sys.exit(0 if report["status"]=="CORE_INTEGRITY_PASS" else 1)

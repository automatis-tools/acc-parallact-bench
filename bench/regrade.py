"""Grade the saved merged patch of finished runs again: shows whether a hidden test is stable.
usage: regrade.py <times> <run dir>..."""
import glob, json, sys
from drive import VENDOR, RT, grade
for d in sys.argv[2:]:
    r = json.load(open(f"{d}/result.json")); out = []
    D = json.load(open(glob.glob(str(VENDOR / f"dataset/*/**/contradictory/{r['id']}.json"), recursive=True)[0]))
    ids = D["agentA_fail_to_pass"] + D["agentB_fail_to_pass"]
    for _ in range(int(sys.argv[1])):
        g = grade(D, open(f"{d}/merged.patch").read(), [D["combined_test_patch"]], ids, scratch_dir=RT / "eval")
        out.append([i[-60:] for i in ids if g["fail_to_pass"][i] != "PASSED"])
    print(d.split("/")[-3:-1], "recorded", r["passed"], "again", ["ok" if not o else o for o in out], flush=True)

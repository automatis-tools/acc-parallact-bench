"""Does each agent's own branch pass its own tests? Uses only unaware runs, where no work was shared.
Separates "could not do its task" from "lost in the merge". Writes solo.json beside result.json.
usage: solo.py <tag>..."""
import glob, json, sys
from drive import VENDOR, RT, grade
for tag in sys.argv[1:]:
    for d in sorted(glob.glob(f"results/{tag}/unaware/*")):
        if not glob.glob(d + "/result.json"): continue
        out = d + "/solo.json"
        if not glob.glob(out):
            D = json.load(open(glob.glob(str(VENDOR / f"dataset/*/**/contradictory/{d.split('/')[-1]}.json"), recursive=True)[0])); r = {}
            for s in "AB":
                ids = D[f"agent{s}_fail_to_pass"]
                g = grade(D, open(f"{d}/{s}.patch").read(), [D[f"agent{s}_test_patch"]], ids, scratch_dir=RT / "eval")
                r[s] = all(g["fail_to_pass"][i] == "PASSED" for i in ids)
            json.dump(r, open(out, "w"))
        print(tag, d.split("/")[-1][9:45], json.load(open(out)), flush=True)

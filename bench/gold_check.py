"""Grade the dataset's own solutions: the joint one must pass, the empty one must fail."""
import glob, json, pathlib, sys, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "vendor/parallact"))
from eval.runner import run  # noqa: E402

out = ROOT / "results/gold_check.jsonl"
done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
files = {json.load(open(f))["instance_id"]: f for f in glob.glob(str(ROOT / "vendor/parallact/dataset/*/**/contradictory/*.json"), recursive=True)}
for want in sys.argv[1:]:
    iid = next(i for i in sorted(files) if want in i)
    if iid in done:
        continue
    d = json.load(open(files[iid]))
    ids = d["agentA_fail_to_pass"] + d["agentB_fail_to_pass"]
    t = time.time()
    good = run(d, d["reconciliation_patch"], [d["combined_test_patch"]], ids, scratch_dir=ROOT / "work/eval")
    t1 = time.time() - t
    bad = run(d, None, [d["combined_test_patch"]], ids, scratch_dir=ROOT / "work/eval")
    r = dict(id=iid, ok=good["n_pass"] == good["n_total"] and bad["n_pass"] < bad["n_total"],
             gold=[good["applied"], good["n_pass"], good["n_total"]], empty=[bad["n_pass"], bad["n_total"]], seconds=round(t1))
    out.open("a").write(json.dumps(r) + "\n")
    print(json.dumps(r), flush=True)
    if not r["ok"]:
        print(good["fail_to_pass"], good["stdout_tail"][-600:], good["stderr_tail"][-600:], flush=True)

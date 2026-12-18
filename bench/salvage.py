"""Finish runs the driver rejected only because it looked for the landing state in an old format.
The agents' work and the real merge were saved before that check; only grading is done here.
Refuses any run whose own landing state is missing. usage: salvage.py <home> <run dir>..."""
import glob, json, os, sys
from drive import VENDOR, RT, grade

for d in sys.argv[2:]:
    d = d.rstrip("/"); iid = d.split("/")[-1]
    if os.path.exists(d + "/result.json") or not os.path.exists(d + "/error.txt"): continue
    assert "0 landing states" in open(d + "/error.txt").read(), d
    out = {s: json.load(open(f"{d}/{s}.out.json")) for s in "AB"}
    ids = {x["sessionId"] for x in json.load(open(d + "/acc.json"))["data"]["snapshot"]["sessions"]}
    states = [f for f in glob.glob(str(RT / "homes" / sys.argv[1] / "data/acc/workspaces/*/landing/state.json"))
              if ids & set(json.load(open(f))["sessions"])]
    assert len(states) == 1, (d, len(states))
    json.dump(json.load(open(states[0])), open(d + "/landing.json", "w"), indent=1)
    D = json.load(open(glob.glob(str(VENDOR / f"dataset/*/**/contradictory/{iid}.json"), recursive=True)[0]))
    fa, fb = D["agentA_fail_to_pass"], D["agentB_fail_to_pass"]
    conflict = not os.path.exists(d + "/merged.patch"); g = None
    if not conflict:
        g = grade(D, open(d + "/merged.patch").read(), [D["combined_test_patch"]], fa + fb, scratch_dir=RT / "eval")
        json.dump(g, open(d + "/grade.json", "w"), indent=1)
    ok = lambda i: bool(g) and all(g["fail_to_pass"][k] == "PASSED" for k in i)
    r = dict(id=iid, cond="acc-land", conflict=conflict, passed=ok(fa + fb), a_ok=ok(fa), b_ok=ok(fb), salvaged=True,
             wall=round(max(o["duration_ms"] for o in out.values()) / 1000),
             usd=round(sum(o["total_cost_usd"] for o in out.values()), 3))
    json.dump(r, open(d + "/result.json", "w"), indent=1)
    print(iid[9:40], r["passed"], "conflict" if conflict else "", flush=True)

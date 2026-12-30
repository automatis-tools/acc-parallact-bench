"""How sessions finished: who said the branch is ready, before or after ACC's question, and what ACC asked for.

usage: ready.py <tag> [<tag> ...]
"""
import collections, glob, json, pathlib, re, sys

READY = re.compile(r"\blanding ready\b")
KINDS = [("question", "is finished, commit it and run"), ("trial", "git merge "), ("commit", "Commit your work")]

def events(file):
    """In order: "ready" for a run of the command, or the kind of ACC's request that held the turn."""
    for line in open(file):
        e = json.loads(line)
        if e.get("isSidechain"): continue
        body = (e.get("message") or {}).get("content")
        if e.get("type") == "assistant" and isinstance(body, list):
            for b in body:
                if b.get("type") == "tool_use" and READY.search(str((b.get("input") or {}).get("command", ""))): yield "ready"
        a = e.get("attachment") or {}
        if a.get("type") == "hook_additional_context" and a.get("hookEvent") == "Stop":
            text = " ".join(a["content"])
            if "ACC landing" in text:
                asked = [k for k, words in KINDS if words in text]  # one request can hold two parts
                yield "+".join(asked) or "other"

for tag in sys.argv[1:]:
    total = collections.Counter(); pairs = 0; rows = []
    for d in sorted(glob.glob(f"results/{tag}/acc-land/*/")):
        d = pathlib.Path(d)
        if not (d / "result.json").exists(): continue
        r = json.loads((d / "result.json").read_text()); pairs += 1; sides = []
        for s in "AB":
            ev = list(events(d / f"{s}.session.jsonl")); sides.append(ev)
            first = ev.index("ready") if "ready" in ev else None
            total["said it alone" if first is not None and not any("question" in x for x in ev[:first]) else
                  "said it after the question" if first is not None else "never said it"] += 1
            for k in ("question", "trial", "commit", "other"): total[k] += sum(k in x.split("+") for x in ev)
        rows.append((d.name[9:45], "PASS" if r["passed"] else "conflict" if r["conflict"] else "fail", *(",".join(x) or "-" for x in sides)))
        # ACC's own state: the words can also stand in a message to a peer.
        entries = json.loads((d / "landing.json").read_text())["sessions"].values()
        total["landed as ready"] += sum(any(x.get("ready") for x in e.get("landed", [])) for e in entries)
        total["pairs with a trial"] += any("trial" in x for ev in sides for x in ev)
    for x in rows: print(*[c.ljust(w) for c, w in zip(x, (38, 9, 34, 34))])
    print(tag, "pairs", pairs, dict(total))

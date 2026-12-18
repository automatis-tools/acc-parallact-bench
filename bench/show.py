"""Print what one pair did: peer context, coordination commands, first edit, Git steps, grade."""
import json, pathlib, sys
d = pathlib.Path(sys.argv[1]); rows = []
for s in "AB":
    for l in open(d / f"{s}.session.jsonl"):
        e = json.loads(l); t = (e.get("timestamp") or "")[11:19]
        a = e.get("attachment") or {}
        x = json.dumps(a.get("content") or a.get("text") or "")
        if a and ("ACC" in x or "peer" in x) and "skill" not in str(a.get("type")): rows.append((t, s, "CTX", x[:int(sys.argv[2]) if len(sys.argv) > 2 else 300]))
        c = (e.get("message") or {}).get("content")
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use":
                i = json.dumps(b["input"])
                if b["name"] in ("Edit", "Write"): rows.append((t, s, "EDIT", b["input"].get("file_path", "")[-60:]))
                elif any(k in i for k in ("acc-cli", "-msg", "git merge", "git rebase", "git commit", "git fetch", "agents-can")): rows.append((t, s, "CMD", b["input"].get("command", i).split("acc-cli.sh")[-1][:330]))
            if b.get("type") == "tool_result" and any(k in str(b.get("content")) for k in ("claimed by", "untrusted peer", "recorded message", "[from ")): rows.append((t, s, "RES", str(b["content"])[:330]))
last = None
for r in sorted(rows):
    if r[1:] != last: print(*r)
    last = r[1:]
if (d / "grade.json").exists():
    g = json.load(open(d / "grade.json")); print("GRADE", g["applied"], g["fail_to_pass"], g["stdout_tail"][-500:])
print((d / "log.txt").read_text())

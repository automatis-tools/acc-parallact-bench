#!/usr/bin/env python3
"""Prototype hooks: sessions in one repository land one after another, with no lead agent.

landing.py <land|turns> <start|edit|stop|wait>   (hook JSON on stdin, except `wait`)
land   both work at once; whoever lands second merges the first one's commit before finishing
turns  as land, and a session waits before it edits a file that an earlier session is changing
"""
import fcntl, json, os, pathlib, subprocess, sys, time

MODE, EVENT = sys.argv[1:3]
MAX_BLOCKS = 6

def git(cwd, *a):
    p = subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None

def ancestor(cwd, c): return subprocess.run(["git", "merge-base", "--is-ancestor", c, "HEAD"], cwd=cwd, capture_output=True).returncode == 0

class State:
    def __init__(self, cwd):
        self.dir = pathlib.Path(git(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "landing"; self.dir.mkdir(exist_ok=True)
    def __enter__(self):
        self.lock = open(self.dir / "lock", "w"); fcntl.flock(self.lock, fcntl.LOCK_EX)
        f = self.dir / "state.json"; self.s = json.loads(f.read_text()) if f.exists() else {}; return self.s
    def __exit__(self, *e):
        (self.dir / "state.json").write_text(json.dumps(self.s, indent=1)); self.lock.close()

def changed(cwd, base, tip): return set((git(cwd, "diff", "--name-only", base, tip) or "").split("\n")) - {""}

def unmerged(cwd, s, me):
    """Landed commits of other sessions that my branch does not contain yet."""
    return [(i, x) for i, x in s.items() if i != me and x.get("landed") and not ancestor(cwd, x["landed"])]

def merge_text(cwd, x):
    base = git(cwd, "merge-base", "HEAD", x["landed"]); files = sorted(changed(cwd, base, x["landed"]))
    return (f"Another session finished a different task in this repository and committed it on branch {x['branch']} "
            f"({x['landed'][:10]}; it changes {', '.join(files[:8])}). Read that commit first: git show {x['landed'][:10]}. Then run: git merge {x['branch']}. ")

def main():
    if EVENT == "wait":
        cwd, me = os.getcwd(), sys.argv[3]; end = time.time() + 540
        while time.time() < end:
            with State(cwd) as s: holders = [x for i, x in s.items() if i != me and not x.get("landed") and x["order"] < s[me]["order"] and x["files"]]
            if not holders: break
            time.sleep(2)
        with State(cwd) as s: todo = unmerged(cwd, s, me)
        print("".join(merge_text(cwd, x) for _, x in todo) + "Build your change on top of that code, so that both tasks hold." if todo
              else "Still not finished; run the same command again." if holders else "The other session is done and left no commit to merge. Continue.")
        return
    e = json.load(sys.stdin); cwd, me = e["cwd"], e["session_id"]
    if git(cwd, "rev-parse", "HEAD") is None: return
    top = git(cwd, "rev-parse", "--show-toplevel")
    with State(cwd) as s:
        my = s.setdefault(me, dict(branch=git(cwd, "branch", "--show-current"), cwd=top, files=[], blocks=0, order=time.time(), landed=None, log=[]))
        if EVENT == "start" or len(s) < 2 and EVENT == "stop": return
        if EVENT == "edit":
            f = os.path.relpath(os.path.realpath(e["tool_input"].get("file_path", "")), os.path.realpath(top))
            if f.startswith(".."): return
            my["landed"] = None; why = None
            if MODE == "turns":
                late = [x for _, x in unmerged(cwd, s, me) if f in changed(cwd, git(cwd, "merge-base", "HEAD", x["landed"]), x["landed"])]
                held = [x for i, x in s.items() if i != me and not x.get("landed") and f in x["files"] and (x["order"] < my["order"] or not my["files"])]
                if late: why = merge_text(cwd, late[0]) + f"Then make your change to {f} on top of that code, so that both tasks hold."
                elif held:
                    my["order"] = max(my["order"], held[0]["order"] + 1e-6)
                    why = (f"Another session is changing {f} for a different task right now. Do not edit it yet. Run this command and wait for it "
                           f"(give it a 600000 ms timeout): python3 {os.path.abspath(__file__)} turns wait {me}")
            if why:
                my["log"].append([time.time(), "deny", f]); print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}))
            elif f not in my["files"]: my["files"].append(f)
            return
        # stop
        why = None; dirty = git(cwd, "status", "--porcelain"); ahead = git(cwd, "rev-list", "--count", "main..HEAD") != "0"
        if not dirty and not ahead: my["files"] = []; return
        todo = unmerged(cwd, s, me)
        if todo:
            why = ("Before you finish: " + ("commit your work on your branch. " if dirty else "") + merge_text(cwd, todo[0][1])
                   + "Resolve any conflict so that both tasks fully hold: keep the behaviour, the names and the signatures each task asked for. Run the relevant tests, commit, and finish.")
        elif dirty:
            why = ("Before you finish: other sessions work in this repository on their own tasks and will build on your result. Commit your work on your current branch. "
                   "In the commit message say what your task required, including names and signatures others must keep. Then finish.")
        if why and my["blocks"] < MAX_BLOCKS:
            my["blocks"] += 1; my["log"].append([time.time(), "merge" if todo else "commit"]); print(json.dumps({"decision": "block", "reason": why})); return
        my["landed"] = git(cwd, "rev-parse", "HEAD"); my["log"].append([time.time(), "landed"])

try: main()
except Exception as x:  # a broken prototype must be visible in the results, never block an agent
    with open(State(os.getcwd()).dir / "errors.txt", "a") as f: f.write(f"{EVENT} {x!r}\n")

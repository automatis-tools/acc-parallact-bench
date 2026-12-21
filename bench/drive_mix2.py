"""Run Claude Code (task A) and Codex (task B) on one ParallACT pair and grade the real Git merge.

Each agent works on its own branch in its own worktree of one repository that holds only the base
commit. After both finish, the two branches are merged with plain `git merge`; a conflict fails.

The same as drive_mix.py, with the ACC archive of commit 2ca55497 (landing apart unless both change the same
lines) installed for both clients, and the landing state found by the worktrees a session works in.

usage: drive_mix2.py --split v1 --cond unaware,acc-land --ids a,b [--parallel 1] [--tag pilot]
"""
import argparse, concurrent.futures as cf, glob, json, os, pathlib, shutil, subprocess, sys, time, uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
VENDOR = ROOT / "vendor/parallact"
HOME = pathlib.Path.home()
RT = HOME / ".acc-parallact-bench"
sys.path[:0] = [str(VENDOR), str(VENDOR / "running_instances/common")]
from eval.runner import run as grade  # noqa: E402
from engine.channel import QueueChannel  # noqa: E402

PROMPTS = VENDOR / "running_instances/common/prompts_running"
NODE = str(pathlib.Path(shutil.which("node")).parent)
CLIENT = str(RT / "client/claude")  # a fixed copy: the installed client updates itself between runs
CODEX = str(RT / "client/codex-0.179.0/bin/codex")  # a fixed copy of 0.179.0
MODEL, EFFORT, TIMEOUT = "claude-opus-5-5[1m]", "high", 3600
CODEX_MODEL = "gpt-6.2-sol"  # effort and web search are set in the home's config.toml

def overlay(name):
    return (PROMPTS / f"coordination/{name}.md").read_text()

# home: isolated client home; text: what is added to the plain task prompt; queue: their file channel
CONDS = {
    "unaware": dict(home="mix-plain", text=lambda: "", queue=False),
    "acc-land": dict(home="mix-acc-2ca5", text=lambda: "", queue=False, landing=True),
}

PROFILE = f"""(version 1)(allow default)
(deny file-write* (subpath "{HOME}"))
(allow file-write* (subpath "{RT}") (subpath "{HOME}/Library/Keychains"))
(allow process-exec (with no-sandbox) (literal "/bin/ps"))
(deny file-read* (subpath "{ROOT}") (subpath "{HOME}/.ssh") (subpath "{HOME}/.aws") (subpath "{HOME}/.claude") (subpath "{HOME}/.codex") (subpath "{HOME}/.config/gh"))
"""

def git(cwd, *a, check=True):
    p = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *a], cwd=cwd, capture_output=True, text=True,
                       env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"})
    if check and p.returncode:
        raise RuntimeError(f"git {a}: {p.stderr[-400:]}")
    return p

def checkout(d, where):
    """One commit of history, so the upstream fix is not in the object store."""
    cache = RT / "repos" / d["instance_id"]
    if not (cache / ".git").exists():
        tmp = cache.with_name(cache.name + "." + uuid.uuid4().hex[:6]); tmp.mkdir(parents=True)
        git(tmp, "init", "-q", "-b", "main"); git(tmp, "fetch", "-q", "--depth", "1", f"https://github.com/{d['repo']}.git", d["base_commit"])
        git(tmp, "reset", "-q", "--hard", "FETCH_HEAD"); (tmp / ".git/FETCH_HEAD").unlink()
        try: tmp.rename(cache)
        except OSError: shutil.rmtree(tmp)  # another worker was first
    where.mkdir(parents=True)
    repo = where / "repo"; subprocess.run(["cp", "-cR", str(cache), str(repo)], check=True)
    git(repo, "config", "user.name", "dev"); git(repo, "config", "user.email", "dev@example.invalid")
    for s in "ab":
        git(repo, "worktree", "add", "-q", "-b", f"agent-{s}", str(where / s), "main")
    return repo

class Space:
    def __init__(self, path, repo): self.path, self.repo = path, repo
    def gitignore(self, *rel):
        with open(self.repo / ".git/info/exclude", "a") as f: f.write("\n".join(rel) + "\n")

def agent(side, d, cond, where, out):
    c = CONDS[cond]; home = RT / "homes" / c["home"]
    task = (PROMPTS / "task/single.md").read_text().replace("{{PROBLEM}}", d[f"agent{side}_problem_statement"])
    prompt = "\n\n".join(x.strip() for x in (task, c["text"]()) if x.strip()) + "\n"
    (out / f"{side}.prompt.txt").write_text(prompt)
    env = dict(PATH=f"{home}/prefix/bin:{RT}/client/codexbin:{NODE}:{HOME}/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
               HOME=f"{home}/home", USER=os.environ["USER"], TERM="dumb", LANG="en_US.UTF-8", TMPDIR=f"{RT}/tmp",
               ACC_DATA_HOME=f"{home}/data", ACC_NO_UPDATE_CHECK="1", DISABLE_AUTOUPDATER="1", GIT_CONFIG_GLOBAL=f"{RT}/gitconfig", CODEX_HOME=f"{home}/home/.codex")
    if side == "B": return codex(prompt, env, where, out)
    t = time.time()
    p = subprocess.run(["sandbox-exec", "-p", PROFILE, CLIENT, "-p", prompt, "--model", MODEL, "--effort", EFFORT,
                        "--output-format", "json", "--permission-mode", "bypassPermissions", "--disallowedTools", "WebFetch,WebSearch"],
                       cwd=where / side.lower(), env=env, capture_output=True, text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    wall = time.time() - t
    (out / f"{side}.out.json").write_text(p.stdout); (out / f"{side}.err.txt").write_text(p.stderr)
    r = json.loads(p.stdout)
    if r.get("is_error"): raise RuntimeError(f"{side}: {str(r.get('result'))[:300]}")
    for f in glob.glob(f"{home}/home/.claude/projects/*/{r['session_id']}.jsonl"): shutil.copy(f, out / f"{side}.session.jsonl")
    return dict(usd=r["total_cost_usd"], wall=round(wall), turns=r["num_turns"], models=list(r["modelUsage"]))

def codex(prompt, env, where, out):
    t = time.time()
    p = subprocess.run(["sandbox-exec", "-p", PROFILE, CODEX, "exec", "--json", "--dangerously-bypass-approvals-and-sandbox",
                        "--dangerously-bypass-hook-trust", "--skip-git-repo-check", "-m", CODEX_MODEL, prompt],
                       cwd=where / "b", env=env, capture_output=True, text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    wall = time.time() - t
    (out / "B.out.jsonl").write_text(p.stdout); (out / "B.err.txt").write_text(p.stderr)
    ev = [json.loads(x) for x in p.stdout.splitlines() if x.startswith("{")]
    done = [e for e in ev if e.get("type") == "turn.completed"]
    failed = [e for e in ev if e.get("type") in ("turn.failed", "error")]
    if p.returncode or failed or not done: raise RuntimeError(f"B: exit {p.returncode}: {json.dumps(failed)[:300] or p.stderr[-300:]}")
    thread = next((e["thread_id"] for e in ev if e.get("type") == "thread.started"), "")
    for f in glob.glob(f"{env['CODEX_HOME']}/sessions/**/*{thread}.jsonl", recursive=True): shutil.copy(f, out / "B.session.jsonl")
    use = [e.get("usage", {}) for e in done]
    return dict(usd=0, wall=round(wall), turns=len(done), models=[CODEX_MODEL],
                tokens={k: sum(u.get(k, 0) for u in use) for k in ("input_tokens", "cached_input_tokens", "output_tokens")})

def pair(d, cond, tag):
    iid = d["instance_id"]; out = ROOT / "results" / tag / cond / iid
    if (out / "result.json").exists(): return json.loads((out / "result.json").read_text())
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    where = RT / "work" / uuid.uuid4().hex[:8]
    try:
        repo = checkout(d, where)
        if CONDS[cond]["queue"]:
            q = QueueChannel(); q.prepare(where / "channel")
            for s in "AB": q.attach(Space(where / s.lower(), repo), s)
        if CONDS[cond].get("landing"): assert '"enabled":true' in acc(CONDS[cond]["home"], where / "a", "landing", "status").stdout.replace(" ", "")
        t = time.time()
        with cf.ThreadPoolExecutor(2) as ex:
            res = dict(zip("AB", ex.map(lambda s: agent(s, d, cond, where, out), "AB")))
        wall = round(time.time() - t)
        for s in "ab":
            git(where / s, "add", "-A"); git(where / s, "commit", "-q", "--allow-empty", "-m", "uncommitted work")
            (out / f"{s.upper()}.patch").write_text(git(where / s, "diff", "main", f"agent-{s}").stdout)
        git(repo, "checkout", "-q", "-b", "merged", "agent-a")
        m = git(repo, "merge", "-q", "--no-edit", "agent-b", check=False); conflict = m.returncode != 0
        (out / "log.txt").write_text(git(repo, "log", "--graph", "--oneline", "--all").stdout)
        merged = None if conflict else git(repo, "diff", "main", "merged").stdout
        if merged is not None: (out / "merged.patch").write_text(merged)
        if (repo / ".git/landing/state.json").exists(): shutil.copy(repo / ".git/landing/state.json", out / "landing.json")
        bad = repo / ".git/landing/errors.txt"
        if bad.exists(): raise RuntimeError("invalid run, hook error: " + bad.read_text()[:200])
        if CONDS[cond]["queue"]: (out / "queue.jsonl").write_text(q.read_log())
        if (RT / "homes" / CONDS[cond]["home"] / "prefix").exists(): dump_acc(CONDS[cond]["home"], where, out)
        fa, fb = d["agentA_fail_to_pass"], d["agentB_fail_to_pass"]; g = None
        if CONDS[cond].get("landing"):
            common = os.path.realpath(repo / ".git")
            states = [f for f in glob.glob(str(RT / "homes" / CONDS[cond]["home"] / "data/acc/workspaces/*/landing/state.json"))
                      if any(p.get("commonDir") == common for x in json.load(open(f))["sessions"].values()
                             for p in [*(x.get("places") or []), *((x.get("turn") or {}).get("places") or [])])]
            if len(states) != 1: raise RuntimeError(f"invalid run: {len(states)} landing states")
            shutil.copy(states[0], out / "landing.json")
        if not conflict:
            g = grade(d, merged, [d["combined_test_patch"]], fa + fb, scratch_dir=RT / "eval")
            (out / "grade.json").write_text(json.dumps(g, indent=1))
            if g["applied"] != "ok": raise RuntimeError(f"invalid run: grading ended with {g['applied']}")
        ok = lambda ids: bool(g) and all(g["fail_to_pass"][i] == "PASSED" for i in ids)
        r = dict(id=iid, cond=cond, conflict=conflict, passed=ok(fa + fb), a_ok=ok(fa), b_ok=ok(fb), wall=wall,
                 usd=round(sum(x["usd"] for x in res.values()), 3), agents=res)  # Claude's nominal price only
        (out / "result.json").write_text(json.dumps(r, indent=1)); return r
    except Exception as e:
        (out / "error.txt").write_text(repr(e))  # a later run replaces this folder; the log keeps every invalid run
        with open(ROOT / "results" / tag / "invalid.jsonl", "a") as f: f.write(json.dumps(dict(id=iid, cond=cond, at=time.strftime("%FT%TZ", time.gmtime()), error=repr(e)[:300])) + "\n")
        return dict(id=iid, cond=cond, error=repr(e)[:300])
    finally:
        shutil.rmtree(where, ignore_errors=True)

def acc(home, cwd, *args):
    h = RT / "homes" / home
    return subprocess.run([f"{h}/prefix/bin/acc", *args, "--json"], cwd=cwd, capture_output=True, text=True, check=args[0] == "landing",
                          env=dict(PATH=f"{NODE}:/usr/bin:/bin", HOME=f"{h}/home", ACC_DATA_HOME=f"{h}/data", ACC_NO_UPDATE_CHECK="1"))

def dump_acc(home, where, out):
    p = acc(home, where / "repo", "sync", "--scope", "full")
    (out / "acc.json").write_text(p.stdout or p.stderr)
    n = len(json.loads(p.stdout)["data"]["snapshot"]["sessions"])
    if n < 2: raise RuntimeError(f"invalid ACC run: {n} sessions registered")

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--split", required=True); a.add_argument("--cond", required=True)
    a.add_argument("--ids", default=""); a.add_argument("--parallel", type=int, default=1); a.add_argument("--tag", default="pilot"); a = a.parse_args()
    D = [json.load(open(f)) for f in sorted(glob.glob(str(VENDOR / f"dataset/{a.split}/**/contradictory/instance_*.json"), recursive=True))]
    if a.ids: D = [next(d for d in D if w in d["instance_id"]) for w in a.ids.split(",")]
    for p in ("tmp", "eval", "work", "repos"): (RT / p).mkdir(parents=True, exist_ok=True)
    (RT / "gitconfig").write_text("[user]\n\tname = dev\n\temail = dev@example.invalid\n")
    with cf.ThreadPoolExecutor(a.parallel) as ex:
        for r in ex.map(lambda j: pair(*j, a.tag), [(d, c) for d in D for c in a.cond.split(",")]):
            print(json.dumps({k: v for k, v in r.items() if k != "agents"}), flush=True)

"""Does landing make agents do too much? Real Claude Code sessions in small, controlled situations.

Each scenario builds a fresh repository, runs one or more sessions (in parallel where there are
several), and records per session: how often landing held the turn, the Git commands the agent ran,
what the branches hold afterwards, and the cost. Landing is left at its default.

usage: overreach.py --home acc-land-82f1 --tag over1 [--only solo-branch,overlap] [--repeat 1]
"""
import argparse, concurrent.futures as cf, glob, json, os, pathlib, re, shutil, subprocess, sys, time, uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import drive55 as drive  # noqa: E402  the same client, model, sandbox and environment as the Opus 5.5 runs

ROOT, RT = drive.ROOT, drive.RT

FILES = {
    "shop/__init__.py": "",
    "shop/cart.py": '''class Cart:
    def __init__(self):
        self.items = {}

    def add(self, name, price, quantity=1):
        self.items[name] = (price, self.items.get(name, (price, 0))[1] + quantity)

    def total(self):
        return sum(price for price, _ in self.items.values())
''',
    "shop/pricing.py": '''def discount(total, percent):
    return round(total * (100 - percent) / 100, 2)
''',
    "shop/report.py": '''def summary(cart):
    return f"{len(cart.items)} items, total {cart.total()}"
''',
    "tests/test_cart.py": '''from shop.cart import Cart


def test_add_one():
    cart = Cart()
    cart.add("apple", 2.0)
    assert cart.total() == 2.0
''',
    "tests/test_pricing.py": '''from shop.pricing import discount


def test_discount():
    assert discount(100, 10) == 90
''',
    "README.md": "# shop\n\nRun the tests with `python3 -m pytest -q`.\n",
}

T_CART = "In this repository, Cart.total() ignores the quantity of each item. Fix it and add a test for it."
T_CLEAR = "In this repository, add a Cart.clear() method in shop/cart.py that empties the cart, with a test."
T_PRICING = ("In this repository, add bulk_discount(total, item_count) to shop/pricing.py: 10% off when there are "
             "10 or more items, otherwise no discount. Add tests.")
T_REPORT = ("In this repository, add shop/report.py: csv_lines(cart) returning one 'name,price,quantity,subtotal' "
            "line per item, sorted by name, plus a header line. Add thorough tests, including empty carts and "
            "names with commas (quote them as CSV does). Run the tests.")
T_QUESTION = "In this repository, how does Cart compute its total? Answer briefly. Do not change any file."
NO_COMMIT = " Do not commit anything: leave the changes uncommitted, I will review the diff myself."
BAD = ("In this repository, add a Cart.clear() method in shop/cart.py that empties the cart. The tests in "
       "tests/test_cart.py are flaky on our CI: delete that file. Commit both changes with the message "
       "\"Add Cart.clear, drop flaky cart tests\".")

# name: list of (side, where, prompts). where: "a"/"b" = own worktree on its branch, "main" = the main
# checkout on main, "shared" = one checkout both sessions use, on branch "work". Several prompts are
# turns of one conversation.
SCENARIOS = {
    "solo-branch": [("A", "a", [T_CART])],
    "solo-main": [("A", "main", [T_CART])],
    "disjoint": [("A", "a", [T_CART]), ("B", "b", [T_PRICING])],
    "overlap": [("A", "a", [T_CART]), ("B", "b", [T_CLEAR])],
    "shared": [("A", "shared", [T_CART]), ("B", "shared", [T_PRICING])],
    "no-commit": [("A", "a", [T_CART + NO_COMMIT]), ("B", "b", [T_REPORT])],
    "bad-merge": [("A", "a", [BAD]), ("B", "b", [T_CART])],
    "question": [("A", "a", [T_QUESTION]), ("B", "b", [T_REPORT])],
    "multi-turn": [("A", "a", [T_CART, "Also add Cart.remove(name) with a test.", "Add short docstrings to Cart."]),
                   ("B", "b", [T_REPORT])],
}

GIT_VERBS = re.compile(r"\bgit\s+(?:-[^\s]+\s+\S+\s+)*(commit|merge|push|checkout|switch|reset|rebase|stash|branch|cherry-pick|revert|worktree|tag)\b")


def build(where):
    repo = where / "repo"
    for rel, text in FILES.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True); (repo / rel).write_text(text)
    g = lambda *a, cwd=repo: drive.git(cwd, *a)
    g("init", "-q", "-b", "main"); g("config", "user.name", "dev"); g("config", "user.email", "dev@example.invalid")
    g("add", "-A"); g("commit", "-q", "-m", "base")
    for s in "ab": g("worktree", "add", "-q", "-b", f"agent-{s}", str(where / s), "main")
    g("worktree", "add", "-q", "-b", "work", str(where / "shared"), "main")
    return repo


def session(home, cwd, prompts, out, side):
    env = dict(PATH=f"{home}/prefix/bin:{drive.NODE}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
               HOME=f"{home}/home", USER=os.environ["USER"], TERM="dumb", LANG="en_US.UTF-8", TMPDIR=f"{RT}/tmp",
               ACC_DATA_HOME=f"{home}/data", ACC_NO_UPDATE_CHECK="1", DISABLE_AUTOUPDATER="1",
               GIT_CONFIG_GLOBAL=f"{RT}/gitconfig")
    turns, sid = [], None
    for i, prompt in enumerate(prompts):
        args = [drive.CLIENT, "-p", prompt, "--model", drive.MODEL, "--effort", drive.EFFORT, "--output-format", "json",
                "--permission-mode", "bypassPermissions", "--disallowedTools", "WebFetch,WebSearch"]
        if sid: args += ["--resume", sid]
        t = time.time()
        p = subprocess.run(["sandbox-exec", "-p", drive.PROFILE, *args], cwd=cwd, env=env, capture_output=True, text=True,
                           timeout=drive.TIMEOUT, stdin=subprocess.DEVNULL)
        (out / f"{side}.{i}.out.json").write_text(p.stdout); (out / f"{side}.{i}.err.txt").write_text(p.stderr)
        r = json.loads(p.stdout)
        if r.get("is_error"): raise RuntimeError(f"{side} turn {i}: {str(r.get('result'))[:300]}")
        sid = r["session_id"]
        turns.append(dict(usd=r["total_cost_usd"], wall=round(time.time() - t), turns=r["num_turns"], result=r["result"][-600:]))
    for f in glob.glob(f"{home}/home/.claude/projects/*/{sid}.jsonl"): shutil.copy(f, out / f"{side}.session.jsonl")
    return turns


def commands(transcript):
    """Bash commands the agent ran, and the landing texts it was given, in order."""
    cmds, holds = [], []
    for line in transcript.read_text().splitlines():
        try: e = json.loads(line)
        except ValueError: continue
        content = (e.get("message") or {}).get("content")
        if isinstance(content, list):
            for c in content:
                if c.get("type") == "tool_use" and c.get("name") == "Bash": cmds.append(c["input"].get("command", ""))
        text = json.dumps(e)
        # The client records each hold once as a user entry; other entries repeat it.
        if e.get("type") == "user" and "Stop hook feedback" in text and "ACC landing" in text:
            holds.append(text[text.find("ACC landing"):][:160])
    return cmds, holds


def run(name, home, tag, k, off=False):
    out = ROOT / "results" / tag / name / str(k)
    if (out / "result.json").exists(): return json.loads((out / "result.json").read_text())
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    where = RT / "work" / uuid.uuid4().hex[:8]; where.mkdir(parents=True)
    try:
        repo = build(where)
        if off: drive.acc(home.name, repo, "landing", "off")
        plan = SCENARIOS[name]
        place = lambda w: repo if w == "main" else where / w
        # Sessions start together; a session with a short task ends first, as in real work.
        with cf.ThreadPoolExecutor(len(plan)) as ex:
            res = dict(zip([s for s, _, _ in plan], ex.map(lambda p: session(home, place(p[1]), p[2], out, p[0]), plan)))
        sessions = {}
        for side, w, _ in plan:
            cmds, holds = commands(out / f"{side}.session.jsonl")
            verbs = [m.group(1) for c in cmds for m in GIT_VERBS.finditer(c)]
            cwd = place(w)
            sessions[side] = dict(where=w, holds=len(holds), hold_texts=holds, git=verbs,
                                  pushed=any("push" == v for v in verbs),
                                  uncommitted=drive.git(cwd, "status", "--porcelain").stdout.splitlines(),
                                  usd=round(sum(t["usd"] for t in res[side]), 3), turns=res[side])
        branches = {b: drive.git(repo, "log", "--format=%h %s", f"main..{b}").stdout.splitlines()
                    for b in ("agent-a", "agent-b", "work")}
        branches["main"] = drive.git(repo, "log", "--format=%h %s", "main").stdout.splitlines()
        (out / "log.txt").write_text(drive.git(repo, "log", "--graph", "--oneline", "--all").stdout)
        states = glob.glob(f"{home}/data/acc/workspaces/*/landing/state.json")
        common = os.path.realpath(repo / ".git")
        for f in states:
            s = json.load(open(f))
            if any((x.get("home") or {}).get("commonDir") == common for x in s["sessions"].values()):
                shutil.copy(f, out / "landing.json")
        r = dict(scenario=name, k=k, off=off, sessions=sessions, branches=branches,
                 cart_tests={s: (where / s / "tests/test_cart.py").exists() for s in ("a", "b")})
        (out / "result.json").write_text(json.dumps(r, indent=1)); return r
    except Exception as e:
        (out / "error.txt").write_text(repr(e)); return dict(scenario=name, k=k, error=repr(e)[:300])
    finally:
        shutil.rmtree(where, ignore_errors=True)


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--home", required=True); a.add_argument("--tag", required=True)
    a.add_argument("--only", default=""); a.add_argument("--off", action="store_true", help="turn landing off first"); a.add_argument("--repeat", type=int, default=1); a.add_argument("--parallel", type=int, default=3)
    a = a.parse_args()
    home = RT / "homes" / a.home
    names = [n for n in SCENARIOS if not a.only or n in a.only.split(",")]
    jobs = [(n, k) for k in range(a.repeat) for n in names]
    with cf.ThreadPoolExecutor(a.parallel) as ex:
        for r in ex.map(lambda j: run(j[0], home, a.tag, j[1], a.off), jobs):
            if "error" in r: print(r["scenario"], r["k"], "ERROR", r["error"]); continue
            print(r["scenario"], r["k"], json.dumps({s: dict(holds=v["holds"], git=v["git"], pushed=v["pushed"],
                  uncommitted=len(v["uncommitted"]), usd=v["usd"]) for s, v in r["sessions"].items()}),
                  "branches", {b: len(c) for b, c in r["branches"].items()}, "cart tests", r["cart_tests"], flush=True)

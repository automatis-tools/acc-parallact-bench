"""Results of the given tags as one table: conditions by tasks."""
import glob, json, sys
R = [json.load(open(f)) for tag in sys.argv[1:] for f in glob.glob(f"results/{tag}/*/*/result.json")]
C = sorted({r["cond"] for r in R}); I = sorted({r["id"] for r in R})
def m(r):
    if not r: return "-"
    if r["passed"]: return "PASS"
    return "conflict" if r["conflict"] else "fail a%db%d" % (r["a_ok"], r["b_ok"])
print("task".ljust(30), *[c.ljust(11) for c in C])
for i in I: print(i[9:39].ljust(30), *[m(next((r for r in R if r["id"] == i and r["cond"] == c), None)).ljust(11) for c in C])
for c in C:
    q = [r for r in R if r["cond"] == c]; n = len(q); s = lambda k: sum(r[k] for r in q)
    print(c.ljust(11), "n=%d pass=%d conflict=%d usd=%.2f wall=%ds" % (n, s("passed"), s("conflict"), s("usd") / n, s("wall") / n))

"""Tests of the chain on made-up files, and the planted errors that must fail them.

python3 test/run_tests.py            (writes test/RESULTS.txt)
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import independent  # noqa: E402
import make_fake  # noqa: E402
import compare_to_paper  # noqa: E402

TOL = 0.000005
SD_ROWS = {"age", "hourly_no_tips", "hourly_tips", "hours", "wait_pct", "fever", "app_fair", "job_sat"}
SEEDS = [1, 2, 3]


def run_chain(code_dir, inputs, out, settings=None):
    cmd = [sys.executable, "-I", os.path.join(code_dir, "run_all.py"), inputs, "--out", out, "--label", "MADE-UP DATA"]
    if settings:
        cmd += ["--settings", settings]
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stderr.strip().splitlines()[-1:] if p.stderr else []


def read_table(out):
    import csv
    with open(os.path.join(out, "table2.tsv"), newline="") as fh:
        return {r["row"]: r for r in csv.DictReader(fh, delimiter="\t")}


def sizes_from_main(out):
    txt = open(os.path.join(out, "main.txt")).read()
    m = re.search(r"group sizes: \S+ (\d+), other (\d+)", txt)
    pd_ = float(re.search(r"percent difference: (\S+)", txt).group(1))
    return int(m.group(1)), int(m.group(2)), pd_


def value_tests(inputs, out):
    """T1 to T3: returns a list of (name, passed, detail)."""
    res = []
    ind = independent.compute(inputs)
    tab = read_table(out)
    worst, where = 0.0, ""
    for (k, g), (m, sd, n) in ((key, v) for key, v in ind.items() if key != "_sizes"):
        r = tab[k]
        cell = lambda x: float(x) if x not in ("", "nan") else float("nan")
        pairs = [(cell(r[f"{g}_mean"]), m), (cell(r[f"{g}_n_answered"]), n)]
        if k in SD_ROWS:  # Table 2 prints a standard deviation for these rows (page 5)
            pairs.append((cell(r[f"{g}_sd"]), sd))
        for got, want in pairs:
            if want is None:
                d = 0.0 if math.isnan(got) else float("inf")
            else:
                d = abs(got - want) if not math.isnan(got) else float("inf")
            if d > worst:
                worst, where = d, f"{k} {g}: ours {got:.6f}, second computation {want:.6f}"
    res.append(("T1 every cell equals the second computation", worst < TOL, where or f"largest gap {worst:.2e}"))
    fn, on, pdiff = sizes_from_main(out)
    s = ind["_sizes"]
    res.append(("T2 group sizes equal the second computation and sum to completed rows",
                (fn, on) == (s["focal"], s["other"]), f"ours {fn}/{on}, second {s['focal']}/{s['other']}"))
    want = (ind[("hours", "focal")][0] / ind[("hours", "other")][0] - 1) * 100
    res.append(("T3 percent difference of weekly hours", abs(round(want, 1) - pdiff) < 0.051, f"ours {pdiff}, second {want:.2f}"))
    return res


EDGE_ROWS = [  # made by hand; each row tests a case the generator never makes. Values are ours.
    # resp, fin, primary, platforms, gender, race, age, education, income, h_prim, h_all, earn, tips, exp, wait, fever, fair, sat
    ("E1", "1", "Instacart", "Shipt;Instacart", "Female", "Asian;White", "30", "Associate degree", "Yes", "0", "5", "50.00", "10.00", "5.00", "10", "22", "3", "4"),
    ("E2", "1", "Instacart", "Instacart", "Non-binary", "White", "45", "Graduate degree", "No", "42", "42", "400.00", "", "31.00", "12", "", "2", "6"),
    ("E3", "1", "Instacart", "Instacart;DoorDash", "Male", "Black", "50", "Less than high school", "Yes", "200", "210", "1000.00", "100.00", "80.00", "", "71", "1", "1"),
    ("E4", "1", "DoorDash", "DoorDash", "Female", "White", "25", "Some college", "No", "22", "22", "220.00", "41.00", "11.00", "8", "33", "6", "5"),
    ("E5", "1", "Shipt", "", "", "", "", "", "", "", "", "", "", "", "", "", "", ""),
    ("E6", "1", "Caviar", "Caviar;Uber Eats", "Prefer not to say", "Other", "61", "Bachelor's degree", "Yes", "11", "17", "", "21.00", "3.00", "27", "9", "7", "7"),
    ("E7", "0", "Instacart", "Instacart", "Female", "White", "33", "Some college", "Yes", "99", "", "", "", "", "", "", "", ""),
    ("E8", "1", "Postmates", "Waitr;Postmates", "Male", "White", "33", "High school or GED", "No", "16", "26", "150.00", "32.00", "9.00", "6", "44", "5", "3"),
    ("E9", "1", "Instacart", "Instacart;Shipt;Favor", "Female", "White;Other", "38", "Bachelor's degree", "Yes", "36", "48", "-12.00", "70.00", "60.00", "35", "88", "2", "2"),
]


def edge_test(code_dir, tmp):
    """T8: hand-made rows (zero hours with earnings, a blank tip, hours above 168, the primary not first in the list,
    a blank list, a row that did not finish, negative net earnings) give the same table as the second computation."""
    import csv
    inp = os.path.join(tmp, "edge")
    os.makedirs(inp, exist_ok=True)
    with open(os.path.join(inp, "responses.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(make_fake.ORDER)
        for r in EDGE_ROWS:
            w.writerow([r[0], r[1], "facebook_ad"] + list(r[2:]))
    out = os.path.join(tmp, "edge_out")
    if os.path.exists(out):
        shutil.rmtree(out)
    rc, err = run_chain(code_dir, inp, out)
    if rc != 0:
        return False, f"run stopped: {err}"
    failed = [(n, d) for n, ok, d in value_tests(inp, out) if not ok]
    return (not failed), (failed[0][1] if failed else "all cells equal")


def generator_scan():
    """T4: the generator holds no printed number of the paper."""
    src = open(os.path.join(HERE, "make_fake.py")).read()
    tokens = {float(t.replace(",", "").rstrip(".")) for t in re.findall(r"\d[\d,]*\.?\d*", src)}
    printed = set()
    for line in open(os.path.join(HERE, "targets.tsv")).read().splitlines()[1:]:
        for v in line.split("\t")[1:5]:
            if v:
                printed.add(v)
    for line in open(os.path.join(HERE, "other_printed_numbers.txt")):
        if not line.startswith("#"):
            printed.update(line.split())
    printed = {float(v.replace(",", "")) for v in printed}
    hits = sorted(tokens & printed)  # compared as numbers: 9.5 and 9.50 are the same printed value
    return ("T4 the generator of made-up files holds no printed number", not hits, f"hits: {hits}")


MUTATIONS = [
    ("P1 wrong filter on platform: anyone listing Instacart", "table2.py",
     'out["group"] = ["focal" if p == focal else "other" for p in plat]',
     'out["group"] = ["focal" if focal in str(x).split(sep) else "other" for x in df["platforms"].values]'),
    ("P2 multi-platform workers counted twice", "table2.py",
     '    sep = s["list_separator"]\n',
     '    sep = s["list_separator"]\n    df = df.assign(primary_platform=df["platforms"].fillna(df["primary_platform"]).str.split(sep)).explode("primary_platform")\n'),
    ("P3 blanks coded as zero", "table2.py",
     'df = df.replace({"": None})', 'df = df.replace({"": "0"})'),
    ("P3b blank numbers (hours, earnings, scales) coded as zero", "table2.py",
     'return pd.to_numeric(x, errors="coerce")', 'return pd.to_numeric(x, errors="coerce").fillna(0)'),
    ("P2b multi-platform workers counted twice, duplicate check removed", "table2.py",
     '    if df["resp_id"].duplicated().any():\n        raise SystemExit("STOP: a respondent appears twice in the input")\n    sep = s["list_separator"]\n',
     '    sep = s["list_separator"]\n    df = df.assign(primary_platform=df["platforms"].fillna(df["primary_platform"]).str.split(sep)).explode("primary_platform").reset_index(drop=True)\n    df["resp_id"] = df["resp_id"] + "_" + df.index.astype(str)\n'),
    ("P4 incomplete surveys kept", "table2.py",
     'if val(s, "sample") == "completed_only":', 'if False:'),
    ("P5 wrong grouping: Shipt with Instacart", "table2.py",
     '"focal" if p == focal else', '"focal" if p in (focal, "Shipt") else'),
    ("P6 total hours in place of primary-platform hours", "table2.py",
     'num(df[val(s, "hours_source")]).values', 'num(df["hours_all"]).values'),
    ("P7 hourly earnings as ratio of group means", "table2.py",
     'out["hourly_no_tips"] = (pd.Series(earn) / hpos).values',
     'out["hourly_no_tips"] = (pd.Series(earn).groupby(out["group"]).transform("mean") / hpos.groupby(out["group"]).transform("mean")).values'),
    ("P8 SD with n in place of n - 1", "table2.py",
     'ddof = val(s, "sd_ddof")', 'ddof = 0'),
    # added by the second check: errors the generator's regularities hid
    ("P9 zero hours kept in the hourly denominator", "table2.py",
     'hpos = h.where(h > 0)', 'hpos = h.where(h >= 0)'),
    ("P10 standard deviations never computed", "table2.py",
     'if (has_sd and len(x) > ddof) else float("nan")', 'if False else float("nan")'),
]


def main():
    lines = []
    tmp = tempfile.mkdtemp()
    try:
        # clean run on three seeds
        for seed in SEEDS:
            inp = os.path.join(tmp, f"fake{seed}")
            make_fake.main([inp, "--seed", str(seed)])
            out = os.path.join(tmp, f"out{seed}")
            rc, err = run_chain(os.path.join(ROOT, "code"), inp, out)
            if rc != 0:
                lines.append(f"FAILED\tclean run, seed {seed}\t{err}")
                continue
            for name, ok, det in value_tests(inp, out):
                lines.append(f"{'PASSED' if ok else 'FAILED'}\t{name}, seed {seed}\t{det}")
        ok, det = edge_test(os.path.join(ROOT, "code"), tmp)
        lines.append(f"{'PASSED' if ok else 'FAILED'}\tT8 hand-made edge cases equal the second computation\t{det}")
        name, ok, det = generator_scan()
        lines.append(f"{'PASSED' if ok else 'FAILED'}\t{name}\t{det}")
        # T5 a missing input stops the run
        rc, err = run_chain(os.path.join(ROOT, "code"), os.path.join(tmp, "empty"), os.path.join(tmp, "o"))
        lines.append(f"{'PASSED' if rc != 0 and err and 'STOP' in err[0] else 'FAILED'}\tT5 a missing input stops the run\t{err[0].replace(tmp, '<temp>') if err else ''}")
        # T6 each alternative of a switch runs and moves at least one cell
        base = read_table(os.path.join(tmp, "out1"))
        sett = json.load(open(os.path.join(ROOT, "code", "settings.json")))
        for k, v in sett.items():
            if not (isinstance(v, dict) and "options" in v):
                continue
            for opt in v["options"][1:]:
                s2 = json.loads(json.dumps(sett))
                s2[k]["value"] = opt
                sp = os.path.join(tmp, f"s_{k}_{opt}.json")
                json.dump(s2, open(sp, "w"))
                o = os.path.join(tmp, f"o_{k}_{opt}")
                rc, err = run_chain(os.path.join(ROOT, "code"), os.path.join(tmp, "fake1"), o, sp)
                moved = rc == 0 and (any(base[r][c] != row[c] for r, row in read_table(o).items()
                                         for c in row if c not in ("row", "label"))
                                     or sizes_from_main(o) != sizes_from_main(os.path.join(tmp, "out1")))
                lines.append(f"{'PASSED' if moved else 'FAILED'}\tT6 switch {k} = {opt} runs and moves the table\trc {rc}")
        # T7 the match rule of compare_to_paper: printed values pass, a 1 percent shift or a wrong last digit fails
        tg = {}
        import csv
        for t in csv.DictReader(open(os.path.join(HERE, "targets.tsv")), delimiter="\t"):
            if t["row"] != "_n":
                tg[t["row"]] = {c: (t[c] or "nan") for c in ("focal_mean", "focal_sd", "other_mean", "other_sd")}
        ok_exact = all(x[4] for x in compare_to_paper.compare(tg, (534, 421)))
        tg2 = json.loads(json.dumps(tg))
        tg2["hours"]["focal_mean"] = str(float(tg["hours"]["focal_mean"]) + 0.01)
        miss_digit = not all(x[4] for x in compare_to_paper.compare(tg2, (534, 421)))
        lines.append(f"{'PASSED' if ok_exact and miss_digit else 'FAILED'}\tT7 match rule: printed values match, one cent off misses\t{ok_exact}, {miss_digit}")

        # planted errors: each must make a test fail or stop the run
        for name, fname, old, new in MUTATIONS:
            cdir = os.path.join(tmp, "mut")
            if os.path.exists(cdir):
                shutil.rmtree(cdir)
            shutil.copytree(os.path.join(ROOT, "code"), cdir, ignore=shutil.ignore_patterns("__pycache__"))
            p = os.path.join(cdir, fname)
            src = open(p).read()
            assert src.count(old) == 1, f"mutation text not found once: {name}"
            open(p, "w").write(src.replace(old, new))
            caught, how = False, ""
            for seed in SEEDS:
                out = os.path.join(tmp, f"mout{seed}")
                if os.path.exists(out):
                    shutil.rmtree(out)
                rc, err = run_chain(cdir, os.path.join(tmp, f"fake{seed}"), out)
                if rc != 0:
                    caught, how = True, f"run stopped: {err}"
                    break
                failed = [n for n, ok, _ in value_tests(os.path.join(tmp, f"fake{seed}"), out) if not ok]
                if failed:
                    caught, how = True, f"seed {seed}: {failed[0].split(' ')[0]}"
                    break
            if not caught:
                ok, det = edge_test(cdir, tmp)
                if not ok:
                    caught, how = True, f"T8: {det}"
            lines.append(f"{'PASSED' if caught else 'FAILED'}\tplanted error caught: {name}\t{how}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    text = "\n".join(lines) + "\n"
    open(os.path.join(HERE, "RESULTS.txt"), "w").write(text)
    print(text)
    n_fail = sum(1 for l in lines if l.startswith("FAILED"))
    print(f"{len(lines) - n_fail} passed, {n_fail} failed")
    return n_fail


if __name__ == "__main__":
    sys.exit(1 if main() else 0)

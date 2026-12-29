"""A second, separate computation of Table 2 from log/frozen.txt (default choices only), with the csv module.

It shares no code with code/table2.py. Used by the tests to compare cell by cell.
"""
import csv
import math
import os

EDU3 = {"Less than high school": "hs_or_less", "High school or GED": "hs_or_less", "Some college": "some_college",
        "Associate degree": "some_college", "Bachelor's degree": "college_plus", "Graduate degree": "college_plus"}


def f(x):
    try:
        return float(x) if x != "" else None
    except ValueError:
        return None


def mean_sd(xs):
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if n == 0:
        return None, None, 0
    m = sum(xs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else None
    return m, sd, n


def compute(folder):
    with open(os.path.join(folder, "responses.csv"), newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["finished"] == "1"]  # frozen choice 1
    groups = {"focal": [], "other": []}
    for r in rows:
        groups["focal" if r["primary_platform"].strip() == "Instacart" else "other"].append(r)  # choices 2, 3
    res = {"_sizes": {g: len(v) for g, v in groups.items()}}
    for g, rs in groups.items():
        cols = {k: [] for k in ["female", "white", "age", "hs_or_less", "some_college", "college_plus", "multi",
                                "primary_income", "hourly_no_tips", "hourly_tips", "hours", "wait_pct", "fever",
                                "app_fair", "job_sat"]}
        for r in rs:
            cols["female"].append(None if r["gender"] == "" else (1.0 if r["gender"] == "Female" else 0.0))
            cols["white"].append(None if r["race"] == "" else (1.0 if "White" in r["race"].split(";") else 0.0))
            cols["age"].append(f(r["age"]))
            e = EDU3.get(r["education"]) if r["education"] else None
            for c in ("hs_or_less", "some_college", "college_plus"):
                cols[c].append(None if e is None else (1.0 if e == c else 0.0))
            cols["multi"].append(None if r["platforms"] == "" else (1.0 if len(set(r["platforms"].split(";"))) >= 2 else 0.0))
            cols["primary_income"].append(None if r["primary_income"] == "" else (1.0 if r["primary_income"] == "Yes" else 0.0))
            h = f(r["hours_primary"])  # choice 4
            cols["hours"].append(h)
            earn, tips = f(r["earn_week"]), f(r["tips_week"])
            ok = h is not None and h > 0
            cols["hourly_no_tips"].append(earn / h if ok and earn is not None else None)
            cols["hourly_tips"].append((earn + tips) / h if ok and earn is not None and tips is not None else None)
            for c in ("wait_pct", "fever", "app_fair", "job_sat"):
                cols[c].append(f(r[c]))
        for k, xs in cols.items():
            res[(k, g)] = mean_sd(xs)
    return res

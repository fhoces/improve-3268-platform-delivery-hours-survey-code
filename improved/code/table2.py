"""Table 2 of Griesbach, Reich, Elliott-Negri and Milkman (2019), from survey answers of the shape the paper describes.

Code of ours, written from the paper (pages 4, 5, 8, 9 and footnote 3). Never run on the authors' data.
Every open choice is read from settings.json; log/frozen.txt gives the reasons.
"""
import json
import math

import pandas as pd

ROWS = [  # (key, label as in Table 2, has a standard deviation)
    ("female", "Female (0/1)", False),
    ("white", "White (0/1)", False),
    ("age", "Age", True),
    ("hs_or_less", "High school or less (0/1)", False),
    ("some_college", "Some college (0/1)", False),
    ("college_plus", "College degree or more (0/1)", False),
    ("multi", "Works on multiple platforms (0/1)", False),
    ("primary_income", "Delivery work is primary income (0/1)", False),
    ("hourly_no_tips", "Gross hourly earnings (not including tips)", True),
    ("hourly_tips", "Gross hourly earnings (including tips)", True),
    ("hours", "Weekly hours", True),
    ("wait_pct", "Percentage of work time waiting for jobs", True),
    ("fever", "I would work with fever (0-100)", True),
    ("app_fair", "App is fair to me (1-7)", True),
    ("job_sat", "Job satisfaction (1-7)", True),
]


def val(s, key):
    v = s[key]
    return v["value"] if isinstance(v, dict) and "value" in v else v


def load(path, s):
    cols = {k: v for k, v in s["columns"].items() if not k.startswith("_")}
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [v for v in cols.values() if v not in raw.columns]
    if missing:
        raise SystemExit(f"STOP: columns missing from {path}: {missing}")
    df = raw[list(cols.values())].copy()
    df.columns = list(cols.keys())
    df = df.replace({"": None})
    return df


def num(x):
    return pd.to_numeric(x, errors="coerce")


def build_person_rows(df, s):
    """One row per respondent kept in the sample, with the variables of Table 2. Blanks stay blank."""
    if val(s, "sample") == "completed_only":
        df = df[num(df["finished"]) == 1].copy()
    if df["resp_id"].duplicated().any():
        raise SystemExit("STOP: a respondent appears twice in the input")
    sep = s["list_separator"]
    yes = s["yes_value"]
    focal = val(s, "focal_platform")
    out = pd.DataFrame({"resp_id": df["resp_id"].values})
    plat = df["primary_platform"].fillna("").str.strip()
    if (plat == "").any():
        raise SystemExit("STOP: a kept respondent has no primary platform (page 5: every respondent is in one group)")
    out["group"] = ["focal" if p == focal else "other" for p in plat]

    g = df["gender"]
    if val(s, "female_other_answers") == "zero":
        out["female"] = [None if x is None else float(x == "Female") for x in g]
    else:
        out["female"] = [None if x is None else (1.0 if x == "Female" else (0.0 if x == "Male" else None)) for x in g]

    def white(x):
        if x is None:
            return None
        parts = [p.strip() for p in x.split(sep) if p.strip()]
        if val(s, "white_def") == "any_mention":
            return float("White" in parts)
        return float(parts == ["White"])
    out["white"] = [white(x) for x in df["race"]]
    out["age"] = num(df["age"]).values

    emap = val(s, "education_map")
    edu = [None if x is None else emap.get(x, "UNMAPPED") for x in df["education"]]
    if "UNMAPPED" in edu:
        bad = sorted({x for x, e in zip(df["education"], edu) if e == "UNMAPPED"})
        raise SystemExit(f"STOP: education answers not in the map: {bad}")
    for cat in ("hs_or_less", "some_college", "college_plus"):
        out[cat] = [None if e is None else float(e == cat) for e in edu]

    def n_platforms(x):
        if x is None:
            return None
        return len({p.strip() for p in x.split(sep) if p.strip()})
    out["multi"] = [None if n_platforms(x) is None else float(n_platforms(x) >= val(s, "multi_platform_def"))
                    for x in df["platforms"]]
    out["primary_income"] = [None if x is None else float(x == yes) for x in df["primary_income"]]

    hours = num(df[val(s, "hours_source")]).values.astype(float)
    trim = val(s, "hours_trim_above")
    if trim is not None:
        hours = [h if (math.isnan(h) or h <= trim) else float("nan") for h in hours]
    out["hours"] = hours
    earn = num(df["earn_week"]).values.astype(float)
    if val(s, "expenses") == "deduct":
        earn = earn - num(df["expenses_week"]).values.astype(float)
    tips = num(df["tips_week"]).values.astype(float)
    h = pd.Series(out["hours"]).astype(float)
    hpos = h.where(h > 0)
    out["hourly_no_tips"] = (pd.Series(earn) / hpos).values
    out["hourly_tips"] = ((pd.Series(earn) + pd.Series(tips)) / hpos).values
    for k in ("wait_pct", "fever", "app_fair", "job_sat"):
        out[k] = num(df[k]).values
    return out


def table2(person, s):
    keys = [k for k, _, _ in ROWS]
    p = person.copy()
    for k in keys:
        p[k] = pd.to_numeric(p[k], errors="coerce").astype(float)
    if val(s, "missing") == "listwise":
        p = p.dropna(subset=keys)
    ddof = val(s, "sd_ddof")
    recs = []
    sizes = person.groupby("group").size()
    for k, label, has_sd in ROWS:
        rec = {"row": k, "label": label}
        for grp in ("focal", "other"):
            x = p.loc[p["group"] == grp, k].dropna()
            rec[f"{grp}_mean"] = float(x.mean()) if len(x) else float("nan")
            rec[f"{grp}_sd"] = float(x.std(ddof=ddof)) if (has_sd and len(x) > ddof) else float("nan")
            rec[f"{grp}_n_answered"] = int(len(x))
        recs.append(rec)
    tab = pd.DataFrame(recs)
    header = {"focal_n": int(sizes.get("focal", 0)), "other_n": int(sizes.get("other", 0))}
    return tab, header


def pct_difference(tab, s, row="hours"):
    r = tab.set_index("row").loc[row]
    if val(s, "pct_difference_base") == "other":
        return (r["focal_mean"] / r["other_mean"] - 1) * 100
    return (1 - r["other_mean"] / r["focal_mean"]) * 100


def load_settings(path):
    with open(path) as f:
        return json.load(f)

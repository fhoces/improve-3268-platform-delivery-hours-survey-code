"""Run the whole chain: python3 code/run_all.py <inputs folder> [--out <folder>] [--settings <file>]

The inputs folder must hold responses.csv (one row per person who began the survey). Writes table2.tsv, main.txt,
choices.tsv and checks.txt to the output folder (default: out/ next to code/).
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import table2 as t2  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out"))
    ap.add_argument("--settings", default=os.path.join(HERE, "settings.json"))
    ap.add_argument("--label", default="", help="a line written at the top of main.txt, e.g. 'MADE-UP DATA'")
    a = ap.parse_args(argv)
    src = os.path.join(a.inputs, "responses.csv")
    if not os.path.exists(src):
        raise SystemExit(f"STOP: {src} is missing. The survey answers are private to the authors; see IMPROVEMENT-REPORT.md.")
    os.makedirs(a.out, exist_ok=True)
    s = t2.load_settings(a.settings)
    df = t2.load(src, s)
    person = t2.build_person_rows(df, s)
    tab, header = t2.table2(person, s)
    tab.to_csv(os.path.join(a.out, "table2.tsv"), sep="\t", index=False, float_format="%.6f")

    hrs = tab.set_index("row").loc["hours"]
    pdiff = t2.pct_difference(tab, s)
    with open(os.path.join(a.out, "main.txt"), "w") as f:
        if a.label:
            f.write(a.label + "\n")
        f.write(f"group sizes: {s['focal_platform']['value']} {header['focal_n']}, other {header['other_n']}\n")
        f.write(f"weekly hours, {s['focal_platform']['value']}: {hrs['focal_mean']:.2f} ({hrs['focal_sd']:.2f}), "
                f"answered {hrs['focal_n_answered']}\n")
        f.write(f"weekly hours, other: {hrs['other_mean']:.2f} ({hrs['other_sd']:.2f}), answered {hrs['other_n_answered']}\n")
        f.write(f"percent difference: {pdiff:.1f}\n")

    with open(os.path.join(a.out, "choices.tsv"), "w") as f:
        f.write("switch\tvalue\tplace in the paper\n")
        for k, v in s.items():
            if isinstance(v, dict) and "value" in v:
                f.write(f"{k}\t{v['value']}\t{v.get('place', '')}\n")

    checks = []
    n_kept = len(person)
    checks.append(("group sizes sum to the kept respondents", header["focal_n"] + header["other_n"], n_kept,
                   header["focal_n"] + header["other_n"] == n_kept))
    checks.append(("no respondent counted twice", int(person["resp_id"].duplicated().sum()), 0,
                   not person["resp_id"].duplicated().any()))
    raw_hours = t2.num(df[t2.val(s, "hours_source")])
    over = int((raw_hours > 168).sum())
    checks.append(("diagnostic: answers of more than 168 weekly hours (kept unless hours_trim_above is set)", over, "-", True))
    with open(os.path.join(a.out, "checks.txt"), "w") as f:
        for name, got, want, ok in checks:
            f.write(f"{'PASSED' if ok else 'FAILED'}\t{name}\t{got}\t{want}\n")
    if not all(c[3] for c in checks):
        raise SystemExit("STOP: a structural check failed, see checks.txt")
    return tab, header, pdiff


if __name__ == "__main__":
    main()

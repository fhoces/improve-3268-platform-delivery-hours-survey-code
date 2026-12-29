"""Compare a table2.tsv made from the authors' survey file with the printed Table 2 (for whoever has the data).

python3 test/compare_to_paper.py <out folder with table2.tsv and main.txt>

Match rule (log/frozen.txt): within 4 percent in levels and the same direction, AND rounding to the printed digits
(every number of Table 2 has two decimals or fewer printed, so the rounding test applies to all). Gate first: the
group sizes 534 and 421.
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def decimals(s):
    return len(s.split(".")[1]) if "." in s else 0


def match(got, printed):
    p = float(printed)
    band = abs(got - p) <= 0.04 * abs(p) and (got >= 0) == (p >= 0)
    rounds = round(got, decimals(printed)) == round(p, decimals(printed))
    return band and rounds


def compare(table_rows, sizes):
    """table_rows: {row: {focal_mean, focal_sd, other_mean, other_sd}}; sizes: (focal_n, other_n)."""
    lines = []
    with open(os.path.join(HERE, "targets.tsv"), newline="") as fh:
        for t in csv.DictReader(fh, delimiter="\t"):
            for col in ("focal_mean", "focal_sd", "other_mean", "other_sd"):
                if not t[col]:
                    continue
                if t["row"] == "_n":
                    got = sizes[0] if col.startswith("focal") else sizes[1]
                    ok = got == int(t[col])
                else:
                    got = float(table_rows[t["row"]][col])
                    ok = match(got, t[col])
                lines.append((t["row"], col, got, t[col], ok))
    return lines


def main(folder):
    rows = {}
    with open(os.path.join(folder, "table2.tsv"), newline="") as fh:
        for r in csv.DictReader(fh, delimiter="\t"):
            rows[r["row"]] = r
    txt = open(os.path.join(folder, "main.txt")).read()
    m = re.search(r"group sizes: \S+ (\d+), other (\d+)", txt)
    sizes = (int(m.group(1)), int(m.group(2)))
    lines = compare(rows, sizes)
    for row, col, got, want, ok in lines:
        print(f"{'MATCH' if ok else 'MISS'}\t{row}\t{col}\t{got}\t{want}")
    main_ok = all(ok for row, col, _, _, ok in lines if row == "_n" or (row == "hours" and col.endswith("mean")))
    print("MAIN NUMBER (weekly hours, both groups, after the n gate):", "MATCH" if main_ok else "MISS")


if __name__ == "__main__":
    main(sys.argv[1])

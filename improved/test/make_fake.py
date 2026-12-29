"""Made-up survey files of the shape the paper describes (pages 4 and 5). They mean nothing.

python3 test/make_fake.py <out folder> [--seed N]

One row per person who began the survey; people who did not finish leave the later questions blank. Every
parameter below is our own and none comes from the paper's tables or text.
"""
import argparse
import csv
import os
import random

PLATFORMS = ["Instacart", "Shipt", "DoorDash", "Postmates", "Uber Eats", "GrubHub"]
WRITE_INS = ["Favor", "Caviar", "Waitr"]
EDU = ["Less than high school", "High school or GED", "Some college", "Associate degree",
       "Bachelor's degree", "Graduate degree"]
RACES = ["White", "Black", "Asian", "American Indian", "Other"]
ORDER = ["resp_id", "finished", "channel", "primary_platform", "platforms", "gender", "race", "age", "education",
         "primary_income", "hours_primary", "hours_all", "earn_week", "tips_week", "expenses_week", "wait_pct",
         "fever", "app_fair", "job_sat"]
# the order in which the questions are asked; a person who stops leaves everything after the stop blank
ASKED = ORDER[3:]


def blank(rng, p):
    return rng.random() < p


def person(rng, i, finished):
    grocery = rng.random() < 0.53
    primary = rng.choice(["Instacart", "Instacart", "Shipt"]) if grocery else rng.choice(PLATFORMS[2:] + WRITE_INS)
    others = []
    if rng.random() < 0.44:
        pool = [p for p in PLATFORMS + WRITE_INS if p != primary]
        others = rng.sample(pool, rng.choice([1, 1, 2, 3]))
    focal = primary == "Instacart"
    hp = max(0.0, round(rng.gauss(27.5 if focal else 21.0, 12.0 if focal else 9.2)))
    if rng.random() < 0.02:
        hp = float(rng.choice([0, 0, 170, 200]))
    ha = hp + (round(abs(rng.gauss(9.0, 6.0))) if others else 0.0)
    earn = round(max(0.0, hp * rng.gauss(10.7 if focal else 11.6, 3.9)), 2)
    tips = round(max(0.0, hp * rng.gauss(3.1, 1.7)), 2)
    exp = round(max(0.0, hp * rng.gauss(1.3, 0.55)), 2)
    race = rng.choice(RACES) if rng.random() < 0.31 else "White"
    if rng.random() < 0.07:
        race = race + ";" + rng.choice([r for r in RACES if r != race])
    rec = {
        "resp_id": f"R_{i:05d}",
        "finished": "1" if finished else "0",
        "channel": "facebook_ad" if rng.random() < 0.72 else "facebook_group",
        "primary_platform": primary,
        "platforms": ";".join([primary] + others),
        "gender": rng.choices(["Female", "Male", "Non-binary", "Prefer not to say"], [0.72, 0.24, 0.02, 0.02])[0],
        "race": race,
        "age": str(int(min(64, max(18, rng.gauss(39.5, 12.5))))),
        "education": rng.choice(EDU),
        "primary_income": "Yes" if rng.random() < 0.53 else "No",
        "hours_primary": f"{hp:g}",
        "hours_all": f"{ha:g}",
        "earn_week": f"{earn:.2f}",
        "tips_week": f"{tips:.2f}",
        "expenses_week": f"{exp:.2f}",
        "wait_pct": str(int(min(100, max(0, rng.gauss(22 if focal else 11, 14))))),
        "fever": str(int(min(100, max(0, rng.gauss(44 if focal else 31, 30))))),
        "app_fair": str(rng.randint(1, 4) if focal and rng.random() < 0.62 else rng.randint(1, 7)),
        "job_sat": str(rng.randint(1, 4) if focal and rng.random() < 0.62 else rng.randint(1, 7)),
    }
    # item blanks among those who finished: each later question left blank now and then
    for k in ASKED[2:]:
        if blank(rng, 0.06):
            rec[k] = ""
    if not finished:
        stop = rng.randint(1, len(ASKED) - 1)
        for k in ASKED[stop:]:
            rec[k] = ""
        # those who stop early differ: more hours reported, other platforms
        if rec["hours_primary"]:
            rec["hours_primary"] = f"{float(rec['hours_primary']) + 7:g}"
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args(argv)
    rng = random.Random(a.seed)
    n_done = rng.randint(260, 420)
    n_began = n_done + rng.randint(180, 330)
    flags = [True] * n_done + [False] * (n_began - n_done)
    rng.shuffle(flags)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "responses.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ORDER)
        w.writeheader()
        for i, fin in enumerate(flags, 1):
            w.writerow(person(rng, i, fin))
    return n_began, n_done


if __name__ == "__main__":
    print(main())

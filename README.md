# Improvement of "Algorithmic Control in Platform Food Delivery Work" (Griesbach, Reich, Elliott-Negri and Milkman)

Socius 5 (2019), https://doi.org/10.1177/2378023119870041.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the paper
by the census project, that turns a survey file of the shape the paper describes into Table 2 (workers who work mainly for Instacart against
those who work mainly for another platform, including weekly hours). It was tested on made-up files only and never run on the authors' data.
Everything is in `improved/`. It holds none of the authors' materials and no data.

## Where to get the original materials

- **The paper**: https://doi.org/10.1177/2378023119870041 (open access, Socius). The authors published no code and no data for it. Section 2 of
  the report lists the places searched.
- **The survey answers** (955 completed online surveys, October 2018 to February 2019): held by the authors, not public. Whoever obtains the
  file maps its column names in `improved/code/settings.json`.

## Running

Python 3 with pandas. From `improved/`:

    python3 test/run_tests.py                         # tests and planted errors on made-up files
    python3 code/run_all.py <folder with responses.csv>   # with the survey file
    python3 test/compare_to_paper.py out/             # compare with the printed Table 2

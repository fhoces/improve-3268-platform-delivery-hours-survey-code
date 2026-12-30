# Improvement report: Algorithmic Control in Platform Food Delivery Work

| | |
|---|---|
| Study | Algorithmic Control in Platform Food Delivery Work |
| Authors | Kathleen Griesbach, Adam Reich, Luke Elliott-Negri and Ruth Milkman, 2019 |
| Version used | Socius 5 (2019), https://doi.org/10.1177/2378023119870041 |
| Census score before | 2 of 6: method described in detail (a survey of 955 platform workers with its recruitment and the comparison of group averages stated, and 55 interviews); no code or data published |
| Census score after | 3 of 6: code written from the paper for Table 2, tested on made-up files; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus, under the census project's improvement protocol |
| Cost | 4.51 dollars at API list prices: 1.99 for the searches, the code and its checks and 2.52 for the second check and this repository |

## 1. Summary
The authors published no code and no data, so no number of the paper could be run. This repository adds code, written from the paper, that turns a survey file of the shape the paper describes into Table 2, the comparison of workers who work mainly for Instacart with those who work mainly for another platform. It was tested only on made-up files, so the new score says the method can be run as soon as the survey file exists, not that any number was reproduced.

## 2. What the authors published
The article only. No code, data or supplement is named in the text. Searched on 29 December 2026: DataCite (no candidate), GitHub (three searches, no result), Zenodo (no record of the authors or of this survey), the first author's ORCID list (articles only), the OpenAlex record of the article (no dataset). Not searched by script: the publisher's page (it refused the script when the study was scored), OSF (it refuses the network used) and Harvard Dataverse (down at the time).

## 3. What was improved
- `code/`: the chain from the survey file to Table 2. It keeps completed surveys only, puts each respondent in one group by the platform named as primary, and computes for each row of Table 2 the mean and standard deviation by group, from the answers given. Hourly earnings are computed per person, as weekly earnings after expenses divided by weekly hours (with and without tips), then averaged, as footnote 3 of the paper describes. It also prints the percent difference in weekly hours that the text on page 9 reports.
- `code/settings.json`: every choice the paper leaves open, each as a named switch with its place in the paper.
- `test/`: a generator of made-up survey files, a second computation of Table 2 written apart from the chain, the tests, the planted errors and the printed targets of Table 2 with a script that compares a real run with them.

## 4. How it was checked
- On made-up files of three seeds, every cell of the chain's Table 2 equals the second computation to less than 0.000005, and the group sizes agree and add up to the completed surveys.
- Twelve planted errors, each a change in a copy of the code, were each caught: Instacart group taken as anyone who lists Instacart; workers on several platforms counted once per platform (twice, once with the duplicate check removed); blank answers coded as zero (twice); incomplete surveys kept; Shipt grouped with Instacart; hours on all platforms in place of hours on the primary platform; hourly earnings as a ratio of group means; standard deviations with n in place of n minus 1; zero weekly hours kept in the denominator of hourly earnings; standard deviations left blank.
- A small hand-made file holds cases the made-up files never contain (zero hours with earnings, a blank tip, hours above 168, the primary platform not first in the list, a blank list, negative net earnings). The chain gives the same table on it as the second computation.
- Every alternative of every switch runs and changes the output. A missing input stops the run with a message.
- The generator of made-up files holds none of the numbers printed in the paper (a scan, part of the tests).
- The comparison script passes on the printed values themselves and fails when the main number is one cent off.
- The tests were run again from a clean copy and gave the same results.
- A second check by a new agent wrote its own version of the Table 2 step from the paper and the frozen note before reading the code. On made-up files of three seeds it agrees with the chain on every cell (less than 0.000005) and on every count of answers. It found that the generator used one value printed in Table 2 (as a spread of made-up hours), that the scan compared numbers as text and so missed it, and that an error in the denominator of hourly earnings passed the tests. The value was changed, the scan now compares numbers, and a test and two planted errors were added. No number of the chain changed except on made-up files.

## 5. What it does not do
It reproduces no number of the paper: the survey answers are private. The numbers the code prints on made-up files mean nothing. It does not cover Table 3 (the regressions of job satisfaction and fairness) or the 55 interviews, on which the paper's account of how Instacart controls its workers mainly rests (page 3). The wording of the survey questions is not known, so the column names and answer codes of the made-up files are ours.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`; the reasons are in `log/frozen.txt`.
- Sample: completed surveys only (page 4 says the results rest on the 955 completed surveys).
- Groups: one group per respondent, by the primary platform, Instacart against all others (page 5).
- Hours: hours a week on the primary platform (page 9 speaks of hours on the platform). Alternative: hours on all platforms.
- Blank answers: each row's mean uses those who answered that question; blanks are never zero. Alternative: drop anyone with a blank in any row.
- Standard deviation with n minus 1. Alternative: n.
- No cap on reported hours (the paper names none). Alternative: blank above 168 a week.
- Earnings: the reported weekly figure is taken as already net of expenses (footnote 3, page 8, and the footnote on page 9 say respondents estimated earnings after expenses). Table 2 calls the rows gross; footnote 3 says taxes were not taken out, so gross is read as before taxes. Alternative: subtract reported expenses. Hours in the denominator follow the hours switch.
- Female: every answer other than female counts 0. Alternative: blank. White: any mention of white. Alternative: white alone.
- Education: an associate degree counts as some college. Alternative: college degree or more.
- Percent difference with the other platforms as the base (page 9 gives 36 percent, which this base yields from the printed means).

## 7. How to get the data
The survey answers are held by the authors. No public copy exists as of 29 December 2026. Whoever obtains the file maps its column names in `code/settings.json` and places it as `responses.csv` in a folder. The repository holds no data.

## 8. How to run it
Python 3.11 with pandas 2.2. From the folder `improved/`:
- Tests on made-up files: `python3 test/run_tests.py` (writes `test/RESULTS.txt`).
- Made-up file alone: `python3 test/make_fake.py <folder>`.
- With the survey file: `python3 code/run_all.py <folder with responses.csv>`, then `python3 test/compare_to_paper.py out/`.

## 9. Files
Everything is in `improved/`. The authors published no materials, and this repository holds none of theirs.
- `code/`: `run_all.py`, `table2.py`, `settings.json`.
- `test/`: `make_fake.py`, `independent.py`, `run_tests.py`, `compare_to_paper.py`, `targets.tsv`, `other_printed_numbers.txt`, `RESULTS.txt`.
- `log/frozen.txt`: the note written before any code ran (in this public copy, one long quote of the paper is paraphrased). `out/`: `main.txt` (what the chain does and does not compute) and `choices.tsv` (every switch with its place in the paper). `search/SEARCH.md`: the search for materials of the authors.
- `inputs/`: `README.txt` and `SOURCES.tsv`, which say what input the chain needs; no data.

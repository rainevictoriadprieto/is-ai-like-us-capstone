# Analysis code, round two

For the second collection: 100 main runs and 10 per alternative setup, for each model and language (560 conversations). Turns collected answers into every table and chart in Section 8 of the paper. The only model results in this folder are round one's registered numbers, in `round_one_results.csv`. They are shown beside round two and never enter its tests.

## Run it

Python 3.10 or later, with `pip install -r analysis/requirements.txt`. In a Windows terminal the command below is the same.

Put this folder inside the kit, as `analysis/` next to `code_replies.py`, and run from the kit folder:

```
python analysis/analyze.py --humans "path/to/respondents_v2 (do not share).csv"
```

It reads `data/main/` and writes `results/analysis/`. The respondent file is private, so it stays outside the kit and you say where it is. In Google Colab, upload it to the session or point to your own Drive, and don't share a notebook that has it attached. `--answers`, `--items`, `--kit` and `--out` change the other locations.

Run it once all 560 conversations, in both languages, are collected, so that the seven tests are run together. As a safeguard, anything missing is reported as "not yet tested" and the results are marked preliminary.

## What comes out

| File | Paper |
| --- | --- |
| summary.md | Every result in sentences |
| all_tables.xlsx | All the tables below, one per sheet |
| tests | The seven tests with Holm-adjusted p-values (7.7) |
| h1, topics, direction, item_divergence, benchmark | 8.2 |
| h2 | 8.3 |
| h3, subgroups, regression | 8.4 |
| runs, response_types, stability | 8.1 |
| topic_checks, robustness | 8.5 |
| answer_shares | Answers to all 29 items, including the four in 8.6 |
| beside_round_one | The seven tests, typicality and topic gaps of both rounds side by side |
| Nine PNG charts | 8.1 to 8.4, plus the two rounds side by side |

## Labels

File names and charts say `SIMULATED` for made-up answers and `PRELIMINARY` until every planned run is in and all seven tests are done. Pilot replies, and conversations not marked as round two, are refused. After the hand coding is scored, add `--hand-coding-done` to remove the PRELIMINARY label.

The bootstrap seed and the hand-coding sample seed are both 20261229. The sample keeps round one's rule: 25 replies per model and language, up to 10 of them difficult.

## Files

| File | Job |
| --- | --- |
| items.csv | Copy of human-reference/items.csv, version 2 (agreed ratings). The run stops if it doesn't match the respondent file |
| core.py | Scores, Rao-Wu bootstrap, p-values, Holm, size matching, bias correction (Appendix D1 to D3) |
| analyze.py, charts.py, summary.py | The analysis, charts and write-up |
| round_one_results.csv | Round one's registered results, copied as they were |
| validate_parser.py | The 100-reply accuracy check and kappa (7.6, D4) |
| simulate.py | Makes fake answers to test the code |
| checks_d5.py | The implementation checks in Appendix D5 |

## Privacy

The respondent file cannot be redistributed. The code reads it but writes only group-level results. Keep `human-reference/private/` out of any public repository.

## Older survey years (Section 7.8)

`older_waves.py` puts Filipino answers from 1996, 2001 and 2012 beside 2019. It uses no model data, runs separately, and is descriptive only: none of the seven tests change.

    python analysis/older_waves.py --humans RESPONDENTS_2019_CSV --wave1996 FILE --wave2001 FILE --wave2012 FILE

`older_waves_crosswalk.csv` lists, for each question and year, the variable, whether it is compared, and why not. **Status 2026-12-28:** final, run on the real 1996, 2001 and 2012 files. Wording was checked against the Filipino questionnaires of all four years. Weights: 2001 from the file; 2012 from the adult populations in that survey's methodology questionnaire, because the file has none; 1996 has none either, so the 2001 weights stand in (equal weights or the 2012 weights flag the same question). The older files do not identify sample spots, so their intervals are too narrow and borderline changes should be read with care. The survey files cannot be redistributed, so keep them out of the shared folder.

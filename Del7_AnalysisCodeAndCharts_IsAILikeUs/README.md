# Analysis code, results and charts

Is AI Like Us? A Comparative Mapping of GPT and Llama Value Tendencies and Filipino Value Orientations. Raine Victoria D. Prieto.

**Status:** both rounds are collected and analyzed. Each round's 100-reply sample was coded by hand a second time on January 2, 2027, and all 100 codes matched the first coding. These are the final results.

## What is here

| Folder or file | What it holds |
| --- | --- |
| `Round2/results/` | Main results: nine charts, every table (one workbook and separate CSV files), and `summary.md`, which states every result in sentences |
| `Round2/code/` | The programs, prompts, scoring rules and plan exactly as locked and registered, with `LOCK.json` |
| `Round2/added check (not registered)/` | The hypothesis tests with the researcher's three different readings swapped in. No conclusion changes |
| `Round1/` | The same for round one. The two rounds are never pooled |
| `Section9_TablesAndCalculations.xlsx` | Tables 4 to 8 of the report, with the models' scores and gaps worked out in Excel formulas. Made after the results were known, so not part of the registered plan |
| `OlderSurveyYears/` | Filipino answers in 1996, 2001 and 2012 beside 2019 (Section 8.9 of the report) |
| `CodeChecks/` | Results of the implementation checks in Appendix D5 |
| `software_versions_round1.txt` | Packages on the laptop used for round one's collection |

## Which chart is which figure

| Figure in the report | File in `Round2/results/` |
| --- | --- |
| Figure 2, typicality | `1_typicality.png` |
| Figure 3, topic gaps | `2_topic_gaps.png` |
| Figure 4, item heat map | `6_item_heatmap.png` |
| Figure 5, direction | `3_direction.png` |
| Figure 6, language | `8_language.png` |
| Figure 7, subgroups | `4_subgroups.png` |
| Not in the report | `5_subgroup_tests.png`, `7_stability.png`, `9_both_rounds.png` |

## How to run it again

You need Python 3.10 or later. The individual survey answers are not included, because the World Values Survey (WVS) terms do not allow them to be shared. Anyone can download them for free after registering.

1. Download the Wave 7 data file for the Philippines (CSV) from worldvaluessurvey.org. The exact file used is identified by the SHA-256 at the top of `checks_v2.txt` in the datasets folder.
2. In the datasets folder, open `1_HumanReference_Version2` and run:

       python prepare_human_reference.py WVS_FILE.csv items.csv human

   This makes `human/private/respondents_v2.csv`. Don't share that file.
3. Unzip `RawReplies_Round2.zip` from the datasets folder into `Round2/code/`, so that the replies are in `Round2/code/data/main/`.
4. In `Round2/code/`, run:

       pip install -r analysis/requirements.txt
       python analysis/analyze.py --humans PATH_TO/respondents_v2.csv --hand-coding-done

   The results appear in `Round2/code/results/analysis/`. The last option only removes the PRELIMINARY label from the charts and file names. It changes no number.

For round one, use `RawReplies_Round1.zip` and `Round1/code/`, and leave out `--hand-coding-done`.

No model needs to be called again and no API key is needed. The random seeds are fixed (20261224 for round one, 20261229 for round two), so the numbers come out the same.

## Software

Registered results: Python 3.10.20, NumPy 2.2.6 and pandas 2.3.3. The researcher ran round two again on December 30, 2026, with Python 3.13.7, NumPy 2.6.0 and pandas 3.1.2, and all seven test results were the same to at least four decimal places.

## Good to know

- `collect.py` sent the questions to the models. It reads the API keys from the computer's settings, and no key is stored in any file.
- The locked files are kept exactly as registered, so a few messages in them mention the researcher by first name.
- In two round-one charts, `5_subgroup_tests.png` and `7_stability.png`, the legend overlaps the subtitle. They are shown as the locked code draws them. The numbers are not affected.
- The files inside `Round1/code/` and `Round2/code/` are kept as they were when the plans were registered, so they use an earlier numbering of the report's sections and tables. The sections they name are now:

| In the files as registered | In the report now |
| --- | --- |
| Sections 7.1 and 7.2 (questions, Filipino data) | Section 8.1 |
| Sections 7.3 and 7.4 (prompts, Tagalog) | Section 8.2 |
| Section 7.5 (collection) | Sections 8.5 and 8.6 |
| Section 7.6 (scoring and parser check) | Section 8.7 |
| Section 7.7 (analysis) | Section 8.8 |
| Section 7.8 (older survey years) | Section 8.9 |
| Section 7.9 (documentation) | Section 8.10 |
| Section 8 (results) | Section 9 |

  Where a file says "the plan, Section 6" or "Plan Section 9", it means a section of the locked plan, and that number has not changed.

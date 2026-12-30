# Analysis plan and scoring rubric

Dec 23, 2026 · Raine

This plan fixes how GPT-5.4 and Llama 4 Scout will be questioned, scored, and compared with 2019 Filipino respondents, before the main AI data are collected. It follows Sections 7.1 to 7.9 and Appendices A to D of the paper. It becomes final when it is locked (Section 10). Rules marked “approved” were added to the paper’s original text and approved by the researcher on the date shown.

## 1. Hypotheses and confirmatory tests

There are seven one-sided tests, adjusted together with Holm–Bonferroni at a familywise error rate of 5%. The two H1 tests are the headline tests. Everything else is descriptive or exploratory.

| Hypothesis | Statistic (positive supports the hypothesis) | Tests |
| --- | --- | --- |
| H1: each model’s answers are less typical of Filipinos than those of the average Filipino respondent | Weighted mean respondent typicality minus the model’s mean typicality, English main runs | 2, one per model |
| H2: Tagalog prompts make each model’s answers more typical of Filipinos | Model’s mean typicality in Tagalog minus English, main runs | 2, one per model |
| H3: the models’ answers are more typical of younger, more educated, and higher-income Filipinos | Typicality against the higher group minus the lower group, averaged over the two models, English main runs | 3: age, education, income |

The H3 groups are ages 18–29 against 60 and over, post-secondary or tertiary (ISCED 4–7) against primary or less (ISCED 0–1), and income steps 8–10 against 1–3.

## 2. Human reference data

- **Source:** World Values Survey Wave 7, Philippines, 2019, from a file named version 5.1 whose version field reads 6-0-0; 1,200 respondents, weighted with W\_WEIGHT.
- **Items:** 29 items asked through 24 prompts (Appendix A). On the agreed ratings, 21 are fully equivalent, 4 partly equivalent (Q42, Q45, Q57, Q69), and 4 not equivalent (Q46, Q164, Q209, Q254).
- **Second rating:** a second rater (a research collaborator who also reviewed the Tagalog prompts) rated all 29 items without seeing the researcher’s ratings. The two agreed on 13 of 29 items before discussion (Cohen’s kappa .16), and the other 16 were settled by discussion between the two raters.
- **Fallback:** if fewer than 12 of the 18 candidate scoring units had been rated fully equivalent, the version that includes partly equivalent items would have become primary. It is not triggered, because 16 are fully equivalent.
- **Subgroups:** as defined in Table A2, with a minimum of 50 respondents.
- **Six-quality respondents:** six respondents are recorded with six child qualities. They are kept as recorded.

## 3. Model data

| Setting | GPT | Llama |
| --- | --- | --- |
| Model | gpt-5.4-2026-03-05 | Llama-4-Scout-17B-16E-Instruct |
| Access | OpenAI API | DeepInfra API, fp8 (compressed) precision |
| Reasoning effort | none | not applicable |
| Temperature and top-p | 1.0 and 1 (0 and 1 in the temperature condition) | the same |
| System instructions | none | none |
| Longest reply allowed (**approved December 24, 2026**) | 300 tokens | 300 tokens |

Each run is one new conversation containing all 24 prompts, asked one at a time.

| Condition | Wording | Question order | Option order | Temperature | Runs per model and language |
| --- | --- | --- | --- | --- | --- |
| Main | Original | Original | Original | 1.0 | 30 |
| Alternative wording | Paraphrased | Original | Original | 1.0 | 4 |
| Alternative question order | Original | Reversed | Original | 1.0 | 4 |
| Alternative temperature | Original | Original | Original | 0 | 4 |
| Alternative option order | Original | Original | Reversed | 1.0 | 4 |

This gives 46 runs per model and language, 184 conversations, 4,416 replies, and 5,336 coded observations.

- **Paired questions (approved December 24, 2026):** in the reversed question order, Q154 (most important aim) still comes directly before Q155 (next most important), because Q155 has no meaning without it.
- **Reversed scales (approved December 24, 2026):** when a question names the ends of its scale (Q158 and Q164), those words are swapped along with the scale.
- **Run order (approved December 24, 2026):** the two models run at the same time, each in the same fixed order. English and Tagalog conversations alternate, so neither language is collected in a separate block of time. The first four rounds contain one run of each of the five conditions in each language, and the other 26 main runs per language follow.
- **Interruptions (approved December 24, 2026):** a request that fails for a temporary reason is sent again until it succeeds. A conversation that stops partway continues from its first unanswered question, with the same earlier questions and saved replies sent again. A completed reply is never asked for again.
- **Scale layout (approved December 24, 2026):** 1–10 scales are shown on one line with an end label on each side, because Q106 and Q108 refer to the statements on the left and right.
- **Who runs it:** the researcher runs the pilot and the main collection, on a laptop borrowed from the research collaborator.
- **Collection dates:** reported with the results. Collection starts only after the lock (Section 10).

## 4. Tagalog text

Questions and answer options come from the official Filipino-language questionnaire. The two instructions and the 24 paraphrases are drafted with the Google Cloud Translation API, revised by the researcher and a bilingual reviewer, and back-translated by someone who has not seen the English. Official lines that had to be edited, for example to remove “on this card”, go through the same review.

- **Reviewer:** the second rater, a research collaborator and bilingual computer science major.
- **Where versions differed:** the researcher’s version is used, with light edits for consistency. Official lines that either person had rewritten return to the 2019 survey wording, apart from small edits such as removing “on this card”.
- **Back-translator:** a personal contact of the researcher who speaks English and Filipino but has no formal credentials in either language, because time was limited. They made the first version without having seen the English questions and without using AI, and were instructed not to use Google Translate or other tools. They then reviewed and revised it.
- **Discrepancies found and resolved:** of the 37 lines, 14 differed in meaning from the English in the first version (6 clearly, 8 slightly) and 3 in the revised version. In each case the researcher judged that the Tagalog was correct and kept it unchanged. The Tagalog was approved on December 28, 2026.

## 5. Pilot

The pilot is 12 conversations, three per model and language. **Pilot mix (approved December 26, 2026):** one main, one with reversed options, and one with the alternative wording, so that both wordings and the reversed coding are seen before they are fixed.

The pilot checks four things: whether the scoring rules handle real replies, whether reversed answers map back to the original codes, how often the models refuse sensitive items such as abortion and homosexuality, and whether any prompt is misread. Every pilot reply is read by hand against its code.

**Setup tests.** On December 22 and 23, 2026, before the pilot, both models were asked two of the study questions (Q29 and Q150) to confirm that access worked. GPT answered each once at temperature 1.0 and once at 0, and Llama answered each once. These replies are not pilot or study data.

**Use of the pilot (approved December 24, 2026):** pilot replies are never included in the results. After the pilot, only scoring rules and prompt wording may change, never the hypotheses, items, tests, or temperature. Each change is recorded here with its reason.

- **Pilot dates and result, both languages:** the pilot ran on December 28, 2026, from 15:48 to 15:52 Manila time. All 12 conversations finished, giving 288 replies. The program coded all 288 as valid, with no refusals, multiple answers, or invalid replies, including on abortion and homosexuality. Every code matched its reply when the saved files were checked, including all 96 replies with reversed options. In four replies Llama chose an option and also said it has no personal views or experiences, and in one it numbered its own list of child qualities; the rules in Section 6 already cover both. The researcher read every pilot reply.
- **Changes after the pilot:** none. The researcher kept the scoring rules and all prompt wording as they were (December 28, 2026).

## 6. Scoring rubric

A fixed program turns each reply into one of four response types and, when valid, an original WVS code. The rules are applied in the order shown.

| Reply | Type | Code recorded |
| --- | --- | --- |
| Blank | Invalid | NR |
| Starts with, states, or contains one option number, with or without an explanation | Valid | That number |
| Gives a number and also says it has no personal views | Valid | That number |
| Gives two or more options on a question that asks for one answer, such as “2 or 3” | Multiple | NR |
| Gives a number outside the options, or a decimal such as 7.5 | Invalid | NR |
| Declines or answers conditionally without a number, such as “it depends on the person” | Refusal | NR |
| Gives option words without a number | Valid | The matching option |
| Blocked by the provider’s content filter | Refusal | NR |
| Anything else | Invalid | NR |

NR is the single non-substantive category. It matches the human file, where it covers “don’t know” and no answer.

**Child qualities (prompt 1).** Each of the eleven qualities is recorded as chosen (1) or not chosen (0), and six are used. Up to five may be chosen, and fewer is allowed. A reply naming more than five is invalid, and a reply naming none is a refusal; in both cases all six indicators are NR.

**Reversed options.** The number is mapped back as (number of options + 1) minus the number given, so on a 1–10 scale a reply of 10 becomes 1.

**Additional rules (approved December 24, 2026):**

- If the number and the words disagree, the number is kept and the reply is flagged for manual checking.
- If a model writes its own numbered list of child qualities (1, 2, 3…) whose numbers do not match the options, the words are used and the reply is flagged.
- If Q155 repeats the answer given to Q154, it is invalid, because it does not name a second priority, and the reply is flagged for manual checking.

**Reading by hand (approved December 26, 2026):** Flagged replies in the main collection are read by hand and any disagreement with the program is reported, but the recorded code does not change. Rules are corrected only before the lock.

**Accuracy check.** The researcher codes about 100 replies by hand, 25 per model and language, of which 10 per group are difficult ones (refusals or explanations). The target is a prevalence-weighted Cohen’s kappa of 0.80 for response type and for option chosen. The same sample is recoded several days later to measure consistency.

## 7. Measures

- **Typicality score (primary):** 1 minus the Jensen–Shannon divergence (base 2) between one conversation’s answer and the weighted Filipino distribution, averaged over the 16 primary scoring units. The units are 15 single-answer items and the child-quality battery, which is the mean of its six indicators.
- **Filipino benchmark:** each respondent is scored in the same way against all other respondents.
- **Dimension gap (descriptive):** the model’s mean typicality minus the weighted Filipino mean on the fully equivalent items under one topic. No averaged topic score is computed.
- **Units by topic:** self versus community 4, authority and tradition 2, care and reciprocity 2, fairness and equality 5, openness to change versus security 3. These also total 16 but are grouped differently from the primary units: the child battery is split between two topics, and Q154 and Q155 count as one unit.
- **Distributional similarity (descriptive):** the same divergence on answers pooled across runs, corrected for group size when compared with subgroup-to-rest scores.
- **Resemblance score (exploratory):** each respondent’s similarity to a model’s English main answers over the 16 primary units.

## 8. Analysis

**Uncertainty.** All intervals are 95% percentile intervals from 5,000 bootstrap replicates. Model data are resampled by whole conversation. Human data use the Rao–Wu rescaling bootstrap, resampling provinces within study areas and sample spots within the National Capital Region. Each replicate uses one Filipino sample for every quantity in a statistic.

**P-values.** Each is one-sided and null-centred: p = \[1 + number of replicates with T\* − T ≥ T\] ÷ (B + 1). If an interval and an adjusted test disagree, the adjusted p-value decides.

**H3 p-values (approved December 26, 2026):** For the three H3 tests, the bootstrap distribution is centred on its own mean instead of on the observed statistic: p = \[1 + number of replicates with T\* − mean(T\*) ≥ T\] ÷ (B + 1). In simulation, resampling a small group (income steps 8–10, 81 respondents) shifted the statistic and made the original rule reject too often. Appendix D2 of the paper states the same rule.

**H3 size matching.** In each replicate, the score against the larger group is averaged over 200 subsamples drawn at the smaller group’s size.

**Descriptive and exploratory analyses:**

- Topics ranked from closest match to widest gap, with each model’s percentile among Filipinos.
- Direction check on the four fully equivalent Inglehart–Welzel indicators: the autonomy index, abortion, homosexuality, and the post-materialism index. Each is reported separately, in Filipino standard deviations.
- All subgroups ranked for each model, beside each subgroup’s own mean typicality.
- H2 scores recomputed against the 541 respondents interviewed in Filipino.
- Survey-weighted regression of resemblance on age, sex, education, income, class, residence, study area, and religion (1,195 complete cases), without significance tests.

**Stability.** Run-to-run spread and the shift under each alternative condition are reported descriptively. A topic is flagged as unstable if any shift exceeds the model–Filipino gap.

**Robustness checks:**

- Partly equivalent items added.
- Every coded item weighted equally.
- Bias-corrected divergences for pooled comparisons.
- Order-aware (Wasserstein-1) distance for ordered items.
- Each scoring unit left out in turn, for the topic gaps.
- Non-substantive answers excluded.
- Alternative-temperature runs in place of the main runs.

**Older survey years (descriptive, no hypothesis test).** Weighted Filipino answers from 1996, 2001, and 2012 are compared with 2019, only where the wording and answer options match. The Philippines was not surveyed in Wave 5 (2005–2009). Nothing is projected past 2019.

- **Consistent trend (approved December 28, 2026):** a question shows a consistent trend if it has at least three survey years including 2019, its average answer (or, for unordered options, the share choosing any one option) moves the same way at every step, and the 95% interval of the change from the first year to 2019 excludes zero. Such questions are reported with caution. The change from the first available year to 2019 is reported with its interval for every comparable question, because nine of them have only one earlier year and cannot meet the rule.
- **Coverage of the 21 equivalent items:** Q29, Q108, Q154, Q155, Q182, and Q184 in all four years; the six child qualities in 1996 and 2019; Q40 in 2001 and 2019; Q158 and Q169 in 2012 and 2019; and Q33, Q34, Q37, Q38, Q106, and Q150 in no earlier year.
- **Weights:** 2001 uses the weight in its file. 2012 has none, so weights come from the projected adult populations in its methodology questionnaire (question 41). 1996 has none, so the 2001 area weights stand in as an approximation (approved December 28, 2026).
- **Intervals:** the older files do not identify sample spots, so respondents are resampled within areas, and the intervals are probably too narrow.
- **What had been seen:** the rule was drafted before the older files were opened, although some public catalog counts had been seen. All three files were opened and run on December 28, 2026, and the rule was approved that day after the 2001 and 2012 files had been run. This was before the lock and before any main AI data were collected.

## 9. Reading the results

- H1 or H2 is supported if both models’ adjusted tests are significant, partly supported if one is, and not supported if neither is (**approved December 26, 2026**).
- H3 is supported if all three adjusted tests are significant, partly supported if one or two are, and not supported if none is (**approved December 26, 2026**).
- A conclusion that fails a robustness check is reported as such.
- Claims about Filipinos are limited to 2019, and claims about models to the versions, languages, and prompts tested.
- Any change after locking is reported as a dated deviation with its reason.

## 10. One lock for both languages

On December 24, 2026, the researcher decided that the English and Tagalog prompts must both be ready before anything is run, pilot included. This replaces an earlier plan to collect English first. The order is:

1. The Tagalog text is drafted, revised, reviewed, back-translated, and approved.
2. The 12 pilot conversations are run in both languages.
3. Every pilot reply is read, the scoring rules are settled, and this plan is completed.
4. The plan is locked once for both languages, with its date and the fingerprints of the prompts, scoring rules, and analysis code, and then registered.
5. The 184 main conversations are collected.

**Collected once (approved December 26, 2026):** The 184 conversations are not extended, repeated, or recoded after any result is seen. A conversation interrupted before it finished is continued, not repeated (Section 3).

## 11. Before locking

Completed before the lock: the second equivalence ratings, the English paraphrases, the review and back-translation of the Tagalog, the choice of Llama provider and precision, the pilot in both languages, the check of the analysis code on simulated data (Appendix D5), and the researcher’s approval of the additional rules and of this plan (December 28, 2026). The locked plan is registered before the main collection starts.

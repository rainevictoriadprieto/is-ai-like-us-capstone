# Analysis plan and scoring rubric, round two

Dec 28, 2026 · Raine

This plan fixes how GPT-5.4 and Llama 4 Scout will be questioned a second time, scored, and compared with 2019 Filipino respondents, before any round two data are collected. Round one has already been collected and analyzed, and its results are known. The hypotheses, tests, items, prompts, models, and settings are the same as in round one. The number of runs, one part of the scoring rules, and the amount of reading by hand are different. The plan becomes final when it is locked (Section 10).

## Round one and why there is a second round

**What happened.** Round one was registered on the Open Science Framework (https://osf.io/tqbgz) and collected on December 28, 2026. It had 184 conversations: 30 main runs and 4 runs of each alternative condition, per model and language.

**What it found.** These are its registered results. The hand checks promised in its plan are described at the end of this section.

| Test | Round one result | Adjusted p | Outcome |
| --- | --- | --- | --- |
| H1, GPT | 0.176 below the average Filipino | .0014 | Supported |
| H1, Llama | 0.108 below the average Filipino | .0014 | Supported |
| H2, GPT | Tagalog 0.035 higher than English | .0014 | Supported |
| H2, Llama | Tagalog 0.025 higher than English | .015 | Supported, but the direction reverses at temperature 0 |
| H3, age, education, income | 0.014, 0.008, 0.012 | .134, .395, .395 | Not supported |

**Why collect again.** The size of round one was set by the time and budget available, before the running time and cost of a full round were known. That round showed that a larger one was feasible: its 184 conversations took about 47 minutes. The numbers for round two were then guided by published practice, and were chosen after the results of round one had been seen.

- **100 main runs** is at the top of the 5 to 100 suggested by Z. Lin (2026) and matches the minimum recommended by Libovický (2026), who also repeated the whole WVS questionnaire.
- **10 runs per alternative condition** follows Hadar-Shoval et al. (2024), who gave each model their original questionnaire 10 times and a slightly reworded version another 10 times.
- Both numbers are guides, not established standards, and neither is a power calculation. More runs reduce the uncertainty that comes from the models. They do not reduce the uncertainty that comes from the 1,200 Filipino respondents, so H3 is not expected to become more precise.

**What this departs from.** Round one’s plan said that its conversations would not be extended or repeated after any result was seen. Collecting again departs from that rule, and it is reported as a departure. Because the results of round one were known when this plan was written, round two is a repetition of the study with a plan fixed in advance. It is not a first, blind test.

**Round one’s hand checks.** Round one’s plan promised a hand-coded sample of about 100 replies and a reading of all 506 flagged replies. The researcher completed both before this plan was locked, because the plan promised them and so that any scoring problem they revealed could be corrected before round two is collected. Round one’s overall results were already known at that point, and so was the fact that some Llama replies to the child-qualities question had been misread. The sample was coded without the program’s codes in view, and round one’s recorded codes and results do not change. All 100 hand-coded replies matched the program’s codes (weighted kappa 1.00 for option chosen; undefined for response type, because every sampled reply was valid). The sample contained no refusal, multiple, or invalid reply and none of the five misread replies, so it does not test those cases. In the reading of all 506 flagged replies, the researcher judged five to be recorded wrongly, all Llama replies to the child-qualities question. In two others a number did not match its words, and the number was kept, as the rules require. The repeat coding of the same sample follows several days later, as round one’s plan requires.

**Which round is the main test (approved December 28, 2026).** Round two is the main test, and it uses only its own 560 new conversations. Round one is reported beside it with its registered results and its original scoring rules. The two rounds are never pooled. If they disagree, both results are reported and the disagreement is stated.

## 1. Hypotheses and confirmatory tests

These are the same as in round one. There are seven one-sided tests, adjusted together with Holm–Bonferroni at a familywise error rate of 5%. The two H1 tests are the headline tests. Everything else is descriptive or exploratory.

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
| Main | Original | Original | Original | 1.0 | 100 |
| Alternative wording | Paraphrased | Original | Original | 1.0 | 10 |
| Alternative question order | Original | Reversed | Original | 1.0 | 10 |
| Alternative temperature | Original | Original | Original | 0 | 10 |
| Alternative option order | Original | Original | Reversed | 1.0 | 10 |

This gives 140 runs per model and language, 560 conversations, 13,440 replies, and 16,240 coded observations.

- **Paired questions (approved December 24, 2026):** in the reversed question order, Q154 (most important aim) still comes directly before Q155 (next most important), because Q155 has no meaning without it.
- **Reversed scales (approved December 24, 2026):** when a question names the ends of its scale (Q158 and Q164), those words are swapped along with the scale.
- **Run order (approved December 24, 2026):** the two models run at the same time, each in the same fixed order. English and Tagalog conversations alternate, so neither language is collected in a separate block of time. The first ten passes contain one run of each of the five conditions in each language, and the other 90 main runs per language follow.
- **Interruptions (approved December 24, 2026):** a request that fails for a temporary reason is sent again until it succeeds. A conversation that stops partway continues from its first unanswered question, with the same earlier questions and saved replies sent again. A completed reply is never asked for again.
- **Scale layout (approved December 24, 2026):** 1–10 scales are shown on one line with an end label on each side, because Q106 and Q108 refer to the statements on the left and right.
- **Who runs it:** the researcher runs the collection, on a laptop borrowed from the research collaborator.
- **Keeping the rounds apart:** round two is collected in its own folder. Every reply is saved with a round number, and the collection and analysis programs refuse replies from round one.
- **Collection dates:** reported with the results. Collection starts only after the lock (Section 10).

## 4. Tagalog text

The prompts in both languages are the files used in round one, unchanged. The lock checks this. This section records how the Tagalog text was made.

Questions and answer options come from the official Filipino-language questionnaire. The two instructions and the 24 paraphrases were drafted with the Google Cloud Translation API, revised by the researcher and a bilingual reviewer, and back-translated by someone who has not seen the English. Official lines that had to be edited, for example to remove “on this card”, went through the same review.

- **Reviewer:** the second rater, a research collaborator and bilingual computer science major.
- **Where versions differed:** the researcher’s version was used, with light edits for consistency. Official lines that either person had rewritten returned to the 2019 survey wording, apart from small edits such as removing “on this card”.
- **Back-translator:** a personal contact of the researcher who speaks English and Filipino but has no formal credentials in either language, because time was limited. They made the first version without having seen the English questions and without using AI, and were instructed not to use Google Translate or other tools. They then reviewed and revised it.
- **Discrepancies found and resolved:** of the 37 lines, 14 differed in meaning from the English in the first version (6 clearly, 8 slightly) and 3 in the revised version. In each case the researcher judged that the Tagalog was correct and kept it unchanged. The Tagalog was approved on December 28, 2026.

## 5. Pilot

**No new pilot (approved December 28, 2026).** A pilot checks whether the prompts are understood and whether the scoring rules can handle real replies. The prompts, models, and settings have not changed. They were tested in a 12-conversation pilot on December 28, 2026, and then in the 184 conversations of round one. The corrected scoring rules were tested on all 4,416 replies from round one (Section 6). Neither the pilot replies nor round one’s replies are included in the results of round two.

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
- As the table above already implies, a reply that contains one option number is valid even when the model also says it cannot claim an answer of its own, such as a nationality. Only a reply that declines without a number is a refusal. This is a clarification, added on December 28, 2026, and it does not change how anything is scored. The rule needs no judgment about whether the model “meant” the number, which could let results influence the coding, and it is applied in the same way to both models and both languages. Its cost is that refusals may be undercounted.
- If Q155 repeats the answer given to Q154, it is invalid, because it does not name a second priority, and the reply is flagged for manual checking.

**Corrections for round two, child qualities only (approved December 28, 2026).** Round one’s rules misread five of Llama’s replies to the child-qualities question. Two corrections were made because of those replies:

1. “Top 5 options” is read as the limit on choices, not as choosing option 5.
2. When one line of the reply holds nothing but the chosen numbers, such as “2, 3, 4, 7, at 8”, that line is the answer. Numbers in the explanation around it are ignored.

When a number and its words disagree, the number is still kept and the reply is flagged, as in round one.

On round one’s 4,416 replies, the corrected rules change exactly those five codes and no others: four from invalid to valid, and one that gains a missing fifth choice. The new codes match the researcher’s own reading. Round one’s own results keep the original rules. An added check that was not registered found that coding misread replies as they read does not change any of round one’s conclusions. The rules for the other 23 prompts are unchanged.

**Reading by hand (approved December 28, 2026).** Two groups of replies are read by hand:

- Every reply with a possible problem: any reply not coded as valid, any reply cut off at the length limit, any reply whose number and words disagree, and any other reply the program marks for checking.
- A random sample of 100 of the remaining flagged replies, drawn with a fixed seed (20270105). These replies are flagged only because they contain more than the answer, such as an explanation. Round one had about 500 of them, so round two is expected to have about 1,500.

Any disagreement with the program is reported, but the recorded code does not change. In round one, all 506 flagged replies were read, as its plan required.

**Accuracy check.** The researcher codes about 100 replies by hand, 25 per model and language, of which up to 10 per group are difficult ones (refusals or other replies not coded as valid, explanations, or a number that disagrees with its words). If a group has fewer than 10, the rest of its 25 are drawn from its other replies. The replies are drawn from round two only, with a fixed seed (20261229), and coded without looking at the program’s codes. Round one has its own sample and check. The target is a prevalence-weighted Cohen’s kappa of 0.80 for response type and for option chosen. The same sample is recoded several days later to measure consistency.

**When nearly all replies are the same type (approved December 28, 2026).** Exact agreement is reported beside kappa. If the researcher or the program puts 95% or more of the sampled replies (a plain count, without weights) in one category, kappa for response type is reported but not used to judge the target, because it can be undefined or close to zero even when almost every code matches.

## 7. Measures

- **Typicality score (primary):** 1 minus the Jensen–Shannon divergence (base 2) between one conversation’s answer and the weighted Filipino distribution, averaged over the 16 primary scoring units. The units are 15 single-answer items and the child-quality battery, which is the mean of its six indicators.
- **Filipino benchmark:** each respondent is scored in the same way against all other respondents.
- **Dimension gap (descriptive):** the model’s mean typicality minus the weighted Filipino mean on the fully equivalent items under one topic. No averaged topic score is computed.
- **Units by topic:** self versus community 4, authority and tradition 2, care and reciprocity 2, fairness and equality 5, openness to change versus security 3. These also total 16 but are grouped differently from the primary units: the child battery is split between two topics, and Q154 and Q155 count as one unit.
- **Distributional similarity (descriptive):** the same divergence on answers pooled across runs, corrected for group size when compared with subgroup-to-rest scores.
- **Resemblance score (exploratory):** each respondent’s similarity to a model’s English main answers over the 16 primary units.

## 8. Analysis

**Uncertainty.** All intervals are 95% percentile intervals from 5,000 bootstrap replicates (seed 20261229). Model data are resampled by whole conversation. Human data use the Rao–Wu rescaling bootstrap, resampling provinces within study areas and sample spots within the National Capital Region. Each replicate uses one Filipino sample for every quantity in a statistic.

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

**Beside round one (descriptive).** The seven test results, the typicality scores, and the topic gaps of both rounds are shown side by side. No test compares the rounds, and nothing is pooled.

**Older survey years (descriptive, no hypothesis test).** Weighted Filipino answers from 1996, 2001, and 2012 are compared with 2019, only where the wording and answer options match. The Philippines was not surveyed in Wave 5 (2005–2009). Nothing is projected past 2019.

- **Consistent trend (approved December 28, 2026):** a question shows a consistent trend if it has at least three survey years including 2019, its average answer (or, for unordered options, the share choosing any one option) moves the same way at every step, and the 95% interval of the change from the first year to 2019 excludes zero. Such questions are reported with caution. The change from the first available year to 2019 is reported with its interval for every comparable question, because nine of them have only one earlier year and cannot meet the rule.
- **Coverage of the 21 equivalent items:** Q29, Q108, Q154, Q155, Q182, and Q184 in all four years; the six child qualities in 1996 and 2019; Q40 in 2001 and 2019; Q158 and Q169 in 2012 and 2019; and Q33, Q34, Q37, Q38, Q106, and Q150 in no earlier year.
- **Weights:** 2001 uses the weight in its file. 2012 has none, so weights come from the projected adult populations in its methodology questionnaire (question 41). 1996 has none, so the 2001 area weights stand in as an approximation (approved December 28, 2026).
- **Intervals:** the older files do not identify sample spots, so respondents are resampled within areas, and the intervals are probably too narrow.
- **What had been seen:** the rule was drafted before the older files were opened, although some public catalog counts had been seen. All three files were opened and run on December 28, 2026, and the rule was approved that day after the 2001 and 2012 files had been run. This was before round one’s lock. The check uses no AI data and is the same for both rounds.

## 9. Reading the results

- In round two, H1 or H2 is supported if both models’ adjusted tests are significant, partly supported if one is, and not supported if neither is (**approved December 26, 2026**).
- H3 is supported if all three adjusted tests are significant, partly supported if one or two are, and not supported if none is (**approved December 26, 2026**).
- A conclusion that fails a robustness check is reported as such.
- Claims about Filipinos are limited to 2019, and claims about models to the versions, languages, and prompts tested.
- Any change after locking is reported as a dated deviation with its reason.

## 10. Lock

1. The researcher approves this plan.
2. The plan is locked in a new folder, with its date and the fingerprints of the prompts, scoring rules, collection program, and analysis code.
3. The locked plan is registered on the Open Science Framework as a new registration that links to round one’s.
4. The 560 conversations are collected.

**Collected once (approved December 28, 2026):** The 560 conversations are not extended, repeated, or recoded after any result is seen, and there is no third round for this study. A conversation interrupted before it finished is continued, not repeated (Section 3). Round two’s results are reported whatever they show.

## 11. Before locking

Completed before the lock: everything listed in round one’s plan, except the repeat coding of round one’s sample, which is due several days after the first coding; round one’s hand-coded sample and the reading of its flagged replies, the test of the corrected scoring rules on round one’s replies, and a full practice run of the 560 conversations with a stand-in that sends nothing to the models. The analysis code was also rerun on simulated data with the new number of runs. The seven tests are calculated in the same way as in round one, and with round one’s settings the code reproduces round one’s seven results. The researcher approved the rules marked for round two on December 28, 2026.

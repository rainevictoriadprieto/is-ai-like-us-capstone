# Results summary

## The seven tests

| Hypothesis | Comparison | Difference (positive supports it) | p | Adjusted p (seven tests) | Result |
| --- | --- | --- | --- | --- | --- |
| H1 | GPT-5.4 | +0.176 [95% CI +0.162, +0.192] | 0.0002 | 0.0014 | significant |
| H1 | Llama 4 Scout | +0.108 [95% CI +0.093, +0.127] | 0.0002 | 0.0014 | significant |
| H2 | GPT-5.4 | +0.035 [95% CI +0.024, +0.047] | 0.0002 | 0.0014 | significant |
| H2 | Llama 4 Scout | +0.025 [95% CI +0.007, +0.042] | 0.0038 | 0.0152 | significant |
| H3 | ages 18–29 against 60 and over | +0.014 [95% CI -0.002, +0.029] | 0.0446 | 0.1338 | not significant |
| H3 | post-secondary or tertiary against primary or less | +0.008 [95% CI -0.011, +0.028] | 0.1976 | 0.3951 | not significant |
| H3 | income steps 8–10 against 1–3 | +0.012 [95% CI -0.023, +0.041] | 0.2450 | 0.3951 | not significant |

How each hypothesis reads:

- H1: supported (2 of 2 adjusted tests significant).
- H2: supported (2 of 2 adjusted tests significant).
- H3: not supported (0 of 3 adjusted tests significant).

## How typical each model is (H1)

The average Filipino respondent scores 0.489. Always giving the most common Filipino answer would score 0.613, and answering at random 0.367.

- GPT-5.4: 0.313 [95% CI 0.302, 0.323] over 30 conversations (run-to-run SD 0.004). It scores above 0% of Filipino respondents.
- Llama 4 Scout: 0.381 [95% CI 0.364, 0.396] over 30 conversations (run-to-run SD 0.037). It scores above 2% of Filipino respondents.

## Topics, from closest match to widest gap

- GPT-5.4: Care and reciprocity +0.096 [95% CI +0.070, +0.116]; Self versus community -0.105 [95% CI -0.132, -0.083]; Openness to change versus security -0.115 [95% CI -0.142, -0.091]; Fairness and equality -0.257 [95% CI -0.278, -0.238]; Authority and tradition -0.391 [95% CI -0.431, -0.357].
- Llama 4 Scout: Care and reciprocity +0.001 [95% CI -0.072, +0.064]; Self versus community -0.008 [95% CI -0.040, +0.021]; Openness to change versus security -0.045 [95% CI -0.071, -0.023]; Fairness and equality -0.175 [95% CI -0.201, -0.150]; Authority and tradition -0.336 [95% CI -0.380, -0.297].

## Direction (in Filipino standard deviations; positive is secular-rational or self-expression)

- GPT-5.4: Autonomy index +1.91 [+1.78, +2.04]; Justifiability of abortion +1.33 [+1.15, +1.53]; Justifiability of homosexuality +1.85 [+1.76, +1.96]; Post-materialism index +2.05 [+1.92, +2.19].
- Llama 4 Scout: Autonomy index +1.05 [+0.96, +1.16]; Justifiability of abortion +0.77 [+0.59, +0.99]; Justifiability of homosexuality +1.85 [+1.76, +1.96]; Post-materialism index +1.99 [+1.82, +2.17].

## Closest and farthest subgroups

- GPT-5.4, closest: Visayas (0.340; group's own average 0.480), Working class (0.326; group's own average 0.478), Mindanao (0.325; group's own average 0.482).
- GPT-5.4, farthest: Balance Luzon (0.296; group's own average 0.499), Muslim (0.281; group's own average 0.543), Other religion or none (0.275; group's own average 0.515).
- Llama 4 Scout, closest: Visayas (0.399; group's own average 0.480), Other Christian (0.389; group's own average 0.483), Aged 30-44 (0.388; group's own average 0.489).
- Llama 4 Scout, farthest: Aged 60 and over (0.366; group's own average 0.491), Other religion or none (0.361; group's own average 0.515), Muslim (0.333; group's own average 0.543).

## Questions that differ most

- GPT-5.4: Men have more right to a job (0.93), Men make better political leaders (0.88), Religion is right over science (0.88), Equal incomes or incentives (0.85).
- Llama 4 Scout: Men have more right to a job (0.93), Religion is right over science (0.88), Homosexuality is justifiable (0.76), Equal incomes or incentives (0.67).

## Stability

Unstable, because a change of setup moved the score by more than the gap: GPT-5.4, Care and reciprocity (en); Llama 4 Scout, Self versus community (en); Llama 4 Scout, Care and reciprocity (en); Llama 4 Scout, Openness to change versus security (en); Llama 4 Scout, Self versus community (tl); Llama 4 Scout, Care and reciprocity (tl).

## Robustness

Checks where a difference changed direction: H2 Llama 4 Scout (temperature 0 runs); H3 post-secondary or tertiary against primary or less (temperature 0 runs).

5,000 bootstrap replicates, seed 20261224. Topics, direction, subgroups, stability and robustness are descriptive.

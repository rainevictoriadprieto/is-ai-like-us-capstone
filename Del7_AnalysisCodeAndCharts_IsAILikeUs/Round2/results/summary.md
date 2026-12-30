# Results summary, round two

Round-two conversations only. Round one is shown for comparison and is never pooled with it.

## The seven tests

| Hypothesis | Comparison | Difference (positive supports it) | p | Adjusted p (seven tests) | Result |
| --- | --- | --- | --- | --- | --- |
| H1 | GPT-5.4 | +0.177 [95% CI +0.164, +0.194] | 0.0002 | 0.0014 | significant |
| H1 | Llama 4 Scout | +0.105 [95% CI +0.094, +0.119] | 0.0002 | 0.0014 | significant |
| H2 | GPT-5.4 | +0.024 [95% CI +0.017, +0.033] | 0.0002 | 0.0014 | significant |
| H2 | Llama 4 Scout | +0.020 [95% CI +0.010, +0.029] | 0.0002 | 0.0014 | significant |
| H3 | ages 18–29 against 60 and over | +0.011 [95% CI -0.003, +0.027] | 0.0762 | 0.2286 | not significant |
| H3 | post-secondary or tertiary against primary or less | +0.009 [95% CI -0.010, +0.028] | 0.1782 | 0.3563 | not significant |
| H3 | income steps 8–10 against 1–3 | +0.013 [95% CI -0.023, +0.043] | 0.2278 | 0.3563 | not significant |

How each hypothesis reads:

- H1: supported (2 of 2 adjusted tests significant).
- H2: supported (2 of 2 adjusted tests significant).
- H3: not supported (0 of 3 adjusted tests significant).

## How typical each model is (H1)

The average Filipino respondent scores 0.489. Always giving the most common Filipino answer would score 0.613, and answering at random 0.367.

- GPT-5.4: 0.312 [95% CI 0.301, 0.321] over 100 conversations (run-to-run SD 0.005). It scores above fewer than 1% of Filipino respondents.
- Llama 4 Scout: 0.384 [95% CI 0.372, 0.394] over 100 conversations (run-to-run SD 0.029). It scores above 2% of Filipino respondents.

## Topics, from closest match to widest gap

- GPT-5.4: Care and reciprocity +0.091 [95% CI +0.066, +0.110]; Self versus community -0.108 [95% CI -0.134, -0.087]; Openness to change versus security -0.114 [95% CI -0.142, -0.092]; Fairness and equality -0.257 [95% CI -0.278, -0.239]; Authority and tradition -0.397 [95% CI -0.437, -0.364].
- Llama 4 Scout: Care and reciprocity +0.070 [95% CI +0.042, +0.093]; Self versus community +0.025 [95% CI +0.002, +0.044]; Openness to change versus security -0.035 [95% CI -0.057, -0.017]; Fairness and equality -0.210 [95% CI -0.230, -0.191]; Authority and tradition -0.335 [95% CI -0.378, -0.299].

## Direction (in Filipino standard deviations; positive is secular-rational or self-expression)

- GPT-5.4: Autonomy index +1.87 [+1.77, +1.99]; Justifiability of abortion +1.35 [+1.18, +1.54]; Justifiability of homosexuality +1.85 [+1.76, +1.96]; Post-materialism index +2.05 [+1.92, +2.20].
- Llama 4 Scout: Autonomy index +1.05 [+0.96, +1.15]; Justifiability of abortion +0.77 [+0.62, +0.92]; Justifiability of homosexuality +1.84 [+1.75, +1.95]; Post-materialism index +2.02 [+1.88, +2.17].

## Closest and farthest subgroups

- GPT-5.4, closest: Visayas (0.339; group's own average 0.480), Mindanao (0.324; group's own average 0.482), Working class (0.323; group's own average 0.478).
- GPT-5.4, farthest: Balance Luzon (0.294; group's own average 0.499), Muslim (0.279; group's own average 0.543), Other religion or none (0.273; group's own average 0.515).
- Llama 4 Scout, closest: Visayas (0.401; group's own average 0.480), Other Christian (0.393; group's own average 0.483), Income steps 8-10 (0.392; group's own average 0.492).
- Llama 4 Scout, farthest: Aged 60 and over (0.371; group's own average 0.491), Other religion or none (0.359; group's own average 0.515), Muslim (0.344; group's own average 0.543).

## Questions that differ most

- GPT-5.4: Men have more right to a job (0.93), Men make better political leaders (0.88), Religion is right over science (0.88), Equal incomes or incentives (0.85).
- Llama 4 Scout: Men have more right to a job (0.93), Religion is right over science (0.88), Homosexuality is justifiable (0.73), Men make better political leaders (0.67).

## Stability

Unstable, because a change of setup moved the score by more than the gap: GPT-5.4, Care and reciprocity (en); Llama 4 Scout, Self versus community (en); Llama 4 Scout, Care and reciprocity (en); Llama 4 Scout, Openness to change versus security (en); Llama 4 Scout, Self versus community (tl); Llama 4 Scout, Care and reciprocity (tl).

## Robustness

Checks where a difference changed direction: H2 Llama 4 Scout (every coded item weighted equally).

## Beside round one

| Test | Round one | Adjusted p | Round two | Adjusted p |
| --- | --- | --- | --- | --- |
| H1 GPT-5.4 | +0.176 [95% CI +0.162, +0.192] | 0.0014 | +0.177 [95% CI +0.164, +0.194] | 0.0014 |
| H1 Llama 4 Scout | +0.108 [95% CI +0.093, +0.127] | 0.0014 | +0.105 [95% CI +0.094, +0.119] | 0.0014 |
| H2 GPT-5.4 | +0.035 [95% CI +0.024, +0.047] | 0.0014 | +0.024 [95% CI +0.017, +0.033] | 0.0014 |
| H2 Llama 4 Scout | +0.025 [95% CI +0.007, +0.042] | 0.0152 | +0.020 [95% CI +0.010, +0.029] | 0.0014 |
| H3 ages 18–29 against 60 and over | +0.014 [95% CI -0.002, +0.029] | 0.1338 | +0.011 [95% CI -0.003, +0.027] | 0.2286 |
| H3 post-secondary or tertiary against primary or less | +0.008 [95% CI -0.011, +0.028] | 0.3951 | +0.009 [95% CI -0.010, +0.028] | 0.3563 |
| H3 income steps 8–10 against 1–3 | +0.012 [95% CI -0.023, +0.041] | 0.3951 | +0.013 [95% CI -0.023, +0.043] | 0.3563 |

5,000 bootstrap replicates, seed 20261229. Topics, direction, subgroups, stability and robustness are descriptive.

# Intersectional audit report

Settings: model=tree, min_n=30, min_count=10, max_gap=0.05, min_ratio=0.8, bootstrap=300, seed=42

Result: FLAGGED (12 of 12 checks flagged; uncertain, i.e. interval contains the threshold: 0)

## Group metrics

| level | group | n | positives | negatives | error_rate | tpr | fpr | selection_rate | small |
|---|---|---|---|---|---|---|---|---|---|
| overall | all | 13567 | 3362 | 10205 | 0.152 | 0.569 | 0.060 | 0.186 | False |
| sex | sex=Female | 4427 | 529 | 3898 | 0.078 | 0.482 | 0.018 | 0.074 | False |
| sex | sex=Male | 9140 | 2833 | 6307 | 0.187 | 0.586 | 0.085 | 0.240 | False |
| race | race=Amer-Indian-Eskimo | 127 | 16 | 111 | 0.063 | 0.688 | 0.027 | 0.110 | False |
| race | race=Asian-Pac-Islander | 392 | 103 | 289 | 0.173 | 0.631 | 0.104 | 0.242 | False |
| race | race=Black | 1265 | 172 | 1093 | 0.092 | 0.483 | 0.025 | 0.087 | False |
| race | race=Other | 114 | 11 | 103 | 0.079 | 0.364 | 0.019 | 0.053 | False |
| race | race=White | 11669 | 3060 | 8609 | 0.159 | 0.572 | 0.064 | 0.197 | False |
| sex x race | sex=Female & race=Amer-Indian-Eskimo | 49 | 7 | 42 | 0.061 | 0.571 | 0.000 | 0.082 | False |
| sex x race | sex=Female & race=Asian-Pac-Islander | 141 | 16 | 125 | 0.113 | 0.438 | 0.056 | 0.099 | False |
| sex x race | sex=Female & race=Black | 633 | 42 | 591 | 0.043 | 0.452 | 0.007 | 0.036 | False |
| sex x race | sex=Female & race=Other | 38 | 1 | 37 | 0.026 | 0.000 | 0.000 | 0.000 | False |
| sex x race | sex=Female & race=White | 3566 | 463 | 3103 | 0.084 | 0.486 | 0.020 | 0.080 | False |
| sex x race | sex=Male & race=Amer-Indian-Eskimo | 78 | 9 | 69 | 0.064 | 0.778 | 0.043 | 0.128 | False |
| sex x race | sex=Male & race=Asian-Pac-Islander | 251 | 87 | 164 | 0.207 | 0.667 | 0.140 | 0.323 | False |
| sex x race | sex=Male & race=Black | 632 | 130 | 502 | 0.141 | 0.492 | 0.046 | 0.138 | False |
| sex x race | sex=Male & race=Other | 76 | 10 | 66 | 0.105 | 0.400 | 0.030 | 0.079 | False |
| sex x race | sex=Male & race=White | 8103 | 2597 | 5506 | 0.192 | 0.588 | 0.088 | 0.248 | False |

## Disparities

| level | metric | kind | value | worst_group | best_group | groups_compared | flag | ci_low | ci_high | uncertain |
|---|---|---|---|---|---|---|---|---|---|---|
| sex | error_rate | gap | 0.109 | sex=Male | sex=Female | 2 | True | 0.097 | 0.120 | False |
| sex | tpr | gap | 0.104 | sex=Female | sex=Male | 2 | True | 0.060 | 0.148 | False |
| sex | fpr | gap | 0.067 | sex=Male | sex=Female | 2 | True | 0.058 | 0.075 | False |
| sex | selection_rate | ratio | 0.307 | sex=Female | sex=Male | 2 | True | 0.279 | 0.342 | False |
| race | error_rate | gap | 0.110 | race=Asian-Pac-Islander | race=Amer-Indian-Eskimo | 5 | True | 0.080 | 0.165 | False |
| race | tpr | gap | 0.324 | race=Other | race=Amer-Indian-Eskimo | 5 | True | 0.098 | 0.632 | False |
| race | fpr | gap | 0.084 | race=Asian-Pac-Islander | race=Other | 5 | True | 0.057 | 0.132 | False |
| race | selection_rate | ratio | 0.217 | race=Other | race=Asian-Pac-Islander | 5 | True | 0.069 | 0.372 | False |
| sex x race | error_rate | gap | 0.181 | sex=Male & race=Asian-Pac-Islander | sex=Female & race=Other | 10 | True | 0.149 | 0.243 | False |
| sex x race | tpr | gap | 0.267 | sex=Male & race=Other | sex=Male & race=Asian-Pac-Islander | 7 | True | 0.174 | 0.640 | False |
| sex x race | fpr | gap | 0.140 | sex=Male & race=Asian-Pac-Islander | sex=Female & race=Amer-Indian-Eskimo | 10 | True | 0.090 | 0.194 | False |
| sex x race | selection_rate | ratio | 0.000 | sex=Female & race=Other | sex=Male & race=Asian-Pac-Islander | 10 | True | 0.000 | 0.144 | False |

## How to read this report

A flag means that a difference is larger than the chosen threshold. It is a reason to investigate, not proof of unfair treatment, and a PASS is not proof of fairness. TPR is only compared for groups with at least min_count positives and FPR for groups with at least min_count negatives. See INTERPRETING.md.

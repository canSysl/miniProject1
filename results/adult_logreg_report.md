# Intersectional audit report

Settings: model=logreg, min_n=30, min_count=10, max_gap=0.05, min_ratio=0.8, bootstrap=300, seed=42

Result: FLAGGED (12 of 12 checks flagged; uncertain, i.e. interval contains the threshold: 1)

## Group metrics

| level | group | n | positives | negatives | error_rate | tpr | fpr | selection_rate | small |
|---|---|---|---|---|---|---|---|---|---|
| overall | all | 13567 | 3362 | 10205 | 0.156 | 0.590 | 0.072 | 0.200 | False |
| sex | sex=Female | 4427 | 529 | 3898 | 0.081 | 0.491 | 0.023 | 0.079 | False |
| sex | sex=Male | 9140 | 2833 | 6307 | 0.192 | 0.608 | 0.102 | 0.259 | False |
| race | race=Amer-Indian-Eskimo | 127 | 16 | 111 | 0.063 | 0.625 | 0.018 | 0.094 | False |
| race | race=Asian-Pac-Islander | 392 | 103 | 289 | 0.151 | 0.699 | 0.097 | 0.255 | False |
| race | race=Black | 1265 | 172 | 1093 | 0.104 | 0.453 | 0.035 | 0.092 | False |
| race | race=Other | 114 | 11 | 103 | 0.114 | 0.273 | 0.049 | 0.070 | False |
| race | race=White | 11669 | 3060 | 8609 | 0.163 | 0.594 | 0.077 | 0.213 | False |
| sex x race | sex=Female & race=Amer-Indian-Eskimo | 49 | 7 | 42 | 0.102 | 0.429 | 0.024 | 0.082 | False |
| sex x race | sex=Female & race=Asian-Pac-Islander | 141 | 16 | 125 | 0.113 | 0.375 | 0.048 | 0.085 | False |
| sex x race | sex=Female & race=Black | 633 | 42 | 591 | 0.044 | 0.476 | 0.010 | 0.041 | False |
| sex x race | sex=Female & race=Other | 38 | 1 | 37 | 0.053 | 0.000 | 0.027 | 0.026 | False |
| sex x race | sex=Female & race=White | 3566 | 463 | 3103 | 0.087 | 0.499 | 0.025 | 0.086 | False |
| sex x race | sex=Male & race=Amer-Indian-Eskimo | 78 | 9 | 69 | 0.038 | 0.778 | 0.014 | 0.103 | False |
| sex x race | sex=Male & race=Asian-Pac-Islander | 251 | 87 | 164 | 0.171 | 0.759 | 0.134 | 0.351 | False |
| sex x race | sex=Male & race=Black | 632 | 130 | 502 | 0.165 | 0.446 | 0.064 | 0.142 | False |
| sex x race | sex=Male & race=Other | 76 | 10 | 66 | 0.145 | 0.300 | 0.061 | 0.092 | False |
| sex x race | sex=Male & race=White | 8103 | 2597 | 5506 | 0.197 | 0.611 | 0.106 | 0.268 | False |

## Disparities

| level | metric | kind | value | worst_group | best_group | groups_compared | flag | ci_low | ci_high | uncertain |
|---|---|---|---|---|---|---|---|---|---|---|
| sex | error_rate | gap | 0.111 | sex=Male | sex=Female | 2 | True | 0.099 | 0.121 | False |
| sex | tpr | gap | 0.116 | sex=Female | sex=Male | 2 | True | 0.070 | 0.159 | False |
| sex | fpr | gap | 0.079 | sex=Male | sex=Female | 2 | True | 0.070 | 0.089 | False |
| sex | selection_rate | ratio | 0.306 | sex=Female | sex=Male | 2 | True | 0.276 | 0.338 | False |
| race | error_rate | gap | 0.100 | race=White | race=Amer-Indian-Eskimo | 5 | True | 0.068 | 0.148 | False |
| race | tpr | gap | 0.426 | race=Other | race=Asian-Pac-Islander | 5 | True | 0.184 | 0.687 | False |
| race | fpr | gap | 0.079 | race=Asian-Pac-Islander | race=Amer-Indian-Eskimo | 5 | True | 0.048 | 0.122 | True |
| race | selection_rate | ratio | 0.275 | race=Other | race=Asian-Pac-Islander | 5 | True | 0.091 | 0.382 | False |
| sex x race | error_rate | gap | 0.158 | sex=Male & race=White | sex=Male & race=Amer-Indian-Eskimo | 10 | True | 0.148 | 0.215 | False |
| sex x race | tpr | gap | 0.459 | sex=Male & race=Other | sex=Male & race=Asian-Pac-Islander | 7 | True | 0.299 | 0.736 | False |
| sex x race | fpr | gap | 0.124 | sex=Male & race=Asian-Pac-Islander | sex=Female & race=Black | 10 | True | 0.099 | 0.186 | False |
| sex x race | selection_rate | ratio | 0.075 | sex=Female & race=Other | sex=Male & race=Asian-Pac-Islander | 10 | True | 0.000 | 0.141 | False |

## How to read this report

A flag means that a difference is larger than the chosen threshold. It is a reason to investigate, not proof of unfair treatment, and a PASS is not proof of fairness. TPR is only compared for groups with at least min_count positives and FPR for groups with at least min_count negatives. See INTERPRETING.md.

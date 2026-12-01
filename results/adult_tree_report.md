# Intersectional audit report

Settings: model=tree, min_n=30, max_gap=0.05, min_ratio=0.8

Result: FLAGGED (12 of 12 checks flagged)

## Group metrics

| level | group | n | positives | error_rate | tpr | fpr | selection_rate | small |
|---|---|---|---|---|---|---|---|---|
| overall | all | 13567 | 3362 | 0.152 | 0.569 | 0.060 | 0.186 | False |
| sex | sex=Female | 4427 | 529 | 0.078 | 0.482 | 0.018 | 0.074 | False |
| sex | sex=Male | 9140 | 2833 | 0.187 | 0.586 | 0.085 | 0.240 | False |
| race | race=Amer-Indian-Eskimo | 127 | 16 | 0.063 | 0.688 | 0.027 | 0.110 | False |
| race | race=Asian-Pac-Islander | 392 | 103 | 0.173 | 0.631 | 0.104 | 0.242 | False |
| race | race=Black | 1265 | 172 | 0.092 | 0.483 | 0.025 | 0.087 | False |
| race | race=Other | 114 | 11 | 0.079 | 0.364 | 0.019 | 0.053 | False |
| race | race=White | 11669 | 3060 | 0.159 | 0.572 | 0.064 | 0.197 | False |
| sex x race | sex=Female & race=Amer-Indian-Eskimo | 49 | 7 | 0.061 | 0.571 | 0.000 | 0.082 | False |
| sex x race | sex=Female & race=Asian-Pac-Islander | 141 | 16 | 0.113 | 0.438 | 0.056 | 0.099 | False |
| sex x race | sex=Female & race=Black | 633 | 42 | 0.043 | 0.452 | 0.007 | 0.036 | False |
| sex x race | sex=Female & race=Other | 38 | 1 | 0.026 | 0.000 | 0.000 | 0.000 | False |
| sex x race | sex=Female & race=White | 3566 | 463 | 0.084 | 0.486 | 0.020 | 0.080 | False |
| sex x race | sex=Male & race=Amer-Indian-Eskimo | 78 | 9 | 0.064 | 0.778 | 0.043 | 0.128 | False |
| sex x race | sex=Male & race=Asian-Pac-Islander | 251 | 87 | 0.207 | 0.667 | 0.140 | 0.323 | False |
| sex x race | sex=Male & race=Black | 632 | 130 | 0.141 | 0.492 | 0.046 | 0.138 | False |
| sex x race | sex=Male & race=Other | 76 | 10 | 0.105 | 0.400 | 0.030 | 0.079 | False |
| sex x race | sex=Male & race=White | 8103 | 2597 | 0.192 | 0.588 | 0.088 | 0.248 | False |

## Disparities

| level | metric | kind | value | worst_group | best_group | flag |
|---|---|---|---|---|---|---|
| sex | error_rate | gap | 0.109 | sex=Male | sex=Female | True |
| sex | tpr | gap | 0.104 | sex=Female | sex=Male | True |
| sex | fpr | gap | 0.067 | sex=Male | sex=Female | True |
| sex | selection_rate | ratio | 0.307 | sex=Female | sex=Male | True |
| race | error_rate | gap | 0.110 | race=Asian-Pac-Islander | race=Amer-Indian-Eskimo | True |
| race | tpr | gap | 0.324 | race=Other | race=Amer-Indian-Eskimo | True |
| race | fpr | gap | 0.084 | race=Asian-Pac-Islander | race=Other | True |
| race | selection_rate | ratio | 0.217 | race=Other | race=Asian-Pac-Islander | True |
| sex x race | error_rate | gap | 0.181 | sex=Male & race=Asian-Pac-Islander | sex=Female & race=Other | True |
| sex x race | tpr | gap | 0.778 | sex=Female & race=Other | sex=Male & race=Amer-Indian-Eskimo | True |
| sex x race | fpr | gap | 0.140 | sex=Male & race=Asian-Pac-Islander | sex=Female & race=Amer-Indian-Eskimo | True |
| sex x race | selection_rate | ratio | 0.000 | sex=Female & race=Other | sex=Male & race=Asian-Pac-Islander | True |

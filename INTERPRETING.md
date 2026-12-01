# Interpreting an intersectional audit report

The audit measures differences between groups. It does not decide whether a
difference is unfair, legal or acceptable; that needs knowledge of the
application. Use this guide before you report or act on the results.

## 1. Before running

- Decide the thresholds (`--max-gap`, `--min-ratio`) and minimum counts
  (`--min-n`, `--min-count`) **before** you see the results, and write down why.
  Changing them until the audit passes ("threshold shopping") makes the result
  meaningless.
- Decide which metric matters most for the application:
  - **TPR gap** (equal opportunity): some groups miss out on a positive outcome they qualify for.
  - **FPR gap**: some groups receive a positive decision they should not get more often
    (harmful when the positive class means suspicion or risk).
  - **Selection-rate ratio** (demographic parity, "four-fifths" rule): groups receive the
    positive outcome at different rates, regardless of the true label.
  - **Error-rate gap**: overall reliability differs. Read it together with TPR and FPR,
    because it can point in the opposite direction when base rates differ.

## 2. Reading the report

1. Check the settings line. It must match what you decided in step 1.
2. Read the overall row, then each single attribute, then the intersections.
   A gap that is small for each attribute can still be large for a subgroup.
3. For each flagged check, look up the worst and best group in the group table:
   - How many rows (`n`), positives and negatives do they have?
   - `groups_compared` tells you how many groups met the minimum counts.
4. If the report has bootstrap intervals (`--bootstrap`), a check marked
   `uncertain` has an interval that contains the threshold: report it as
   inconclusive, not as a pass or a fail.
5. Intervals for the largest gap are biased upwards (the largest of several noisy
   differences is never below zero), so a gap near zero will still show an
   interval above zero. Do not read that as evidence of a gap.
6. Groups listed as too small were not compared. Say so in your report rather
   than leaving them out silently.

## 3. Reporting

- Copy the group table and the disparity table into the evaluation section of
  your model card or project report, together with the settings.
- State which categories the data contains and how they were defined. The audit
  can only examine groups that are recorded in the data.
- Do not publish rates for very small groups if individuals could be identified.

## Checklist

- [ ] Thresholds and minimum counts were fixed before running and are justified.
- [ ] The most relevant metric for the application is named.
- [ ] Every flag was checked against group sizes and positive/negative counts.
- [ ] Uncertain checks are reported as inconclusive.
- [ ] Groups that were too small to compare are listed.
- [ ] Category definitions and data limitations are stated.
- [ ] The report says that a PASS is not proof of fairness and a FLAG is not proof of discrimination.

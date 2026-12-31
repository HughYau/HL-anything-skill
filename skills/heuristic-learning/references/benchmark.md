# Benchmark rules

## Test the evaluator first

A wrong evaluator corrupts every later decision and is hard to notice, because all methods shift together. Before scoring any method:

- Reference against itself gives the perfect score.
- A synthetic case with a known answer gives that answer (a sphere of known thickness, a surface moved by exactly 1 mm).
- A deliberate small error moves the metric in the right direction by about the right amount.
- Orientation, spacing, label map, units and field of view agree. Look at an overlay.
- A crashed or empty output is scored as a failure, not dropped.

For right/wrong metrics, score each case 0 or 1 and create the project with `--aggregate mean`. The median would hide every difference.

If the evaluator changes later, old scores are not comparable. Re-score, then `HL lock eval` again.

Score files are CSV, one row per case: `case,group,<metric>,...`. `group` is the independent unit, usually the subject.

## Know the noise floor

Measure what changes when nothing should: rerun with another seed, repeat a scan, compare raters if available. Differences below this are not improvements. Pass it to `HL compare --margin`.

## Know what the truth is

- Who labelled it, on what images, from which automatic start? A reference started from tool A favours methods like A.
- Conventions can reverse rankings (where dura goes, whether vessels are CSF). Harmonise labels before scoring, and when the ranking depends on the convention, say so.
- Use each reference only for what it can see. CT defines bone but not CSF. Simulated images are not real scans.

### Treat the reference as one more rater

Human labels are measurements with their own error and habits. Measure that error early, on `fit`, because it decides how much a small difference to the reference can mean:

- **Agreement table.** Score every pair, methods and reference alike, with the same metric. If the methods lie closer to each other than any of them lies to the reference, a good part of each score is the reference, not the method. Methods that share an input or a principle also share errors, so this gives an upper limit for the reference error, not its value.
- **Floor.** Pass one method's own output through the way the labels were made (their grid, thickness, alignment, class list) and score it against itself. Nobody can score better than that.
- **Convention test.** Change the reference by an amount its makers might plausibly have chosen, for example the border a little further in or out, and rank again. If the ranking flips, it is a statement about the convention. If it holds, "the labels are bad" does not explain the gap.

This works in both directions: it weakens our wins as much as our losses. It never changes the locked score; report it beside that score. Do not tune towards the habits of one set of raters.

### Equivalence is a result

"As good as the network, at a hundredth of the size and without a GPU" can be the more useful finding. State it as equivalence, not as a win, and only if:

1. the margin was written down **before** the scores were seen, from the measured reference error and the need of the application, not from the gap that has to be covered;
2. the whole interval of the paired difference lies inside the margin. A difference that is merely "not significant" in a few cases is not equivalence;
3. the method agrees with the SOTA at least as well as the reference does. Agreement is not accuracy, since shared mistakes count as agreement: also compare both with a reference of another origin or an exact one;
4. agreement with a network is only measured, never used as a target for fitting. That would be distillation (see the boundary table).

## Baselines, one protocol

Include trivial, best classical, neural SOTA, and what the user runs today. Same cases, inputs, output space, scoring region and failure handling.

- Run the SOTA as its authors intend, with its recommended preprocessing. A crippled baseline proves nothing.
- Published numbers from other protocols go in a separate column marked *not comparable*.
- Check whether the SOTA was trained on the test cases or their dataset. Leakage favours it, but still has to be reported.
- Check what "classical" tools contain. Modern versions may include a network in one stage.
- Give baselines the same tuning opportunity on dev, or state that they had less.

## Metrics

**Define them before the first score.** Someone from another field should be able to read the comparison without asking. For each metric write: its role (ranks, part of the ranking, guard, reference only), how it is computed in one or two sentences, why it was chosen for this use, and what it cannot see. For each data set write how the truth was made and with which tool, which metrics it counts for, and its main weakness. If a weight or threshold is a guess, say so.

One primary metric tied to scientific use, plus a few guard metrics that must not get worse. For a tissue segmentation, for example, a boundary distance where the downstream model is sensitive says more than whole-volume Dice.

Always report median, spread, **the worst cases by name**, and failures. Averages hide the cases that hurt users.

## Small samples

Scientific sets often have 5 to 50 subjects, so repeated looks at dev overfit quickly.

- Split and bootstrap by subject. Slices and voxels are not independent samples.
- Tune fitted parts by cross-validation inside dev.
- `HL log` counts dev looks. The more there are, the less a small dev gain means. Picking the best of several candidates also inflates its score.
- Check that dev is not an easy block: re-split fit and dev a few times and see how much a baseline moves. Do this before the lock.
- If subject IDs are missing, group by the best proxy (site, session, contiguous blocks) and state that the intervals are probably too narrow.
- `--looks` should count sweeps and extra seeds too.
- Below about 10 subjects, show every subject and avoid claims based on an interval.
- Prefer a sealed set from another site, scanner or dataset. A bundled dataset cannot be kept elsewhere; then only the split file separates it, so say so. If there is none, call the result internal validation.

## Coverage

Before exploring, make a small table: conditions of use (main one first) against fit, dev, check and sealed, with the number of real cases and the origin of the labels in each cell. Empty cells of the main condition are the first risk to remove. Simulated cases do not fill a cell.

Without labels, repeat measurements of the same unit still show stability. Report it next to accuracy: a method can be stable and wrong.

## Generalisation

Hand-written rules overfit too, and no loss curve shows it. The usual ways:

| How it happens | What to do |
|---|---|
| Rules written while looking at dev failures | Count these cases as training data. Judge the rule on cases nobody opened |
| Many variants, best dev score kept | The winner's score is inflated. Prefer the simpler variant within noise; confirm on `check` |
| Constants chosen on dev | Choose on `fit` or derive from the image; test their sensitivity |
| `fit` lacks the main condition of use | Rules fit what is there and may harm the rest. Add real cases first |
| The method branches on the dataset, or mixes parts per dataset | Forbidden. Compare one identical pipeline everywhere |
| The simulator and the method share an assumption (e.g. linear mixing) | The score there is an upper bound. Require the claim on real data alone |
| The reference started from a tool the method also uses | Say so, and seek a reference of another origin |
| Learned parts trained and tested on the same source | Leave a whole source out, not only a subject |

**Leave-one-source-out**: develop on some datasets, score on another that had no influence. The gap between the two gains, both measured against the same baselines, is the overfitting estimate; report it. Compare *differences to baselines*, not raw scores, because sources differ in difficulty.

A milestone passes when the gain over the baseline keeps its sign and roughly half its size on `check`. If it fails, do not open the check cases to repair it: go back to the rule with the weakest reason. Once check cases have been opened or used many times, they are dev, and new ones are needed.

## Robustness

Test the changes that will occur in use: scanner, contrast, resolution, noise, field of view, pathology. Rules tuned to one intensity range tend to fail here, so do it before the sealed run.

## Cost

Measure on the target hardware with other load low, from input file to output file, cold and warm separately: wall time, CPU time, peak RAM, GPU memory, shipped size including tables and atlases, and fitting time. Define size as the bytes of the files needed for inference: raw arrays at the precision used, without optimiser state or pickle overhead, for every method alike. An ensemble counts all its members, an atlas method all its atlases. Give the number of fitted values as well: a smooth template and a tree ensemble of the same size are not equally opaque. Report accuracy against cost; a method can matter without having the best accuracy.

Draw that trade-off, once for time and once for size, so that the origin is the ideal: cheaper to the left, better towards the bottom. If higher is better for a metric, reverse its axis. Fit the axes to the data, mark the ideal corner, and draw the Pareto front (no other method is both cheaper and better). Times from different hardware do not share a front: label them, and also show the front for the target hardware alone.

## Decision rule

Write it in `task.md` before seeing results: what gain counts, which guards may not worsen and by how much. Always include a limit for the single worst case, against both the previous version and the baseline: a median can improve while one case fails completely, and users meet that case. A change that replaces a robust component (registration, initialisation, a mature tool) needs this limit most. Where possible, turn each such failure into a check that needs no reference, so that the program itself reports it. Do not require many small cells to pass at once: even an identical method would fail by chance. Do not require equality with the old version when the goal is agreement with the truth.

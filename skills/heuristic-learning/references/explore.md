# Exploring

## Search like stochastic gradient descent, with restarts

Improving a method is descent on an idea: the loss is the distance between the result and the target, and the **verified cause of a failure is the gradient**. A change without one is a random step. Descent only finds the bottom of the valley it starts in, and methods that differ in kind lie in different valleys: no amount of tuning turns one into the other. So choose the valley first.

**1. Spread.** List branches that differ in kind: what information they use, where they act, what they assume, what they learn from data. If one becomes another by changing a parameter, they are the same branch. Give each the same small budget and one feasibility test with a yes/no criterion written beforehand ("if I had one day, what is the simplest check?"). Use data where only the core difficulty is present. An unclear answer means the test was badly designed; redesign it, do not repeat it.

**2. Choose by slope and ceiling, not by height.** A young branch scores worse than a tuned one. Keep a table and carry two or three branches on:

| Branch | Differs in kind by | Now | Gain of its last steps per unit of effort | Ceiling (oracle, or best published) | Cheapest test that could end it |
|---|---|---|---|---|---|

Drop a branch whose ceiling is below the target, however good it looks now. Write down why; the reason may stop holding later.

**3. Descend.** One verified cause, one change, one measurement. Large structural steps first, small ones later. Draw different `fit` cases for quick tests, so that a step does not fit the same few. Spend about one trial in five on a branch that is not the current best.

**4. Notice the plateau.** Any of these means the valley is exhausted: three kept steps in a row that each gain less than a tenth of the remaining gap; the ceiling estimate is below the target; the last ideas all repair the same part; the opponent gains more from tuning than you do from ideas.

**5. Jump.** Do not try a cleverer version of the last step. Write the assumption that every step since the last restart has shared, and find out whether it is what costs you: an oracle, or a change to the network's input that removes the information you suspect. Then restart from a branch that does not make that assumption, and compare after equal effort. Keep the old best as a baseline and as a possible component.

Elegance is a useful sign: the right branch usually needs fewer rules, and one mechanism explains several fixes. If the method grows while the gains shrink, you are in the wrong valley.

## Find where the error enters

Split the pipeline into steps. Replace one step at a time with the reference or with the neural model's output, and re-score. This **oracle substitution** gives the most each step could contribute.

- Perfect step, little gain: leave it alone, however ugly it is.
- Neural step closes the gap: that is where the network knows something. Work out what, then compute it.
- No single step closes the gap: the errors interact, or the decomposition is wrong. Stop patching single steps.

Compare with the SOTA per component and per region or range of the input as well. Two methods with the same total often fail for different reasons.

Oracles are for diagnosis only and never enter the method.

## Learn from the network

Where it wins, change its input: crop context, shift intensities, blur, mask one structure. What breaks it shows which information it uses. Where simple methods win, keep those cases as regression tests.

## Borrow from other fields

Specialists of one problem tend to read the same papers and share the same assumptions. A method that is routine elsewhere can be new here, and that gap is where a small method has room. Do this once before writing the ideas, and again whenever a failure has been *located* but nobody in the field has a cure.

1. **Strip the domain words.** Write the bottleneck as a mathematical task: what is given, what is wanted, what is conserved, ordered, connected or smooth. "Recover a layer thinner than the sampling grid from volume fractions" can be searched; the name of the object cannot.
2. **Ask who solves this daily.** Look for the community whose results fail visibly without it:

| Form of the problem | Fields to look at |
|---|---|
| Interface or layer below the grid size | multiphase flow, crystal growth, super-resolution optics |
| Several ordered surfaces that must not cross | seismic interpretation, geological modelling, layered materials |
| Telling sheets, threads and blobs apart | cosmology, materials tomography, computational topology |
| A quantity seen only indirectly | inverse problems, geophysics, astronomy, data assimilation |
| Matching two distributions or shapes | optimal transport, computational geometry, graphics |
| Many local decisions that must agree | statistical physics, coding theory, combinatorial optimisation |
| Weak signal in structured noise | radar, gravitational-wave analysis, communications |
| Parts of a spectrum never measured | radio astronomy, cryo-electron microscopy, seismic trace interpolation |
| What a trained network computes, but without the network | learning theory that ends in a formula: analytic diffusion scores, kernel feature learning, approximate message passing, optimal singular-value shrinkage |

3. **Search for both ends.** First the recent work and the standard method of that field, including why its users dropped the earlier one. Then the *combination* with your domain, in two or three wordings, because the same idea may already be here under another name.
4. **Compare assumptions, not pictures.** List what the borrowed method needs (known contrast, noise model, conservation, dimension, sampling) and mark each as true, roughly true or false here. A false one that carries the method ends the transfer.
5. **Transplant the principle, not the package.** Usually one equation or constraint is what helps. Try it on the located failure in its smallest form, against the simplest local rule that aims at the same failure. If the simple rule does as well, keep the simple rule.
6. **State the niche in one sentence:** what is done elsewhere, what is done here, and which piece nobody was found to combine. Say how far you searched; "not found" is not "new".

Go back over your own refuted ideas as well. One that failed under another condition is worth a retest if the reason it failed is absent here.

Reject a transfer that only renames what the program already does, or that brings a network in through a dependency.

## Verify the cause before the fix

A fix without a verified cause is a random step. Fill this in first:

| Candidate cause | For | Against | Cheapest test that could refute it |
|---|---|---|---|

Always list "bug or mismatched inputs" (units, alignment, wrong version) and "the reference uses another convention". Test the cheap ones first, not the likely ones. Check the diagnostic itself on a case with a known answer. After two refuted fixes of the same part, do not try a third variant.

A finding that excuses your method ("the labels are wrong there") needs evidence from another source and never changes the locked score. Report the alternative number next to it.

## Read a failure

Keep observations, guesses and open questions apart in your notes. Then ask which of these is true:

| Situation | Direction |
|---|---|
| The needed information is not in what the program computes | new observation: other scale, neighbour relation, physical or anatomical constraint |
| It is computed, then lost (threshold, average, early hard decision) | keep alternatives longer, decide later |
| It is available and the decision is wrong | change the decision rule |
| The correct answer is never among the candidates | change how candidates are generated; ranking cannot help |
| The reference is wrong or ambiguous | record it, exclude it by a stated rule or report separately |

## Choose the next experiment

Start from a doubt, not from the hope of a better score. Finish this sentence before running anything: "if I see A, I will ...; if I see B, I will ...". When both halves end in the same action, the run is not worth its cost.

| You cannot tell whether | Test | If the first | If the second |
|---|---|---|---|
| the information is missing, or present and badly used | For this one decision, give a strong classical learner (boosted trees, say) everything the program computes, cross-validated on `fit` | It fails as well: compute something new | It succeeds: keep the inputs, replace the rule, and read off which inputs it relied on |
| a rule works for its stated reason, or through something that usually comes with it | Find or simulate inputs that have the reason without its companion, and the reverse | The gain follows the reason: keep the rule | It follows the companion: restate the rule honestly and judge it again, or drop it |
| a gain is real, or the luck of having chosen it | Score old and new on `fit` cases not looked at while the rule was written, with its constant moved both ways | The gain stays: spend a dev look | It fades: discard it, and count the attempt |
| the quick test is unrepresentative, or simply too small | List every difference from the full run (cases, resolution, settings, order of steps). Switch half of them, then halve again | The result flips with one difference: make the quick test match there | It never flips cleanly: add cases until the noise floor is below the effect |
| two parts repair different failures, or the same ones | No new run: from the per-case scores, list what each part fixes on its own | Different cases: combine them. If the sum falls short, look at the first step where both act | Same cases: keep the simpler part |
| the method is wrong, or the label | Look at the raw data of the disputed cases without knowing which answer is whose, or use a reference made another way | Correct the method | Record it as reference error; the locked score stays |

The learner in the first row is a diagnostic. If it later enters the method, the rules for fitted parts apply.

*Example.* A cell counter merges cells that touch. Is the gap between them invisible, or lost on the way? Count the merged pairs whose gap can be seen in the raw image but not after smoothing. If there are many, decide before smoothing. If there are few, no threshold will help, and the next idea needs another cue, such as the narrow neck in the outline.

When no such doubt is left and progress has stopped, return to the literature with the *located* failure as the query, then borrow from other fields (above).

## Keep the method small

- After each new best, remove one rule at a time and keep it only if named cases need it.
- Prefer parameters derived from the image or from physical units over fixed constants.
- Never key a rule on a case ID, file name or dataset, directly or through a proxy such as voxel size.
- For conditions that differ in degree (noise, drift, resolution), measure the degree in the input and let one rule respond to it, instead of switching on a device or dataset tag. On inputs that need no correction it should do almost nothing; test that.
- Before keeping a rule, state why it should hold on unseen data and which input would break it. No reason, no rule.
- List in `regress/cases.csv` the cases each rule exists for (`case,limit,rule`; limit is the worst acceptable score).
- Keep steps separately testable, so that a change in one does not require understanding all.

## When to stop

Stop at the budget, when the target is met, or when the remaining failures share a cause that no available information resolves. Report the last case as a finding: which information is missing and what evidence shows it.

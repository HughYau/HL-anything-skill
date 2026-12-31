# {{NAME}}

## Question
<!-- One sentence: the scientific need, and why a light method would help. -->

## Is it suitable?
- Feedback, visibility, truth, structure, headroom:

## Input and output
- Input:
- Output (format, space, labels):

## Metrics
- Primary: {{AGGREGATE}} {{METRIC}} ({{DIRECTION}} is better). Why this one:
- Guards that must not get worse, and by how much:

| Metric | Role (ranks / part / guard / reference) | How it is computed | Why it was chosen | What it cannot see |
|---|---|---|---|---|

- Noise floor (measured before `lock eval`):
- Error of the reference itself (agreement table, floor, convention test):
- Equivalence margin, if "as good as the SOTA but smaller" would count as success, and where it comes from:
- Smallest gain that matters:

## Resource target
- Hardware, time per case, memory:
- Total size of all run-time files (weights, tables, atlases), and that of the SOTA:
- Fitted parts allowed, and how readable they must be:

## Data
| Dataset | n (subjects) | How the truth was made, and its convention | Counts for which metrics, weight | Use (fit / dev / check / sealed) | Limits |
|---|---|---|---|---|---|

Reserved or forbidden cases:

## Generalisation
- Check cases (source, n) and when they may be scored:
- Which data are simulated, or share an assumption or a starting tool with the method:
- Condition that must hold on real data alone:

## Boundary
- Final method: no neural networks, including frozen, random, distilled or inside a dependency.
- Exploration: literature, web, existing code and neural baselines allowed. Sealed cases are not.
- Agreed exceptions: none

## Budget and stopping
- Trials / hours / parallel sessions:
- Stop when:

## Assumptions made without asking the user

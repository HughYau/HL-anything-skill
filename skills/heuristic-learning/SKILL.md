---
name: heuristic-learning
description: Start and run a project that looks for a lightweight, non-neural method (rules, geometry, physics, atlases, classical statistics and ML) for a scientific problem usually solved with deep learning, and benchmark it honestly against the neural SOTA. Covers suitability check, literature scan, project scaffold, evaluator and noise floor, competing hypotheses, failure-driven iteration, parallel sessions and a one-shot sealed test. Use whenever the user wants to replace, avoid or match a neural network with something small, interpretable or CPU-only, asks whether a task really needs deep learning, mentions Heuristic Learning or "Beating Neural Nets with Code", or wants an agent to iterate a hand-written algorithm against a metric. 中文触发：启发式学习、启发式方法、不用深度学习、不用神经网络、轻量方法、低算力、传统方法能不能打过DL、真的需要深度学习吗、写代码代替模型、和SOTA对比的探索项目、初始化HL项目。Not for training or compressing a neural network, or diagnosing one failed experiment.
---

# Heuristic Learning

Ordinary training updates weights from a loss. Here you are the optimiser and the program is what gets updated: look at failures, work out what the program cannot tell apart, change the code, measure again. The product is a method someone can run on a modest machine and read.

The aim is **discovery, not proof**. Read the literature, borrow ideas, use neural models to learn where the difficulty lies. A finding such as "classical methods reach the network on 5 of 7 tissues, and the other two need X" is a good outcome. A win produced by a soft baseline or a reused test set is worthless, because the user will build on it.

## Boundary

| | Allowed | Not allowed |
|---|---|---|
| **Final method** | rules, geometry, morphology, graph cuts, PDEs, atlases, registration, ridge, SVM, GMM, trees, boosting, dictionaries, search, numerical optimisation | any neural network, including frozen, random, distilled or hidden inside a dependency |
| **While exploring** | papers, web, existing code, neural SOTA as a baseline and as a diagnostic instrument | sealed cases, their labels or scores |

**No neural network does not mean no weights.** Fitted numbers are welcome: coefficients, tables, templates, small models. What this approach avoids is the black box and the bulk, because being readable and small is much of its advantage over a network. Therefore:

- Every fitted part states what goes in, what it decides and what its numbers mean, so that someone from the field can judge whether they are plausible.
- Total size is a result, reported next to accuracy and time: everything needed at run time, counted the same way for every method, atlases and case libraries included.
- Between candidates equal within noise, take the more readable one, then the smaller. Roughly from readable to opaque: measured or physical quantity, a few coefficients on named features, template or table, small additive or tree model, large ensemble or case library. The last can be as opaque as a network. Use it to learn *which information* helps, then try to state that in a smaller, readable form and report what it costs.

Training on a network's outputs as labels moves its knowledge into the method. Treat that as an exception the user must agree to, and report it. `task.md` may tighten or loosen this table; if it is silent, the table holds.

## Workflow

`HL` below means `python3 <this skill's directory>/scripts/hl.py`. It needs Python 3.10 or later and only the standard library.

### 0. Is the problem suitable?

Answer these from evidence, in a few lines. They go into `task.md` once it exists.

- **Feedback**: can one candidate be scored in minutes, at least on a small subset?
- **Visibility**: can a failure be opened, looked at and located?
- **Truth**: is the reference better than the methods being judged, and by whose convention?
- **Structure**: is there known geometry, physics, anatomy or statistics to exploit?
- **Headroom**: is there a real gap between the simple methods and the SOTA?

If feedback or truth is missing, building it is the first task. If the problem is mostly open-ended semantics with no exploitable structure, say so and suggest a narrower sub-problem.

### 1. Scaffold

`HL init DIR --name NAME --metric METRIC --direction higher|lower` creates the project. Add `--aggregate mean` when each case is simply right or wrong, and `--balance COLUMN` (a column of the score file, such as the dataset) when the cases come from sources of different size or with different references; otherwise the largest one decides the ranking. If the folder already has its own structure, use a subfolder and follow local rules on data, machines and reserved cases.

### 2. Learn the field

Fill `sota.md` before proposing anything. Use the `literature-review` skill if present and the scope justifies it. Look for:

1. the neural SOTA: inputs, training data, reported numbers *with their protocol*, whether code and weights run here;
2. the best **non-neural** methods, including those from before deep learning took over, and why they were abandoned. The reason may have expired;
3. what the network plausibly exploits (shape prior, context range, intensity invariance), written as something a program could compute;
4. overlap between any method's training data and our test cases;
5. existing results, data and tools in the user's own folders. Link them rather than recompute them;
6. **other fields that solve the same problem under another name.** Restate the bottleneck without domain words and search mathematics, physics, computer science and engineering for that form, recent work included. Procedure and novelty check: "Borrow from other fields" in `references/explore.md`.

Find out **where the method will be used most** (device, protocol, population) and write it in `task.md` as the main condition, with the others as secondary. Then complete `task.md`: input, output, one primary metric, guards, resource target, budget, stopping rule. Fill its metric and data tables so that a reader from another field understands what is measured, why, and what it misses, before any method is scored. Fill `splits.csv` by independent unit (subject, not slice): `fit`, `dev`, `check` (seen only at milestones) and `sealed`. `fit` must contain real cases of the main condition; what is missing there gets decided by accident. If there are none, find them before exploring. Sealed cases should ideally come from another dataset or site, with their data outside the project folder. This makes misuse visible; it does not physically prevent it.

### 3. Benchmark before inventing

Read `references/benchmark.md`. The order matters: trials scored before a change to `eval/` or `splits.csv` drop out of the ranking.

1. Write `eval/evaluate.py` and test it on cases with a known answer.
2. Put baseline code in `baselines/`: trivial, best classical, neural SOTA, all under **one protocol**.
3. Measure the noise floor, and how far the reference itself can be trusted, and write both into `task.md`. Then `HL lock eval`.
4. Score the baselines and `HL log --kind baseline` each. Score the SOTA on `fit` too; otherwise you cannot see, case by case, where the gap is.
5. Look at the worst cases as images, before thinking of ideas.

If a classical baseline already matches the SOTA, tell the user. Either stop there, which answers the question, or change the target to what remains: robustness, cost, or the failing subset.

Keep this proportionate: one evaluator, one primary question. If more effort goes into measuring than into the method, stop measuring.

### 4. Write competing ideas, then lock them

In `ideas.md`, write at least five **structurally different** strategies. Each states how it acts on an input, a concrete case where it would decide differently from another idea, the most it could fix even if perfect, and what result would make you drop it. Variants that change only parameters, capacity or solver count as one idea.

At least one idea should come from another field (step 2, item 6). Then look for the assumption all of them share, and add one that breaks it. Before developing any of them, give each the same small budget and a yes/no feasibility test, then carry the two or three with the best slope and ceiling ("Search like stochastic gradient descent" in `references/explore.md`). `HL lock ideas` keeps the original, so later you can tell a prediction from a rationalisation. New ideas are welcome afterwards; add them below with a date.

### 5. Explore

Read `references/explore.md`. The loop:

1. Open shared failures next to **similar cases that succeed**. Ask: *which two situations does the program treat as the same although they need different answers, and at which step is the difference lost?*
2. Write the prediction, then run the smallest experiment whose result would change what you do next. Change one thing at a time: a bundle that scores better teaches nothing and hides what it broke.
3. `HL compare OLD.csv NEW.csv --metric M`: read fixed, broken and worst cases before the mean.
4. Keep, change, merge or drop, citing the evidence. Record it with `HL log`, failures included. It stores a copy of `policy/`, or of `--code DIR`; give `--looks N` if a sweep of N settings stands behind the number. `HL decide` revises a decision later.
5. Add the cases a rule exists for to `regress/cases.csv`. After each new best, try deleting rules, then check with `HL regress SCORES.csv`. A system that only grows becomes impossible to change.

After two tuning-only trials in a row, stop tuning and question the shared assumption (`HL status` flags this). When kept steps each gain less than a tenth of the remaining gap, do not refine further: jump to a branch that differs in kind. Commit working states if the project is under git. Keep the code's defaults equal to the recorded best, with new parts opt-in until adopted.

Look at dev only when `fit` shows a gain on the main condition without unexplained losses. A small loss on a secondary cohort of `fit` can be a large one elsewhere, so explain it before the look.

**One session or several?** Decide yourself. Go parallel when two or more locked ideas are independent and each needs real implementation; stay single while the evaluator is unsettled, the failures are not understood, or the routes would edit the same code. Read `references/sessions.md` before launching.

**Guard against overfitting.** You read every dev failure and write code against it, so dev is your training set, exactly as in deep learning; having no weights does not protect the method. Read the generalisation section of `references/benchmark.md` before the first keep decision. In short:

- A rule needs a reason from the domain or from how the data are produced, one that would hold for a unit, device or site you have never seen. "It raised dev" is not a reason.
- One method for all inputs: no switch by dataset, and no constant chosen per dataset.
- Constants are set on `fit`, then moved by ±25 % or so; a gain that vanishes was tuned, not found.
- Keep a `check` split, from other sources if possible. Do not open its failures. Score it only at milestones, about every ten dev looks, with the baselines (`HL log --split check`). `HL status` reminds you. If dev improves and check does not, go back.
- Report real data and each source separately. A gain on simulated or easy data must not pay for a loss on real data.

### 6. Finish

1. Test robustness to the changes expected in use (`references/benchmark.md`), while the method may still change.
2. `HL audit` lists neural or gradient code, the shipped size and the largest files. List every fitted part in `report.md`, and try halving the largest one. Investigate each hit; a clean scan is not proof.
3. Write one script in `baselines/` that scores our method and every baseline on a named split, and **try it on dev first**, because a typo would use up the sealed run. Then `HL lock policy`, which freezes the method, baselines, evaluation and `task.md`, and `HL final --scores OURS.csv --baseline NAME=ITS.csv -- COMMAND` runs the sealed test **once** for all of them. Do not change the method afterwards; if a bug forces it, the sealed set has become a dev set, and the report must say so.
4. Write `report.md`: accuracy with uncertainty, worst cases, robustness, runtime and memory on the target hardware, size, what each surviving rule contributes, what still needs a network and why. End with one lesson on choosing experiments, stated with its limits.

Name the result plainly: **better**, **equal within noise**, **equivalent to the SOTA and cheaper** (margin fixed beforehand, see `references/benchmark.md`), **cheaper at a stated accuracy cost**, **better only on a stated subset**, or **behind, with the gap located**.

## Working with the user

Write project records in the user's language. Work autonomously between checkpoints. Report after step 3 (are these the right baselines and metric?), and before the sealed run. If nobody is available, go on with the most conservative choice and list it under "Assumptions" in `task.md`; do not use that to widen the boundary. Otherwise interrupt only for a changed goal, an exception to the boundary, a new large install, or a budget overrun.

To resume, run `HL status`, then read `task.md`, the end of `trials.jsonl` and the current best.

## References

- `references/benchmark.md`: evaluator checks, fair baselines, small samples, verdicts. Read at step 3.
- `references/explore.md`: choosing branches and when to jump, diagnosis, oracle substitution, borrowing from other fields, what to try when stuck. Read at step 5, and its section on other fields at step 2.
- `references/sessions.md`: parallel routes and the brief each agent gets. Read before launching any.
- `references/origin.md`: where the method comes from and what its evidence does and does not show.

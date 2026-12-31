# HL Anything

[中文](README.md)

**HL Anything** is an Agent Skill for Heuristic Learning. Ordinary machine learning updates weights from a loss; Heuristic Learning puts a coding agent (such as Claude Code) in the optimizer seat and updates a *program*—inspect failures, figure out what the code cannot tell apart, change it, measure again. HL Anything wraps that loop in a rigorous workflow for scientific problems usually solved with deep learning, so you find out how far a small, readable, non-neural method actually goes.

## Where the idea comes from

- **Jiayi Weng (翁家翌), 2026 — *Heuristic Learning***
  In [*Learning Beyond Gradients*](https://trinkle23897.github.io/learning-beyond-gradients/) (May) and [*Beating Neural Nets with Code*](https://trinkle23897.github.io/beating-neural-nets/) (Dec; [public repo](https://github.com/Trinkle23897/beating-neural-nets)), an agent edited code directly without neural nets or gradient descent. It hit **66.0% top-1 on ImageNet** (AlexNet 56.5%, ResNet-18 69.8%—using Fisher vectors, ridge regression, and 62 MiB of fitted parameters) and went **7 wins, 1 tie, 3 losses on 11 MuJoCo tasks**, while losing to a CNN trained from scratch on four further vision tasks. To test what the agent could invent alone, ImageNet runs banned web and literature search.
- **Sida Peng (彭思达) — *SGD on the idea***
  His [`learning_research`](https://github.com/pengsida/learning_research) slides frame improving a method as SGD on the idea itself: `loss = ‖ Experiment(idea) − Target ‖`, failure analysis is the gradient, and an unverified change is a random step. The repository's written notes also stress minimal feasibility tests with a pre-declared yes/no criterion.

From Weng's work (especially the `explore-policy` skill in his repo), HL Anything carries over code as the learned artifact, five structurally different ideas before testing, asking *"which two situations does the program wrongly treat as the same?"*, questioning the shared assumption after two tuning-only rounds, and choosing experiments by what their outcome would change.

## What HL Anything adds

- **SGD with restarts** — Methods that differ in kind sit in different valleys. Spread across five distinct ideas first, pick by slope and ceiling rather than current score, and jump when gains shrink.
- **Required scouting** — Surveys the neural SOTA, pre-deep-learning methods (whose reason for abandonment may have expired), and other fields solving the same mathematical bottleneck under another name.
- **Overfitting guards for rules** — Writing code against `dev` failures still overfits `dev`. Splits data by independent unit (`fit` / `dev` / `check` / one-shot `sealed`), demands a domain reason for every rule, perturbs constants by ±25%, and tries deleting rules after each new best.
- **Honest benchmarks** — Tests the evaluator on known answers, measures the noise floor and the reference labels' own error, runs every baseline under one protocol, and tracks accuracy against runtime and total shipped size (Pareto front).
- **Readable weights allowed** — No neural network does not mean no weights. Coefficients, templates, and small statistical models are welcome if readable and counted in the total shipped size. *"Behind the network, with the gap located"* is a valid result.

A single stdlib script (`hl.py`, Python 3) handles the bookkeeping—locks, code snapshots, case-by-case comparisons, neural-code audit, and a one-shot sealed run—and the agent can split independent ideas into parallel sessions. It works autonomously and pauses to check in with you twice: after the baselines, and before the sealed test.

## Try it

```bash
git clone https://github.com/HughYau/HL-anything-skill
mkdir -p ~/.claude/skills
cp -r HL-anything-skill/skills/heuristic-learning ~/.claude/skills/
```

`hl.py` needs Python 3.10 or later and nothing else. Start a session in English or Chinese:

> Use the heuristic-learning skill on this task to see how close a lightweight, interpretable non-neural method can get to our neural SOTA, benchmarked honestly.

Best for problems with exploitable structure, minutes-scale feedback, and inspectable failures. Full details live in `skills/heuristic-learning/SKILL.md`, `references/`, and `scripts/hl.py`.

## Citation

To cite Heuristic Learning, please cite Jiayi Weng's posts:

```bibtex
@misc{weng2026learning_beyond_gradients,
  title = {Learning Beyond Gradients},
  author = {Weng, Jiayi},
  year = {2026},
  month = may,
  howpublished = {\url{https://trinkle23897.github.io/learning-beyond-gradients/}},
  note = {Blog post}
}

@misc{weng2026beating_neural_networks_with_code,
  title = {{Beating Neural Nets with Code}},
  author = {Weng, Jiayi},
  year = {2026},
  month = dec,
  howpublished = {\url{https://trinkle23897.github.io/beating-neural-nets/}},
  note = {Blog post}
}
```

---

Released under the [MIT License](LICENSE).

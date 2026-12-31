# Parallel routes

Several fresh sessions explore more broadly than one, because each is not anchored on the others' choices. They also multiply cost and can overload a shared machine.

## Plan

- Usually 2 to 4 routes, one locked idea each, chosen to differ in structure. Spend on ideas that could overturn the current view.
- The first spread over branches and the restart after a plateau (`explore.md`) are the best moments: one route per branch, each with a feasibility test and a stopping rule, blind to the others. Fine tuning of one branch does not gain from parallel sessions.
- Tell every route what is already refuted, but not what you expect of its branch.
- Each works in `routes/<slug>/` and writes nowhere else. Data, `eval/` and the starting method are read-only.
- Follow the user's own delegation rules on models, and state the model and reason. Implementing a route needs a strong model; literature extraction does not.
- Divide cores, memory and disk between routes in advance. Use a lock for a single GPU and any existing locks of the project.
- Give each a budget and a stopping rule.

## Brief for each route

Fill in and send, with paths instead of pasted content:

```
Goal: improve <metric> on <task> with one idea: <ID and title from ideas.md>.
Read first: task.md, sota.md, your idea in ideas.md, eval/evaluate.py, and
<skill directory>/references/explore.md.
Start from: <path>, current dev scores <csv>.
Work only in routes/<slug>/. Do not edit eval/, data, or other routes.
Final method: no neural networks (table in task.md). Papers and web are allowed.
Do not open sealed cases. Do not read other routes' folders.
Resources: <cores, GPU rule, RAM, disk>. Budget: <trials or hours>.
Drop the idea if: <condition from ideas.md>.
Deliver in routes/<slug>/: runnable code in code/, outputs in runs/, per-case dev CSV, notes.md with every
trial (including failed ones), cases fixed and broken versus the start, runtime,
what you did not test, exact command to reproduce.
Return a summary of at most 20 lines.
```

Independent routes should not see each other's results until they finish. If a finding would save all of them wasted work, such as an evaluator bug, stop and tell everyone.

## Integrate

1. Re-run each route's command and the locked evaluator yourself. Reported scores are claims until then.
2. Compare on the same cases with `HL compare`, and log each as a trial with `--idea` and `--code routes/<slug>/code`.
3. Look at which failures each route fixes *alone*. Complementary fixes are worth combining; run the 2×2 comparison to check.
4. Take the best as the start of the next round. Run another round only if it tests something new.
5. Selecting the best of several inflates its dev score, so expect a drop on sealed data.

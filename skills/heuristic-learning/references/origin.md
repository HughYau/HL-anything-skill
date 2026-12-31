# Origin and evidence

The approach follows Jiayi Weng's two 2026 posts:
- *Learning Beyond Gradients* (May), https://trinkle23897.github.io/learning-beyond-gradients/
- *Beating Neural Nets with Code* (December), https://trinkle23897.github.io/beating-neural-nets/ with prompts and records at https://github.com/Trinkle23897/beating-neural-nets

Taken from there, in our own words: code as the thing being learned; five structurally different ideas written down before testing; asking which cases the program wrongly treats alike; the shared-assumption check after two tuning rounds; choosing experiments by what they would change; per-case fixed/broken records; simplifying after each best; sealed evaluation; several sessions with selection between rounds. Several of these come from the `explore-policy` skill in that repository.

The view of improving a method as SGD on the idea, with the verified cause of a failure as the gradient, and the small yes/no feasibility test come from Sida Peng's *learning_research*, https://github.com/pengsida/learning_research. The restarts are ours.

Changed on purpose: the author forbade literature and web access, to measure what the agent could do alone. We want useful methods, so scouting is required. Added for scientific data: evaluator tests, label conventions, noise floor, small samples, worst cases, oracle substitution.

## What the evidence shows

- ImageNet: 66.0% top-1, against 56.5% for AlexNet and 69.8% for ResNet-18. The method is Fisher vectors with ridge regression and 62 MiB of fitted parameters. That is classical statistical learning, not a list of hand-written rules.
- On four further vision tasks (clothing, one-shot characters, street segmentation, depth) the same recipe lost to a CNN every time. The segmentation gap was 45.1 against 55.2 mIoU.
- Control tasks did better: 7 wins, 1 tie, 3 losses on 11 MuJoCo tasks; 19 wins, 1 tie, 37 losses against Agent57 on Atari.
- Robustness can be poor. The Montezuma player averaged 389,348 in the main protocol, but 15,973 with 25% sticky actions and a longer frame cap.
- Some comparisons mix protocols, some openings were also used in tuning, and some Atari policies drew on walkthroughs or emulator internals.
- Prompt wording: in ImageNet round 1 the shorter prompt won over the extended one, and in round 2 a session with the revised skill won. With two sessions per variant, neither shows that a wording works.

So expect the best chances where structure is strong and feedback is quick, and expect dense perception to be hard.

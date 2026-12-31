# HL Anything

[English](README_en.md)

**HL Anything** 是一个面向启发式学习（Heuristic Learning）的 Agent Skill。

**这个任务，真的需要深度学习吗？** 做科学计算或 AI for Science 时，很多问题自带强物理、几何或统计结构，默认起手却还是搭网络、上卡。反过来，如果让 Claude Code 这类编程 Agent 直接去写传统算法，又很容易变成对着验证集不停打补丁，得出一个自己都不敢信的“打平 SOTA”。

HL Anything 让 Agent 直接迭代算法代码——看失败案例、找原因、改代码、重新评测——同时给这套循环套上严谨的科研评测与防过拟合纪律，帮你诚实地探明：**一个轻量、可读、不用神经网络的方法，到底能走到哪一步。**

## 想法从哪来

- **翁家翌（Jiayi Weng，2026）— 启发式学习（Heuristic Learning）**
  在 [*Learning Beyond Gradients*](https://trinkle23897.github.io/learning-beyond-gradients/)（5 月）和 [*Beating Neural Nets with Code*](https://trinkle23897.github.io/beating-neural-nets/)（12 月；实验与 Skill 公开在 [Trinkle23897/beating-neural-nets](https://github.com/Trinkle23897/beating-neural-nets)）中，Agent 不训练神经网络、不做梯度下降，直接改代码：ImageNet 拿到 **66.0% top-1**（AlexNet 56.5%，ResNet-18 69.8%，本质上是 Fisher Vector + 岭回归，62 MiB 拟合参数）；MuJoCo 11 个任务 **7 胜 1 平 3 负**；不过在另外 4 个视觉任务上全输给了从头训练的 CNN。另外，ImageNet 实验当时禁止了搜索和查文献。
- **彭思达（Sida Peng）— “对 idea 做 SGD”**
  他的 [`learning_research`](https://github.com/pengsida/learning_research) 幻灯片把改进方法类比为对 idea 做梯度下降：`loss = ‖ 实验结果(idea) − 目标结果 ‖`，分析失败原因是在算梯度，没搞清原因就改等于加了个随机梯度。仓库里的文字笔记还强调，先做最小可行性实验，并提前写好“是/否”判据。

HL Anything 沿用了翁家翌（含其 `explore-policy`）的几个核心习惯：把代码当成被学习的对象；开测前先写五种结构不同的思路；反复追问“*程序把哪两种情况误当成了同一种*”；连续两轮只是在调参时停下来质疑共同假设；以及先想清楚结果会怎样改变下一步，再决定做哪个实验。

## 它往里加了什么

- **别在错的山谷里死磕 → 带重启的 SGD**：不同门类的方法落在不同的山谷里。开局先铺开五条结构不同的路线，看斜率和上限来挑分支；一旦收益变薄，就写下这几步共用的假设，跳出来换条路重开。
- **别闷头重造轮子 → 强制调研与跨领域借法**：这里放开了搜索限制，既去翻深度学习之前的老办法，也把领域黑话剥掉，看看别的学科有没有在解同一个数学问题。
- **别以为没权重就不会过拟合 → 把 `dev` 当训练集防**：按独立单元（比如受试者而不是切片）切出 `fit` / `dev` / `check` / 一次性 `sealed`；每保留一条规则都要说得出领域里的理由，常数得经得起 ±25% 的扰动，每次刷新最好成绩再试着删掉多余规则。
- **别拿歪尺子量自己 → 先验评测，再查标签误差**：先测通评测脚本、量出噪声底线，再把参考标注本身也当成一位标注者去查误差；所有基线在同一协议下跑，同时看“精度—耗时”和“精度—总体积”的 Pareto 前沿。
- **不用神经网络 ≠ 不准有权重**：拟合系数、模板、小统计模型都能用，只要能读懂，并且把运行时要用到的文件都老实算进总体积。“**落后于网络，但定位出了差距在哪里**”同样是好结论。

这些约束由只依赖 Python 3 标准库的 `hl.py` 来管：锁定关键文件、保存代码快照、逐例对比结果、审计神经网络代码，以及把控唯一一次封存测试。遇到彼此独立的思路，Agent 也能拆成并行会话分头试；平时基本不用你盯着，只会在**基线跑完后**和**封存测试前**停下来找你确认两次。

## 试试看

```bash
git clone https://github.com/HughYau/HL-anything-skill
mkdir -p ~/.claude/skills
cp -r HL-anything-skill/skills/heuristic-learning ~/.claude/skills/
```

`hl.py` 需要 Python 3.10 或更高版本，不用装别的依赖。开个会话直接说（中英文都行）：

> 用 heuristic-learning skill 帮我看看这个任务不用深度学习、靠轻量可解释的方法能做到什么程度，并和现有 SOTA 诚实地对比。

适合有可利用结构、几分钟内能跑完一次评测、失败案例也能打开细看的问题。完整规范见 `skills/heuristic-learning/SKILL.md`、`references/` 和 `scripts/hl.py`。

## 引用

引用启发式学习，请引原作者的两篇博文：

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

以 [MIT 许可证](LICENSE)发布。

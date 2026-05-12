# Zhu 2025 Baseline 记录

## 相关文献

1. Zhu et al. 2025, RSC Mechanochemistry, DOI `10.1039/D5MR00006H`
2. Zhu et al. 2025, Ultrasonics Sonochemistry, DOI `10.1016/j.ultsonch.2025.107427`
3. Zhu et al. 2025, Ultrasonics Sonochemistry, DOI `10.1016/j.ultsonch.2025.107593`

## Baseline 角色

这些工作用于构造 direct ML / dimensionless-input baseline，而不是 LABP 的外部验证主线。

LABP 需要与以下路线区分：

```text
operating parameters or Pi groups -> observable
```

LABP 路线是：

```text
operating conditions -> acoustic field -> single-bubble q_phi
-> physics-defined states -> latent bubble population -> observables
```

## CatBoost / Pi-groups 工作

文献：

```text
docs/references/pdfs/1-s2.0-S1350417725003724-main.pdf
```

核心信息：

* 输入：physically-derived dimensionless variables, Pi1-Pi7；
* 模型：七类监督学习算法比较，最终 CatBoost 作为主要模型；
* 输出任务：SCL intensity、SCL area、IORS、IORS + H2O2；
* 报告：dimensionless-input models 优于 dimensional inputs；
* 报告：CatBoost 在 reserved test set 上表现较高，并可外部验证。

对 LABP 的意义：

* direct ML baseline；
* dimensionless direct ML baseline；
* 证明“只做 ML 预测 observable”会撞车，需要强调 LABP 的 latent closure。

## Dimensionless MLR 工作

文献：

```text
docs/references/pdfs/1-s2.0-S1350417725002068-main.pdf
```

核心信息：

* 使用 Buckingham Pi theorem 建立 Pi1-Pi7；
* 结合 multivariate linear regression；
* 输出包括 SCL intensity、effective SCL proportion、IORS、IORS + H2O2；
* 主要价值是说明 dimensionless groups 可作为物理输入 baseline。

## 拟在本文中设置的 baseline

| Baseline | 输入 | 输出 | 用途 |
|---|---|---|---|
| direct MLP | dimensional operating parameters | SL/OH/H2O2/KI | 证明直接预测不足 |
| CatBoost dimensional | dimensional operating parameters | SL/OH/H2O2/KI | 对照树模型 |
| CatBoost Pi-groups | Pi-like dimensionless groups | SL/OH/H2O2/KI | 对照 Zhu 2025 路线 |
| fixed bubble distribution | fixed n(R0) + q_phi | SL/OH/H2O2/KI | 证明动态气泡群必要 |
| single scalar activity | one latent scalar | all observables | 证明多 observable 不能压缩为一个标量 |

## 写作边界

不要写：

> We use machine learning to predict sonochemical activity.

应写：

> Direct ML predicts observables from operating parameters. In contrast, LABP predicts a hidden, physically constrained distribution of active bubbles and then derives observables from state-dependent bubble contributions.


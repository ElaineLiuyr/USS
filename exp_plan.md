# Ultrasonics Sonochemistry 投稿实验设计 v2.0

版本定位：收缩版、机制主张版、可消融版。

本文不再定位为“大规模仿真 + ML 预测框架”，而定位为：

> A physics-constrained, state-resolved latent active bubble population closure for explaining non-equivalent sonochemical observables.

中文主线：

> 提出一个物理约束、状态分辨的潜在活性气泡群闭合模型，用来解释 SL、OH、H₂O₂、KI/I₃⁻ 和 SCL 等声化学指标为什么相关或不相关。

核心修改原则：

* 不声称首次考虑 active bubble populations。
* 不把论文写成机器学习预测声化学产率。
* 不追求第一篇做成声化学万能预测器。
* 不主打文献实验绝对值预测。
* 不把 SCL 作为强定量目标，而作为外部相关性检查。
* 不让 latent state 完全自由学习，而由单泡物理相图给出软先验。
* 不用单一 virtual reactor 世界自证，而构造一族 physically plausible population-prior worlds。
* 用强消融证明 state-resolved LABP 比 single scalar activity 或 direct ML 更有必要。

⸻

## 1. 论文主问题

推荐主问题：

> Can a simulation-trained, physics-constrained latent active bubble population explain non-equivalent sonochemical observables across frequency, pressure, reactor geometry and dosimetry type?

中文：

> 一个由仿真训练、受物理约束的潜在活性气泡群模型，能否解释不同频率、声压、反应器几何和剂量测定方法下，SL、OH、H₂O₂、KI/I₃⁻ 和 SCL 等声化学观测量为什么不是等价指标？

全文中心假设：

> Sonochemical observables are not direct functions of ultrasound frequency and power, nor interchangeable readings of a single activity scalar. They are state-dependent integrals over latent subpopulations of cavitation bubbles with different radius distributions, collapse severities, reaction locations and chemical pathways.

中文：

> 声化学观测量不是频率和功率的直接函数，也不是同一个“声化学活性标量”的不同读数；它们是不同半径分布、塌陷强度、反应位置和化学路径的潜在气泡子群的状态依赖积分。

这个主张要贯穿摘要、引言、方法、结果和讨论。

⸻

## 2. 推荐题目

最推荐题目：

> A physics-constrained latent active bubble population model for multi-observable sonochemical activity

备选题目：

> A state-resolved latent bubble population closure for explaining non-equivalent sonochemical dosimetry

> Linking single-bubble chemo-dynamics to sonochemical dosimetry through a physics-constrained latent bubble population

题目中保留 physics-constrained 和 latent active bubble population，避免被理解为普通 ML 回归。

⸻

## 3. 需要避免的错误定位

不要这样写：

> We collected literature data and trained a machine learning model to predict sonochemical activity.

这会和已有 dimensionless regression / CatBoost / direct ML 路线接近。

也不要这样写：

> We simulated bubble dynamics under different frequencies and powers.

这会像普通 Keller-Miksis 扫参。

更稳的写法：

> Existing studies estimate active bubble numbers or directly predict sonochemical observables. This work introduces a state-resolved latent active bubble population as a physically constrained intermediate closure linking single-bubble chemo-dynamics to multiple non-equivalent macroscopic observables.

中文：

> 已有研究估算过活性气泡数，也有工作直接从操作参数预测声化学观测量。本文的创新在于引入一个状态分辨、物理约束的潜在活性气泡群闭合层，将单泡声化学动力学与多个不等价的宏观观测量连接起来。

不能声称：

> We are the first to consider active bubble populations.

应改成：

> We use active bubble population as an interpretable, constrained closure rather than as a single fitted activity number.

⸻

## 4. 与既有工作的边界

### 4.1 与 active bubble number 文献的边界

Kanthale 等关于 MBSL 和 H₂O₂ 的频率/功率研究，以及 Merouani、Dehane 等关于 active bubble number 或 active cavitation bubble number density 的工作，说明“活性气泡数量”本身不是全新概念。

本文的差异不是“首次考虑气泡群”，而是：

* latent：气泡群不可直接观测，但作为模型中间层被物理约束；
* state-resolved：不是一个活性气泡数，而是多个物理定义的活性状态；
* multi-observable：同时解释 SL、OH、H₂O₂、KI/I₃⁻，并用 SCL 做相关性检查；
* physics-constrained：能量预算、空化阈值、shielding、状态先验和空间约束共同限制模型自由度；
* simulation-trained：训练主证据来自单泡仿真和 population-prior worlds；
* literature-checked：文献数据只做外部 model checking，不进入训练集。

### 4.2 与 2025 年 CatBoost / Π-groups 工作的边界

已有路线：

```text
operating parameters or dimensionless groups -> observable
```

本文路线：

```text
operating conditions
-> acoustic field
-> single-bubble chemo-dynamics
-> physics-defined bubble activity states
-> latent active bubble population
-> state-dependent observable heads
```

对比表：

| 维度 | Direct ML / Π-groups | LABP v2.0 |
|---|---|---|
| 中间层 | 无或弱 | 状态分辨潜在气泡群 |
| 目标 | 预测 observable | 解释多指标不等价 |
| 物理约束 | 主要在输入变量 | 作用于状态、能量、阈值、屏蔽和空间分布 |
| 输出 | SL/SCL/IORS/H₂O₂ 等数值 | observable + latent state contribution |
| 文献数据角色 | 可用于训练/验证 | 只用于外部 model checking |

论文中要明确：

> Direct ML predicts observables from operating parameters. In contrast, LABP predicts a hidden, physically constrained distribution of active bubbles and then derives observables from state-dependent bubble contributions.

⸻

## 5. 第一篇的研究范围

第一篇必须收缩。

### 5.1 体系范围

* 液体：水体系；
* 气体：air，必要时用 O₂/N₂/H₂O vapor 简化组分；
* 超声：单频正弦波；
* 频率：20 kHz-2 MHz；
* 声压幅值：0.05-0.8 MPa；
* 初始半径：0.1-30 μm；
* 温度：293-313 K；
* 反应器：三类理想化声场。

### 5.2 核心观测量

主文核心预测目标只保留四个：

1. SL；
2. OH/TA；
3. H₂O₂；
4. KI/I₃⁻。

SCL 不作为强定量预测目标，只作为 RSC 2025 多指标相关性验证的一部分。

这样处理的原因：

* SCL 与 luminol 浓度、pH、界面富集、曝光、图像阈值、壁面反射和局部混合强相关；
* 第一篇若强行定量预测 SCL，会给模型引入大量不可控自由参数；
* SCL 更适合作为“多指标不等价”的外部证据，而不是主训练任务。

### 5.3 声场范围

保留三类理想化反应器：

1. uniform pressure reactor；
2. standing-wave reactor；
3. horn near-field reactor。

不做 COMSOL 级真实声场，不声称 horn map 是特定探头的精确声学仿真。

推荐措辞：

> The horn field is an idealized near-field representation rather than a calibrated acoustic simulation of a specific probe.

⸻

## 6. 总体模型架构

v2.0 架构：

```text
xi, u
-> P_a^0(x)
-> P_a^eff(x)
-> S_phi(R0, P_a^eff, f, m)
-> q_phi
-> pi_phys(s | q_phi)
-> n_theta(x, R0 | xi, u) and pi_theta(s | q_phi, xi, u)
-> Y_SL, Y_OH, Y_H2O2, Y_KI
-> SCL correlation check
```

其中：

* \xi：可观测操作条件和反应器描述符；
* u：不可观测 nuisance variables；
* P_a^0(x)：未考虑气泡屏蔽的理想声压场；
* P_a^\mathrm{eff}(x)：考虑 attenuation / shielding 后的有效声压；
* S_\phi：单泡 surrogate；
* q_\phi：单泡动力学和化学特征；
* \pi^\mathrm{phys}(s|q_\phi)：由单泡相图定义的物理状态先验；
* n_\theta(x,R_0|\xi,u)：潜在气泡半径和空间分布；
* \pi_\theta(s|\cdot)：允许对物理状态先验做小幅修正的状态概率；
* Y_m：宏观观测量。

文献数据不进入训练，只在最后做：

* normalized trend validation；
* one-point calibration validation；
* correlation matrix validation；
* uncertainty coverage check。

⸻

## 7. 声场模块

### 7.1 Uniform pressure reactor

用于建立基础规律：

\[
p_\infty(t)=p_0-P_a\sin(2\pi f t)
\]

用途：

* 训练单泡 surrogate；
* 绘制单泡相图；
* 分析状态划分；
* 作为最干净的 baseline。

### 7.2 Standing-wave reactor

用于模拟 plate transducer 或 cylindrical standing-wave reactor 的理想化声场：

\[
\nabla^2 \hat p + k_\mathrm{eff}^2 \hat p = 0
\]

边界可写成：

\[
\frac{\partial \hat p}{\partial n}=i\omega\rho u_t
\]

第一版先用无气泡线性声场，再加入平均场衰减：

\[
k_\mathrm{eff}=k_0+i\alpha_\mathrm{cav}
\]

\[
\alpha_\mathrm{cav}(x)=
\int n_\theta(x,R_0)\sigma_\mathrm{abs}(R_0,f,P_a)\,dR_0
\]

用途：

* 对应中高频 SL/H₂O₂ 文献；
* 对应 RSC 2025 的频率、功率、体积或液位变化；
* 检查空间分布和 shielding 对宏观趋势的影响。

### 7.3 Horn near-field reactor

用于 20 kHz horn / probe 的理想化近场：

\[
P_a^0(r,z)=P_\mathrm{tip}
\exp\left(-\frac{z}{l_z}\right)
\exp\left(-\frac{r^2}{2l_r^2}\right)
\]

用途：

* 对应 Juretic 2015 的 20 kHz batch / continuous flow OH/TA 数据；
* 检查 residence time distribution 是否比单纯 energy density 更能解释 OH 形成；
* 表示低频强机械空化条件下的局部高声压区域。

注意：

* 这是 idealized near-field representation；
* 不把它包装成校准过的真实探头声场；
* 参数 P_\mathrm{tip}, l_z, l_r 进入 nuisance variable 或不确定性范围。

⸻

## 8. 单泡声化学仿真

### 8.1 单泡动力学方程

单泡动力学采用 Keller-Miksis，而不是最简单 Rayleigh-Plesset：

\[
\left(1-\frac{\dot R}{c}\right)R\ddot R
+
\frac{3}{2}
\left(1-\frac{\dot R}{3c}\right)\dot R^2
=
\frac{1}{\rho}
\left(1+\frac{\dot R}{c}\right)
\left[
p_B-p_\infty(t)-\frac{2\sigma}{R}
-\frac{4\mu \dot R}{R}
\right]
+
\frac{R}{\rho c}
\frac{d}{dt}
\left[
p_B-p_\infty(t)-\frac{2\sigma}{R}
-\frac{4\mu \dot R}{R}
\right]
\]

输出不只看 R(t)，而是输出声化学特征：

\[
q_\phi =
\left[
\frac{R_\mathrm{max}}{R_0},
T_\mathrm{max},
E_\mathrm{abs},
\Phi_\mathrm{OH},
\Phi_{\mathrm{H_2O_2}},
\Phi_\mathrm{SL},
\Phi_\mathrm{interface},
\Phi_\mathrm{red}
\right]
\]

其中：

* \Phi_\mathrm{OH}：OH 生成或逃逸 proxy；
* \Phi_{\mathrm{H_2O_2}}：H₂O₂ 生成 proxy；
* \Phi_\mathrm{SL}：SL proxy；
* \Phi_\mathrm{interface}：界面 ROS / luminol 相关 proxy；
* \Phi_\mathrm{red}：H·、HO₂、H₂、NOx 相关还原或净氧化消耗 proxy。

### 8.2 Low-fidelity chemistry

用于大规模相图，建议 10^5 级样本。

示例 OH proxy：

\[
\Phi_{\mathrm{OH}}^\mathrm{low}
=
\int_\mathrm{collapse}
A_R(t)
\exp\left(-\frac{E_a}{RT_g(t)}\right)
C_{\mathrm{H_2O}}(t)
\,dt
\]

示例 SL proxy：

\[
\Phi_{\mathrm{SL}}^\mathrm{low}
=
\int_\mathrm{collapse}
V_b(t)\epsilon_\lambda(T_g(t))\,dt
\]

low-fidelity chemistry 的任务：

* 给出全参数空间结构性相图；
* 定义状态先验；
* 支撑大规模 virtual prior worlds；
* 不是宣称给出所有化学产率的绝对真值。

### 8.3 High-fidelity chemistry

高保真化学不做 10^4-10^5 全域覆盖，降级为 10^3-10^4 个代表点。

重点覆盖：

* radical-producing 区；
* SL-active 区；
* over-hot consuming 区；
* 空化阈值附近；
* solver 容易失败的极端塌陷区。

建议反应网络至少覆盖：

\[
\mathrm{H_2O}, \mathrm{OH}, \mathrm{H}, \mathrm{O}, \mathrm{O_2},
\mathrm{HO_2}, \mathrm{H_2O_2}, \mathrm{N_2}, \mathrm{NO_x}
\]

reduced-chemistry sensitivity 的角色：

* 校正 low-fidelity proxy 的关键区域；
* 判断 OH/H₂O₂ 最优区和 over-hot consuming 区是否稳定；
* 量化化学机制不确定性；
* 记录 solver failure / unstable regimes，而不是静默丢弃。

推荐写法：

> Reduced-chemistry sensitivity is used to correct the low-fidelity sonochemical proxy in chemically sensitive regimes and to quantify mechanism-induced uncertainty.

### 8.4 Multi-fidelity residual correction

训练 residual correction：

\[
q_\mathrm{high}
=
q_\mathrm{low}
+
\Delta_\psi(q_\mathrm{low},R_0,P_a,f,\mathbf m)
\]

这样可以在计算量可控的情况下，把高保真信息推广到更大范围。

### 8.5 单泡 surrogate

单频正弦波下，不使用 DeepONet/FNO 作为主模型。

推荐：

* MLP；
* Fourier-feature MLP；
* mixture-of-experts；
* Gaussian-process residual correction。

输入：

\[
S_\phi:
(R_0,P_a^\mathrm{eff},f,T,\mu,\sigma,p_v,\chi_\mathrm{gas})
\rightarrow q_\phi
\]

训练目标使用 log-space：

\[
\mathcal L_\mathrm{SB}
=
\sum_j
\left\|
\log(\hat q_j+\epsilon)
-
\log(q_j^\ast+\epsilon)
\right\|_1
+\lambda_\mathrm{reg}\mathcal R
\]

⸻

## 9. 物理定义的气泡活性状态

这是 v2.0 最关键的修改。

状态 s 不再完全由神经网络自由学习，而由单泡相图和 q_\phi 给出物理软先验。

推荐 5 个状态：

| 状态 | 物理定义 | 主要贡献 |
|---|---|---|
| s0: low-activity / stable | R_\mathrm{max}/R_0、T_\mathrm{max}、E_\mathrm{abs} 低，或仅稳定振荡 | 背景气泡，不主导声化学 |
| s1: interfacial ROS | 表面积贡献大，\Phi_\mathrm{interface} 高，bulk escape 中等 | SCL、部分 OH |
| s2: radical-producing | T_\mathrm{max} 位于 OH/H₂O₂ 高产窗口，净氧化产率高 | OH、H₂O₂、KI |
| s3: SL-active | \Phi_\mathrm{SL} 高，强塌陷、高温、光辐射 proxy 高 | SL，部分 ROS |
| s4: over-hot consuming | T_\mathrm{max} 过高，\Phi_\mathrm{red} 或 NOx/消耗通道增强 | SL 可高，但 OH/H₂O₂ 净产率下降 |

Yasui 关于空气泡中 OH/H₂O₂ 存在最优温度、过高温度会因氮氧化过程消耗氧化剂的机制，正好用于支撑 s4。

### 9.1 物理状态先验

定义：

\[
\pi_s^\mathrm{phys}(q_\phi)
=
\mathrm{softmax}\left(h_s(q_\phi)\right)
\]

h_s(q_\phi) 由单泡特征构造。例如：

* s0：低 T_\mathrm{max}、低 E_\mathrm{abs}、低 \Phi_\mathrm{OH}、低 \Phi_\mathrm{SL}；
* s1：高界面面积 / \Phi_\mathrm{interface}，但不一定高 T_\mathrm{max}；
* s2：\Phi_\mathrm{OH} 和 \Phi_{\mathrm{H_2O_2}} 高，\Phi_\mathrm{red} 不高；
* s3：\Phi_\mathrm{SL} 高；
* s4：T_\mathrm{max} 过高，\Phi_\mathrm{red} 或 consumption proxy 高。

### 9.2 学习状态概率

网络只允许对物理先验做小幅修正：

\[
\pi_\theta(s|x,R_0,\xi,u)
\propto
\pi_s^\mathrm{phys}(q_\phi)
\exp(r_{\theta,s}(x,R_0,\xi,u))
\]

加入状态先验约束：

\[
\mathcal L_\mathrm{state}
=
D_\mathrm{KL}
\left(
\pi_\theta(s|\cdot)
\|
\pi^\mathrm{phys}(s|q_\phi)
\right)
\]

这样可以回应 latent identifiability 质疑：

* s 不是任意数学标签；
* s 由单泡物理相图定义；
* 网络只学习操作条件和反应器环境对状态概率的偏移；
* 消融中要比较 physics-defined states vs freely learned states。

⸻

## 10. LABP 闭合模型

### 10.1 Nuisance variables

为了避免 virtual reactor 自证循环，引入不可观测 nuisance variable：

\[
u=
\left[
\text{nuclei distribution},
\eta_\mathrm{ac},
\text{attenuation law},
\text{spatial kernel},
\text{fragmentation/survival rule},
\text{gas saturation},
\text{threshold perturbation}
\right]
\]

模型输出不再是单一确定预测，而是：

\[
p(Y_m,n,s|\xi)
=
\int
p(Y_m,n,s|\xi,u)p(u)\,du
\]

解释时必须写清楚：

> The inferred latent bubble population should not be interpreted as the uniquely recovered true bubble distribution. It is a physically constrained closure consistent with single-bubble chemo-dynamics, energy budget, cavitation threshold, shielding and multi-observable constraints.

中文：

> 推断出的潜在气泡群不能解释为唯一恢复的真实气泡分布。它是一个与单泡声化学动力学、能量预算、空化阈值、气泡屏蔽和多观测量约束一致的物理闭合层。

### 10.2 半径与空间分布

采用混合对数正态分布：

\[
n_\theta(x,R_0|\xi,u)
=
N_\theta(x|\xi,u)
\sum_{k=1}^{K}
w_{k,\theta}(x|\xi,u)
\operatorname{LogNormal}
\left(
R_0;\mu_{k,\theta}(x|\xi,u),\sigma_{k,\theta}(x|\xi,u)
\right)
\]

建议 K=3 或 4。

可解释为：

1. 微小 nuclei；
2. 接近共振半径的气泡；
3. 大半径不稳定气泡；
4. 局部聚集或强 shielding 区域气泡。

完整状态分布：

\[
n_\theta(x,R_0,s|\xi,u)
=
n_\theta(x,R_0|\xi,u)
\pi_\theta(s|x,R_0,\xi,u)
\]

### 10.3 物理约束

#### 非负性

\[
n_\theta(x,R_0,s)\ge 0
\]

用 softplus 或 exponential parameterization 保证。

#### 能量预算

\[
\int_\Omega
\int
n_\theta(x,R_0)
E_\mathrm{abs}(x,R_0)
\,dR_0dx
\le
\eta P_\mathrm{ac}
\]

\eta 作为 acoustic coupling efficiency，可进入 u 或不确定性范围。

#### 空化阈值

\[
\pi_\theta(s_2+s_3+s_4)
\approx 0
\quad
\text{if}
\quad
P_a^\mathrm{eff}<P_\mathrm{th}(R_0,f)
\]

P_\mathrm{th} 由单泡扫描得到，不从文献实验拟合。

#### Shielding / attenuation

\[
P_a^\mathrm{eff}(x)
=
P_a^0(x)
\exp
\left[
-\int_0^x\alpha_\mathrm{cav}(x')dx'
\right]
\]

\[
\alpha_\mathrm{cav}(x)
=
\int
n_\theta(x,R_0)
\sigma_\mathrm{abs}(R_0,f,P_a)
dR_0
\]

这个模块用于解释：

* 高功率下产率 plateau；
* 气泡云屏蔽；
* 活性区域空间收缩；
* 功率增加不一定带来净氧化能力线性增加。

#### 状态先验约束

\[
\mathcal L_\mathrm{state}
=
D_\mathrm{KL}(\pi_\theta\|\pi^\mathrm{phys})
\]

这是 v2.0 区别于任意 latent decomposition 的关键。

#### 空间平滑

\[
\mathcal L_\mathrm{smooth}
=
\int_\Omega
|\nabla_x N_\theta(x|\xi,u)|^2dx
\]

注意：

* standing-wave reactor 中可较强；
* horn near-field 中权重不能过大，否则会抹掉近场梯度；
* 可对不同反应器类型设置不同平滑先验。

⸻

## 11. 多任务 observable heads

统一形式：

\[
\hat Y_m
=
C_m
\int_\Omega
\int
n_\theta(x,R_0|\xi,u)
\sum_s
\pi_\theta(s|x,R_0,\xi,u)
Q_{m,s}(q_\phi)
\,dR_0dx
\]

其中：

\[
m\in
\{\mathrm{SL},\mathrm{OH/TA},\mathrm{H_2O_2},\mathrm{KI/I_3^-}\}
\]

原则：

* 每个 head 最多允许一个尺度因子 C_m；
* 少数权重必须有固定符号；
* 不把所有权重都自由拟合；
* one-point calibration 后预测其他点；
* 用敏感性分析证明主结论不依赖单一权重组合。

### 11.1 SL head

\[
Q_{\mathrm{SL},s}
\approx
\Phi_\mathrm{SL}
\cdot
\mathbb{1}_{s=s_3\ \mathrm{or}\ s=s_4}
\]

SL 主要来自 SL-active 和 over-hot consuming 状态。

注意：

* over-hot 状态可以有强 SL；
* 强 SL 不一定意味着 H₂O₂ 或 OH 净产率最大；
* 文献验证主打 normalized trend，不主张无标定绝对光强。

### 11.2 OH/TA head

\[
Q_{\mathrm{OH},s}
\approx
\Phi_{\mathrm{OH,escape}}
\cdot
\mathbb{1}_{s=s_1\ \mathrm{or}\ s=s_2}
\]

batch：

\[
\hat Y_{\mathrm{OH,batch}}
=
C_\mathrm{TA}
\int_0^\tau r_\mathrm{OH}(t)dt
\]

continuous flow：

\[
\hat Y_{\mathrm{OH,flow}}
=
C_\mathrm{TA}
\int r_\mathrm{OH}(t)E(t)dt
\]

其中 E(t) 是 residence time distribution。

Juretic 2015 的作用：

* 验证 batch > flow 的排序；
* 验证 continuous flow 中 residence time 比单纯 energy density 更关键；
* 检查 OH/TA head 是否需要 RTD 项。

### 11.3 H₂O₂ head

\[
Q_{\mathrm{H_2O_2},s}
\approx
\Phi_{\mathrm{H_2O_2,bubble}}
+
\beta\Phi_{\mathrm{OH,escape}}^2
-
\gamma\Phi_\mathrm{consume}
\]

其中：

* \beta,\gamma 不作为任意自由拟合参数；
* 给定先验范围；
* 做敏感性分析；
* s4 over-hot consuming 对 H₂O₂ 净产率应产生负向或饱和影响。

### 11.4 KI/I₃⁻ head

KI/I₃⁻ 是净氧化结果，不等于绝对 ROS 浓度。

\[
Q_{\mathrm{KI},s}
\approx
w_\mathrm{OH}\Phi_\mathrm{OH}
+
w_{\mathrm{H_2O_2}}\Phi_{\mathrm{H_2O_2}}
+
w_\mathrm{O}\Phi_\mathrm{O}
-
w_\mathrm{red}\Phi_\mathrm{red}
\]

约束：

\[
w_\mathrm{OH},w_{\mathrm{H_2O_2}},w_\mathrm{O},w_\mathrm{red}\ge0
\]

不要让所有 w_i 自由拟合。推荐：

* 固定一组 nominal weights；
* 给出 plausible range；
* 对 range 做 sensitivity；
* 报告 correlation structure 是否稳定。

### 11.5 SCL 的角色

SCL 不进入主训练目标。

它作为外部相关性检查：

\[
\mathrm{Corr}
[
\mathrm{SL},
\mathrm{SCL},
\mathrm{KI},
\mathrm{ROS},
\mathrm{H_2O_2}
]
\]

用途：

* 检查模型是否会错误地把所有 observable 压成一个活性标量；
* 检查 interfacial ROS state 是否有必要；
* 解释 SCL 与 KI/H₂O₂/ROS 不强线性相关的现象。

⸻

## 12. 仿真数据生成

### 12.1 Single-bubble map

输入范围：

| 参数 | 范围 |
|---|---|
| 频率 f | 20 kHz-2 MHz |
| 声压幅值 P_a | 0.05-0.8 MPa |
| 初始半径 R_0 | 0.1-30 μm |
| 温度 T | 293-313 K |
| 表面张力 \sigma | 水及轻微扰动 |
| 黏度 \mu | 水及轻微扰动 |
| 气体 | air，必要时 O₂/N₂/H₂O vapor |
| 饱和度 | 0.2-1.0 |

采样方式：

* Sobol；
* Latin hypercube；
* 在阈值区、radical-producing 区、SL-active 区加密采样。

输出：

* R_\mathrm{max}/R_0；
* T_\mathrm{max}；
* collapse severity；
* E_\mathrm{abs}；
* \Phi_\mathrm{OH}；
* \Phi_{\mathrm{H_2O_2}}；
* \Phi_\mathrm{SL}；
* \Phi_\mathrm{interface}；
* \Phi_\mathrm{red}；
* solver failure flag。

建议规模：

| 模块 | 规模 | 用途 |
|---|---:|---|
| Keller-Miksis + thermal/Arrhenius proxy | 10^5 级 | 大范围相图 |
| reduced air-chemistry sensitivity | 10^3-10^4 | 关键区域校正 |
| residual correction 推断 | 10^4-10^5 | 扩展高保真校正 |
| solver failure / unstable cases | 全部记录 | 标记不可行或极端区 |

### 12.2 Population-prior worlds

不要只有一个 virtual reactor generator。

构造一族 physically plausible worlds：

* nuclei distribution：lognormal / mixture lognormal / heavy-tailed；
* acoustic coupling efficiency：\eta_\mathrm{ac} 的先验范围；
* attenuation law：linear / saturating / thresholded；
* spatial kernel：uniform / standing-wave weighted / horn-localized；
* bubble survival / fragmentation probability；
* gas saturation；
* cavitation threshold perturbation；
* shielding strength。

每组 u 代表一个可解释的 prior world。

LABP 学的是：

> 在给定 \xi 和 u 或边缘化 u 后，快速近似这些 population-prior worlds 的宏观响应和 latent decomposition。

这应被表述为 reduced-order closure training，而不是真实气泡群反演。

### 12.3 Virtual reactor integration

三类反应器：

| 反应器 | 用途 |
|---|---|
| Uniform pressure | 单泡到气泡群的基本规律 |
| Standing-wave | 中高频 SL/H₂O₂、RSC 2025 频率/体积/功率趋势 |
| Horn near-field | Juretic 20 kHz batch / flow OH |

每个 reactor：

1. 采样空间点 x_i；
2. 计算 P_a^0(x_i)；
3. 根据 shielding 得到 P_a^\mathrm{eff}(x_i)；
4. 对 R_0 分布积分；
5. 用 S_\phi 得到 q_\phi；
6. 用 \pi^\mathrm{phys} 和 \pi_\theta 得到状态贡献；
7. 积分得到 Y_\mathrm{SL}, Y_\mathrm{OH}, Y_\mathrm{H_2O_2}, Y_\mathrm{KI}。

⸻

## 13. 训练路线

### Stage 1：训练单泡 surrogate

目标：

\[
(R_0,P_a^\mathrm{eff},f,\mathbf m)\rightarrow q_\phi
\]

损失：

\[
\mathcal L_\mathrm{SB}
=
\sum_j
\left\|
\log(\hat q_j+\epsilon)
-
\log(q_j^\ast+\epsilon)
\right\|_1
+
\lambda_\mathrm{fail}\mathcal L_\mathrm{failure}
\]

报告：

* log-MAE；
* log-RMSE；
* R²；
* threshold-region accuracy；
* solver-failure classification accuracy；
* OOD frequency / pressure performance。

### Stage 2：训练 reduced-chemistry residual correction

目标：

\[
\Delta_\psi(q_\mathrm{low},R_0,P_a,f)
\]

重点不是提高全域平均分数，而是：

* radical-producing 区校正；
* over-hot consuming 区校正；
* H₂O₂ optimum 是否移动；
* 化学机制不确定性区间。

### Stage 3：训练 LABP reduced-order closure

输入：

\[
(\xi,u)
\]

输出：

* n_\theta(x,R_0|\xi,u)；
* \pi_\theta(s|x,R_0,\xi,u)；
* Y_\mathrm{SL}, Y_\mathrm{OH}, Y_\mathrm{H_2O_2}, Y_\mathrm{KI}；
* state contribution decomposition。

损失：

\[
\mathcal L_\mathrm{LABP}
=
\mathcal L_\mathrm{virtual}
+
\lambda_E\mathcal L_\mathrm{energy}
+
\lambda_T\mathcal L_\mathrm{threshold}
+
\lambda_A\mathcal L_\mathrm{attenuation}
+
\lambda_S\mathcal L_\mathrm{smooth}
+
\lambda_\mathrm{state}\mathcal L_\mathrm{state}
\]

其中：

\[
\mathcal L_\mathrm{virtual}
=
\sum_m
\left\|
\log(\hat Y_m+\epsilon)
-
\log(Y_m^\ast+\epsilon)
\right\|_1
\]

Y_m^\ast 来自 simulated prior worlds，不是文献实验。

### Stage 4：边缘化 nuisance variables

最终预测：

\[
p(Y_m|\xi)
=
\int p(Y_m|\xi,u)p(u)du
\]

输出：

* mean prediction；
* uncertainty band；
* state contribution distribution；
* observable decomposition。

这比单条确定曲线更适合文献外部验证，因为文献常缺真实声压、耦合效率和 nuclei distribution。

⸻

## 14. 内部验证

### 14.1 Single-bubble validation

验证：

* S_\phi 是否复现 KM + chemistry solver；
* low-fidelity vs reduced-chemistry correction 差异；
* 关键状态边界是否稳定；
* solver failure 是否集中在合理的极端塌陷区。

指标：

* log-MAE；
* log-RMSE；
* R²；
* classification accuracy for state partition；
* uncertainty calibration。

### 14.2 Virtual prior-world validation

比较：

* full virtual simulator；
* LABP；
* fixed bubble distribution；
* no-states model；
* direct MLP；
* CatBoost / Π-groups baseline。

重点报告：

* normalized RMSE；
* trend sign accuracy；
* correlation matrix distance；
* latent state contribution stability；
* OOD prior-world performance。

### 14.3 Correlation structure validation

不仅比较每个 Y_m，还要比较：

\[
D_\mathrm{corr}
=
\left\|
\mathrm{Corr}_\mathrm{model}
-
\mathrm{Corr}_\mathrm{virtual}
\right\|_F
\]

这是证明“多状态 latent closure”必要性的关键指标。

⸻

## 15. 外部文献 model checking

原则：

* 文献实验不进入训练集；
* 文献只做外部 model checking；
* 不主张无标定绝对预测；
* 使用 one-point calibration、normalized trend、correlation matrix 和 uncertainty coverage。

推荐写法：

> Literature measurements are not used for model fitting. They are used as external model-checking cases to test whether the simulation-trained latent bubble population closure reproduces experimentally observed trends, correlation structures and physically plausible yield ranges.

### 15.1 One-point calibration

对于每篇文献和每个核心 observable，只允许一个尺度点：

\[
a_m
=
\frac{Y_{m,\mathrm{exp}}^{(1)}}
{\hat Y_{m,\mathrm{model}}^{(1)}}
\]

然后预测其他频率、功率、液位或停留时间条件。

### 15.2 Normalized trend

\[
Y^\mathrm{norm}
=
\frac{Y-\min(Y)}
{\max(Y)-\min(Y)}
\]

指标：

* Spearman correlation；
* trend sign accuracy；
* normalized RMSE；
* peak frequency band accuracy；
* uncertainty coverage；
* order-of-magnitude agreement。

### 15.3 RSC 2025 correlation matrix

对多指标数据比较：

\[
\mathrm{Corr}
[
\mathrm{SL},
\mathrm{SCL},
\mathrm{KI/I_3^-},
\mathrm{ROS},
\mathrm{H_2O_2}
]
\]

模型需要复现的结构不是“所有指标都高度相关”，而是：

* SL 与部分 ROS 指标可能较强相关；
* KI/I₃⁻ 更接近净氧化 outcome；
* SCL 与 KI/H₂O₂/ROS 不应被强行预测为完全线性相关；
* 中频区可能表现出更高声化学活性；
* 不同 dosimetry 反映不同反应位置和化学路径。

⸻

## 16. 三组外部验证集

### 验证集 A：Kanthale 2008，SL + H₂O₂

用途：

* 验证 213、355、647、1056 kHz 下 SL 和 H₂O₂ 的频率/功率趋势；
* 检查模型是否能解释 SL 与 H₂O₂ 不完全同源；
* 检查高功率下 shielding 或 plateau；
* 与已有 active bubble number 解释形成对话。

验证指标：

* normalized SL trend；
* normalized H₂O₂ trend；
* peak frequency band；
* SL-H₂O₂ divergence；
* one-point calibration 后的其他点预测。

### 验证集 B：RSC 2025，SL/SCL/KI/ROS/H₂O₂

用途：

* 验证多 observable 不等价；
* 验证 SCL 作为 interfacial / luminol-related observable 的相关性差异；
* 检查 KI/I₃⁻ 是否更像净氧化结果；
* 检查 22-2000 kHz、10-40 W、200-400 mL 条件下的相关性结构。

验证指标：

* correlation matrix distance；
* Spearman correlations；
* frequency-band activity ranking；
* SCL mismatch 是否被 no-state ablation 错误预测。

SCL 在这里的角色：

> external correlation check, not a primary quantitative prediction target.

### 验证集 C：Juretic 2015，20 kHz batch vs continuous flow OH/TA

用途：

* 验证 horn near-field model；
* 验证 OH/TA head；
* 验证 residence time distribution；
* 检查相同 energy density 下 batch 是否高于 flow；
* 检查 continuous flow 中 residence time 是否比 energy density 更关键。

验证指标：

* batch vs flow ordering；
* residence time trend；
* one-point calibration prediction；
* 去掉 RTD head 的消融对比。

### Zhu 2025 的角色

Zhu 2025 dimensionless / CatBoost 工作不作为主要外部验证集，而作为 baseline 对照。

可比较：

* direct MLP + dimensional inputs；
* direct MLP + dimensionless inputs；
* CatBoost + Π groups；
* fixed bubble distribution；
* LABP v2.0。

⸻

## 17. Baseline 与消融实验

这是稿件能否成立的关键。

| 对比 | 目的 |
|---|---|
| direct MLP | 证明 LABP 不只是更复杂的黑箱预测器 |
| CatBoost / Π-groups | 对照 2025 dimensionless ML 路线 |
| single-bubble representative R_0 | 证明单泡不能解释宏观多指标趋势 |
| fixed n(R_0) | 证明动态气泡群分布必要 |
| no latent states | 证明 state-resolved closure 必要 |
| no energy constraint | 检查高功率下是否无物理增长 |
| no shielding / attenuation | 检查 plateau 或趋势反转是否丢失 |
| no reduced-chemistry correction | 检查 OH/H₂O₂ 最优区是否偏移 |
| freely learned states | 证明 physics-defined state prior 提升可解释性和泛化 |
| single scalar activity head | 证明多个 observable 不能被一个 activity scalar 统一解释 |
| no RTD for flow OH | 证明 Juretic flow 数据需要 residence-time treatment |

最关键对比：

\[
\text{state-resolved LABP}
\quad \mathrm{vs} \quad
\text{no latent states}
\quad \mathrm{vs} \quad
\text{single scalar activity}
\]

如果 no-states model 也能解释 correlation matrix，则核心创新会变弱。

如果 state-resolved LABP 明显降低 D_\mathrm{corr}，并改善 SL/H₂O₂/OH/KI 的 trend divergence，论文说服力会显著增强。

⸻

## 18. 指标体系

### 18.1 仿真训练指标

* log-MAE；
* log-RMSE；
* R²；
* relative error；
* threshold-region accuracy；
* state classification agreement；
* uncertainty calibration；
* OOD prior-world performance。

log-MAE：

\[
\mathrm{logMAE}
=
\frac{1}{N}
\sum_i
\left|
\log(\hat y_i+\epsilon)
-
\log(y_i+\epsilon)
\right|
\]

### 18.2 外部文献指标

不主打 R²。

报告：

* Spearman correlation；
* trend sign accuracy；
* normalized RMSE；
* peak frequency band accuracy；
* correlation matrix distance；
* order-of-magnitude agreement；
* uncertainty interval coverage。

相关性矩阵距离：

\[
D_\mathrm{corr}
=
\left\|
\mathrm{Corr}_\mathrm{model}
-
\mathrm{Corr}_\mathrm{exp}
\right\|_F
\]

⸻

## 19. 主文图表设计

主文压缩为 7 张图。

### Figure 1：Framework

展示：

```text
acoustic field
-> single-bubble chemo-dynamics
-> physics-defined states
-> LABP closure
-> SL/OH/H2O2/KI heads
-> SCL/literature model checking
```

图中必须明确：

* 文献数据不参与训练；
* SCL 是外部相关性检查；
* LABP 是中间闭合层，不是直接 ML head。

### Figure 2：Single-bubble phase maps

横轴 R_0，纵轴 P_a，不同频率下画：

* T_\mathrm{max}；
* R_\mathrm{max}/R_0；
* OH proxy；
* H₂O₂ proxy；
* SL proxy。

作用：

* 证明模型有物理仿真基础；
* 支撑状态划分；
* 显示 OH/H₂O₂ 与 SL 的最优区不一定重合。

### Figure 3：Physics-defined state partition

展示：

* s0 low-activity / stable；
* s1 interfacial ROS；
* s2 radical-producing；
* s3 SL-active；
* s4 over-hot consuming。

重点显示：

* radical-producing 与 SL-active 可以部分重叠但不等价；
* over-hot 区可以 SL 高但净氧化剂低；
* 状态来自单泡相图，不是任意聚类。

### Figure 4：Latent population predictions

展示不同频率和功率下：

\[
n_\theta(R_0,s)
\]

建议画堆叠分布：

* low-activity；
* interfacial ROS；
* radical-producing；
* SL-active；
* over-hot consuming。

这是核心创新图。

### Figure 5：Observable decomposition

展示：

| Observable | 主要状态贡献 |
|---|---|
| SL | SL-active / over-hot |
| OH/TA | interfacial ROS / radical-producing |
| H₂O₂ | radical-producing，受 over-hot consuming 抑制 |
| KI/I₃⁻ | bulk net oxidants minus reducing channels |
| SCL | interfacial ROS，外部相关性检查 |

这张图用于解释多指标为什么不等价。

### Figure 6：Internal validation + ablation

比较：

* LABP；
* no-states；
* single scalar activity；
* fixed distribution；
* no-shielding；
* direct MLP；
* CatBoost / Π baseline。

重点展示：

* D_\mathrm{corr}；
* trend sign accuracy；
* high-power plateau；
* OOD prior-world performance。

### Figure 7：External literature checks

合并三类外部检查：

1. Kanthale normalized SL/H₂O₂ trends；
2. RSC 2025 correlation matrix；
3. Juretic batch / flow OH trend。

图注中明确：

* one-point calibration rule；
* literature data not used in training；
* uncertainty bands come from nuisance-variable marginalization。

⸻

## 20. 推荐论文结构

### Section 1 Introduction

写三层逻辑：

1. SL、SCL、OH、H₂O₂、KI/I₃⁻ 常被用作 sonochemical activity markers；
2. 这些指标并不等价，RSC 2025 等实验显示相关性结构复杂；
3. 直接 ML 或单一 active bubble number 难以解释这种不等价，因此提出 state-resolved LABP closure。

### Section 2 Single-bubble chemo-dynamics

写：

* Keller-Miksis；
* low-fidelity proxy；
* reduced-chemistry correction；
* q_\phi 输出；
* solver failure 记录；
* surrogate 训练。

### Section 3 Physics-defined latent activity states

这是 v2.0 新增重点。

写：

* s0-s4；
* 状态物理判据；
* \pi^\mathrm{phys}(s|q_\phi)；
* \mathcal L_\mathrm{state}；
* 为什么这能缓解 latent identifiability。

### Section 4 LABP closure

写：

* mixture-lognormal population；
* nuisance variable u；
* energy budget；
* cavitation threshold；
* shielding / attenuation；
* smoothness；
* uncertainty marginalization。

### Section 5 Observable heads

写：

* unified integral；
* SL；
* OH/TA；
* H₂O₂；
* KI/I₃⁻；
* SCL 作为外部 correlation check。

### Section 6 Training on simulated prior worlds

强调：

* training world 是一族 population-prior worlds；
* LABP 是 amortized reduced-order closure；
* 不是对真实气泡群的唯一反演。

### Section 7 Internal validation and ablation

重点证明：

* state-resolved LABP 必要；
* energy constraint 必要；
* shielding 必要；
* dynamic n(R_0) 必要；
* physics-defined states 优于 freely learned states；
* single scalar activity 无法解释 correlation mismatch。

### Section 8 External literature model checking

写：

* Kanthale；
* RSC 2025；
* Juretic；
* one-point calibration；
* normalized trend；
* correlation matrix；
* uncertainty coverage。

### Section 9 Mechanistic interpretation

重点讨论：

* 为什么最大 SL 不等于最大 H₂O₂；
* 为什么 SCL 与 KI/ROS/H₂O₂ 不强线性相关；
* 为什么 OH/TA 对 residence time 敏感；
* 为什么中频区可能更有净氧化活性；
* 为什么 over-hot bubbles 可贡献 SL 但降低净氧化剂产率。

### Section 10 Limitations

必须诚实写：

* 没有直接实验成像，不能声称恢复真实气泡群；
* 文献验证只支持趋势、相关性和量级合理性；
* 绝对预测需要声压、nuclei distribution、光学标定和化学标定；
* 当前版本主要针对水/空气/单频超声；
* SCL 定量预测仍受 luminol chemistry 和图像采集不确定性影响；
* reduced-chemistry sensitivity 只用于代表区域校正，不能覆盖全部参数空间。

### Section 11 Conclusions

强调：

* LABP 是多指标声化学的物理闭合模型；
* 单泡相图定义 latent states；
* 多个 dosimetry observable 来自不同状态子群；
* 文献 model checking 支持“多指标不等价”而非“单一活性标量”。

⸻

## 21. 文章贡献点

Contribution 1：

> We develop a multiscale simulation pipeline coupling idealized acoustic fields, single-bubble chemo-dynamics and simulated population-prior reactor worlds.

Contribution 2：

> We define physically grounded bubble activity states from single-bubble phase maps and use them as priors for a state-resolved latent active bubble population closure.

Contribution 3：

> We show that SL, OH, H₂O₂, KI/I₃⁻ and SCL-related correlations arise from different latent bubble subpopulations, explaining why sonochemical dosimetry metrics do not collapse onto a single activity scalar.

中文：

1. 建立了理想声场、单泡声化学动力学和气泡群 prior worlds 组成的多尺度仿真框架；
2. 用单泡相图定义物理活性状态，并把这些状态作为潜在活性气泡群闭合模型的先验；
3. 证明 SL、OH、H₂O₂、KI/I₃⁻ 和 SCL 相关性来自不同潜在气泡子群，从而解释声化学剂量指标为什么不能压缩为一个单一活性标量。

⸻

## 22. 审稿质疑与应对

### 质疑 1：没有自有实验，怎么证明模型有效？

应对：

本文不是特定反应器的绝对标定模型，而是 mechanistic reduced-order closure。文献实验只做外部 model checking，用于检查趋势、相关性结构和量级范围。

增强措施：

* 开源代码；
* 发布仿真数据；
* 严格 one-point calibration；
* 报告 uncertainty coverage；
* 不夸大绝对预测能力。

### 质疑 2：latent population 不可识别

应对：

* 状态 s 由单泡相图物理定义；
* \pi_\theta 受 \pi^\mathrm{phys} 和 KL 约束；
* 有能量预算、空化阈值、shielding、空间平滑；
* 多 observable 共同约束；
* 做 no-states、freely learned states 和 single scalar activity 消融。

### 质疑 3：virtual reactor 是自证循环

应对：

* 不使用单一 generator；
* 构造一族 population-prior worlds；
* 引入 nuisance variable u；
* 输出 uncertainty band；
* 明确 LABP 是 amortized reduced-order closure，不是真实气泡群唯一反演。

### 质疑 4：文献缺少真实声压，比较不公平

应对：

* 使用 one-point calibration；
* 使用 normalized trend；
* 使用 acoustic coupling efficiency uncertainty；
* 不主张无标定绝对预测；
* 用 uncertainty band 表达声压和 nuclei distribution 不确定性。

### 质疑 5：化学机制不确定

应对：

* low-fidelity proxy 用于大范围结构相图；
* reduced-chemistry sensitivity 用于关键区域校正；
* residual correction 量化机制诱导不确定性；
* 报告哪些结论对化学机制敏感，哪些结论稳健。

### 质疑 6：模型太复杂

应对：

* 每个模块都有对应消融；
* observable heads 限制自由参数；
* SCL 降级为 correlation check；
* 不使用 DeepONet/FNO 等会分散焦点的复杂 operator model；
* 证明复杂性服务于“多指标不等价”这个唯一主张。

⸻

## 23. 删除或降级内容

### 暂时删除 DeepONet/FNO

第一篇单频正弦波下，MLP / Fourier-feature MLP / mixture-of-experts 足够。

DeepONet/FNO 留到多频、脉冲波形或第二篇。

### 降级 small-cluster direct simulation

不做完整 small-cluster module。

可保留少量 two-bubble / few-bubble representative correction cases，但不作为主线。

第一篇多泡效应主要通过：

* attenuation；
* shielding；
* energy budget；
* population-prior uncertainty。

### 不做 COMSOL 级声场

保留理想化：

* uniform；
* standing-wave；
* horn near-field。

### 不主打绝对值预测

文献常缺：

* 真实局部声压；
* 声能耦合效率；
* nuclei distribution；
* 脱气状态；
* 温度场；
* 光学标定；
* 化学标定。

因此主打：

* normalized trend；
* one-point calibration；
* Spearman correlation；
* peak band prediction；
* correlation matrix distance；
* uncertainty coverage。

### 不把 SCL 当作主预测任务

SCL 只作为：

* RSC 2025 correlation matrix；
* interfacial ROS state 的外部合理性检查；
* 多指标不等价的证据。

⸻

## 24. 最小可行执行路线

按优先级执行：

1. 完成 Keller-Miksis + low-fidelity chemistry 单泡相图；
2. 选 10^3-10^4 代表点做 reduced-chemistry sensitivity correction；
3. 训练 single-bubble surrogate S_\phi；
4. 用单泡相图定义 s0-s4 physics-defined states；
5. 构造 population-prior worlds，而不是单一 virtual reactor；
6. 建立 mixture-lognormal LABP；
7. 加入 energy、threshold、shielding、state-prior、smoothness 约束；
8. 训练 LABP reduced-order closure；
9. 做 direct ML、CatBoost/Π、fixed distribution、no-states、single scalar activity 等消融；
10. 用 Kanthale、RSC 2025、Juretic 做外部 model checking；
11. 开源代码和仿真数据；
12. 论文主线始终围绕“多指标不等价来自不同潜在气泡子群”。

⸻

## 25. 最终主张

最终稿件应证明的不是：

> 我们能从频率和功率准确预测所有声化学产率。

而是：

> 不同声化学 dosimetry 指标确实对应不同潜在气泡子群，而不是同一个声化学活性标量的不同读数。

最关键的证据链：

1. 单泡相图显示 OH/H₂O₂、SL、界面 ROS 和 over-hot consuming 区不完全重合；
2. 物理定义的 s0-s4 状态能把这些单泡机制转成气泡群子群；
3. LABP 在 simulated prior worlds 中复现多 observable 趋势和相关性结构；
4. no-states / single scalar activity / fixed distribution 消融明显变差；
5. Kanthale、RSC 2025、Juretic 的外部检查支持趋势、相关性和量级合理性；
6. 文献数据未进入训练，因此不是文献拟合。

如果这条证据链成立，这篇稿件在 Ultrasonics Sonochemistry 的主张会更锋利、更可证伪，也更能避开 routine ML 或普通气泡动力学扫参的审稿风险。

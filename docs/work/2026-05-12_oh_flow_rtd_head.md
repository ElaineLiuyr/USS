# OH/TA Flow RTD Head

## 做了什么

- 新增 `src/observables/oh_flow_head.py`。
- 实现 continuous-flow OH/TA head：
  - `OHFlowRTDConfig`
  - `residence_time_from_flow_rate`
  - `rtd_density`
  - `effective_exposure_time`
  - `oh_ta_flow_rtd_head`
  - `evaluate_oh_flow_ordering`
- 新增验收脚本 `scripts/run_oh_flow_rtd_head_check.py`，用 Juretic 2015 Fig. 6 continuous-flow OH/TA 数据检查 RTD head。
- 更新 `src/observables/__init__.py`，导出正式 flow RTD head 接口。

## Head 形式

Reduced-order 形式为：

`Y_OH,flow = source_rate * int A(t) E(t) dt`

其中：

- `source_rate` 是 LABP 或 amplitude/source-rate proxy 给出的 OH/TA 生成率；
- `A(t)` 是 unit-rate 累积响应，默认线性累积；
- `E(t)` 是归一化 residence-time distribution；
- 文献缺少逐点 RTD 时，用 `reactor_volume / flow_rate` 作为 mean-residence proxy。

## 结果

输出：

- `results/observables/oh_flow_rtd_head/juretic_fig6_flow_head_points.csv`
- `results/observables/oh_flow_rtd_head/oh_flow_rtd_metrics.csv`
- `results/observables/oh_flow_rtd_head/same_amplitude_pair_ordering.csv`
- `results/observables/oh_flow_rtd_head/summary.md`
- `figures/draft/oh_flow_rtd_head_juretic_v1.png`
- `figures/draft/oh_flow_rtd_head_juretic_v1.pdf`

Juretic Fig. 6 关键指标：

- Rows: 16。
- Spearman(RTD head, OH): 0.960。
- Spearman(no-RTD head, OH): 0.218。
- Same-amplitude pair count: 24。
- RTD same-amplitude strict accuracy: 1.000。
- No-RTD same-amplitude strict accuracy: 0.000。
- No-RTD tie-aware score: 0.500。

## 验证

- `py_compile` 通过：
  - `src/observables/oh_flow_head.py`
  - `scripts/run_oh_flow_rtd_head_check.py`
- `OHFlowRTDConfig().validate()` 和 observable export 检查通过。
- 60 s mean residence 下的 linear exponential-RTD effective exposure 为 59.995 s，数值积分与均值一致。

## 边界

- 这是正式的 reduced-order/proxy RTD head，不是 Juretic 反应器的校准 RTD 反演。
- Juretic Fig. 6 没有给出逐点 residence-time distribution，因此当前外部检查只能使用 flow-rate-derived mean residence proxy。
- 绝对 OH/TA 量纲仍应通过文献 one-point calibration 或自有实验标定处理。

# 2026-05-11 Keller-Miksis Sanity Check

## 执行范围

本次继续使用 conda 环境 `SNN` 执行。

完成内容：

* 检查 `SNN` 环境核心包；
* 实现基础热力学模块；
* 实现 Keller-Miksis 单泡求解器；
* 实现 solver failure 标记；
* 实现小规模 sanity check 脚本；
* 运行三组典型参数并生成结果；
* 更新 `list.md`、`log_work.md` 和 `results/run_registry.csv`。

## 环境检查结果

`SNN` 环境可用，核心包已存在：

* Python executable: `/home/worker1/.conda/envs/SNN/bin/python`
* `numpy`: 1.26.4
* `scipy`: 1.12.0
* `matplotlib`: 3.10.6
* `pyyaml`: 可导入

因此本次没有安装新包。

## 新增或修改文件

新增：

* `src/__init__.py`
* `src/single_bubble/__init__.py`
* `src/single_bubble/thermo.py`
* `src/single_bubble/km_solver.py`
* `scripts/run_km_sanity_check.py`
* `results/single_bubble/sanity_check_summary.csv`
* `results/single_bubble/sanity_check.md`
* `figures/draft/km_sanity_radius_traces.png`
* `.gitignore`

修改：

* `environment.yml`
* `list.md`
* `log_work.md`
* `results/run_registry.csv`

## Sanity check 结果

输出位置：

* `results/single_bubble/sanity_check_summary.csv`
* `results/single_bubble/sanity_check.md`
* `figures/draft/km_sanity_radius_traces.png`

摘要：

| case | R0 | Pa | f | failure | Rmax/R0 | Rmin/R0 | Tmax K |
|---|---:|---:|---:|---:|---:|---:|---:|
| case_1 | 2 μm | 80 kPa | 355 kHz | False | 1.234 | 0.882 | 341 |
| case_2 | 4 μm | 150 kPa | 355 kHz | False | 2.677 | 0.168 | 2489 |
| case_3 | 8 μm | 250 kPa | 200 kHz | False | 4.578 | 0.343 | 1057 |

结论：

* 基础求解器可以输出有限的 `R(t)`、`Rdot(t)` 和 summary features；
* 三组 sanity 样本均无 `failure_flag`；
* 当前模型是低保真基线，使用多方气体近似，还不是最终高保真热/质传递模型。

## 已完成的 ToDoList 项

本次完成：

* 实现 Keller-Miksis ODE；
* 实现基础热力学和气体状态模块；
* 实现 solver failure 标记；
* 完成小规模 sanity check。

## 下一步建议

优先做：

1. 建立单泡参数采样器 `scripts/generate_single_bubble_grid.*`；
2. 实现 low-fidelity OH/H₂O₂/SL/interface/reducing proxies；
3. 生成一个小规模 low-fidelity map，再扩展到 10^5 级数据。


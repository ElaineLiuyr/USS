# 2026-05-11 初始执行细节

## 执行范围

本次执行只处理不依赖外部原始数据的基础工作：

* 创建项目目录结构；
* 建立 Python 环境文件；
* 建立基础实验配置；
* 建立运行日志规范和 run registry；
* 建立外部文献验证协议；
* 更新 `list.md` 中已完成的初始化任务。

## 已创建的目录

核心目录：

* `src/`
* `configs/`
* `data/`
* `scripts/`
* `notebooks/`
* `results/`
* `figures/`
* `docs/`
* `runs/`
* `models/`

主要子目录：

* `src/single_bubble/`
* `src/chemistry/`
* `src/models/`
* `src/acoustics/`
* `src/constraints/`
* `src/population/`
* `src/observables/`
* `src/validation/`
* `src/metrics/`
* `src/inference/`
* `data/literature/`
* `data/single_bubble/splits/`
* `data/virtual_worlds/`
* `figures/draft/`
* `docs/work/`
* `docs/protocols/`
* `docs/references/`

## 已创建的文件

* `environment.yml`
* `configs/base.yaml`
* `configs/single_bubble_low_fidelity.yaml`
* `configs/labp.yaml`
* `results/run_registry.csv`
* `docs/run_logging.md`
* `docs/literature_validation_protocol.md`
* `log_work.md`

## 当前完成项

已完成 `list.md` 中这些任务：

* 建立项目目录结构；
* 固定 Python/Julia/MATLAB 环境；
* 建立实验配置系统；
* 建立随机种子和运行日志规范；
* 锁定三组外部验证集；
* 制定文献数据不参与训练规则。

## 未执行项

本次没有执行：

* 文献数据提取；
* DOI/页码/图表编号核验；
* Keller-Miksis solver 实现；
* low-fidelity chemistry 实现；
* reduced-chemistry sensitivity 方案细化；
* 任何模型训练。

原因：这些任务需要进一步核验文献原文或开始代码实现，不能和初始化任务混在一起。

## 下一步建议

下一步优先做两件事：

1. 提取并核验 Kanthale、RSC 2025、Juretic 三组文献数据；
2. 开始实现 `src/single_bubble/km_solver.*` 和对应 sanity check。

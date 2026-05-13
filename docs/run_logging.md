# 运行日志规范

## 目标

保证每次仿真、训练、消融和外部验证都能追溯到配置、输入数据、代码版本、输出文件和结论。

## 最小记录字段

每次运行都必须在 `results/run_registry.csv` 中记录：

* `run_id`：唯一运行编号；
* `date`：运行日期；
* `status`：`planned`, `running`, `completed`, `failed`；
* `stage`：所属阶段，例如 `single_bubble`, `surrogate`, `labp`, `ablation`, `literature_validation`；
* `config`：使用的配置文件；
* `outputs`：主要输出文件或目录；
* `notes`：一句话结果。

## 推荐 run_id 命名

```text
<stage>_<YYYYMMDD>_<short_name>
```

示例：

```text
single_bubble_20260512_sanity
labp_20260520_v1
ablation_20260525_no_states
```

## 日志分层

* `log_work.md`：只记录做了什么和结果；
* `docs/work/*.md`：记录执行细节、判断和下一步；
* `results/run_registry.csv`：记录可追溯运行元数据；
* `results/<stage>/`：保存数值结果、图和指标。

## 规则

* 文献数据验证运行不能写入训练数据目录；
* 文献数据不允许被 LABP 或 surrogate 训练脚本读取；
* 每个正式图表必须能追溯到一个或多个 `run_id`；
* 失败运行也要记录，尤其是 solver failure 和 reduced-chemistry stiff regimes。

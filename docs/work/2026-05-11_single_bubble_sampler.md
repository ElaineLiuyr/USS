# 2026-05-11 Single-Bubble Sampler

## 执行范围

本次继续使用 conda 环境 `SNN` 执行。

完成内容：

* 新增单泡参数采样模块；
* 新增采样脚本；
* 用配置文件读取频率、声压、半径、温度和流体属性范围；
* 生成 256 条 Latin-hypercube preview 样本；
* 更新 `list.md`、`log_work.md` 和 `results/run_registry.csv`。

## 新增文件

* `src/single_bubble/sampling.py`
* `scripts/generate_single_bubble_grid.py`
* `data/single_bubble/sampling_preview.csv`

## 参数范围检查

生成的 preview 覆盖：

* frequency: 20 kHz-2 MHz；
* pressure amplitude: 0.05-0.8 MPa；
* R0: 0.1-30 μm；
* temperature: 293-313 K；
* viscosity: nominal ±20%；
* surface tension: nominal ±5%；
* gas saturation: 0.2-1.0。

实际 preview 摘要：

* frequency min/max: about 20.0 kHz / 1.97 MHz；
* pressure min/max: about 52.8 kPa / 797 kPa；
* R0 min/max: about 0.102 μm / 29.7 μm。

## 参数修正

初版脚本使用 `--n` 作为样本数参数，但 `conda run` 会把它误识别为 conda 自身参数。

已改为：

```bash
--samples
```

最终运行命令：

```bash
PYTHONDONTWRITEBYTECODE=1 conda run -n SNN python scripts/generate_single_bubble_grid.py --samples 256 --output data/single_bubble/sampling_preview.csv
```

## 已完成的 ToDoList 项

* 建立单泡参数采样器。

## 下一步建议

下一步可以开始实现 low-fidelity chemistry proxies：

* OH thermal/Arrhenius proxy；
* H₂O₂ proxy；
* SL proxy；
* interfacial ROS proxy；
* reducing / consumption proxy。


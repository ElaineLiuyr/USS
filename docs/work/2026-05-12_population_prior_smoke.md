# Population-Prior Smoke Test

## 目的

启动 LABP 下一阶段：先实现最小 `population-prior worlds` 生成器和 end-to-end smoke pipeline，跑通：

```text
reactor condition -> idealized acoustic field -> population prior -> S_phi -> pi_phys -> observable heads
```

## 新增文件

| 文件 | 内容 |
|---|---|
| `configs/population_prior_smoke.yaml` | smoke test 配置 |
| `src/acoustics/fields.py` | uniform / standing-wave / horn near-field 和 mean-field attenuation |
| `src/population/priors.py` | nuisance variable、nuclei mixture、survival / fragmentation prior |
| `src/inference/surrogate_predict.py` | 加载 `S_phi` checkpoint 和 failure-risk model 进行推理 |
| `src/observables/heads.py` | SL / OH / H2O2 / KI smoke observable heads |
| `scripts/run_population_prior_smoke.py` | end-to-end smoke runner |
| `docs/population_priors.md` | population prior 设计说明 |
| `results/virtual_worlds/population_prior_smoke_v0/prior_coverage.md` | 覆盖质量摘要 |

## 运行命令

```bash
conda run -n SNN python scripts/run_population_prior_smoke.py \
  --config configs/population_prior_smoke.yaml
```

## 输出

| 文件 | 内容 |
|---|---|
| `data/virtual_worlds/population_prior_smoke_v0/macro_observables.csv` | 108 个 virtual worlds 的宏观 observable |
| `data/virtual_worlds/population_prior_smoke_v0/latent_state_decomposition.csv` | 每个 world 的 `s0-s4` 分解 |
| `results/virtual_worlds/population_prior_smoke_v0/summary.csv` | 按 reactor 汇总 |
| `figures/draft/population_prior_smoke_v0.png` | 四个 observable 的频率趋势 smoke 图 |

## 结果

生成规模：

| 项目 | 数量 |
|---|---:|
| reactor types | 3 |
| frequencies | 4 |
| pressures | 3 |
| nuisance worlds per condition | 3 |
| total worlds | 108 |
| latent state rows | 540 |

状态积分占比：

| state | fraction |
|---|---:|
| `s0_low_activity` | 0.6013 |
| `s2_radical_producing` | 0.1433 |
| `s1_interfacial_ros` | 0.1331 |
| `s3_sl_active` | 0.1211 |
| `s4_over_hot_consuming` | 0.0011 |

动态范围：

| observable | log10 min | log10 median | log10 max |
|---|---:|---:|---:|
| `Y_SL` | -73.77 | -26.11 | -21.55 |
| `Y_OH` | -27.10 | -16.18 | -12.75 |
| `Y_H2O2` | -300.00 | -14.81 | -11.25 |
| `Y_KI` | -300.00 | -16.73 | -12.28 |

## 结论

smoke test 通过。当前代码已经能从理想声场和 population prior 生成 virtual-world 宏观观测量和 latent state decomposition。下一步应实现 LABP closure smoke test：用这些 virtual worlds 训练一个小型 amortized model，预测 `Y_m` 和状态分解。

# Surrogate v1 Failure Classifier

## 目的

补齐 `S_phi` 冻结前的 failure-risk 模块，使后续 LABP 接入时能够知道哪些输入条件可能导致 low-fidelity Keller-Miksis 求解失败。

## 新增和修改文件

| 文件 | 内容 |
|---|---|
| `scripts/prepare_single_bubble_surrogate_data.py` | 额外生成 `failure_<split>.npz` 和 failure metadata |
| `src/models/single_bubble_surrogate.py` | 新增 `BinaryMLPClassifier` |
| `scripts/train_single_bubble_failure_classifier.py` | PyTorch MLP failure classifier |
| `scripts/train_single_bubble_failure_risk_sklearn.py` | sklearn HGB failure-risk ranking baseline |
| `results/surrogate/failure_classifier_eval.md` | failure classifier 评估结论 |

## 数据

failure classifier 使用与 surrogate 相同的 10 个输入特征和标准化参数。与 regression surrogate 不同，它保留全部行，包括 solver failure 行。

| split | rows | positive failures |
|---|---:|---:|
| train | 67900 | 121 |
| val | 14550 | 19 |
| test | 14550 | 26 |
| ood_frequency | 1500 | 2 |
| ood_radius | 1500 | 2 |

正例比例只有约 `0.17%`，因此该任务本质上是稀有事件风险排序，而不是稳定的硬二分类。

## 运行命令

重新生成 split：

```bash
conda run -n SNN python scripts/prepare_single_bubble_surrogate_data.py \
  --config configs/single_bubble_surrogate_v1.yaml
```

PyTorch MLP classifier：

```bash
conda run -n SNN python scripts/train_single_bubble_failure_classifier.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --run-name surrogate_v1_failure_classifier \
  --epochs 100
```

HGB failure-risk classifier：

```bash
conda run -n SNN python scripts/train_single_bubble_failure_risk_sklearn.py \
  --config configs/single_bubble_surrogate_v1.yaml \
  --run-name surrogate_v1_failure_risk_hgb \
  --max-iter 300
```

## 结果

HGB 是当前推荐的 failure-risk 模型：

| split | ROC-AUC | AP | threshold recall | threshold precision |
|---|---:|---:|---:|---:|
| val | 0.8003 | 0.0068 | 0.5263 | 0.0086 |
| test | 0.7977 | 0.0063 | 0.2308 | 0.0053 |
| ood_frequency | 0.9892 | 0.1303 | 0.5000 | 0.0455 |
| ood_radius | 0.8194 | 0.0094 | 0.5000 | 0.0159 |

Test top-risk recall：

| top fraction | top k | hits | total failures | recall |
|---|---:|---:|---:|---:|
| 0.02 | 291 | 3 | 26 | 0.1154 |
| 0.05 | 728 | 5 | 26 | 0.1923 |
| 0.10 | 1455 | 8 | 26 | 0.3077 |

## 解释

这个 classifier 不能作为强硬 gate。原因：

* failure 只有 170/100000；
* 很多 failure 是数值积分在极端区域的偶发异常，不一定是输入条件可唯一决定的物理状态；
* validation threshold 在 test 上 precision 很低。

更合理的用法是把输出解释为：

```text
failure-risk ranking score
```

用于提示：

* 哪些 LABP 查询点需要更保守 solver；
* 哪些区域应进入 uncertainty band；
* 哪些高风险点可触发 fallback simulator 或重新采样。

## 当前产物

推荐 checkpoint：

```text
models/single_bubble_surrogate/surrogate_v1_failure_risk_hgb.joblib
```

保留但不推荐作为主模型：

```text
models/single_bubble_surrogate/surrogate_v1_failure_classifier.pt
```

下一步可以进入 population-prior worlds / LABP closure 阶段。

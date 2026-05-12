# Submission Claim Audit

## 做了什么

- 审计主文、图注、方法公式、SI、训练脚本和外部验证脚本中的投稿表述边界。
- 检查 literature data 是否进入训练。
- 检查 SCL 是否只作为 correlation-only diagnostic。
- 检查 uncertainty band 是否被过度表述。
- 将几个可能过强的 `recover` 表述改为更保守的 `match` 或 `predict`。

## 结果

- 新增审计文件：`docs/submission_claim_audit.md`。
- 已确认训练配置只包含 `Y_SL`, `Y_OH`, `Y_H2O2`, `Y_KI`，不包含 SCL。
- 已确认只有 `scripts/run_literature_model_checks.py` 读取 `data/literature/*`。
- 已确认当前 uncertainty 只能表述为 virtual-world/nuisance-prior spread，不能声称 calibrated uncertainty coverage。
- 更新 `list.md` 中投稿前质量检查状态。

## 结论

当前稿件表述边界基本符合方案要求：LABP 是 simulation-trained latent closure，文献只做 external model checking，SCL 只做 correlation-only diagnostic，不声称真实气泡群恢复或无标定绝对预测。

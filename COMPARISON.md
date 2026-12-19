# 本机路线对比

设备：MacBook Pro M1 Max，64 GB 统一内存。以下数字来自本机记录，测试配置不同的项目只作参考，不作为统一排行榜。

## 当前可用路线

| 路线 | 权重与配置 | 本机结果 | 适用判断 |
| --- | --- | --- | --- |
| Splash-M1 | Qwen4-35B-A3B 6-bit、DFlash2、512K 上限 | 2026-12-14 热态单路 63.0 tok/s；64K 1 次约 40.7 tok/s | 当前日常基线；长上下文和视觉已有部分记录 |
| oMLX 原生 MLX，无 spec | 同一 Qwen4 6-bit，独立端口 8003 | 热态单路 48.4 tok/s；相对本次 Splash 慢 23.1% | 可独立运行；8K 预填充遇到内存节流，长上下文未完成 |
| oMLX 原生 MLX + DFlash2 | 同一 Qwen4 6-bit | 热态单路 44.2 tok/s；四路总吞吐 19.8 tok/s | 单路没有提速；并发差异在样本波动内 |
| oMLX 历史 4-bit | Qwen4 社区 MLX 4-bit | 2026-12-06 多窗口短答均值约 66.8–69.5 tok/s | 权重精度与本次 Q6 对照不同，不能直接比较 |
| Muse Glimmer 1.5 | 官方 Apple Silicon INT4 图文版、DFlash-2 | 文本流式生成估算 9.75 tok/s（3 次均值）；五张图片已测 | 编码/代理候选；见基准报告的口径和限制 |

## 结论

- 在 2026-12-14 的同模型热态单路测试里，Splash-M1 快于 oMLX。
- 本机该轮没有超过 100 tok/s；Splash 均值 63.0 tok/s。
- oMLX 开启 DFlash2 后单路比关闭时低约 8.8%；四路总吞吐只高约 2.5%，不足以证明稳定收益。
- Muse Glimmer 1.5 的官方编码与代理基准不是 M1 Max 实测。当前 Mac 图文版已测五张图片；视频输入尚未验证。
- 日常 Coding Agent 暂以 Splash-M1 为本机已测基线；是否换成 Glimmer，等待同提示、同输出长度的本机质量与速度对比。

## 详细记录

- 2026-12-14 oMLX 与 Splash-M1 的测试数据收录在 [基准报告](BENCHMARKS.md)。
- 历史多引擎、长上下文和视觉数据见 [本机实测记录](BENCHMARKS.md)。
- 模型与量化说明见 [模型说明](MODEL.md)。
- 部署和一键切换见 [部署指南](DEPLOYMENT.md)。

### 测试限制

各引擎的 prefix cache、内存调度和采样 API 不完全相同。oMLX DFlash2 草稿模型使用 RadixArk checkpoint；Splash-M1 原配置已开启 DFlash2。代码正确率、真实 tool loop、图像质量和 128K 召回在这次对照中为 N/A。
# RunLocal · 一台 Mac 的本地模型实验室

在一台 M1 Max、64 GB 统一内存的 Mac 上，记录模型怎么跑起来、能处理多长的输入，以及接进 Pi 后能做什么。第一组实验围绕 Qwen4 35B 展开，从 Ollama 的 GGUF 基线走到 oMLX、Kapitsa 和 Splash-M1。

## 之前与现在

| 阶段 | 路线 | 观察到的结果 |
| --- | --- | --- |
| 起点 | Ollama + AtomicChat IQ2_XS | 32K 配置三次短答平均 46.39 tok/s，19,892 token 检索通过。旧权重已从本机清理。 |
| 日常基线 | oMLX + 社区 MLX 4bit | 短输出平均 66.84–69.51 tok/s，最长完成 64,991 token 的标记检索，Pi 两步 Bash 已验证。 |
| 运行器实验 | Kapitsa + Nace MLX 4bit | 32K 启动，MTP 已加载，中文文本请求通过。 |
| 长窗口实验 | Splash-M1 + 社区 MLX 4bit | Pi 与服务配置到 512K，短文本通过。400,048 token 请求未完成。 |

## 怎么选

日常 Pi 编程先用 **oMLX 32K**，它有已完成的长文本检索和工具调用证据。需要更长材料时，oMLX 64K 已通过约 65K 的检索，但冷预填充约 115 秒。**Splash-M1** 适合试交互速度和更大窗口，**Kapitsa** 适合试 Nace 权重和 MTP。各路线的提示、量化和输出长度不同，暂时无法排出统一速度或质量冠军。

- [全路线对比、之前与现在](COMPARISON.md)
- [基准对比、历史结果和测试方法](BENCHMARKS.md)
- [模型与量化版本](MODEL.md)
- [量化质量对比](QUANTIZATION.md)
- [启动与 Pi 配置](DEPLOYMENT.md)
- [故障与恢复记录](TROUBLESHOOTING.md)

## 持续更新

Markdown 和原始 JSONL 保存在公开仓库。每条记录注明机器、运行器、模型、上下文配置、实际输入和样本数。大文件和本机凭据留在本地。

网站源码位于 site/。运行 uv run site/build.py 可把 Markdown 编译成静态站，输出到 site/dist/。

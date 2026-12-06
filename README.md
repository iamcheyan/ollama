# RunLocal · 一台 Mac 的本地模型实验室

在一台 M1 Max、64 GB 统一内存的 Mac 上，记录模型怎么跑起来、能处理多长的输入，以及接进 Pi 后能做什么。第一组实验围绕 Qwen4 35B 展开，从 Ollama 的 GGUF 基线走到 oMLX、Kapitsa 和 Splash-M1。

## 之前与现在

| 阶段 | 路线 | 观察到的结果 |
| --- | --- | --- |
| 起点 | Ollama + AtomicChat IQ2_XS | 32K 配置三次短答平均 46.39 tok/s，19,892 token 检索通过。旧权重已从本机清理。 |
| 日常基线 | oMLX + 社区 MLX 4bit | 短输出平均 66.84–69.51 tok/s，最长完成 64,991 token 的标记检索，Pi 两步 Bash 已验证。 |
| 运行器实验 | Kapitsa + Nace MLX 4bit | 32K 启动，MTP 已加载，中文文本请求通过。 |
| 质量优先实验 | Splash-M1 + Unsloth UD-Q4_K_XL | 当前 Pi 选用 32K，图片和收据 OCR 通过。 |
| 6-bit 试用 | Splash-M1 1.7.7-m1 + 社区 MLX 6bit + DFlash2 | 首轮三次短答平均 53.53 tok/s；Pi/服务窗口配置为 512K；五张视觉样本返回结果，memory pressure 为 warning。 |

## 怎么选

Pi 的 Splash-M1 入口当前指向 **Qwen4-35B-A3B MLX 6-bit，512K 窗口上限**，用于试用。首轮同口径短答平均 53.53 tok/s，低于 4-bit 基线的 61.35 tok/s；内存压力为 warning，尚无盲评证据证明质量提升。512K 是配置值，约 400K 输入测试未完成。oMLX 32K 是历史长文本与工具调用基线。

## 常驻服务

Q6 已由 macOS `launchd` 作为用户级服务管理：登录后自动启动，进程异常退出时自动拉起。服务绑定 `127.0.0.1:8002`，运行 Splash-M1 1.7.7-m1、Qwen4 Q6 和 DFlash2。安装脚本、重启/停止命令与日志位置见 [Splash-M1 常驻服务部署](DEPLOYMENT.md)。

- [全路线对比、之前与现在](COMPARISON.md)
- [基准对比、历史结果和测试方法](BENCHMARKS.md)
- [模型与量化版本](MODEL.md)
- [量化质量对比](QUANTIZATION.md)
- [6-bit 升级与 A/B 测试计划](SIX_BIT_PLAN.md)
- [Splash-M1 常驻服务与 Pi 配置](DEPLOYMENT.md)
- [故障与恢复记录](TROUBLESHOOTING.md)
- [视觉能力测试报告](vision-benchmark/vision-report.md)

## 持续更新

Markdown 和原始 JSONL 保存在公开仓库。每条记录注明机器、运行器、模型、上下文配置、实际输入和样本数。大文件和本机凭据留在本地。

网站源码位于 site/。运行 uv run site/build.py 可把 Markdown 编译成静态站，输出到 site/dist/。

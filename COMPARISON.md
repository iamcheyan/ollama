# RunLocal 全路线对比

这页记录同一台 Apple M1 Max、64 GB 统一内存 Mac 上的本地模型实验。目标是把之前怎么跑和现在怎么跑放在一起，方便选择 Pi Coding Agent 的路线。

## 当前结论

| 目标 | 当前选择 | 已知依据 |
| --- | --- | --- |
| 日常 Pi 编程 | oMLX + Qwen4 MLX 4bit，32K | 已完成 16K/32K/64K 日志检索，Pi 单次和连续两次 Bash 冒烟通过 |
| 交互速度实验 | Splash-M1 + Qwen4 MLX 4bit | 本机短请求一次约 75.8 tok/s，512K 配置已启动；400K 长测未完成 |
| Nace 权重实验 | Kapitsa + Nace Qwen4 MLX 4bit | 32K 加载、MTP 和中文请求通过，尚无同口径速度样本 |
| 历史兼容基线 | Ollama + AtomicChat IQ2_XS GGUF | 32K 三次短回答均值 46.39 tok/s，19,892 token 检索通过 |

## 指标对比

| 路线 | 模型 | 上下文 | 短输出 | 长上下文 | 工具与图像 |
| --- | --- | ---: | ---: | --- | --- |
| Ollama（历史） | AtomicChat AD-IQ2_XS GGUF | 16K/32K/64K | 46.39 tok/s，32K 三次平均 | 19,892 token 检索成功；32K prefill 52.48s | Pi Bash 通过；图像未验证 |
| oMLX 0.8.5 | mlx-community/Qwen4-35B-A3B-4bit | 16K/32K/64K | 各窗口三次平均 66.84–69.51 tok/s | 15,835 token 25.51s；32,255 token 55.86s；64,991 token 114.73s，均精确检索 | Pi 单次和连续两次 Bash 通过；图像未验证 |
| Kapitsa 0.2.43 | nace-ai/Qwen4-35B-A3B-MLX-4bit | 32K | 无同口径速度样本 | 加载 21.64GB 权重，MTP 已加载；中文请求通过 | 中文请求通过；复杂工具链和图像未验证 |
| Splash-M1 1.7.6-m1 | mlx-community/Qwen4-35B-A3B-4bit + DFlash2 | 512K 已配置 | 75.8 tok/s，一次短请求，输出 4 tokens | 400,048 token 请求未完成，温度从 nominal 变为 fair，服务随后退出 | Pi 接入和中文请求通过；复杂工具链和图像未验证 |

数字的测试提示、输出上限、缓存和量化格式不同，不能直接当作统一排行榜。oMLX 的长检索证据最完整，Splash-M1 的速度数字只是一条短请求冒烟结果。Kapitsa 的结果证明引擎和权重兼容，仍需要统一脚本测速度。

## 之前与现在

早期路线是 Ollama 加低比特 GGUF，优点是安装简单，短答速度约 46 tok/s。现在增加了原生 MLX、oMLX、Kapitsa 和 Splash-M1，可以分别观察速度、长上下文、MTP、缓存和 Pi 工具调用。旧版结果继续保留在 [BENCHMARKS.md](BENCHMARKS.md)，新路线的限制也逐项记录。

## 512K 的边界

Splash-M1 能以 524288 token 上限启动，服务状态确认配置生效。400K 输入测试没有拿到完整答案，也没有完整 prefill 或回忆正确率，测试期间温度变为 fair，随后 8002 端口曾拒绝连接。这个结果应记录为长测边界，不能当作 512K 已稳定通过。

## 量化质量也要单独比较

速度路线对比不能替代权重质量对比。当前 Splash-M1 使用 `mlx-community/Qwen4-35B-A3B-4bit`，图片识别已通过 Pi 端到端验证。Unsloth 的公开评测显示，混合精度 MLX 4bit 和 Dynamic GGUF 在 KLD、Top-1 一致率和困惑度上优于标准 MLX 4bit，但这些是外部质量数据，尚未在本机用同一组编码、OCR、工具调用任务复测。

下一轮优先比较 `UD-Q4_K_M GGUF` 与当前 MLX 版本，再决定日常路线。完整数据见 [Qwen4 量化版本对比](QUANTIZATION.md)。

## 参考

- [基准测试与原始方法](BENCHMARKS.md)
- [部署与 Pi 配置](DEPLOYMENT.md)
- [模型说明](MODEL.md)
- [故障排查](TROUBLESHOOTING.md)
- [Kapitsa](https://github.com/nace-ai/kapitsa)
- [Splash-M1 1.7.6-m1](https://github.com/paperniuk/splash/releases/tag/1.7.6-m1)

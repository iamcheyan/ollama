# RunLocal 全路线对比

这页记录同一台 Apple M1 Max、64 GB 统一内存 Mac 上的本地模型实验。目标是把之前怎么跑和现在怎么跑放在一起，方便选择 Pi Coding Agent 的路线。

## 当前结论

| 目标 | 当前选择 | 已知依据 |
| --- | --- | --- |
| 日常 Pi 编程 | oMLX + Qwen4 MLX 4bit，32K | 已完成 16K/32K/64K 日志检索，Pi 单次和连续两次 Bash 冒烟通过 |
| 质量优先试用 | Splash-M1 + Unsloth UD-Q4_K_XL | 当前 32K，文本、图片和收据 OCR 请求通过 |
| 6-bit 本机试用 | Splash-M1 + `mlx-community/Qwen4-35B-A3B-6bit` | Q6 首轮 53.53 tok/s；五张视觉样本返回结果；memory pressure 为 warning，质量优势尚未证明 |
| Nace 权重实验 | Kapitsa + Nace Qwen4 MLX 4bit | 32K 加载、MTP 和中文请求通过，尚无同口径速度样本 |
| 历史兼容基线 | Ollama + AtomicChat IQ2_XS GGUF | 32K 三次短回答均值 46.39 tok/s，19,892 token 检索通过 |

## 指标对比

| 路线 | 模型 | 上下文 | 短输出 | 长上下文 | 工具与图像 |
| --- | --- | ---: | ---: | --- | --- |
| Ollama（历史） | AtomicChat AD-IQ2_XS GGUF | 16K/32K/64K | 46.39 tok/s，32K 三次平均 | 19,892 token 检索成功；32K prefill 52.48s | Pi Bash 通过；图像未验证 |
| oMLX 0.8.5 | mlx-community/Qwen4-35B-A3B-4bit | 16K/32K/64K | 各窗口三次平均 66.84–69.51 tok/s | 15,835 token 25.51s；32,255 token 55.86s；64,991 token 114.73s，均精确检索 | Pi 单次和连续两次 Bash 通过；图像未验证 |
| Kapitsa 0.2.43 | nace-ai/Qwen4-35B-A3B-MLX-4bit | 32K | 无同口径速度样本 | 加载 21.64GB 权重，MTP 已加载；中文请求通过 | 中文请求通过；复杂工具链和图像未验证 |
| Splash-M1 原社区 MLX 4bit | mlx-community/Qwen4-35B-A3B-4bit + DFlash2 | 曾配置 512K | 75.8 tok/s，输出 4 tokens | 400,048 token 请求未完成 | Pi 图片颜色识别通过，复杂工具链未测 |
| Splash-M1 MLX Q6 初测 | mlx-community Qwen4 35B A3B 6-bit + DFlash2 | 初测 32K；当前配置 512K 上限 | 53.53 tok/s，三次均值（32K 初测） | 未测；400K 请求未完成 | 五张视觉样本返回结果；memory pressure warning |
| Splash-M1 当前 XL | Unsloth UD-Q4_K_XL GGUF + DFlash2 | 32K | 50.8 tok/s，输出约 60 tokens | 未测 | 图片颜色和日文收据 OCR 通过，复杂工具链未测 |

数字的测试提示、输出上限、缓存和量化格式不同，不能直接当作统一排行榜。oMLX 的长检索证据最完整，Splash-M1 的速度数字只是一条短请求冒烟结果。Kapitsa 的结果证明引擎和权重兼容，仍需要统一脚本测速度。

## 之前与现在

早期路线是 Ollama 加低比特 GGUF，优点是安装简单，短答速度约 46 tok/s。现在增加了原生 MLX、oMLX、Kapitsa 和 Splash-M1，可以分别观察速度、长上下文、MTP、缓存和 Pi 工具调用。旧版结果继续保留在 [BENCHMARKS.md](BENCHMARKS.md)，新路线的限制也逐项记录。

## 512K 的边界

Splash-M1 能以 524288 token 上限启动，服务状态确认配置生效。400K 输入测试没有拿到完整答案，也没有完整 prefill 或回忆正确率，测试期间温度变为 fair，随后 8002 端口曾拒绝连接。这个结果应记录为长测边界，不能当作 512K 已稳定通过。

## 量化质量也要单独比较

速度路线对比不能替代权重质量对比。Splash-M1 已切换到 Unsloth UD-Q4_K_XL，两版图片输入均已验证。Unsloth 的公开评测显示，混合精度 MLX 4bit 和 Dynamic GGUF 在 KLD、Top-1 一致率和困惑度上优于标准 MLX 4bit，但这些是外部质量数据，尚未在本机用同一组编码、OCR、工具调用任务复测。

Pi 的 Splash 入口当前切到 MLX Q6 试用，当前会话窗口配置为 512K；其 53.53 tok/s 仍是早期 32K 初测值，不代表 512K 长上下文速度。UD-Q4_K_XL 与社区 MLX 4bit 的历史结果保留作对照。原社区 MLX 的早期短答只输出 4 tokens，与后来按固定提示重测的 61.35 tok/s 不可混用。完整数据见 [Qwen4 量化版本对比](QUANTIZATION.md)。

## 参考

- [基准测试与原始方法](BENCHMARKS.md)
- [部署与 Pi 配置](DEPLOYMENT.md)
- [模型说明](MODEL.md)
- [故障排查](TROUBLESHOOTING.md)
- [Kapitsa](https://github.com/nace-ai/kapitsa)
- [Splash-M1 1.7.6-m1](https://github.com/paperniuk/splash/releases/tag/1.7.6-m1)

## 优化指标怎么分

后续测试会把模型质量和运行效率分开记录。6-bit、混合精度和 Dynamic GGUF 主要比较质量损失与内存占用。Splash、Metal kernel、MTP 和 DFlash2 主要比较首 token、prefill、单请求 decode 和并发吞吐。更大的上下文主要改变可容纳历史和缓存成本，不能直接等同于更强的模型能力。

同时跑多个任务时，要看并发总吞吐和每个任务的延迟。单请求 90 tok/s 不代表四个任务各自仍有 90 tok/s。并发测试需要固定 1、2、4 路请求，分别记录总 tok/s、单请求 tok/s、首 token 延迟、内存和工具调用成功率。

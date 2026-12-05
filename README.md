# Qwen4-35B-A3B Uncensored：Mac 本地部署与实测

面向 Apple Silicon 用户的中文文档库：记录 AtomicChat 的 Qwen4-35B-A3B-Uncensored GGUF 在 Ollama 与 Pi 中的部署、参数选择、基准测试和问题排查。Markdown 是文档源，网站从这些文件构建。

## 先看结论

- 实测设备：Apple M1 Max，统一内存 64 GB。
- 当前推荐：**32K 上下文**；短回答约 **46.39 tokens/s**（3 次平均）。
- 已通过约 19.9K 输入 token 的长上下文标记回忆测试，以及 Pi 调用 Bash 的冒烟测试。
- AD-IQ2_XS 权重约 24.23 GB；F16 视觉投影约 0.90 GB。
- 当前 Pi 入口为**纯文本**。视觉投影已下载，但识图链路未验证。
- 单机初步测试不能推断 16 GB Mac 的速度或可用性。

## 文档

- [模型组成、量化与限制](MODEL.md)
- [安装、启动、Pi 配置](DEPLOYMENT.md)
- [上下文与速度测试](BENCHMARKS.md)
- [错误日志与排查](TROUBLESHOOTING.md)

## 快速运行

准备好模型文件、Ollama 0.40.21+ 和仓库目录后：

    ./start-local.sh
    CLI=runtime/Ollama.app/Contents/Resources/ollama
    OLLAMA_HOST=127.0.0.1:11435 "$CLI" create qwen4-35b-a3b-uncensored -f Modelfile
    OLLAMA_HOST=127.0.0.1:11435 "$CLI" run qwen4-35b-a3b-uncensored

完整下载、磁盘空间和 Pi 配置见 [部署说明](DEPLOYMENT.md)。

## 配置快照

    Ollama endpoint: http://127.0.0.1:11435
    Model: qwen4-35b-a3b-uncensored:latest
    Context: 32768 tokens
    Pi output limit: 2048 tokens
    Pi input: text only

## 更新

编辑仓库 Markdown 并推送到 main。打开网站时会自动同步 main 上最新的 Markdown；刷新页面即可查看更新，不需要为纯文档修改重新部署 Site。网站 UI 或构建器改动才需要发布新 Site 版本。GGUF、运行时、日志和机器凭据都不进入 Git。基准记录应包含设备、日期、上下文、token 数和重复次数，并注明小样本。

## 在线文档网站

[ollama.iamcheyan.com](https://ollama.iamcheyan.com) 会在访问时同步本仓库的最新 Markdown。

## 来源

- [AtomicChat GGUF 模型卡](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF)
- [Qwen 官方模型卡](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [公开文档仓库](https://github.com/iamcheyan/ollama)

模型卡说明和本机实测分开标注。“Uncensored”名称不保证任意提示都不会被拒答。


## MLX 试用结果

同一台 M1 Max 上，Qwen4 MLX 4bit 的热输出测试约 66.8–69.5 tok/s；多样化日志检索在 16K/32K/64K 均精确找回标记。32K 当前是质量、等待时间与可用空间的折中推荐。Pi 的单次与连续两步 Bash 工具调用均通过。完整方法、原始结果、限制和错误记录见 [MLX 基准](BENCHMARKS.md#mlx--omlxqwen4-原生-apple-silicon-测试2026-12-06)。

- [模型组成、量化与限制](MODEL.md)
- [安装、启动、Pi 配置](DEPLOYMENT.md)
- [上下文与速度测试（含 MLX/oMLX）](BENCHMARKS.md)
- [错误日志与排查](TROUBLESHOOTING.md)

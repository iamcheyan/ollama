# Mac 部署与 Pi 配置

## 运行路线速查

| 引擎 | Pi Base URL | 模型 ID | 本机配置 |
| --- | --- | --- | --- |
| oMLX | http://127.0.0.1:8000/v1 | Qwen4-35B-A3B-4bit | 32K，已验证文本与简单 Bash |
| Kapitsa | http://127.0.0.1:8001/v1 | nace-ai/Qwen4-35B-A3B-MLX-4bit | 32K，API 文本已验证 |
| Splash-M1 | http://127.0.0.1:8002/v1 | mlx-community/Qwen4-35B-A3B-4bit | Pi 和服务已配置 512K，短文本已验证 |
| Ollama（历史） | http://127.0.0.1:11435/v1 | qwen4-35b-a3b-uncensored:latest | 32K，旧模型权重已清理 |

## 硬件与磁盘（Ollama 历史路线）

实测设备：M1 Max、64 GB 统一内存。主 GGUF 约 24.23 GB，F16 projector 约 0.90 GB；Ollama 导入可能再复制一份权重，需预留额外磁盘。下载前检查：

    df -h ~
    du -sh ~/.ollama/models ~/runlocal

单机结果不能保证 16 GB Mac 可加载或有同等性能。

## 下载和校验

仓库的 download.sh 从 Hugging Face 获取 AD-IQ2_XS 与 F16 projector，支持断点续传并校验 SHA-256：

    cd ~/runlocal
    ./download.sh

检查脚本中的文件名和哈希；不要使用不明镜像。GGUF 被 .gitignore 排除，切勿提交到 GitHub 普通仓库。

## 启动 Ollama

桌面 Ollama 使用 11434；本机便携版服务绑定 loopback 的 127.0.0.1:11435：

    cd ~/runlocal
    ./start-local.sh
    CLI=runtime/Ollama.app/Contents/Resources/ollama
    OLLAMA_HOST=127.0.0.1:11435 "$CLI" create qwen4-35b-a3b-uncensored -f Modelfile
    OLLAMA_HOST=127.0.0.1:11435 "$CLI" run qwen4-35b-a3b-uncensored

本机验证 Ollama 0.40.21。升级时要确认客户端和监听服务的版本一致；不要把本地端口暴露到公网。

## Pi 配置

OpenAI 兼容 provider 设置：

- Base URL： http://127.0.0.1:11435/v1
- Model ID： qwen4-35b-a3b-uncensored:latest
- Context window：32768
- 最大输出：2048
- 输入模态：文本
- Pi thinking：off

本机独立 Pi 和 Cindy 托管 Pi 都配置过该 provider。更改后刷新模型列表，必要时新建 session；旧 session 可能记着 8K 窗口。不要向公网开放 endpoint。

## 一键测速

benchmark.py 通过 Python 标准库访问本地 Ollama，不上传 prompt：

    python3 benchmark.py --contexts 16384 32768 65536 --runs 3 --long-recall

完整结果见 [BENCHMARKS.md](BENCHMARKS.md)。长上下文每个配置约一分钟；不要在高负载时比较冷/热运行。

## llama.cpp 备选

兼容版本参考命令（根据本地 build 与模型卡调整）：

    llama-server -m ./Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf --mmproj ./mmproj-Qwen4-35B-A3B-F16.gguf --host 127.0.0.1 --port 8080 --jinja -c 8192

上游 16 GB CPU PLE 是特定 Linux、llama.cpp 版本和参数下的实验，不代表任意 16 GB 设备都能流畅运行。


## 原生 MLX / oMLX 试用

本机另外安装了官方 oMLX 0.8.5 app，最初独立于 Ollama 安装。oMLX 使用 `127.0.0.1:8000`，历史 Ollama 端口是 `127.0.0.1:11435`。模型目录 `~/runlocal/omlx-models` 被 Git 忽略，公开仓库不含权重、app 安装包或 API key。

1. 从 [oMLX 官方 Releases](https://github.com/jundot/omlx/releases) 安装适用于 Apple Silicon/macOS 的官方应用。
2. 在 oMLX 中下载 `mlx-community/Qwen4-35B-A3B-4bit`（约 32.2 GB）。给磁盘预留至少 40 GB；这台机器首次下载后曾只余约 14 GB。
3. 本地创建权限为仅当前用户可读的 `~/.omlx/local-test-api-key`，并确保运行设置在 oMLX 本机保持安全。当前 server 仅绑定 `127.0.0.1`。
4. 在仓库运行 `./start-mlx-local.sh`。Pi 可连接 `http://127.0.0.1:8000/v1`，model id `Qwen4-35B-A3B-4bit`，context 32768，输入文本，最大输出 2048。
5. 运行 `python3 benchmark-omlx.py --contexts 16384 32768 65536 --runs 3` 和 `python3 benchmark-omlx-long-realistic.py --contexts 16384 32768 65536`。详见 [实测数据](BENCHMARKS.md)。

本机首次以 memory guard `safe` 加载失败（HTTP 507：31.44 GB 模型估算超过 16.07 GB ceiling）；改为 `balanced` 后可正常加载。机器负载和可用统一内存会影响是否适用，64 GB 的结果不能外推到 16 GB Mac。当前模型卡未包含 MTP 头，图像能力在 Pi 中也尚未验证。

## 量化版本选择

如果要保持图片识别，优先测试支持视觉输入的 Unsloth Dynamic GGUF。Unsloth MLX 4bit 适合文本和代码质量对比，模型卡标为纯文本。当前 Splash-M1 继续使用社区 MLX 4bit 作为视觉和速度基线。具体版本和外部评测见 [量化质量对比](QUANTIZATION.md)。

## Kapitsa 与 Splash-M1

Kapitsa 用 Nace 专用权重，社区 MLX 权重直接加载曾报缺少张量。启动示例：

    kapitsa serve --model nace-ai/Qwen4-35B-A3B-MLX-4bit --context 32768 --host 127.0.0.1 --port 8001 --private --slots 1

Splash-M1 复用 oMLX 目录中的社区权重，另需 RadixArk/Qwen4-35B-A3B-Dflash2 的 config.json 与 model.safetensors。把草稿文件放到下方目录。启动示例使用本机实验的 512K 设置，普通短任务也可将上限改为 32K，并同步调整 Pi 的 contextWindow。

    splash-m1 serve --model mlx-community/Qwen4-35B-A3B-4bit --model-dir "$HOME/runlocal/omlx-models/mlx-community/Qwen4-35B-A3B-4bit" --draft-model "$HOME/.local/share/splash-m1/qwen4-dflash2" --host 127.0.0.1 --port 8002 --max-context 512K --max-cache-disk 0
    pi --model splash-local/mlx-community/Qwen4-35B-A3B-4bit

终端 Pi 的 Splash provider 使用 openai-completions、524288 上下文和 4096 最大输出。思考默认关闭；若更改上限，在 Cindy Pi 的模型配置也同步修改，必要时新开会话。目录改名后若已有运行器配置仍引用旧的 ~/ollama，重启前先将模型路径改成实际目录。

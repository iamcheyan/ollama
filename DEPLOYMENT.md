# Mac 部署与 Pi 配置

## 一键切换 Splash-M1 与 Muse Glimmer 1.5

仓库根目录的 [switch-local-model.sh](switch-local-model.sh) 默认先列出可用模型并让你选择。确认选择后，它会先关闭另一个服务，再启动所选服务，并等待 API 就绪。

```bash
bash switch-local-model.sh
bash switch-local-model.sh status
bash switch-local-model.sh muse
bash switch-local-model.sh splash
```

菜单选项：Qwen4-35B-A3B（Splash-M1，8002）或 Muse Glimmer 1.5（DFlash-2，8004）；也可以选退出。`muse`/`splash` 参数用于不显示菜单时直接切换。

### 在 Pi 和 Hoshi 中使用 Muse

先用 `bash ~/development/ollama/switch-local-model.sh` 选择 Muse，等待服务启动。然后：

```bash
pi --provider muse-local --model glimmer_1_5
bash ~/development/ollama/hoshi-muse.sh

# 指定图片直接启动（Pi 或 Hoshi）
pi --provider muse-local --model glimmer_1_5 @图片路径 "描述这张图"
bash ~/development/ollama/hoshi-muse.sh @图片路径 "描述这张图"
```

Pi 的模型选择器也可选择 `muse-local/glimmer_1_5`。Hoshi 启动脚本将参数直接转交给 Hoshi；两个入口均不改变 Agent 默认模型。Muse 当前为图文模型；Hoshi 启动脚本启用 thinking，以满足 Muse 对推理档位的要求。

- Splash-M1：`http://127.0.0.1:8002/v1`，模型 ID `mlx-community/Qwen4-35B-A3B-6bit`。
- Muse Glimmer 1.5：`http://127.0.0.1:8004/v1`，模型 ID `glimmer_1_5`。
- 脚本用 launchd 临时停止/启动服务，不修改 Splash plist、权重或 Pi/Agent 默认配置。客户端需使用所选引擎对应的 base URL 和 model ID。
- 首次启动 Muse 会创建独立的 `com.iamcheyan.muse-glimmer-1-5` LaunchAgent，日志写入 `~/Library/Logs/muse-glimmer-1-5.*.log`。
- 只要另一端口仍有服务响应，脚本就会中止，不启动第二个模型。
- Muse 的 Apple Silicon 图文版权重已启用，支持图片输入。

直接在本机安装目录运行时：

```bash
bash ~/Applications/muse-glimmer-1.5/switch-local-model.sh muse
bash ~/Applications/muse-glimmer-1.5/switch-local-model.sh splash
```

---

# Mac 部署与 Pi 配置

## 运行路线速查

| 引擎 | Pi Base URL | 模型 ID | 本机配置 |
| --- | --- | --- | --- |
| oMLX | http://127.0.0.1:8000/v1 | Qwen4-35B-A3B-4bit | 32K，已验证文本与简单 Bash |
| Kapitsa | http://127.0.0.1:8001/v1 | nace-ai/Qwen4-35B-A3B-MLX-4bit | 32K，API 文本已验证 |
| Splash-M1 | http://127.0.0.1:8002/v1 | mlx-community/Qwen4-35B-A3B-6bit | 当前 Pi 配置为 512K；Q4/Q6 首轮速度与五张图片结果见基准 |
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

Unsloth Dynamic GGUF 与社区 MLX 6bit 都支持图片输入。本机 Splash-M1 当前以 MLX 6bit 进行试用；UD-Q4_K_XL 和社区 MLX 4bit 的记录作为历史基线。Q6 的 memory pressure 为 warning，长期稳定性尚未验证。具体版本和外部评测见 [量化质量对比](QUANTIZATION.md)。

## Kapitsa 与 Splash-M1

Kapitsa 用 Nace 专用权重，社区 MLX 权重直接加载曾报缺少张量。启动示例：

    kapitsa serve --model nace-ai/Qwen4-35B-A3B-MLX-4bit --context 32768 --host 127.0.0.1 --port 8001 --private --slots 1

Splash-M1 当前使用 Qwen4-35B-A3B MLX 6bit 与 RadixArk DFlash2。模型文件约 46.05 GB，磁盘空间不足时先清理或转存其他权重。Pi 的模型上限与服务均配置为 512K（524,288 tokens）；这只是窗口上限，不代表 512K 长输入已经稳定完成。本机 M1 Max 必须使用 Apple GPU family 7/8 兼容的 `1.7.7-m1` 构建。官方 Splash 1.7.7 需要 M3 或更新芯片，不能在 M1 Max 启动。

### macOS 常驻服务（推荐）

本机用 LaunchAgent（macOS `launchd` 的用户级服务）运行 Splash。它在用户登录时启动，并通过 `KeepAlive` 在进程退出后自动重启；重启 Mac 后需要先登录用户账户，Metal 模型服务才会启动。服务只绑定 `127.0.0.1`，不会开放给局域网或公网。

仓库内的 `launchd/install-splash-qwen4-q6.sh` 会读取 Hugging Face `refs/main` 找到本机 Q6 snapshot，使用已下载的 DFlash2，并生成当前用户专属的 plist：

    cd ~/runlocal
    ./launchd/install-splash-qwen4-q6.sh

脚本默认查找 Splash-M1 1.7.7-m1、Qwen4 Q6 和 DFlash2 的默认目录。若安装路径不同，可以覆盖环境变量后运行，例如 `SPLASH_ROOT=/path/to/splash MODEL_DIR=/path/to/q6 DRAFT_MODEL_DIR=/path/to/dflash ./launchd/install-splash-qwen4-q6.sh`。安装会先卸载并替换同名服务；如果 8002 已有旧进程，脚本加载后可能需要先停止旧进程再重新安装。

常用管理命令：

    LABEL=com.iamcheyan.splash-qwen4-q6
    DOMAIN="gui/$(id -u)"
    launchctl print "$DOMAIN/$LABEL"          # 状态
    launchctl kickstart -k "$DOMAIN/$LABEL"   # 重启
    launchctl bootout "$DOMAIN/$LABEL"        # 停止并卸载
    launchctl bootstrap "$DOMAIN" "$HOME/Library/LaunchAgents/$LABEL.plist"  # 重新加载

日志位置：`~/Library/Logs/splash-qwen4-q6.out.log` 与 `~/Library/Logs/splash-qwen4-q6.err.log`。检查服务：

    curl -fsS http://127.0.0.1:8002/health
    curl -fsS http://127.0.0.1:8002/v1/models

当前用户的实际 LaunchAgent 文件是 `~/Library/LaunchAgents/com.iamcheyan.splash-qwen4-q6.plist`；仓库保存安装脚本以便迁移和重建，不提交含用户绝对路径的机器专属 plist。

### 前台临时启动（调试用）

模型和 DFlash2 已下载在本机目录。需要手动调试时可用以下命令前台运行；常驻使用请采用上面的 LaunchAgent：

    SPLASH=/Users/tetsuya/Applications/splash-1.7.7-m1-arm64-macos26
    MODEL=/Users/tetsuya/.cache/huggingface/hub/models--mlx-community--Qwen4-35B-A3B-6bit/snapshots/019909c5435af1b764de1d342cfd710d1e90fbcb
    DRAFT=/Users/tetsuya/.local/share/splash-m1/qwen4-dflash2
    env PYTHONPATH="$SPLASH" HF_HUB_OFFLINE=1 TRANSFORMERS_VERBOSITY=error \
      "$SPLASH/python/bin/python3" -u -P -m install.launcher serve \
      --model mlx-community/Qwen4-35B-A3B-6bit --model-dir "$MODEL" \
      --draft-model "$DRAFT" --host 127.0.0.1 --port 8002 \
      --max-context 512K --max-cache-disk 0 --offline

看到 `Ready · ... · context 512K · http://127.0.0.1:8002` 后，再在 Pi 中选择 `splash-local/mlx-community/Qwen4-35B-A3B-6bit`。Pi provider 的显示名是 `Splash-M1 Local`，使用 OpenAI 兼容 API `http://127.0.0.1:8002/v1`、`contextWindow=524288`、最大输出 16384、thinking off。

### 其他终端代理连接参数

在同一台 Mac 上运行的其他 OpenAI 兼容终端代理，可按下表添加自定义 provider：

| 设置项 | 填写值 |
| --- | --- |
| Provider / UI 显示名 | `Splash-M1 Local`（可自定义） |
| API 类型 | OpenAI-compatible Chat Completions |
| Base URL | `http://127.0.0.1:8002/v1` |
| API Key / Token | 留空；若客户端强制要求则填任意占位值，例如 `local-placeholder` |
| Model ID | `mlx-community/Qwen4-35B-A3B-6bit` |
| Context window | `524288` |
| 最大输出 | `16384` |
| Reasoning | `none` / 关闭 |
| 输入模态 | 文本、图片 |

本机实测 `/v1/models` 在不发送 Authorization header 时返回 HTTP 200，发送占位 Bearer token 也返回 HTTP 200，因此 API Key 不是服务端认证凭据。`127.0.0.1` 只指向运行服务的这台 Mac；其他电脑不能直接用这个地址。不要为图省事把 API 端口暴露到公网。

检查服务：

    curl -fsS http://127.0.0.1:8002/health
    curl -fsS http://127.0.0.1:8002/v1/models

手动启动的服务可在终端按 `Ctrl+C` 停止；LaunchAgent 服务用上方 `launchctl bootout` 停止。再次出现 connection refused 时按 [故障排查](TROUBLESHOOTING.md) 检查监听与启动版本。不要把本地 API 端口暴露到公网。此前约 400K token 的压力测试未完成并在之后遇到过服务不可用；没有证据确认进程退出是 OOM，因此不要把 512K 上限写成已完成的长上下文能力测试。

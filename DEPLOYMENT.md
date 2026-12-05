# Mac 部署与 Pi 配置

## 硬件与磁盘

实测设备：M1 Max、64 GB 统一内存。主 GGUF 约 24.23 GB，F16 projector 约 0.90 GB；Ollama 导入可能再复制一份权重，需预留额外磁盘。下载前检查：

    df -h ~
    du -sh ~/.ollama/models ~/ollama

单机结果不能保证 16 GB Mac 可加载或有同等性能。

## 下载和校验

仓库的 download.sh 从 Hugging Face 获取 AD-IQ2_XS 与 F16 projector，支持断点续传并校验 SHA-256：

    cd ~/ollama
    ./download.sh

检查脚本中的文件名和哈希；不要使用不明镜像。GGUF 被 .gitignore 排除，切勿提交到 GitHub 普通仓库。

## 启动 Ollama

桌面 Ollama 使用 11434；本机便携版服务绑定 loopback 的 127.0.0.1:11435：

    cd ~/ollama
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


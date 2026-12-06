# 故障排查与错误记录

下面记录部署过程中实际出现的问题。遇到新报错时，保留原始信息、时间、Pi session、上下文占用和对应引擎日志，再根据证据定位。

## Bash 工具参数 JSON 不完整

现象：llama-server 返回 500，提示 invalid tool call arguments for bash 和 unexpected end of JSON input，Pi 重试后仍失败。

当时会话接近旧的 8K 上限，server log 记录约 7,991 / 8,192 token。上下文不足可能让工具参数被截断，但无法证明是唯一原因。将配置提高到 32K 后，在新 session 中 Pi 实际调用 Bash 并输出 TOOL_OK 成功。

再次遇到时：开新 session，确认不是旧 8K；检查 /api/ps 的 context_length；缩短 prompt 和工具结果；收集新日志。若短请求也复现，再排查模板和工具 schema 兼容。

## Bash 返回 exit code 6

Pi 历史记录里的 curl 外网请求遇到 DNS 解析失败；当时 en0 未激活，默认路由为 bridge100。后续网络恢复，Hugging Face 返回 HTTP 200，本机 Ollama 正常。这是当时网络/DNS路径错误，不是 Bash 本身故障。

检查命令：

    route -n get default
    scutil --dns
    curl -I --max-time 10 https://huggingface.co
    curl -sS --max-time 3 http://127.0.0.1:11435/api/version

## Pi 输入后没反应

交互式 zsh 曾优先命中旧 ~/.pi/bin/pi wrapper，其源码构建目标已不存在。安装 Pi CLI 1.7.0、修复入口后，pi --version、模型列表及文本调用均通过。再次遇到时：

    type -a pi
    pi --version
    pi --list-models ollama-local

## 状态栏仍显示 8K

旧 session 可能保留启动时 context。曾出现 Pi models.json 为 8192、Ollama 已改为 16384 的不同步，之后分别校正。该历史 Ollama 配置最终为 32768。刷新模型列表或新建 session，并分别检查 Pi 模型目录、托管 Pi 配置和 Ollama 设置。

## Ollama missing blob 警告

先前清理中断下载后出现过缺失 blob 警告。重建模型注册后，模型加载和推理恢复。若再次出现，先保存 manifest、模型列表和日志；不要直接删除整个 ~/.ollama/models。

## 回复跑题或被截断

一次含糊的 64K 测试问题跑题，并因输出限制在 96 tokens 停止。提示具体程度和输出上限都会影响结果；这不说明更大上下文自动更准确。

## 健康检查

    curl -fsS http://127.0.0.1:11435/api/version
    curl -fsS http://127.0.0.1:11435/api/tags
    curl -fsS http://127.0.0.1:11435/api/ps

推理结束后的 eval_count / eval_duration 可计算 tokens/s，duration 单位为纳秒。模型空闲时看不到正在发生的实时生成速度。


## oMLX 首次加载返回 HTTP 507

原始错误：模型估算约 31.44 GB，超过 `safe` memory guard 的约 16.07 GB ceiling。通过 oMLX Admin API 将 `memory_guard_tier` 从 `safe` 调成 `balanced` 后，同一模型成功加载；实测常驻约 19–21 GB。不要为了绕过保护盲目改成 aggressive；先查看 Activity Monitor 的内存压力和其他模型是否驻留。详见 [oMLX 部署步骤](DEPLOYMENT.md)。

## MLX 短请求工具调用

2026-12-06，Pi 连接 `omlx-local/Qwen4-35B-A3B-4bit` 后，使用 `printf OMLX_BASH_TOOL_OK` 的单次调用，以及要求连续两次独立 Bash 的检查，都成功走完工具调用和后续回答。它们是低风险冒烟检查，不足以证明复杂 Bash / 多轮工具链都稳定。oMLX 0.8.5 的上游仍有 Qwen4 tool-call 问题报告：[issue #5972](https://github.com/jundot/omlx/issues/5972)、[issue #5927](https://github.com/jundot/omlx/issues/5927)；出现模型把工具 JSON 当普通文本、格式错误或 HTTP 500 时，先记录完整请求、上下文 token 和 server 日志，再尝试新 session 和短提示。不要把未测试的工具调用成功当作保证。

## oMLX safe memory guard 无法加载

本机首次返回 HTTP 507，不是模型文件损坏。safe ceiling 不够容纳模型，切换 balanced 后载入。另注意 app 的 GUI 启动在本次环境没有自动打开 API；`./start-mlx-local.sh` 以前台方式启动 CLI server，可见日志并绑定 loopback。若端口冲突先检查 `lsof -nP -iTCP:8000 -sTCP:LISTEN`，不要直接 kill 不明进程。

## Splash-M1：Pi 报 ECONNREFUSED 8002

Pi 的配置仍在，但当时没有进程在本机 8002 端口监听。上一次有记录的请求输入为 400,048 tokens，测试中止后服务不可用；日志没有提供退出原因。重启后 512K 配置的短中文请求通过。检查方法：

    lsof -nP -iTCP:8002 -sTCP:LISTEN
    curl -fsS http://127.0.0.1:8002/status

如果目录已改名，检查服务命令的模型目录，再按[部署说明](DEPLOYMENT.md)启动。启动日志出现 Ready 后再发请求。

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

**现象：** Pi 连续重试 `http://127.0.0.1:8002/v1` 后报 `ECONNREFUSED`。这表示本机 8002 当时没有监听服务；Pi 的 provider 地址和 Q6 模型 ID 配置本身正确。

**这次查明的兼容性问题：** 本机是 M1 Max（Apple GPU family 7）。装在 Applications 下的官方 Splash 1.7.7 要求 M3/Apple GPU family 9 或更新硬件，启动时明确提示本机不兼容，因此不能用它恢复服务。之前能运行的是带 M1/M2 kernel 的 `paperniuk/splash` `1.7.6-m1`。恢复时改用同一分支的 `1.7.7-m1`，从本地 MLX Q6 模型目录加载 Qwen4-35B-A3B-6bit，并挂载已下载的 RadixArk DFlash2，绑定 `127.0.0.1:8002`，配置 512K 窗口。

**恢复验证：** 服务日志出现 `Ready`；`GET /health` 返回 `status: ok`；`GET /v1/models` 显示 Q6 模型及 524,288 context；指定 `reasoning_effort=none` 的短聊天请求返回 `本地 Q6 服务恢复正常`。未重跑 400K 长上下文压力测试。此前测试中止后服务曾不可用，但现有日志不能证明退出由 OOM 导致，不能据此断言因果。

**以后排查：**

    lsof -nP -iTCP:8002 -sTCP:LISTEN
    curl -fsS http://127.0.0.1:8002/health
    curl -fsS http://127.0.0.1:8002/v1/models

若无监听，检查启动的是 `1.7.7-m1` 而非官方 M3+ 版，然后按[部署说明](DEPLOYMENT.md)前台启动。只在看到 `Ready` 后使用 Pi。前台进程退出或终端关闭后，Pi 会再次收到 connection refused。模型文件和 DFlash2 已在本机缓存，不必重新下载。Pi 与服务当前都配置为 512K，但这只是上限，长输入仍可能因耗时或内存压力失败。

### 使用 launchd 时

当前常驻服务由 `com.iamcheyan.splash-qwen4-q6` 管理。检查状态和最近启动日志：

    launchctl print gui/$(id -u)/com.iamcheyan.splash-qwen4-q6
    tail -50 ~/Library/Logs/splash-qwen4-q6.err.log
    tail -50 ~/Library/Logs/splash-qwen4-q6.out.log

手动重启：

    launchctl kickstart -k gui/$(id -u)/com.iamcheyan.splash-qwen4-q6

`KeepAlive` 会在服务退出后重新拉起它。若服务没有加载，运行仓库脚本 `./launchd/install-splash-qwen4-q6.sh` 重建并加载 LaunchAgent。启动后先等日志出现 `Ready`，再检查 `/health` 和 `/v1/models`。避免同时从 Splash GUI 或另一个终端启动第二份 8002 服务。

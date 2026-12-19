# 上下文与速度基准记录

## 2026-12-19：Qwen4 与 Muse 图文模型本机对比

测试日期：2026-12-19。MacBook Pro M1 Max，64GB 统一内存。逐一启动引擎，避免同时加载；测试后两者均已停止。

Qwen4：Splash-M1 1.7.7，mlx-community/Qwen4-35B-A3B-6bit，DFlash2 开启，推理关闭。Muse：muse-inference 0.1.0rc6，Glimmer 1.5 `metal-int4-text-vision`，DFlash2 开启、reasoning_effort=low。两者模型、量化和推理模式不同，以下是用户实际配置的对比，不能归因于单一变量。

同一批 5 张既有图片、同一提示、temperature=0、max_tokens=512、单路请求；每项 3 次。第 1 次为加载完成后的首次请求，不是重启机器的冷启动；第 2、3 次为重复提示的热缓存。两者 tokenizer 不同，token 数不能等同字数。

### 文本生成

| 指标 | Qwen4 | Muse |
|---|---:|---:|
| 流式生成估算 tok/s：均值（最小–最大） | 43.50（39.84–47.91） | 9.75（9.09–10.30） |
| 首 token 延迟：首次 / 热缓存均值，秒 | 0.26 / 0.06 | 1.81 / 0.63 |
| 首个可见文字延迟：首次 / 热缓存均值，秒 | 0.26 / 0.06 | 4.65 / 2.98 |
| 端到端耗时：三轮均值（范围），秒 | 8.71（8.24–9.53） | 47.37（44.08–51.14） |
| 完成 token：三轮 | 383 / 356 / 378 | 509 / 425 / 425 |
| 推理 token：三轮 | 0 / 0 / 0 | 51 / 50 / 50 |

Muse 的文本流式生成估算均值比 Qwen4 低 77.6%。两者均未超过 100 tok/s。此处速度按（completion_tokens − 1）÷（第一个至最后一个含内容或推理增量的时间）估算；服务端未提供纯 decode 计时，包含流式传输与调度误差，且 Muse 的输出计数含推理 token。短回答尤其不宜当作精确纯生成速度。

### 图片请求耗时与缓存

| 图片 | Qwen4 首次 / 重复 2 次均值（范围），秒 | Muse 首次 / 重复 2 次均值（范围），秒 |
|---|---:|---:|
| 收据 OCR | 4.35 / 0.66（0.60–0.72） | 25.60 / 6.11（5.96–6.26） |
| Python 报错 | 7.62 / 7.27（7.04–7.50） | 34.02 / 19.22（18.78–19.66） |
| 折线图 | 11.56 / 5.93（5.84–6.03） | 55.29 / 32.31（31.89–32.73） |
| 街景 | 15.01 / 10.39（10.19–10.60） | 75.08 / 55.92（55.80–56.04） |
| 仪表板 | 10.45 / 8.42（8.21–8.63） | 49.29 / 27.07（27.04–27.10） |

每个案例 3 次，表中分别给出第 1 次和后两次：首次没有做到严格冷缓存，Muse 首次请求仍有约 149–150 个前缀 token 命中；后两次两模型均报告大量前缀缓存。重复请求不是独立的新图样本。两引擎视觉编码和输出长度不同，不宜把耗时差直接归因于识图能力。

### 图片质量观察

- 收据：两模型三次均正确输出小计 3965、税额 317、合计 4282 日元（3/3 对 3/3）。这是单张图片上的重复性检查，不代表总体 OCR 准确率。
- Python 报错：两模型识别出第 3 行对 int 调用 `capitalize()` 导致 AttributeError。两者都提出转字符串；Muse 首轮还指出数字字符串调用 capitalize 不会改变内容。
- 图表：两个模型首轮均识别月份横轴、美元纵轴；Muse 三轮均达到 512 token 上限，首轮可见回答在绿色线描述处截断，无法完成全部曲线的比较。Qwen 首轮描述了四条线，但个别局部峰值表述仍需人工核对。
- 街景与仪表板：两模型均给出图片描述；多轮达到 512 token 上限，内容存在截断。未建立逐项标准答案，不据此给出准确率或判定优劣。
- 文本科普：两个模型均给出潮汐解释；Muse 首轮把“塞伦盖蒂的潮汐”作为固体潮例子，表述不可靠，科普细节应核验。

### 限制与未测项目

- 五张图片各重复三次，样本太少；重复回答可能受到缓存和确定性采样影响。图表、街景、界面输出上限导致截断，不能据此作综合质量排名。
- 并发、不同上下文长度、多轮真实 Agent 任务、DFlash 关闭对照、接受率、峰值内存、prefill 吞吐与严格冷启动均未在本轮测量，记为 N/A。不能由此推断 DFlash 的加速比例。
- 单次潮汐测试不能代表代码或推理质量。鹈鹕游戏中 Muse 基于现有 Qwen 项目继续修改，不是从零的公平质量对照。
- 原始 JSONL 保存在本机 `vision-benchmark/results/qwen-muse-2026-12-19/`；复测脚本为 `vision-benchmark/benchmark-qwen-muse.py`。原始记录含完整回答，发布网页仅展示汇总。



## 2026-12-08–09：MTP 更新与 Q6 优化调查

当前 MLX Q6 使用 DFlash2，llama.cpp 的新版 MTP 参数不能直接套用。实测 PLE 1GiB 与 Splash-M1 1.7.7-m1.1 后，前期代码短答小幅加快，后期两版引擎都明显变慢；原因尚未隔离。最终恢复 1.7.7-m1 + PLE auto，单次恢复检查 Python / TypeScript / 中文为 97.49 / 99.35 / 64.63 tok/s。保留原配置，不宣称优化已成功。固定提示、各组结果和原始 JSONL 见 [完整实验报告](https://github.com/iamcheyan/ollama/tree/main/experiments/2026-12-08-splash-q6)。

**测试日期：2026-12-06。** 本机结果来自一台 Apple M1 Max、64 GB 统一内存 Mac；旧版 Ollama 记录使用 AtomicChat AD-IQ2_XS GGUF。数据是小样本实测，不是对其他机器的承诺。

## 四种运行路线

| 指标 | Ollama（历史） | oMLX 0.8.5 | Kapitsa 0.2.43 | Splash-M1 1.7.6-m1 |
| --- | --- | --- | --- | --- |
| 权重 | AtomicChat IQ2_XS GGUF，主权重 24.23 GB + 投影 0.90 GB | 社区 MLX 4bit，32.2 GB | Nace MLX 4bit，下载 35.35 GB | 原社区 MLX 4bit；现 Unsloth UD-Q4_K_XL GGUF，下载约 37.14 GB |
| 本机服务与 Pi 配置 | 11435，历史 32K | 8000，历史 32K，单独测到 64K | 8001，32K；API 已通 | 8002；Pi 当前为 MLX 6bit 试用，32K；XL 数据保留作历史对照 |
| 生成速度 | 46.39 tok/s，32K 三次均值 | 66.84–69.51 tok/s，三个窗口各三次均值，每次输出 128 tokens | 无可比样本 | MLX Q4 61.35 tok/s；MLX Q6 53.53 tok/s（三次均值）；XL 50.8 tok/s 历史短样本 |
| 最长完成检索 | 19,892 tokens，32K 预填充 52.48 秒；64K 设置下同输入 55.84 秒 | 64,991 tokens，预填充 114.73 秒，生成 40.46 tok/s | 未测 | 原社区 MLX 的 400,048 token 请求中止；XL 未测 |
| Pi 工具调用 | 单次 Bash 通过 | 单次和连续两次 Bash 通过 | 未测 | XL 未完成复杂工具链测试 |
| 图像 | 历史投影已下载，未验证 | 模型支持，未验证 | 服务声明支持，未验证 | MLX Q6 五张样本返回结果；MLX Q4 与 XL 旧样本保留 |
| 内存与缓存观察 | 两档 Ollama 报告 12.1–12.3 GB size_vram | 约 19–21 GB 常驻观察值 | 引擎报告启动分配 23.08 GB，另有 12.8 GB PLE 映射，MTP 深度 2 | Q6 峰值分配约 31.8 GB、memory pressure warning；INT8 KV、PLE 表流式读取 |

内存行汇总各引擎的不同统计口径，不能作为同口径内存排名；速度受权重、提示、样本长短和缓存影响。按已完成的检索和工具任务，oMLX 的日常基线证据最完整。Splash-M1 发布说明里的 116.4 tok/s 是开发者在同规格 M1 Max、DFlash2 开启、短代码任务上的外部单请求结果。见 [Splash-M1 1.7.6-m1 发布记录](https://github.com/paperniuk/splash/releases/tag/1.7.6-m1)。

## 新增实测记录

- Kapitsa：读取主权重约 21.64 GB，用时 9.16 秒，最终加载日志约 30.8 秒。关闭思考的短请求输出 13 tokens，预填充 198.4 ms。首次开启思考的请求用完 96 token 预算，正文为空。
- Splash-M1：32K 冒烟请求输入 30、输出 4 tokens；之后提升到 512K，服务报告 524,288。恢复后中文请求输入 31、输出 19 tokens，HTTP 请求约 0.45 秒（含请求开销）。没有单独记录该次 decode 速度。
- 512K 压测：重复填充文本中放入一个标记，请求实际输入 400,048 tokens，缓存命中 0。预填充数分钟仍未得到答案，温度状态由 nominal 变为 fair。测试中止后 8002 一度拒绝连接，随后重启服务并确认短请求可用。没有进程退出原因或 OOM 证据，也没有完整预填充、生成速度或回忆正确率。
- 2026-12-06 故障恢复：Pi 报 `ECONNREFUSED 127.0.0.1:8002` 时，确认 Pi endpoint/model 配置正确但没有监听进程。官方 Splash 1.7.7 在 M1 Max（Apple GPU family 7）上启动失败；换成 M1/M2 兼容的 Splash-M1 1.7.7-m1，以本地 Q6 snapshot 和 RadixArk DFlash2 前台启动。`/health`、`/v1/models`（524,288 context）及一条短中文 API 请求均通过。未重复长上下文压力测试。可复现启动命令见 [部署步骤](DEPLOYMENT.md)，排查过程见 [故障记录](TROUBLESHOOTING.md)。

## 历史 Ollama 环境快照

- 模型：qwen4-35b-a3b-uncensored:latest
- Ollama Modelfile：num_ctx 32768
- Pi 模型目录：contextWindow 32768，maxTokens 2048，文本输入，thinking off
- 模型架构卡标注 1,048,576 token；本机测试窗口为 16K、32K、64K
- 32K 与 64K 加载时 Ollama size_vram 约 12.1 GB 和 12.3 GB；测试时 macOS memory_pressure 可用约 47–48%

## 历史 Ollama 结果

| 测试 | Context | 输入 tokens | 输出 tokens | 生成速度 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| 短中文回答，基线 | 16,384 | 未记录 | 47 | 47.43 tok/s | 通过；冷加载 2.31 s |
| 短中文回答，32K 第 1 次 | 32,768 | 未记录 | 63 | 46.39 tok/s | 通过；冷加载 2.50 s |
| 短中文回答，32K 第 2 次 | 32,768 | 未记录 | 84 | 46.08 tok/s | 通过；热运行 |
| 短中文回答，32K 第 3 次 | 32,768 | 未记录 | 82 | 46.70 tok/s | 通过；热运行 |
| 长上下文标记回忆 | 32,768 | 19,892 | 41 | 41.26 tok/s | 3 个标记都精确找回；prompt 评估 52.48 s |
| 短候选测试 | 65,536 | 未记录 | 96 | 46.15 tok/s | API 接受；含糊提示跑题并触及 96 token 输出上限 |
| 长上下文标记回忆 | 65,536 | 19,892 | 41 | 40.47 tok/s | 3 个标记都精确找回；prompt 评估 55.84 s |
| 三条消息回忆 | 32,768 | 95 | 15 | 48.10 tok/s | 找回 KITE-4821 与端口 11435 |
| Pi Bash 工具调用 | 32,768 | — | — | — | 通过；Pi 调 Bash 输出 TOOL_OK |

三次 32K 短回答平均 **46.39 tok/s**。与单次 16K 样本约差 2%，样本太少，可能只是测量波动。相同长提示在 32K 和 64K 都找回 3 个标记，但 64K 的 prompt 评估慢约 3.4 秒、生成约慢 0.8 tok/s，没有看到速度或回忆收益。因此当时选 32K：比原先 16K 多一倍会话空间，短回答速度未见明显损失。64K 可作为更长 session 的手动选项，但没有证据表明它自动提高准确性。

短任务生成 token/s 不含 prompt prefill 的完整等待时间。长 prompt 的 52–56 秒主要是输入评估，用户体验不能只看输出速度。Pi 状态栏百分比则按当前 session 的模型窗口计算；旧 session 可能仍显示旧的 8K。

## 长上下文回忆测试设计

测试构造 600 条编号中文日志，共 31,327 字符，在开头、中间、结尾分别放置唯一标记，输入评估为 19,892 tokens。32K 和 64K 测试都按顺序精确找回三个标记。另用三轮对话检查模型是否能回忆测试码和端口。

这只测试“给定提示中的少量标记查找”，不等于对任意对话、文件或 Pi 自动摘要后的完美记忆保证。自动压缩会概括或丢弃旧消息中的细节；重要事实应另行写入文档。

## 速度怎么读

Ollama 单次响应字段 eval_count 是生成 token 数，eval_duration 单位为纳秒：

    tokens_per_second = eval_count / (eval_duration / 1,000,000,000)

在生成结束后计算能看到这次请求的速度；模型空闲时无法从 /api/ps 读到“正在生成中的实时速度”。运行可复现脚本：

    python3 benchmark.py --contexts 16384 32768 65536 --runs 3 --long-recall

脚本逐条输出 JSON，包括 prompt 评估、生成速度、加载耗时和标记回忆情况。测试结果是本地请求，不上传 prompt。

## Ollama 历史推荐值与边界

默认使用 **32768 context**。如果 session 长度较短，可选 16K 节省缓存占用；若必须容纳更长原始历史，可在确认内存、prefill 等待和 Pi 两端配置后尝试 64K。不要仅因为架构卡写了 1M 就直接设置 1M。

模型加载配置、Ollama context slot 和 Pi 模型目录必须一致。改动后刷新 Pi 模型列表并开新 session，旧 session 可能沿用创建时的 context window。

## 相关错误记录

旧 Pi session 曾在约 7,991 / 8,192 token 时得到 Bash tool call 不完整 JSON 的 500。上下文逼近上限可能导致参数被截断，但仍需结合新错误日志复核。32K 新 session 的 Pi Bash 冒烟测试通过。其他错误、已修复问题和复现步骤见 [TROUBLESHOOTING.md](TROUBLESHOOTING.md)。

## 复现实验建议

要做下一轮优化，固定提示文本、输出上限、Ollama 版本和后台负载；每个 context 至少跑 5 次，分开报告冷启动/热运行、中位数、prompt prefill 和 decode tokens/s。长上下文需单独测任务正确率。当前三次样本不足以宣称 32K 是普遍最佳配置。


## MLX / oMLX：Qwen4 原生 Apple Silicon 测试（2026-12-06）

### 环境与部署

- 设备：Apple M1 Max，32 核 GPU，64 GB 统一内存；macOS 27.0.1。
- Runtime：oMLX 0.8.5 官方 macOS 26/27 应用，MLX Community `Qwen4-35B-A3B-4bit`（VLM 模型目录约 32.2 GB）。
- API：本机 `127.0.0.1:8000/v1`；Pi 注册为 `omlx-local/Qwen4-35B-A3B-4bit`，上下文 32,768、最大输出 2,048、thinking off。Pi 工具调用实测成功：单次 Bash 和连续两次独立 Bash 调用都返回预期的 printf 结果，Pi 均完成后续回答。
- oMLX 识别 Qwen4 VLM 架构和 SSD PLE 支持；该模型目录不含 MTP 预测头（`mtp_compatible=false`）。识图尚未通过 Pi 实测，本次性能表是文本任务。
- 加载报告模型估算 31.44 GB、实际常驻约 19–21 GB。下载模型后本机磁盘余量约 14 GB；此值是磁盘，不是内存。

### 短输出速度：三个热运行样本

提示固定为 45 tokens，输出上限 128 tokens，thinking off。每个配置 3 次；各请求均到达 128 token 上限（`finish_reason=length`）。

| 配置的 context | 三次 decode tok/s | 平均 | 中位数 |
| ---: | --- | ---: | ---: |
| 16K | 68.40, 69.57, 70.57 | 69.51 | 69.57 |
| 32K | 70.65, 59.70, 70.16 | 66.84 | 70.16 |
| 64K | 70.15, 67.90, 68.74 | 68.93 | 68.74 |

32K 的均值被单个 59.70 tok/s 样本拉低；中位数更接近其余两组。三组差距在这个短提示测试中不明显，不能据此说 context 越大越快或越慢。oMLX 的 1K 官方基准（75.6 tok/s）与这里提示、量化/运行状态不同，不是直接对照。

### 长上下文实测：变化日志中的精确查找

先清理各轮 prefix cache，再用不同内容的结构化日志填充提示；token 数取 oMLX tokenizer 的实际计数，任务是在末尾查找开头/中间/末尾唯一标记。

| Context 上限 | 输入 token | Prompt prefill | Prefill tok/s | 标记检索 | Decode tok/s |
| ---: | ---: | ---: | ---: | --- | ---: |
| 16K | 15,835 | 25.51 s | 620.62 | 精确 | 54.68 |
| 32K | 32,255 | 55.86 s | 577.38 | 精确 | 53.93 |
| 64K | 64,991 | 114.73 s | 566.47 | 精确 | 40.46 |

64K 能找回标记，但 prefill 等待约 115 秒，decode 约 40 tok/s；这组检索任务不能证明对任意代码或对话都有同等回忆能力。对 Pi Coding Agent，本机先推荐 32K：比 16K 多保留 session 空间，短输出速度无明显差异，而 64K 长输入延迟明显更高。遇到确实超过 32K 的材料再临时切 64K。

此前一版使用重复文本填充的探索性测试，在 32K 下模型没有正确输出标记；提示设计过于重复，后来改用内容多样的日志并清理缓存重测，16K/32K/64K 均成功。两套原始记录和测试脚本放在本仓库 `mlx-*-2026-12-06.jsonl` 与 `benchmark-omlx*.py`。

### 与此前 GGUF Ollama 的对照限制

本机先前 IQ2_XS GGUF + Ollama 的短回答实测为 44.2 tok/s；本轮 MLX 4bit 的短输出均值为 66.84–69.51 tok/s，表面约快 51–57%。但量化方法不同、请求与生成长度不同，也不是同一基准脚本的严格 A/B；只可作为本机试用线索，不能当作普遍加速比例。当前 MLX 工具调用通过一次简单 Bash 冒烟测试，尚未完成长时间编程任务、图像输入、并发或温度/内存压力测试。

## oMLX 独立复现脚本

官方 app 安装后使用 `./start-mlx-local.sh` 启动 loopback API。模型下载、context 切换和短输出测试：

    python3 benchmark-omlx.py --contexts 16384 32768 65536 --runs 3

结构化日志长上下文检索：

    python3 benchmark-omlx-long-realistic.py --contexts 16384 32768 65536

脚本从本机 `~/.omlx/local-test-api-key` 读取密钥，密钥不应复制进仓库。长上下文每轮需要约 2 分钟以上，期间避免同时跑另一个模型。详见 [部署说明](DEPLOYMENT.md) 和 [故障排查](TROUBLESHOOTING.md)。

## Splash-M1 + Unsloth UD-Q4_K_XL 本机记录

2026-12-06，Apple M1 Max 64GB。Splash-M1 1.7.6-m1，UD-Q4_K_XL GGUF，32K 上下文，DFlash2，INT8 KV。启动日志显示约 10.7GiB PLE 表留在 SSD，约 20.4GiB 路由专家驻留。

| 请求 | 输入 | 输出 | 首 token | 输出速度 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| 短中文段落 | 40 tokens | 61 tokens | 约 198 ms | 50.8 tok/s | 完成 |
| 彩色图片 | 98 tokens | 5 tokens | 约 331 ms | 45.4 tok/s | 左红右蓝正确 |
| 日文收据 OCR | 1,528 tokens | 102 tokens | 约 3.65 s | 94.4 tok/s | 小计 ¥3,965、税 ¥317、合计 ¥4,282 正确 |

收据预填充约 422 tok/s，DFlash2 草稿 143、接受 79 tokens。原社区 MLX 的 75.8 tok/s 冒烟结果只输出 4 tokens，不能直接与此处排名。早期 Pi 收据幻觉会话只传了图片路径文字，属于无效视觉对照。

## 质量、速度和并发吞吐的区别

本机实验把优化分成四类：

| 方向 | 代表做法 | 主要指标 |
| --- | --- | --- |
| 权重质量 | 4-bit、6-bit、混合精度、Dynamic GGUF | KLD、Top-1 一致率、困惑度、代码正确率、工具成功率、OCR 正确率 |
| 单请求效率 | Splash、Metal kernel、内存布局、KV cache | 首 token 延迟、prefill tok/s、decode tok/s |
| 投机解码 | MTP、RadixArk DFlash2 | 草稿 token 数、接受 token 数、每轮接受率、单请求 decode tok/s |
| 并发吞吐 | 1、2、4 路请求同时运行 | 总 tok/s、每请求 tok/s、平均延迟、内存和温度 |

6-bit 主要改变权重质量和占用，不能保证更快。Splash 和 DFlash2 主要改变推理效率，DFlash2 让草稿模型先猜多个 token，由主模型并行验证。多个请求同时运行时，总吞吐可能增加，但每个请求通常会分到更少的带宽和 KV cache，因此单请求速度与并发总吞吐必须分开记录。

文章中 M5 Pro 64GB 的 43.2 到 89.5 tok/s 是特定设备、6-bit 权重、Splash 和 DFlash2 组合的结果。它不能直接作为本机 M1 Max 的预期值。本机现已完成 MLX 4-bit 与 6-bit 的首轮同提示对照；并发测试仍待固定 1、2、4 路负载后补测。

## 当前 UD-Q4_K_XL 固定基线（2026-12-06）

本轮使用 Splash-M1 1.7.6-m1、unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL、32K context、reasoning_effort=none、temperature 0、最大输出 128–160 tokens。服务状态为 nominal，模型视觉接口已开启。

| 测试 | 输入 tokens | 输出 tokens | 请求耗时 | decode 估算 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| 中文解释第 1 次 | 51 | 105 | 2.289s | 约 45.9 tok/s | 完成 |
| 中文解释第 2 次 | 51 | 70 | 1.395s | 约 50.2 tok/s | 完成，命中 32 token prefix cache |
| 中文解释第 3 次 | 51 | 70 | 1.807s | 约 38.7 tok/s | 完成，命中 32 token prefix cache |
| Python 函数生成 | 45 | 135 | 1.524s | 约 88.6 tok/s | 代码和示例完整 |
| Bash tool-call | 181 | 30 | 0.683s | 约 43.9 tok/s | 返回合法 JSON：printf TOOL_BASELINE_OK |

这组请求的耗时包含 HTTP、prefill 和 decode，估算值使用输出 tokens 除以总请求耗时，因此只能作为端到端参考，不能替代服务内部 decode tok/s。中文三次平均端到端输出估算约 44.9 tok/s。工具调用没有执行命令，只验证模型生成的 tool-call JSON。

这组结果作为后续 6-bit A/B 的固定文本和工具基线。切换 6-bit 后保持提示词、输出上限、温度、思考设置、上下文和 DFlash2 不变，再比较相同字段。


## 视觉基线：UD-Q4_K_XL（2026-12-06）

使用 vision-benchmark/ 中的 5 张样本，Splash-M1、32K、关闭思考、每张图片最大输出 500 tokens。五张图都成功返回视觉分析，但全部达到 500 token 上限，因此这些耗时是完整请求耗时，不能当作纯 decode 速度。收据关键字段识别到小计 ¥3,965、外税 ¥317、合计 ¥4,282，Python 截图识别到 AttributeError: int 没有 capitalize() 方法。完整原始回答见 vision-benchmark/results/。


## Q4_K_XL 视觉基线

本机 Splash-M1 / UD-Q4_K_XL 已完成街景、日文收据、折线图、Python 报错截图和 Dashboard 的视觉冒烟测试。收据总计核对正确；Python 错误定位正确；UI 层级描述准确。截图转 HTML 仅生成结构骨架，长代码输出达到 token 上限。完整样本、限制和请求时间见 vision-benchmark/vision-report.md。图片与逐字输出留在本地，供 6-bit A/B 使用。

## MLX 4-bit / 6-bit 同口径首测（2026-12-06）

Apple M1 Max 64GB，Splash-M1 1.7.6-m1、RadixArk DFlash2 自动启用、32K、reasoning off、temperature 0；同一条 55-token 中文提示，每个模型三次、最多 128 输出 tokens。

| 模型 | Decode tok/s（三次） | 平均 | DFlash2 草拟 / 接受 | 内存状态 |
| --- | --- | ---: | ---: | --- |
| `mlx-community/Qwen4-35B-A3B-4bit` | 53.63 / 65.03 / 65.39 | **61.35** | 566 / 167 | normal，nominal，峰值约 23.0 GB |
| `mlx-community/Qwen4-35B-A3B-6bit` | 57.39 / 43.82 / 59.38 | **53.53** | 477 / 148 | warning，nominal，峰值约 31.8 GB |

这组 Q6 初测比 Q4 慢约 12.7%。它证明模型可以在当前 64GB Mac 上启动并完成短请求，但 memory pressure 为 warning；还需观察更长会话与实际 Agent 工作负载。该对照只比较同系列 MLX 量化，不等同于 Q4_K_XL GGUF 与 Q6 的格式对比，也不能据此比较质量高低。五张图片的 Q6 结果和逐项速度保存在本机 `vision-benchmark/results/q6-mlx-splashm1-1.7.6/`。


---

## 新增完整报告：oMLX 与 Splash-M1（2026-12-14）

以下为 M1 Max 上 Qwen4-35B-A3B 6-bit 的独立 A/B 记录。主要结论：Splash 热态单路 63.0 tok/s；oMLX 无 spec 为 48.4，DFlash2 为 44.2。长上下文中 Splash 完成到 64K，oMLX 8K 已触发内存节流；视觉和真实 Coding Agent 质量未测。

## oMLX 与 Splash-M1 本机对比记录

测试日期：2026-12-14；设备：MacBook Pro M1 Max，64 GB；所有实测均在本机完成。

### 部署与版本

- Splash-M1 保持原样：`1.7.7-m1`，独立 Python 3.13.15，端口 `8002`。目标文件是 `mlx-community/Qwen4-35B-A3B-6bit`（config 标注 affine/group 64、6-bit）；运行时加载日志显示权重按文件原精度、KV 为 int8、cached state 为 int8、activation 为 bf16。启动参数 `--max-context 512K`，默认 reasoning effort 为 `none`，`--max-cache-disk 0`。启动参数包含 `--draft-model .../qwen4-dflash2`，即现有配置已启用 DFlash2；因此额外的 Splash 开启推测解码配置 D 不适用。
- oMLX 使用独立目录 `~/Applications/omlx-native`、虚拟环境 `venv`、数据和 SSD cache 目录 `data`、端口 `8003`。安装版本元数据为 `0.8.6rc2`，源码固定在官方 main commit `d1fe085c990079a069573c0ea1e92b5176420a3a`。MLX `0.32.5`、mlx-lm `0.32.3.dev8`、mlx-vlm `0.8.1`。
- 官方 PR [#6203](https://github.com/jundot/omlx/pull/6203) 已于 2026-12-14 合并，merge commit `f6f8c5190d9ea068859af44e953794bfe49883f2`。官方最新 Release `v0.8.6rc2` 落后该 merge commit 4 个提交，不包含 PR；因此安装的是包含 PR 的 main 固定提交。PR 的 68–80% 指 8 请求批次的 sampled draft verification 计算耗时下降，不是端到端生成速度提升。
- 官方 DFlash 指南支持 `qwen4_moe` VLM，并推荐 `incoai/Qwen4-35B-A3B-DFlash2`。本机复用 Splash 已有的 `RadixArk/Qwen4-35B-A3B-Dflash2` checkpoint（约 754 MB），oMLX 日志将其识别为 DFlash2 并成功加载，草稿在加载时量化为 4-bit，block size 4。它与指南推荐的 Incoai 长上下文微调 checkpoint 不是同一个权重，结果应视为“RadixArk draft + oMLX”。
- oMLX 目标模型通过符号链接指向同一 Hugging Face 本地 snapshot，没有重复下载主权重；量化为 6-bit。两个引擎都运行原生本地后端，未将 Splash 作为 oMLX 外部后端。

### 性能结果

输入由目标模型 tokenizer 构造；温度 0、top-k 20、关闭 thinking。单路主性能请求生成 256 tokens；四路并发每路生成 128 tokens。prefill、decode 和 TTFT 优先使用服务端 usage 计数；内存峰值使用 macOS `footprint`，Swap 使用 `vm.swapusage`。oMLX 的首轮含模型加载时间，热态均值另外计算。历史 Splash 75.8 tok/s 是用户提供的旧数值，不当作本次基线。

| 配置 / 本机实测 | Decode tok/s | TTFT | Prefill tok/s | 相对 Splash 本次热态 decode | 备注 |
|---|---:|---:|---:|---:|---|
| A Splash 原配置，1K，热态 3 轮 | 63.0 | 1.57 s | 约 703（首轮估算，缓存会扰动） | 基线 | DFlash2 已开启；三轮分别 65.6、59.3、64.1 |
| B oMLX 原生 MLX，无 spec，1K，热态 3 轮 | 48.4 | 2.88 s | 368（均值） | -23.1% | 三轮 51.3、47.1、46.9 |
| C oMLX 原生 MLX + DFlash2，1K，热态 2 轮 | 44.2 | 3.31 s | 316（均值） | -29.8% | 热态 44.7、43.7；含首次加载的冷轮为 31.2 tok/s、TTFT 9.72 s |
| B，无 spec，四路并发 3 轮 | 19.3 tok/s 总吞吐 | — | — | — | 三轮总吞吐 21.84、18.78、17.30 tok/s |
| C，DFlash2，四路并发 3 轮 | 19.8 tok/s 总吞吐 | — | — | +2.5% vs B | 三轮 20.29、19.69、19.39；样本差异小，不能证明 PR 带来端到端提升 |

Splash 长上下文单路结果（每个长度三轮，除 64K 外）：

| 上下文 | Prefill tok/s | TTFT | Decode tok/s | 说明 |
|---:|---:|---:|---:|---|
| 1K | 703* | 1.57 s | 63.0 | `*` 由 prompt tokens / TTFT 估算，后两轮复用 prompt state，不能视为纯冷 prefill |
| 8K | 648 | 12.8 s | 52.8 | 3 轮 |
| 16K | 571 | 28.6 s | 49.8 | 3 轮 |
| 32K | 552 | 59.5 s | 47.2 | 3 轮 |
| 64K | 445 | 147 s | 40.7 | 只完成 1 轮；本机当时 Swap 6.1 GB、剩余约 1.1 GB，因此停止长测 |
| 128K | N/A | N/A | N/A | 未运行：64K 已耗时约 154 秒且系统 Swap 余量仅约 1 GB |

oMLX 单路 1K 的服务端 prefill/decode 来自模型 usage。oMLX 8K 首轮探索触发自适应内存节流：目标预留不足后 prefill chunk 从 2048 降到 32，服务端明确警告 prompt prefill 会显著变慢；该次请求被中止，不纳入数据。16K–128K 因此 N/A。模型加载后 macOS footprint 峰值约 29 GB（含 DFlash 时仍约 29 GB）；Splash Metal 进程 footprint 采样约 33 GB，采样峰值 35 GB。Swap 全程约 6.1 GB，测试未导致服务崩溃；系统开机已有较高 Swap 使用量。

oMLX DFlash 日志观察到的草稿接受率：单路约 71.5%、66.5%；并发样本约 50%–74%。这些是日志可见样本，不代表所有请求的稳态总体接受率。Splash 日志给出约 3–6 token/cycle，但未记录可直接比较的 DFlash 接受率。

缓存复用：oMLX DFlash 固定 1K 前缀的多轮测试，首轮 0 cached tokens，后两轮分别命中 1042/1074 tokens，TTFT 约 0.45/0.16 秒。Splash 的既有日志有 38K–45K 多轮上下文复用记录（例如 38,489 token 输入复用 38,208 token；45,223 输入复用 45,184 token）。由于两引擎缓存配置、请求历史和 SSD cache 策略不同，这不能构成严格缓存命中率胜负结论。

### 输出质量与功能覆盖

已完成的自动检查仅覆盖相同合成运维规则问答：Splash 与 oMLX 三种配置都能复述“追加式日志、30 秒租约续期、重试保留幂等 key、记录耗时/重试/cache 状态”；oMLX 与 DFlash 输出内容未见明显事实冲突。该测试不是代码任务，不能据此声称 coding 质量等价。

代码生成正确率、bug 修复、真实 Coding Agent tool calling、128K 信息召回和图片 OCR/理解：本次 N/A。模型接口报告 vision 支持，但没有使用固定图像基准，也没有执行隔离工作树测试套件或真实 Agent tool loop。长上下文 64K 以上覆盖受本机资源压力限制。DFlash 输出质量未发现明显偏差，但本次样本量不足以评估长尾风险。

### 结论

1. 在当前 M1 Max、该模型和 oMLX 现有 PLE SSD offload 配置下，oMLX 单路没有比 Splash 快：无 spec 热态约慢 23%，DFlash 热态约慢 30%。oMLX 日志提示模型 48.3GB 常驻估算超出内存预算，将 PLE 强制放 SSD，并预估 decode 约慢 2.5 倍；这是本机实测差异的重要原因。
2. 本机未测得单路突破 100 tok/s；Splash 热态均值约 63 tok/s，oMLX 无 spec 约 48 tok/s，DFlash 约 44 tok/s。
3. DFlash 单路热态比 oMLX 无 spec 低约 8.8%；四路并发只高约 2.5%，落在测试波动内。PR 的验证核加速没有转化为本次可证明的端到端收益。
4. oMLX 短前缀缓存复用清楚可见；Splash 已有更长上下文的复用日志。缺少同一前缀、同一 cache 清空状态的对照，无法判定哪一个总体更好。oMLX 8K 预填充已触发内存节流，长上下文优势本次未能验证。
5. 当前小型问答没有明显质量下降；代码、tool call 和视觉质量仍未比较。模型与量化一致，但上下文调度、缓存、采样 API 和 DFlash draft checkpoint 并非完全相同。
6. 对日常 Coding Agent，按本次速度、TTFT 和已验证的 Splash 长上下文表现，Splash-M1 暂时更适合作主后端。oMLX 的 DFlash2 批处理和 SSD prefix cache 值得在降低 PLE 内存占用或用更短 context 限制后继续复测。

### 环境恢复与文件

测试期间未修改 Splash plist 或 Agent 默认模型。测试结束后 Splash LaunchAgent 已按原 plist 恢复；oMLX 服务已停止释放内存，保留独立虚拟环境、权重链接、DFlash 配置和端口 8003 的启动脚本。

- 原始请求数据：`benchmark-results.jsonl`
- 请求脚本：`benchmark_runner.py`
- oMLX 独立启动脚本：`~/Applications/omlx-native/start-omlx.sh`
- Splash 启动方式：`launchctl kickstart gui/$(id -u)/com.iamcheyan.splash-qwen4-q6` 或原 plist `bootstrap`


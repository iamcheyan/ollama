# Qwen4 6-bit 升级与 A/B 测试计划

## 当前基线（2026-12-06）

| 项目 | 当前值 |
| --- | --- |
| 设备 | Apple M1 Max，64 GB 统一内存 |
| 当前引擎 | Splash-M1 1.7.6-m1 |
| 当前模型 | unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL |
| 当前上下文 | 32,768 tokens |
| Pi 最大输出 | 16,384 tokens |
| 思考模式 | 关闭（reasoning_effort=none） |
| 输入能力 | 文本和图片，单次最多 4 张图片，单图最大 2048×2048 |
| 当前服务 | 127.0.0.1:8002，状态 nominal，服务在线 |
| 已有短文本数据 | XL 短中文约 50.8 tok/s，输出约 60 tokens |
| 已有视觉数据 | 图片颜色识别约 45.4 tok/s，日文收据 OCR 约 94.4 tok/s，输出 102 tokens |
| 已有 OCR 数据 | 收据 prefill 约 422 tok/s，DFlash2 草稿 143 tokens，接受 79 tokens |
| 历史 4-bit 参照 | 社区 MLX 4bit 曾有 75.8 tok/s 冒烟样本，但只输出 4 tokens，不能直接排名 |
| 512K 实验边界 | 400,048 token 请求未完成，温度变为 fair，服务随后退出 |

当前 XL 是视觉和质量优先基线。上面的速度样本来自不同输入，不能互相当作严格排名。

## 6-bit 切换前准备

1. 固定当前 XL 版本的模型名、引擎版本、DFlash2、上下文、输出上限、思考设置和测试提示。
2. 确认 6-bit 权重的实际格式、模型卡、文件大小、视觉支持和 Splash-M1 兼容性。
3. 检查磁盘和统一内存余量。6-bit 可能比当前 XL 需要更多内存，必须保留回滚空间。
4. 保存当前 Pi 配置和启动命令。6-bit 启动失败时恢复 XL，不改动当前可用入口。
5. 记录冷启动时间、模型加载日志、权重驻留、PLE 表、KV cache 格式和温度状态。

## 两套版本必须固定的条件

- 同一台 M1 Max、同一个 macOS 和 Splash-M1 版本
- 同一个 DFlash2 草稿模型和相同的 speculative decoding 设置
- 同一个上下文上限，先用 32K，再单独测 64K
- 同一个 reasoning_effort=none 设置
- 相同的温度、top-p、top-k 和重复惩罚
- 相同的最大输出长度
- 每项至少重复 3 次，报告均值和中位数
- 记录冷启动和热运行，避免混在一起

## 必测指标

### 速度

- 模型加载时间
- 首 token 延迟（TTFT）
- Prompt prefill tok/s
- Decode tok/s
- 完整请求耗时
- DFlash2 草稿 token 数、接受 token 数和接受率

### 内存和稳定性

- 权重加载后的内存占用
- KV cache 格式和占用
- PLE 或 SSD 映射大小
- 运行时可用磁盘
- macOS memory pressure
- GPU 温度状态
- 连续 10 次请求是否保持在线
- 发生错误时保存完整日志和请求上下文

### 文本质量

- 中文问答事实保持
- 中英文代码生成
- 代码修改和修复
- 长文本标记检索
- 结构化 JSON 输出
- 长回答是否提前截断
- 相同提示下 4-bit、XL 和 6-bit 的人工盲评

### Agent 能力

- 单次 Bash 工具调用成功率
- 连续两次工具调用成功率
- 读取文件、修改文件、运行命令的完整链路
- 错误恢复和重试行为
- 工具 JSON 是否完整
- 2 路和 4 路并发时的工具调用成功率

### 视觉能力

- 简单颜色和位置识别
- 日文收据 OCR
- 表格截图读取
- 代码截图读取
- 多图输入
- 图片 prefill、TTFT 和 decode tok/s
- OCR 数字、金额和日期的逐字段准确率

## 并发测试

并发结果要同时报告总吞吐和每个请求速度。测试 1、2、4 路相同请求，并记录总生成 token 数、总耗时、总吞吐、每个请求 tok/s、每个请求平均延迟和 P95 延迟、首 token 延迟、内存、温度与服务是否持续在线。

一个请求 90 tok/s，不代表四个请求各自仍是 90 tok/s。并发可能提高总吞吐，也可能只是把固定带宽分摊给多个请求。

## 长上下文阶梯

不要直接再次运行 400K 压测。按 32K、64K、128K、256K 逐档测试，每一档做唯一标记检索，并记录 prefill 等待、回忆正确率、温度和进程存活。只有前一档稳定，才进入后一档。512K 作为最后的实验档位。

## 结果判定

6-bit 值得切换的条件是代码、工具调用或 OCR 质量有可重复提升，内存仍给 macOS、Pi 和 KV cache 留出余量，单请求速度下降在可接受范围，视觉能力和 DFlash2 仍可用，32K 长上下文和连续工具链保持稳定。

如果 6-bit 质量提升不明显，而速度和内存成本明显增加，继续使用当前 XL。最终选择按任务分配：质量优先、速度优先、视觉优先和并发优先分别记录。

## 交付结果

完成后更新 BENCHMARKS.md、COMPARISON.md、QUANTIZATION.md、DEPLOYMENT.md、TROUBLESHOOTING.md 和网站首页。


## 2026-12-06 同口径 MLX Q4 基线

为区分量化位宽与文件格式差异，补测了与目标 6-bit 同属 mlx-community MLX 格式的 4-bit 权重；使用 Splash-M1 1.7.6-m1、自动匹配的 RadixArk DFlash2、32K 上下文、reasoning off、temperature 0。

- 固定短答提示：解释量化位宽对质量、内存、生成速度的影响；每次 55 prompt tokens。
- 三次 decode：53.63、65.03、65.39 tok/s，平均 **61.35 tok/s**；输出分别 94、102、96 tokens。
- 视觉复测使用报告里的同一组街景、收据、图表、Python 报错和 Dashboard 图片及相同提示。收据金额核对正确；图表趋势、报错类型/行号和 Dashboard 布局均识别到。街景中部分数量仍是估计。
- DFlash2 三次短答共草拟 566、接受 167 tokens；请求期间内存状态 normal、温度 nominal，模型实际分配峰值约 23.0 GB。
- 原始 API 输出保存在本机 vision-benchmark/results/q4-mlx-splashm1-1.7.6/。

后续 Q6 尽量沿用相同提示、上下文、推理设置和图片。Splash 1.7.7 官方构建在本机启动时报告要求 Apple GPU family 9（M3 或更新），因此本机对照使用兼容 M1 的 Splash-M1 1.7.6-m1；这与参考文章的 M5 Pro / Splash 1.7.7 环境不同。

## 2026-12-06 同口径 MLX Q6 初测

已下载并试跑 `mlx-community/Qwen4-35B-A3B-6bit`。运行环境：Apple M1 Max 64GB、Splash-M1 1.7.6-m1、自动匹配 RadixArk DFlash2、32K context、reasoning off、temperature 0。短文本提示与上面的 Q4 MLX 基线相同，prompt 55 tokens，每轮最多生成 128 tokens。

| 测试 | 输出 tokens | 请求耗时 | decode tok/s |
| --- | ---: | ---: | ---: |
| 短答第 1 次 | 82 | 1.813s | 57.39 |
| 短答第 2 次 | 80 | 2.003s | 43.82 |
| 短答第 3 次 | 82 | 1.573s | 59.38 |
| **平均** | **81.3** | — | **53.53** |

对照同属 MLX 的 4-bit 平均 61.35 tok/s，Q6 这三次约慢 **12.7%**。样本只有三轮，是初测，不足以代表长时间负载。DFlash2 三轮共草拟 477、接受 148 tokens（约 31% 接受率）。

同一组五张图片也完成初测：街景 96 tokens / 4.46s，收据 64 / 4.56s，图表 77 / 5.07s，Python 报错 79 / 2.54s，Dashboard 116 / 5.97s。收据仍正确识别 ¥3,965 + ¥317 = ¥4,282；Python 截图仍定位到第 3 行 `AttributeError`；其余图片也返回对应内容。视觉回答长度不同，图片请求总耗时包含图像预处理和 prompt prefill，不能仅用总耗时比较解码速度；逐张原始结果见 `vision-benchmark/results/q6-mlx-splashm1-1.7.6/`。

内存是本次的重要限制：运行期间 macOS memory pressure 一直为 `warning`，但温度状态保持 `nominal`，服务未掉线；Splash 状态中的模型峰值分配约 31.8 GB（十进制）。因此目前只能说 Q6 在本机可运行且能完成短文本/图片请求，不能据此断言质量显著胜过 Q4。Pi 的 Splash 入口已切到 Q6，32K 和图片输入设置保留。

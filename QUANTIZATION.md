# Qwen4 35B-A3B 量化版本对比

## 为什么同样是 Q4，能力可能不同

Qwen4-35B-A3B 的模型规模、推理引擎和量化权重是三个不同变量。`Q4` 只表示大致的位宽，不能说明每个张量使用的精度、分组方式、路由器处理方式、共享专家精度或量化误差。

社区评测显示，标准统一精度量化和混合精度量化可能产生明显质量差异。Unsloth 的公开评测把多个版本与 BF16 参考模型比较，使用了 KLD、Top-1 一致率、困惑度和任务准确率。下表是 Unsloth 的外部评测数据，测试集、脚本和硬件与本机实验不同，不能直接当成 Pi Coding Agent 成功率。表中的标准 MLX 4bit 是 Unsloth 测试的 mlx_lm.convert -q 产物，尚未证实与本机 mlx-community 文件逐字节相同，因此不能把它的质量分数直接算在本机旧权重上。

| 版本 | 约占用 | Mean KLD | Top-1 一致率 | 相对 BF16 PPL |
| --- | ---: | ---: | ---: | ---: |
| 标准 mlx_lm.convert -q 4bit（Unsloth 测试样本） | 31.3 GB | 0.3356 | 79.44% | +21.04% |
| Unsloth MLX 4bit 混合精度 | 34.0 GB | 0.0432 | 92.80% | +3.94% |
| Unsloth UD-Q4_K_M GGUF | 34.6 GB | 0.0387 | 93.20% | +3.59% |
| Unsloth UD-Q4_K_XL GGUF | 35.6 GB | 0.0375 | 93.20% | +3.49% |

来源：[Unsloth Qwen4 量化评测](https://unsloth.ai/docs/models/qwen4)。

## 版本和能力取舍

| 版本 | 视觉输入 | MTP / 推测解码 | 适合方向 | 本机状态 |
| --- | --- | --- | --- | --- |
| `mlx-community/Qwen4-35B-A3B-4bit` | 支持 | Splash-M1 配套 DFlash2 | 图片、快速体验 | 原版本，Pi 图片识别已验证 |
| `mlx-community/Qwen4-35B-A3B-6bit` | 支持 | Splash-M1 自动选择 RadixArk DFlash2 | 质量与速度折中试用 | 已下载；Pi 当前试用，首测 53.53 tok/s、memory pressure warning |
| `unsloth/Qwen4-35B-A3B-MLX-4bit` | Unsloth 指南标为纯文本 | 不含 MTP 头 | 文本和代码质量 | 尚未在本机部署 |
| `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M` | 支持 | 配套推测解码 | 图片、代码和 Agent | 尚未在本机部署 |
| `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` | 支持 | 配套推测解码 | 64GB Mac 上优先质量 | 当前使用，收据 OCR 已验证 |

Splash-M1 曾从社区 MLX 4bit 切换到 Unsloth UD-Q4_K_XL GGUF；本轮又加载社区 MLX 6bit 做同口径对照。Q6 可运行并支持视觉输入，但当前短答平均 53.53 tok/s、macOS memory pressure 为 warning。Pi 的 Splash 入口当前指向 Q6 试用配置；详细结果见下文和 `SIX_BIT_PLAN.md`。

## Q3 也不能只看位宽

Unsloth 的 Qwen4 量化表中，部分 Dynamic Q3 版本在它们的准确率测试里接近 BF16。这个结论只适用于指定测试集，不能写成所有任务的固定“损失低于 1%”。对于代码、工具调用、OCR、长上下文和中文任务，应该分别做任务级 A/B。

## 对这台 M1 Max 64GB 的建议

1. 日常稳定运行可继续使用已有的 oMLX 4bit 或 UD-Q4_K_XL 路线；Splash MLX Q6 目前是试用配置，不应仅凭位宽认为质量更好。
2. 同口径短答中，MLX 4bit 为 61.35 tok/s，MLX 6bit 为 53.53 tok/s；Q6 运行时 memory pressure 为 warning。
3. 若要决定是否长期使用 Q6，还需用相同提示盲评代码、工具调用、OCR 和长文本，并观察持续会话内存。
4. 其他量化版本继续固定相同提示、上下文和输出上限，分别记录速度、首 token 延迟、工具成功率、图片识别和长文本检索。

## 相关资源

- [标准 MLX 4bit](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit)
- [Unsloth MLX 4bit](https://huggingface.co/unsloth/Qwen4-35B-A3B-MLX-4bit)
- [Unsloth Dynamic GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
- [Unsloth Dynamic 量化技术](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs)
- [社区基准汇总](https://github.com/lifeidle/Qwen4-35B-A3B-Benchmarks)

## 本机切换记录（2026-12-06）

同一台 M1 Max、64GB Mac 上，Splash-M1 从社区 MLX 4bit 切换至 Unsloth UD-Q4_K_XL。当前 Pi 配置为 32K 上下文、16K 最大输出、图片输入开启。

| 指标 | 社区 MLX 4bit | Unsloth UD-Q4_K_XL |
| --- | --- | --- |
| 速度 | 75.8 tok/s，输出 4 tokens | 50.8 tok/s，短文本输出约 60 tokens；收据图片输出约 94.4 tok/s，输出 102 tokens |
| 彩色图片 | 左红右蓝正确 | 左红右蓝正确 |
| 日文收据 | 未完成同口径视觉测试 | 小计 ¥3,965、税 ¥317、合计 ¥4,282 正确 |
| 推测解码 | DFlash2 | DFlash2，收据请求草稿 143、接受 79 tokens |
| 上下文 | 曾设为 512K，400K 请求未完成 | 当前 32K |

两次速度请求的提示、输出长度和缓存条件不同，不能直接排速度名次。早期收据会话只传了图片路径文字，导致幻觉回答，不能作为社区 MLX 权重的视觉质量结果。

## 这类优化分别优化什么
本地模型优化通常分成四个方向，目标不同，不能把它们都叫作让模型更聪明。
| 优化方向 | 主要改变 | 可能得到的结果 | 代价或边界 |
| --- | --- | --- | --- |
| 权重量化 | 4-bit、6-bit、混合精度、Dynamic GGUF | 输出更接近或偏离 BF16，影响代码、工具调用、OCR 和视觉质量 | 位数越高通常越占内存，速度不一定更快 |
| 推理引擎 | oMLX、Splash、Kapitsa 的 Metal kernel、内存布局和调度 | 同一份权重的 prefill、decode、首 token 延迟可能变化 | 需要适配具体芯片、模型结构和权重格式 |
| 投机解码 | MTP、DFlash2 等草稿模型先猜，主模型批量验证 | 单请求每轮可以接受多个 token，提高 decode tok/s | 草稿猜错时收益下降，输出质量由主模型验证结果决定 |
| 上下文与缓存 | KV cache、prefix cache、SSD PLE、上下文窗口 | 长对话重复前缀可以更快，能容纳更多历史 | 更大窗口会增加内存和 prefill 等待，不能自动增强模型能力 |
### 精度和速度不是同一条轴

6-bit 主要解决权重质量和内存之间的取舍。它可能让回答更接近 BF16，但不会自动让模型拥有更多知识，也不会自动提高推理速度。

Splash 和 DFlash2 主要解决推理速度。它们不会重新训练模型，也不会把 4-bit 权重变成 6-bit。DFlash2 先生成候选 token，主模型并行验证，验证通过的多个 token 才会被保留。输出仍然由主模型决定。
### 单请求速度和并发吞吐也不同

单请求 decode tok/s 通常表示一个请求生成答案时的速度。并发吞吐表示同时处理多个请求时，单位时间完成的总 token 数。投机解码可以提高单请求速度，也可能提高总吞吐，但不是同一个请求同时变成多个独立任务。

多个 Pi session 或 API 请求并发时，内存、KV cache 和带宽会被共享。常见结果是总吞吐上升，每个请求的延迟和单请求速度下降。需要分别记录：

- 单请求 decode tok/s
- 首 token 延迟和 prompt prefill tok/s
- 2 路、4 路并发的总 tok/s
- 每个请求的平均延迟
- 工具调用成功率和回答质量

因此，文章中的 43.2 到 89.5 tok/s 说明它在同一台 M5 Pro 上完成了一次引擎和投机解码优化。它不能直接推导出本机 M1 Max 也会达到 89.5 tok/s。本机 MLX 4bit / 6bit 的第一轮同提示测试已完成，Q6 约慢 12.7%；并发数据仍待统一测试。

## 质量和速度的优化边界

6-bit 量化主要提高权重保真度，让输出更接近 BF16，代价是更大的权重和更高的内存压力。它不会自动增加模型知识，也不会保证 decode 更快。

Splash 这类专用 C++/Metal 引擎主要优化 kernel、内存访问、缓存和调度。DFlash2 属于投机解码，草稿模型先猜多个 token，主模型批量验证，接受的 token 越多，单请求 decode 越快。它不会改变主模型最终验证后的 token。

单请求速度和并发吞吐要分开测。一个请求达到 90 tok/s，不代表四个并发任务都能各自达到 90 tok/s。并发时应同时报告总 tok/s、每请求 tok/s、首 token 延迟、内存、温度和工具调用成功率。

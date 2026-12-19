# 模型说明与能力边界

## 模型组成

本轮以 Qwen4-35B-A3B 为共同架构，涉及社区 MLX 4bit、Kapitsa 的 Nace MLX 4bit 和 AtomicChat GGUF。历史 Ollama 运行对象是 AtomicChat 发布的 Qwen4-35B-A3B-Uncensored GGUF，本机选用 AD-IQ2_XS 量化文件，以 qwen4-35b-a3b-uncensored:latest 加载。

Qwen 官方模型卡描述 Qwen4-35B-A3B 为多模态混合专家（MoE）：35B 是专家参数总量，每个 token 激活约 3B 专家参数；卡片还列出 20B n-gram embedding 与 2B MTP。这不是每一步完整运算 35B 的稠密模型，也不应简单相加称作常规稠密参数量。官方架构标注 1,048,576 token 上下文上限；这是架构值，不是本机验证设置。

- [官方基础模型](https://huggingface.co/Qwen/Qwen4-35B-A3B)
- [AtomicChat GGUF 发布](https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-GGUF)

## 历史 GGUF 文件与量化

| 文件 | 用途 | 大小 |
| --- | --- | ---: |
| Qwen4-35B-A3B-Uncensored-AD-IQ2_XS.gguf | 主要权重 | 24,229,947,680 bytes（约 24.23 GB） |
| mmproj-Qwen4-35B-A3B-F16.gguf | 图像视觉投影器 | 899,283,104 bytes（约 0.90 GB） |

下载脚本校验 SHA-256。大文件不进入 Git。IQ2_XS 是低比特量化，会带来精度损失，不能等同 BF16/FP16；不同量化质量应使用相同任务比较。

## 量化版本

不同 Q4 权重不能视为同一个模型。标准 MLX 4bit、Unsloth 混合精度 MLX 4bit、Unsloth Dynamic GGUF 在外部质量评测中出现明显差异。详细数据、适用场景和下载地址见 [量化质量对比](QUANTIZATION.md)。

## “Uncensored”意味着什么

这是发布者给该版本的名称与定位，不是行为保证。模型仍可能拒答、误答或在不同任务上表现不一致。上游有限样本测评不能证明所有提示都“零拒绝”。

## 上下文与记忆

历史 Ollama 与 Pi 配置为 **32,768 token**。oMLX 日常为 32K，Splash-M1 已配置到 512K；已完成的检索范围看[基准对比](BENCHMARKS.md)。窗口计入系统提示、聊天历史、工具定义和结果、本轮输入与生成内容。Pi 到达自动压缩阈值时会摘要旧消息来腾出空间，被摘要或丢弃的细节可能无法准确回忆。更大窗口有助于保留更长的原文，但不是永久记忆。重要事实应写入文档；调配置后开新 session，旧 session 可能沿用创建时的窗口。

本机对比见 [基准记录](BENCHMARKS.md)。32K 是目前兼顾余量和实测性能的默认，不是所有设备的通用最优值。

## 视觉能力状态

基础模型支持图像输入，上游 GGUF 提供 F16 projector。历史 Ollama 下载过 projector，Pi 的该 provider 配置为文本输入，**端到端识图尚未验证**。

## 采样参考

官方卡针对非思考模式列出 temperature 0.7、top_p 0.80、top_k 20、min_p 0、presence_penalty 1.5、repetition_penalty 1.0。后端支持和映射各异；这不是已验证的通用最优组合。官方也提醒降低思考强度可能增加错误或重试。

## 许可

AtomicChat 模型卡将该发布标记为 Apache-2.0。复用或再发布前请核对上游最新许可与归属要求。权重和 projector 仅本地保存，本仓库不镜像模型。



## Muse Glimmer 1.5（2026-12-19 本机部署状态）

Meta 已发布约 30B dense 多模态模型，Apache 2.0，并提供 INT4 权重、DFlash-2 草稿模型和官方 `muse-inference`。[Meta 发布说明](https://research.meta.ai/blog/muse-glimmer-1-5)

本机 M1 Max 64GB 安装了 `muse-inference 0.1.0rc6` 与官方 Apple Silicon `metal-int4-text` 变体；权重约 15GB，服务配置为 128K 上限、端口 8004、单并发，DFlash-2 开启。安装完成，但尚未加载运行模型做推理，因此速度、长上下文稳定性和输出质量均为 **N/A**。

重要限制：当前 Mac 变体是 text-only，不含视觉编码器。不能用这份下载验证 Glimmer 1.5 的图片或视频能力。Meta 的 1M KV 内存估算和其他芯片速度数字也不是 M1 Max 实测。官方引擎说明见 [muse-inference](https://github.com/meta-models/muse-inference)。

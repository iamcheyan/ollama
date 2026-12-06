# Qwen4 35B-A3B 量化版本对比

## 为什么同样是 Q4，能力可能不同

Qwen4-35B-A3B 的模型规模、推理引擎和量化权重是三个不同变量。`Q4` 只表示大致的位宽，不能说明每个张量使用的精度、分组方式、路由器处理方式、共享专家精度或量化误差。

社区评测显示，标准统一精度量化和混合精度量化可能产生明显质量差异。Unsloth 的公开评测把多个版本与 BF16 参考模型比较，使用了 KLD、Top-1 一致率、困惑度和任务准确率。下表是 Unsloth 的外部评测数据，测试集、脚本和硬件与本机实验不同，不能直接当成 Pi Coding Agent 成功率。

| 版本 | 约占用 | Mean KLD | Top-1 一致率 | 相对 BF16 PPL |
| --- | ---: | ---: | ---: | ---: |
| 标准 MLX 4bit | 31.3 GB | 0.3356 | 79.44% | +21.04% |
| Unsloth MLX 4bit 混合精度 | 34.0 GB | 0.0432 | 92.80% | +3.94% |
| Unsloth UD-Q4_K_M GGUF | 34.6 GB | 0.0387 | 93.20% | +3.59% |
| Unsloth UD-Q4_K_XL GGUF | 35.6 GB | 0.0375 | 93.20% | +3.49% |

来源：[Unsloth Qwen4 量化评测](https://unsloth.ai/docs/models/qwen4)。

## 版本和能力取舍

| 版本 | 视觉输入 | MTP / 推测解码 | 适合方向 | 本机状态 |
| --- | --- | --- | --- | --- |
| `mlx-community/Qwen4-35B-A3B-4bit` | 支持 | Splash-M1 配套 DFlash2 | 图片、快速体验 | 当前 Splash-M1 正在使用，Pi 图片识别已验证 |
| `unsloth/Qwen4-35B-A3B-MLX-4bit` | 模型卡标为纯文本 | 不含 MTP 头 | 文本和代码质量 | 尚未在本机部署 |
| `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M` | 支持 | 配套推测解码 | 图片、代码和 Agent | 尚未在本机部署 |
| `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` | 支持 | 配套推测解码 | 64GB Mac 上优先质量 | 尚未在本机部署 |

当前 Splash-M1 使用的是 `mlx-community` 版本。它已经通过 Pi 的图片识别实测，但这次没有把它与 Unsloth 版本在同一套任务上做质量 A/B。Unsloth MLX 版本的模型卡定位为纯文本，因此不能直接替代当前视觉路线。GGUF 版本更适合后续测试视觉和 Agent 的统一路线。

## Q3 也不能只看位宽

Unsloth 的 Qwen4 量化表中，部分 Dynamic Q3 版本在它们的准确率测试里接近 BF16。这个结论只适用于指定测试集，不能写成所有任务的固定“损失低于 1%”。对于代码、工具调用、OCR、长上下文和中文任务，应该分别做任务级 A/B。

## 对这台 M1 Max 64GB 的建议

1. 保留当前 Splash-M1 作为视觉和速度基线。
2. 优先测试 `UD-Q4_K_M GGUF`，因为它同时保留视觉能力并使用 Dynamic 混合精度。
3. 如果主要做文本和代码，再测试 Unsloth MLX 4bit。
4. 如果磁盘和内存余量允许，再比较 `UD-Q4_K_XL`。
5. 所有版本固定相同提示、相同上下文、相同输出上限，分别记录速度、首 token 延迟、工具成功率、图片识别和长文本检索。

## 相关资源

- [标准 MLX 4bit](https://huggingface.co/mlx-community/Qwen4-35B-A3B-4bit)
- [Unsloth MLX 4bit](https://huggingface.co/unsloth/Qwen4-35B-A3B-MLX-4bit)
- [Unsloth Dynamic GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)
- [Unsloth Dynamic 量化技术](https://unsloth.ai/docs/basics/dynamic-3.0-ggufs)
- [社区基准汇总](https://github.com/lifeidle/Qwen4-35B-A3B-Benchmarks)

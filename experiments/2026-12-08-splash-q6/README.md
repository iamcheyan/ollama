# Q6 / DFlash2 优化调查（2026-12-08–09）

设备：M1 Max 32 核 GPU、64GB。目标是在保留 MLX Q6、视觉输入和 512K 配置的前提下，寻找可复现的提速。

## MTP 更新与当前路线

Qwen 官方在 12 月 7 日的 `e45bb952` 更新 MTP 权重，之后还有 `c93e56b8`。Unsloth `400b9113` 同步 GGUF 更新。

当前服务使用社区 MLX Q6 + RadixArk DFlash2 独立草稿，不是 llama.cpp 的内置 MTP 路线。不能把 `--spec-type draft-mtp --spec-draft-n-max 2` 加到 Splash 启动命令，也没有证据说明替换内置 MTP 会加速当前 DFlash2。社区 Q6 仓库查询时仍为本机的 `019909c5`。

Unsloth 的 `MTP/graft_mtp.py` 可以在 SHA-256 校验前后文件完全匹配时只修补旧 GGUF 的 MTP 字节，所以“旧 GGUF 必须全部重下”并不准确。该脚本不适用于当前 MLX Q6。独立 MTP GGUF 也可用于支持它的 llama.cpp。后续若比较这条路线，需要另备 GGUF 主权重和相应视觉投影，不能当作同一 MLX Q6 配置的直接升级。

## 方法

`benchmark.py` 经本地流式 API 顺序提交 Python LRU、TypeScript retry、中文性能概念解释三种固定提示。temperature=0、reasoning_effort=none、最多 384 输出 tokens，记录首正文延迟、服务端 decode 统计差值、草稿接受数、PLE 读盘字节和内存/温度。原始输出与使用量见 `results.jsonl`。

`uncontended=true` 仅表示这次请求期间该 Splash 实例没有其他 API 请求，不代表整机 GPU 没有别的负载。所有样本达到输出上限，因此是固定长度吞吐测试，不是完整代码正确性或模型质量评测。`--verify-rows auto` 下即使 greedy 也可能产生不同输出，不能把短样本差异完全归因于单项参数。

## 已完成结果

以下为每种任务 decode tok/s 算术均值，各行按测试先后顺序排列：

| 设置 | 每任务次数 | Python | TypeScript | 中文 |
| --- | ---: | ---: | ---: | ---: |
| 1.7.7-m1，PLE auto（约267MiB） | 2 | 87.94 | 87.65 | 60.01 |
| 1.7.7-m1，PLE 1GiB，首组 | 2 | 98.45 | 92.90 | 59.70 |
| 同配置补测 | 1 | 115.29 | 101.49 | 65.93 |
| 1.7.7-m1.1，PLE 1GiB | 3 | 21.36 | 16.95 | 11.45 |
| 回退1.7.7-m1，仍为PLE 1GiB | 2 | 14.16 | 12.10 | 8.93 |
| 恢复原配置1.7.7-m1，PLE auto | 1 | 97.49 | 99.35 | 64.63 |

1GiB 缓存首组代码样本约提高 12% 和 6%，中文约持平；缺少交错 ABBA 和同负载复测，暂不能判定稳定收益。后半段新版显著变慢，但回退旧版后仍慢，因此不能把新版判为性能回归。期间观察到 Apple 本地推理服务和其他 GPU 相关进程活动，但未测得 GPU 归属和占用，原因尚未确定。各组内存压力均为 normal；温度记录 nominal/fair。

新版发布说明也表明，64GB M1 Max 的默认配置速度基本持平，其主要修复针对 32GB 机器的内存驻留与专家分块。

最终恢复 auto 缓存并重启后，速度恢复至代码约97–99 tok/s、中文约65 tok/s。这个现象同样不能排除 PLE 1GiB 配置或重启状态的影响；没有隔离整机负载、没有重新交错重复之前，不能确认慢速原因。

## 当前决定

恢复 `1.7.7-m1 + PLE auto`，保留 Q6、DFlash2、512K、关闭思考、launchd 常驻。没有替换模型权重。新版包已校验并保留本地，但不作为当前默认。

下一次复测应固定整机负载，采用 auto/1GiB/1GiB/auto 的交错顺序，分开冷启动、热缓存、长输入和代码正确性。若1GiB稳定获益，再修改仓库安装脚本和默认配置。此轮不宣称30%–40%提速。

## 来源

- [Qwen 提交记录](https://huggingface.co/Qwen/Qwen4-35B-A3B/commits/main)
- [Unsloth MTP 用法、独立权重与修补脚本说明](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/main/MTP/README.md)
- [社区 MLX Q6 提交记录](https://huggingface.co/mlx-community/Qwen4-35B-A3B-6bit/commits/main)
- [RadixArk DFlash2 模型卡](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)
- [Splash-M1 1.7.7-m1.1 发布说明](https://github.com/paperniuk/splash/releases/tag/1.7.7-m1.1)

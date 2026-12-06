# Qwen4 视觉能力测试报告

日期：2026-12-06
设备：Apple M1 Max，64 GB 统一内存
引擎：Splash-M1 1.7.6-m1
模型：unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL
上下文：32K
Pi：已开启图片输入

## 结果概览

| 场景 | 输入 tokens | 完成输出 tokens | 请求耗时 | 结论 |
| --- | ---: | ---: | ---: | --- |
| 日本街景 | 1,066 | 67 | 4.20 s | 识别街道、招牌和行人/骑车人；车辆数量是近似估计；首轮猜测具体街区，属于图像无法证实的位置推断 |
| 日文收据 | 1,406 | 64 | 4.09 s | 小计 ¥3,965、税 ¥317、总计 ¥4,282 都读对，且 3965+317=4282；详细商品 OCR 首轮输出被截断 |
| 折线图 | 1,174 | 77 | 2.51 s | 识别月份横轴、美元纵轴及四条线总体趋势；没有完成精确数值读取 |
| Python 报错截图 | 494 | 73 | 2.33 s | 识别第 3 行 AttributeError 和 int 没有 capitalize 方法；建议转为 str 可运行，但 capitalize 对数字字符串没有实际作用 |
| Analytics UI 结构 | 1,066 | 104 | 3.37 s | 识别侧栏、顶部搜索、营收图、转化漏斗、流量来源、国家排行与洞察区域 |
| UI HTML 骨架 | 1,053 | 110 | 2.30 s | 生成闭合的结构骨架，包含侧栏、主图和五个内容区域；没有还原图表曲线或完整视觉细节 |

请求耗时包含图片处理、prefill 和 decode。输出 tokens ÷ 总请求耗时分别约为 16.0、15.6、30.7、31.4、30.9、47.9 tok/s，属于端到端估算，不代表纯 decode tok/s。首轮 500 token 通用提示和两次长 HTML 生成达到输出上限，因此不作为完整报告/代码结果。

## 判断

本轮代表性图片测试证明当前 XL 模型能够接收图片，并处理街景概览、收据总计、趋势概括、IDE 报错和 Dashboard 布局。收据金额核对成功，代码报错原因定位成功。视觉计数和小字细节仍需逐项核对；街景中对拍摄地点的推断不应当作识别事实。截图转代码目前只验证到结构骨架，没有完成可运行网页还原。

这不是 OCRBench、ChartQA、DocVQA 或其他公开基准的正式分数，只是从这些任务类型抽取的少量样本。几何图链接下载返回 HTTP 500，因此未纳入本次测试。每类样本只有一张，结果不能代表整体准确率。

## 同系列 MLX 4-bit / 6-bit 对照（2026-12-06）

在同一设备与 Splash-M1 1.7.6-m1 上，对 `mlx-community/Qwen4-35B-A3B-4bit` 与 `mlx-community/Qwen4-35B-A3B-6bit` 重放同一组图片和提示。两版都启用自动匹配的 RadixArk DFlash2，32K 上下文、reasoning off、temperature 0。

| 图片 | 4-bit 输出 / decode | 6-bit 输出 / decode | 6-bit 请求耗时 |
| --- | ---: | ---: | ---: |
| 日本街景 | 75 tokens / 52.16 tok/s | 96 / 46.68 tok/s | 4.46 s |
| 日文收据 | 64 / 168.33 tok/s | 64 / 108.92 tok/s | 4.56 s |
| 折线图 | 63 / 86.04 tok/s | 77 / 73.63 tok/s | 5.07 s |
| Python 报错截图 | 116 / 81.68 tok/s | 79 / 70.71 tok/s | 2.54 s |
| Analytics Dashboard | 173 / 66.42 tok/s | 116 / 43.51 tok/s | 5.97 s |

Q6 仍读对收据的小计 ¥3,965、税 ¥317、总计 ¥4,282，也正确指出 Python 截图第 3 行 `AttributeError`。这些是五张图的样本检查，不是正式视觉基准分数；回答长度不同，decode 速度和总请求耗时都不能单独证明质量优劣。本轮运行期间 memory pressure 为 `warning`，thermal state 为 `nominal`。

## 文件与复测

- 测试图片保存在本机 vision-benchmark/images/。
- 每轮完整原始回答与 token 元数据保存在本机 vision-benchmark/results/。
- 图片和原始长回复由 .gitignore 排除，不会随公开仓库推送。
- Q6 原始结果保存在本机 `results/q6-mlx-splashm1-1.7.6/`；后续复测继续使用同一批图片与提示，比较准确率、字段核对和总耗时。


## 本轮样本图片

下列就是本报告实际发送给本机模型的图片。报告中的识别结论对应这些样本，而不是另选的相似图片。

### 日本街景

![街景样本，含商业招牌、行人、骑车人和车辆](images/street.jpg)

### 日文收据

![收据样本，显示商品行、小计、税额和总计](images/receipt.jpg)

### 折线图

![图表样本，包含四条月度折线](images/chart.jpg)

### Python 报错截图

![VS Code 截图，整数调用 capitalize 方法后触发 AttributeError](images/python_errors.jpg)

### Analytics Dashboard

![深色 Analytics Dashboard 截图，包含侧栏、折线图、转化漏斗和国家列表](
images/ui_dashboard.jpg)

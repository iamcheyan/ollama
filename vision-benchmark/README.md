# 视觉基准样本

本目录用于复测 Qwen4-35B-A3B 视觉输入。原始 .img 图片和逐字请求结果保存在本机并由仓库 Git 忽略规则排除；公开报告附带压缩后的 JPG 样本图，方便读者核对每个测试场景。公开报告为视觉能力的样本级摘要，不是 OCRBench、ChartQA、DocVQA 等正式分数。

- vision-report.md：方法、结果、限制和下一轮对照设置
- vision-result.json：汇总 token 数、耗时和结构化读数
- images/：公开报告使用的 JPG 样本图，以及本机复测用的原始 .img 文件
- results/：每次 API 调用的完整原始答复

测试使用原生图片输入，不调用外部 OCR 或其他模型。

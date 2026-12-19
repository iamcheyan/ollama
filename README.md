# RunLocal · M1 Max 本地模型实验室

记录同一台 MacBook Pro M1 Max（64 GB）上的本地模型、推理引擎、长上下文和 Coding Agent 实测。数据按设备和日期记录；官方基准与本机结果分开呈现。

## 当前配置

- 日常服务：Splash-M1 + Qwen4-35B-A3B 6-bit + DFlash2，端口 8002。
- 独立试用：oMLX 原生 MLX，端口 8003。
- 新增候选：Muse Glimmer 1.5 INT4，端口 8004；Apple Silicon 图文版已验证图片输入。
- [一键切换 Splash-M1 与 Muse](switch-local-model.sh)：启动一个引擎时先关闭另一个；不改 Pi/Agent 默认配置。

## 站点目录

- [路线与结论](COMPARISON.md)
- [本机实测数据与完整报告](BENCHMARKS.md)
- [模型、量化和多模态说明](MODEL.md)
- [部署、API 和切换方法](DEPLOYMENT.md)
- [故障排查](TROUBLESHOOTING.md)

## 当前结论

2026-12-14 的 M1 Max 同模型对照中，Splash-M1 Qwen4 Q6 热态单路为 63.0 tok/s；oMLX 原生 MLX 无推测解码为 48.4 tok/s，开启 DFlash2 为 44.2 tok/s。2026-12-19 的另一组文本与识图测试中，Qwen4 / Muse 的文本流式生成估算分别为 43.50 / 9.75 tok/s；模型、量化和推理设置不同，详见 [本机对比报告](BENCHMARKS.md)。

## 数据边界

小样本只说明本机、对应权重和参数下的结果。不同量化、上下文、缓存或推测解码配置不构成严格 A/B。缺少实测的项目标 N/A。模型权重、API 凭据和本机绝对路径不进入公开仓库。

## 持续更新

公开仓库保存 Markdown 报告、脚本和网站源码；模型文件留在本机。网站刷新后会读取仓库 main 分支的最新 Markdown。
# 工单 03-3 · 视觉与音频多模态融合质量判定
本项目为受控模拟流程。无真实同步事件。请先阅读 docs/评估报告.md。

双击「启动融合工作台.cmd」或运行 python launch.py，打开 http://127.0.0.1:8333/ 。保留服务窗口。工单 02 本机导航已增加「多模态融合」，入口依赖该服务。迁移时可在原版工单 02 仓库用 git apply 应用 docs/mvp.patch。建议在 D:/OpenAlGPT/工单合集/工单03-3-视觉与音频多模态融合质量判定/multimodal-fusion 中运行。服务只监听本机，不要加载不可信 joblib。

## 演示
1. SIM-TEST-0002 视觉 NG、音频正常，判 NG 并送审。查看关键尺寸、展开来源、点重新推理。
2. 搜索 SIM-TEST-0071 查看冲突暂停，SIM-TEST-0005 查看通过。切换冲突、误报、漏报。复核人核查原图和录音后填写归因及依据，已回填可追溯历史。
3. 实验与验收页下载模拟清单、真实空清单、全量分数、拼接误判、复核记录和测试日志。规则判定和特征预测为独立结果。
4. 03-4 可调用 docs/API.md 中的融合接口。M01 使用隔离内存夹具，M02–M10 和扩展 M11–M16 见 tests/golden/cases.json。测试不会向本机库写人工结论。

## 环境与复现
本机使用 D:/jieshiqi/envs/yolo/python.exe，Python 3.9.25。模型复算使用已打包的 models，无需重新训练。原图和音频回放、重新训练需要工单 03-1、03-2 和 02 原有项目。默认查找同级工单目录。异地分别设置 VISION_ROOT、AUDIO_ROOT 为两项目根目录，PUMP_DATA 为工单 02 datasets，MVP_ROOT 为工单 02 根目录。原数据、上游权重、.packages 测试依赖和个人数据库不随包分发。新环境安装 requirements.txt，特征提取还需上游环境。浏览器回归另用本机默认 Python 的 Playwright 和 Edge。

以下命令在项目根目录执行。重训将重写实验结果，请在副本中执行。保持上游提交与权重和 experiments/*-sources.json 一致。修改配置后同步重建实验和报告，重启服务。
```powershell
$py='D:/jieshiqi/envs/yolo/python.exe'
$env:PYTHONUTF8='1'
$env:OPENBLAS_NUM_THREADS='2'
$env:OMP_NUM_THREADS='2'
New-Item -ItemType Directory local -Force
& $py pair.py
& $py extract.py
& $py train.py
& $py infer.py
& $py audit.py
& $py -m src.association
$env:PYTHONPATH="$PWD/.packages"
& $py -m pytest tests -v
& $py launch.py
```

启动两个工作台后可另开终端执行 python tests/browser.py。docs 下有桌面、移动和复核截图。experiments/pytest.txt 为本机日志。代码自审见 docs/review-1.md 和 review-2.md。PR 说明为本地变更记录，未向 GitHub 发布。可用 git clone 工单03-3.bundle multimodal-fusion 恢复四条 feature 分支的远端跟踪引用和 main 全历史。

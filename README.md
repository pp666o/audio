# audio_comm_test1

一个独立目录下的网络音频通讯雏形，目标是把 `1v1 / 1v多`、协议设计、抖动缓冲、丢包补偿和测试报告放到同一个可复现 demo 里。

## 特性

- UDP relay server，支持同房间 `1v1` 和 `1v多`
- G.711 mu-law 风格压扩，码率从 `16-bit PCM` 降到 `8-bit`
- 固定 `20ms` 音频帧，包头包含 `sequence / timestamp / send_time / frame_samples`
- 接收端带自适应 jitter buffer
- 丢包时使用简单 PLC：复用上一帧并衰减
- 可配置丢包、重复包、随机时延、轻微数据损坏
- 自带端到端评测脚本和 `pytest`

## 目录

- `voice_demo.py`: 手工启动 server / send / receive / simulate
- `voice_eval.py`: 运行完整测试并生成 `outputs/eval_report.json`
- `src/audio_comm_test1/`: 核心实现
- `tests/`: 自动化测试
- `REPORT.md`: 需求补充、原理分析、方案说明和测试报告

## 快速运行

```bash
cd /home/luping/桌面/audio_comm_test1
python3 voice_eval.py
python3 -m pytest -q
```

单独模拟一个带丢包和抖动的 1v3 场景：

```bash
python3 voice_demo.py simulate \
  --room-size 4 \
  --loss-rate 0.08 \
  --duplicate-rate 0.02 \
  --min-delay-ms 10 \
  --max-delay-ms 45
```

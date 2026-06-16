# audio_comm_test1 逐句代码讲解

这份文档按“最容易理解的调用顺序”讲解整个项目。顺序不是文件名排序，而是按照一个人真实阅读和运行项目时最自然的路线：

1. `README.md`：先知道项目要做什么。
2. `voice_eval.py`：看最简单的一键评测入口。
3. `eval.py`：看它怎样组织一次完整语音通话实验。
4. `audio.py`：看测试声音怎样生成、切帧、保存和评分。
5. `codec.py`：看声音怎样编码、解码、判断静音和丢包补偿。
6. `packet.py`：看一帧语音怎样变成网络包。
7. `relay.py`：看 UDP 中继服务器怎样登记房间、转发包、模拟坏网络。
8. `client.py`：看发送端和接收端怎样把这些模块串起来。
9. `jitter.py`：看接收端怎样处理网络抖动、乱序、丢包。
10. `voice_demo.py`：看手动命令行怎样启动 server/send/receive/simulate。
11. `tests/`：看项目怎样验证关键行为。

## 0. 先用小学生能懂但专业不丢的方式看整体

这个项目像一个“语音快递系统”。

`audio.py` 负责造出一段测试声音，像准备一堆要寄出去的纸条。

`codec.py` 负责把声音压缩，像把大纸条折小一点，方便运输。

`packet.py` 负责给每张纸条贴标签：第几张、谁发的、什么时候发的、里面有多少内容。

`client.py` 里的 `AudioSender` 是发件人，`AudioReceiver` 是收件人。

`relay.py` 是快递中转站。它不读纸条内容，只看房间，把 Alice 的包转给 Bob、Carol、Dave。

`jitter.py` 是收件人桌上的小盒子。网络包有时早到、有时晚到、有时丢了，小盒子负责先攒几张，再按顺序拿出来播放。

`eval.py` 是实验老师。它自动开服务器、开接收端、发送声音、收集结果、计算质量。

`voice_eval.py` 是“一键开始考试”的按钮。

## 1. README.md

### L1

```md
# audio_comm_test1
```

这是 Markdown 一级标题，说明项目名字叫 `audio_comm_test1`。

### L3

```md
一个独立目录下的网络音频通讯雏形，目标是把 `1v1 / 1v多`、协议设计、抖动缓冲、丢包补偿和测试报告放到同一个可复现 demo 里。
```

这句话定义项目范围。

“独立目录”表示它不依赖外部大工程。

“网络音频通讯雏形”表示它不是生产级微信语音或会议系统，而是一个能展示核心原理的 demo。

`1v1` 是一个人发、一个人收。

`1v多` 是一个人发，多个人收。

“协议设计”指 `packet.py` 里自定义的媒体包格式。

“抖动缓冲”指 `jitter.py`，用来抵抗网络包到达时间不稳定。

“丢包补偿”指 `codec.py` 里的 `plc()`，包没到时用上一帧声音衰减代替。

“可复现 demo”表示同样命令可以重复生成测试结果。

### L5

```md
## 特性
```

二级标题，下面列出项目能力。

### L7

```md
- UDP relay server，支持同房间 `1v1` 和 `1v多`
```

项目使用 UDP 协议，不使用 TCP。

UDP 的特点是快、轻量，但不保证可靠送达。

`relay server` 是中继服务器，只负责转发，不负责混音。

“同房间”表示只有注册到同一个 room 的客户端才能互相收到包。

### L8

```md
- G.711 mu-law 风格压扩，码率从 `16-bit PCM` 降到 `8-bit`
```

原始声音是 16-bit PCM，每个采样点 2 字节。

mu-law 编码后每个采样点变成 1 字节。

所以同样长度的声音，网络载荷大约减半。

G.711 是传统电话语音编码方案，简单、低延迟，但音质不如 Opus。

### L9

```md
- 固定 `20ms` 音频帧，包头包含 `sequence / timestamp / send_time / frame_samples`
```

实时语音通常不会一次发完整音频，而是切成短帧。

这里每帧 20ms。

`sequence` 是包序号，用来判断丢包、乱序和重复。

`timestamp` 是音频时间戳，用来描述这帧在原始音频里的位置。

`send_time` 是发送时刻，用来估算网络时延。

`frame_samples` 是这一帧有多少采样点。

### L10

```md
- 接收端带自适应 jitter buffer
```

接收端不会收到一包马上播放。

它先缓存几帧，让网络的小波动被吸收掉。

“自适应”表示如果网络抖动变大，它会增加预缓存帧数。

### L11

```md
- 丢包时使用简单 PLC：复用上一帧并衰减
```

PLC 是 Packet Loss Concealment，中文常叫丢包隐藏。

如果某一帧丢了，直接静音会听到明显断裂。

这里用上一帧声音乘以 0.82，听起来会比突然静音平滑一些。

### L12

```md
- 可配置丢包、重复包、随机时延、轻微数据损坏
```

这些坏情况在 `relay.py` 里模拟。

这很重要，因为真实网络不是每 20ms 准时送达一个完美包。

### L13

```md
- 自带端到端评测脚本和 `pytest`
```

端到端测试表示从发送声音到接收 wav 整条链路都跑一遍。

`pytest` 是 Python 常见测试框架。

### L15-L21

```md
## 目录
- `voice_demo.py`: 手工启动 server / send / receive / simulate
- `voice_eval.py`: 运行完整测试并生成 `outputs/eval_report.json`
- `src/audio_comm_test1/`: 核心实现
- `tests/`: 自动化测试
- `REPORT.md`: 需求补充、原理分析、方案说明和测试报告
```

这里告诉你项目文件怎么分工。

`voice_demo.py` 适合人工演示。

`voice_eval.py` 适合一键跑评测。

`src/audio_comm_test1/` 是真正的库代码。

`tests/` 是自动测试。

`REPORT.md` 是项目报告，不是运行时必须文件。

### L23-L29

```md
## 快速运行
cd /home/luping/桌面/audio_comm_test1
python3 voice_eval.py
python3 -m pytest -q
```

第一行进入项目目录。

第二行运行完整评测，会生成输出 wav 和 JSON 报告。

第三行运行自动化测试。

`-q` 是 quiet，表示 pytest 输出更简洁。

### L31-L40

```md
单独模拟一个带丢包和抖动的 1v3 场景：
python3 voice_demo.py simulate \
  --room-size 4 \
  --loss-rate 0.08 \
  --duplicate-rate 0.02 \
  --min-delay-ms 10 \
  --max-delay-ms 45
```

这条命令启动一个模拟实验。

`--room-size 4` 表示房间里 4 个人：1 个发送者和 3 个接收者。

`--loss-rate 0.08` 表示 8% 的转发包会被服务器故意丢掉。

`--duplicate-rate 0.02` 表示 2% 的包可能被重复发送。

`--min-delay-ms 10` 表示最小网络延迟 10ms。

`--max-delay-ms 45` 表示最大网络延迟 45ms。

反斜杠 `\` 是 shell 里的换行续写符，让一条长命令可以写成多行。

## 2. voice_eval.py：一键评测入口

这个文件是最短、最适合先看的入口。运行 `python3 voice_eval.py` 时，程序从这里开始。

### L1

```python
from __future__ import annotations
```

这行开启未来版本的类型标注行为。

在这个文件里作用不明显，但项目统一这样写，可以让类型提示更一致。

### L3

```python
import json
```

导入 JSON 模块。

后面要把评测结果打印成漂亮的 JSON 文本。

### L4

```python
import sys
```

导入 `sys` 模块。

后面用 `sys.path.insert()` 临时把 `src` 目录加入 Python 搜索路径。

### L5

```python
from pathlib import Path
```

导入 `Path`。

`Path` 比字符串路径更安全、更清晰，能方便地拼目录。

### L7

```python
PROJECT_ROOT = Path(__file__).resolve().parent
```

`__file__` 是当前脚本 `voice_eval.py` 的路径。

`Path(__file__)` 把字符串路径变成 Path 对象。

`.resolve()` 转成绝对路径。

`.parent` 取父目录。

最终 `PROJECT_ROOT` 就是项目根目录 `/home/luping/桌面/audio_comm_test1`。

### L8

```python
sys.path.insert(0, str(PROJECT_ROOT / "src"))
```

Python 默认不一定知道 `src/audio_comm_test1` 在哪里。

`PROJECT_ROOT / "src"` 得到项目的 `src` 目录。

`str(...)` 把 Path 变回字符串。

`sys.path.insert(0, ...)` 把这个目录放到模块搜索路径最前面。

这样后面才能 `import audio_comm_test1.eval`。

### L10

```python
from audio_comm_test1.eval import run_full_evaluation
```

从项目包里导入 `run_full_evaluation()`。

这个函数负责跑完整评测。

注意：这里导入的是函数，不是整个模块。

### L13

```python
def main() -> None:
```

定义主函数。

`-> None` 是类型标注，表示这个函数不返回有意义的值。

### L14

```python
output_dir = PROJECT_ROOT / "outputs"
```

把输出目录设置成项目根目录下的 `outputs`。

运行后生成的 wav 和 `eval_report.json` 都会放这里。

### L15

```python
report = run_full_evaluation(output_dir)
```

调用完整评测函数。

参数 `output_dir` 告诉评测结果写到哪里。

返回值 `report` 是一个 Python 字典，里面包含所有场景的结果。

### L16

```python
print(json.dumps(report, ensure_ascii=False, indent=2))
```

`json.dumps()` 把 Python 字典转成 JSON 字符串。

`ensure_ascii=False` 表示中文不要转成 `\uXXXX`，直接显示中文。

`indent=2` 表示缩进 2 个空格，打印出来更好看。

`print()` 把 JSON 输出到终端。

### L19

```python
if __name__ == "__main__":
```

这是 Python 脚本常见写法。

如果你直接运行 `python3 voice_eval.py`，`__name__` 就是 `"__main__"`。

如果这个文件被其他文件 import，`__name__` 就不是 `"__main__"`。

所以这行保证只有“直接运行脚本”时才执行下面的 `main()`。

### L20

```python
main()
```

真正启动程序。

## 3. eval.py：完整评测怎样组织

`eval.py` 是项目自动化实验的总导演。

它负责生成参考音频、启动 relay、启动多个接收端、启动发送端、等待结束、计算质量、输出报告。

### L1

```python
from __future__ import annotations
```

同样是为了更现代、更宽松的类型标注行为。

### L3

```python
import json
```

用于把最终报告写成 JSON 文件。

### L4

```python
import math
```

导入数学库。

后面用 `math.ceil()` 根据网络最大延迟计算接收端预缓存帧数。

### L5

```python
import threading
```

导入线程库。

每个接收端会用一个单独线程运行，因为 Bob、Carol、Dave 要同时收音频。

### L6

```python
import time
```

导入时间库。

后面用来生成报告时间，也用于等待线程。

### L7

```python
from dataclasses import asdict, dataclass
```

`dataclass` 用来定义只存数据的类。

`asdict` 可以把 dataclass 对象转成普通字典，方便 JSON 序列化。

### L8

```python
from pathlib import Path
```

导入路径工具。

评测里要创建输出目录、拼接 wav 文件路径。

### L10

```python
from .audio import generate_demo_pcm, pcm_snr_db, read_wav_mono_pcm16, write_wav_mono_pcm16
```

从同包的 `audio.py` 导入四个函数。

`.` 表示当前包 `audio_comm_test1`。

`generate_demo_pcm` 生成测试声音。

`pcm_snr_db` 计算信噪比，用来评价接收声音质量。

`read_wav_mono_pcm16` 读取接收端输出 wav。

`write_wav_mono_pcm16` 把参考音频写成 wav。

### L11

```python
from .client import AudioReceiver, AudioSender, ReceiverMetrics, SenderMetrics
```

从 `client.py` 导入发送端、接收端和它们的统计结果类型。

### L12

```python
from .relay import NetworkImpairment, UDPRelayServer
```

从 `relay.py` 导入网络劣化配置和 UDP 中继服务器。

### L15

```python
@dataclass
```

告诉 Python：下面的类主要用来存数据，请自动生成初始化函数等样板代码。

### L16

```python
class ScenarioSummary:
```

定义一个场景总结类。

一个场景就是一次实验，比如 `clean_1v1` 或 `lossy_1v3`。

### L17

```python
name: str
```

场景名，类型是字符串。

例如 `"clean_1v1"`。

### L18

```python
room_size: int
```

房间总人数，类型是整数。

如果是 4，通常表示 Alice 发送，Bob/Carol/Dave 三个接收。

### L19

```python
impairment: dict[str, float | int]
```

网络劣化配置的字典。

键是字符串，比如 `"loss_rate"`。

值可能是浮点数，也可能是整数。

### L20

```python
sender: dict[str, int]
```

发送端统计信息。

例如发送了多少帧、多少字节、多少静音帧。

### L21

```python
receivers: list[dict[str, float | int | str]]
```

多个接收端的统计列表。

列表里的每一项是一个字典，记录某个接收者的解码帧数、丢包隐藏帧数、SNR、输出文件路径等。

### L22

```python
average_snr_db: float
```

所有接收端平均信噪比。

SNR 越高，接收音频越接近参考音频。

### L23

```python
average_concealment_ratio: float
```

平均丢包隐藏比例。

这个值越高，说明越多帧不是正常收到的，而是靠 PLC 补出来的。

### L24

```python
relay: dict[str, int]
```

中继服务器统计信息。

例如收到多少包、转发多少包、丢多少包。

### L27-L34

```python
def run_scenario(
    name: str,
    room_size: int,
    impairment: NetworkImpairment,
    output_root: str | Path,
    duration_s: float = 3.2,
    sample_rate: int = 8000,
) -> ScenarioSummary:
```

定义运行单个场景的函数。

`name` 是场景名称。

`room_size` 是房间人数。

`impairment` 是网络劣化配置。

`output_root` 是输出根目录，可以是字符串，也可以是 Path。

`duration_s=3.2` 是默认生成 3.2 秒测试声音。

`sample_rate=8000` 表示每秒 8000 个采样点，属于窄带语音常用采样率。

返回值是 `ScenarioSummary`。

### L35

```python
output_dir = Path(output_root) / name
```

把输出根目录转成 Path。

再拼上场景名。

例如 `outputs/lossy_1v3`。

### L36

```python
output_dir.mkdir(parents=True, exist_ok=True)
```

创建输出目录。

`parents=True` 表示父目录不存在也一起创建。

`exist_ok=True` 表示目录已存在也不报错。

### L38

```python
reference_pcm = generate_demo_pcm(sample_rate=sample_rate, duration_s=duration_s)
```

生成参考 PCM 音频。

`sample_rate=sample_rate` 把函数参数继续传给音频生成函数。

`duration_s=duration_s` 指定音频长度。

`reference_pcm` 是原始标准答案，后面会拿接收端音频和它比较。

### L39

```python
reference_path = output_dir / "reference.wav"
```

设置参考 wav 文件路径。

每个场景目录里都会有一个 `reference.wav`。

### L40

```python
write_wav_mono_pcm16(reference_path, sample_rate, reference_pcm)
```

把参考 PCM 写成 wav 文件。

参数 1 是路径。

参数 2 是采样率。

参数 3 是 PCM 字节数据。

### L42

```python
relay = UDPRelayServer(host="127.0.0.1", port=0, impairment=impairment)
```

创建 UDP 中继服务器。

`host="127.0.0.1"` 表示只在本机回环地址监听。

`port=0` 表示让操作系统自动分配一个空闲端口。

`impairment=impairment` 把当前场景的丢包、延迟配置传给服务器。

### L43

```python
relay.start()
```

启动服务器。

内部会启动接收线程和延迟转发线程。

### L44

```python
port = relay.bound_port()
```

因为上一行用的是 `port=0`，真实端口要启动后才知道。

这行把真实端口取出来，给发送端和接收端使用。

### L46

```python
room = f"room-{name}"
```

创建房间名。

`f"room-{name}"` 是 f-string。

如果场景名是 `lossy_1v3`，房间名就是 `room-lossy_1v3`。

### L47

```python
receiver_names = ["bob", "carol", "dave"][: max(1, room_size - 1)]
```

先准备最多三个接收者名字。

`room_size - 1` 是因为 Alice 是发送者，剩下的人是接收者。

`max(1, room_size - 1)` 保证至少有一个接收者。

切片 `[:N]` 表示取前 N 个名字。

如果 `room_size=4`，就取 `bob/carol/dave`。

如果 `room_size=2`，就只取 `bob`。

### L48

```python
receiver_results: list[tuple[str, ReceiverMetrics]] = []
```

创建接收结果列表。

每一项是 `(participant, result)`。

`participant` 是接收者名字。

`result` 是 `ReceiverMetrics`。

### L49

```python
receiver_errors: list[tuple[str, str]] = []
```

创建接收错误列表。

如果某个接收线程出错，就把接收者名字和错误信息放进去。

### L50

```python
receiver_prefill_frames = max(3, min(6, 3 + math.ceil(impairment.max_delay_ms / 20.0)))
```

计算接收端初始预缓存帧数。

`impairment.max_delay_ms / 20.0` 把最大延迟换算成大约多少个 20ms 帧。

`math.ceil(...)` 向上取整。

`3 + ...` 表示基础预缓存 3 帧，再按最大延迟增加。

`min(6, ...)` 限制最多 6 帧，避免延迟太大。

`max(3, ...)` 限制最少 3 帧，避免太容易欠缓冲。

专业上这是“延迟”和“抗抖动”的折中：缓存越多越稳，但通话越慢。

### L51

```python
receiver_ready_events = {participant: threading.Event() for participant in receiver_names}
```

给每个接收者创建一个 `Event`。

`Event` 是线程同步工具。

接收端注册好并启动接收线程后，会设置自己的事件。

发送端会等所有接收端 ready 后再开始发，避免前几包没人接。

### L53

```python
def receiver_job(participant: str) -> None:
```

定义接收端线程要执行的函数。

`participant` 是接收者名字。

返回值为 `None`。

### L54-L59

```python
receiver = AudioReceiver(
    "127.0.0.1",
    port,
    sample_rate=sample_rate,
    initial_prefill_frames=receiver_prefill_frames,
)
```

创建一个接收端。

第一个参数 `"127.0.0.1"` 是服务器地址。

第二个参数 `port` 是服务器端口。

`sample_rate=sample_rate` 保证接收端采样率和发送音频一致。

`initial_prefill_frames=receiver_prefill_frames` 设置 jitter buffer 初始缓存帧数。

### L60

```python
try:
```

开始异常保护。

线程里如果直接抛异常，主线程不一定容易发现。

所以这里捕获异常并记录到 `receiver_errors`。

### L61-L66

```python
result = receiver.receive_to_wav(
    room,
    participant,
    output_dir / f"{participant}.wav",
    ready_event=receiver_ready_events[participant],
)
```

让接收端加入房间并把收到的音频写成 wav。

`room` 是房间名。

`participant` 是接收者名字。

`output_dir / f"{participant}.wav"` 是输出文件，比如 `bob.wav`。

`ready_event=...` 把该接收者的同步事件传进去。

接收端准备好后会调用 `ready_event.set()`。

### L67

```python
receiver_results.append((participant, result))
```

接收成功后，把名字和统计结果保存起来。

### L68-L69

```python
except Exception as exc:
    receiver_errors.append((participant, str(exc)))
```

如果接收过程出错，把错误信息保存起来。

`str(exc)` 把异常对象转成可读字符串。

### L70-L71

```python
finally:
    receiver.close()
```

无论成功还是失败，都关闭接收端。

`finally` 保证资源清理一定执行。

### L73

```python
receiver_threads = [threading.Thread(target=receiver_job, args=(participant,), daemon=True) for participant in receiver_names]
```

为每个接收者创建线程。

`target=receiver_job` 表示线程启动后执行哪个函数。

`args=(participant,)` 是传给函数的位置参数。

这里必须写成单元素元组，所以有一个逗号。

`daemon=True` 表示守护线程，主程序退出时不会因为它们阻塞。

列表推导式会为 Bob、Carol、Dave 分别创建线程。

### L74-L75

```python
for thread in receiver_threads:
    thread.start()
```

逐个启动接收线程。

启动后接收端会注册房间并等待媒体包。

### L77-L79

```python
for participant, event in receiver_ready_events.items():
    if not event.wait(timeout=2.0):
        raise TimeoutError(f"receiver {participant} did not become ready")
```

主线程等待每个接收端准备好。

`items()` 返回名字和事件。

`event.wait(timeout=2.0)` 最多等 2 秒。

如果 2 秒内还没 ready，就抛超时错误。

这样可以避免发送端过早开始导致接收端漏掉开头。

### L81

```python
sender = AudioSender("127.0.0.1", port, sample_rate=sample_rate)
```

创建发送端。

地址和端口指向刚才启动的 relay。

采样率和参考 PCM 保持一致。

### L82-L85

```python
try:
    sender_result: SenderMetrics = sender.stream_pcm(room, "alice", reference_pcm)
finally:
    sender.close()
```

开始发送参考音频。

`room` 表示 Alice 加入哪个房间。

`"alice"` 是发送者名字。

`reference_pcm` 是要发送的原始声音。

返回值类型标注为 `SenderMetrics`。

`finally` 保证发送端 socket 被关闭。

### L87-L88

```python
for thread in receiver_threads:
    thread.join(timeout=8.0)
```

等待接收线程结束。

`join(timeout=8.0)` 表示最多等 8 秒。

接收端通常在收到 EOS 或尾部超时后退出。

### L90

```python
relay.stop()
```

停止中继服务器。

这会停止后台线程并关闭 socket。

### L91-L92

```python
if receiver_errors:
    raise RuntimeError(f"receiver failures: {receiver_errors}")
```

如果任何接收端出错，整个场景失败。

这样测试不会悄悄忽略接收失败。

### L94-L96

```python
receiver_summaries: list[dict[str, float | int | str]] = []
snrs: list[float] = []
concealment_ratios: list[float] = []
```

创建三个列表。

`receiver_summaries` 存每个接收端的报告字典。

`snrs` 存每个接收端的信噪比。

`concealment_ratios` 存每个接收端的丢包隐藏比例。

### L97

```python
for participant, result in sorted(receiver_results, key=lambda item: item[0]):
```

按接收者名字排序后遍历结果。

`key=lambda item: item[0]` 表示用元组第一个元素，也就是 participant 名字排序。

这样报告顺序稳定。

### L98

```python
_, got_pcm = read_wav_mono_pcm16(result.output_path)
```

读取接收端输出 wav。

函数返回 `(sample_rate, pcm)`。

这里用 `_` 接住采样率，表示暂时不用。

`got_pcm` 是接收端实际收到并保存的 PCM。

### L99

```python
snr = pcm_snr_db(reference_pcm, got_pcm)
```

计算参考音频和接收音频的 SNR。

SNR 越高，说明接收音频越接近原始音频。

### L100

```python
played_total = max(1, result.frames_decoded + result.frames_concealed)
```

计算总播放帧数。

正常解码帧数加上隐藏补偿帧数。

`max(1, ...)` 防止除以 0。

### L101

```python
concealment_ratio = result.frames_concealed / played_total
```

计算隐藏帧比例。

例如 100 帧里 5 帧是补偿出来的，比例就是 0.05。

### L102-L103

```python
snrs.append(snr)
concealment_ratios.append(concealment_ratio)
```

把当前接收者的 SNR 和隐藏比例加入列表。

后面要计算平均值。

### L104-L118

```python
receiver_summaries.append(
    {
        "participant": participant,
        "frames_decoded": result.frames_decoded,
        "frames_concealed": result.frames_concealed,
        "concealment_ratio": round(concealment_ratio, 4),
        "jitter_ms": round(result.jitter_ms, 3),
        "average_network_delay_ms": round(result.average_network_delay_ms, 3),
        "underruns": result.underruns,
        "late_packets": result.late_packets,
        "duplicates": result.duplicates,
        "snr_db": round(snr, 3),
        "output_path": result.output_path,
    }
)
```

把一个接收者的结果整理成字典。

`participant` 是名字。

`frames_decoded` 是正常收到并解码的帧数。

`frames_concealed` 是缺帧时靠 PLC 补出来的帧数。

`round(concealment_ratio, 4)` 保留 4 位小数。

`jitter_ms` 是估计的网络抖动，保留 3 位小数。

`average_network_delay_ms` 是平均网络时延。

`underruns` 是播放时发现该来的帧还没来的次数。

`late_packets` 是包到得太晚，已经错过播放位置的次数。

`duplicates` 是重复包数量。

`snr_db` 是信噪比。

`output_path` 是接收端 wav 文件路径。

### L120-L129

```python
return ScenarioSummary(
    name=name,
    room_size=room_size,
    impairment=asdict(impairment),
    sender=asdict(sender_result),
    receivers=receiver_summaries,
    average_snr_db=round(sum(snrs) / max(1, len(snrs)), 3),
    average_concealment_ratio=round(sum(concealment_ratios) / max(1, len(concealment_ratios)), 4),
    relay=relay.snapshot_metrics(),
)
```

返回这个场景的完整总结。

`asdict(impairment)` 把网络劣化 dataclass 转成字典。

`asdict(sender_result)` 把发送端统计转成字典。

`receivers=receiver_summaries` 放入所有接收端结果。

`sum(snrs) / max(1, len(snrs))` 计算平均 SNR，并防止空列表除以 0。

`round(..., 3)` 保留 3 位小数。

`average_concealment_ratio` 同理计算平均丢包隐藏比例。

`relay.snapshot_metrics()` 获取中继服务器统计。

### L132

```python
def run_full_evaluation(output_root: str | Path) -> dict[str, object]:
```

定义完整评测函数。

参数 `output_root` 是输出目录。

返回值是字典。

`object` 表示字典值可能是字符串、数字、列表、字典等多种对象。

### L133-L134

```python
output_dir = Path(output_root)
output_dir.mkdir(parents=True, exist_ok=True)
```

把输出目录转成 Path。

确保目录存在。

### L136-L140

```python
scenarios = [
    ("clean_1v1", 2, NetworkImpairment()),
    ("lossy_1v1", 2, NetworkImpairment(loss_rate=0.05, duplicate_rate=0.02, min_delay_ms=8, max_delay_ms=35)),
    ("lossy_1v3", 4, NetworkImpairment(loss_rate=0.08, duplicate_rate=0.03, min_delay_ms=10, max_delay_ms=45)),
]
```

定义三个测试场景。

第一个元素是场景名。

第二个元素是房间人数。

第三个元素是网络劣化配置。

`NetworkImpairment()` 全默认，表示无丢包、无重复、无额外延迟。

`loss_rate=0.05` 表示 5% 丢包。

`duplicate_rate=0.02` 表示 2% 重复包。

`min_delay_ms=8` 和 `max_delay_ms=35` 表示每个转发包随机延迟 8 到 35ms。

第三个场景是 1v3，网络更差。

### L142

```python
summaries = [run_scenario(name, room_size, impairment, output_dir) for name, room_size, impairment in scenarios]
```

对每个场景调用 `run_scenario()`。

这是列表推导式。

每个元组拆成 `name`、`room_size`、`impairment`。

最终 `summaries` 是三个 `ScenarioSummary` 对象。

### L143-L149

```python
report = {
    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "sample_rate": 8000,
    "frame_duration_ms": 20,
    "codec": "G.711 mu-law compatible companding via stdlib audioop",
    "scenarios": [asdict(item) for item in summaries],
}
```

组装最终报告字典。

`generated_at` 是生成时间。

`time.strftime("%Y-%m-%d %H:%M:%S")` 把当前时间格式化成年月日时分秒。

`sample_rate` 写死为 8000，因为默认评测用 8kHz。

`frame_duration_ms` 写死为 20，因为发送端默认每帧 20ms。

`codec` 说明使用的编码器。

`scenarios` 把每个场景结果转成字典列表。

### L150

```python
(output_dir / "eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
```

把报告写入 `eval_report.json`。

`output_dir / "eval_report.json"` 拼出文件路径。

`json.dumps(...)` 把报告转成 JSON 字符串。

`ensure_ascii=False` 保留中文。

`indent=2` 使用 2 空格缩进。

`encoding="utf-8"` 用 UTF-8 写文件。

### L151

```python
return report
```

把报告也返回给调用者。

`voice_eval.py` 会把它打印到终端。

## 4. audio.py：音频工具

`audio.py` 管“声音数据本身”：生成测试音、读写 wav、切帧、计算 SNR。

### L1

```python
from __future__ import annotations
```

开启现代类型标注行为。

### L3-L6

```python
import math
import struct
import wave
from pathlib import Path
```

`math` 用来生成正弦波和计算对数。

`struct` 用来把整数采样点打包成二进制 PCM。

`wave` 是 Python 标准库里的 wav 文件读写模块。

`Path` 用来处理文件路径。

### L9

```python
def generate_demo_pcm(sample_rate: int = 8000, duration_s: float = 3.2) -> bytes:
```

定义生成测试 PCM 的函数。

`sample_rate=8000` 表示默认每秒 8000 个采样点。

`duration_s=3.2` 表示默认生成 3.2 秒。

返回值 `bytes` 是 16-bit PCM 的二进制数据。

### L10

```python
total_samples = int(sample_rate * duration_s)
```

计算总采样点数量。

8000Hz 乘以 3.2 秒等于 25600 个采样点。

`int()` 转成整数。

### L11

```python
samples: list[int] = []
```

创建一个整数列表，保存每个采样点的值。

16-bit PCM 的每个采样点最终会在 -32768 到 32767 之间。

### L13

```python
for index in range(total_samples):
```

逐个生成采样点。

`range(total_samples)` 产生从 0 到 `total_samples - 1` 的下标。

### L14

```python
t = index / sample_rate
```

把采样点下标转换成时间，单位是秒。

例如 index=800 时，800/8000=0.1 秒。

### L15

```python
amplitude = 0.0
```

初始化当前采样点振幅。

后面根据时间段计算不同声音。

### L17-L23

```python
if 0.0 <= t < 0.55:
    envelope = 0.6 + 0.25 * math.sin(2 * math.pi * 2.5 * t)
    amplitude = envelope * (
        0.62 * math.sin(2 * math.pi * 180 * t)
        + 0.21 * math.sin(2 * math.pi * 360 * t)
        + 0.12 * math.sin(2 * math.pi * 540 * t)
    )
```

如果当前时间在 0 到 0.55 秒之间，就生成第一段声音。

`envelope` 是包络，控制声音大小随时间轻微起伏。

`math.sin(2 * math.pi * 2.5 * t)` 是 2.5Hz 的慢变化。

`180/360/540` Hz 是三个频率成分。

多个正弦波相加，可以模拟更像语音的复杂音色，而不是单调哔声。

外层乘以 `envelope`，让声音有自然起伏。

### L24-L25

```python
elif 0.55 <= t < 0.75:
    amplitude = 0.0
```

0.55 到 0.75 秒之间是静音。

这样可以测试静音检测。

### L26-L33

```python
elif 0.75 <= t < 1.30:
    local_t = t - 0.75
    envelope = 0.55 + 0.2 * math.sin(2 * math.pi * 3.2 * local_t)
    amplitude = envelope * (
        0.56 * math.sin(2 * math.pi * 210 * local_t)
        + 0.24 * math.sin(2 * math.pi * 420 * local_t)
        + 0.10 * math.sin(2 * math.pi * 700 * local_t)
    )
```

0.75 到 1.30 秒之间生成第二段声音。

`local_t = t - 0.75` 把该段起点重新当作 0 秒。

这样公式更简单。

这一段的频率是 210、420、700Hz，和第一段不同。

目的不是模拟真实人声完美频谱，而是制造有变化、能测质量的声音。

### L34-L36

```python
elif 1.30 <= t < 1.55:
    local_t = t - 1.30
    amplitude = 0.30 * math.sin(2 * math.pi * 1200 * local_t) * math.sin(2 * math.pi * 4 * local_t)
```

1.30 到 1.55 秒之间生成较高频的短音。

1200Hz 是高频振荡。

4Hz 的正弦用于调制它的音量。

这能测试编码器对高频和瞬态变化的处理。

### L37-L38

```python
elif 1.55 <= t < 1.80:
    amplitude = 0.0
```

再放一段静音。

### L39-L46

```python
elif 1.80 <= t < 2.50:
    local_t = t - 1.80
    chirp = 170 + 80 * local_t
    envelope = 0.62 + 0.18 * math.sin(2 * math.pi * 2.1 * local_t)
    amplitude = envelope * (
        0.48 * math.sin(2 * math.pi * chirp * local_t)
        + 0.16 * math.sin(2 * math.pi * 2 * chirp * local_t)
    )
```

1.80 到 2.50 秒之间生成频率慢慢变化的声音。

`chirp = 170 + 80 * local_t` 表示频率随时间上升。

`2 * chirp` 是二倍频。

这种变化能测试在复杂波形下编码和传输的稳定性。

### L47-L49

```python
elif 2.50 <= t < 2.70:
    local_t = t - 2.50
    amplitude = 0.24 * math.sin(2 * math.pi * 1500 * local_t)
```

2.50 到 2.70 秒生成 1500Hz 短音。

振幅 0.24 比前面小，避免太刺耳或削波。

### L50-L52

```python
else:
    local_t = t - 2.70
    amplitude = 0.48 * math.sin(2 * math.pi * 200 * local_t) * (0.8 + 0.2 * math.sin(2 * math.pi * 5 * local_t))
```

剩余时间生成最后一段 200Hz 左右的声音。

后面的 `(0.8 + 0.2 * sin(...))` 让音量慢慢起伏。

### L54

```python
low_noise = 0.015 * math.sin(2 * math.pi * 1731 * t)
```

加入很小的高频噪声。

1731Hz 不是前面主频的简单倍数，可以让测试音更复杂。

### L55

```python
sample = int(max(-1.0, min(1.0, amplitude + low_noise)) * 32767)
```

先把声音振幅和噪声相加。

`min(1.0, ...)` 限制最大不超过 1.0。

`max(-1.0, ...)` 限制最小不低于 -1.0。

这一步防止声音超过 16-bit PCM 的范围造成削波。

乘以 32767，把 -1.0 到 1.0 的浮点振幅变成 16-bit 整数范围。

`int()` 转成整数采样值。

### L56

```python
samples.append(sample)
```

把当前采样点加入列表。

### L58

```python
return struct.pack("<" + "h" * len(samples), *samples)
```

把整数列表打包成二进制 PCM。

`"<"` 表示小端序，wav PCM 常用小端。

`"h"` 表示一个 16-bit 有符号整数。

`"h" * len(samples)` 表示有多少采样点就需要多少个 `h`。

`*samples` 把列表展开成一个个参数。

返回值是 bytes。

### L61

```python
def read_wav_mono_pcm16(path: str | Path) -> tuple[int, bytes]:
```

定义读取 wav 的函数。

`path` 可以是字符串路径或 Path。

返回 `(采样率, PCM字节数据)`。

### L62

```python
with wave.open(str(path), "rb") as handle:
```

用只读二进制模式打开 wav。

`str(path)` 确保 Path 能被 `wave.open()` 接受。

`with` 会在结束时自动关闭文件。

### L63-L64

```python
if handle.getnchannels() != 1:
    raise ValueError("Only mono wav files are supported in this demo.")
```

检查声道数是否为 1。

这个 demo 只支持单声道。

如果是立体声，就抛异常。

### L65-L66

```python
if handle.getsampwidth() != 2:
    raise ValueError("Only 16-bit PCM wav files are supported in this demo.")
```

检查采样宽度是否为 2 字节。

2 字节就是 16-bit。

项目只支持 16-bit PCM 输入。

### L67

```python
sample_rate = handle.getframerate()
```

读取 wav 的采样率。

例如 8000、16000、48000。

### L68

```python
pcm = handle.readframes(handle.getnframes())
```

读取所有音频帧。

`handle.getnframes()` 返回 wav 里总帧数。

对于单声道 16-bit，一个帧就是一个采样点，占 2 字节。

### L69

```python
return sample_rate, pcm
```

返回采样率和 PCM 数据。

### L72

```python
def write_wav_mono_pcm16(path: str | Path, sample_rate: int, pcm: bytes) -> None:
```

定义写 wav 的函数。

`path` 是目标路径。

`sample_rate` 是采样率。

`pcm` 是 16-bit 单声道 PCM bytes。

返回值为 None。

### L73

```python
target = Path(path)
```

把路径统一转成 Path 对象。

### L74

```python
target.parent.mkdir(parents=True, exist_ok=True)
```

确保目标文件所在目录存在。

`target.parent` 是父目录。

### L75

```python
with wave.open(str(target), "wb") as handle:
```

以写入二进制模式打开 wav 文件。

`with` 负责自动关闭。

### L76-L79

```python
handle.setnchannels(1)
handle.setsampwidth(2)
handle.setframerate(sample_rate)
handle.writeframes(pcm)
```

设置声道数为 1，也就是单声道。

设置采样宽度为 2 字节，也就是 16-bit。

设置采样率。

写入 PCM 数据。

### L82

```python
def frame_pcm(pcm: bytes, samples_per_frame: int) -> list[bytes]:
```

定义切帧函数。

`pcm` 是完整音频。

`samples_per_frame` 是每帧采样点数。

返回值是每帧 bytes 的列表。

### L83

```python
frame_bytes = samples_per_frame * 2
```

每个采样点 2 字节。

所以一帧字节数等于采样点数乘以 2。

在 8000Hz、20ms 下，采样点是 160，一帧就是 320 字节。

### L84

```python
frames = []
```

创建帧列表。

### L85

```python
for offset in range(0, len(pcm), frame_bytes):
```

从 0 开始，每次跳过一帧长度。

`offset` 是当前帧在 PCM bytes 里的起始位置。

### L86

```python
frame = pcm[offset : offset + frame_bytes]
```

切出一帧。

Python 切片左闭右开，不包含 `offset + frame_bytes` 那个位置。

### L87-L88

```python
if len(frame) < frame_bytes:
    frame += b"\x00" * (frame_bytes - len(frame))
```

如果最后一帧不够长，就补 0。

`b"\x00"` 是一个字节的 0。

因为 16-bit PCM 静音是两个 0 字节，所以补 0 可以表示静音尾巴。

### L89

```python
frames.append(frame)
```

把这一帧加入列表。

### L90

```python
return frames
```

返回所有帧。

### L93

```python
def pcm_snr_db(reference_pcm: bytes, candidate_pcm: bytes) -> float:
```

定义 SNR 计算函数。

`reference_pcm` 是标准答案。

`candidate_pcm` 是待评估音频。

返回单位是 dB 的浮点数。

### L94

```python
paired = min(len(reference_pcm), len(candidate_pcm))
```

取两个音频共同拥有的最短字节长度。

如果一个文件更短，只比较重叠部分。

### L95-L96

```python
if paired < 2:
    return 0.0
```

如果连一个 16-bit 采样点都不够，就无法评估，返回 0。

### L98

```python
sample_count = paired // 2
```

每个采样点 2 字节。

所以采样点数等于字节数整除 2。

### L99-L100

```python
reference = struct.unpack("<" + "h" * sample_count, reference_pcm[: paired])
candidate = struct.unpack("<" + "h" * sample_count, candidate_pcm[: paired])
```

把两个 PCM bytes 都解包成整数采样点序列。

格式字符串和前面 `generate_demo_pcm()` 一样。

### L102-L103

```python
signal_power = 0.0
noise_power = 0.0
```

初始化信号能量和噪声能量。

信号能量来自参考音频本身。

噪声能量来自参考音频和候选音频的差异。

### L104

```python
for ref, got in zip(reference, candidate):
```

同时遍历参考采样点和候选采样点。

`zip()` 会把两个序列一一配对。

### L105

```python
signal_power += ref * ref
```

把参考采样点平方后加到信号能量。

平方是能量计算常用方式。

### L106-L107

```python
delta = ref - got
noise_power += delta * delta
```

`delta` 是误差。

误差平方后加到噪声能量。

误差越大，噪声能量越高，SNR 越低。

### L109-L112

```python
if signal_power == 0:
    return 0.0
if noise_power == 0:
    return 99.0
```

如果参考音频完全没能量，无法计算有效 SNR，返回 0。

如果噪声为 0，说明完全一致。

理论上 SNR 无限大，这里用 99.0 代表很高。

### L113

```python
return 10.0 * math.log10(signal_power / noise_power)
```

按 SNR 公式计算 dB。

`signal_power / noise_power` 是信噪比。

`log10()` 转成对数尺度。

乘以 10 是功率比转 dB 的公式。

## 5. codec.py：声音压缩、恢复、静音判断和 PLC

### L1

```python
from __future__ import annotations
```

开启现代类型标注行为。

### L3

```python
import audioop
```

导入 Python 标准库 `audioop`。

它提供音频字节级处理函数，比如 PCM 转 mu-law、计算 RMS、调整音量。

注意：`audioop` 在新 Python 版本里属于逐步废弃模块；真实产品更建议用专门音频库或 Opus/WebRTC。

### L6

```python
class MuLawCodec:
```

定义 mu-law 编码器类。

这个类把编码、解码、静音判断、PLC 放在一起。

### L7

```python
payload_type = 1
```

定义载荷类型编号。

这里 `1` 表示本项目里的 mu-law payload。

当前 `MediaPacket` 有 `payload_type` 字段默认值，但包头暂时没有真正写入该字段。

### L9

```python
def encode(self, pcm16: bytes) -> bytes:
```

定义编码函数。

`self` 是当前 `MuLawCodec` 对象。

`pcm16` 是 16-bit PCM bytes。

返回值是压缩后的 bytes。

### L10

```python
return audioop.lin2ulaw(pcm16, 2)
```

调用 `audioop.lin2ulaw()`。

`lin` 指 linear PCM。

`ulaw` 指 mu-law。

第二个参数 `2` 表示输入采样宽度是 2 字节，也就是 16-bit。

输出每个采样点 1 字节。

### L12

```python
def decode(self, payload: bytes) -> bytes:
```

定义解码函数。

`payload` 是 mu-law 编码后的载荷。

返回 16-bit PCM bytes。

### L13

```python
return audioop.ulaw2lin(payload, 2)
```

把 mu-law 数据转回 linear PCM。

第二个参数 `2` 表示输出采样宽度是 2 字节。

### L15

```python
def rms(self, pcm16: bytes) -> int:
```

定义 RMS 计算函数。

RMS 可以理解为声音平均能量。

返回整数。

### L16

```python
return audioop.rms(pcm16, 2)
```

计算 PCM 的 RMS。

第二个参数仍然是采样宽度 2 字节。

### L18

```python
def is_silence(self, pcm16: bytes, threshold: int = 220) -> bool:
```

定义静音判断函数。

`pcm16` 是待判断音频帧。

`threshold=220` 是默认阈值。

返回布尔值：True 表示静音，False 表示非静音。

### L19

```python
return self.rms(pcm16) < threshold
```

先计算 RMS。

如果 RMS 小于阈值，就认为是静音。

这个阈值是经验值，不是通用真理；真实系统会用 VAD。

### L21

```python
def plc(self, last_good_pcm16: bytes | None, frame_samples: int) -> bytes:
```

定义丢包隐藏函数。

`last_good_pcm16` 是上一帧正常解码出的 PCM。

它可能是 `None`，因为刚开始就丢包时还没有上一帧。

`frame_samples` 是要补偿的一帧采样点数。

返回补出来的 PCM bytes。

### L22-L23

```python
if not last_good_pcm16:
    return b"\x00\x00" * frame_samples
```

如果没有上一帧，就只能返回静音。

`b"\x00\x00"` 是一个 16-bit 静音采样点。

乘以 `frame_samples` 得到一整帧静音。

### L24

```python
return audioop.mul(last_good_pcm16, 2, 0.82)
```

如果有上一帧，就把上一帧音量乘以 0.82。

`audioop.mul()` 的第二个参数 `2` 仍表示采样宽度 2 字节。

`0.82` 是衰减系数。

这样补出来的声音不会突然归零，听感更连续。

## 6. packet.py：网络媒体包格式

### L1

```python
from __future__ import annotations
```

开启现代类型标注行为。

### L3-L5

```python
import struct
import zlib
from dataclasses import dataclass
```

`struct` 用来把 Python 字段打包成固定二进制包头。

`zlib` 用来计算 CRC32，把参与者名字变成整数 ID。

`dataclass` 用来定义媒体包数据结构。

### L8

```python
MAGIC = b"AC"
```

定义魔数。

`b"AC"` 是两个字节。

包头开头必须是这两个字节。

接收端看到不是 `AC`，就知道这不是本项目的媒体包。

### L9

```python
VERSION = 1
```

定义协议版本号。

当前协议版本是 1。

以后如果包格式升级，可以改版本号并做兼容处理。

### L10

```python
HEADER = struct.Struct("!2sBBIIIQHH")
```

定义固定包头格式。

`!` 表示网络字节序，也就是大端序。

`2s` 表示 2 字节字符串，对应 `MAGIC`。

第一个 `B` 是 1 字节无符号整数，对应 `VERSION`。

第二个 `B` 是 1 字节无符号整数，对应 `flags`。

`I` 是 4 字节无符号整数，对应 `sequence`。

第二个 `I` 对应 `timestamp`。

第三个 `I` 对应 `sender_id`。

`Q` 是 8 字节无符号整数，对应 `send_time_ms`。

第一个 `H` 是 2 字节无符号整数，对应 `frame_samples`。

第二个 `H` 是 2 字节无符号整数，对应 `payload_len`。

这个包头总长度是 28 字节。

### L12

```python
FLAG_SILENCE = 0x01
```

定义静音标志。

`0x01` 是十六进制的 1。

如果某包 flags 里包含这个 bit，表示该帧被发送端判断为静音。

### L13

```python
FLAG_EOS = 0x02
```

定义结束标志。

EOS 是 End Of Stream。

如果某包带这个标志，表示它是音频流最后一帧。

### L16

```python
@dataclass(frozen=True)
```

定义不可变 dataclass。

`frozen=True` 表示对象创建后字段不能被随便改。

这适合网络包，因为包一旦解析出来就应该保持稳定。

### L17

```python
class MediaPacket:
```

定义媒体包类。

它既能表示内存里的包，也能转换成网络 bytes。

### L18-L25

```python
sequence: int
timestamp: int
sender_id: int
send_time_ms: int
frame_samples: int
payload: bytes
payload_type: int = 1
flags: int = 0
```

`sequence` 是包序号，从 1 开始递增。

`timestamp` 是音频采样时间戳，通常每帧增加 `frame_samples`。

`sender_id` 是发送者整数 ID。

`send_time_ms` 是发送时刻，单位毫秒。

`frame_samples` 是每帧采样点数。

`payload` 是真正的音频数据。

`payload_type=1` 表示默认使用 mu-law。

`flags=0` 表示默认没有特殊标志。

注意：`payload_type` 目前存在于类字段里，但 `to_bytes()` 没把它写进包头，这是一个后续可完善点。

### L27

```python
def to_bytes(self) -> bytes:
```

把媒体包对象转换成可通过 UDP 发送的 bytes。

### L28-L38

```python
header = HEADER.pack(
    MAGIC,
    VERSION,
    self.flags,
    self.sequence,
    self.timestamp,
    self.sender_id,
    self.send_time_ms,
    self.frame_samples,
    len(self.payload),
)
```

用前面定义的 `HEADER` 格式打包包头。

参数顺序必须和 `"!2sBBIIIQHH"` 完全一致。

`MAGIC` 写入协议魔数。

`VERSION` 写入版本号。

`self.flags` 写入标志位。

`self.sequence` 写入包序号。

`self.timestamp` 写入音频时间戳。

`self.sender_id` 写入发送者 ID。

`self.send_time_ms` 写入发送时刻。

`self.frame_samples` 写入帧采样数。

`len(self.payload)` 写入载荷长度。

### L39

```python
return header + self.payload
```

最终网络包等于包头加音频载荷。

### L41

```python
@classmethod
```

声明下面的方法是类方法。

类方法第一个参数是 `cls`，代表类本身。

这里适合写“从 bytes 创建 MediaPacket”的工厂函数。

### L42

```python
def from_bytes(cls, data: bytes) -> "MediaPacket":
```

定义解析函数。

`data` 是收到的 UDP payload。

返回一个 `MediaPacket`。

`"MediaPacket"` 加引号是前向引用写法。

### L43-L44

```python
if len(data) < HEADER.size:
    raise ValueError("packet too short")
```

如果收到的数据比固定包头还短，肯定不是合法包。

直接抛异常。

### L45-L47

```python
magic, version, flags, sequence, timestamp, sender_id, send_time_ms, frame_samples, payload_len = HEADER.unpack(
    data[: HEADER.size]
)
```

从数据前 28 字节解析包头。

左边这些变量对应 `to_bytes()` 里写入的字段。

`data[: HEADER.size]` 只取包头部分。

### L48-L49

```python
if magic != MAGIC:
    raise ValueError("invalid packet magic")
```

检查魔数。

如果不是 `b"AC"`，说明不是本协议包。

### L50-L51

```python
if version != VERSION:
    raise ValueError(f"unsupported version: {version}")
```

检查版本号。

如果版本不是 1，当前代码不知道怎么解析，所以抛异常。

### L52

```python
payload = data[HEADER.size : HEADER.size + payload_len]
```

根据包头中的载荷长度切出 payload。

起点是包头结束位置。

终点是包头结束加 payload 长度。

### L53-L54

```python
if len(payload) != payload_len:
    raise ValueError("truncated payload")
```

如果实际切出的 payload 比声明长度短，说明包被截断。

这种包不能用。

### L55-L63

```python
return cls(
    sequence=sequence,
    timestamp=timestamp,
    sender_id=sender_id,
    send_time_ms=send_time_ms,
    frame_samples=frame_samples,
    payload=payload,
    flags=flags,
)
```

用解析出的字段创建 `MediaPacket` 对象。

`cls(...)` 等价于 `MediaPacket(...)`，但类方法里用 `cls` 更通用。

这里没有显式传 `payload_type`，所以使用默认值 1。

### L66

```python
def participant_id(name: str) -> int:
```

定义把参与者名字转换成整数 ID 的函数。

参数 `name` 是字符串，比如 `"alice"`。

返回整数。

### L67

```python
return zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF
```

先用 UTF-8 把名字编码成 bytes。

再计算 CRC32。

`& 0xFFFFFFFF` 保证结果是 32-bit 无符号范围。

这样 `"alice"` 会稳定映射到同一个整数。

## 7. relay.py：UDP 中继服务器

`relay.py` 是房间里的“中转站”。它不解码声音，只收包、查房间、转发给同房间其他人。

### L1

```python
from __future__ import annotations
```

开启现代类型标注行为。

### L3-L9

```python
import heapq
import json
import random
import socket
import threading
import time
from dataclasses import dataclass
```

`heapq` 提供小顶堆，用于按发送时间排序延迟任务。

`json` 用来解析客户端注册和离开的控制消息。

`random` 用来模拟丢包、重复、延迟和损坏。

`socket` 用来创建 UDP socket。

`threading` 用来启动接收线程和发送调度线程。

`time` 用来计算当前时间和延迟。

`dataclass` 用来定义配置和统计结构。

### L11

```python
from .packet import MediaPacket
```

导入媒体包类。

服务器用它来验证收到的二进制媒体包是否合法。

### L14-L20

```python
@dataclass(frozen=True)
class NetworkImpairment:
    loss_rate: float = 0.0
    duplicate_rate: float = 0.0
    min_delay_ms: int = 0
    max_delay_ms: int = 0
    corrupt_rate: float = 0.0
```

`NetworkImpairment` 表示网络劣化配置。

`frozen=True` 表示创建后不修改，避免运行中配置被意外改掉。

`loss_rate` 是丢包概率，0.08 表示 8%。

`duplicate_rate` 是重复包概率。

`min_delay_ms` 是最小随机延迟。

`max_delay_ms` 是最大随机延迟。

`corrupt_rate` 是数据损坏概率。

### L23-L30

```python
@dataclass
class RelayMetrics:
    registered_clients: int = 0
    media_received: int = 0
    media_forwarded: int = 0
    media_dropped: int = 0
    media_duplicated: int = 0
    media_corrupted: int = 0
```

`RelayMetrics` 存服务器统计数据。

`registered_clients` 当前注册客户端数量。

`media_received` 收到的媒体包数量。

`media_forwarded` 实际安排转发的包数量。

`media_dropped` 模拟丢掉的包数量。

`media_duplicated` 模拟重复的包数量。

`media_corrupted` 模拟破坏的包数量。

### L33

```python
class UDPRelayServer:
```

定义 UDP 中继服务器类。

### L34

```python
def __init__(self, host: str, port: int, impairment: NetworkImpairment | None = None, seed: int = 7):
```

构造函数。

`host` 是监听地址。

`port` 是监听端口。

`impairment` 是网络劣化配置，可以不传。

`NetworkImpairment | None` 表示它可以是配置对象，也可以是 None。

`seed=7` 是随机种子，让测试里的随机行为更可复现。

### L35-L39

```python
self.host = host
self.port = port
self.impairment = impairment or NetworkImpairment()
self.metrics = RelayMetrics()
self._rng = random.Random(seed)
```

保存 host 和 port。

如果 `impairment` 是 None，就创建默认无劣化配置。

创建统计对象。

创建独立随机数生成器。

独立生成器比直接用全局 `random` 更可控。

### L40-L42

```python
self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
self._sock.settimeout(0.2)
self._stop = threading.Event()
```

创建 IPv4 UDP socket。

`socket.AF_INET` 表示 IPv4。

`socket.SOCK_DGRAM` 表示 UDP 数据报。

`settimeout(0.2)` 表示接收最多阻塞 0.2 秒。

`_stop` 是线程停止信号。

### L43-L48

```python
self._recv_thread: threading.Thread | None = None
self._dispatch_thread: threading.Thread | None = None
self._clients: dict[tuple[str, int], dict[str, str]] = {}
self._rooms: dict[str, set[tuple[str, int]]] = {}
self._send_heap: list[tuple[float, tuple[str, int], bytes]] = []
self._heap_lock = threading.Lock()
```

`_recv_thread` 是接收线程。

`_dispatch_thread` 是发送调度线程。

`_clients` 记录每个 UDP 地址对应的房间和参与者名字。

键 `tuple[str, int]` 是 `(ip, port)`。

值 `dict[str, str]` 形如 `{"room": "...", "participant": "..."}`。

`_rooms` 记录每个房间里有哪些地址。

`_send_heap` 是延迟发送队列，每项是 `(发送时间, 目标地址, payload)`。

`_heap_lock` 保护 `_send_heap`，因为两个线程都可能访问它。

### L50-L55

```python
def start(self) -> None:
    self._sock.bind((self.host, self.port))
    self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
    self._dispatch_thread = threading.Thread(target=self._dispatch_loop, daemon=True)
    self._recv_thread.start()
    self._dispatch_thread.start()
```

`start()` 启动服务器。

`bind((host, port))` 让 socket 开始监听指定地址。

创建接收线程，目标函数是 `_recv_loop`。

创建调度线程，目标函数是 `_dispatch_loop`。

`daemon=True` 表示主程序退出时线程不会阻塞退出。

最后启动两个线程。

### L57-L63

```python
def stop(self) -> None:
    self._stop.set()
    if self._recv_thread:
        self._recv_thread.join(timeout=1.0)
    if self._dispatch_thread:
        self._dispatch_thread.join(timeout=1.0)
    self._sock.close()
```

`stop()` 停止服务器。

`self._stop.set()` 通知线程应该结束。

如果接收线程存在，就最多等它 1 秒退出。

如果调度线程存在，也最多等 1 秒。

最后关闭 socket。

### L65-L66

```python
def bound_port(self) -> int:
    return self._sock.getsockname()[1]
```

返回 socket 实际绑定的端口。

如果启动时 port=0，操作系统会自动分配端口，这里可以查到。

`getsockname()` 返回 `(host, port)`。

`[1]` 取端口。

### L68-L76

```python
def snapshot_metrics(self) -> dict[str, int]:
    return {
        "registered_clients": self.metrics.registered_clients,
        "media_received": self.metrics.media_received,
        "media_forwarded": self.metrics.media_forwarded,
        "media_dropped": self.metrics.media_dropped,
        "media_duplicated": self.metrics.media_duplicated,
        "media_corrupted": self.metrics.media_corrupted,
    }
```

返回当前统计快照。

用普通 dict 返回，方便 JSON 打印。

每个字段都来自 `self.metrics`。

### L78-L89

```python
def _recv_loop(self) -> None:
    while not self._stop.is_set():
        try:
            payload, addr = self._sock.recvfrom(65535)
        except socket.timeout:
            continue
        except OSError:
            break
        if payload.startswith(b"{"):
            self._handle_control(payload, addr)
        else:
            self._handle_media(payload, addr)
```

`_recv_loop()` 是接收线程主循环。

只要 `_stop` 没被设置，就一直收包。

`recvfrom(65535)` 最多接收 65535 字节，并返回 `(数据, 发送方地址)`。

UDP 单个数据报理论最大接近 65535 字节，这里给足上限。

超时时继续循环，这样线程能定期检查 `_stop`。

`OSError` 通常表示 socket 被关闭，于是退出循环。

如果 payload 以 `{` 开头，就认为是 JSON 控制消息。

否则认为是二进制媒体包。

这是 demo 简化判断；生产协议通常会有更明确的消息类型字段。

### L91-L105

```python
def _dispatch_loop(self) -> None:
    while not self._stop.is_set():
        task = None
        with self._heap_lock:
            if self._send_heap and self._send_heap[0][0] <= time.time():
                _, addr, payload = heapq.heappop(self._send_heap)
                task = (addr, payload)
        if task is None:
            time.sleep(0.001)
            continue
        addr, payload = task
        try:
            self._sock.sendto(payload, addr)
        except OSError:
            continue
```

`_dispatch_loop()` 负责把延迟队列里到点的包发出去。

先把 `task` 设成 None，表示暂时没有可发送任务。

进入 `_heap_lock` 保护区，安全访问堆。

`self._send_heap` 非空并且堆顶发送时间小于等于当前时间，说明该发了。

`self._send_heap[0][0]` 是最早任务的发送时间。

`heapq.heappop()` 弹出最早任务。

`_` 接收发送时间，因为后面不再用。

如果没有任务，就睡 1 毫秒再看。

如果有任务，就调用 `sendto(payload, addr)` 发给目标地址。

`OSError` 表示 socket 可能关闭或网络错误，这里忽略并继续。

### L107-L122

```python
def _handle_control(self, payload: bytes, addr: tuple[str, int]) -> None:
    try:
        message = json.loads(payload.decode("utf-8"))
    except Exception:
        return

    msg_type = message.get("type")
    if msg_type == "register":
        room = str(message["room"])
        participant = str(message["participant"])
        self._clients[addr] = {"room": room, "participant": participant}
        self._rooms.setdefault(room, set()).add(addr)
        self.metrics.registered_clients = len(self._clients)
        self._sock.sendto(json.dumps({"type": "ack", "room": room, "participant": participant}).encode("utf-8"), addr)
    elif msg_type == "bye":
        self._remove_client(addr)
```

`_handle_control()` 处理控制消息。

先把 bytes 按 UTF-8 解码成字符串。

再用 `json.loads()` 转成字典。

如果解码或解析失败，直接返回。

`message.get("type")` 读取消息类型。

如果是 `register`，说明客户端要加入房间。

`message["room"]` 取房间名，缺字段会抛异常；这里没有额外兜底，是 demo 写法。

`message["participant"]` 取参与者名字。

`str(...)` 保证字段是字符串。

`self._clients[addr] = ...` 记录这个地址是谁、在哪个房间。

`setdefault(room, set())` 如果房间不存在就创建空集合。

`.add(addr)` 把该地址加入房间。

更新注册客户端数量。

然后用 `sendto()` 回一个 ack。

如果消息类型是 `bye`，就移除客户端。

### L124-L139

```python
def _handle_media(self, payload: bytes, addr: tuple[str, int]) -> None:
    client = self._clients.get(addr)
    if not client:
        return
    try:
        MediaPacket.from_bytes(payload)
    except Exception:
        return

    room = client["room"]
    self.metrics.media_received += 1
    peers = self._rooms.get(room, set())
    for peer_addr in peers:
        if peer_addr == addr:
            continue
        self._forward_with_impairment(payload, peer_addr)
```

`_handle_media()` 处理媒体包。

先查发送方地址是否注册过。

未注册的媒体包直接丢弃。

用 `MediaPacket.from_bytes(payload)` 验证包格式。

这里不保存返回值，因为 relay 不需要理解音频内容。

解析失败说明包非法，直接丢弃。

读取发送者所在房间。

`media_received` 加 1。

取出同房间所有 peer 地址。

遍历每个地址。

如果 peer 是发送者自己，就跳过，避免自己收到自己发的包。

其他人调用 `_forward_with_impairment()` 转发。

### L141-L165

```python
def _forward_with_impairment(self, payload: bytes, peer_addr: tuple[str, int]) -> None:
    if self._rng.random() < self.impairment.loss_rate:
        self.metrics.media_dropped += 1
        return

    outgoing = payload
    if self.impairment.corrupt_rate > 0 and self._rng.random() < self.impairment.corrupt_rate and len(outgoing) > 32:
        mutated = bytearray(outgoing)
        offset = self._rng.randint(28, len(mutated) - 1)
        mutated[offset] ^= 0x0F
        outgoing = bytes(mutated)
        self.metrics.media_corrupted += 1

    copies = 2 if self._rng.random() < self.impairment.duplicate_rate else 1
    if copies == 2:
        self.metrics.media_duplicated += 1

    for copy_index in range(copies):
        delay_ms = self._rng.randint(self.impairment.min_delay_ms, self.impairment.max_delay_ms)
        if copy_index == 1:
            delay_ms += self._rng.randint(1, 4)
        send_at = time.time() + (delay_ms / 1000.0)
        with self._heap_lock:
            heapq.heappush(self._send_heap, (send_at, peer_addr, outgoing))
        self.metrics.media_forwarded += 1
```

这个函数模拟坏网络并安排转发。

先生成 0 到 1 之间的随机数。

如果随机数小于 `loss_rate`，就模拟丢包。

丢包时 `media_dropped` 加 1，然后直接返回，不再转发。

`outgoing = payload` 表示默认发原包。

如果配置了 `corrupt_rate`，并且随机命中，而且包长度大于 32，就破坏一小部分数据。

`bytearray(outgoing)` 把不可变 bytes 转成可修改字节数组。

`randint(28, len(mutated) - 1)` 随机选一个从第 28 字节之后的位置。

28 是包头大小，所以这里尽量只破坏音频载荷。

`mutated[offset] ^= 0x0F` 用异或翻转低 4 位，制造轻微损坏。

再转回 bytes。

`media_corrupted` 加 1。

`copies = 2 if ... else 1` 随机决定发一份还是两份。

如果发两份，说明模拟重复包，`media_duplicated` 加 1。

对每一份副本，随机生成延迟。

`randint(min_delay_ms, max_delay_ms)` 包含两端。

如果是第二份副本，再多加 1 到 4ms，让重复包不要完全同时到。

`delay_ms / 1000.0` 把毫秒转成秒。

`send_at` 是未来发送时间。

进入锁保护区，把任务压入小顶堆。

最后 `media_forwarded` 加 1。

### L167-L177

```python
def _remove_client(self, addr: tuple[str, int]) -> None:
    client = self._clients.pop(addr, None)
    if not client:
        return
    room = client["room"]
    peers = self._rooms.get(room)
    if peers is not None:
        peers.discard(addr)
        if not peers:
            self._rooms.pop(room, None)
    self.metrics.registered_clients = len(self._clients)
```

移除客户端。

`pop(addr, None)` 从 `_clients` 删除地址。

如果地址不存在，返回 None，不报错。

如果没有 client，就直接返回。

取出它所在房间。

找到该房间的地址集合。

`discard(addr)` 删除地址；即使不存在也不报错。

如果删除后房间没人了，就把房间从 `_rooms` 删除。

最后更新注册客户端数量。

## 8. client.py：发送端和接收端

`client.py` 把控制注册、发送语音、接收语音、jitter buffer、wav 输出串成完整客户端。

### L1-L13

```python
from __future__ import annotations
import json
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from .audio import frame_pcm, write_wav_mono_pcm16
from .codec import MuLawCodec
from .jitter import AdaptiveJitterBuffer
from .packet import FLAG_EOS, FLAG_SILENCE, MediaPacket, participant_id
```

`json` 用于控制消息。

`socket` 用 UDP 通信。

`threading` 用接收线程。

`time` 用发送节奏、时间戳和超时。

`dataclass` 定义统计结果。

`Path` 支持路径参数。

`frame_pcm` 把完整 PCM 切成帧。

`write_wav_mono_pcm16` 把接收结果写成 wav。

`MuLawCodec` 负责编码、解码、PLC。

`AdaptiveJitterBuffer` 处理抖动和丢包。

`FLAG_EOS` 和 `FLAG_SILENCE` 是包标志。

`MediaPacket` 是媒体包结构。

`participant_id` 把名字变成整数 ID。

### L16-L21

```python
@dataclass
class SenderMetrics:
    frames_sent: int = 0
    bytes_sent: int = 0
    silence_frames: int = 0
```

发送端统计。

`frames_sent` 是发送帧数。

`bytes_sent` 是发送总字节数。

`silence_frames` 是被判断为静音的帧数。

### L23-L32

```python
@dataclass
class ReceiverMetrics:
    frames_decoded: int
    frames_concealed: int
    jitter_ms: float
    average_network_delay_ms: float
    underruns: int
    late_packets: int
    duplicates: int
    output_path: str
```

接收端统计。

`frames_decoded` 正常解码帧数。

`frames_concealed` 丢包补偿帧数。

`jitter_ms` 抖动估计。

`average_network_delay_ms` 平均网络时延。

`underruns` 播放时缺帧次数。

`late_packets` 到达太晚的包数。

`duplicates` 重复包数。

`output_path` 输出 wav 路径。

### L35-L40

```python
class UDPControlClient:
    def __init__(self, server_host: str, server_port: int):
        self.server_addr = (server_host, server_port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)
```

`UDPControlClient` 是客户端公共控制层。

保存服务器地址。

创建 UDP socket。

绑定到本机 `127.0.0.1` 和随机端口 0。

这样每个客户端都有自己的本地 UDP 端口。

设置 1 秒超时，避免注册等待 ack 时无限卡住。

### L42-L46

```python
def close(self) -> None:
    try:
        self.sock.close()
    except OSError:
        pass
```

关闭 socket。

如果已经关闭或发生系统错误，就忽略。

### L48-L54

```python
def register(self, room: str, participant: str) -> None:
    message = {"type": "register", "room": room, "participant": participant}
    self.sock.sendto(json.dumps(message).encode("utf-8"), self.server_addr)
    payload, _ = self.sock.recvfrom(4096)
    reply = json.loads(payload.decode("utf-8"))
    if reply.get("type") != "ack":
        raise RuntimeError("registration failed")
```

向 relay 注册。

`room` 是房间名。

`participant` 是参与者名字。

构造 JSON 消息。

`json.dumps()` 转成字符串。

`.encode("utf-8")` 转成 bytes。

`sendto()` 发送给服务器。

`recvfrom(4096)` 等待服务器 ack，最多接收 4096 字节。

`payload, _` 里 `_` 是服务器地址，这里不用。

解析回复 JSON。

如果回复类型不是 `ack`，注册失败。

### L56-L61

```python
def bye(self, room: str, participant: str) -> None:
    message = {"type": "bye", "room": room, "participant": participant}
    try:
        self.sock.sendto(json.dumps(message).encode("utf-8"), self.server_addr)
    except OSError:
        pass
```

向服务器发送离开消息。

虽然参数里带了 room 和 participant，但服务器实际只根据 UDP 地址移除客户端。

`try/except` 防止 socket 已关闭时报错。

### L64-L70

```python
class AudioSender:
    def __init__(self, server_host: str, server_port: int, sample_rate: int = 8000, frame_duration_ms: int = 20):
        self.control = UDPControlClient(server_host, server_port)
        self.codec = MuLawCodec()
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.samples_per_frame = (sample_rate * frame_duration_ms) // 1000
```

`AudioSender` 是发送端。

构造时创建控制客户端。

创建 mu-law 编码器。

保存采样率。

保存帧时长，默认 20ms。

`samples_per_frame` 计算每帧采样数。

8000 * 20 / 1000 = 160 个采样点。

`//` 是整数除法。

### L72-L73

```python
def close(self) -> None:
    self.control.close()
```

关闭发送端底层控制 socket。

### L75-L80

```python
def stream_pcm(self, room: str, participant: str, pcm: bytes) -> SenderMetrics:
    self.control.register(room, participant)
    metrics = SenderMetrics()
    sender_id = participant_id(participant)
    start_deadline = time.monotonic()
    timestamp = 0
```

发送一段 PCM。

先注册房间。

创建发送统计。

把参与者名字变成整数 ID。

`time.monotonic()` 是单调时钟，适合计算时间间隔，不受系统时间调整影响。

`timestamp=0` 表示音频采样时间戳从 0 开始。

### L82-L90

```python
try:
    for sequence, frame in enumerate(frame_pcm(pcm, self.samples_per_frame), start=1):
        encoded = self.codec.encode(frame)
        flags = 0
        if self.codec.is_silence(frame):
            metrics.silence_frames += 1
            flags |= FLAG_SILENCE
        if sequence * self.samples_per_frame * 2 >= len(pcm):
            flags |= FLAG_EOS
```

进入发送循环。

`frame_pcm()` 把完整 PCM 切成一帧一帧。

`enumerate(..., start=1)` 给每帧编号，序号从 1 开始。

`encoded = self.codec.encode(frame)` 把 16-bit PCM 压成 mu-law。

`flags = 0` 初始化标志位。

如果当前帧是静音，静音帧数加 1。

`flags |= FLAG_SILENCE` 用按位或打开静音标志。

`sequence * samples_per_frame * 2 >= len(pcm)` 判断当前帧是否覆盖到原始 PCM 末尾。

如果是最后一帧，打开 EOS 标志。

### L92-L100

```python
packet = MediaPacket(
    sequence=sequence,
    timestamp=timestamp,
    sender_id=sender_id,
    send_time_ms=time.time_ns() // 1_000_000,
    frame_samples=self.samples_per_frame,
    payload=encoded,
    flags=flags,
)
```

构造媒体包。

`sequence` 是当前帧序号。

`timestamp` 是音频时间戳。

`sender_id` 是发送者 ID。

`time.time_ns()` 取当前真实时间，单位纳秒。

`// 1_000_000` 转成毫秒。

`frame_samples` 写入每帧采样点数。

`payload=encoded` 放入压缩后的音频。

`flags=flags` 放入静音或 EOS 标志。

### L101-L105

```python
raw = packet.to_bytes()
self.control.sock.sendto(raw, self.control.server_addr)
metrics.frames_sent += 1
metrics.bytes_sent += len(raw)
timestamp += self.samples_per_frame
```

把包转成 bytes。

通过 UDP 发给 relay。

发送帧数加 1。

发送字节数加上当前包长度。

音频时间戳增加一帧采样数。

### L107-L110

```python
target = start_deadline + sequence * (self.frame_duration_ms / 1000.0)
remaining = target - time.monotonic()
if remaining > 0:
    time.sleep(remaining)
```

控制发送节奏。

实时语音不能一口气把所有帧发完，要每 20ms 发一帧。

`target` 是当前序号理论上应该发送完成的时间。

`frame_duration_ms / 1000.0` 把毫秒转成秒。

`remaining` 是距离目标时间还剩多久。

如果还有剩余时间，就睡一会儿。

### L111-L114

```python
finally:
    self.control.bye(room, participant)

return metrics
```

无论发送过程是否异常，都告诉服务器自己离开。

最后返回发送统计。

### L117-L130

```python
class AudioReceiver:
    def __init__(
        self,
        server_host: str,
        server_port: int,
        sample_rate: int = 8000,
        frame_duration_ms: int = 20,
        initial_prefill_frames: int = 3,
    ):
        self.control = UDPControlClient(server_host, server_port)
        self.codec = MuLawCodec()
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.buffer = AdaptiveJitterBuffer(frame_duration_ms=frame_duration_ms, initial_prefill_frames=initial_prefill_frames)
```

`AudioReceiver` 是接收端。

参数包括服务器地址、端口、采样率、帧时长、初始预缓存帧数。

创建控制客户端。

创建 codec。

保存采样率和帧时长。

创建自适应 jitter buffer。

### L131-L134

```python
self._stop = threading.Event()
self._recv_thread: threading.Thread | None = None
self._last_good_pcm: bytes | None = None
```

`_stop` 是停止信号。

`_recv_thread` 是后台收包线程。

`_last_good_pcm` 保存上一帧成功解码的 PCM，用于 PLC。

### L135-L139

```python
def close(self) -> None:
    self._stop.set()
    if self._recv_thread:
        self._recv_thread.join(timeout=1.0)
    self.control.close()
```

关闭接收端。

先设置停止信号。

如果收包线程存在，就最多等 1 秒退出。

最后关闭 socket。

### L141-L149

```python
def receive_to_wav(
    self,
    room: str,
    participant: str,
    output_path: str | Path,
    startup_timeout_s: float = 2.0,
    tail_timeout_s: float = 2.0,
    ready_event: threading.Event | None = None,
) -> ReceiverMetrics:
```

接收音频并写成 wav。

`room` 是房间。

`participant` 是接收者名字。

`output_path` 是输出 wav 路径。

`startup_timeout_s=2.0` 表示启动阶段最多等 2 秒收够预缓存。

`tail_timeout_s=2.0` 表示尾部如果 2 秒没新包且缓冲空，就结束。

`ready_event` 是可选线程同步事件。

返回 `ReceiverMetrics`。

### L150-L154

```python
self.control.register(room, participant)
self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
self._recv_thread.start()
if ready_event is not None:
    ready_event.set()
```

接收端先注册房间。

然后启动后台收包线程。

如果调用方传了 ready_event，就设置它。

这告诉评测主线程：这个接收者已经准备好收包。

### L156-L162

```python
pcm_frames: list[bytes] = []
started_wait = time.time()
while not self.buffer.ready():
    if time.time() - started_wait > startup_timeout_s:
        raise TimeoutError(f"receiver {participant} did not receive enough packets")
    time.sleep(0.005)
```

创建列表保存最终要写入 wav 的 PCM 帧。

记录开始等待的时间。

只要 jitter buffer 还没 ready，就继续等。

如果等待超过启动超时，就抛异常。

每次睡 5ms，避免忙等。

### L163-L168

```python
last_packet_at = time.time()
while not self._stop.is_set():
    packet, concealed = self.buffer.pop()
    if packet is None and not concealed:
        time.sleep(self.frame_duration_ms / 1000.0)
        continue
```

记录最后收到可用包的时间。

进入播放循环。

每次从 jitter buffer 取下一帧。

`packet` 是实际包或 None。

`concealed` 表示这次是否是丢包隐藏。

如果既没有包，也不是隐藏帧，说明还没开始播放或暂时不能播，就睡一帧时间后继续。

### L170-L176

```python
if packet is not None:
    pcm = self.codec.decode(packet.payload)
    self._last_good_pcm = pcm
    last_packet_at = time.time()
else:
    pcm = self.codec.plc(self._last_good_pcm, self.sample_rate * self.frame_duration_ms // 1000)
```

如果拿到了真实包，就解码 payload。

保存为上一帧好音频。

更新最后收到包时间。

如果没有真实包但需要隐藏，就调用 PLC。

PLC 所需帧采样数用采样率和帧时长计算。

### L177

```python
pcm_frames.append(pcm)
```

把当前播放帧加入输出列表。

### L179-L183

```python
if self.buffer.completed() and self.buffer.depth() == 0:
    break
if time.time() - last_packet_at > tail_timeout_s and self.buffer.depth() == 0:
    break
time.sleep(self.frame_duration_ms / 1000.0)
```

如果 jitter buffer 已经看到 EOS，并且缓冲区空了，就结束接收。

如果超过尾部超时时间没收到包，且缓冲区空了，也结束。

每轮睡一帧时间，让播放节奏接近实时。

### L185-L190

```python
output_path = str(output_path)
write_wav_mono_pcm16(output_path, self.sample_rate, b"".join(pcm_frames))
self.control.bye(room, participant)
self._stop.set()
if self._recv_thread:
    self._recv_thread.join(timeout=1.0)
```

把输出路径转成字符串。

`b"".join(pcm_frames)` 把所有 PCM 帧拼成完整音频。

写入 wav。

通知服务器离开。

设置停止信号。

等待收包线程退出。

### L192-L201

```python
return ReceiverMetrics(
    frames_decoded=self.buffer.stats.played,
    frames_concealed=self.buffer.stats.concealed,
    jitter_ms=self.buffer.stats.jitter_ms,
    average_network_delay_ms=self.buffer.stats.average_network_delay_ms,
    underruns=self.buffer.stats.underruns,
    late_packets=self.buffer.stats.late,
    duplicates=self.buffer.stats.duplicates,
    output_path=output_path,
)
```

返回接收端统计。

这些字段主要来自 jitter buffer 的统计。

`output_path` 告诉评测代码去哪里读取 wav。

### L203-L219

```python
def _recv_loop(self) -> None:
    self.control.sock.settimeout(0.2)
    while not self._stop.is_set():
        try:
            payload, _ = self.control.sock.recvfrom(65535)
        except socket.timeout:
            continue
        except OSError:
            break
        if payload.startswith(b"{"):
            continue
        try:
            packet = MediaPacket.from_bytes(payload)
        except Exception:
            continue
        arrival_ms = time.time_ns() // 1_000_000
        self.buffer.push(packet, arrival_ms)
```

后台收包线程。

设置 socket 超时 0.2 秒，方便检查停止信号。

循环接收 UDP 包。

超时就继续。

socket 错误就退出。

如果收到 JSON 控制消息，就忽略。

尝试解析媒体包。

解析失败就忽略。

记录到达时间，单位毫秒。

把包和到达时间推入 jitter buffer。

## 9. jitter.py：抖动缓冲和丢包检测

`jitter.py` 是接收端抗网络波动的核心。

### L1-L6

```python
from __future__ import annotations
import math
from dataclasses import dataclass
from .packet import FLAG_EOS, MediaPacket
```

导入现代类型标注。

`math` 用于向上取整。

`dataclass` 定义统计类。

`FLAG_EOS` 用于识别最后一帧。

`MediaPacket` 是缓冲区里存放的包类型。

### L9-L19

```python
@dataclass
class JitterStats:
    pushed: int = 0
    duplicates: int = 0
    late: int = 0
    played: int = 0
    concealed: int = 0
    underruns: int = 0
    jitter_ms: float = 0.0
    average_network_delay_ms: float = 0.0
    _delay_samples: int = 0
```

`JitterStats` 保存 jitter buffer 统计。

`pushed` 是推入过的包数。

`duplicates` 是重复包数。

`late` 是太晚到达的包数。

`played` 是正常播放的包数。

`concealed` 是补偿出来的帧数。

`underruns` 是播放时缺帧次数。

`jitter_ms` 是估计抖动。

`average_network_delay_ms` 是平均网络时延。

`_delay_samples` 是参与平均时延计算的样本数，前缀 `_` 表示内部字段。

### L22-L35

```python
class AdaptiveJitterBuffer:
    def __init__(
        self,
        frame_duration_ms: int,
        initial_prefill_frames: int = 3,
        max_prefill_frames: int = 8,
        start_sequence: int = 1,
    ):
        self.frame_duration_ms = frame_duration_ms
        self.initial_prefill_frames = initial_prefill_frames
        self.max_prefill_frames = max_prefill_frames
        self.start_sequence = start_sequence
        self.prefill_frames = initial_prefill_frames
        self.stats = JitterStats()
```

定义自适应 jitter buffer。

`frame_duration_ms` 是每帧时长。

`initial_prefill_frames=3` 表示默认先攒 3 帧再开始播放。

`max_prefill_frames=8` 表示最多预缓存 8 帧。

`start_sequence=1` 表示期望第一包序号是 1。

保存这些配置。

`prefill_frames` 是当前实际预缓存帧数，初始等于配置值。

创建统计对象。

### L36-L40

```python
self._buffer: dict[int, MediaPacket] = {}
self._expected_sequence: int | None = None
self._playout_started = False
self._last_delay_ms: float | None = None
self._eos_sequence: int | None = None
```

`_buffer` 用字典保存包，键是 sequence。

`_expected_sequence` 是下一次播放期望的序号。

未开始播放时是 None。

`_playout_started` 表示是否已经开始按节奏取包。

`_last_delay_ms` 保存上一包网络时延，用来估计 jitter。

`_eos_sequence` 保存最后一帧序号。

### L42-L50

```python
def push(self, packet: MediaPacket, arrival_time_ms: int) -> None:
    self.stats.pushed += 1
    if self._expected_sequence is not None and packet.sequence < self._expected_sequence:
        self.stats.late += 1
        return
    if packet.sequence in self._buffer:
        self.stats.duplicates += 1
        return
```

`push()` 把新到的包放入缓冲区。

`pushed` 先加 1。

如果已经开始播放，并且这个包序号小于期望序号，说明它来晚了，已经错过播放位置。

晚包统计加 1，然后丢弃。

如果这个序号已经在缓冲区里，说明是重复包。

重复包统计加 1，然后丢弃。

### L51-L61

```python
network_delay_ms = max(0.0, arrival_time_ms - packet.send_time_ms)
self.stats._delay_samples += 1
count = self.stats._delay_samples
self.stats.average_network_delay_ms += (network_delay_ms - self.stats.average_network_delay_ms) / count

if self._last_delay_ms is not None:
    variation = abs(network_delay_ms - self._last_delay_ms)
    self.stats.jitter_ms += (variation - self.stats.jitter_ms) / 16.0
    dynamic = self.initial_prefill_frames + math.ceil(self.stats.jitter_ms / max(1, self.frame_duration_ms))
    self.prefill_frames = min(self.max_prefill_frames, max(self.initial_prefill_frames, dynamic))
self._last_delay_ms = network_delay_ms
```

计算网络时延。

`arrival_time_ms - send_time_ms` 是从发送到到达的毫秒数。

`max(0.0, ...)` 防止系统时钟误差导致负数。

更新参与平均值的样本数。

用增量平均公式更新平均网络时延，不需要保存所有历史样本。

如果已有上一包时延，就计算当前时延和上一包时延差值。

这个差值叫 variation，是抖动估计的基础。

`jitter_ms += (variation - jitter_ms) / 16.0` 是平滑滤波，避免 jitter 数值剧烈跳动。

`dynamic` 根据 jitter 大小增加预缓存帧数。

`max(1, frame_duration_ms)` 防止除以 0。

`min(max_prefill_frames, max(initial_prefill_frames, dynamic))` 把预缓存限制在合理范围。

最后记录当前时延，供下一包比较。

### L63-L65

```python
self._buffer[packet.sequence] = packet
if packet.flags & FLAG_EOS:
    self._eos_sequence = packet.sequence
```

把包按序号存入缓冲区。

如果包带 EOS 标志，就记录最后一帧序号。

`packet.flags & FLAG_EOS` 是按位与，用于检查某个标志位是否存在。

### L67-L70

```python
def ready(self) -> bool:
    if self._playout_started:
        return True
    return len(self._buffer) >= self.prefill_frames
```

判断是否可以开始播放。

如果已经开始播放，就一直认为 ready。

如果还没开始，只有缓冲区帧数达到预缓存要求才 ready。

### L72-L89

```python
def pop(self) -> tuple[MediaPacket | None, bool]:
    if not self._playout_started:
        if not self.ready():
            return None, False
        self._expected_sequence = self.start_sequence
        self._playout_started = True

    assert self._expected_sequence is not None
    packet = self._buffer.pop(self._expected_sequence, None)
    concealed = packet is None
    if concealed:
        self.stats.concealed += 1
        self.stats.underruns += 1
    else:
        self.stats.played += 1

    self._expected_sequence += 1
    return packet, concealed
```

`pop()` 按播放顺序取下一帧。

如果还没开始播放，先检查 ready。

没 ready 就返回 `(None, False)`，表示没有可播放内容，也不是丢包补偿。

一旦 ready，把期望序号设为起始序号。

标记播放已经开始。

`assert` 保证 `_expected_sequence` 此时不是 None。

从缓冲区取期望序号的包。

`pop(key, None)` 表示如果没有该序号就返回 None。

如果没取到包，说明这一帧丢了或太晚了，需要隐藏补偿。

隐藏帧数和 underrun 次数加 1。

如果取到包，正常播放帧数加 1。

不管取没取到，都把期望序号加 1。

返回包和是否隐藏的标志。

### L91-L94

```python
def completed(self) -> bool:
    if self._eos_sequence is None or self._expected_sequence is None:
        return False
    return self._expected_sequence > self._eos_sequence
```

判断音频流是否播放完成。

如果还没看到 EOS，不能认为完成。

如果还没开始播放，也不能认为完成。

当期望序号已经超过 EOS 序号，说明最后一帧已经处理完。

### L96-L97

```python
def depth(self) -> int:
    return len(self._buffer)
```

返回缓冲区当前剩余包数量。

接收端用它判断是否可以结束。

## 10. voice_demo.py：手动命令行入口

这个文件用于人工操作，不是一键评测。它可以单独启动服务器、发送者、接收者，也可以跑一次模拟。

### L1-L15

```python
from __future__ import annotations
import argparse
import json
import sys
import time
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from audio_comm_test1.audio import generate_demo_pcm, read_wav_mono_pcm16
from audio_comm_test1.client import AudioReceiver, AudioSender
from audio_comm_test1.eval import run_scenario
from audio_comm_test1.relay import NetworkImpairment, UDPRelayServer
```

`argparse` 用来解析命令行参数。

`json` 用来打印统计结果。

`sys` 用来添加 `src` 到模块路径。

`time` 用于服务器模式下每秒打印一次指标。

`Path` 用于计算项目根目录。

`PROJECT_ROOT` 是脚本所在目录。

`sys.path.insert(...)` 让脚本可以直接 import `src` 下的项目包。

后面四行导入音频工具、客户端、评测函数和 relay。

### L18-L20

```python
def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone UDP audio communication demo")
    subparsers = parser.add_subparsers(dest="command", required=True)
```

定义主函数。

创建命令行解析器。

`description` 是帮助信息里的描述。

`add_subparsers()` 创建子命令系统。

`dest="command"` 表示解析出的子命令名字放在 `args.command`。

`required=True` 表示必须提供子命令。

### L22-L28

```python
server_parser = subparsers.add_parser("server")
server_parser.add_argument("--host", default="127.0.0.1")
server_parser.add_argument("--port", type=int, default=19000)
server_parser.add_argument("--loss-rate", type=float, default=0.0)
server_parser.add_argument("--duplicate-rate", type=float, default=0.0)
server_parser.add_argument("--min-delay-ms", type=int, default=0)
server_parser.add_argument("--max-delay-ms", type=int, default=0)
```

定义 `server` 子命令。

`--host` 默认本机。

`--port` 默认 19000。

`type=int` 表示参数转成整数。

`--loss-rate` 是丢包率，浮点数。

`--duplicate-rate` 是重复率。

`--min-delay-ms` 和 `--max-delay-ms` 是随机延迟范围。

### L30-L36

```python
sender_parser = subparsers.add_parser("send")
sender_parser.add_argument("--host", default="127.0.0.1")
sender_parser.add_argument("--port", type=int, default=19000)
sender_parser.add_argument("--room", required=True)
sender_parser.add_argument("--participant", default="alice")
sender_parser.add_argument("--wav", default="")
sender_parser.add_argument("--duration", type=float, default=3.2)
```

定义 `send` 子命令。

`--room` 必填，因为发送者必须知道加入哪个房间。

`--participant` 默认 `alice`。

`--wav` 可选，如果提供就发送这个 wav；否则生成 demo 音频。

`--duration` 是生成 demo 音频时长。

### L38-L43

```python
receiver_parser = subparsers.add_parser("receive")
receiver_parser.add_argument("--host", default="127.0.0.1")
receiver_parser.add_argument("--port", type=int, default=19000)
receiver_parser.add_argument("--room", required=True)
receiver_parser.add_argument("--participant", required=True)
receiver_parser.add_argument("--output", required=True)
```

定义 `receive` 子命令。

接收者也要知道服务器地址、端口和房间。

`--participant` 必填，因为每个接收端要有名字。

`--output` 必填，表示收到音频保存到哪里。

### L45-L51

```python
simulate_parser = subparsers.add_parser("simulate")
simulate_parser.add_argument("--room-size", type=int, default=2)
simulate_parser.add_argument("--loss-rate", type=float, default=0.0)
simulate_parser.add_argument("--duplicate-rate", type=float, default=0.0)
simulate_parser.add_argument("--min-delay-ms", type=int, default=0)
simulate_parser.add_argument("--max-delay-ms", type=int, default=0)
simulate_parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "outputs" / "adhoc"))
```

定义 `simulate` 子命令。

它直接调用 `run_scenario()`，不用你手动开 server/send/receive。

`--room-size` 默认 2。

输出目录默认是 `outputs/adhoc`。

### L53

```python
args = parser.parse_args()
```

解析命令行参数。

结果放到 `args` 对象中。

### L55-L76

```python
if args.command == "server":
    server = UDPRelayServer(
        args.host,
        args.port,
        impairment=NetworkImpairment(
            loss_rate=args.loss_rate,
            duplicate_rate=args.duplicate_rate,
            min_delay_ms=args.min_delay_ms,
            max_delay_ms=args.max_delay_ms,
        ),
    )
    server.start()
    print(f"relay listening on {args.host}:{server.bound_port()}")
    try:
        while True:
            time.sleep(1.0)
            print(json.dumps(server.snapshot_metrics(), ensure_ascii=False))
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
    return
```

如果子命令是 `server`，就创建 relay。

位置参数 `args.host`、`args.port` 传给服务器。

`NetworkImpairment(...)` 根据命令行参数创建网络劣化配置。

启动服务器。

打印监听地址和端口。

进入无限循环，每秒打印一次服务器统计。

`KeyboardInterrupt` 是 Ctrl+C。

按 Ctrl+C 后跳出循环。

`finally` 保证服务器停止。

`return` 表示 server 分支结束，不继续执行下面分支。

### L78-L89

```python
if args.command == "send":
    sender = AudioSender(args.host, args.port)
    try:
        if args.wav:
            _, pcm = read_wav_mono_pcm16(args.wav)
        else:
            pcm = generate_demo_pcm(duration_s=args.duration)
        result = sender.stream_pcm(args.room, args.participant, pcm)
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
    finally:
        sender.close()
    return
```

如果子命令是 `send`，创建发送端。

如果提供了 wav 路径，就读取 wav 的 PCM。

`_, pcm` 表示忽略采样率。

否则生成 demo PCM。

调用 `stream_pcm()` 发送。

`result.__dict__` 把 dataclass 实例字段转成字典。

打印发送统计 JSON。

最后关闭发送端。

### L91-L98

```python
if args.command == "receive":
    receiver = AudioReceiver(args.host, args.port)
    try:
        result = receiver.receive_to_wav(args.room, args.participant, args.output)
        print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
    finally:
        receiver.close()
    return
```

如果子命令是 `receive`，创建接收端。

调用 `receive_to_wav()` 加入房间并保存音频。

打印接收统计。

最后关闭接收端。

### L100-L112

```python
if args.command == "simulate":
    summary = run_scenario(
        name="adhoc",
        room_size=args.room_size,
        impairment=NetworkImpairment(
            loss_rate=args.loss_rate,
            duplicate_rate=args.duplicate_rate,
            min_delay_ms=args.min_delay_ms,
            max_delay_ms=args.max_delay_ms,
        ),
        output_root=args.output_dir,
    )
    print(json.dumps(summary.__dict__, ensure_ascii=False, indent=2))
```

如果子命令是 `simulate`，直接运行一个场景。

场景名固定为 `adhoc`。

房间人数来自命令行。

网络劣化配置来自命令行。

输出目录来自命令行。

最后打印场景总结。

### L115-L116

```python
if __name__ == "__main__":
    main()
```

直接运行该脚本时执行 `main()`。

被 import 时不自动执行。

## 11. __init__.py

### L1

```python
"""Standalone UDP audio communication demo for 1v1 and 1vN experiments."""
```

这是包文档字符串，说明这个包是独立 UDP 音频通信 demo。

### L3

```python
from .eval import run_full_evaluation
```

把 `run_full_evaluation` 暴露到包顶层。

别人可以写 `from audio_comm_test1 import run_full_evaluation`。

### L5

```python
__all__ = ["run_full_evaluation"]
```

定义公开 API 列表。

当别人写 `from audio_comm_test1 import *` 时，只导入这里列出的名字。

## 12. tests：测试文件

测试代码虽然短，但很重要。它告诉你作者认为哪些行为必须保证。

### tests/conftest.py L1-L7

```python
from __future__ import annotations
import sys
from pathlib import Path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
```

`conftest.py` 是 pytest 自动识别的配置文件。

它把项目 `src` 目录加入 Python 搜索路径。

`Path(__file__).resolve()` 是当前测试配置文件绝对路径。

`.parents[1]` 是向上两级，也就是项目根目录。

这样测试文件能 import `audio_comm_test1`。

### tests/test_codec.py L1-L3

```python
from audio_comm_test1.audio import generate_demo_pcm, pcm_snr_db
from audio_comm_test1.codec import MuLawCodec
```

导入生成测试音频和计算 SNR 的函数。

导入 mu-law codec。

### tests/test_codec.py L5-L9

```python
def test_mulaw_roundtrip_quality_is_reasonable():
    codec = MuLawCodec()
    pcm = generate_demo_pcm(duration_s=1.0)
    decoded = codec.decode(codec.encode(pcm))
    assert pcm_snr_db(pcm, decoded) > 25.0
```

定义一个测试：mu-law 编码再解码后，质量应该还可以。

创建 codec。

生成 1 秒测试 PCM。

先编码，再解码。

计算原始 PCM 和解码 PCM 的 SNR。

断言 SNR 大于 25dB。

如果小于等于 25，说明编码链路质量异常，测试失败。

### tests/test_jitter.py L1-L2

```python
from audio_comm_test1.jitter import AdaptiveJitterBuffer
from audio_comm_test1.packet import MediaPacket
```

导入 jitter buffer 和媒体包。

### tests/test_jitter.py L5-L20

```python
def test_jitter_buffer_conceals_missing_packet():
    buffer = AdaptiveJitterBuffer(frame_duration_ms=20, initial_prefill_frames=2, max_prefill_frames=2, start_sequence=10)

    first = MediaPacket(sequence=10, timestamp=0, sender_id=1, send_time_ms=1000, frame_samples=160, payload=b"A" * 160)
    third = MediaPacket(sequence=12, timestamp=320, sender_id=1, send_time_ms=1040, frame_samples=160, payload=b"B" * 160)

    buffer.push(first, 1010)
    buffer.push(third, 1060)

    assert buffer.ready()
    packet, concealed = buffer.pop()
    assert packet is not None and not concealed

    packet, concealed = buffer.pop()
    assert packet is None and concealed
    assert buffer.stats.concealed == 1
```

这个测试故意跳过序号 11。

buffer 从序号 10 开始播放。

预缓存固定 2 帧。

`first` 是第 10 包。

`third` 是第 12 包。

没有第 11 包。

推入两个包后，buffer 应该 ready。

第一次 pop 应该拿到第 10 包，不需要隐藏。

第二次 pop 期待第 11 包，但它不存在。

所以返回 `packet is None` 且 `concealed is True`。

最后检查隐藏帧统计等于 1。

### tests/test_end_to_end.py L1-L4

```python
from pathlib import Path
from audio_comm_test1.eval import run_scenario
from audio_comm_test1.relay import NetworkImpairment
```

导入路径类型。

导入场景运行函数。

导入网络劣化配置。

### tests/test_end_to_end.py L7-L20

```python
def test_end_to_end_1v3_streaming(tmp_path: Path):
    summary = run_scenario(
        name="pytest_1v3",
        room_size=4,
        impairment=NetworkImpairment(loss_rate=0.03, duplicate_rate=0.01, min_delay_ms=5, max_delay_ms=20),
        output_root=tmp_path,
        duration_s=1.2,
    )

    assert summary.room_size == 4
    assert len(summary.receivers) == 3
    assert summary.average_snr_db > 8.0
    assert summary.average_concealment_ratio < 0.25
    assert summary.relay["media_forwarded"] > 0
```

这是端到端测试。

`tmp_path` 是 pytest 提供的临时目录。

运行一个 1v3 场景。

`room_size=4` 表示 1 个 Alice 加 3 个接收者。

网络劣化是 3% 丢包、1% 重复、5 到 20ms 延迟。

输出写到临时目录，测试结束后不污染项目目录。

音频长度缩短为 1.2 秒，让测试更快。

断言房间人数正确。

断言有 3 个接收端结果。

断言平均 SNR 大于 8dB。

断言丢包隐藏比例小于 25%。

断言 relay 确实转发过媒体包。

## 13. 一次完整调用链复盘

运行：

```bash
python3 voice_eval.py
```

真实调用顺序如下：

1. `voice_eval.py` 计算项目根目录，把 `src` 加入 import 路径。
2. `voice_eval.py` 调用 `run_full_evaluation(outputs)`。
3. `run_full_evaluation()` 定义三个场景。
4. 每个场景调用 `run_scenario()`。
5. `run_scenario()` 用 `generate_demo_pcm()` 生成标准答案音频。
6. `run_scenario()` 用 `write_wav_mono_pcm16()` 保存 `reference.wav`。
7. `run_scenario()` 创建并启动 `UDPRelayServer`。
8. `run_scenario()` 为 Bob/Carol/Dave 创建接收线程。
9. 每个接收线程创建 `AudioReceiver`。
10. `AudioReceiver` 用 `UDPControlClient.register()` 向 relay 注册。
11. `AudioReceiver` 启动 `_recv_loop()` 等待媒体包。
12. 主线程确认接收端 ready。
13. 主线程创建 `AudioSender`。
14. `AudioSender.stream_pcm()` 注册 Alice。
15. `stream_pcm()` 调用 `frame_pcm()` 把 PCM 切成 20ms 帧。
16. 每一帧通过 `MuLawCodec.encode()` 压缩。
17. 每一帧封装成 `MediaPacket`。
18. `MediaPacket.to_bytes()` 生成 UDP bytes。
19. Alice 通过 UDP 发给 relay。
20. relay 的 `_recv_loop()` 收到包。
21. relay 的 `_handle_media()` 验证包并查房间。
22. relay 的 `_forward_with_impairment()` 模拟丢包、重复、延迟、损坏。
23. relay 的 `_dispatch_loop()` 到时间后把包发给接收者。
24. 接收者 `_recv_loop()` 收到包。
25. 接收者用 `MediaPacket.from_bytes()` 解析。
26. 接收者把包推入 `AdaptiveJitterBuffer.push()`。
27. 播放循环调用 `AdaptiveJitterBuffer.pop()` 按序号取包。
28. 有包就 `MuLawCodec.decode()` 解码。
29. 没包就 `MuLawCodec.plc()` 用上一帧衰减补偿。
30. 接收端把所有 PCM 帧拼起来写成 wav。
31. `eval.py` 读取接收端 wav。
32. `pcm_snr_db()` 计算接收音频和参考音频的 SNR。
33. `eval.py` 汇总 sender、receiver、relay 指标。
34. `run_full_evaluation()` 写出 `outputs/eval_report.json`。
35. `voice_eval.py` 把报告打印到终端。

## 14. 专业扩展：这个 demo 和真实语音系统差在哪里

这个 demo 已经包含实时语音的核心骨架：分帧、编码、包头、UDP、序号、时间戳、jitter buffer、PLC、质量评估。

但真实生产系统还需要更多东西。

第一，编码器通常会换成 Opus。Opus 对语音和音乐都更强，支持码率自适应和更好的丢包恢复。

第二，音频前处理需要 AEC、NS、AGC。AEC 是回声消除，NS 是降噪，AGC 是自动增益。

第三，公网通话需要 NAT 穿透，也就是 STUN、TURN、ICE。

第四，安全层需要加密和鉴权，比如 SRTP 或 DTLS-SRTP。

第五，多人通话要决定 SFU 还是 MCU。当前 relay 更接近 SFU，只转发不混音。

第六，真实系统还要处理时钟漂移。不同设备声卡时钟不完全一致，长时间通话可能慢慢错位。

所以这个项目非常适合作为“理解实时音频通信底层链路”的教学 demo，但不是可以直接上线的通话产品。

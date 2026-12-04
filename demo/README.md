# Mini Video Pipeline：一条命令，从稿子到成片

一个能直接跑的精简版流水线。写好一份旁白稿（JSON），运行一条命令，得到一条带配音、字幕、动画图解的横版视频，外加封面和质检报告。

方法和取舍见上一级目录的 Skill；这里是能动手跑的那一半。

## 它做了什么

1. **自检稿子**：估算时长、检查承诺类用词和阿拉伯数字。
2. **逐句配音**：每句字幕单独配音，所以字幕时间是精确的，不需要语音识别对齐。
3. **排时间线**：按配音长短算出每镜起止、每句字幕起止，以及镜内每个元素出现的时刻。
4. **画面渲染**：每一镜是一段 HTML，无头浏览器逐帧截图，元素跟着旁白节拍出现。
5. **合成与质检**：FFmpeg 合成 MP4，自动检查时长、音视频轨和字幕节奏，结论分为通过、提醒、人工。

## 安装（macOS，约 5 分钟）

```bash
brew install ffmpeg
pip install -r requirements.txt
playwright install chromium
```

## 运行

```bash
python make_video.py examples/intro.json                 # 在线配音（edge-tts，需联网）
python make_video.py examples/intro.json --tts say       # macOS 自带语音，离线
python make_video.py examples/intro.json --tts silent --preview   # 不配音、半分辨率，几十秒看效果
python make_video.py examples/intro.json --bgm music.mp3 # 加背景音乐，自动压低并淡出
```

成片在 `output/<稿子名>/`：`<稿子名>.mp4`、`cover.png`、`qa.json`，过程文件在 `work/`。

## 稿子怎么写

参考 `examples/intro.json`。每一镜选一种版式：

| layout | 用途 | 需要的字段 |
|---|---|---|
| `hook` | 开场钩子 | `headline`、`sub` |
| `steps` | 流程，逐个点亮 | `headline`、`items`（文字列表） |
| `list` | 要点清单 | `headline`、`items` |
| `numbers` | 大数字，自动计数 | `headline`、`items`（`value`、`unit`、`label`） |
| `end` | 结尾 | `headline`、`sub`、`url`（可选） |

每镜都要有 `narration`（旁白）。写稿原则：每镜只讲一件事，每句不超过 22 字，数字写成中文读法，配音更自然。

全局字段：`theme`（mint / sky / lilac / peach / auto）、`voice`（edge-tts 音色名，默认 zh-CN-YunxiNeural）、`speed`（默认 1.1）、`target_seconds`（质检用的时长范围）、`brand`（左上角小字，可省略）。

## 和完整版的区别

这是为了演示和教学写的精简版：没有任务队列、夜跑编排、AI 视频镜头、多账号发布。完整的方法、口径和踩坑记录在上一级目录的 Skill 里。

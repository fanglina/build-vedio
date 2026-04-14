# Book Video Builder

一个用于批量生成“书摘短视频（抖音竖屏 9:16）”的 Python 工具。

当前更偏向“主打方案3：纸感抄书风（`bookish` 模板）”，适合做读书号/卖书号的批量素材生产。

## 功能概览（当前已支持）

- 从 `CSV/XLSX` 读取任务
- 按任务生成标题、封面短句、脚本、发布文案、话题标签（当前为 mock 文案，便于先打通流程）
- 真实配音：`edge-tts`（支持默认男声、更生活化的语速/音高）
- 使用 `ffprobe` 探测真实音频时长
- 自动字幕：生成 `SRT` 并叠加到视频（libass `subtitles` 滤镜）
- 封面图：生成 `cover.png`（`bookish` 为纸感风格）
- 背景：支持背景视频/背景图片
  - 背景素材随机选择
  - 图片背景自动加推拉动效（Ken Burns）
- 音频混音：人声 + BGM（钢琴等）
  - 人声轻后期（动态更稳 + 轻微回声感）
- 使用 `ffmpeg` 合成真实 `MP4`
- 批量回写任务状态到输入表
- 支持强制重跑：`--force`

## 安装

```bash
pip install -r requirements.txt
```

还需要本机安装并配置好：

- `ffmpeg`
- `ffprobe`

确保命令行可执行：

```bash
ffmpeg -version
ffprobe -version
```

## 环境变量（.env）

复制模板：

```bash
copy .env.example .env
```

常用配置说明：

- `USE_REAL_TTS=1`：启用真实配音（edge-tts）
- `FFMPEG_BIN` / `FFPROBE_BIN`：ffmpeg/ffprobe 路径（Windows 推荐写绝对路径）
- `DEFAULT_VOICE`：默认配音角色（建议男声生活化）
- `TTS_RATE` / `TTS_PITCH`：语速/音高（例如 `-8%`、`-10Hz`）
- `BGM_VOLUME`：背景音乐音量（建议 0.08~0.15）
- `VOICE_GAIN`：人声音量增益（建议 1.0~1.15）
- `ENABLE_VOICE_POST`：是否开启人声轻后期（1/0）

示例（Windows）：

```env
USE_REAL_TTS=1
FFMPEG_BIN=C:\ffmpeg\bin\ffmpeg.exe
FFPROBE_BIN=C:\ffmpeg\bin\ffprobe.exe
DEFAULT_VOICE=zh-CN-YunxiNeural
TTS_RATE=-8%
TTS_PITCH=-10Hz
BGM_VOLUME=0.12
VOICE_GAIN=1.05
ENABLE_VOICE_POST=1
```

## 输入文件（任务表）

默认读取：`data/input/books.csv`

核心字段：

- `id`
- `book_name`
- `author`
- `quote`
- `style`
- `audience`
- `template`：推荐 `bookish`
- `voice`：可留空
- `duration`
- `bg_group`：推荐 `book`
- `title_mode`
- `enable`
- `status`

### 关于 voice 的规则

- 如果 `voice` 为空：
  - 当 `template=bookish` 时，会自动使用更生活化男声：`zh-CN-YunxiNeural`
  - 其他模板则使用 `.env` 的 `DEFAULT_VOICE`

## 背景素材（强烈建议准备素材库）

放到这些目录（目录名就是 `bg_group`）：

```text
assets/backgrounds/book/
assets/backgrounds/default/
```

支持格式：
- 视频：`mp4` `mov` `mkv` `avi`
- 图片：`jpg` `jpeg` `png` `webp`

说明：
- 程序会在 `bg_group` 目录内随机选背景
- 如果是图片，会自动加推拉动效（更不“PPT”）
- 如果该组目录为空，会回退到 `cover.png` 做背景

## 背景音乐（BGM）

把 mp3 放到：

```text
assets/music/book/
```

支持：`mp3/wav/m4a/aac/flac/ogg`

说明：
- 会随机选一首 BGM
- 与人声混音输出到最终 `final.mp4`

## 运行

在项目根目录运行。

批量处理：

```bash
python main.py
```

指定输入文件：

```bash
python main.py --input data/input/books.csv
```

只处理单条任务：

```bash
python main.py --task-id 1
```

强制重跑（即使 status=done）：

```bash
python main.py --task-id 1 --force
```

## 输出结果

每条任务会生成到：`data/output/00x_书名/`

包含：

- `titles.txt`
- `cover_texts.txt`
- `script.txt`
- `publish.txt`
- `hashtags.txt`
- `voice.mp3`（或失败时降级为 `voice.wav`）
- `subtitle.srt`
- `cover.png`
- `final.mp4`
- `metadata.json`

## 当前实现说明

- 文案仍然是 mock 版：先用于跑通视频生产链路
- 视频为真实 `ffmpeg` 合成，字幕使用 libass `subtitles` 叠加
- 图片背景会自动做 Ken Burns 推拉动效
- 已支持 BGM 混音 + 人声轻后期（可用 `.env` 开关和调参）

## 下一步建议

1. 接入真实大模型（替换 mock 文案生成）
2. 增加多种 `bookish` 子模板（不同纸张、不同字体、不同字幕布局）
3. 做“背景不够长自动拼接多个背景视频 + 转场”
4. 增加发布辅助：一键导出封面、标题候选、标签集合

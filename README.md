# media-convert-tools

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)

两个「小众格式 → 普通格式」的命令行工具。这两种格式普通播放器和转换软件都搞不定，所以单独做了脚本。

| 脚本 | 解决的问题 |
|---|---|
| [`bilibili_m4s_to_mp4.py`](bilibili_m4s_to_mp4.py) | B 站客户端缓存的 m4s（音视频分离）→ 可播放的 mp4 |
| [`av3a_to_mp3.py`](av3a_to_mp3.py) | 网易云「臻音全景声」（av3a / AVS3-P3）m4a → 立体声 mp3 |

## 目录

- [1. B 站缓存 m4s → mp4](#1-b-站缓存-m4s--mp4)
- [2. av3a（Audio Vivid）m4a → mp3](#2-av3aaudio-vivid-m4a--mp3)
- [依赖一览](#依赖一览)
- [常见问题](#常见问题)
- [License](#license)

---

## 1. B 站缓存 m4s → mp4

B 站客户端把视频缓存在 `Videos/bilibili/<cid>/` 下，每个视频一个文件夹：

- `<cid>-1-30080.m4s`：视频流（H.264）
- `<cid>-1-30280.m4s`：音频流（AAC）
- `videoInfo.json`：元数据（含标题）

每个 m4s 开头有 9 字节的 ASCII `000000000` 前缀，脚本会自动剥掉，再用 ffmpeg `-c copy` 无损合并（不重编码，音画质不变）。

### 用法

```bash
# 需要 ffmpeg 在 PATH 里，或设置 FFMPEG 环境变量
python bilibili_m4s_to_mp4.py "C:\Users\你\Videos\bilibili\123456789"
```

默认输出到该文件夹里的 `<标题>.mp4`；也可用 `-o` 指定输出路径。

> 提示：B 站客户端自带 ffmpeg，在 `%APPDATA%\bilibili\ffmpeg\ffmpeg.exe`，脚本会自动优先使用它。

---

## 2. av3a（Audio Vivid）m4a → mp3

网易云「臻音全景声 / 沉浸声」的 `.m4a` 音频编码是 `av3a`（AVS3-P3 Audio Vivid），12 声道沉浸式音频。**标准 ffmpeg 解不了这个编码**（ffmpeg 有 AVS3 视频解码，但没有 AVS3 音频解码）。

脚本流程：

1. 解析 MP4 容器，抽出 `av3a` 裸流；
2. 调用开源解码器 [nilaoda/av3a_decoder](https://github.com/nilaoda/av3a_decoder) 解码成 12 声道 wav；
3. 按标准 5.1 下混成立体声（FL/FR/FC/SL/SR）；
4. 用 ffmpeg 编码成 320kbps mp3（含标题/歌手/专辑/封面）。

### 用法

```bash
python av3a_to_mp3.py "D:\素材\Madonna - Hung Up.m4a"
# 输出同目录下的 "Madonna - Hung Up.mp3"
```

可用 `-o` 指定输出路径，`-b` 指定码率（默认 320k）。

---

## 依赖一览

| 脚本 | 依赖 |
|---|---|
| `bilibili_m4s_to_mp4.py` | Python 3.8+、ffmpeg |
| `av3a_to_mp3.py` | Python 3.8+、numpy、ffmpeg、`av3a_decoder.exe` |

### 获取 av3a_decoder

从 [nilaoda/av3a_decoder releases](https://github.com/nilaoda/av3a_decoder/releases) 下载 `av3a_decoder_v0.2.zip`，解压得到 `av3a_decoder.exe`。然后任选其一：

- 放到本仓库的 `tools/` 目录下；或
- 设置环境变量 `AV3A_DECODER` 指向它的完整路径。

---

## 常见问题

**Q：av3a 解码为什么这么慢？**
A：解码器是单线程参考实现，12 声道解码约 25-30 分钟 / 5.6 分钟歌曲，属正常。

**Q：`.lrc` 歌词文件要不要一起转？**
A：不用。歌词是文本，不并入音频；保持与 mp3 同名即可被播放器自动加载。

**Q：会破坏原始文件吗？**
A：不会。两个脚本都只读原始文件、输出新文件。

---

## License

[MIT](LICENSE)

# media-convert-tools

两个小众格式转普通格式的命令行工具：

1. **`bilibili_m4s_to_mp4.py`** — 把 B 站客户端缓存的 m4s（视频流 + 音频流分离）无损合并成可播放的 mp4。
2. **`av3a_to_mp3.py`** — 把网易云「臻音全景声 / 沉浸声」（编码 `av3a`，即 AVS3-P3 / Audio Vivid）的 `.m4a` 转成立体声 mp3。

这两个格式都比较冷门，普通播放器 / 转换工具都搞不定，所以单独做了脚本。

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

## 2. av3a（Audio Vivid / AVS3-P3）m4a → mp3

网易云「臻音全景声 / 沉浸声」的 `.m4a` 音频编码是 `av3a`（AVS3-P3 Audio Vivid），12 声道沉浸式音频。**标准 ffmpeg 解不了这个编码**（ffmpeg 有 AVS3 视频解码，但没有 AVS3 音频解码）。

脚本流程：

1. 解析 MP4 容器，抽出 `av3a` 裸流；
2. 调用开源解码器 [nilaoda/av3a_decoder](https://github.com/nilaoda/av3a_decoder) 解码成 12 声道 wav；
3. 按标准 5.1 下混成立体声（FL/FR/FC/SL/SR）；
4. 用 ffmpeg 编码成 320kbps mp3（含标题/歌手/专辑/封面）。

### 前置依赖

- Python 3 + `numpy`
- `ffmpeg`（PATH 或 `FFMPEG` 环境变量）
- `av3a_decoder.exe`（见下）

### 获取 av3a_decoder

从 [nilaoda/av3a_decoder releases](https://github.com/nilaoda/av3a_decoder/releases) 下载 `av3a_decoder_v0.2.zip`，解压得到 `av3a_decoder.exe`。然后任选其一：

- 把 `av3a_decoder.exe` 放到本仓库的 `tools/` 目录下；或
- 设置环境变量 `AV3A_DECODER` 指向它的完整路径。

### 用法

```bash
python av3a_to_mp3.py "D:\素材\Madonna - Hung Up.m4a"
# 输出同目录下的 "Madonna - Hung Up.mp3"
```

可用 `-o` 指定输出路径，`-b` 指定码率（默认 320k）。

---

## 注意

- 两个脚本都是**无损 / 高质量**转换，不破坏原始文件。
- av3a 解码器是单线程参考实现，12 声道解码较慢（约 25-30 分钟 / 5.6 分钟歌曲），属正常现象。
- `.lrc` 歌词文件不并入音频，保持与 mp3 同名即可被播放器自动加载。

## License

MIT

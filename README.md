# media-convert-tools

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)

把 B 站客户端缓存的 m4s（音视频分离）无损合并成可播放 mp4 的命令行工具。

## 目录

- [B 站缓存 m4s → mp4](#b-站缓存-m4s--mp4)
- [依赖](#依赖)
- [常见问题](#常见问题)
- [免责声明](#免责声明)
- [License](#license)

---

## B 站缓存 m4s → mp4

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

## 依赖

| 脚本 | 依赖 |
|---|---|
| `bilibili_m4s_to_mp4.py` | Python 3.8+、ffmpeg |

---

## 常见问题

**Q：会破坏原始文件吗？**
A：不会。脚本只读原始文件、输出新文件。

---

## 免责声明

本项目仅供**技术学习**，以及对**自己已合法获取、且有权处理的内容**做格式转换与本地备份使用。

- 请遵守各平台的服务条款、用户协议，以及你所在地区的法律法规。
- 请勿将本项目用于任何侵权、盗版、绕过数字版权保护（DRM）或商业用途。
- 使用本项目产生的一切后果由使用者自行承担，作者不承担任何责任。

若权利人认为本项目侵犯其合法权益，请联系删除。

---

## License

[MIT](LICENSE)

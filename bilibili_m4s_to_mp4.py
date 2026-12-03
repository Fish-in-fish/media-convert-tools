#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B 站客户端缓存 m4s → mp4 无损合并。

B 站客户端把视频缓存在 Videos/bilibili/<cid>/ 下，每个视频一个文件夹：
  <cid>-1-30080.m4s   视频流 (H.264)
  <cid>-1-30280.m4s   音频流 (AAC)
  videoInfo.json      元数据 (title 等)

每个 .m4s 开头有 9 字节 ASCII "000000000" 前缀，需剥掉后才能被 ffmpeg 正确识别，
然后用 `-c copy` 无损合并（不重编码）。
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

PREFIX_LEN = 9


def find_ffmpeg():
    """按优先级找 ffmpeg：FFMPEG 环境变量 → B 站自带 → PATH。"""
    env = os.environ.get("FFMPEG")
    if env and os.path.isfile(env):
        return env
    if os.name == "nt":
        cand = os.path.expandvars(r"%APPDATA%\bilibili\ffmpeg\ffmpeg.exe")
        if os.path.isfile(cand):
            return cand
    p = shutil.which("ffmpeg")
    if p:
        return p
    raise SystemExit(
        "未找到 ffmpeg。请安装 ffmpeg 并加入 PATH，或设置 FFMPEG 环境变量指向 ffmpeg 可执行文件。"
    )


def strip_prefix(src, dst, n=PREFIX_LEN):
    with open(src, "rb") as f:
        data = f.read()
    if len(data) <= n:
        raise SystemExit(f"文件过小，无法剥前缀：{src}")
    with open(dst, "wb") as f:
        f.write(data[n:])


def safe_filename(s):
    return "".join("_" if c in '<>:"/\\|?*' else c for c in s).strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description="B 站缓存 m4s → mp4 无损合并")
    ap.add_argument("folder", help="bilibili 缓存目录（含 videoInfo.json 与两个 m4s）")
    ap.add_argument("-o", "--output", help="输出 mp4 路径；缺省输出到 folder 内的 <标题>.mp4")
    args = ap.parse_args(argv)

    folder = os.path.abspath(args.folder)
    if not os.path.isdir(folder):
        raise SystemExit(f"目录不存在：{folder}")

    video = audio = None
    for name in os.listdir(folder):
        if name.endswith("-1-30080.m4s"):
            video = os.path.join(folder, name)
        elif name.endswith("-1-30280.m4s"):
            audio = os.path.join(folder, name)
    if not video or not audio:
        raise SystemExit("未找到视频流(-1-30080.m4s)或音频流(-1-30280.m4s)")

    title = None
    info = os.path.join(folder, "videoInfo.json")
    if os.path.isfile(info):
        try:
            with open(info, encoding="utf-8") as f:
                title = json.load(f).get("title")
        except Exception:
            pass
    title = safe_filename(title) if title else os.path.basename(folder.rstrip(os.sep))

    ffmpeg = find_ffmpeg()
    with tempfile.TemporaryDirectory(prefix="bili_merge_") as tmp:
        v = os.path.join(tmp, "v.m4s")
        a = os.path.join(tmp, "a.m4s")
        strip_prefix(video, v)
        strip_prefix(audio, a)

        out = args.output or os.path.join(folder, title + ".mp4")
        cmd = [
            ffmpeg, "-y", "-loglevel", "error",
            "-i", v, "-i", a,
            "-c", "copy",
            "-map", "0:v:0", "-map", "1:a:0",
            out,
        ]
        r = subprocess.run(cmd)
        if r.returncode != 0:
            raise SystemExit(f"ffmpeg 合并失败（exit={r.returncode}）")

    print(f"OK -> {out}")


if __name__ == "__main__":
    main()

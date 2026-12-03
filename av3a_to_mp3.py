#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""av3a（Audio Vivid / AVS3-P3）m4a → 立体声 mp3。

网易云「臻音全景声 / 沉浸声」的 .m4a 音频编码是 av3a（AVS3-P3 Audio Vivid），
12 声道沉浸式音频，标准 ffmpeg 解不了码。

流程：
  1. 解析 MP4 容器，抽出 av3a 裸流；
  2. 用 nilaoda/av3a_decoder 解码成 12 声道 wav；
  3. 按标准 5.1 下混成立体声；
  4. 用 ffmpeg 编码成 mp3（含标题/歌手/专辑/封面）。

依赖：Python3 + numpy、ffmpeg、av3a_decoder.exe。
"""

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile

import numpy as np


# --------------------------------------------------------------------------- #
# MP4 解析：抽出 av3a 裸流
# --------------------------------------------------------------------------- #
def _box(f, pos, fsize):
    f.seek(pos)
    hdr = f.read(8)
    if len(hdr) < 8:
        return None
    size, typ = struct.unpack(">I4s", hdr)
    typ = typ.decode("latin1")
    hlen = 8
    if size == 1:
        size = struct.unpack(">Q", f.read(8))[0]
        hlen = 16
    elif size == 0:
        size = fsize - pos
    return {"type": typ, "start": pos, "hlen": hlen, "size": size, "end": pos + size}


def _children(f, box):
    p = box["start"] + box["hlen"]
    end = box["end"]
    while p + 8 <= end:
        b = _box(f, p, end)
        if b is None:
            break
        yield b
        p = b["end"]


def _desc(f, box, path):
    if not path:
        return box
    for c in _children(f, box):
        if c["type"] == path[0]:
            r = _desc(f, c, path[1:])
            if r is not None:
                return r
    return None


def extract_av3a(src, dst):
    fsize = os.path.getsize(src)
    with open(src, "rb") as f:
        moov = None
        p = 0
        while p + 8 <= fsize:
            b = _box(f, p, fsize)
            if b is None:
                break
            if b["type"] == "moov":
                moov = b
            p = b["end"]
        if moov is None:
            raise SystemExit("未找到 moov，可能不是标准 MP4")

        trak = None
        for t in _children(f, moov):
            if t["type"] != "trak":
                continue
            stsd = _desc(f, t, ["mdia", "minf", "stbl", "stsd"])
            if stsd is None:
                continue
            f.seek(stsd["start"] + stsd["hlen"] + 8)
            ent = f.read(8)
            if len(ent) < 8:
                continue
            _, etyp = struct.unpack(">I4s", ent)
            if etyp.decode("latin1") == "av3a":
                trak = t
                break
        if trak is None:
            raise SystemExit("未找到 av3a 音轨：该文件可能不是 Audio Vivid（av3a）编码")

        stbl = _desc(f, trak, ["mdia", "minf", "stbl"])
        stsz = stco = co64 = stsc = None
        for c in _children(f, stbl):
            if c["type"] == "stsz":
                stsz = c
            elif c["type"] == "stco":
                stco = c
            elif c["type"] == "co64":
                co64 = c
            elif c["type"] == "stsc":
                stsc = c
        if stsz is None or stsc is None or (stco is None and co64 is None):
            raise SystemExit("stbl 缺少必要 box")

        f.seek(stsz["start"] + stsz["hlen"] + 4)
        sample_size = struct.unpack(">I", f.read(4))[0]
        sample_count = struct.unpack(">I", f.read(4))[0]
        if sample_size == 0:
            sizes = list(struct.unpack(">%dI" % sample_count, f.read(sample_count * 4)))
        else:
            sizes = [sample_size] * sample_count

        off_box = stco if stco is not None else co64
        wide = co64 is not None
        f.seek(off_box["start"] + off_box["hlen"] + 4)
        chunk_count = struct.unpack(">I", f.read(4))[0]
        if wide:
            offsets = list(struct.unpack(">%dQ" % chunk_count, f.read(chunk_count * 8)))
        else:
            offsets = list(struct.unpack(">%dI" % chunk_count, f.read(chunk_count * 4)))

        f.seek(stsc["start"] + stsc["hlen"] + 4)
        entry_count = struct.unpack(">I", f.read(4))[0]
        entries = [struct.unpack(">III", f.read(12)) for _ in range(entry_count)]

        chunk_spp = []
        for i in range(1, chunk_count + 1):
            spp = 1
            for fc, s, _sdi in entries:
                if i >= fc:
                    spp = s
                else:
                    break
            chunk_spp.append(spp)

        written = 0
        with open(dst, "wb") as o:
            si = 0
            for ci in range(chunk_count):
                f.seek(offsets[ci])
                for _ in range(chunk_spp[ci]):
                    if si >= sample_count:
                        break
                    o.write(f.read(sizes[si]))
                    si += 1
            written = si
    print(f"  提取 av3a 裸流：{written}/{sample_count} 采样")


# --------------------------------------------------------------------------- #
# 工具定位
# --------------------------------------------------------------------------- #
def find_ffmpeg():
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
    raise SystemExit("未找到 ffmpeg。请安装并加入 PATH，或设置 FFMPEG 环境变量。")


def find_av3a_decoder():
    env = os.environ.get("AV3A_DECODER")
    if env and os.path.isfile(env):
        return env
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "av3a_decoder.exe")
    if os.path.isfile(local):
        return local
    p = shutil.which("av3a_decoder.exe") or shutil.which("av3a_decoder")
    if p:
        return p
    raise SystemExit(
        "未找到 av3a_decoder.exe。请从 https://github.com/nilaoda/av3a_decoder/releases 下载，"
        "解压后放到本脚本的 tools/ 目录，或设置 AV3A_DECODER 环境变量。"
    )


def probe_metadata(ffmpeg, src):
    r = subprocess.run([ffmpeg, "-hide_banner", "-i", src], capture_output=True, text=True)
    meta = {}
    for line in (r.stderr or "").splitlines():
        line = line.strip()
        for key in ("title", "artist", "album"):
            if line.lower().startswith(key) and ":" in line:
                meta[key] = line.split(":", 1)[1].strip()
    return meta


def extract_cover(ffmpeg, src, dst):
    r = subprocess.run(
        [ffmpeg, "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-c", "copy", dst]
    )
    return r.returncode == 0 and os.path.isfile(dst) and os.path.getsize(dst) > 0


# --------------------------------------------------------------------------- #
# 下混：12 声道 -> 立体声
# --------------------------------------------------------------------------- #
def downmix(wav_in, wav_out):
    with open(wav_in, "rb") as f:
        head = f.read(44)
        f.seek(44)
        raw = f.read()

    channels = struct.unpack("<H", head[22:24])[0]
    sample_rate = struct.unpack("<I", head[24:28])[0]
    bits = struct.unpack("<H", head[34:36])[0]
    if channels != 12 or bits != 16:
        raise SystemExit(f"期望 12 声道 16bit，实际 {channels} 声道 {bits}bit")

    data = np.frombuffer(raw, dtype="<i2").reshape(-1, 12).astype(np.float64)
    FL, FR, FC, SL, SR = data[:, 0], data[:, 1], data[:, 2], data[:, 4], data[:, 5]
    L = np.clip(FL + 0.7071 * FC + 0.5 * SL, -32768, 32767).astype("<i2")
    R = np.clip(FR + 0.7071 * FC + 0.5 * SR, -32768, 32767).astype("<i2")
    stereo = np.stack([L, R], axis=1).reshape(-1).tobytes()

    with open(wav_out, "wb") as o:
        o.write(b"RIFF")
        o.write(struct.pack("<I", 36 + len(stereo)))
        o.write(b"WAVEfmt ")
        o.write(struct.pack("<IHHIIHH", 16, 1, 2, sample_rate, sample_rate * 4, 4, 16))
        o.write(b"data")
        o.write(struct.pack("<I", len(stereo)))
        o.write(stereo)
    return len(L)


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description="av3a (Audio Vivid) m4a → 立体声 mp3")
    ap.add_argument("input", help="av3a 编码的 .m4a 文件")
    ap.add_argument("-o", "--output", help="输出 mp3 路径；缺省为同名 .mp3")
    ap.add_argument("-b", "--bitrate", default="320k", help="mp3 码率，默认 320k")
    args = ap.parse_args(argv)

    src = os.path.abspath(args.input)
    if not os.path.isfile(src):
        raise SystemExit(f"文件不存在：{src}")
    out = args.output or os.path.splitext(src)[0] + ".mp3"

    ffmpeg = find_ffmpeg()
    decoder = find_av3a_decoder()

    with tempfile.TemporaryDirectory(prefix="av3a_") as tmp:
        es = os.path.join(tmp, "in.av3a")
        wav12 = os.path.join(tmp, "decoded.wav")
        wav2 = os.path.join(tmp, "stereo.wav")
        cover = os.path.join(tmp, "cover.jpg")

        print("[1/4] 提取 av3a 裸流")
        extract_av3a(src, es)

        print("[2/4] 解码 12 声道 wav（单线程，约 25-30 分钟/5.6分钟歌曲）")
        r = subprocess.run([decoder, es, wav12])
        if r.returncode != 0 or not os.path.isfile(wav12):
            raise SystemExit("av3a_decoder 解码失败")

        print("[3/4] 下混立体声")
        downmix(wav12, wav2)

        print("[4/4] 编码 mp3")
        meta = probe_metadata(ffmpeg, src)
        cmd = [ffmpeg, "-y", "-loglevel", "error", "-i", wav2]
        if extract_cover(ffmpeg, src, cover):
            cmd += ["-i", cover, "-map", "0:a:0", "-map", "1:v:0", "-c:v", "copy",
                    "-metadata:s:v", "title=Album cover",
                    "-metadata:s:v", "comment=Cover (front)"]
        else:
            cmd += ["-map", "0:a:0"]
        cmd += ["-c:a", "libmp3lame", "-b:a", args.bitrate, "-id3v2_version", "3"]
        for k in ("title", "artist", "album"):
            if meta.get(k):
                cmd += ["-metadata", f"{k}={meta[k]}"]
        cmd += [out]
        r = subprocess.run(cmd)
        if r.returncode != 0:
            raise SystemExit("mp3 编码失败")

    print(f"OK -> {out}")


if __name__ == "__main__":
    main()

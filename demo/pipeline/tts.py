"""逐句配音。backend: edge（默认，需联网）/ say（macOS 自带）/ silent（无声，按字数估时长，用来测试）。"""
import asyncio
import os
import shutil
import subprocess
import wave

from .script import chars

SR = 24000


def _to_wav(src, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", str(SR), "-ac", "1", "-sample_fmt", "s16", dst], check=True)


def _silence(path, seconds):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b"\x00\x00" * int(SR * seconds))


def duration(path):
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def synth(text, out_wav, backend="edge", voice=None, speed=1.1):
    tmp = out_wav + ".src"
    if backend == "silent":
        _silence(out_wav, max(0.6, chars(text) / (4.5 * speed)))
    elif backend == "edge":
        try:
            import edge_tts
        except ImportError:
            raise SystemExit("缺少 edge-tts：pip install edge-tts；或改用 --tts say / --tts silent")
        rate = f"{round((speed - 1) * 100):+d}%"
        comm = edge_tts.Communicate(text, voice or "zh-CN-YunxiNeural", rate=rate)
        asyncio.run(comm.save(tmp + ".mp3"))
        _to_wav(tmp + ".mp3", out_wav)
        os.remove(tmp + ".mp3")
    elif backend == "say":
        if not shutil.which("say"):
            raise SystemExit("当前系统没有 say 命令（只有 macOS 有）")
        subprocess.run(["say", "-v", voice or "Tingting", "-r", str(int(190 * speed)), "-o", tmp + ".aiff", text], check=True)
        _to_wav(tmp + ".aiff", out_wav)
        os.remove(tmp + ".aiff")
    else:
        raise SystemExit(f"不认识的配音方式：{backend}")
    return duration(out_wav)


def join(parts, out_wav):
    """parts: [(wav路径或None, 秒数)]，None 表示一段静音。"""
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        for path, sec in parts:
            if path is None:
                w.writeframes(b"\x00\x00" * int(SR * sec))
            else:
                with wave.open(path) as r:
                    w.writeframes(r.readframes(r.getnframes()))

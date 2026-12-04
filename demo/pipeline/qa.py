"""成片自检：时长、字幕节奏、文件完整性。只分拣，不拦截。"""
import json
import subprocess


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    return float(j["format"]["duration"]), sorted(s["codec_type"] for s in j["streams"])


def check(mp4, tl, target):
    issues, warns = [], []
    dur, streams = probe(mp4)
    if streams != ["audio", "video"]:
        issues.append(f"音视频轨不全：{streams}")
    lo, hi = target
    if not lo <= dur <= hi:
        warns.append(f"时长 {dur:.1f} 秒，不在 {lo}–{hi} 秒")
    short = [s["text"] for s in tl["subs"] if s["end"] - s["start"] < 0.7]
    if short:
        warns.append(f"{len(short)} 句字幕停留不到 0.7 秒：{short[:3]}")
    level = "人工" if issues else ("提醒" if warns else "通过")
    return {"结论": level, "时长秒": round(dur, 2), "字幕句数": len(tl["subs"]), "问题": issues, "提醒": warns}

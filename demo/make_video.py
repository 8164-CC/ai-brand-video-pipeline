#!/usr/bin/env python3
"""一条命令：旁白稿 JSON → 带配音、字幕、动画图解的横版成片。

用法：
  python make_video.py examples/intro.json
  python make_video.py examples/intro.json --tts say          # macOS 自带语音，离线
  python make_video.py examples/intro.json --tts silent --preview   # 不配音，半分辨率快速预览
"""
import argparse
import json
import os
import time

from pipeline import qa, render, script, timeline, tts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default="output")
    ap.add_argument("--tts", default="edge", choices=["edge", "say", "silent"])
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--preview", action="store_true", help="半分辨率、15 帧，快速看效果")
    ap.add_argument("--bgm", help="背景音乐文件（可选），自动压低音量并淡出")
    a = ap.parse_args()

    t0 = time.time()
    data = script.load(a.script)
    speed = a.speed or data.get("speed", 1.1)
    name = os.path.splitext(os.path.basename(a.script))[0]
    out = os.path.join(a.out, name)
    work = os.path.join(out, "work")
    os.makedirs(work, exist_ok=True)

    print("① 自检稿子")
    problems, notes = script.check(data, speed)
    for n in notes: print("  ·", n)
    for p in problems: print("  ✗", p)

    print(f"② 逐句配音（{a.tts}）")
    sub_files = []
    for i, s in enumerate(data["scenes"]):
        items = []
        for k, text in enumerate(script.split_subs(s["narration"])):
            wav = os.path.join(work, f"s{i}_{k}.wav")
            items.append((text, wav, tts.synth(text, wav, a.tts, a.voice or data.get("voice"), speed)))
        sub_files.append(items)

    print("③ 排时间线")
    tl, parts = timeline.build(data, sub_files)
    audio = os.path.join(work, "voice.wav")
    tts.join(parts, audio)
    with open(os.path.join(work, "timeline.json"), "w", encoding="utf-8") as f:
        json.dump(tl, f, ensure_ascii=False, indent=1)
    print(f"  · 总长 {tl['duration']:.1f} 秒，{len(tl['subs'])} 句字幕")

    print("④ 画面渲染与合成")
    html = render.build_html(data, tl)
    with open(os.path.join(work, "scenes.html"), "w", encoding="utf-8") as f:
        f.write(html)
    mp4 = os.path.join(out, f"{name}.mp4")
    render.render(html, mp4, audio, tl["duration"], fps=15 if a.preview else a.fps,
                  scale=0.5 if a.preview else 1.0, cover_png=os.path.join(out, "cover.png"), bgm=a.bgm)

    print("⑤ 成片质检")
    report = qa.check(mp4, tl, data.get("target_seconds", [20, 70]))
    report["稿子问题"] = problems
    report["耗时秒"] = round(time.time() - t0, 1)
    with open(os.path.join(out, "qa.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print(f"  · 结论：{report['结论']}  时长 {report['时长秒']} 秒  用时 {report['耗时秒']} 秒")
    for x in report["问题"] + report["提醒"]: print("  ·", x)
    print(f"完成：{mp4}")


if __name__ == "__main__":
    main()

"""把逐句配音的时长排成时间线：每镜起止、每句字幕起止、镜内每个元素出现的时刻。"""

LEAD, GAP, SCENE_GAP, TAIL = 0.5, 0.15, 0.45, 1.5


def beats(scene):
    if scene["layout"] in ("steps", "list", "numbers"):
        return len(scene.get("items", []))
    return 2 if scene["layout"] == "end" else 1


def build(data, sub_files):
    """sub_files[i] = 第 i 镜的 [(字幕文本, wav 路径, 秒数)]。返回时间线和拼音频用的片段表。"""
    t, scenes, subs, audio = LEAD, [], [], [(None, LEAD)]
    for i, (scene, items) in enumerate(zip(data["scenes"], sub_files)):
        start = t if i == 0 else t
        starts = []
        for k, (text, path, sec) in enumerate(items):
            starts.append(t)
            subs.append({"text": text, "start": round(t, 3), "end": round(t + sec, 3)})
            audio.append((path, sec))
            t += sec
            if k < len(items) - 1:
                audio.append((None, GAP)); t += GAP
        last = i == len(data["scenes"]) - 1
        pad = TAIL if last else SCENE_GAP
        audio.append((None, pad)); t += pad
        s0 = 0.0 if i == 0 else start
        dur = t - s0
        rel = [x - s0 for x in starts]
        n = beats(scene)
        if len(rel) >= n + 1:
            cue = [rel[j] for j in range(1, n + 1)]
        elif len(rel) == n:
            cue = [0.35] + rel[1:n]
        else:
            lo, hi = 0.6, max(0.8, dur * 0.7)
            cue = [lo + (hi - lo) * j / max(1, n - 1) for j in range(n)]
        scenes.append({"id": f"s{i}", "start": round(s0, 3), "end": round(t, 3), "cues": [0.0] + [round(c, 3) for c in cue]})
    return {"scenes": scenes, "subs": subs, "duration": round(t, 3)}, audio

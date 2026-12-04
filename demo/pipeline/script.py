"""读稿、切字幕句、自检。"""
import json
import re

CUT = r"(?<=[，。！？；,!?;])"
STRIP = r"[\s，。！？、；：,.!?;:“”\"'（）()《》—…·\-]"
BANNED = ["包过", "保证", "稳赚", "100%", "零风险", "躺赚"]
LAYOUTS = {"hook", "steps", "list", "numbers", "end"}


def chars(s):
    return len(re.sub(STRIP, "", s))


def split_subs(text, max_len=22):
    """按标点切成字幕句；不超过 2 个字的尾巴并回上一句；过长的句子再按顿号或长度切。"""
    parts = [p.strip() for p in re.split(CUT, text.strip()) if p.strip()]
    merged = []
    for p in parts:
        if merged and chars(p) <= 2:
            merged[-1] += p
        else:
            merged.append(p)
    # 太短的半句（≤4 字）并到下一句，避免字幕一闪而过
    joined = []
    for p in merged:
        if joined and chars(joined[-1]) <= 4 and chars(joined[-1] + p) <= max_len:
            joined[-1] += p
        else:
            joined.append(p)
    out = []
    for p in joined:
        while chars(p) > max_len:
            cut = p.rfind("、", 0, max_len + 1)
            cut = cut + 1 if cut > 4 else max_len
            out.append(p[:cut])
            p = p[cut:]
        if p:
            out.append(p)
    return out


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not data.get("scenes"):
        raise SystemExit("稿子里没有 scenes")
    for i, s in enumerate(data["scenes"], 1):
        if s.get("layout") not in LAYOUTS:
            raise SystemExit(f"第 {i} 镜的 layout 必须是 {sorted(LAYOUTS)} 之一")
        if not s.get("narration"):
            raise SystemExit(f"第 {i} 镜缺少 narration（旁白）")
    return data


def check(data, speed):
    """返回 (问题列表, 提示列表)。问题建议改，提示仅供参考。"""
    problems, notes = [], []
    text = "".join(s["narration"] for s in data["scenes"])
    n = chars(text)
    est = n / (4.5 * speed)
    notes.append(f"旁白 {n} 字，{len(data['scenes'])} 镜，按语速 {speed} 预计约 {est:.0f} 秒")
    lo, hi = data.get("target_seconds", [20, 70])
    if not lo <= est <= hi:
        problems.append(f"预计时长 {est:.0f} 秒不在 {lo}–{hi} 秒之间")
    for w in BANNED:
        if w in text:
            problems.append(f"出现承诺类用词：{w}")
    if re.search(r"\d", text):
        notes.append("旁白里有阿拉伯数字，配音读法可能不理想，建议写成中文读法")
    return problems, notes

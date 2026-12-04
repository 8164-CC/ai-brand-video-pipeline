#!/usr/bin/env python3
"""旁白稿自检：字数→预计时长、单句长度、镜数、阿拉伯数字、禁用词、系列依赖。

用法：python check_script.py 旁白.txt [--speed 1.1] [--min 260] [--max 290] [--max-sentence 22] [--scenes 4-6]
旁白.txt：一个段落 = 一镜，段落之间空一行。
退出码：0 无问题；1 有需要改的问题。
"""
import argparse, re, sys

BANNED = ["包过", "保证就业", "稳拿", "100%", "百分百", "零风险", "回本", "躺赚"]
SERIES = ["上一期", "上期", "下一期", "第二个该问", "第三个该问", "前面说过", "上一条"]
CHARS_PER_SEC_AT_1 = 4.5
INTRO_OUTRO_SEC = 6

def count_chars(t):
    return len(re.sub(r"[\s，。！？、；：,.!?;:“”\"'（）()《》—…·-]", "", t))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--speed", type=float, default=1.1)
    ap.add_argument("--min", type=int, default=260)
    ap.add_argument("--max", type=int, default=290)
    ap.add_argument("--max-sentence", type=int, default=22)
    ap.add_argument("--scenes", default="4-6")
    a = ap.parse_args()
    text = open(a.file, encoding="utf-8").read().strip()
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    n = count_chars(text)
    sec = n / (CHARS_PER_SEC_AT_1 * a.speed) + INTRO_OUTRO_SEC
    problems, notes = [], []
    print(f"字数 {n}（目标 {a.min}–{a.max}），镜数 {len(paras)}，预计成片约 {sec:.0f} 秒（语速 {a.speed}，含片头片尾 {INTRO_OUTRO_SEC} 秒）")
    if not a.min <= n <= a.max:
        problems.append(f"字数 {n} 不在 {a.min}–{a.max}")
    lo, hi = map(int, a.scenes.split("-"))
    if not lo <= len(paras) <= hi:
        problems.append(f"镜数 {len(paras)} 不在 {lo}–{hi}")
    for i, p in enumerate(paras, 1):
        for s in re.split(r"(?<=[，,。！？!?；;：])", p):
            s = s.strip()
            if s and count_chars(s) > a.max_sentence:
                problems.append(f"第{i}镜字幕句过长（{count_chars(s)}字）：{s}")
    for w in BANNED:
        if w in text: problems.append(f"禁用承诺词：{w}")
    for w in SERIES:
        if w in text: problems.append(f"依赖其他视频的说法：{w}（每条要能独立看）")
    nums = sorted(set(re.findall(r"\d+(?:\.\d+)?%?", text)))
    if nums:
        notes.append(f"阿拉伯数字 {nums}：配音前会转读法，确认读法无歧义（年份、型号、小数）")
    if "你" not in text:
        notes.append("全文没有“你”，开头可能不是观众自己的处境")
    for p in problems: print("✗", p)
    for x in notes: print("·", x)
    if not problems: print("✓ 没有必须改的问题")
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()

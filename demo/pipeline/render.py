"""用 HTML 画每一镜，无头浏览器逐帧截图，直接喂给 FFmpeg。"""
import hashlib
import html
import json
import subprocess

THEMES = {
    "mint":  {"bg": "#EEF8F3", "card": "#FFFFFF", "ink": "#1F3A34", "soft": "#5B7770", "accent": "#2FA37E", "accent2": "#FFB36B"},
    "sky":   {"bg": "#EEF4FB", "card": "#FFFFFF", "ink": "#1C2F4A", "soft": "#56677F", "accent": "#3B7DD8", "accent2": "#F2A541"},
    "lilac": {"bg": "#F4F1FA", "card": "#FFFFFF", "ink": "#2E2545", "soft": "#665D7C", "accent": "#7B5CD6", "accent2": "#F28CA0"},
    "peach": {"bg": "#FBF2EC", "card": "#FFFFFF", "ink": "#3A2A22", "soft": "#7A645A", "accent": "#E0784A", "accent2": "#3FA7A0"},
}


def pick_theme(data):
    name = data.get("theme", "auto")
    if name in THEMES:
        return name, THEMES[name]
    keys = sorted(THEMES)
    name = keys[int(hashlib.md5(data.get("title", "").encode()).hexdigest(), 16) % len(keys)]
    return name, THEMES[name]


e = html.escape


def scene_html(s, i):
    L = s["layout"]
    if L == "hook":
        return (f'<div class="hook"><div class="blob b1"></div><div class="blob b2"></div>'
                f'<h1 data-cue="0">{e(s.get("headline", ""))}</h1><p class="lead" data-cue="1">{e(s.get("sub", ""))}</p></div>')
    if L == "steps":
        items = s.get("items", [])
        row = ""
        for k, it in enumerate(items):
            if k:
                row += f'<div class="arrow" data-cue="{k + 1}"></div>'
            row += f'<div class="step" data-cue="{k + 1}"><b>{k + 1}</b><span>{e(it)}</span></div>'
        return f'<div class="pad"><h2 data-cue="0">{e(s.get("headline", ""))}</h2><div class="steps n{len(items)}">{row}</div></div>'
    if L == "list":
        cards = "".join(f'<div class="item" data-cue="{k + 1}"><i></i><span>{e(it)}</span></div>' for k, it in enumerate(s.get("items", [])))
        return f'<div class="pad"><h2 data-cue="0">{e(s.get("headline", ""))}</h2><div class="list">{cards}</div></div>'
    if L == "numbers":
        cells = ""
        for k, it in enumerate(s.get("items", [])):
            v = str(it.get("value", ""))
            num = (f'<em data-count="{e(v)}" data-cue="{k + 1}" data-dec="{len(v.split(".")[1]) if "." in v else 0}">{e(v)}</em>'
                   if v.replace(".", "", 1).isdigit() else f'<em>{e(v)}</em>')
            cells += f'<div class="num" data-cue="{k + 1}">{num}<small>{e(it.get("unit", ""))}</small><p>{e(it.get("label", ""))}</p></div>'
        return f'<div class="pad"><h2 data-cue="0">{e(s.get("headline", ""))}</h2><div class="nums">{cells}</div></div>'
    return (f'<div class="end"><div class="blob b1"></div><h1 data-cue="0">{e(s.get("headline", ""))}</h1>'
            f'<p class="lead" data-cue="1">{e(s.get("sub", ""))}</p>'
            + (f'<div class="url" data-cue="2">{e(s["url"])}</div>' if s.get("url") else "") + '</div>')


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:var(--bg)}
body{font-family:"PingFang SC","Noto Sans CJK SC","Source Han Sans SC","Microsoft YaHei",sans-serif;color:var(--ink)}
.scene{position:absolute;inset:0;display:none;overflow:hidden}
.cam{position:absolute;inset:0;transform-origin:50% 45%}
.brand{position:absolute;left:64px;top:48px;font-size:28px;font-weight:600;color:var(--soft);z-index:5}
.pad{position:absolute;inset:110px 140px 200px;display:flex;flex-direction:column;justify-content:center}
h1{font-size:112px;line-height:1.18;font-weight:800;letter-spacing:2px}
h2{font-size:76px;line-height:1.2;font-weight:800;margin-bottom:70px}
.lead{font-size:48px;line-height:1.4;color:var(--soft);margin-top:34px}
.hook,.end{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;padding:0 170px 120px}
.end{align-items:center;text-align:center}
.blob{position:absolute;border-radius:50%;opacity:.16}
.b1{width:760px;height:760px;right:-160px;top:-220px;background:var(--accent)}
.b2{width:420px;height:420px;right:300px;bottom:-140px;background:var(--accent2)}
.end .b1{left:-260px;right:auto;top:auto;bottom:-360px}
.url{margin-top:56px;font-size:40px;font-weight:700;color:var(--accent);background:var(--card);padding:18px 44px;border-radius:999px;box-shadow:0 10px 0 rgba(0,0,0,.06)}
.steps{display:flex;align-items:center;gap:0}
.step{flex:1;min-width:0;background:var(--card);border:4px solid var(--accent);border-radius:30px;padding:46px 18px;text-align:center;transition:none}
.step b{display:inline-flex;width:64px;height:64px;border-radius:50%;align-items:center;justify-content:center;background:var(--bg);color:var(--accent);font-size:34px;margin-bottom:22px}
.step span{display:block;font-size:44px;font-weight:700}
.step.lit{background:var(--accent);color:#fff}
.step.lit b{background:#fff}
.arrow{width:70px;height:6px;background:var(--soft);position:relative;flex:none;margin:0 6px;opacity:.5}
.arrow:after{content:"";position:absolute;right:-4px;top:-11px;border:14px solid transparent;border-left:20px solid var(--soft);border-right:0}
.list{display:grid;grid-template-columns:1fr 1fr;gap:34px 44px}
.item{display:flex;align-items:center;gap:30px;background:var(--card);border-radius:28px;padding:40px 44px;font-size:46px;font-weight:600;box-shadow:0 10px 0 rgba(0,0,0,.05)}
.item i{flex:none;width:30px;height:30px;border-radius:50%;background:var(--accent2)}
.nums{display:flex;gap:44px}
.num{flex:1;background:var(--card);border-radius:34px;padding:50px 40px;box-shadow:0 10px 0 rgba(0,0,0,.05)}
.num em{font-style:normal;font-size:150px;font-weight:800;color:var(--accent);line-height:1;font-variant-numeric:tabular-nums}
.num small{font-size:48px;font-weight:700;margin-left:10px;color:var(--accent)}
.num p{font-size:40px;color:var(--soft);margin-top:26px;line-height:1.35}
.sub{position:absolute;left:50%;bottom:62px;transform:translateX(-50%);max-width:1600px;background:var(--card);color:var(--ink);font-size:50px;font-weight:600;padding:18px 46px;border-radius:22px;box-shadow:0 8px 0 rgba(0,0,0,.06);white-space:nowrap;z-index:10}
.sub:empty{display:none}
"""

JS = """
const TL = __TL__;
const ease = x => { x = Math.min(1, Math.max(0, x)); return 1 - Math.pow(1 - x, 3); };
const scenes = TL.scenes.map(s => ({...s, el: document.getElementById(s.id)}));
const sub = document.querySelector('.sub');
window.seek = t => {
  for (const s of scenes) {
    const on = t >= s.start && t < s.end;
    s.el.style.display = on ? 'block' : 'none';
    if (!on) continue;
    const lt = t - s.start, d = s.end - s.start;
    s.el.querySelector('.cam').style.transform = 'scale(' + (1 + 0.03 * ease(lt / d)) + ')';
    s.el.querySelectorAll('[data-cue]').forEach(n => {
      const c = s.cues[+n.dataset.cue] ?? s.cues[s.cues.length - 1];
      if (!n.hasAttribute('data-count')) {
        const p = ease((lt - c + 0.2) / 0.55);
        n.style.opacity = p;
        n.style.transform = 'translateY(' + ((1 - p) * 34).toFixed(1) + 'px)';
        n.classList.toggle('lit', lt >= c + 0.25);
      } else {
        const v = parseFloat(n.dataset.count), p = ease((lt - c) / 1.1);
        n.textContent = (v / 2 + v / 2 * p).toFixed(+n.dataset.dec);
      }
    });
  }
  document.querySelectorAll('.blob').forEach((b, i) => {
    b.style.transform = 'translate(' + (24 * Math.sin(t * 0.35 + i)).toFixed(1) + 'px,' + (18 * Math.cos(t * 0.3 + i * 2)).toFixed(1) + 'px)';
  });
  const cur = TL.subs.find(x => t >= x.start && t < x.end);
  const txt = cur ? cur.text.replace(/[，。；,;]$/, '') : '';
  if (sub.textContent !== txt) sub.textContent = txt;
};
"""


def build_html(data, tl):
    _, th = pick_theme(data)
    vars_ = ";".join(f"--{k}:{v}" for k, v in th.items())
    brand = f'<div class="brand">{e(data["brand"])}</div>' if data.get("brand") else ""
    body = "".join(f'<section class="scene" id="s{i}"><div class="cam">{scene_html(s, i)}</div></section>' for i, s in enumerate(data["scenes"]))
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>:root{{{vars_}}}{CSS}</style></head>'
            f'<body>{brand}{body}<div class="sub"></div><script>{JS.replace("__TL__", json.dumps(tl, ensure_ascii=False))}</script></body></html>')


def render(html_text, out_mp4, audio_wav, duration, fps=30, scale=1.0, cover_png=None, cover_t=1.6, bgm=None):
    from playwright.sync_api import sync_playwright
    w, h = int(1920 * scale) // 2 * 2, int(1080 * scale) // 2 * 2
    n = int(duration * fps)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-i", audio_wav]
    if bgm:
        cmd += ["-stream_loop", "-1", "-i", bgm, "-filter_complex",
                f"[2:a]volume=0.12,afade=t=out:st={max(0, duration - 2):.2f}:d=2[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
                "-map", "0:v", "-map", "[a]"]
    cmd += ["-s", f"{w}x{h}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "160k", "-t", f"{duration:.3f}", "-movflags", "+faststart", out_mp4]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=scale)
        page.set_content(html_text, wait_until="load")
        page.evaluate("document.fonts.ready")
        if cover_png:
            page.evaluate(f"seek({cover_t})")
            page.screenshot(path=cover_png)
        for i in range(n):
            page.evaluate(f"seek({i / fps:.4f})")
            ff.stdin.write(page.screenshot(type="jpeg", quality=92))
            if i % (fps * 5) == 0:
                print(f"  渲染 {i / fps:.0f}/{duration:.0f} 秒", flush=True)
        b.close()
    ff.stdin.close()
    if ff.wait() != 0:
        raise SystemExit("FFmpeg 合成失败")

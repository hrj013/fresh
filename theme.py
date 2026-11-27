"""계절 테마: 대한민국 계절(KST)에 맞춰 나무·색·떨어지는 꽃잎/낙엽이 바뀝니다."""
import base64
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
    _KST = ZoneInfo("Asia/Seoul")
except Exception:  # tzdata 없을 때
    _KST = None

SEASONS = {
    "spring": dict(label="봄 · 벚꽃", acc="#F06A92", sky="linear-gradient(#FFF1F5,#FFFFFF)", p="🌸",
                   canopy=["#FFC1D6", "#FFD9E5", "#FFB0C8", "#FFEAF1"], trunk="#7B5B4A", ground="#FBE3EA"),
    "summer": dict(label="여름 · 푸른 잎", acc="#2FA37A", sky="linear-gradient(#E6F7EF,#FFFFFF)", p="🍃",
                   canopy=["#4CAF50", "#66BB6A", "#388E3C", "#81C784"], trunk="#6D4C35", ground="#D5EEDD"),
    "autumn": dict(label="가을 · 단풍", acc="#E2763A", sky="linear-gradient(#FFF3E6,#FFFFFF)", p="🍁",
                   canopy=["#E8743B", "#F2A33A", "#C8452D", "#F5C04A"], trunk="#6B4A36", ground="#F8E0C8"),
    "winter": dict(label="겨울 · 눈 덮인 나무", acc="#4F8FD6", sky="linear-gradient(#EAF3FC,#FFFFFF)", p="❄️",
                   canopy=[], trunk="#6B5B52", ground="#DDE9F6"),
}


def season(now=None):
    now = now or (datetime.now(_KST) if _KST else datetime.now())
    m = now.month
    return "spring" if m in (3, 4, 5) else "summer" if m in (6, 7, 8) else "autumn" if m in (9, 10, 11) else "winter"


def mix(h, target, w):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(target[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * w) for x, y in zip(a, b))


def tree_svg(sk):
    th = SEASONS[sk]
    t, cs = th["trunk"], th["canopy"]
    branches = [(200, 175, 200, 70, 7), (200, 150, 140, 95, 5), (200, 130, 262, 80, 5),
                (200, 170, 125, 140, 4), (200, 160, 280, 135, 4), (140, 95, 110, 60, 3), (262, 80, 290, 50, 3)]
    p = [f'<ellipse cx="200" cy="290" rx="160" ry="11" fill="{th["ground"]}"/>',
         f'<path d="M188 292 L195 150 L205 150 L212 292 Z" fill="{t}"/>']
    p += [f'<line x1="{a}" y1="{b}" x2="{c}" y2="{d}" stroke="{t}" stroke-width="{w}" stroke-linecap="round"/>'
          for a, b, c, d, w in branches]
    if sk == "winter":
        for x, y in [(200, 68), (110, 58), (290, 48), (125, 138), (280, 133), (140, 93), (262, 78)]:
            p.append(f'<circle cx="{x}" cy="{y}" r="6" fill="#fff"/>')
        for x in (110, 150, 250, 290):
            p.append(f'<circle cx="{x}" cy="288" r="7" fill="#fff"/>')
    else:
        blobs = [(200, 105, 72), (140, 140, 52), (262, 140, 52), (112, 178, 36), (290, 178, 36),
                 (200, 150, 58), (165, 80, 40), (238, 80, 40)]
        for i, (x, y, r) in enumerate(blobs):
            p.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{cs[i % len(cs)]}" fill-opacity=".95"/>')
        for i, x in enumerate((100, 140, 170, 235, 265, 305)):
            p.append(f'<ellipse cx="{x}" cy="{288 + (i % 2) * 2}" rx="7" ry="3" fill="{cs[i % len(cs)]}"/>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><g opacity=".8">{"".join(p)}</g></svg>'


def scene_html(height, inner, sk=None):
    sk = sk or season()
    th = SEASONS[sk]
    b64 = base64.b64encode(tree_svg(sk).encode()).decode()
    drops = "".join(
        f"<span class='pt' style='left:{l}%;animation-delay:{d}s;animation-duration:{du}s'>{th['p']}</span>"
        for l, d, du in [(6, 0, 9), (20, 3, 11), (34, 1, 10), (48, 5, 12), (62, 2, 9), (76, 4, 11), (90, 6, 10)])
    return (f"<div class='scene' style='height:{height}px;background:url(data:image/svg+xml;base64,{b64}) "
            f"center bottom/auto 100% no-repeat, {th['sky']}'>{drops}<div class='scene-in'>{inner}</div></div>")

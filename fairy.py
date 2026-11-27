"""환기요정 캐릭터: 사용자가 직접 그린 요정(먼지 뭉치 + 마법지팡이)을 그대로 옮긴 그림."""
import base64
import math

INK = "#2B2B2B"


def _star(cx, cy, ro, ri, rot=-90):
    pts = []
    for k in range(10):
        a = math.radians(rot + k * 36)
        r = ro if k % 2 == 0 else ri
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _spikes():
    """몸 둘레로 뻗는 솜털 선 (위쪽 부채꼴 + 옆/아래 짧은 선)"""
    cx, cy = 487, 705
    out = []
    jit = [0, 6, -4, 8, -6, 3, -8, 5, -3, 7, -5, 4, -7, 6, -2, 5, -6, 3]
    for i, a in enumerate(range(196, 30, -10)):
        a += jit[i % len(jit)] * 0.5
        r1 = 112 + jit[(i + 3) % len(jit)]
        r2 = 160 + abs(jit[(i + 5) % len(jit)]) * 2 - (14 if 60 < a < 120 else 0)
        rad = math.radians(a)
        out.append((cx + r1 * math.cos(rad), cy - r1 * math.sin(rad), cx + r2 * math.cos(rad), cy - r2 * math.sin(rad)))
    out += [(408, 742, 432, 764), (432, 776, 440, 792),
            (470, 766, 478, 782), (506, 766, 509, 786), (538, 772, 541, 789), (566, 758, 571, 780),
            (586, 736, 574, 754), (602, 746, 588, 762), (356, 672, 384, 680)]
    return out


# 선(x1,y1,x2,y2) / 이어진 선(점 목록) / 점(x,y,r)
LINES = _spikes()
POLYS = [
    [(452, 792), (453, 870), (423, 866), (452, 846)],                                   # 왼쪽 다리(삼각 발)
    [(518, 800), (524, 840), (532, 866), (555, 872), (561, 852), (546, 842), (530, 852)],  # 오른쪽 다리(동글 발)
    [(334, 690), (336, 758)],                                                           # 지팡이
    [(392, 736), (365, 729), (338, 722)],                                               # 왼팔
    [(576, 742), (610, 722), (643, 702)],                                               # 오른팔
    [(477, 718), (484, 738), (491, 722), (498, 718), (489, 743)],                       # 입
    _star(320, 668, 24, 10, -80) + [_star(320, 668, 24, 10, -80)[0]],                   # 별
]
DOTS = [(439, 692, 4.5), (524, 687, 5.5), (336, 720, 6), (643, 701, 8)]


def fairy_svg():
    body = "".join(f'<line x1="{a:.0f}" y1="{b:.0f}" x2="{c:.0f}" y2="{d:.0f}"/>' for a, b, c, d in LINES)
    body += "".join('<polyline points="' + " ".join(f"{x:.0f},{y:.0f}" for x, y in p) + '"/>' for p in POLYS)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{INK}" stroke="none"/>' for x, y, r in DOTS)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="285 520 385 365">'
            f'<g stroke="{INK}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round" fill="none">'
            f'{body}</g>{dots}</svg>')


_B64 = base64.b64encode(fairy_svg().encode()).decode()


def fairy_img(width=100, cls=""):
    return f"<img class='fairy {cls}' width='{width}' src='data:image/svg+xml;base64,{_B64}'/>"


def say(text, width=54):
    """요정 + 말풍선 한 줄"""
    return f"<div class='askrow'>{fairy_img(width, 'bob')}<div class='bubble'>{text}</div></div>"


def wander_stage(sky):
    """타이머 화면: 요정이 무대 안을 돌아다님"""
    return (f"<div class='stage' style='background:{sky}'><div class='wander'><div class='flip'>"
            f"{fairy_img(84, 'bob')}</div></div></div>")

"""그림(assets/*.jpg)을 모양 그대로 화면에 넣는 도우미 + 알림 소리."""
import base64
import io
import math
import struct
import wave
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"

# 4번 그림(네모칸)에서 글씨가 들어갈 영역 (그림 크기 대비 %)
BOARD = dict(left=11.8, top=17.4, width=81.3, height=33.8)


EXTS = (".jpg", ".jpeg", ".png")
NAMES = ["start_fairy", "intro1", "intro2", "ask", "vent", "wait", "avatar"]


def _find(name):
    """assets 폴더 또는 app.py 옆에서 그림을 찾음 (대소문자·확장자 jpg/jpeg/png 상관없이)"""
    for folder in (ASSETS, ASSETS.parent):
        if folder.exists():
            for p in folder.iterdir():
                if p.stem.lower() == name and p.suffix.lower() in EXTS:
                    return p
    return None


@st.cache_resource
def _src(name):
    p = _find(name)
    mime = "png" if p.suffix.lower() == ".png" else "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def check_assets():
    """그림이 빠져 있으면 어떤 파일이 있는지 화면에 보여주고 멈춤"""
    missing = [n for n in NAMES if _find(n) is None]
    if missing:
        st.error("그림 파일을 찾을 수 없어요: " + ", ".join(missing))
        st.write("지금 앱 폴더에 있는 파일:", sorted(p.name for p in ASSETS.parent.iterdir()))
        if ASSETS.exists():
            st.write("assets 폴더 안의 파일:", sorted(p.name for p in ASSETS.iterdir()))
        st.stop()


def img(name, width="100%", cls=""):
    return f"<img class='art {cls}' style='width:{width}' src='{_src(name)}'/>"


def pic(name, width="100%", bob=True):
    """그림 한 장 (제자리에서 위아래로 둥실)"""
    return f"<div class='pic {'bob' if bob else ''}'>{img(name, width)}</div>"


def board(html_text):
    """4번 그림의 네모칸 안에 글씨를 넣음"""
    b = BOARD
    return (f"<div class='board bob'>{img('ask')}<div class='qtext' style='left:{b['left']}%;top:{b['top']}%;"
            f"width:{b['width']}%;height:{b['height']}%'>{html_text}</div></div>")


# 말풍선 안의 글씨: 그림의 손글씨 위에 배경색 덮개를 얹고, 그 위에 앱 글꼴로 같은 말을 올림
# 글씨 이름: (글씨, (왼쪽%, 위%, 너비%, 높이%), 글자 크기(그림 너비의 %))
SPEECH = {
    "intro1": ("안녕 나는<br>환기요정이야", (52.4, 21.1, 33.2, 37.5), 4.8),
    "intro2": ("몇 가지만<br>알려주면 딱 맞는<br>환기시간 알려줄게", (49.8, 21.7, 43.4, 40.3), 4.2),
    "vent": ("상쾌하다!", (26, 19.3, 48, 11.8), 7),
    "wait": ("기다리는 중...", (19, 15.3, 56, 14.8), 6),
}

# 손글씨를 가리는 덮개 (왼쪽%, 위%, 너비%, 높이%) - 말풍선 테두리는 가리지 않게 글씨 모양대로 나눔
COVERS = {
    "intro1": [
        (54.63, 21.94, 30.41, 34.17),
        (52.2, 39.72, 11.38, 14.17),
    ],
    "intro2": [
        (53.66, 21.11, 31.22, 40.83),
        (51.71, 32.5, 38.05, 25.28),
        (60.98, 48.61, 30.41, 14.44),
    ],
    "vent": [
        (56.71, 17.65, 16.44, 10.59),
        (40.27, 20.24, 16.99, 9.65),
        (26.3, 21.65, 16.16, 9.65),
        (69.04, 26.35, 4.11, 4.0),
        (29.32, 28.24, 6.03, 5.18),
    ],
    "wait": [
        (52.11, 11.6, 10.0, 12.35),
        (61.05, 12.59, 8.95, 5.43),
        (69.21, 14.81, 3.42, 3.46),
        (36.32, 21.23, 6.84, 7.9),
        (19.74, 23.95, 17.63, 13.09),
    ],
}



def talk(name, width="100%"):
    """요정 그림 + 말풍선 안에 앱 글꼴로 쓴 말 (제자리에서 위아래로 둥실)"""
    text, (l, t, w, h), size = SPEECH[name]
    covers = "".join(f"<div style='position:absolute;left:{a}%;top:{b}%;width:{c}%;height:{d}%;background:#FCFCFC'></div>"
                     for a, b, c, d in COVERS[name])
    return (f"<div class='pic bob' style='width:{width};margin:0 auto'><div class='speech'>{img(name)}{covers}"
            f"<div class='stext' style='left:{l}%;top:{t}%;width:{w}%;height:{h}%;font-size:{size}cqw'>"
            f"{text}</div></div></div>")


def say(text, width=64):
    """요정 + 말풍선 (캘린더 설명용)"""
    return (f"<div class='askrow'><img class='art bob' style='width:{width}px' "
            f"src='{_src('avatar')}'/><div class='bubble'>{text}</div></div>")


@st.cache_data
def chime(kind):
    """짧은 알림음(WAV). vent=올라가는 소리(환기 시작), wait=내려가는 소리(환기 끝)"""
    sr = 22050
    notes = [523.25, 659.25, 783.99] if kind == "vent" else [783.99, 659.25, 523.25]
    frames = bytearray()
    for f in notes:
        for i in range(int(sr * 0.28)):
            t = i / sr
            env = math.exp(-5 * t) * min(1, i / 200)
            v = int(12000 * env * (math.sin(2 * math.pi * f * t) + 0.3 * math.sin(4 * math.pi * f * t)))
            frames += struct.pack("<h", max(-32767, min(32767, v)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(bytes(frames))
    return buf.getvalue()

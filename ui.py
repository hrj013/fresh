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
NAMES = ["start_title", "start_fairy", "intro1", "intro2", "ask", "vent", "wait", "avatar"]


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

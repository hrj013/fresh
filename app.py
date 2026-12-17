import calendar
import time
from collections import defaultdict
from datetime import date, timedelta
from urllib.parse import unquote

import requests
import streamlit as st

from ui import board, check_assets, chime, img, pic, say, talk
from advice import BUILDINGS, DIR_OF, DIRS8, SHAPES, SIDO_COORDS, analyze, fetch_weather

APP_NAME = "환기요정"
SIDOS = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원",
         "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
GRADE = {1: "좋음", 2: "보통", 3: "나쁨", 4: "매우나쁨"}
INK = "#2B2B2B"
BG = "#FCFCFC"          # 그림 배경색과 똑같이 맞춤
BTN = "#C3CBD1"         # 시작하기 버튼(그림 속 회청색)
LEVELS = ["#FFFFFF", "#A6E3D5", "#6CC7B3", "#36AA94", "#1E8572", "#126152"]   # 없음 / 1분~ / 5분~ / 15분~ / 30분~ / 60분~
EDGES = ["#E0E0E0", "#6DBFAE", "#3C9F8B", "#1F7C69", "#0F5C4D", "#0A4338"]
LABELS = ["기록 없음", "1분~", "5분~", "15분~", "30분~", "60분~"]
SHAPE = "20px 24px 18px 22px"   # 손으로 그린 듯 살짝 삐뚤어진 둥근 모서리 (모든 상자 공통)

st.set_page_config(page_title=APP_NAME, page_icon="🧚", layout="centered")
check_assets()
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Jua&display=swap');
html, body, body *:not([data-testid="stIconMaterial"]) {{ font-family: 'Jua', sans-serif !important; }}
b, strong, h1, h2, h3, h4 {{ font-weight:400 !important; }}
.stApp {{ background:{BG}; color:{INK}; }}
.stApp p, .stApp label, .stApp li {{ font-size:1.1rem; }}
#MainMenu, footer, header {{ visibility:hidden; }}
.block-container {{ max-width:520px; padding-top:1.5rem; }}
/* 그림 */
.art {{ display:block; margin:0 auto; max-width:100%; }}
.pic, .board {{ text-align:center; }}
.speech {{ position:relative; container-type:inline-size; }}
.stext {{ position:absolute; display:flex; align-items:center; justify-content:center; text-align:center;
  line-height:1.25; color:{INK}; }}
.board {{ position:relative; margin:0 auto; }}
.board img {{ width:100%; }}
.qtext {{ position:absolute; display:flex; flex-direction:column; align-items:center; justify-content:center;
  text-align:center; font-size:clamp(1.3rem, 5.6vw, 2rem); line-height:1.3; }}
.qtext small {{ font-size:.62em; color:#8A8A8A; margin-top:.25rem; }}
/* 글씨 */
.title {{ text-align:center; font-size:clamp(3.2rem, 15vw, 4.6rem); letter-spacing:.06em; line-height:1.1; color:{INK}; }}
.title span {{ display:inline-block; }}
.rec {{ text-align:center; font-size:clamp(2rem, 9vw, 3rem); line-height:1.35; margin:1.2rem 0 .2rem; }}
.rec b {{ font-size:1.15em; }}
.sub {{ color:#8A8A8A; font-size:1.05rem; }}
.tip {{ background:#fff; border:2px solid {INK}; border-radius:{SHAPE}; padding:.7rem 1rem; margin:.6rem 0;
  font-size:1.05rem; line-height:1.55; text-align:left; }}
.tip-t {{ font-size:1.2rem; margin-bottom:.15rem; }}
.st-key-bld [data-testid="stHorizontalBlock"] {{ flex-wrap:nowrap !important; gap:4px !important; }}
.st-key-bld [data-testid="stColumn"], .st-key-bld [data-testid="column"] {{ min-width:0 !important; flex:1 1 0 !important; width:auto !important; }}
.st-key-bld [data-testid="stVerticalBlock"] {{ gap:4px !important; }}
.bbody, .bcourt, .bblank {{ height:2.3rem; border-radius:6px; }}
.bbody {{ background:#D5DADF; }}
.bcourt {{ background:#FFF3B8; display:flex; align-items:center; justify-content:center; font-size:.8rem; color:#8A7A2A; }}
.timer {{ font-size:4rem; text-align:center; font-variant-numeric: tabular-nums; line-height:1.1; }}
/* 움직임 */
.bob {{ animation: bob 2.2s ease-in-out infinite; }}
@keyframes bob {{ 0%,100% {{ transform:translateY(0) }} 50% {{ transform:translateY(-9px) }} }}
/* 상자 모양 (말풍선·카드·입력칸 모두 같은 둥근 테두리) */
.askrow {{ display:flex; align-items:flex-end; gap:.7rem; margin:.8rem 0; }}
.askrow img {{ flex:none; margin:0; }}
.bubble {{ position:relative; background:#fff; border:2px solid {INK}; border-radius:{SHAPE};
  padding:.55rem .9rem; font-size:1.2rem; line-height:1.45; }}
.bubble::before {{ content:""; position:absolute; left:-11px; bottom:16px; border:8px solid transparent;
  border-right-color:{INK}; border-left:0; }}
.bubble::after {{ content:""; position:absolute; left:-7px; bottom:17.5px; border:6.5px solid transparent;
  border-right-color:#fff; border-left:0; }}
.card {{ background:#fff; border:2px solid {INK}; border-radius:{SHAPE}; padding:.9rem 1.2rem;
  margin:.8rem 0; text-align:center; }}
.stTabs [data-baseweb="tab"] {{ font-size:1.25rem; }}
/* 버튼 */
div.stButton > button {{
  border-radius:16px 22px 14px 24px / 22px 14px 24px 16px; height:3rem; font-size:1.35rem; font-weight:400;
  background:#fff; color:{INK}; border:2px solid {INK}; box-shadow:none; }}
div.stButton > button:hover {{ background:#F4F4F4; color:{INK}; border-color:{INK}; }}
div.stButton > button[kind="primary"] {{ background:{BTN}; }}
div.stButton > button[kind="primary"]:hover {{ background:#B6BFC6; color:{INK}; }}
.st-key-sfx {{ height:0; overflow:hidden; opacity:0; position:absolute; pointer-events:none; }}
.st-key-navbar button {{ opacity:.5; background:transparent; border:1px solid #D5D5D5; height:2.3rem;
  font-size:1.1rem; color:#777; border-radius:14px; }}
.st-key-navbar button:hover {{ opacity:.9; background:#F4F4F4; color:{INK}; border-color:#BDBDBD; }}
</style>""", unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("intro", 0)
ss.setdefault("step", 0)
ss.setdefault("ans", {})
ss.setdefault("user", None)
ss.setdefault("rec", None)
ss.setdefault("timer", None)
ss.setdefault("cal_month", date.today().replace(day=1))


def title_html(size="clamp(3.2rem, 15vw, 4.6rem)", margin="2rem 0 .8rem"):
    """제목 글자를 아치(무지개) 모양으로 휘어지게 배치"""
    n = len(APP_NAME)
    spans = "".join(
        f"<span style='transform:translateY({0.1 * (i - (n - 1) / 2) ** 2:.2f}em) "
        f"rotate({10 * (i - (n - 1) / 2):.0f}deg)'>{ch}</span>" for i, ch in enumerate(APP_NAME))
    return f"<div class='title' style='font-size:{size};margin:{margin}'>{spans}</div>"


def go(page):
    ss.page = page
    st.rerun()


# ───────────── Supabase ─────────────
def sb():
    if "sb" not in ss:
        from supabase import create_client
        ss.sb = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
    return ss.sb


def save_log(minutes, d=None, source="timer"):
    if not ss.user or minutes < 1:
        return
    sb().table("ventilation_logs").insert(
        {"log_date": str(d or date.today()), "minutes": int(minutes), "source": source}).execute()


def month_logs(first, last):
    res = (sb().table("ventilation_logs").select("*")
           .gte("log_date", str(first)).lte("log_date", str(last)).order("created_at").execute())
    by_day = defaultdict(list)
    for r in res.data:
        by_day[r["log_date"]].append(r)
    return by_day


# ───────────── 에어코리아 ─────────────
@st.cache_data(ttl=600, show_spinner=False)
def fetch_air(sido):
    url = "http://apis.data.go.kr/B552584/ArpltnInforInqireSvc/getCtprvnRltmMesureDnsty"
    r = requests.get(url, params=dict(serviceKey=unquote(st.secrets["AIRKOREA_KEY"]), returnType="json",
                                      numOfRows=300, pageNo=1, sidoName=sido, ver="1.0"), timeout=10)
    return r.json()["response"]["body"]["items"]


def to_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


@st.cache_data(ttl=600, show_spinner=False)
def get_weather(sido):
    """시·도 중심 위치의 바람·기온 (실패하면 None)"""
    try:
        return fetch_weather(*SIDO_COORDS[sido])
    except Exception:
        return None


# ───────────── 추천 로직 ─────────────
def recommend(area_m2, people, windows, pm25_grade):
    """CO2 기준(실내 약 1,000ppm 이하 유지) 환기 간격 + 창문 수·미세먼지에 따른 환기 시간."""
    volume = area_m2 * 2.4                        # 천장고 2.4m 가정
    interval = volume / (30 * people) * 60        # 1인당 30㎥/h 필요 환기량 기준 (분)
    interval = min(120, max(20, round(interval / 5) * 5))
    duration = {1: 10, 2: 7, 3: 5}.get(windows, 4)
    if pm25_grade == 3:
        duration = max(3, duration - 2)
    elif pm25_grade == 4:
        duration = 3
    return int(interval), int(duration)


# ───────────── 타이머 ─────────────
def start_timer(vent, wait):
    now = time.time()
    ss.timer = dict(vent=vent, wait=wait, phase="vent", start=now, end=now + vent * 60)
    ss.sound_evt = "vent"


def stop_timer():
    t = ss.timer
    if t and t["phase"] == "vent":
        save_log(round((time.time() - t["start"]) / 60), source="timer")
    ss.timer = None


def advance():
    t = ss.timer
    now = time.time()
    if t["phase"] == "vent":
        save_log(t["vent"])
        t.update(phase="wait", start=now, end=now + t["wait"] * 60)
        ss.sound_evt = "wait"
        ss.notice = f"환기 끝! 창문을 닫아주세요. {t['wait']}분 뒤에 다시 알려줄게요."
    else:
        t.update(phase="vent", start=now, end=now + t["vent"] * 60)
        ss.sound_evt = "vent"
        ss.notice = f"환기할 시간이에요! 창문을 열어주세요 ({t['vent']}분)."


def timer_view():
    t = ss.timer
    remain = t["end"] - time.time()
    if remain <= 0:
        advance()
        st.rerun()
    label = "환기 중" if t["phase"] == "vent" else "대기 중"
    st.markdown(f"<div class='card'><div class='sub'>{label}</div>"
                f"<div class='timer'>{int(remain // 60):02d}:{int(remain % 60):02d}</div></div>",
                unsafe_allow_html=True)


def sound_preview():
    if ss.get("sound_on"):
        ss.sound_evt = "vent"


# ───────────── 화면: 시작 (1번 그림) ─────────────
def page_home():
    st.markdown(title_html(), unsafe_allow_html=True)
    st.markdown(f"<div class='bob' style='margin:.6rem 0 1.2rem'>{img('start_fairy', '92%')}</div>",
                unsafe_allow_html=True)
    if st.button("시작하기", type="primary", use_container_width=True):
        ss.intro, ss.step = 0, 0
        go("intro")
    if ss.user:
        if st.button("캘린더 보기", use_container_width=True):
            go("calendar")
    elif st.button("로그인하기", use_container_width=True):
        go("login")


# ───────────── 화면: 로그인 ─────────────
def page_login():
    st.markdown(title_html("clamp(2.6rem, 12vw, 3.6rem)", ".5rem 0 .6rem"), unsafe_allow_html=True)
    st.markdown(f"<div class='bob' style='margin:.4rem 0 1rem'>{img('start_fairy', '60%')}</div>",
                unsafe_allow_html=True)
    tab_in, tab_up, tab_pw = st.tabs(["로그인", "회원가입", "비밀번호 찾기"])
    with tab_in:
        email = st.text_input("이메일", key="li_e")
        pw = st.text_input("비밀번호", type="password", key="li_p")
        if st.button("로그인", type="primary", use_container_width=True):
            try:
                res = sb().auth.sign_in_with_password({"email": email, "password": pw})
                ss.user = {"id": res.user.id, "email": res.user.email}
                ss.intro, ss.step = 0, 0
                go("intro")
            except Exception as e:
                st.error(f"로그인 실패: {e}")
    with tab_up:
        email = st.text_input("이메일", key="su_e")
        pw = st.text_input("비밀번호 (6자 이상)", type="password", key="su_p")
        if st.button("가입하기", use_container_width=True):
            try:
                sb().auth.sign_up({"email": email, "password": pw})
                st.success("가입 완료! 메일 인증이 필요하면 인증 후 로그인해주세요.")
            except Exception as e:
                st.error(f"가입 실패: {e}")
    with tab_pw:
        st.caption("가입한 이메일로 인증번호를 보내드려요. 아이디는 가입한 이메일이에요.")
        email = st.text_input("가입한 이메일", key="pw_e")
        if st.button("인증번호 받기", use_container_width=True):
            try:
                sb().auth.reset_password_for_email(email)
                ss.pw_sent = email
                st.success("메일을 보냈어요! 메일에 적힌 인증번호를 아래에 입력해주세요. (스팸함도 확인해주세요)")
            except Exception as e:
                st.error(f"메일 보내기 실패: {e}")
        if ss.get("pw_sent"):
            code = st.text_input("인증번호", key="pw_c")
            new_pw = st.text_input("새 비밀번호 (6자 이상)", type="password", key="pw_n")
            if st.button("비밀번호 바꾸기", type="primary", use_container_width=True):
                try:
                    sb().auth.verify_otp({"email": ss.pw_sent, "token": code.strip(), "type": "recovery"})
                    sb().auth.update_user({"password": new_pw})
                    sb().auth.sign_out()
                    ss.pop("pw_sent", None)
                    st.success("비밀번호를 바꿨어요! 로그인 탭에서 새 비밀번호로 로그인해주세요.")
                except Exception as e:
                    st.error(f"바꾸지 못했어요: {e}")
    if st.button("← 처음으로"):
        go("home")


# ───────────── 화면: 인사 (2, 3번 그림) ─────────────
def page_intro():
    st.markdown(talk("intro1" if ss.intro == 0 else "intro2"), unsafe_allow_html=True)
    if st.button("확인", type="primary", use_container_width=True):
        if ss.intro == 0:
            ss.intro = 1
        else:
            ss.page, ss.step = "ask", 0
        st.rerun()


# ───────────── 화면: 질문 (4번 그림, 질문 하나씩) ─────────────
QUESTIONS = ["우리 방은 얼마나 넓어?", "방에 몇 명이 있어?", "우리 건물은 어떤 모양이야?",
             "열 수 있는 창문을 눌러서 칠해줘!", "어느 동네에 살아?"]
WIN_STEP, LAST_STEP = 3, 4


def window_grid(shape):
    """건물 그림에서 칸을 눌러 색칠하면 그곳이 열 수 있는 창문. (위쪽이 북쪽)"""
    if ss.get("wins_shape") != shape:        # 건물 모양을 바꾸면 칠한 칸 초기화
        ss.wins, ss.wins_shape = set(), shape
    sel = ss.wins
    rows = [r.split() for r in BUILDINGS[shape]]
    css, court_done = ["<style>"], False
    with st.container(key="bld"):
        for r, row in enumerate(rows):
            for c, (col, ch) in enumerate(zip(st.columns(len(row)), row)):
                cid = f"{r}_{c}"
                if ch in DIR_OF:
                    on = cid in sel
                    css.append(f".st-key-win_{cid} div.stButton > button{{background:{'#6CC7B3' if on else '#fff'} !important;"
                               f"border:2px solid {INK if on else '#9AA5AB'} !important;height:2.3rem;min-height:0;"
                               f"padding:0;font-size:0;border-radius:6px !important;}}")
                    with col.container(key=f"win_{cid}"):
                        if st.button("\u00a0", key=f"wb_{cid}", use_container_width=True):
                            sel.symmetric_difference_update({cid})
                            st.rerun()
                elif ch == "#":
                    col.markdown("<div class='bbody'></div>", unsafe_allow_html=True)
                elif ch == "c":
                    col.markdown(f"<div class='bcourt'>{'' if court_done else '중정'}</div>", unsafe_allow_html=True)
                    court_done = True
                else:
                    col.markdown("<div class='bblank'></div>", unsafe_allow_html=True)
    css.append("</style>")
    st.markdown("".join(css), unsafe_allow_html=True)
    dirs = sorted({DIR_OF[ch] for r, row in enumerate(rows) for c, ch in enumerate(row)
                   if ch in DIR_OF and f"{r}_{c}" in sel}, key=DIRS8.index)
    return dict(cells=sorted(sel), dirs=dirs, windows=len(sel))


def page_ask():
    step, ans = ss.step, ss.ans
    st.markdown(board(f"{QUESTIONS[step]}<small>{step + 1} / {len(QUESTIONS)}</small>"), unsafe_allow_html=True)

    if step == 0:
        unit = st.radio("면적 단위", ["㎡", "평"], horizontal=True, index=["㎡", "평"].index(ans.get("unit", "㎡")),
                        label_visibility="collapsed")
        size = st.number_input(f"공간 크기 ({unit})", min_value=1.0, step=1.0, label_visibility="collapsed",
                               value=float(ans["size"]) if ans.get("unit") == unit and "size" in ans
                               else (20.0 if unit == "㎡" else 6.0))
        values = dict(unit=unit, size=size)
    elif step == 1:
        values = dict(people=st.number_input("인원수", min_value=1, step=1, value=int(ans.get("people", 2)),
                                             label_visibility="collapsed"))
    elif step == 2:
        names = list(SHAPES)
        shape = st.radio("건물 모양", names, index=names.index(ans.get("shape", "직사각형")),
                         captions=[SHAPES[n] for n in names], label_visibility="collapsed")
        values = dict(shape=shape)
    elif step == WIN_STEP:
        st.caption("위쪽이 북쪽이에요 · 칸을 누르면 색이 칠해지고(=창문), 다시 누르면 지워져요")
        values = window_grid(ans.get("shape", "직사각형"))
        st.caption(f"칠한 창문 {values['windows']}곳" + (f" · 방향: {'·'.join(values['dirs'])}" if values["dirs"] else ""))
    else:
        sido = st.selectbox("시·도", SIDOS, index=SIDOS.index(ans.get("sido", "대전")), label_visibility="collapsed")
        try:
            items = fetch_air(sido)
            names = [i["stationName"] for i in items]
            station = st.selectbox("측정소(동네)", names, label_visibility="collapsed")
            item = next(i for i in items if i["stationName"] == station)
            grade = to_int(item.get("pm25Grade")) or to_int(item.get("khaiGrade"))
            info = f"{station} · 초미세먼지 {item.get('pm25Value', '-')}㎍/㎥ ({GRADE.get(grade, '측정 불가')})"
        except Exception:
            st.caption("에어코리아 정보를 못 가져왔어요. 오늘 공기는 어때 보이나요?")
            label = st.select_slider("현재 대기질", list(GRADE.values()), value="보통", label_visibility="collapsed")
            grade = list(GRADE.values()).index(label) + 1
            info = f"대기질 {label} (직접 선택)"
        values = dict(sido=sido, grade=grade, info=info)

    last = step == len(QUESTIONS) - 1
    c1, c2 = st.columns([1, 2])
    if c1.button("← 이전", use_container_width=True):
        if step == 0:
            ss.page, ss.intro = "intro", 1
        else:
            ss.step -= 1
        st.rerun()
    if c2.button("환기시간 추천받기" if last else "확인", type="primary", use_container_width=True):
        if step == WIN_STEP and values["windows"] == 0:
            st.warning("열 수 있는 창문을 한 칸 이상 칠해줘!")
            st.stop()
        ans.update(values)
        if not last:
            ss.step += 1
            st.rerun()
        area = ans["size"] * 3.3058 if ans["unit"] == "평" else ans["size"]
        interval, duration = recommend(area, ans["people"], int(ans["windows"]), ans["grade"])
        tips = None
        weather = get_weather(ans["sido"])
        if weather:
            res = analyze(weather, ans.get("dirs", []), ans.get("shape", "직사각형"), duration)
            duration, tips = min(res["duration"], interval - 5), res["tips"]
        ss.rec = dict(interval=interval, duration=duration, info=ans["info"], grade=ans["grade"], tips=tips)
        go("result")


# ───────────── 화면: 추천 결과 ─────────────
def page_result():
    r = ss.rec
    if not r:
        go("ask")
    wait = r["interval"] - r["duration"]
    st.markdown(f"<div class='rec'><b>{r['interval']}분</b>에 한 번<br><b>{r['duration']}분</b>씩 환기해요</div>"
                f"<div class='bob' style='margin:.4rem 0 1rem'>{img('start_fairy', '92%')}</div>",
                unsafe_allow_html=True)
    st.caption(f"{r['info']} · {r['duration']}분 환기 → {wait}분 대기를 반복해요")
    if r.get("tips"):
        for title, text in r["tips"]:
            st.markdown(f"<div class='tip'><div class='tip-t'>{title}</div>{text}</div>", unsafe_allow_html=True)
        st.caption("날씨 정보: Open-Meteo (시·도 중심 위치 기준) · 실내 온도는 알 수 없어서 바깥 기온으로 판단해요 · 건물 앞 실제 바람과 다를 수 있는 참고용 추정이에요")
    else:
        st.caption("바람·기온 정보를 가져오지 못해서 기본 추천만 보여드려요.")
    if r["grade"] == 4:
        st.info("미세먼지가 매우 나빠요. 짧게 환기하고 공기청정기를 함께 사용해보세요.")
    st.markdown("<div style='text-align:center;font-size:1.6rem;margin:.6rem 0'>"
                "타이머를 가동하시겠습니까?</div>", unsafe_allow_html=True)
    if st.button("타이머 실행", type="primary", use_container_width=True):
        start_timer(r["duration"], wait)
        go("timer")
    if st.button("다시 입력", use_container_width=True):
        ss.step = 0
        go("ask")


# ───────────── 화면: 타이머 (5번 환기중 / 6번 대기중) ─────────────
def page_timer():
    if not ss.timer:
        go("result")
    if ss.get("notice"):
        st.toast(ss.pop("notice"))
    evt = ss.pop("sound_evt", None)
    if evt and ss.get("sound_on"):
        with st.container(key="sfx"):
            st.audio(chime(evt), format="audio/wav", autoplay=True)

    vent = ss.timer["phase"] == "vent"
    st.markdown(pic("vent" if vent else "wait", "80%"), unsafe_allow_html=True)
    st.fragment(run_every=1)(timer_view)()
    st.toggle("🔔 소리 켜기", key="sound_on", on_change=sound_preview)
    if st.button("타이머 종료", use_container_width=True):
        stop_timer()
        go("result")


# ───────────── 화면: 캘린더 ─────────────
@st.dialog("환기 기록")
def day_dialog(d, rows):
    st.markdown(f"#### {d.month}월 {d.day}일")
    if rows:
        st.markdown(say(f"이 날은 <b>{len(rows)}번</b>, 총 <b>{sum(r['minutes'] for r in rows)}분</b> 환기했어!", 56),
                    unsafe_allow_html=True)
        for r in rows:
            c1, c2 = st.columns([4, 1])
            c1.write(f"{r['minutes']}분 · {'직접 입력' if r['source'] == 'manual' else '타이머'}")
            if c2.button("🗑", key=f"del{r['id']}"):
                sb().table("ventilation_logs").delete().eq("id", r["id"]).execute()
                st.rerun()
    else:
        st.markdown(say("이 날은 기록이 없어. 아래에서 직접 추가할 수 있어!", 56), unsafe_allow_html=True)
    st.divider()
    m = st.number_input("직접 추가 (분)", min_value=1, value=5, step=1)
    if st.button("기록 추가", type="primary", use_container_width=True):
        save_log(m, d, "manual")
        st.rerun()


def page_calendar():
    first = ss.cal_month
    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    try:
        logs = month_logs(first, last)
    except Exception as e:
        st.error(f"기록을 불러오지 못했어요: {e}")
        st.stop()
    rows_all = [r for v in logs.values() for r in v]
    if rows_all:
        msg = (f"이번 달엔 {len(logs)}일 동안 <b>{len(rows_all)}번</b>, 총 "
               f"<b>{sum(r['minutes'] for r in rows_all)}분</b> 환기했어!")
        if logs.get(str(date.today())):
            msg += f" 오늘은 {len(logs[str(date.today())])}번 했네, 최고야!"
    else:
        msg = "이번 달은 아직 기록이 없어. 같이 환기해볼까?"
    st.markdown(say(msg), unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 3, 1])
    if c1.button("◀"):
        ss.cal_month = (first - timedelta(days=1)).replace(day=1)
        st.rerun()
    c2.markdown(f"<h3 style='text-align:center;margin:0'>{first.year}년 {first.month}월</h3>", unsafe_allow_html=True)
    if c3.button("▶"):
        ss.cal_month = last + timedelta(days=1)
        st.rerun()

    css = ["<style>"]
    for c, name in zip(st.columns(7), "일월화수목금토"):
        c.markdown(f"<div style='text-align:center;color:#8A8A8A'>{name}</div>", unsafe_allow_html=True)

    clicked = None
    for week in calendar.Calendar(firstweekday=6).monthdatescalendar(first.year, first.month):
        for c, d in zip(st.columns(7), week):
            if d.month != first.month:
                continue
            mins = sum(r["minutes"] for r in logs.get(str(d), []))   # 그날 환기한 총 시간(분)
            lv = 0 if mins <= 0 else 1 if mins < 5 else 2 if mins < 15 else 3 if mins < 30 else 4 if mins < 60 else 5
            key = f"day_{d.isoformat()}"
            txt = "#fff" if lv >= 3 else "#555" if lv else "#9A9A9A"
            css.append(f".st-key-{key} div.stButton > button{{background:{LEVELS[lv]} !important;"
                       f"border:2px solid {EDGES[lv]} !important;color:{txt} !important;"
                       f"padding:0;height:2.8rem;font-size:1.2rem;}}")
            with c.container(key=key):
                if st.button(str(d.day), key="b" + key, use_container_width=True):
                    clicked = d
    css.append("</style>")
    st.markdown("".join(css), unsafe_allow_html=True)

    legend = "".join(
        f"<span style='display:inline-block;text-align:center;margin:0 4px'>"
        f"<span style='display:block;width:1.6rem;height:1.6rem;border-radius:7px;margin:0 auto;"
        f"background:{LEVELS[i]};border:2px solid {EDGES[i]}'></span>"
        f"<span style='font-size:.8rem;color:#8A8A8A'>{LABELS[i]}</span></span>" for i in range(6))
    st.markdown(f"<div style='text-align:center;margin-top:.8rem'>{legend}</div>", unsafe_allow_html=True)
    st.caption("그날 환기한 시간이 길수록 색이 진해져요 · 날짜를 누르면 상세 기록을 볼 수 있어요")
    if clicked:
        day_dialog(clicked, logs.get(str(clicked), []))


# ───────────── 라우팅 ─────────────
PAGES = dict(home=page_home, login=page_login, intro=page_intro, ask=page_ask,
             result=page_result, timer=page_timer)
if ss.page == "calendar":
    if ss.user:
        page_calendar()
    else:
        go("login")
else:
    PAGES[ss.page]()


# ───────────── 맨 아래 메뉴 (흐릿하게) ─────────────
def _logout():
    try:
        sb().auth.sign_out()
    except Exception:
        pass
    ss.user = None
    go("home")


if ss.page not in ("home", "login"):
    items = [("처음으로", lambda: go("home"))]
    if ss.timer:
        items.append(("타이머", lambda: go("timer")))
    if ss.user:
        items += [("캘린더", lambda: go("calendar")), ("로그아웃", _logout)]
    else:
        items.append(("로그인", lambda: go("login")))
    st.markdown("<div style='height:2rem'></div>", unsafe_allow_html=True)
    with st.container(key="navbar"):
        for col, (label, fn) in zip(st.columns(len(items)), items):
            if col.button(label, key=f"nav_{label}", use_container_width=True):
                fn()

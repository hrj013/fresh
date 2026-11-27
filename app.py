import calendar
import time
from datetime import date, datetime
from collections import defaultdict
from urllib.parse import unquote

import requests
import streamlit as st

APP_NAME = "환기요정"
SIDOS = ["서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기", "강원",
         "충북", "충남", "전북", "전남", "경북", "경남", "제주"]
GRADE = {1: "좋음", 2: "보통", 3: "나쁨", 4: "매우나쁨"}

from theme import SEASONS, mix, scene_html, season
from fairy import fairy_img, say, wander_stage

SEASON = season()
ACC = SEASONS[SEASON]["acc"]
ACCD = mix(ACC, "#000000", 0.18)
LEVELS = ["#F0F0F0", mix(ACC, "#FFFFFF", 0.7), mix(ACC, "#FFFFFF", 0.45), ACC, ACCD]  # 환기 횟수 0 / 1-2 / 3-4 / 5-6 / 7+
EDGES = ["#E0E0E0", mix(ACC, "#FFFFFF", 0.5), mix(ACC, "#FFFFFF", 0.25), ACCD, mix(ACC, "#000000", 0.32)]

st.set_page_config(page_title=APP_NAME, page_icon="🧚", layout="centered")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Jua&family=Gowun+Dodum&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Gowun Dodum', sans-serif; color:#4B4B4B; }
h1, h2, h3, h4, .hero h1, .big, .timer { font-family: 'Jua', sans-serif !important; font-weight: 400 !important; }
#MainMenu, footer, header {visibility: hidden;}
.stApp {background:#FFFFFF;}
.block-container {max-width: 520px; padding-top: 2rem;}
.scene {position:relative; overflow:hidden; border-radius:28px; margin-bottom:1.5rem;}
.scene-in {position:relative; z-index:2; text-align:center;}
.pt {position:absolute; top:-30px; font-size:1.1rem; opacity:.85; z-index:1; animation: fall linear infinite;}
@keyframes fall {0%{transform:translateY(0) rotate(0)} 100%{transform:translateY(420px) translateX(36px) rotate(300deg)}}
.hero {padding: 2.2rem 0 0;}
.hero .logo {font-size:4.4rem; line-height:1;}
.hero h1 {font-size: 3.4rem; color:@ACCD@; margin:.3rem 0 0; text-shadow:0 2px 0 rgba(255,255,255,.9);}
.hero p {color:#6B6B6B; margin-top:.3rem; font-size:1.05rem; text-shadow:0 1px 0 rgba(255,255,255,.9);}
.card {background:#fff; border:2px solid #ECECEC; border-radius:20px; padding:1.3rem 1.4rem; margin:1rem 0; text-align:center;}
.big {font-size:2.3rem; color:@ACC@; line-height:1.25;}
.sub {color:#9A9A9A; font-size:.95rem;}
.timer {font-size:4.2rem; text-align:center; font-variant-numeric: tabular-nums;}
div.stButton > button {
  border-radius:16px; height:3.1rem; font-weight:700; font-size:1.05rem;
  background:#fff; color:@ACCD@; border:2px solid #E8E8E8; border-bottom-width:5px; box-shadow:none;
  transition: transform .05s;
}
div.stButton > button:hover {background:#FAFAFA; border-color:#E8E8E8; color:@ACCD@;}
div.stButton > button:active {transform: translateY(3px); border-bottom-width:2px;}
div.stButton > button[kind="primary"] {background:@ACC@; border-color:@ACCD@; color:#fff;}
div.stButton > button[kind="primary"]:hover {background:@ACC@; color:#fff; border-color:@ACCD@; filter:brightness(1.05);}
div[data-baseweb="input"], div[data-baseweb="select"] > div {border-radius:14px !important; background:#F7F7F7;}
.stTabs [data-baseweb="tab"] {font-weight:700;}

.bob {animation: bob 2.4s ease-in-out infinite;}
@keyframes bob {0%,100%{transform:translateY(0)} 50%{transform:translateY(-14px)}}
.askrow {display:flex; align-items:flex-end; gap:.7rem; margin:1.1rem 0 .3rem;}
.askrow img {flex:none;}
.bubble {position:relative; background:#fff; border:2px solid #E4E4E4; border-radius:18px; padding:.6rem .95rem; font-size:1.05rem; line-height:1.45;}
.bubble::before {content:""; position:absolute; left:-10px; bottom:16px; border:8px solid transparent; border-right-color:#E4E4E4; border-left:0;}
.bubble::after {content:""; position:absolute; left:-6.5px; bottom:17.5px; border:6.5px solid transparent; border-right-color:#fff; border-left:0;}
.stage {position:relative; height:170px; border-radius:24px; overflow:hidden; margin-bottom:.5rem;}
.wander {position:absolute; animation: wander 16s ease-in-out infinite;}
@keyframes wander {0%{left:4%;top:42%} 20%{left:58%;top:6%} 40%{left:72%;top:46%} 60%{left:34%;top:52%} 80%{left:12%;top:8%} 100%{left:4%;top:42%}}
.flip {animation: flip 16s steps(1) infinite;}
@keyframes flip {0%{transform:scaleX(1)} 40%{transform:scaleX(-1)} 100%{transform:scaleX(-1)}}
.hero .fairy {margin-top:.2rem;}
</style>""".replace("@ACCD@", ACCD).replace("@ACC@", ACC), unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("user", None)
ss.setdefault("rec", None)
ss.setdefault("timer", None)
ss.setdefault("cal_month", date.today().replace(day=1))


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
    ss.timer = dict(vent=vent, wait=wait, phase="vent", start=time.time(), end=time.time() + vent * 60)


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
        ss.notice = f"🪟 환기 끝! 창문을 닫아주세요. {t['wait']}분 뒤에 다시 알려드릴게요."
    else:
        t.update(phase="vent", start=now, end=now + t["vent"] * 60)
        ss.notice = f"🌬️ 환기할 시간이에요! 창문을 열어주세요 ({t['vent']}분)."


def timer_view():
    t = ss.timer
    remain = t["end"] - time.time()
    if remain <= 0:
        advance()
        st.rerun()
    label = "환기 중" if t["phase"] == "vent" else "대기 중"
    color = ACC if t["phase"] == "vent" else "#8E9AAF"
    st.markdown(f"<div class='card'><div class='sub'>{label}</div>"
                f"<div class='timer' style='color:{color}'>{int(remain // 60):02d}:{int(remain % 60):02d}</div></div>",
                unsafe_allow_html=True)


# ───────────── 화면: 홈 ─────────────
def page_home():
    hero = (f"<div class='hero'>{fairy_img(130, 'bob')}<h1>{APP_NAME}</h1>"
            "<p>우리 공간에 맞는 환기 시간을 알려줄게요</p></div>")
    st.markdown(scene_html(360, hero), unsafe_allow_html=True)
    st.caption(f"🍃 지금은 {SEASONS[SEASON]['label']} 테마예요")
    if st.button("시작하기", type="primary", use_container_width=True):
        go("setup")
    if st.button("로그인하기", use_container_width=True):
        go("login")


# ───────────── 화면: 로그인 ─────────────
def page_login():
    st.markdown(scene_html(230, f"<div class='hero'>{fairy_img(96, 'bob')}<h1>{APP_NAME}</h1></div>"),
                unsafe_allow_html=True)
    tab_in, tab_up = st.tabs(["로그인", "회원가입"])
    with tab_in:
        email = st.text_input("이메일", key="li_e")
        pw = st.text_input("비밀번호", type="password", key="li_p")
        if st.button("로그인", type="primary", use_container_width=True):
            try:
                res = sb().auth.sign_in_with_password({"email": email, "password": pw})
                ss.user = {"id": res.user.id, "email": res.user.email}
                go("setup")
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
    if st.button("← 처음으로"):
        go("home")


# ───────────── 화면: 입력 + 추천 + 타이머 ─────────────
def ask(q):
    st.markdown(say(q, 46), unsafe_allow_html=True)


def page_setup():
    if ss.get("notice"):
        st.toast(ss.pop("notice"))

    if ss.timer:
        vent = ss.timer["phase"] == "vent"
        st.markdown(wander_stage(SEASONS[SEASON]["sky"]), unsafe_allow_html=True)
        st.markdown(say("창문 활짝! 신선한 공기가 들어오고 있어~ 🌬️" if vent
                        else "잘했어! 지금은 쉬는 시간이야. 때가 되면 내가 깨워줄게~ 😴"), unsafe_allow_html=True)
        st.fragment(run_every=1)(timer_view)()
        if st.button("타이머 종료", use_container_width=True):
            stop_timer()
            st.rerun()
        return

    st.markdown(say("안녕! 나는 <b>환기요정</b>이야 ✨ 몇 가지만 알려주면 딱 맞는 환기 시간을 알려줄게!", 64),
                unsafe_allow_html=True)

    ask("우리 방은 얼마나 넓어?")
    unit = st.radio("면적 단위", ["㎡", "평"], horizontal=True, label_visibility="collapsed")
    size = st.number_input(f"공간 크기 ({unit})", min_value=1.0, value=20.0 if unit == "㎡" else 6.0, step=1.0,
                           label_visibility="collapsed")
    ask("그 방에 몇 명이 함께 있어?")
    people = st.number_input("인원수", min_value=1, value=2, step=1, label_visibility="collapsed")
    ask("열 수 있는 창문은 몇 개야?")
    windows = st.number_input("창문 개수", min_value=1, value=1, step=1, label_visibility="collapsed")

    ask("어느 동네에 살아? 가까운 측정소의 공기를 살펴볼게!")
    sido = st.selectbox("시·도", SIDOS, index=SIDOS.index("대전"), label_visibility="collapsed")
    grade, station_info = None, ""
    try:
        items = fetch_air(sido)
        names = [i["stationName"] for i in items]
        station = st.selectbox("측정소(동네)", names, label_visibility="collapsed")
        item = next(i for i in items if i["stationName"] == station)
        grade = to_int(item.get("pm25Grade")) or to_int(item.get("khaiGrade"))
        station_info = f"{station} · 초미세먼지 {item.get('pm25Value', '-')}㎍/㎥ ({GRADE.get(grade, '측정 불가')})"
    except Exception:
        ask("앗, 공기 정보를 못 가져왔어 😢 오늘 공기는 어때 보여?")
        label = st.select_slider("현재 대기질", list(GRADE.values()), value="보통", label_visibility="collapsed")
        grade = list(GRADE.values()).index(label) + 1
        station_info = f"대기질 {label} (직접 선택)"

    st.divider()
    if st.button("환기시간 추천받기", type="primary", use_container_width=True):
        area = size * 3.3058 if unit == "평" else size
        ss.rec = dict(zip(("interval", "duration"), recommend(area, people, int(windows), grade)),
                      info=station_info, grade=grade)

    if ss.rec:
        r = ss.rec
        wait = r["interval"] - r["duration"]
        st.markdown(say(f"<b>{r['interval']}분</b>마다 <b>{r['duration']}분</b>씩 창문을 열어보자! 🌬️", 64),
                    unsafe_allow_html=True)
        st.markdown(f"<div class='card'><div class='sub'>추천 환기 시간</div>"
                    f"<div class='big'>{r['interval']}분마다 {r['duration']}분</div>"
                    f"<div class='sub'>{r['info']}</div></div>", unsafe_allow_html=True)
        if r["grade"] == 4:
            st.info("미세먼지가 매우 나빠요. 짧게 환기하고 공기청정기를 함께 사용해보세요.")
        st.markdown(say(f"<b>타이머를 가동하시겠습니까?</b><br>{r['duration']}분 환기 → {wait}분 대기를 계속 반복할게!"),
                    unsafe_allow_html=True)
        if st.button("타이머 실행", type="primary", use_container_width=True):
            start_timer(r["duration"], wait)
            st.rerun()
    if ss.user is None:
        st.caption("캘린더 기록은 로그인 후 사용할 수 있어요.")


# ───────────── 화면: 캘린더 ─────────────
@st.dialog("환기 기록")
def day_dialog(d, rows):
    st.markdown(f"#### {d.month}월 {d.day}일")
    if rows:
        st.markdown(say(f"이 날은 <b>{len(rows)}번</b>, 총 <b>{sum(r['minutes'] for r in rows)}분</b> 환기했어!", 46),
                    unsafe_allow_html=True)
        for r in rows:
            c1, c2 = st.columns([4, 1])
            c1.write(f"{r['minutes']}분 · {'직접 입력' if r['source'] == 'manual' else '타이머'}")
            if c2.button("🗑", key=f"del{r['id']}"):
                sb().table("ventilation_logs").delete().eq("id", r["id"]).execute()
                st.rerun()
    else:
        st.markdown(say("이 날은 기록이 없어. 아래에서 직접 추가할 수 있어!", 46), unsafe_allow_html=True)
    st.divider()
    m = st.number_input("직접 추가 (분)", min_value=1, value=5, step=1)
    if st.button("기록 추가", type="primary", use_container_width=True):
        save_log(m, d, "manual")
        st.rerun()


def page_calendar():
    first = ss.cal_month
    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    logs = month_logs(first, last)
    rows_all = [r for v in logs.values() for r in v]
    if rows_all:
        msg = (f"이번 달엔 {len(logs)}일 동안 <b>{len(rows_all)}번</b>, 총 "
               f"<b>{sum(r['minutes'] for r in rows_all)}분</b> 환기했어!")
        if logs.get(str(date.today())):
            msg += f" 오늘은 {len(logs[str(date.today())])}번 했네, 최고야 👏"
    else:
        msg = "이번 달은 아직 기록이 없어. 같이 환기해볼까? 🌬️"
    st.markdown(say(msg, 64), unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 3, 1])
    if c1.button("◀"):
        ss.cal_month = (first.replace(day=1) - __import__("datetime").timedelta(days=1)).replace(day=1)
        st.rerun()
    c2.markdown(f"<h3 style='text-align:center;margin:0'>{first.year}년 {first.month}월</h3>", unsafe_allow_html=True)
    if c3.button("▶"):
        ss.cal_month = (last + __import__("datetime").timedelta(days=1))
        st.rerun()

    css = ["<style>"]
    cols = st.columns(7)
    for c, name in zip(cols, "일월화수목금토"):
        c.markdown(f"<div style='text-align:center;color:#AFAFAF'>{name}</div>", unsafe_allow_html=True)

    clicked = None
    for week in calendar.Calendar(firstweekday=6).monthdatescalendar(first.year, first.month):
        cols = st.columns(7)
        for c, d in zip(cols, week):
            if d.month != first.month:
                continue
            n = len(logs.get(str(d), []))
            lv = 0 if n == 0 else 1 if n <= 2 else 2 if n <= 4 else 3 if n <= 6 else 4
            key = f"day_{d.isoformat()}"
            css.append(f".st-key-{key} button{{background:{LEVELS[lv]};border:2px solid {EDGES[lv]};"
                       f"border-bottom-width:4px;color:{'#fff' if lv >= 3 else '#777'};padding:0;height:2.8rem;}}")
            with c.container(key=key):
                if st.button(str(d.day), key="b" + key, use_container_width=True):
                    clicked = d
    css.append("</style>")
    st.markdown("".join(css), unsafe_allow_html=True)

    st.caption("색이 진할수록 환기를 많이 한 날이에요 · 날짜를 누르면 상세 기록을 볼 수 있어요")
    if clicked:
        day_dialog(clicked, logs.get(str(clicked), []))


# ───────────── 라우팅 ─────────────
if ss.page in ("setup", "calendar"):
    nav = st.columns([1, 1, 1])
    if nav[0].button("🏠 홈", use_container_width=True):
        go("setup")
    if ss.user:
        if nav[1].button("📅 캘린더", use_container_width=True):
            go("calendar")
        if nav[2].button("로그아웃", use_container_width=True):
            try:
                sb().auth.sign_out()
            except Exception:
                pass
            ss.user = None
            go("home")
    else:
        if nav[1].button("로그인", use_container_width=True):
            go("login")

if ss.page == "home":
    page_home()
elif ss.page == "login":
    page_login()
elif ss.page == "setup":
    page_setup()
elif ss.page == "calendar":
    if ss.user:
        page_calendar()
    else:
        go("login")

"""바람·기온을 이용한 창문/환기 추천 (규칙 기반 · 참고용).

날씨는 Open-Meteo(무료, 키 필요 없음)에서 시·도 중심 위치 기준으로 가져옵니다.
건물 바로 앞의 실제 바람은 주변 건물·지형 때문에 다를 수 있어요.
"""
import requests

# 시·도 대표 위치 (위도, 경도)
SIDO_COORDS = {
    "서울": (37.5665, 126.9780), "부산": (35.1796, 129.0756), "대구": (35.8714, 128.6014),
    "인천": (37.4563, 126.7052), "광주": (35.1595, 126.8526), "대전": (36.3504, 127.3845),
    "울산": (35.5384, 129.3114), "세종": (36.4800, 127.2890), "경기": (37.2750, 127.0094),
    "강원": (37.8813, 127.7298), "충북": (36.6357, 127.4917), "충남": (36.6588, 126.6728),
    "전북": (35.8203, 127.1088), "전남": (34.8161, 126.4629), "경북": (36.5760, 128.5056),
    "경남": (35.2383, 128.6924), "제주": (33.4996, 126.5312),
}

DIRS8 = ["북", "북동", "동", "남동", "남", "남서", "서", "북서"]
ANGLE = {name: i * 45 for i, name in enumerate(DIRS8)}

# 건물 모양 → 화면 설명
SHAPES = {
    "직사각형": "일자로 길쭉한 건물",
    "ㄱ자": "ㄱ자로 꺾인 건물",
    "ㅁ자": "가운데 마당(중정)이 있는 건물",
}

DIR_OF = {"N": "북", "S": "남", "E": "동", "W": "서"}

# 위쪽이 북쪽. 글자 하나가 칸 하나이고, N/S/E/W 칸을 눌러 칠하면 그쪽을 향한 창문이에요.
BUILDINGS = {
    "직사각형": [". N N N N .", "W # # # # E", "W # # # # E", "W # # # # E", "W # # # # E", ". S S S S ."],
    "ㅁ자": [". N N N N .", "W # # # # E", "W # c c # E", "W # c c # E", "W # # # # E", ". S S S S ."],
    "ㄱ자": [". N N N N N .", "W # # # # # E", ". S S S S # E", ". . . . W # E",
            ". . . . W # E", ". . . . W # E", ". . . . . S ."],
}

SHAPE_TIPS = {
    "직사각형": "마주 보는 두 면에 창이 있으면 바람 길이 곧게 생겨서 맞통풍이 쉬워요. 바람이 들어오는 면과 반대 면을 함께 여세요.",
    "ㄱ자": "꺾이는 모퉁이 안쪽은 바람이 빙글 돌면서 약해져요. 바람이 모퉁이 안쪽을 향해 불면 바깥쪽 창을 먼저 열고, 안쪽 창은 보조로 여세요.",
    "ㅁ자": "가운데 마당(중정)은 바람이 약한 곳이에요. 밤에는 시원한 공기가 중정에 고였다가 위로 빠져나가서, 바깥쪽 창과 중정 쪽 창을 같이 열면 공기가 가로질러 흘러요.",
}


def compass(deg):
    """바람이 불어오는 방향(도) → 북·북동·... 이름"""
    return DIRS8[int((deg % 360 + 22.5) // 45) % 8]


def fetch_weather(lat, lon):
    r = requests.get("https://api.open-meteo.com/v1/forecast", params=dict(
        latitude=lat, longitude=lon,
        current="temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m",
        hourly="temperature_2m", wind_speed_unit="ms", timezone="Asia/Seoul", forecast_days=2), timeout=10)
    r.raise_for_status()
    j = r.json()
    cur, now = j["current"], j["current"]["time"]
    hourly = zip(j["hourly"]["time"], j["hourly"]["temperature_2m"])
    upcoming = [(t, v) for t, v in hourly if v is not None and t >= now[:13] + ":00"][:24]
    if not upcoming:
        upcoming = [(now, cur["temperature_2m"])]
    return dict(now=now, temp=cur["temperature_2m"], humidity=cur.get("relative_humidity_2m"),
                wind_speed=cur["wind_speed_10m"], wind_deg=cur["wind_direction_10m"],
                coolest=min(upcoming, key=lambda p: p[1]), hottest=max(upcoming, key=lambda p: p[1]))


def _angle_diff(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)


def classify(dirs, wind_from_deg):
    """창문이 향한 방향별로 바람이 들어오는 쪽 / 빠져나가는 쪽 / 옆으로 스치는 쪽으로 나눔"""
    inflow, outflow, side = [], [], []
    for d in dirs:
        diff = _angle_diff(ANGLE[d], wind_from_deg)
        (inflow if diff <= 67.5 else outflow if diff >= 112.5 else side).append(d)
    return inflow, outflow, side


def _hour_label(iso, now_iso):
    h = int(iso[11:13])
    ap = "오전" if h < 12 else "오후"
    h12 = h % 12 or 12
    day = "" if iso[:10] == now_iso[:10] else "내일 "
    return f"{day}{ap} {h12}시"


def _join(names):
    return "·".join(names)


def analyze(w, dirs, shape, duration):
    """날씨(w)·창문 방향·건물 모양으로 환기 시간 보정 + 안내 문구(tips) 만들기
    (실내 온도는 알 수 없어서 바깥 기온만으로 판단해요)"""
    out, speed = w["temp"], w["wind_speed"]
    wfrom = compass(w["wind_deg"])
    state = ("hot" if out >= 33 else "warm" if out >= 28 else "even" if out >= 24
             else "cool" if out >= 10 else "cold")
    delta = {"hot": -2, "warm": -2, "even": 0, "cool": 2, "cold": -2}[state]
    calm = speed < 1.0
    if calm and state in ("even", "cool"):
        delta += 2
    new_duration = max(3, min(15, duration + delta))
    cool_label = f"{_hour_label(w['coolest'][0], w['now'])}({w['coolest'][1]:.0f}°C)"
    tips = []

    # 1) 바람
    if calm:
        tips.append(("오늘 바람", f"바람이 거의 없어요(초속 {speed:.1f}m). 창문을 최대한 넓게 열고, "
                                  f"위쪽과 아래쪽 창을 같이 열면 공기가 위로 빠져나가요. 바깥 기온은 {out:.0f}°C예요."))
    else:
        tips.append(("오늘 바람", f"지금 <b>{wfrom}풍</b>이 초속 {speed:.1f}m로 불어요. 바깥 기온은 {out:.0f}°C예요."))

    # 2) 어느 쪽 창문을 열까
    if dirs and calm:
        tips.append(("추천 창문", f"바람이 약해서 방향보다 공기가 지나갈 길이 중요해요. 칠한 창문(<b>{_join(dirs)}쪽</b>)을 "
                                  f"되도록 마주 보는 쪽끼리 같이 열고, 방문도 열어 두세요."))
    elif dirs:
        inflow, outflow, side = classify(dirs, w["wind_deg"])
        parts = []
        if inflow and outflow:
            parts.append(f"<b>{_join(inflow)}쪽</b> 창문으로 바람이 들어오고 <b>{_join(outflow)}쪽</b> 창문으로 빠져나가요. "
                         f"두 쪽을 같이 열면 맞통풍이 돼서 환기가 가장 빨라요.")
        elif inflow:
            parts.append(f"<b>{_join(inflow)}쪽</b> 창문으로 바람이 들어와요. 바람이 빠져나갈 반대쪽 창문이나 "
                         f"방문을 함께 열어 공기가 지나갈 길을 만들어 주세요.")
        elif outflow:
            parts.append(f"열 수 있는 창이 바람이 불어오는 반대쪽(<b>{_join(outflow)}</b>)뿐이에요. 바람이 약하게 빠져나가는 "
                         f"쪽이라서 창을 넓게 열고 방문도 열어 두면 도움이 돼요.")
        if side:
            parts.append(f"<b>{_join(side)}쪽</b> 창문은 바람이 옆으로 스쳐 가서 보조로 여세요.")
        tips.append(("추천 창문", " ".join(parts)))

    # 3) 건물 모양
    shape_text = SHAPE_TIPS.get(shape, "")
    if shape == "ㅁ자" and state in ("hot", "warm"):
        shape_text += " 낮에 중정이 달궈졌다면 중정 쪽 창은 닫아 두세요."
    if shape_text:
        tips.append((f"{shape} 건물 팁", shape_text))

    # 4) 열(열섬) 관점
    if state in ("hot", "warm"):
        heat = (f"바깥이 {out:.0f}°C로 더워서 지금 오래 열면 열이 들어와요. 환기를 <b>{new_duration}분</b>으로 짧게 잡았어요. "
                f"가장 시원한 시간은 <b>{cool_label}</b>쯤이니 그때 길게 열어 열을 내보내세요.")
    elif state == "even":
        heat = (f"바깥이 {out:.0f}°C예요. 가장 시원한 시간은 <b>{cool_label}</b>쯤이니, 더운 날에는 그때 "
                f"환기를 몰아서 하면 좋아요.")
    elif state == "cool":
        heat = (f"바깥이 {out:.0f}°C로 시원해서 실내 열을 내보내기 좋아요. 환기를 <b>{new_duration}분</b>으로 늘렸어요. "
                f"가장 시원한 시간은 <b>{cool_label}</b>쯤이에요.")
    else:
        heat = (f"바깥이 {out:.0f}°C로 추워요. 실내 열을 지키려면 짧고 굵게 <b>{new_duration}분</b>만 환기하세요.")
    if state != "cold":
        heat += (" 시원할 때 환기해서 에어컨을 덜 쓰면, 에어컨 실외기가 내뿜는 열(도시 열섬의 원인 중 하나)을 "
                 "줄이는 데 작게나마 도움이 돼요.")
    tips.append(("열 줄이기", heat))
    return dict(duration=new_duration, tips=tips, state=state)


import streamlit as st
from datetime import datetime, timedelta, timezone
import random
import csv
import time

# ===============================
# 日本時間
# ===============================
JST = timezone(timedelta(hours=9))
def now_dt(): return datetime.now(JST)
def now_hm():
    dt = now_dt()
    return dt.hour, dt.minute

# ===============================
# 5分間隔生成
# ===============================
def generate_5min_times(start_h, start_m, end_h, end_m):
    times = {}
    h, m = start_h, start_m
    while (h < end_h) or (h == end_h and m <= end_m):
        if h not in times:
            times[h] = []
        times[h].append(f"{m:02d}")
        m += 5
        if m >= 60:
            m -= 60
            h += 1
    return times

# 朝ダイヤ
niiza_to_school_morning = generate_5min_times(7, 40, 8, 40)
school_to_niiza_morning_weekday = generate_5min_times(7, 50, 8, 35)
school_to_niiza_morning_saturday = generate_5min_times(7, 50, 8, 40)

# ===============================
# バス時刻表（あなたの最新版）
# ===============================
bus_timetable = {
    "志木駅 → 立教新座": {
        "平日": {
            10: ["10◎", "20", "25", "30", "35◎"],
            11: ["50"],
            12: ["40", "45", "50"],
            13: ["05", "25"],
            14: ["30", "55"],
            15: ["30", "50", "55"],
            16: ["05", "45"],
            17: ["05", "15", "25", "55"],
            18: ["30"],
        },
        "土曜": {
            10: ["10◎", "25◎"],
            12: ["35◎", "40", "50"],
            13: ["10◎", "15", "30"],
            15: ["05", "35"],
            16: ["05", "35", "45"],
            17: ["05"],
        },
        "日祝": {
            12: ["00"],
        },
    },

    "新座駅 → 立教新座": {
        "平日": {
            7: ["30", "40"],
            8: ["40", "45"],
            9: ["00", "15", "45", "55"],
            10: ["05", "15", "25", "30", "35"],
            11: ["35", "50"],
            12: ["45", "50"],
            13: ["05", "10", "40"],
            14: ["40"],
            15: ["05◎", "15", "30", "40", "45", "50", "55△"],
            16: ["20", "50"],
            17: ["10", "15", "20", "30", "40"],
            18: ["05", "10", "30", "40", "45"],
            **niiza_to_school_morning,
        },
        "土曜": {
            7: ["30", "40"],
            8: ["40", "45", "50"],
            9: ["30", "55"],
            10: ["25", "35", "55"],
            11: ["25", "40", "55"],
            12: ["45", "55"],
            13: ["00", "05", "15", "20", "25"],
            14: ["20", "50"],
            15: ["20", "35◎", "50"],
            16: ["20", "30", "50"],
            17: ["20"],
            **niiza_to_school_morning,
        },
        "日祝": {
            12: ["25"],
            13: ["45"],
        },
    },

    "立教新座 → 志木駅": {
        "平日": {
            10: ["40"],
            11: ["45"],
            12: ["35◎", "40", "45"],
            13: ["00", "20"],
            14: ["25", "50"],
            15: ["05◎", "20", "25", "45", "50"],
            16: ["00", "40"],
            17: ["00", "05", "10", "20", "25◎", "30", "50"],
            18: ["25", "40"],
            19: ["00", "05◎", "20", "55"],
            20: ["45"],
            21: ["15"],
        },
        "土曜": {
            12: ["30", "35◎", "45"],
            13: ["05", "10", "25"],
            15: ["00", "30◎", "45"],
            16: ["00", "30", "40"],
            17: ["00", "30"],
            18: ["00"],
            19: ["00"],
        },
        "日祝": {
            13: ["55"],
        },
    },

    "立教新座 → 新座駅": {
        "平日": {
            8: ["50"],
            9: ["05", "35", "45", "55"],
            10: ["05", "15", "20", "25"],
            11: ["25", "40"],
            12: ["35", "40", "55"],
            13: ["00", "30"],
            14: ["30", "55"],
            15: ["05", "20", "25", "30", "35", "40", "45△"],
            16: ["10", "40"],
            17: ["00", "05", "10", "20", "30", "45◎", "55"],
            18: ["00", "20◎", "30", "35"],
            19: ["00", "05", "30", "45"],
            20: ["45"],
            21: ["15"],
            **school_to_niiza_morning_weekday,
        },
        "土曜": {
            8: ["40"],
            9: ["20", "45"],
            10: ["15", "25", "45"],
            11: ["15", "30", "45"],
            12: ["35", "45", "50", "55"],
            13: ["05", "10", "15"],
            14: ["10", "40"],
            15: ["10", "25◎", "40"],
            16: ["10", "20", "40"],
            17: ["10", "30", "40"],
            18: ["10", "30"],
            19: ["00"],
            **school_to_niiza_morning_saturday,
        },
        "日祝": {
            12: ["15"],
            13: ["35"],
        },
    },
}

# ===============================
# 試験期間判定（calendar.csv）
# ===============================
def is_exam_period(date: datetime):
    try:
        with open("calendar.csv", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row["date"] == date.strftime("%Y-%m-%d"):
                    return row["exam"] == "1"
    except:
        return False
    return False

# ===============================
# バス検索ロジック
# ===============================
def find_next_bus(route_name: str, now: datetime):
    weekday = now.weekday()
    if weekday <= 4:
        day_type = "平日"
    elif weekday == 5:
        day_type = "土曜"
    else:
        day_type = "日祝"

    timetable = bus_timetable[route_name][day_type]
    exam = is_exam_period(now)

    current_h = now.hour
    current_m = now.minute

    for hour in sorted(timetable.keys()):
        for minute in timetable[hour]:
            if exam and "△" in minute:
                continue

            m = int(minute[:2])
            if hour > current_h or (hour == current_h and m >= current_m):
                return f"{hour}時{minute}"

    return None

def find_next_5_buses_with_diff(route_name: str, now: datetime):
    weekday = now.weekday()
    if weekday <= 4:
        day_type = "平日"
    elif weekday == 5:
        day_type = "土曜"
    else:
        day_type = "日祝"

    timetable = bus_timetable[route_name][day_type]
    exam = is_exam_period(now)

    now_total = now.hour * 60 + now.minute
    result = []

    for hour in sorted(timetable.keys()):
        for minute in timetable[hour]:
            if exam and "△" in minute:
                continue

            m = int(minute[:2])
            bus_total = hour * 60 + m

            if bus_total >= now_total:
                diff = bus_total - now_total
                result.append({
                    "time": f"{hour}時{minute}",
                    "diff": diff
                })

            if len(result) == 5:
                return result

    return result
# ===============================
# 状態管理
# ===============================
if "page" not in st.session_state:
    st.session_state.page = "home"
if "pass_" not in st.session_state:
    st.session_state.pass_ = None
if "pass_time" not in st.session_state:
    st.session_state.pass_time = 0
if "pass_history" not in st.session_state:
    st.session_state.pass_history = []
if "order_history" not in st.session_state:
    st.session_state.order_history = []

def go(page):
    st.session_state.page = page
    st.rerun()


# ===============================
# ホーム
# ===============================
def home():
    st.title("ホーム")

    now = now_dt()
    weekday = now.strftime("%a")
    weekday_jp = {"Mon":"月","Tue":"火","Wed":"水","Thu":"木","Fri":"金","Sat":"土","Sun":"日"}[weekday]

    st.write(f"現在時刻：{now.strftime('%H:%M')}（{weekday_jp}曜）")

    st.write("### 🎫 優先パス")
    st.write(st.session_state.pass_ or "なし")

    st.write("### パス履歴")
    if st.session_state.pass_history:
        for p,t in st.session_state.pass_history:
            st.write(f"・{p}（{t}）")
    else:
        st.write("・なし")

    st.write("### 注文履歴")
    if st.session_state.order_history:
        for o,t in st.session_state.order_history:
            st.write(f"・{o}（{t}）")
    else:
        st.write("・なし")

    st.write("---")
    if st.button("☰ メニューへ"):
        go("menu")


# ===============================
# マイページ
# ===============================
def mypage():
    st.title("マイページ")
    st.write("クラス：高校2年3組")

    now = now_dt()
    weekday = now.strftime("%a")
    weekday_jp = {"Mon":"月","Tue":"火","Wed":"水","Thu":"木","Fri":"金","Sat":"土","Sun":"日"}[weekday]

    st.write(f"今日は {weekday_jp}曜日 です")

    if st.button("← メニューへ戻る"):
        go("menu")


# ===============================
# 教室・施設検索
# ===============================
def search_page():
    st.title("教室・施設検索")

    mode = st.radio("検索方法を選択", ["教室から探す", "施設から探す", "建物から探す"])

    if mode == "教室から探す":
        school = st.selectbox("学校", ["高校","中学"])
        grade = st.selectbox("学年", ["1年","2年","3年"])
        if school == "高校":
            cls = st.selectbox("クラス", highschool[grade])
        else:
            cls = st.selectbox("クラス", middleschool[grade])

        if st.button("詳細を見る"):
            st.subheader(f"教室詳細：{cls}")
            st.write("教室：", cls)
            st.write("建物：", classroom_building.get(cls,"本館"))
            st.write("混雑状況：", random.choice(["空いている","やや混雑","混雑"]))

    elif mode == "施設から探す":
        name = st.selectbox("施設", sorted(facilities.keys()))
        if st.button("施設詳細を見る"):
            bld = facilities[name]
            st.subheader(f"施設詳細：{name}")
            st.write("施設：", name)
            st.write("場所：", bld)
            st.write("混雑状況：", random.choice(["空いている","やや混雑","混雑"]))
            if bld in building_classrooms:
                st.write("この建物の教室一覧：")
                for r in building_classrooms[bld]:
                    st.write("・", r)

    else:
        bld = st.selectbox("建物", ["本館","2号館","3号館"])
        st.subheader(f"建物詳細：{bld}")
        if bld in building_classrooms:
            st.write("教室一覧：")
            for r in building_classrooms[bld]:
                st.write("・", r)

    if st.button("← メニューへ戻る"):
        go("menu")
# ===============================
# バスページ（新バスシステム対応）
# ===============================
def bus_page():
    st.title("立教バス（正確版）")

    route = st.selectbox("路線を選択", list(bus_timetable.keys()))

    now = now_dt()
    st.write(f"現在時刻：{now.strftime('%H:%M')}")

    # 次の1本
    next_bus = find_next_bus(route, now)
    # 次の5本
    next5 = find_next_5_buses_with_diff(route, now)

    st.subheader("次のバス")
    if next_bus:
        st.write(f"🚌 **{next_bus} 発**")
    else:
        st.write("本日の運行は終了しています")

    st.subheader("次の5本")
    if next5:
        for b in next5:
            t = b["time"]
            diff = b["diff"]
            st.write(f"・{t}（あと {diff} 分）")
    else:
        st.write("該当する便がありません")

    st.write("---")
    st.write("※ △：試験期間は運休（calendar.csv で判定）")
    st.write("※ ◎：混雑便")

    if st.button("← メニューへ戻る"):
        go("menu")


# ===============================
# 優先パス
# ===============================
def priority_pass():
    st.title("優先パス")

    p = st.selectbox("パスの種類", ["バス", "食堂"])

    if st.button("パスを取得"):
        now_ts = time.time()
        last = st.session_state.pass_time

        if last and now_ts - last < 1800:
            remain = int(1800 - (now_ts - last))
            st.error("前回の取得から30分経過していません。")
            st.write(f"あと {remain//60}分 {remain%60}秒 待ってください。")
        else:
            h, m = now_hm()
            now_str = f"{h:02d}:{m:02d}"
            st.session_state.pass_ = p
            st.session_state.pass_time = now_ts
            st.session_state.pass_history.append((p, now_str))
            st.success(f"{p}パスを取得しました（{now_str}）")

    if st.button("← メニューへ戻る"):
        go("menu")


# ===============================
# モバイルオーダー
# ===============================
def mobile_order():
    st.title("モバイルオーダー")

    item = st.selectbox("メニュー", menu_items)
    qty = st.number_input("個数", min_value=1, max_value=10, value=1)

    if st.button("注文"):
        h, m = now_hm()
        now_str = f"{h:02d}:{m:02d}"
        st.session_state.order_history.append((f"{item} × {qty}", now_str))
        st.success(f"{item} × {qty} を {now_str} に注文しました")

    if st.button("← メニューへ戻る"):
        go("menu")
# ===============================
# メニュー画面
# ===============================
def menu():
    st.title("メニュー")

    if st.button("🏠 ホーム"):
        go("home")
    if st.button("📘 マイページ"):
        go("mypage")
    if st.button("🏫 教室・施設検索"):
        go("search")
    if st.button("🚌 立教バス（正確版）"):
        go("bus")
    if st.button("🎫 優先パス"):
        go("pass")
    if st.button("🍜 モバイルオーダー"):
        go("order")


# ===============================
# 画面遷移（アプリ本体）
# ===============================
page = st.session_state.page

if page == "home":
    home()
elif page == "menu":
    menu()
elif page == "mypage":
    mypage()
elif page == "search":
    search_page()
elif page == "bus":
    bus_page()
elif page == "pass":
    priority_pass()
elif page == "order":
    mobile_order()
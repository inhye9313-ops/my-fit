import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st


# ------------------------------------------------------------
# MY FIT - Simple, warm ivory & butter-yellow prototype
# ------------------------------------------------------------
st.set_page_config(
    page_title="MY FIT",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_PATH = Path(__file__).with_name("my_fit_v2.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles_v2 (
                name TEXT PRIMARY KEY,
                chest_circumference REAL NOT NULL,
                shoulder_width REAL NOT NULL,
                arm_length REAL NOT NULL,
                preferred_length REAL NOT NULL
            )
            """
        )


def load_profile(name):
    if not name:
        return None
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT chest_circumference, shoulder_width, arm_length, preferred_length
            FROM profiles_v2 WHERE name = ?
            """,
            (name,),
        ).fetchone()
    if row is None:
        return None
    return {
        "chest_circumference": row[0],
        "shoulder_width": row[1],
        "arm_length": row[2],
        "preferred_length": row[3],
    }


def save_profile(name, chest, shoulder, arm, preferred_length):
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO profiles_v2
                (name, chest_circumference, shoulder_width, arm_length, preferred_length)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                chest_circumference = excluded.chest_circumference,
                shoulder_width = excluded.shoulder_width,
                arm_length = excluded.arm_length,
                preferred_length = excluded.preferred_length
            """,
            (name, chest, shoulder, arm, preferred_length),
        )


def calculate_fit(row, profile, fit_style):
    """A simple demonstration score, not a professionally validated sizing standard."""
    fit_targets = {
        "슬림핏": {"chest_ease": 8.0, "shoulder_ease": 0.5},
        "정핏": {"chest_ease": 14.0, "shoulder_ease": 2.0},
        "오버핏": {"chest_ease": 22.0, "shoulder_ease": 5.0},
    }
    target = fit_targets[fit_style]

    length = float(row["총장(cm)"])
    shoulder = float(row["어깨 단면(cm)"])
    chest_width = float(row["가슴 단면(cm)"])
    sleeve = float(row["팔 길이(cm)"])

    chest_ease = chest_width * 2 - profile["chest_circumference"]
    shoulder_ease = shoulder - profile["shoulder_width"]
    length_difference = length - profile["preferred_length"]
    sleeve_difference = sleeve - profile["arm_length"]

    # Each difference is normalized so that the four measurements
    # can contribute to one easy-to-understand demonstration score.
    chest_error = min(abs(chest_ease - target["chest_ease"]) / 12.0, 1.0)
    shoulder_error = min(abs(shoulder_ease - target["shoulder_ease"]) / 5.0, 1.0)
    length_error = min(abs(length_difference) / 10.0, 1.0)
    sleeve_error = min(abs(sleeve_difference) / 7.0, 1.0)

    weighted_error = (
        chest_error * 0.35
        + shoulder_error * 0.25
        + length_error * 0.20
        + sleeve_error * 0.20
    )
    score = round((1 - weighted_error) * 100, 1)

    return {
        "사이즈": row["사이즈"],
        "총장(cm)": length,
        "어깨 단면(cm)": shoulder,
        "가슴 단면(cm)": chest_width,
        "팔 길이(cm)": sleeve,
        "가슴 여유분(cm)": round(chest_ease, 1),
        "어깨 여유분(cm)": round(shoulder_ease, 1),
        "추천 점수": score,
        "length_difference": length_difference,
        "sleeve_difference": sleeve_difference,
    }


initialize_db()

# Warm, minimal visual style. The design intentionally avoids decorative emoji.
st.markdown(
    """
    <style>
    :root {
        --cream: #FFFDF6;
        --ivory: #F8F4E8;
        --butter: #F0DF9A;
        --butter-deep: #E6D17B;
        --ink: #514B3D;
        --muted: #8B8372;
        --line: #EAE3D3;
        --white: #FFFFFF;
    }
    .stApp { background: var(--cream); color: var(--ink); }
    [data-testid="stHeader"] { background: rgba(255,253,246,0.92); }
    .block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 3rem; }
    section[data-testid="stSidebar"] {
        background: var(--ivory);
        border-right: 1px solid var(--line);
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 { color: var(--ink); }
    h1, h2, h3 { color: var(--ink); letter-spacing: -0.035em; }
    p, label, [data-testid="stMarkdownContainer"] { color: var(--ink); }
    .myfit-kicker {
        color: var(--muted); font-size: 0.82rem; letter-spacing: 0.13em;
        font-weight: 650; margin-bottom: 0.65rem;
    }
    .myfit-hero {
        background: linear-gradient(120deg, #F8F1D9 0%, #FFFDF6 75%);
        border: 1px solid var(--line); border-radius: 22px;
        padding: 2.1rem 2.2rem; margin: 0.5rem 0 1.5rem 0;
    }
    .myfit-hero-title {
        color: var(--ink); font-size: clamp(1.8rem, 4vw, 2.65rem);
        line-height: 1.25; font-weight: 750; letter-spacing: -0.055em;
        margin: 0 0 0.75rem 0;
    }
    .myfit-hero-copy { color: #756D5D; font-size: 1rem; margin: 0; }
    .myfit-card {
        background: var(--white); border: 1px solid var(--line);
        border-radius: 17px; padding: 1.15rem 1.25rem; margin-bottom: 0.8rem;
    }
    .myfit-card-title { font-size: 1.02rem; font-weight: 700; margin-bottom: 0.35rem; }
    .myfit-muted { color: var(--muted); font-size: 0.9rem; }
    .myfit-result {
        background: #F8F1D9; border: 1px solid #E9DDAF;
        border-radius: 18px; padding: 1.35rem 1.5rem; margin: 0.4rem 0 1.2rem 0;
    }
    .myfit-result-label { color: #81734C; font-size: 0.85rem; font-weight: 650; }
    .myfit-result-size { color: var(--ink); font-size: 2rem; font-weight: 800; margin-top: 0.15rem; }
    .stButton > button {
        background: var(--butter); color: #4D4637; border: 1px solid #E8D99C;
        border-radius: 11px; min-height: 2.7rem; font-weight: 700;
    }
    .stButton > button:hover { background: var(--butter-deep); color: #4D4637; border-color: var(--butter-deep); }
    div[data-testid="stTextInput"] input,
    div[data-testid="stNumberInput"] input,
    div[data-testid="stSelectbox"] div[data-baseweb="select"] {
        background: #FFFFFF; border-radius: 10px;
    }
    div[data-testid="stForm"] {
        background: #FFFFFF; border: 1px solid var(--line);
        border-radius: 16px; padding: 1rem 1rem 0.4rem 1rem;
    }
    div[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }
    hr { border-color: var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar navigation
with st.sidebar:
    st.markdown("# MY FIT")
    st.caption("FIND YOUR COMFY FIT")
    st.divider()
    page = st.radio(
        "MENU",
        ["HOME", "MY SIZE", "SIZE FIT", "RESULT"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("나에게 맞는 사이즈를 더 쉽게 찾는 방법")


if page == "HOME":
    st.markdown(
        """
        <div class="myfit-hero">
            <div class="myfit-kicker">FIND YOUR COMFY FIT</div>
            <div class="myfit-hero-title">오늘의 쇼핑, 사이즈 고민은 MY FIT</div>
            <p class="myfit-hero-copy">내 신체 치수와 옷의 실측 사이즈를 비교해 나에게 맞는 핏을 찾아보세요.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    left, right = st.columns(2)
    with left:
        st.markdown(
            """
            <div class="myfit-card">
                <div class="myfit-card-title">01. MY SIZE</div>
                <div class="myfit-muted">나의 신체 치수와 선호하는 옷 길이를 저장해요.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            """
            <div class="myfit-card">
                <div class="myfit-card-title">02. SIZE FIT</div>
                <div class="myfit-muted">구매하려는 옷의 S·M·L 실측 사이즈를 입력해요.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    st.markdown(
        """
        <div class="myfit-card">
            <div class="myfit-card-title">03. RESULT</div>
            <div class="myfit-muted">네 가지 치수를 비교해 추천 사이즈와 핏 정보를 확인해요. :)</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.info("먼저 MY SIZE에서 나의 치수를 저장한 뒤 SIZE FIT에서 옷의 사이즈표를 입력해 주세요.")


elif page == "MY SIZE":
    st.markdown('<div class="myfit-kicker">MY PROFILE</div>', unsafe_allow_html=True)
    st.title("나의 사이즈 저장")
    st.write("한 번 저장한 치수는 다음에도 불러와 사용할 수 있어요.")

    name = st.text_input("프로필 이름", value=st.session_state.get("profile_name", ""), placeholder="예: 나의 프로필")
    existing = load_profile(name.strip()) if name.strip() else None

    default_chest = float(existing["chest_circumference"]) if existing else 90.0
    default_shoulder = float(existing["shoulder_width"]) if existing else 40.0
    default_arm = float(existing["arm_length"]) if existing else 58.0
    default_length = float(existing["preferred_length"]) if existing else 65.0

    with st.form("profile_form"):
        st.markdown("#### 나의 신체 치수")
        c1, c2 = st.columns(2)
        with c1:
            chest = st.number_input("가슴둘레 (cm)", min_value=1.0, max_value=200.0, value=default_chest, step=0.5)
            shoulder = st.number_input("어깨너비 (cm)", min_value=1.0, max_value=100.0, value=default_shoulder, step=0.5)
        with c2:
            arm = st.number_input("팔 길이 (cm)", min_value=1.0, max_value=150.0, value=default_arm, step=0.5)
            preferred_length = st.number_input("선호하는 옷 총장 (cm)", min_value=1.0, max_value=200.0, value=default_length, step=0.5)
        st.caption("총장은 신체 길이가 아니라, 평소 원하는 상의의 옷 길이를 입력해 주세요.")
        save_clicked = st.form_submit_button("내 사이즈 저장", use_container_width=True)

    if save_clicked:
        if not name.strip():
            st.warning("프로필 이름을 먼저 입력해 주세요.")
        else:
            save_profile(name.strip(), chest, shoulder, arm, preferred_length)
            st.session_state["profile_name"] = name.strip()
            st.success("나의 사이즈를 저장했어요.")

    if name.strip() and existing:
        st.caption("저장된 프로필을 불러왔어요. 값을 수정한 뒤 다시 저장할 수 있어요.")


elif page == "SIZE FIT":
    st.markdown('<div class="myfit-kicker">CLOTHING SIZE</div>', unsafe_allow_html=True)
    st.title("옷 사이즈 입력")
    st.write("온라인 쇼핑몰의 사이즈표를 보고 각 사이즈의 실측값을 입력해 주세요.")

    saved_names = []
    with get_connection() as conn:
        saved_names = [row[0] for row in conn.execute("SELECT name FROM profiles_v2 ORDER BY name").fetchall()]

    if not saved_names:
        st.warning("먼저 MY SIZE에서 나의 치수를 저장해 주세요.")
    else:
        default_index = 0
        current_name = st.session_state.get("profile_name", "")
        if current_name in saved_names:
            default_index = saved_names.index(current_name)
        selected_name = st.selectbox("사용할 내 프로필", saved_names, index=default_index)
        profile = load_profile(selected_name)

        with st.form("clothing_form"):
            product_name = st.text_input("상품명 (선택)", placeholder="예: 베이직 코튼 셔츠")
            fit_style = st.radio("원하는 핏", ["슬림핏", "정핏", "오버핏"], horizontal=True, index=1)
            st.markdown("#### 옷의 실측 사이즈 (cm)")
            st.caption("가슴 단면은 옷을 바닥에 펼쳐 잰 한쪽 너비를 입력해 주세요.")
            size_df = pd.DataFrame(
                {
                    "사이즈": ["S", "M", "L"],
                    "총장(cm)": [None, None, None],
                    "어깨 단면(cm)": [None, None, None],
                    "가슴 단면(cm)": [None, None, None],
                    "팔 길이(cm)": [None, None, None],
                }
            )
            edited_df = st.data_editor(
                size_df,
                hide_index=True,
                use_container_width=True,
                num_rows="fixed",
                column_config={
                    "사이즈": st.column_config.TextColumn("사이즈", disabled=True, width="small"),
                    "총장(cm)": st.column_config.NumberColumn("총장(cm)", min_value=0.0, max_value=200.0, step=0.5, format="%.1f"),
                    "어깨 단면(cm)": st.column_config.NumberColumn("어깨 단면(cm)", min_value=0.0, max_value=100.0, step=0.5, format="%.1f"),
                    "가슴 단면(cm)": st.column_config.NumberColumn("가슴 단면(cm)", min_value=0.0, max_value=120.0, step=0.5, format="%.1f"),
                    "팔 길이(cm)": st.column_config.NumberColumn("팔 길이(cm)", min_value=0.0, max_value=150.0, step=0.5, format="%.1f"),
                },
            )
            analyze_clicked = st.form_submit_button("나에게 맞는 사이즈 찾기", use_container_width=True)

        if analyze_clicked:
            required_columns = ["총장(cm)", "어깨 단면(cm)", "가슴 단면(cm)", "팔 길이(cm)"]
            valid_rows = []
            incomplete_sizes = []
            for _, row in edited_df.iterrows():
                values = [row[column] for column in required_columns]
                if all(pd.notna(value) and float(value) > 0 for value in values):
                    valid_rows.append(row)
                else:
                    incomplete_sizes.append(row["사이즈"])

            if not valid_rows:
                st.warning("최소 한 가지 사이즈의 네 가지 실측값을 모두 입력해 주세요.")
            else:
                results = [calculate_fit(row, profile, fit_style) for row in valid_rows]
                results.sort(key=lambda item: item["추천 점수"], reverse=True)
                st.session_state["last_result"] = {
                    "product_name": product_name.strip() or "입력한 상품",
                    "profile_name": selected_name,
                    "fit_style": fit_style,
                    "results": results,
                }
                st.success("사이즈 비교가 완료됐어요. 왼쪽 메뉴의 RESULT에서 확인해 주세요.")
                if incomplete_sizes:
                    st.caption("실측값이 모두 입력되지 않은 사이즈는 비교에서 제외했어요: " + ", ".join(incomplete_sizes))


elif page == "RESULT":
    st.markdown('<div class="myfit-kicker">YOUR FIT RESULT</div>', unsafe_allow_html=True)
    st.title("사이즈 추천 결과")
    result = st.session_state.get("last_result")

    if not result:
        st.info("아직 비교 결과가 없어요. SIZE FIT에서 옷의 실측 사이즈를 입력해 주세요.")
    else:
        best = result["results"][0]
        st.caption(f"상품: {result['product_name']}  |  프로필: {result['profile_name']}  |  원하는 핏: {result['fit_style']}")
        st.markdown(
            f"""
            <div class="myfit-result">
                <div class="myfit-result-label">MY FIT 추천 사이즈</div>
                <div class="myfit-result-size">{best['사이즈']} 사이즈</div>
                <div class="myfit-muted">비교 점수 {best['추천 점수']:.1f}점 / 100점</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("#### 사이즈별 실측값 비교")
        display_df = pd.DataFrame(result["results"])[
            ["사이즈", "총장(cm)", "어깨 단면(cm)", "가슴 단면(cm)", "팔 길이(cm)", "가슴 여유분(cm)", "추천 점수"]
        ]
        st.dataframe(
            display_df,
            hide_index=True,
            use_container_width=True,
            column_config={
                "추천 점수": st.column_config.ProgressColumn("추천 점수", min_value=0, max_value=100, format="%.1f점"),
            },
        )

        st.markdown("#### 추천 사이즈의 치수")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("총장", f"{best['총장(cm)']:.1f} cm")
        m2.metric("어깨 단면", f"{best['어깨 단면(cm)']:.1f} cm")
        m3.metric("가슴 단면", f"{best['가슴 단면(cm)']:.1f} cm")
        m4.metric("팔 길이", f"{best['팔 길이(cm)']:.1f} cm")

        st.markdown("#### 내 치수와 비교")
        length_text = f"선호 총장보다 {abs(best['length_difference']):.1f}cm {'길어요' if best['length_difference'] > 0 else '짧아요' if best['length_difference'] < 0 else '같아요'}."
        sleeve_text = f"내 팔 길이보다 {abs(best['sleeve_difference']):.1f}cm {'길어요' if best['sleeve_difference'] > 0 else '짧아요' if best['sleeve_difference'] < 0 else '같아요'}."
        shoulder_text = f"어깨 여유분은 {best['어깨 여유분(cm)']:.1f}cm예요."
        chest_text = f"가슴둘레 기준 여유분은 {best['가슴 여유분(cm)']:.1f}cm예요."
        st.markdown(
            f"""
            <div class="myfit-card">
                <div class="myfit-card-title">{length_text}</div>
                <div class="myfit-card-title">{shoulder_text}</div>
                <div class="myfit-card-title">{chest_text}</div>
                <div class="myfit-card-title">{sleeve_text}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("안내: 추천 점수와 핏 기준은 프로젝트 시연을 위한 자체 계산 예시이며, 의류 브랜드의 공식 사이즈 기준이나 착용 정확도를 보장하지 않아요.")

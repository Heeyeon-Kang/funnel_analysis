import math
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from statsmodels.stats.proportion import proportion_effectsize
from statsmodels.stats.power import NormalIndPower

st.set_page_config(page_title="디지털 채널 퍼널 & A/B 테스트 대시보드", layout="wide")


@st.cache_data
def load_data():
    users = pd.read_csv("data/user_table.csv")
    home = pd.read_csv("data/home_page_table.csv")
    search = pd.read_csv("data/search_page_table.csv")
    pay = pd.read_csv("data/payment_page_table.csv")
    confirm = pd.read_csv("data/payment_confirmation_table.csv")

    df = users.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["ym"] = df["date"].dt.strftime("%Y-%m")
    df["step1_home"] = df["user_id"].isin(home["user_id"]).astype(int)
    df["step2_search"] = df["user_id"].isin(search["user_id"]).astype(int)
    df["step3_payment"] = df["user_id"].isin(pay["user_id"]).astype(int)
    df["step4_confirm"] = df["user_id"].isin(confirm["user_id"]).astype(int)
    return df


df = load_data()

# ---------------------------------------------------------
# 사이드바 필터
# ---------------------------------------------------------
st.sidebar.header("조회 조건 필터")
devices = st.sidebar.multiselect(
    "기기 (Device)",
    options=sorted(df["device"].unique()),
    default=sorted(df["device"].unique()),
)
months = st.sidebar.multiselect(
    "기간 (월)",
    options=sorted(df["ym"].unique()),
    default=sorted(df["ym"].unique()),
)

filtered = df[df["device"].isin(devices) & df["ym"].isin(months)]

st.title("디지털 채널 퍼널 이탈 분석 & A/B 테스트 설계 대시보드")
st.caption("전체 평균에 가려진 이탈 병목을 세그먼트별로 진단하고, 서비스 개선 실험(A/B 테스트) 규모를 산출합니다.")

if filtered.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다. 사이드바 필터를 확인해 주세요.")
    st.stop()

# ---------------------------------------------------------
# 1. 상단 핵심 KPI 카드
# ---------------------------------------------------------
home_cnt = int(filtered["step1_home"].sum())
search_cnt = int(filtered["step2_search"].sum())
pay_cnt = int(filtered["step3_payment"].sum())
confirm_cnt = int(filtered["step4_confirm"].sum())

h2s = search_cnt / max(home_cnt, 1) * 100
s2p = pay_cnt / max(search_cnt, 1) * 100
p2c = confirm_cnt / max(pay_cnt, 1) * 100
overall = confirm_cnt / max(home_cnt, 1) * 100

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("총 유입 (Home)", f"{home_cnt:,}명")
c2.metric("Home → Search", f"{h2s:.2f}%")
c3.metric("Search → Payment", f"{s2p:.2f}%")
c4.metric("Payment → Confirm", f"{p2c:.2f}%")
c5.metric("최종 전환율 (Overall)", f"{overall:.2f}%", f"{confirm_cnt:,}건 완료")

st.divider()

# ---------------------------------------------------------
# 2. 퍼널 차트 & 월별 기기 추이 (병목 진단)
# ---------------------------------------------------------
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("1) 단계별 전환 퍼널")
    funnel_fig = go.Figure(
        go.Funnel(
            y=["1. Home", "2. Search", "3. Payment", "4. Confirm"],
            x=[home_cnt, search_cnt, pay_cnt, confirm_cnt],
            textinfo="value+percent previous",
        )
    )
    funnel_fig.update_layout(margin=dict(t=20, b=20, l=10, r=10), height=360)
    st.plotly_chart(funnel_fig, use_container_width=True)

with col_right:
    st.subheader("2) 기기별 월간 Home → Search 전환율 추이")
    trend = (
        filtered.groupby(["ym", "device"], as_index=False)
        .agg(home=("step1_home", "sum"), search=("step2_search", "sum"))
    )
    trend["h2s_pct"] = (trend["search"] / trend["home"] * 100).round(2)

    line_fig = px.line(
        trend,
        x="ym",
        y="h2s_pct",
        color="device",
        markers=True,
        labels={"ym": "월", "h2s_pct": "전환율 (%)", "device": "기기"},
    )
    line_fig.update_layout(margin=dict(t=20, b=20, l=10, r=10), height=360, yaxis_range=[0, 100])
    st.plotly_chart(line_fig, use_container_width=True)

st.info(
    "**핵심 진단 요약** \n"
    "① **모바일 3월 1일 급락**: `Home → Search` 전환율이 80% → 20%로 계단식 하락(배포·트래킹 장애 점검 필요).  \n"
    "② **데스크탑 구조적 병목**: 유입은 모바일의 2배이나 `Search → Payment`(10.0%)·`Payment → Confirm`(4.98%) 모두 모바일의 절반 수준(A/B 테스트 개선 대상)."
)

st.divider()

# ---------------------------------------------------------
# 3. 현업 기획팀용 A/B 테스트 표본 크기 & ROI 계산기
# ---------------------------------------------------------
st.subheader("3) 서비스 개선 A/B 테스트 설계 시뮬레이터 (데스크탑 Search → Payment)")

sc1, sc2, sc3, sc4 = st.columns(4)
p0_pct = sc1.number_input("기준 전환율 p0 (%)", min_value=1.0, max_value=90.0, value=10.0, step=0.5)
mde_pct = sc2.slider("목표 개선폭 MDE (%p)", min_value=0.5, max_value=5.0, value=2.0, step=0.5)
daily_traffic = sc3.number_input("일평균 대상 트래픽 (명)", min_value=50, max_value=50000, value=251, step=10)
p2c_pct = sc4.number_input("가드레일: 결제완료율 (%)", min_value=1.0, max_value=50.0, value=4.98, step=0.1)

p0 = p0_pct / 100.0
p1 = (p0_pct + mde_pct) / 100.0
effect_size = proportion_effectsize(p0, p1)
n_per_group = math.ceil(
    NormalIndPower().solve_power(effect_size=effect_size, alpha=0.05, power=0.80, ratio=1.0)
)
total_n = n_per_group * 2
days_needed = math.ceil(total_n / daily_traffic)
rec_weeks = math.ceil(days_needed / 7)  # 요일 효과 통제를 위한 7일 단위 권장 기간

# 4개월(120일) 기준 예상 추가 효과
add_payments_4m = round(daily_traffic * 120 * (mde_pct / 100.0))
add_confirms_4m = round(add_payments_4m * (p2c_pct / 100.0))

r1, r2, r3, r4 = st.columns(4)
r1.metric("그룹당 필요 표본", f"{n_per_group:,}명", f"총 {total_n:,}명 (50:50)")
r2.metric("최소 소요 기간", f"{days_needed}일", f"권장 {rec_weeks}주 ({rec_weeks * 7}일)")
r3.metric("4개월 추가 결제진입", f"+{add_payments_4m:,}건")
r4.metric("4개월 추가 최종구매", f"+{add_confirms_4m:,}건", f"전환율 +{mde_pct/p0_pct*100:.0f}%")

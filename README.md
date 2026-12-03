# funnel_analysis

funnel_analysis/
├── README.md
├── sql/
│   └── funnel_analysis.sql      # Day 1~2: 통합 퍼널 뷰, 정합성 검증, 세그먼트 쿼리
├── notebooks/
│   └── stats_and_ab_test.ipynb  # Day 2~3: Z-test, 로지스틱 회귀, 표본 크기 산출
├── app.py                       # Day 4: Streamlit 대시보드 및 A/B 테스트 계산기
└── images/
    ├── dashboard_funnel.png     # 캡처 1: KPI + 퍼널 + 월별 추이
    └── dashboard_ab_calc.png    # 캡처 2: A/B 테스트 시뮬레이터


> **한 줄 요약:** 5개 테이블(약 9만 명)의 웹/앱 로그를 SQL로 통합해 세그먼트 분석을 통해 이탈을 통계적으로 진단하고, 서비스 기획팀이 바로 실행할 수 있는 이원화 액션(장애 점검 + A/B 테스트)과 Streamlit 대시보드를 구현한 프로젝트입니다.

## 1. 비즈니스 문제 정의
- 전체 유입(90,400명) 대비 최종 결제 전환율이 0.50%로 저조함.
- 단순 전체 평균이 아닌 **어느 단계에서, 어떤 기기/시점의 고객이 이탈하는지** 특정하고, 데이터 기반의 개선 우선순위와 검증 계획(A/B 테스트)을 수립하는 것이 목표.

## 2. 데이터 및 분석 파이프라인
- **데이터:** Kaggle Funnel Analysis (5개 테이블: `user_table`, `home`, `search`, `payment`, `confirmation` / 90,400명)
- **사용 기술:** SQL(MySQL), Python(`pandas`, `statsmodels`, `numpy`), Streamlit
- **분석 흐름:**
  1. **SQL 데이터 마트 구축:** 5개 테이블 `LEFT JOIN`, 중복 및 단계 역전 정합성 검증(`0건` 확인), 기기×월별 전환율 분해
  2. **통계적 병목 진단:** Two-proportion Z-test 및 95% 신뢰구간 산출, 로지스틱 회귀로 교란변수(`sex`) 통제
  3. **A/B 테스트 설계:** Cohen's $h$ 기반 검정력 분석($\alpha=0.05$, $1-\beta=0.80$)으로 목표전환율 시나리오별 표본 크기, 실험 기간, 기대 효과 산출
  4. **현업용 대시보드:** 비전공자 기획 담당자용 Streamlit 모니터링 및 표본 크기 계산기 구현

## 3. 핵심 발견 (Key Findings)
1. **모바일 3월 1일 계단식 급락:**
   - 전체 기간 `Home → Search` 전환율은 Mobile·Desktop 모두 50.00%로 동일하나, 월/일별 분해 결과 **모바일만 3월 1일 기점으로 80% → 20%로 수직 하락**.
   - 로지스틱 회귀(`device × period`, `sex × period`, `device × sex`) 결과, 성별을 통제한 상태에서도 오직 **`device × period`만 결정적 효과 크기(오즈비)**를 보임.
2. **데스크탑의 구조적 하단 병목:**
   - 데스크탑은 전체 유입의 66.6%(60,200명)를 차지하지만, `Search → Payment`(10.00% vs 모바일 20.00%, 95% CI `[-10.72%p, -9.28%p]`, $p<0.001$)와 `Payment → Confirm`(4.98% vs 10.00%, $p<0.001$) 모두 모바일의 절반 수준.

## 4. 현업 제안 액션 (이원화 전략)
- **[즉시 조치] 모바일 3월 1일 급락:** 계단식 하락이므로 A/B 테스트가 아닌 **개발팀에 3월 1일 배포 이력, 검색 진입 UI, 트래킹 오류 점검 요청**.
- **[실험 검증] 데스크탑 `Search → Payment` UX 개선 A/B 테스트:**
  - **대상:** 데스크탑 Search 방문자 (일평균 약 251명, `user_id` 기준 50:50 무작위 배정)
  - **핵심 지표:** `Search → Payment` 전환율 (기준 10.00%) / **가드레일 지표:** `Payment → Confirm` 전환율 (4.98% 유지)
  - **권장 설계 (목표전환율 +2.0%p 기준):** 그룹당 약 3,840명(총 7,680명), 요일 효과 통제 반영 **5주(35일)** 실험 진행 시 4개월 기준 추가 결제 진입 +602건, 최종 구매 +30건(+20%) 기대.

## 5. 현업용 Streamlit 대시보드
![퍼널 및 월별 추이](images/dashboard_funnel.png)
![A/B 테스트 시뮬레이터](images/dashboard_ab_calc.png)

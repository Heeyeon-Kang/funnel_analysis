## 퍼널분석을 위한 통합 view 생성

CREATE OR REPLACE VIEW total_table AS
SELECT
	u.user_id,
    DATE_FORMAT(u.date, '%Y-%m-%d') AS date,
    u.device,
    u.sex,
    CASE WHEN h.user_id IS NOT NULL THEN 1 ELSE 0 END AS step1_home,
    CASE WHEN s.user_id IS NOT NULL THEN 1 ELSE 0 END AS step2_search,
    CASE WHEN p.user_id IS NOT NULL THEN 1 ELSE 0 END AS step3_payment,
    CASE WHEN c.user_id IS NOT NULL THEN 1 ELSE 0 END AS step4_confirm
FROM user u
LEFT JOIN home_page h ON h.user_id = u.user_id
LEFT JOIN search_page s ON s.user_id = u.user_id
LEFT JOIN payment_page p ON p.user_id = u.user_id
LEFT JOIN payment_confirmation c ON c.user_id = u.user_id;


## 정합성 확인

SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT user_id) AS unique_users,
    SUM(CASE WHEN step2_search = 1 AND step1_home = 0 THEN 1 ELSE 0 END) AS step2_error,
    SUM(CASE WHEN step3_payment = 1 AND step2_search = 0 THEN 1 ELSE 0 END) AS step3_error,
    SUM(CASE WHEN step4_confirm = 1 AND step3_payment = 0 THEN 1 ELSE 0 END) AS step4_error
FROM total_table;


## 단계별 퍼널 및 직전 단계 대비 전환율 산출

SELECT
	SUM(step1_home) AS home_count,
    SUM(step2_search) AS search_count,
    SUM(step3_payment) AS payment_count,
    SUM(step4_confirm) AS confirm_count,
    ROUND(SUM(step2_search) * 100 / SUM(step1_home), 2) AS 'home_to_search(%)',
    ROUND(SUM(step3_payment) * 100 / SUM(step2_search), 2) AS 'search_to_payment(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step3_payment), 2) AS 'payment_to_confirm(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step1_home), 2) AS 'home_to_confirm(%)'
FROM total_table;


## 세그먼트 분해: 전체 평균에 가려져있는 병목을 찾기 위함

# 1. Device를 기준으로 분해
# 결과: 두 device에서 home->search 전환율은 동일하지만, 
#      search->payment, payment->confirm의 전환율이 데스크탑에서 약 10.0%, 5.0% 낮음.
SELECT
	device,
    SUM(step1_home) AS home_count,
    SUM(step2_search) AS search_count,
    SUM(step3_payment) AS payment_count,
    SUM(step4_confirm) AS confirm_count,
    ROUND(SUM(step2_search) * 100 / SUM(step1_home), 2) AS 'home_to_search(%)',
    ROUND(SUM(step3_payment) * 100 / SUM(step2_search), 2) AS 'search_to_payment(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step3_payment), 2) AS 'payment_to_confirm(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step1_home), 2) AS 'home_to_confirm(%)'
FROM total_table
GROUP BY device;

# 2. 월별 분해
# 결과: 1, 2월보다 3, 4월에서 home->search, search->payment 전환율이 눈에 띄게 낮음. 또한 home->confirm 전환율도 낮음.
SELECT
	MONTH(date),
    SUM(step1_home) AS home_count,
    SUM(step2_search) AS search_count,
    SUM(step3_payment) AS payment_count,
    SUM(step4_confirm) AS confirm_count,
    ROUND(SUM(step2_search) * 100 / SUM(step1_home), 2) AS 'home_to_search(%)',
    ROUND(SUM(step3_payment) * 100 / SUM(step2_search), 2) AS 'search_to_payment(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step3_payment), 2) AS 'payment_to_confirm(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step1_home), 2) AS 'home_to_confirm(%)'
FROM total_table
GROUP BY MONTH(date)
ORDER BY MONTH(date);

# 3. Device * 월별 분해
# 결과1: Mobile에서 3, 4월에 유독 홈페이지에서 search로 넘어가는 전환율이 급락한 것으로 나타남.
# 결과2: Desktop이 mobile보다 전체적으로 home에서 confirm까지의 전환율이 낮음.
SELECT
	device,
    MONTH(date),
	SUM(step1_home) AS home_count,
    SUM(step2_search) AS search_count,
    SUM(step3_payment) AS payment_count,
    SUM(step4_confirm) AS confirm_count,
    ROUND(SUM(step2_search) * 100 / SUM(step1_home), 2) AS 'home_to_search(%)',
    ROUND(SUM(step3_payment) * 100 / SUM(step2_search), 2) AS 'search_to_payment(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step3_payment), 2) AS 'payment_to_confirm(%)',
    ROUND(SUM(step4_confirm) * 100 / SUM(step1_home), 2) AS 'home_to_confirm(%)'
FROM total_table
GROUP BY device, MONTH(date)
ORDER BY device, MONTH(date);

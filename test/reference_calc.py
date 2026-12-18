"""2027 연차수당·퇴직금 계산기 독립 참조 구현 (JS 교차검증용).

근거 (2026-12-18 확인):
- 퇴직금: 근로자퇴직급여 보장법 제8조 — 1일 평균임금 × 30일 × 재직일수 ÷ 365 (시행령 제5조)
  지급 요건: 계속근로 1년 이상, 1주 소정근로 15시간 이상 (같은 법 제4조)
- 평균임금: 근로기준법 제2조 제1항 제6호 — 퇴직일 이전 3개월 임금총액 ÷ 그 기간 총일수
  평균임금 < 통상임금이면 통상임금을 평균임금으로 본다 (제2조 제2항)
- 3개월 임금총액: 매월 지급 임금 + 연간 상여금 × 3/12 + 연간 연차수당 × 3/12 (시행령 제2조)
- 퇴사일 = 마지막 근무일 + 1일, 재직일수 = 퇴사일 − 입사일
- 통상임금 1일분 = 월 통상임금 ÷ 월 통상임금 산정시간(주 40시간 = 209) × 1일 소정근로시간(8)
- 연차수당 = 미사용 일수 × 1일 통상임금
- 연차 발생일수: 1년 미만 최대 11일, 1년 15일, 3년 이상 15 + floor((n-1)/2), 최대 25일 (근로기준법 제60조)
- 2027 최저임금: 시급 10,700원, 월 환산 2,236,300원 (고용노동부 고시 제2026-60호)
"""
from datetime import date, timedelta
import calendar

MIN_WAGE_2027 = 10700
MIN_WAGE_MONTH = 2236300


def add_months_clamped(d: date, months: int) -> date:
    m = d.month - 1 + months
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return date(y, m, day)


def annual_leave_days(tenure_days: int):
    if tenure_days < 365:
        return None
    n = tenure_days // 365
    if n < 3:
        return 15
    return min(25, 15 + (n - 1) // 2)


def compute(hire: date, last: date, pay: int, lv: int, m3: int,
            bonus: int = 0, lpay: int = 0, wh: int = 40, dh: int = 8, mh: int = 209) -> dict:
    retire = last + timedelta(days=1)
    tenure = (retire - hire).days
    eligible = tenure >= 365 and wh >= 15

    start3 = add_months_clamped(retire, -3)
    days3 = (retire - start3).days
    bonus_add = bonus * 3 / 12
    lpay_add = lpay * 3 / 12
    total_pay = m3 + bonus_add + lpay_add

    avg_daily = total_pay / days3
    ord_hourly = pay / mh
    ord_daily = ord_hourly * dh
    apply_daily = max(avg_daily, ord_daily)
    apply_is_ord = ord_daily >= avg_daily

    severance = apply_daily * 30 * tenure / 365 if eligible else 0.0
    leave_pay = lv * ord_daily if wh >= 15 else 0.0

    return {
        "tenure": tenure,
        "eligible": eligible,
        "days3": days3,
        "start3": start3.isoformat(),
        "end3": (retire - timedelta(days=1)).isoformat(),
        "retire": retire.isoformat(),
        "bonusAdd": round(bonus_add, 6),
        "lpayAdd": round(lpay_add, 6),
        "totalPay": round(total_pay, 6),
        "avgDaily": round(avg_daily, 6),
        "ordHourly": round(ord_hourly, 6),
        "ordDaily": round(ord_daily, 6),
        "applyDaily": round(apply_daily, 6),
        "applyIsOrd": apply_is_ord,
        "severance": round(severance, 6),
        "leavePay": round(leave_pay, 6),
        "annualDays": annual_leave_days(tenure),
    }


CASES = [
    # 기본값: 2023-01-01 ~ 2026-12-31, 월 300만, 미사용 5일
    dict(name="기본값 3년치 · 월 300만 · 연차 5일",
         hire=date(2023, 1, 1), last=date(2026, 12, 31), pay=3_000_000, lv=5, m3=9_000_000),
    # 2년 · 통상임금이 더 큼 (3개월 임금이 낮음)
    dict(name="2년 · 3개월 임금 600만 (통상임금 적용)",
         hire=date(2024, 6, 1), last=date(2026, 5, 31), pay=3_500_000, lv=10, m3=6_000_000),
    # 1년 미만 → 퇴직금 0
    dict(name="1년 미만(364일) — 퇴직금 없음",
         hire=date(2026, 1, 1), last=date(2026, 12, 30), pay=3_000_000, lv=5, m3=9_000_000),
    # 정확히 1년 (365일)
    dict(name="정확히 1년(365일)",
         hire=date(2026, 1, 1), last=date(2026, 12, 31), pay=2_800_000, lv=15, m3=8_400_000),
    # 주 15시간 미만
    dict(name="주 15시간 미만(주 12시간)",
         hire=date(2024, 1, 1), last=date(2026, 12, 31), pay=1_200_000, lv=5, m3=3_600_000, wh=12),
    # 평균임금이 큼 (3개월 임금이 높음)
    dict(name="평균임금이 더 큰 경우",
         hire=date(2022, 3, 2), last=date(2026, 12, 31), pay=3_000_000, lv=3, m3=18_000_000),
    # 상여금·연차수당 가산
    dict(name="상여금 600만 · 연차수당 300만 가산",
         hire=date(2020, 1, 1), last=date(2026, 12, 31), pay=4_000_000, lv=8, m3=12_000_000,
         bonus=6_000_000, lpay=3_000_000),
    # 21년 이상 → 연차 25일 한도
    dict(name="근속 22년 · 연차 25일 한도",
         hire=date(2005, 1, 1), last=date(2026, 12, 31), pay=6_000_000, lv=20, m3=18_000_000),
    # 3년차 16일
    dict(name="3년차 연차 16일",
         hire=date(2023, 12, 1), last=date(2026, 11, 30), pay=3_200_000, lv=4, m3=9_600_000),
    # 월말 clamp: 퇴사일 2027-12-31 → 3개월 전 2027-09-30
    dict(name="월말 clamp — 5/31 퇴사",
         hire=date(2024, 1, 1), last=date(2027, 5, 30), pay=3_000_000, lv=5, m3=9_000_000),
    # 31일 퇴사 → 3개월 전 월말
    dict(name="월말 clamp — 8/31 퇴사",
         hire=date(2024, 1, 1), last=date(2027, 8, 30), pay=3_000_000, lv=5, m3=9_000_000),
    # 시급 최저임금 미달 (월 200만 → 시급 9,569원)
    dict(name="2027 최저임금 미달 (월 200만)",
         hire=date(2025, 1, 1), last=date(2026, 12, 31), pay=2_000_000, lv=5, m3=6_000_000),
    # 소정근로시간 다름 (하루 7시간, 주 35시간, 190시간)
    dict(name="단시간 — 1일 7시간·주 35시간·월 190시간",
         hire=date(2023, 5, 1), last=date(2026, 12, 31), pay=2_400_000, lv=6, m3=7_200_000,
         wh=35, dh=7, mh=190),
    # 미사용 연차 0일
    dict(name="미사용 연차 0일",
         hire=date(2023, 1, 1), last=date(2026, 12, 31), pay=3_000_000, lv=0, m3=9_000_000),
    # 입사·퇴사 같은 날 (재직 1일)
    dict(name="입사·마지막 근무일 동일(재직 1일)",
         hire=date(2026, 12, 31), last=date(2026, 12, 31), pay=3_000_000, lv=1, m3=9_000_000),
    # 5년차 17일
    dict(name="5년차 연차 17일",
         hire=date(2021, 6, 1), last=date(2026, 5, 31), pay=4_500_000, lv=12, m3=13_500_000),
]

if __name__ == "__main__":
    import json
    out = []
    for c in CASES:
        r = compute(**{k: v for k, v in c.items() if k != "name"})
        out.append({"name": c["name"], "result": r})
    print(json.dumps(out, ensure_ascii=False, indent=1))

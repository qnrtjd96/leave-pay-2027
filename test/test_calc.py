"""정적 테스트 — 2027 연차수당·퇴직금 계산기 참조 구현."""
from datetime import date
import sys
from reference_calc import compute, annual_leave_days, add_months_clamped

passed = 0
failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        print(f"FAIL: {name} {detail}")


# 1) 기본값
r = compute(date(2023, 1, 1), date(2026, 12, 31), 3_000_000, 5, 9_000_000)
check("기본 재직일수 1461", r["tenure"] == 1461, r["tenure"])
check("기본 3개월 92일(2026-10-01~12-31)", r["days3"] == 92 and r["start3"] == "2026-10-01" and r["end3"] == "2026-12-31", r)
check("기본 1일 평균임금 97,826.09", abs(r["avgDaily"] - 97826.086956) < 0.01, r["avgDaily"])
check("기본 1일 통상임금 114,832.54", abs(r["ordDaily"] - 114832.535885) < 0.01, r["ordDaily"])
check("기본 통상임금 적용", r["applyIsOrd"] is True)
check("기본 퇴직금 13,789,343", abs(r["severance"] - 13789342.63) < 1.0, r["severance"])
check("기본 연차수당 574,163", abs(r["leavePay"] - 574162.68) < 1.0, r["leavePay"])
check("기본 발생 연차 16일(4년차)", r["annualDays"] == 16, r["annualDays"])

# 2) 고용노동부 퇴직금 계산 예제 재현 (moel.go.kr)
r = compute(date(2014, 10, 2), date(2017, 9, 15), 2_360_000, 0, 7_080_000,
            bonus=4_000_000, lpay=300_000)
check("노동부 예제 재직 1080일", r["tenure"] == 1080, r["tenure"])
check("노동부 예제 3개월 92일", r["days3"] == 92, r["days3"])
check("노동부 예제 1일 평균임금 88,641.30", abs(r["avgDaily"] - 88641.304348) < 0.01, r["avgDaily"])
check("노동부 예제 3개월 임금총액 8,155,000", abs(r["totalPay"] - 8_155_000) < 0.01, r["totalPay"])

# 3) 경계: 1년 미만 → 퇴직금 0
r = compute(date(2026, 1, 1), date(2026, 12, 30), 3_000_000, 5, 9_000_000)
check("364일 미만 판정", r["tenure"] == 364 and r["eligible"] is False, r["tenure"])
check("1년 미만 퇴직금 0", r["severance"] == 0)
check("1년 미만 연차 발생 None", r["annualDays"] is None)

# 4) 정확히 1년
r = compute(date(2026, 1, 1), date(2026, 12, 31), 2_800_000, 15, 8_400_000)
check("정확히 1년 = 365일 적격", r["tenure"] == 365 and r["eligible"] is True, r["tenure"])
check("1년차 연차 15일", r["annualDays"] == 15, r["annualDays"])
check("1년 퇴직금 = 1일 통상임금×30", abs(r["severance"] - r["ordDaily"] * 30) < 0.01, r["severance"])

# 5) 주 15시간 미만 → 퇴직금·연차 0
r = compute(date(2024, 1, 1), date(2026, 12, 31), 1_200_000, 5, 3_600_000, wh=12)
check("주 15시간 미만 적격 아님", r["eligible"] is False)
check("주 15시간 미만 퇴직금 0", r["severance"] == 0)
check("주 15시간 미만 연차수당 0", r["leavePay"] == 0)

# 6) 평균임금이 통상임금보다 클 때
r = compute(date(2022, 3, 2), date(2026, 12, 31), 3_000_000, 3, 18_000_000)
check("평균임금 적용", r["applyIsOrd"] is False and r["avgDaily"] > r["ordDaily"])

# 7) 상여금·연차수당 3/12 가산
r = compute(date(2020, 1, 1), date(2026, 12, 31), 4_000_000, 8, 12_000_000,
            bonus=6_000_000, lpay=3_000_000)
check("상여금 3/12 = 1,500,000", abs(r["bonusAdd"] - 1_500_000) < 0.01, r["bonusAdd"])
check("연차수당 3/12 = 750,000", abs(r["lpayAdd"] - 750_000) < 0.01, r["lpayAdd"])
check("총액 = m3 + 2,250,000", abs(r["totalPay"] - 14_250_000) < 0.01, r["totalPay"])

# 8) 연차 발생일수 표
expect = {364: None, 365: 15, 730: 15, 1095: 16, 1460: 16, 1825: 17, 3285: 19,
          4015: 20, 5475: 22, 7300: 24, 7665: 25, 10950: 25}
for d, exp in expect.items():
    check(f"연차 {d}일 → {exp}", annual_leave_days(d) == exp, annual_leave_days(d))

# 9) add_months_clamped
check("clamp 5/31 -3m", add_months_clamped(date(2027, 5, 31), -3) == date(2027, 2, 28))
check("clamp 2027-01-01 -3m", add_months_clamped(date(2027, 1, 1), -3) == date(2026, 10, 1))
check("clamp 2024-05-31 -3m (윤년)", add_months_clamped(date(2024, 5, 31), -3) == date(2024, 2, 29))

print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)

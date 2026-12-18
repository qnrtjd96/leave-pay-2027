"""JS ↔ 파이썬 참조 구현 교차검증 (Playwright Chromium headless, file:// 로드)."""
import json
import pathlib
import sys
from datetime import date

from playwright.sync_api import sync_playwright

from reference_calc import CASES, compute

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "index.html").resolve().as_uri()

KEYS = ["tenure", "days3", "bonusAdd", "lpayAdd", "totalPay", "avgDaily", "ordDaily",
        "applyDaily", "severance", "leavePay"]
TOL = 0.02


def main():
    failures = 0
    checked = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        for c in CASES:
            hire = c["hire"].isoformat()
            last = c["last"].isoformat()
            q = (f"?hire={hire}&last={last}&pay={c['pay']}&lv={c['lv']}&m3={c['m3']}"
                 f"&bonus={c.get('bonus', 0)}&lpay={c.get('lpay', 0)}"
                 f"&wh={c.get('wh', 40)}&dh={c.get('dh', 8)}&mh={c.get('mh', 209)}")
            page.goto(URL + q)
            page.wait_for_load_state("load")
            js = json.loads(page.evaluate("JSON.stringify(window.__compute())"))
            ref = compute(**{k: v for k, v in c.items() if k != "name"})
            bad = []
            for k in KEYS:
                if abs(js[k] - ref[k]) > TOL:
                    bad.append(f"{k}: js={js[k]} ref={ref[k]}")
            for k in ("eligible", "applyIsOrd"):
                if bool(js[k]) != bool(ref[k]):
                    bad.append(f"{k}: js={js[k]} ref={ref[k]}")
            if js["retire"] != ref["retire"] or js["start3"] != ref["start3"] or js["end3"] != ref["end3"]:
                bad.append(f"dates: js={js.get('retire')},{js.get('start3')},{js.get('end3')} ref={ref['retire']},{ref['start3']},{ref['end3']}")
            if js["annualDays"] != ref["annualDays"]:
                bad.append(f"annualDays: js={js['annualDays']} ref={ref['annualDays']}")
            checked += 1
            if bad:
                failures += 1
                print("FAIL:", c["name"])
                for b in bad:
                    print("   ", b)
            else:
                print("OK  :", c["name"])

        # 기본값 화면 렌더 확인 (지연 렌더 텍스트)
        page.goto(URL)
        page.wait_for_load_state("load")
        texts = page.evaluate("""() => ({
          seBig: document.getElementById('seBig').textContent,
          seUnit: document.getElementById('seUnit').textContent,
          lvBig: document.getElementById('lvBig').textContent,
          lvUnit: document.getElementById('lvUnit').textContent,
          avgDaily: document.getElementById('avgDaily').textContent,
          ordDaily: document.getElementById('ordDaily').textContent,
          applyNote: document.getElementById('applyNote').textContent,
          tenureTxt: document.getElementById('tenureTxt').textContent,
          retireTxt: document.getElementById('retireTxt').textContent,
          sumTotal: document.getElementById('sumTotal').textContent,
          myHourly: document.getElementById('myHourly').textContent,
          lvHint: document.getElementById('lvHint').textContent,
          eligBadge: document.getElementById('eligBadge').textContent,
          title: document.title
        })""")
        print(json.dumps(texts, ensure_ascii=False, indent=1))
        expect = {
            "seBig": "1,379", "seUnit": "만원", "lvBig": "574,163", "lvUnit": "원",
            "avgDaily": "97,826원", "ordDaily": "114,833원", "applyNote": "통상임금이 더 큼",
            "tenureTxt": "1,461일", "retireTxt": "2027-01-01", "myHourly": "14,354원",
            "lvHint": "근속 4년차 · 발생 16일", "eligBadge": "1년 이상 · 지급 대상",
        }
        for k, v in expect.items():
            if texts[k] != v:
                failures += 1
                print(f"FAIL render {k}: {texts[k]!r} != {v!r}")
        # 가로 넘침 검사 (375px 폭)
        page.set_viewport_size({"width": 375, "height": 812})
        overflow = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("overflow@375:", overflow)
        if overflow > 0:
            failures += 1
            print("FAIL: horizontal overflow", overflow)
        if errors:
            failures += 1
            print("JS errors:", errors)
        browser.close()

    print(f"{checked} cases checked, failures={failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

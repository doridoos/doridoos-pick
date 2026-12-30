#!/usr/bin/env python3
"""로컬 HTTP 서버를 띄우고 Playwright(390px, iPhone급)로 실제 렌더링을 캡처·검증.

사용법: python3 scripts/screenshot.py [출력폴더=../../downloads]
  - pick-hub-preview.png : 390px 화면 3장(홈 / #01 펼침 / #02 펼침)을 나란히 붙인 미리보기
  - pick-hub-shots/*.png : 개별 스크린샷 (다크 모드 포함)
"""
import functools
import http.server
import os
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

# 이 작업 환경에는 Playwright 기본 브라우저 대신 공용 headless-shell이 있어 그걸 쓴다.
_CHS = Path("/workspace/tmp/agenttalk-tools/chrome/chrome-headless-shell-linux64/chrome-headless-shell")
_DEBS = Path("/workspace/tmp/agenttalk-tools/debs/root/usr/lib/x86_64-linux-gnu")
LAUNCH = {}
if _CHS.exists():
    LAUNCH = {"executable_path": str(_CHS), "args": ["--no-sandbox"]}
    if _DEBS.exists():
        os.environ["LD_LIBRARY_PATH"] = f"{_DEBS}:{os.environ.get('LD_LIBRARY_PATH', '')}"

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (ROOT.parent.parent / "downloads").resolve()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # noqa: D401
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve():
    handler = functools.partial(QuietHandler, directory=str(ROOT))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main():
    httpd, port = serve()
    base = f"http://127.0.0.1:{port}/"
    shots = OUT / "pick-hub-shots"
    shots.mkdir(parents=True, exist_ok=True)
    errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch(**LAUNCH)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR",
                                  color_scheme="light")
        page = ctx.new_page()
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(str(e)))

        # 1) 홈
        page.goto(base, wait_until="networkidle")
        page.wait_for_selector(".card")
        cards = page.locator(".card").count()
        assert cards == 3, f"카드 3개 기대, 실제 {cards}"
        page.screenshot(path=str(shots / "01-home-light.png"))
        page.screenshot(path=str(shots / "01-home-light-full.png"), full_page=True)

        # 2) #01 딥링크 → 자동 펼침
        page.goto(base + "#01", wait_until="networkidle")
        page.wait_for_selector("#item-01.open")
        assert page.locator("#panel-01 a.go").count() == 4, "01호 바로가기 4개 기대"
        hrefs = page.eval_on_selector_all("#panel-01 a.go", "els => els.map(a => a.href)")
        assert "https://naver.me/GtYfZkYS" in hrefs and len(set(hrefs)) == 4, hrefs
        page.wait_for_timeout(450)
        page.screenshot(path=str(shots / "02-item01-open.png"))
        page.screenshot(path=str(shots / "02-item01-open-full.png"), full_page=True)

        # 3) 아코디언: 02를 누르면 01은 닫히고 02가 열림 + 해시 갱신
        page.locator('#item-02 [data-toggle]').click()
        page.wait_for_selector("#item-02.open")
        assert page.locator("#item-01.open").count() == 0, "01이 닫혀야 함"
        assert page.evaluate("location.hash") == "#02", page.evaluate("location.hash")
        assert page.locator("#panel-02 a.go").count() == 4, "02호 바로가기 4개 기대"
        hrefs2 = page.eval_on_selector_all("#panel-02 a.go", "els => els.map(a => a.href)")
        assert "https://naver.me/5hoqcM87" in hrefs2 and len(set(hrefs2)) == 4, hrefs2
        page.wait_for_timeout(450)
        page.screenshot(path=str(shots / "03b-item02-click.png"))
        page.screenshot(path=str(shots / "03b-item02-click-full.png"), full_page=True)

        # 4) #02로 새로 진입 (딥링크)
        page2 = ctx.new_page()
        page2.goto(base + "#02", wait_until="networkidle")
        page2.wait_for_selector("#item-02.open")
        # 딥링크 카드가 뷰포트 맨 위 부근에 오도록 스크롤됐는지
        top = page2.evaluate("document.getElementById('item-02').getBoundingClientRect().top")
        assert 0 <= top < 260, f"딥링크 스크롤 위치 이상: top={top}"
        assert page2.locator("#panel-02 .disclosure").inner_text().find("여행 커넥트") >= 0
        page2.wait_for_timeout(450)
        page2.screenshot(path=str(shots / "03-item02-open.png"))
        page2.screenshot(path=str(shots / "03-item02-open-full.png"), full_page=True)
        page2.close()

        # 5) 검색: 세제 → 01만
        page3 = ctx.new_page()
        page3.goto(base, wait_until="networkidle")
        page3.fill("#q", "세제")
        page3.wait_for_timeout(150)
        assert page3.locator(".card").count() == 1, "세제 검색 1개 기대"
        assert page3.locator("#item-01").count() == 1
        page3.screenshot(path=str(shots / "04-search.png"))
        # 오사카 → 02만
        page3.fill("#q", "오사카")
        page3.wait_for_timeout(150)
        assert page3.locator("#item-02").count() == 1 and page3.locator(".card").count() == 1
        # 번호 01
        page3.fill("#q", "01")
        page3.wait_for_timeout(150)
        assert page3.locator("#item-01").count() == 1
        # 없는 검색 → 빈 상태
        page3.fill("#q", "없는키워드zzz")
        page3.wait_for_timeout(150)
        assert page3.locator("#empty").is_visible()
        page3.locator("#resetBtn").click()
        page3.wait_for_timeout(150)
        assert page3.locator(".card").count() == 3
        # 6) 칩 필터: 여행·호텔 → 02만, 건강·가전 → 03만
        page3.locator('.chip[data-cat="travel"]').click()
        page3.wait_for_timeout(150)
        assert page3.locator(".card").count() == 1 and page3.locator("#item-02").count() == 1
        page3.locator('.chip[data-cat="health"]').click()
        page3.wait_for_timeout(150)
        assert page3.locator(".card").count() == 1 and page3.locator("#item-03").count() == 1
        page3.locator("#item-03 .card-head").click()
        page3.wait_for_timeout(200)
        assert page3.locator("#toast.show").count() == 1, "준비 중 토스트 기대"
        page3.locator('.chip[data-cat="all"]').click()
        page3.close()

        # 7) 다크 모드
        ctx_dark = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                       is_mobile=True, has_touch=True, locale="ko-KR",
                                       color_scheme="dark")
        pd = ctx_dark.new_page()
        pd.goto(base + "#01", wait_until="networkidle")
        pd.wait_for_selector("#item-01.open")
        pd.wait_for_timeout(450)
        pd.screenshot(path=str(shots / "05-item01-dark.png"))
        # 테마 토글 → 라이트
        pd.locator("#themeBtn").click()
        pd.wait_for_timeout(150)
        assert pd.evaluate("document.documentElement.getAttribute('data-theme')") == "light"
        ctx_dark.close()

        # 8) PC 폭 (중앙 정렬 확인)
        ctx_pc = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pp = ctx_pc.new_page()
        pp.goto(base + "#02", wait_until="networkidle")
        pp.wait_for_selector("#item-02.open")
        pp.wait_for_timeout(450)
        pp.screenshot(path=str(shots / "06-pc-1280.png"))
        ctx_pc.close()

        # 9) 모바일 320px(작은 폰) 가로 넘침 없는지
        ctx_sm = browser.new_context(viewport={"width": 320, "height": 700}, is_mobile=True, locale="ko-KR")
        ps = ctx_sm.new_page()
        ps.goto(base + "#01", wait_until="networkidle")
        ps.wait_for_selector("#item-01.open")
        ps.wait_for_timeout(300)
        overflow = ps.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
        assert overflow <= 0, f"320px 가로 넘침 {overflow}px"
        ctx_sm.close()

        browser.close()

    httpd.shutdown()
    if errors:
        print("콘솔 오류:", errors)
        return 1

    # 미리보기 3단 콜라주
    try:
        from PIL import Image, ImageDraw, ImageFont
        names = ["01-home-light.png", "02-item01-open.png", "03-item02-open.png"]
        ims = [Image.open(shots / n).convert("RGB") for n in names]
        gap, pad, top = 28, 32, 70
        w = sum(i.width for i in ims) + gap * (len(ims) - 1) + pad * 2
        h = max(i.height for i in ims) + pad * 2 + top
        canvas = Image.new("RGB", (w, h), (232, 237, 244))
        d = ImageDraw.Draw(canvas)
        font_path = ROOT.parent / "yt-doridoos" / "Pretendard-Bold.otf"
        font = ImageFont.truetype(str(font_path), 30) if font_path.exists() else ImageFont.load_default()
        d.text((pad, 24), "pick.doridoos.store — 390px 모바일 미리보기", font=font, fill=(15, 23, 42))
        x = pad
        for im in ims:
            canvas.paste(im, (x, pad + top))
            d.rectangle([x - 1, pad + top - 1, x + im.width, pad + top + im.height], outline=(200, 208, 220), width=2)
            x += im.width + gap
        canvas.save(OUT / "pick-hub-preview.png", optimize=True)
        print("✓ 미리보기 저장:", OUT / "pick-hub-preview.png")
    except Exception as e:  # noqa: BLE001
        print("(콜라주 생략:", e, ")")

    print("✓ E2E 통과 — 카드 3, 딥링크 #01/#02, 아코디언, 검색, 필터, 다크모드, 320px 넘침 없음")
    return 0


if __name__ == "__main__":
    sys.exit(main())

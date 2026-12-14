#!/usr/bin/env python3
"""index.html 을 Capacitor 의 webDir(www)로 복사합니다.

서버(https://ojs3512.pythonanywhere.com)가 살아 있을 때는 capacitor.config.json 의
server.url 이 그대로 로드되므로 www 는 '앱 안에 들어가는 대체 화면'입니다.
그래도 API 주소를 알 수 있게 __BOOKDRUG_API_BASE__ 를 심어 둡니다.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
WWW = ROOT / "www"
API_BASE = "https://ojs3512.pythonanywhere.com"


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"index.html 이 없습니다: {SRC}")
    WWW.mkdir(parents=True, exist_ok=True)
    html = SRC.read_text(encoding="utf-8")

    inject = f'  <script>window.__BOOKDRUG_API_BASE__ = "{API_BASE}";</script>\n'
    if "__BOOKDRUG_API_BASE__" not in html:
        if "<head>" not in html:
            raise SystemExit("index.html 에 <head> 가 없습니다")
        html = html.replace("<head>\n", "<head>\n" + inject, 1)

    (WWW / "index.html").write_text(html, encoding="utf-8")
    print("www/index.html 작성 완료:", len(html), "bytes")


if __name__ == "__main__":
    main()

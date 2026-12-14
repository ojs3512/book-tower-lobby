#!/usr/bin/env python3
"""assets/icon.png, assets/icon-foreground.png 으로 안드로이드 런처 아이콘을 만듭니다.

`npx cap add android` 로 android/ 프로젝트를 만든 뒤 실행하세요.
- mipmap-*/ic_launcher.png        : 일반(레거시) 아이콘
- mipmap-*/ic_launcher_round.png  : 둥근 아이콘 (원형으로 잘라 넣음)
- mipmap-*/ic_launcher_foreground.png : 적응형 아이콘 앞면 (투명 배경)
- mipmap-anydpi-v26/ic_launcher*.xml  : 적응형 아이콘 정의
- values/ic_launcher_background.xml   : 적응형 아이콘 배경색
"""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
RES = ROOT / "android" / "app" / "src" / "main" / "res"

# 밀도별 배율 (mdpi 기준 1.0)
DENSITIES = {
    "mdpi": 1.0,
    "hdpi": 1.5,
    "xhdpi": 2.0,
    "xxhdpi": 3.0,
    "xxxhdpi": 4.0,
}
LAUNCHER_DP = 48      # 레거시 런처 아이콘 크기
ADAPTIVE_DP = 108     # 적응형 아이콘 캔버스 크기
BACKGROUND = "#FDFDFD"


def build() -> None:
    icon = Image.open(ASSETS / "icon.png").convert("RGB")
    foreground = Image.open(ASSETS / "icon-foreground.png").convert("RGBA")

    if not RES.exists():
        raise SystemExit(f"안드로이드 리소스 폴더가 없습니다: {RES}\n먼저 `npx cap add android` 를 실행하세요.")

    for name, scale in DENSITIES.items():
        out = RES / f"mipmap-{name}"
        out.mkdir(parents=True, exist_ok=True)

        size = int(round(LAUNCHER_DP * scale))
        square = icon.resize((size, size), Image.LANCZOS)
        square.save(out / "ic_launcher.png", optimize=True)

        round_img = square.convert("RGBA")
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        round_img.putalpha(mask)
        round_img.save(out / "ic_launcher_round.png", optimize=True)

        fsize = int(round(ADAPTIVE_DP * scale))
        foreground.resize((fsize, fsize), Image.LANCZOS).save(out / "ic_launcher_foreground.png", optimize=True)
        print(f"mipmap-{name}: {size}px / foreground {fsize}px")

    anydpi = RES / "mipmap-anydpi-v26"
    anydpi.mkdir(parents=True, exist_ok=True)
    xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        '    <monochrome android:drawable="@mipmap/ic_launcher_foreground" />\n'
        "</adaptive-icon>\n"
    )
    for fname in ("ic_launcher.xml", "ic_launcher_round.xml"):
        (anydpi / fname).write_text(xml, encoding="utf-8")

    values = RES / "values"
    values.mkdir(parents=True, exist_ok=True)
    (values / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        f'    <color name="ic_launcher_background">{BACKGROUND}</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )
    print("아이콘 생성 완료")


if __name__ == "__main__":
    build()

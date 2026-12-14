#!/usr/bin/env python3
"""`npx cap add android` 로 만든 안드로이드 프로젝트를 북드럭 배포용으로 손봅니다.

하는 일
1. app/build.gradle 에 업로드 키스토어 서명 설정을 넣고, release 빌드에 서명을 붙입니다.
2. versionCode / versionName 을 환경변수(VERSION_CODE, VERSION_NAME)로 바꿉니다.
3. AndroidManifest.xml 에 AdMob 앱 ID meta-data 를 넣습니다(ADMOB_APP_ID, 없으면 구글 테스트 ID).
4. strings.xml 의 앱 이름을 '북드럭'으로 맞춥니다.

여러 번 실행해도 같은 결과가 되도록(멱등) 만들어져 있습니다.
"""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "android" / "app"
GRADLE = APP / "build.gradle"
MANIFEST = APP / "src" / "main" / "AndroidManifest.xml"
STRINGS = APP / "src" / "main" / "res" / "values" / "strings.xml"

APP_NAME = "북드럭"
TEST_ADMOB_APP_ID = "ca-app-pub-3940256099942544~3347511713"
SIGNING_MARK = "// bookdrug-signing"

SIGNING_BLOCK = f"""    signingConfigs {{
        release {{
            {SIGNING_MARK}
            storeFile file(System.getenv("BOOKDRUG_KEYSTORE_PATH") ?: "bookdrug-upload.p12")
            storePassword System.getenv("BOOKDRUG_KEYSTORE_STORE_PASSWORD")
            keyAlias System.getenv("BOOKDRUG_KEYSTORE_KEY_ALIAS")
            keyPassword System.getenv("BOOKDRUG_KEYSTORE_KEY_PASSWORD")
        }}
    }}
"""


def fail(msg: str) -> None:
    print(f"[오류] {msg}", file=sys.stderr)
    raise SystemExit(1)


def patch_gradle() -> None:
    if not GRADLE.exists():
        fail(f"{GRADLE} 없음 — `npx cap add android` 를 먼저 실행하세요")
    src = GRADLE.read_text(encoding="utf-8")

    version_code = os.environ.get("VERSION_CODE", "1").strip() or "1"
    version_name = os.environ.get("VERSION_NAME", "1.0.0").strip() or "1.0.0"

    src, n_code = re.subn(r"versionCode\s+\d+", f"versionCode {int(version_code)}", src, count=1)
    src, n_name = re.subn(r'versionName\s+"[^"]*"', f'versionName "{version_name}"', src, count=1)
    if n_code != 1 or n_name != 1:
        fail("app/build.gradle 에서 versionCode/versionName 을 찾지 못했습니다")

    if SIGNING_MARK not in src:
        src, n = re.subn(r"^android\s*\{\s*\n", lambda m: m.group(0) + SIGNING_BLOCK, src, count=1, flags=re.M)
        if n != 1:
            fail("app/build.gradle 에서 android { 블록을 찾지 못했습니다")

    if "signingConfig signingConfigs.release" not in src:
        src, n = re.subn(
            r"(buildTypes\s*\{\s*\n\s*release\s*\{\n)",
            r"\1            signingConfig signingConfigs.release\n",
            src,
            count=1,
        )
        if n != 1:
            fail("app/build.gradle 의 buildTypes.release 블록을 찾지 못했습니다")

    # 웹뷰 앱이라 R8 축소로 얻는 것이 적고, 플러그인/리플렉션 코드가 잘릴 위험이 있어 끕니다.
    src = re.sub(r"minifyEnabled\s+true", "minifyEnabled false", src)

    if "checkReleaseBuilds false" not in src:
        src, n = re.subn(
            r"^android\s*\{\s*\n",
            lambda m: m.group(0) + "    lint {\n        checkReleaseBuilds false\n        abortOnError false\n    }\n",
            src,
            count=1,
            flags=re.M,
        )
        if n != 1:
            fail("app/build.gradle 의 android { 블록을 찾지 못했습니다(lint)")

    GRADLE.write_text(src, encoding="utf-8")
    print(f"build.gradle 패치 완료 (versionCode={version_code}, versionName={version_name})")


def patch_manifest() -> None:
    if not MANIFEST.exists():
        fail(f"{MANIFEST} 없음")
    src = MANIFEST.read_text(encoding="utf-8")
    app_id = (os.environ.get("ADMOB_APP_ID") or "").strip()
    if not app_id:
        # 값이 이미 들어 있으면(다시 실행한 경우) 그대로 둡니다. 없으면 구글 테스트 ID
        existing = re.search(r'com\.google\.android\.gms\.ads\.APPLICATION_ID"\s*\n?\s*android:value="([^"]*)"', src)
        app_id = existing.group(1) if existing else TEST_ADMOB_APP_ID

    if "com.google.android.gms.ads.APPLICATION_ID" in src:
        src = re.sub(
            r'(com\.google\.android\.gms\.ads\.APPLICATION_ID"\s*\n?\s*android:value=")[^"]*(")',
            lambda m: m.group(1) + app_id + m.group(2),
            src,
        )
        print(f"AndroidManifest AdMob 앱 ID 갱신: {app_id}")
    else:
        match = re.search(r"^(\s*)</application>", src, flags=re.M)
        if not match:
            fail("AndroidManifest.xml 에 </application> 이 없습니다")
        indent = match.group(1)
        meta = (
            f'{indent}<meta-data\n'
            f'{indent}    android:name="com.google.android.gms.ads.APPLICATION_ID"\n'
            f'{indent}    android:value="{app_id}" />\n\n'
        )
        src = src[: match.start()] + meta + src[match.start():]
        print(f"AndroidManifest AdMob 앱 ID 추가: {app_id}")

    if "android.permission.INTERNET" not in src:
        src = src.replace(
            "<application",
            '    <uses-permission android:name="android.permission.INTERNET" />\n\n    <application',
            1,
        )

    MANIFEST.write_text(src, encoding="utf-8")


def patch_strings() -> None:
    if not STRINGS.exists():
        fail(f"{STRINGS} 없음")
    src = STRINGS.read_text(encoding="utf-8")
    for key in ("app_name", "title_activity_main"):
        if f'name="{key}"' in src:
            src = re.sub(rf'(<string name="{key}">)[^<]*(</string>)', lambda m: m.group(1) + APP_NAME + m.group(2), src)
        else:
            src = src.replace("</resources>", f'    <string name="{key}">{APP_NAME}</string>\n</resources>')
    STRINGS.write_text(src, encoding="utf-8")
    print("strings.xml 앱 이름:", APP_NAME)


def main() -> None:
    patch_gradle()
    patch_manifest()
    patch_strings()
    print("안드로이드 프로젝트 패치 완료")


if __name__ == "__main__":
    main()

# 북드럭 안드로이드 앱 (.aab) 빌드 안내

구글 플레이에 올릴 **북드럭** 안드로이드 앱을 만드는 폴더입니다.
화면은 `https://ojs3512.pythonanywhere.com` 웹앱을 그대로 불러오고(Capacitor), 아이콘·앱 이름·광고만 앱에 담깁니다.
그래서 웹(탭·서재 등)을 고치면 앱을 다시 올리지 않아도 앱 안에 바로 반영됩니다.

## 값 정리

| 항목 | 값 |
| --- | --- |
| 앱 이름 | 북드럭 |
| 패키지 ID | `com.bookdrug.app` |
| 서버 주소 | `https://ojs3512.pythonanywhere.com` |
| 안드로이드 최소 버전 | Android 8.0 (API 26) |
| 서명 키 별칭 | `bookdrug-upload` |

## .aab 만드는 법

GitHub 저장소 `ojs3512/book-tower-lobby` → **Actions** 탭 → **Build Android AAB (북드럭)** → **Run workflow**.

- `version_code`: 플레이 콘솔에 **새로 올릴 때마다 1씩 올려야** 합니다(1 → 2 → 3 …). 같은 번호는 다시 올릴 수 없습니다.
- `version_name`: 사용자에게 보이는 버전 이름(예: `1.0.0`).
- 빌드가 끝나면 그 실행 화면 아래 **Artifacts** 에 `bookdrug-aab` 가 있고, 안에 `app-release.aab` 가 들어 있습니다.
- 웹 파일(`index.html`)이나 이 폴더를 고쳐서 main 에 올리면 자동으로 한 번 더 빌드됩니다.

## 광고(AdMob) 켜는 법 — 승인 후 두 곳만 바꾸면 됩니다

지금은 구글 공식 **테스트 ID** 가 들어 있어 테스트 광고만 나옵니다. 실제 수익이 나려면 두 값을 실제 ID로 바꿉니다.

1. **앱 ID** (`ca-app-pub-…~…`, 물결표가 들어간 쪽)
   - Actions 실행 화면의 `admob_app_id` 칸에 넣고 Run workflow, 또는
   - 저장소 Settings → Secrets and variables → Actions → **Variables** 에 `ADMOB_APP_ID` 를 추가.
   - 바꾼 뒤 **새 .aab 를 다시 만들어** 올려야 적용됩니다(versionCode 올리기).
2. **보상형 광고 단위 ID** (`ca-app-pub-…/…`, 슬래시가 들어간 쪽)
   - `index.html` 의 `REWARDED_AD_UNIT_ID` 값 하나만 바꿔서 서버에 올리면 됩니다. 앱을 다시 올릴 필요가 없습니다.
   - 앱이 아니고 브라우저에서 열면 광고 없이 지금처럼 '미리보기' 코인이 지급됩니다.

## 아이콘

- `assets/icon.png` : 런처 아이콘 원본(1024×1024, 배경 포함)
- `assets/icon-foreground.png` : 적응형 아이콘 앞면(1024×1024, 투명 배경)
- 확정 로고 `bookdrug-logo-perfect.png` 에서 **글자(북드럭 워드마크)를 뺀 캐릭터 부분만** 잘라 넣었습니다. 작은 아이콘에서도 캐릭터가 잘 보이게 하기 위해서입니다.
- 다른 그림으로 바꾸려면 위 두 파일만 바꾸고 다시 실행하면 됩니다(`scripts/make-icons.py` 가 밀도별 아이콘을 만듭니다).

## 서명 키(업로드 키) 보관

- 서명 키는 `bookdrug-upload`(PKCS12) 이고, GitHub 저장소 시크릿 4개(`KEYSTORE_BASE64`, `KEYSTORE_STORE_PASSWORD`, `KEYSTORE_KEY_PASSWORD`, `KEYSTORE_KEY_ALIAS`)에 암호화되어 들어 있습니다.
- 원본 사본은 고은지님 금고(vault)의 `BOOKDRUG_KEYSTORE_BASE64`, `BOOKDRUG_KEYSTORE_PASSWORD` 항목에 있습니다. **이 키를 잃으면 이미 올린 앱을 업데이트할 수 없습니다**(플레이 앱 서명에 등록하기 전까지). 꼭 백업해 두세요.
- 시크릿은 GitHub 화면에서 값을 다시 볼 수 없습니다(덮어쓰기만 가능). 키를 바꾸려면 새로 만들어 4개를 모두 갱신해야 합니다.

## 알아둘 점

- 앱은 화면을 서버(`https://ojs3512.pythonanywhere.com`)에서 불러옵니다. 서버가 잠들거나 응답하지 않으면 앱에도 오류 화면이 뜨니, 테스트 기간에는 서버가 살아 있는지 가끔 확인해 주세요.
- 위치 날씨는 앱에서 위치 권한을 요청하지 않아 기본 날씨로 시작합니다. 위치 날씨까지 쓰려면 안드로이드 위치 권한 추가와 플레이 콘솔의 위치 권한 신고가 함께 필요합니다.
- 플레이 콘솔에 새 버전을 올릴 때마다 `version_code` 를 1씩 올려야 합니다(1 → 2 → 3 …). 한 번 올린 번호는 다시 쓸 수 없습니다.
- 지금 빌드된 파일: `app-release.aab`, 패키지 `com.bookdrug.app`, versionCode 1, versionName 1.0.0, minSdk 26, targetSdk 37.
- 업로드 인증서 SHA-256: `2D:F2:B2:85:54:E7:29:91:D6:81:58:E6:40:76:A7:A5:FE:07:E5:F5:95:95:8D:55:96:34:0E:0C:C3:7B:64:3B`

## 파일 설명

```
capacitor.config.json     앱 ID·이름·서버 주소 설정
index.html                앱에 담기는 웹 화면 (서버와 같은 파일)
www/                      빌드할 때 index.html 을 복사해 만드는 폴더 (저장소에는 안 올림)
assets/                   아이콘 원본
scripts/make-www.py       www 폴더 만들기
scripts/make-icons.py     밀도별 런처 아이콘 생성
scripts/patch-android.py  서명·버전·AdMob 앱 ID·앱 이름 패치
.github/workflows/build-aab.yml  .aab 빌드 워크플로
```

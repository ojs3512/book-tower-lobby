import hashlib
import html
import io
import json
import os
import re
import sqlite3
import time
import urllib.parse
import requests
from PIL import Image
from flask import Flask, Response, jsonify, redirect, request, send_from_directory

app = Flask(__name__)

@app.after_request
def add_cors_headers(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-User, X-User-Role"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PATCH, DELETE, OPTIONS"
    return resp

@app.get("/")
def serve_index():
    return send_from_directory(".", "index.html")


@app.get("/logo.png")
@app.get("/favicon.ico")
def serve_logo():
    # 탭 아이콘 · 공유 미리보기 이미지 (앱 로고)
    return send_from_directory(".", "logo.png")

DATA_DIR = os.environ.get("DATA_DIR", ".")
DB_PATH = os.path.join(DATA_DIR, "book_tower.db")

TIERS = [
    {"level": 1, "min_cm": 0.0, "name": "아기 무당벌레", "desc": "책장 위를 총총 걷는 콩알 친구"},
    {"level": 2, "min_cm": 2.4, "name": "꼬마 개미", "desc": "첫 1권 완독! 자기 몸보다 큰 책도 번쩍"},
    {"level": 3, "min_cm": 7.0, "name": "몽글 꿀벌", "desc": "달달한 문장을 찾아 날아다녀요"},
    {"level": 4, "min_cm": 14.0, "name": "말랑 달팽이", "desc": "느려도 끝까지 한 권 완독!"},
    {"level": 5, "min_cm": 21.0, "name": "개굴 개구리", "desc": "책장 위에서 폴짝폴짝 응원해요"},
    {"level": 6, "min_cm": 28.0, "name": "삐약 병아리", "desc": "동글동글 찹쌀떡 같은 병아리"},
    {"level": 7, "min_cm": 35.0, "name": "볼빵빵 햄스터", "desc": "볼에 해바라기씨 대신 메모를 가득"},
    {"level": 8, "min_cm": 42.0, "name": "도토리 다람쥐", "desc": "책 한 권마다 도토리 하나씩"},
    {"level": 9, "min_cm": 49.0, "name": "뾰족 고슴도치", "desc": "겉은 뾰족해도 속은 말랑해요"},
    {"level": 10, "min_cm": 56.0, "name": "토실 아기토끼", "desc": "귀가 쫑긋, 책 읽는 소리가 좋아요"},
    {"level": 11, "min_cm": 63.0, "name": "뒤뚱 아기오리", "desc": "노란 부리로 책장을 톡톡"},
    {"level": 12, "min_cm": 70.0, "name": "길쭉 페럿", "desc": "책 사이를 쏙쏙 탐험하는 장꾸"},
    {"level": 13, "min_cm": 77.0, "name": "식빵 고등어냥", "desc": "따끈한 책 탑 위가 최고예요"},
    {"level": 14, "min_cm": 84.0, "name": "솜뭉치 말티즈", "desc": "꼬리 살랑이며 독서 친구 해줘요"},
    {"level": 15, "min_cm": 91.0, "name": "늠름 시바견", "desc": "볼이 통통하고 늠름한 시바"},
    {"level": 16, "min_cm": 100.0, "name": "1m 조약돌 수달", "desc": "드디어 1m 돌파! 작은 책을 꼭 껴안고 있어요"},
    {"level": 17, "min_cm": 107.0, "name": "새침 여우", "desc": "살짝 감은 눈이 매력적인 여우"},
    {"level": 18, "min_cm": 114.0, "name": "동글 너구리", "desc": "배 두드리며 책 읽는 게 취미예요"},
    {"level": 19, "min_cm": 121.0, "name": "졸린 코알라", "desc": "책 탑을 꼭 끌어안고 꾸벅꾸벅"},
    {"level": 20, "min_cm": 128.0, "name": "아장 펭귄", "desc": "뒤뚱뒤뚱 로비 인기스타"},
    {"level": 21, "min_cm": 135.0, "name": "느긋 카피바라", "desc": "머리에 귤 올리고 명상 독서 중"},
    {"level": 22, "min_cm": 142.0, "name": "폭신 알파카", "desc": "구름처럼 폭신한 독서 메이트"},
    {"level": 23, "min_cm": 150.0, "name": "만두 판다", "desc": "대나무 옆에서 느긋하게 책 봐요"},
    {"level": 24, "min_cm": 157.0, "name": "아기사슴", "desc": "책 탑을 껑충 뛰어넘는 사슴"},
    {"level": 25, "min_cm": 164.0, "name": "말랑 북극곰", "desc": "하얗고 망그러진 찹쌀곰"},
    {"level": 26, "min_cm": 171.0, "name": "어흥 아기호랑이", "desc": "무서운 척하지만 사실 순둥이"},
    {"level": 27, "min_cm": 178.0, "name": "갈기 사자", "desc": "동글동글 솜사탕 갈기 사자"},
    {"level": 28, "min_cm": 185.0, "name": "물방울 하마", "desc": "입 크게 벌리고 하품하며 독서"},
    {"level": 29, "min_cm": 192.0, "name": "코코 코끼리", "desc": "긴 코로 높은 책도 척척 올려요"},
    {"level": 30, "min_cm": 200.0, "name": "2m 대왕고래", "desc": "2m 정복! 바다와 책의 전설"},
]

BOOK_COLORS = [
    "#E76F51", "#2A9D8F", "#E9C46A", "#457B9D",
    "#8AB17D", "#F4A261", "#6D597A", "#B56576",
]

SHOP_ITEMS = [
    {"id": "ribbon", "slot": "head", "name": "분홍 리본", "price": 25, "desc": "머리 위에 톡 얹은 리본"},
    {"id": "sprout", "slot": "head", "name": "초록 새싹", "price": 30, "desc": "독서로 쑥쑥 자라는 새싹"},
    {"id": "carrot", "slot": "hand", "name": "아삭 당근", "price": 30, "desc": "손에 쥔 상큼한 주황 당근"},
    {"id": "tomato", "slot": "head", "name": "방울토마토", "price": 30, "desc": "머리 위에 톡 얹은 빨간 토마토"},
    {"id": "broccoli", "slot": "head", "name": "몽실 브로콜리", "price": 35, "desc": "초록초록 귀여운 브로콜리"},
    {"id": "minibook", "slot": "hand", "name": "미니 책", "price": 35, "desc": "언제나 손에 들고 있는 책"},
    {"id": "glasses", "slot": "face", "name": "동글 안경", "price": 40, "desc": "지적인 책벌레 필수템"},
    {"id": "coffee", "slot": "hand", "name": "따끈한 라떼", "price": 45, "desc": "책 읽을 때 빠질 수 없는 커피"},
    {"id": "cake", "slot": "hand", "name": "딸기 케이크", "price": 50, "desc": "달콤한 생크림 딸기 케이크"},
    {"id": "beret", "slot": "head", "name": "체리 베레모", "price": 55, "desc": "문학 소녀 느낌 베레모"},
    {"id": "clover", "slot": "hand", "name": "네잎클로버", "price": 60, "desc": "행운을 부르는 초록 클로버"},
    {"id": "scarf", "slot": "face", "name": "포근 목도리", "price": 65, "desc": "겨울 독서에 딱인 목도리"},
    {"id": "tube", "slot": "face", "name": "물놀이 튜브", "price": 70, "desc": "허리에 쏙 끼우는 줄무늬 튜브"},
    {"id": "cakehat", "slot": "head", "name": "케이크 모자", "price": 75, "desc": "머리 위 촛불 달린 생크림 케이크"},
    {"id": "sunglasses", "slot": "face", "name": "블랙 선글라스", "price": 80, "desc": "쿨한 독서왕 선글라스"},
    {"id": "heartglasses", "slot": "face", "name": "하트 선글라스", "price": 85, "desc": "러블리한 핑크 하트 선글라스"},
    {"id": "starglasses", "slot": "face", "name": "별 선글라스", "price": 90, "desc": "인싸력 만렙 노란 별 선글라스"},
    {"id": "headphone", "slot": "head", "name": "민트 헤드폰", "price": 95, "desc": "빗소리 들으며 책 읽는 헤드폰"},
    {"id": "starwand", "slot": "hand", "name": "별 요술봉", "price": 100, "desc": "반짝반짝 마법 요술봉"},
    {"id": "crown", "slot": "head", "name": "황금 미니왕관", "price": 120, "desc": "반짝반짝 작은 왕관"},
    {"id": "lollipop", "slot": "hand", "name": "알록달록 사탕", "price": 25, "desc": "달콤한 회오리 막대사탕"},
    {"id": "icecream", "slot": "hand", "name": "딸기 아이스크림", "price": 35, "desc": "시원한 콘 아이스크림"},
    {"id": "balloon", "slot": "hand", "name": "빨간 풍선", "price": 40, "desc": "둥실둥실 떠다니는 풍선"},
    {"id": "boba", "slot": "hand", "name": "흑당 버블티", "price": 45, "desc": "쫀득한 타피오카 펄 가득"},
    {"id": "camera", "slot": "hand", "name": "미니 카메라", "price": 65, "desc": "독서 기록 찰칵 카메라"},
    {"id": "umbrella", "slot": "hand", "name": "노란 우산", "price": 55, "desc": "비 오는 날 필수 노란 우산"},
    {"id": "flower", "slot": "hand", "name": "해바라기 꽃", "price": 40, "desc": "활짝 핀 노란 해바라기"},
    {"id": "donut", "slot": "hand", "name": "초코 도넛", "price": 35, "desc": "달달한 스프링클 도넛"},
    {"id": "apple", "slot": "hand", "name": "빨간 사과", "price": 30, "desc": "아삭아삭 윤기 나는 사과"},
    {"id": "watermelon", "slot": "hand", "name": "수박 한 조각", "price": 35, "desc": "여름엔 역시 시원한 수박"},
    {"id": "pencil", "slot": "hand", "name": "노란 연필", "price": 45, "desc": "밑줄 쫙쫙 긋는 큰 연필"},
    {"id": "heartballoon", "slot": "hand", "name": "하트 풍선", "price": 50, "desc": "사랑스러운 분홍 하트 풍선"},
    {"id": "magnifying", "slot": "hand", "name": "탐정 돋보기", "price": 55, "desc": "추리소설 읽을 때 딱!"},
    {"id": "guitar", "slot": "hand", "name": "미니 기타", "price": 85, "desc": "감성 가득 통기타"},
    {"id": "trophy", "slot": "hand", "name": "황금 트로피", "price": 110, "desc": "이달의 독서왕 트로피"},
    {"id": "cap", "slot": "head", "name": "파란 야구모자", "price": 40, "desc": "스포티한 데일리 볼캡"},
    {"id": "partyhat", "slot": "head", "name": "생일 고깔모자", "price": 45, "desc": "완독 축하 고깔모자"},
    {"id": "strawhat", "slot": "head", "name": "여름 밀짚모자", "price": 55, "desc": "피크닉 느낌 밀짚모자"},
    {"id": "wizardhat", "slot": "head", "name": "마법사 모자", "price": 85, "desc": "판타지 소설 마법사 모자"},
    {"id": "bunnyears", "slot": "head", "name": "토끼 머리띠", "price": 60, "desc": "쫑긋쫑긋 귀여운 토끼 귀"},
    {"id": "catears", "slot": "head", "name": "고양이 머리띠", "price": 60, "desc": "새침한 고양이 귀 머리띠"},
    {"id": "halo", "slot": "head", "name": "천사 링", "price": 95, "desc": "머리 위 반짝이는 천사 링"},
    {"id": "devilhorns", "slot": "head", "name": "꼬마 악마 뿔", "price": 75, "desc": "장난꾸러기 빨간 작은 뿔"},
    {"id": "applehat", "slot": "head", "name": "머리 위 사과", "price": 40, "desc": "머리 위에 얹은 깜찍한 사과"},
    {"id": "leaf", "slot": "head", "name": "단풍잎 핀", "price": 30, "desc": "가을 감성 빨간 단풍핀"},
    {"id": "flowerpin", "slot": "head", "name": "데이지 꽃핀", "price": 35, "desc": "하얀 꽃잎이 예쁜 헤어핀"},
    {"id": "gradcap", "slot": "head", "name": "학사모", "price": 90, "desc": "박사님 느낌 학사모"},
    {"id": "chefhat", "slot": "head", "name": "요리사 모자", "price": 65, "desc": "몽실몽실 셰프 모자"},
    {"id": "santa", "slot": "head", "name": "산타 모자", "price": 80, "desc": "겨울에 딱 맞는 빨간 산타 모자"},
    {"id": "bee", "slot": "head", "name": "꿀벌 더듬이", "price": 50, "desc": "통통 튀는 귀여운 꿀벌 더듬이"},
    {"id": "bowtie", "slot": "neck", "name": "빨간 나비넥타이", "price": 35, "desc": "턱 밑에 맨 귀여운 리본 타이"},
    {"id": "necktie", "slot": "neck", "name": "줄무늬 넥타이", "price": 40, "desc": "단정한 학교 스타일 넥타이"},
    {"id": "bib", "slot": "neck", "name": "아기 턱받이", "price": 30, "desc": "노란 병아리 느낌 턱받이"},
    {"id": "pearl", "slot": "neck", "name": "진주 목걸이", "price": 75, "desc": "우아하게 빛나는 진주 목걸이"},
    {"id": "bell", "slot": "neck", "name": "금방울 목걸이", "price": 45, "desc": "딸랑딸랑 귀여운 방울 목걸이"},
    {"id": "medal", "slot": "neck", "name": "독서왕 금메달", "price": 80, "desc": "목에 건 반짝이는 금메달"},
    {"id": "cape", "slot": "neck", "name": "히어로 망토", "price": 95, "desc": "멋지게 펄럭이는 빨간 망토"},
    {"id": "angelwings", "slot": "neck", "name": "천사 날개", "price": 105, "desc": "등 뒤에 달린 하얀 작은 날개"},
    {"id": "flowerlei", "slot": "neck", "name": "알로하 꽃목걸이", "price": 55, "desc": "화사한 꽃잎 목걸이"},
    {"id": "ribbonneck", "slot": "neck", "name": "세일러 리본", "price": 45, "desc": "목에 묶은 파란 세일러 리본"},
    {"id": "mustache", "slot": "neck", "name": "신사 콧수염", "price": 50, "desc": "코 밑에 붙인 젠틀한 콧수염"},
    {"id": "pacifier", "slot": "neck", "name": "아기 쪽쪽이", "price": 40, "desc": "볼록 튀어나온 귀여운 쪽쪽이"},
    {"id": "blush", "slot": "neck", "name": "별 스티커 볼", "price": 35, "desc": "양 볼에 붙인 반짝 별 스티커"},
    {"id": "bandaid", "slot": "neck", "name": "코 위 반창고", "price": 25, "desc": "장꾸 느낌 가로 반창고"},
    {"id": "mask", "slot": "neck", "name": "포근 마스크", "price": 30, "desc": "감기 조심 깔끔한 마스크"},
    {"id": "monocle", "slot": "face", "name": "탐정 외알안경", "price": 70, "desc": "한쪽 눈에만 쓰는 금테 모노클"},
    {"id": "goggles", "slot": "face", "name": "수영 물안경", "price": 55, "desc": "시원한 파란색 수경"},
    {"id": "pinkglasses", "slot": "face", "name": "분홍 틴트안경", "price": 60, "desc": "레트로 감성 분홍색 렌즈"},
    {"id": "sleepmask", "slot": "face", "name": "꿀잠 수면안대", "price": 50, "desc": "이마에 올린 포근한 수면안대"},
    {"id": "pixelglasses", "slot": "face", "name": "픽셀 선글라스", "price": 85, "desc": "힙한 도트 선글라스"},
    {"id": "cateyeglasses", "slot": "face", "name": "캣아이 안경", "price": 65, "desc": "도도한 빨간 캣아이 안경"},
    {"id": "halfglasses", "slot": "face", "name": "독서 반테안경", "price": 55, "desc": "지적인 교수님 반테 안경"},
    {"id": "3dglasses", "slot": "face", "name": "3D 영화 안경", "price": 60, "desc": "빨강·파랑 레트로 3D 안경"},
    {"id": "wink", "slot": "face", "name": "반짝 윙크 효과", "price": 45, "desc": "눈 옆에서 반짝이는 별빛"},
    {"id": "vr", "slot": "face", "name": "미래형 VR 고글", "price": 115, "desc": "SF 소설 전용 미래 고글"},
]
SHOP_MAP = {item["id"]: item for item in SHOP_ITEMS}


def get_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS members (
                user_id TEXT PRIMARY KEY,
                nickname TEXT NOT NULL,
                bio TEXT NOT NULL DEFAULT '',
                spent_coins INTEGER NOT NULL DEFAULT 0,
                bonus_coins INTEGER NOT NULL DEFAULT 0,
                owned_items TEXT NOT NULL DEFAULT '[]',
                equipped TEXT NOT NULL DEFAULT '{}',
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                author TEXT NOT NULL DEFAULT '',
                pages INTEGER NOT NULL DEFAULT 200,
                current_page INTEGER NOT NULL DEFAULT 0,
                cm REAL NOT NULL DEFAULT 1.6,
                status TEXT NOT NULL DEFAULT 'done',
                rating INTEGER NOT NULL DEFAULT 5,
                review TEXT NOT NULL DEFAULT '',
                color TEXT NOT NULL DEFAULT '#E76F51',
                cover_image TEXT NOT NULL DEFAULT '',
                spine_image TEXT NOT NULL DEFAULT '',
                start_date TEXT NOT NULL DEFAULT '',
                end_date TEXT NOT NULL DEFAULT '',
                created_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES members(user_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS guestbook (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                group_id INTEGER NOT NULL DEFAULT 1,
                target_user_id TEXT NOT NULL,
                author_user_id TEXT NOT NULL,
                author_name TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                FOREIGN KEY (target_user_id) REFERENCES members(user_id) ON DELETE CASCADE
            );
            CREATE TABLE IF NOT EXISTS nudges (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope TEXT NOT NULL DEFAULT 'user',
                group_id INTEGER NOT NULL DEFAULT 1,
                target_user_id TEXT NOT NULL DEFAULT '',
                sender_user_id TEXT NOT NULL,
                sender_name TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                code TEXT NOT NULL UNIQUE,
                created_by TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS group_memberships (
                group_id INTEGER NOT NULL,
                user_id TEXT NOT NULL,
                joined_at INTEGER NOT NULL,
                PRIMARY KEY (group_id, user_id),
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES members(user_id) ON DELETE CASCADE
            );
            """
        )
        gcols = {r[1] for r in conn.execute("PRAGMA table_info(guestbook)").fetchall()}
        if "group_id" not in gcols:
            conn.execute("ALTER TABLE guestbook ADD COLUMN group_id INTEGER NOT NULL DEFAULT 1")
        if conn.execute("SELECT COUNT(*) FROM groups").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO groups (id, name, code, created_by, created_at) VALUES (1, '기본 독서 모임', 'BOOK01', 'system', ?)",
                (int(time.time()),),
            )
        cols = {r[1] for r in conn.execute("PRAGMA table_info(books)").fetchall()}
        if "start_date" not in cols:
            conn.execute("ALTER TABLE books ADD COLUMN start_date TEXT NOT NULL DEFAULT ''")
        if "end_date" not in cols:
            conn.execute("ALTER TABLE books ADD COLUMN end_date TEXT NOT NULL DEFAULT ''")
        if "current_page" not in cols:
            conn.execute("ALTER TABLE books ADD COLUMN current_page INTEGER NOT NULL DEFAULT 0")
        if "cover_image" not in cols:
            conn.execute("ALTER TABLE books ADD COLUMN cover_image TEXT NOT NULL DEFAULT ''")
        if "spine_image" not in cols:
            conn.execute("ALTER TABLE books ADD COLUMN spine_image TEXT NOT NULL DEFAULT ''")
        mcols = {r[1] for r in conn.execute("PRAGMA table_info(members)").fetchall()}
        if "spent_coins" not in mcols:
            conn.execute("ALTER TABLE members ADD COLUMN spent_coins INTEGER NOT NULL DEFAULT 0")
        if "bonus_coins" not in mcols:
            conn.execute("ALTER TABLE members ADD COLUMN bonus_coins INTEGER NOT NULL DEFAULT 0")
        if "owned_items" not in mcols:
            conn.execute("ALTER TABLE members ADD COLUMN owned_items TEXT NOT NULL DEFAULT '[]'")
        if "equipped" not in mcols:
            conn.execute("ALTER TABLE members ADD COLUMN equipped TEXT NOT NULL DEFAULT '{}'")


def calc_cm(pages: int) -> float:
    p = max(10, min(int(pages), 3000))
    return round(p * 0.008, 1)


def tier_for_cm(cm: float) -> dict:
    current = TIERS[0]
    for t in TIERS:
        if cm >= t["min_cm"]:
            current = t
    return current


def ensure_member(conn, user_id: str, default_name: str = "독서친구"):
    row = conn.execute("SELECT * FROM members WHERE user_id = ?", (user_id,)).fetchone()
    now = int(time.time())
    if row is None:
        conn.execute(
            "INSERT INTO members (user_id, nickname, bio, created_at) VALUES (?, ?, '', ?)",
            (user_id, default_name, now),
        )
        conn.execute(
            "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (1, ?, ?)",
            (user_id, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM members WHERE user_id = ?", (user_id,)).fetchone()
    else:
        cnt = conn.execute("SELECT COUNT(*) FROM group_memberships WHERE user_id = ?", (user_id,)).fetchone()[0]
        if cnt == 0:
            conn.execute(
                "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (1, ?, ?)",
                (user_id, now),
            )
            conn.commit()
    return dict(row)


def calc_book_coins(pages: int) -> int:
    return max(10, round(int(pages) / 10))


def build_lobby_data(conn):
    members_rows = conn.execute(
        "SELECT user_id, nickname, bio, spent_coins, bonus_coins, owned_items, equipped, created_at FROM members ORDER BY created_at ASC"
    ).fetchall()
    books_rows = conn.execute(
        "SELECT id, user_id, title, author, pages, current_page, cm, status, rating, review, color, cover_image, spine_image, start_date, end_date, created_at "
        "FROM books ORDER BY created_at ASC, id ASC"
    ).fetchall()
    gb_rows = conn.execute(
        "SELECT id, group_id, target_user_id, author_user_id, author_name, message, created_at "
        "FROM guestbook ORDER BY created_at DESC, id DESC"
    ).fetchall()
    groups_rows = conn.execute("SELECT id, name, code, created_by FROM groups ORDER BY id ASC").fetchall()
    gm_rows = conn.execute("SELECT group_id, user_id FROM group_memberships").fetchall()

    books_by_user = {}
    for b in books_rows:
        bd = dict(b)
        books_by_user.setdefault(bd["user_id"], []).append(bd)

    gb_by_user_group = {}
    for g in gb_rows:
        gd = dict(g)
        key = f"{gd['group_id']}:{gd['target_user_id']}"
        gb_by_user_group.setdefault(key, []).append(gd)

    groups_by_user = {}
    members_by_group = {}
    for gm in gm_rows:
        gid = gm["group_id"]
        uid = gm["user_id"]
        groups_by_user.setdefault(uid, []).append(gid)
        members_by_group.setdefault(gid, []).append(uid)

    members = []
    for m in members_rows:
        md = dict(m)
        uid = md["user_id"]
        ubooks = books_by_user.get(uid, [])
        done_books = [b for b in ubooks if b["status"] == "done"]
        total_cm = round(sum(b["cm"] for b in done_books), 1)
        total_pages = sum(b["pages"] for b in done_books)
        earned_coins = sum(calc_book_coins(b["pages"]) for b in done_books) + int(md.get("bonus_coins") or 0)
        spent_coins = int(md.get("spent_coins") or 0)
        coins = max(0, earned_coins - spent_coins)
        try:
            owned_items = json.loads(md.get("owned_items") or "[]")
        except Exception:
            owned_items = []
        try:
            equipped = json.loads(md.get("equipped") or "{}")
        except Exception:
            equipped = {}
        tier = tier_for_cm(total_cm)
        members.append(
            {
                "user_id": uid,
                "nickname": md["nickname"],
                "bio": md["bio"],
                "total_cm": total_cm,
                "total_pages": total_pages,
                "done_count": len(done_books),
                "coins": coins,
                "earned_coins": earned_coins,
                "owned_items": owned_items,
                "equipped": equipped,
                "tier": tier,
                "books": ubooks,
                "group_ids": groups_by_user.get(uid, [1]),
            }
        )
    member_map = {m["user_id"]: m for m in members}
    groups_raw = []
    for g in groups_rows:
        mids = members_by_group.get(g["id"], [])
        g_cm = round(sum(member_map[uid]["total_cm"] for uid in mids if uid in member_map), 1)
        g_books = sum(member_map[uid]["done_count"] for uid in mids if uid in member_map)
        g_pages = sum(member_map[uid]["total_pages"] for uid in mids if uid in member_map)
        groups_raw.append(
            {
                "id": g["id"],
                "name": g["name"],
                "code": g["code"],
                "member_ids": mids,
                "member_count": len(mids),
                "total_cm": g_cm,
                "total_books": g_books,
                "total_pages": g_pages,
            }
        )
    ranked = sorted(groups_raw, key=lambda x: (-x["total_cm"], -x["total_books"], x["id"]))
    rank_by_id = {g["id"]: idx + 1 for idx, g in enumerate(ranked)}
    groups = [{**g, "rank": rank_by_id[g["id"]]} for g in groups_raw]
    nudge_rows = conn.execute(
        "SELECT id, scope, group_id, target_user_id, sender_user_id, sender_name, message, created_at "
        "FROM nudges ORDER BY created_at DESC, id DESC LIMIT 30"
    ).fetchall()
    nudges = [
        {
            "id": n["id"],
            "scope": n["scope"],
            "group_id": n["group_id"],
            "target_user_id": n["target_user_id"],
            "sender_user_id": n["sender_user_id"],
            "sender_name": n["sender_name"],
            "message": n["message"],
            "created_at": n["created_at"],
        }
        for n in nudge_rows
    ]
    return {
        "members": members,
        "groups": groups,
        "guestbook_map": gb_by_user_group,
        "tiers": TIERS,
        "shop_items": SHOP_ITEMS,
        "bestsellers": get_cached_bestsellers(),
        "nudges": nudges,
    }


EXCLUDE_BESTSELLER_KEYWORDS = (
    "문제집", "수험서", "기출", "모의고사", "한국사능력검정", "자격증",
    "토익", "toeic", "토플", "수능", "ebs", "완자", "개념원리", "마더텅",
    "자이스토리", "해커스", "에듀윌", "시대고시", "공무원", "단어장", "필기", "실기",
    "유아", "그림책", "어린이", "초등", "유치원", "아기", "사운드북", "스티커북",
    "색칠공부", "학습만화", "흔한남매", "마법천자문", "매거진", "코믹스", "만화",
)


def is_excluded_bestseller(title, blk_text=""):
    t = (title or "").lower()
    b = (blk_text or "").lower()
    for kw in EXCLUDE_BESTSELLER_KEYWORDS:
        if kw in t:
            return True
    for cat in ("수험서", "자격증", "유아", "어린이", "초등참고서", "중고등참고서", "만화/라이트노벨"):
        if cat in b:
            return True
    return False


def fetch_bestsellers():
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    scored = {}

    def add_item(title, author, cover_raw, spine_raw, source, rank):
        norm = re.sub(r"\s+", "", title).lower()
        if not norm:
            return
        pts = max(1, 36 - rank)
        if norm not in scored:
            scored[norm] = {
                "title": title[:60],
                "author": author[:40],
                "cover_url": f"api/cover?url={urllib.parse.quote(cover_raw, safe='')}" if cover_raw else "",
                "spine_url": f"api/cover?url={urllib.parse.quote(spine_raw, safe='')}&rotate=90" if spine_raw else "",
                "sources": [source],
                "score": pts,
                "best_rank": rank,
            }
        else:
            if source not in scored[norm]["sources"]:
                scored[norm]["sources"].append(source)
            scored[norm]["score"] += pts + 10
            scored[norm]["best_rank"] = min(scored[norm]["best_rank"], rank)
            if not scored[norm]["cover_url"] and cover_raw:
                scored[norm]["cover_url"] = f"api/cover?url={urllib.parse.quote(cover_raw, safe='')}"
            if not scored[norm]["spine_url"] and spine_raw:
                scored[norm]["spine_url"] = f"api/cover?url={urllib.parse.quote(spine_raw, safe='')}&rotate=90"

    try:
        r1 = requests.get(
            "https://www.aladin.co.kr/shop/common/wbest.aspx?BranchType=1&BestType=MonthlyBest",
            headers=headers,
            timeout=6,
        )
        if r1.status_code == 200:
            for idx, blk in enumerate(r1.text.split('class="ss_book_box"')[1:36], start=1):
                tm = re.search(r'class=["\']bo3["\'][^>]*>(.*?)</a>', blk, re.S)
                title = html.unescape(re.sub(r"<[^>]+>", "", tm.group(1)).strip()) if tm else ""
                if not title or is_excluded_bestseller(title, blk):
                    continue
                im = re.search(r"https://image\.aladin\.co\.kr/product/[^\"'\s>]+/(?:cover500|cover200|cover150|cover)/[^\"'\s>]+", blk)
                cover_raw = im.group(0).replace("/cover150/", "/cover200/") if im else ""
                sm = re.search(r"https://image\.aladin\.co\.kr/product/[^\"'\s>]+SpineShelf[^\"'\s>]+", blk)
                spine_raw = sm.group(0) if sm else ""
                am = re.search(r"AuthorSearch[^<]*>([^<]+)<", blk)
                author = html.unescape(am.group(1).strip()) if am else ""
                add_item(title, author, cover_raw, spine_raw, "알라딘", idx)
    except Exception:
        pass

    try:
        r2 = requests.get(
            "https://www.yes24.com/Product/Category/BestSeller?categoryNumber=001",
            headers=headers,
            timeout=6,
        )
        if r2.status_code == 200:
            for idx, yb in enumerate(r2.text.split('class="itemUnit"')[1:36], start=1):
                gm = re.search(r"/Product/Goods/(\d+)", yb) or re.search(r"image\.yes24\.com/goods/(\d+)", yb)
                if not gm:
                    continue
                gid = gm.group(1)
                tm = re.search(r'class=["\']gd_name["\'][^>]*>(.*?)</a>', yb, re.S)
                title = html.unescape(re.sub(r"<[^>]+>", "", tm.group(1)).strip()) if tm else ""
                if not title or is_excluded_bestseller(title, yb):
                    continue
                am = re.search(r'class=["\']authPub info_auth["\'][^>]*>(.*?)</span>', yb, re.S)
                author = html.unescape(re.sub(r"<[^>]+>", "", am.group(1)).strip()) if am else ""
                author = author.split("저")[0].strip() if "저" in author else author
                cover_raw = f"https://image.yes24.com/goods/{gid}/L"
                add_item(title, author, cover_raw, "", "예스24", idx)
    except Exception:
        pass

    return sorted(scored.values(), key=lambda x: (-x["score"], x["best_rank"]))[:15]


def get_cached_bestsellers():
    os.makedirs(DATA_DIR, exist_ok=True)
    cache_file = os.path.join(DATA_DIR, "bestsellers_cache_v3.json")
    now = time.time()
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                payload = json.load(f)
            if now - payload.get("ts", 0) < 21600 and payload.get("items"):
                return payload["items"]
        except Exception:
            pass
    items = fetch_bestsellers()
    if items:
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump({"ts": now, "items": items}, f, ensure_ascii=False)
        except Exception:
            pass
    return items


@app.get("/api/load")
def load():
    init_db()
    with get_db() as conn:
        data = build_lobby_data(conn)
    return jsonify(data)


@app.get("/api/me")
def me():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    default_name = "은지" if role == "owner" else "새 독서친구"
    with get_db() as conn:
        member = ensure_member(conn, uid, default_name)
        data = build_lobby_data(conn)
    return jsonify({"user_id": uid, "role": role, "member": member, **data})


@app.post("/api/profile")
def update_profile():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    nickname = str(body.get("nickname", "")).strip()[:20]
    bio = str(body.get("bio", "")).strip()[:60]
    if not nickname:
        return jsonify({"error": "닉네임을 입력해 주세요."}), 400
    with get_db() as conn:
        ensure_member(conn, uid, nickname)
        conn.execute(
            "UPDATE members SET nickname = ?, bio = ? WHERE user_id = ?",
            (nickname, bio, uid),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, "role": role, **data})


@app.get("/api/book_search")
def book_search():
    q = str(request.args.get("q", "")).strip()
    if not q:
        return jsonify({"results": []})
    results = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    yes24_items = []
    try:
        ry = requests.get(
            "https://www.yes24.com/Product/Search",
            params={"domain": "BOOK", "query": q},
            headers=headers,
            timeout=5,
        )
        if ry.status_code == 200:
            y_blocks = ry.text.split('class="itemUnit"')[1:10]
            for yb in y_blocks:
                gm = re.search(r'/Product/Goods/(\d+)', yb)
                if not gm:
                    continue
                gid = gm.group(1)
                tm = re.search(r'class=["\']gd_name["\'][^>]*>(.*?)</a>', yb, re.S)
                y_title = html.unescape(re.sub(r"<[^>]+>", "", tm.group(1)).strip()) if tm else ""
                am = re.search(r'class=["\']authPub info_auth["\'][^>]*>(.*?)</span>', yb, re.S)
                y_author = html.unescape(re.sub(r"<[^>]+>", "", am.group(1)).strip()) if am else ""
                y_author = y_author.split("저")[0].strip() if "저" in y_author else y_author
                if y_title:
                    yes24_items.append({
                        "gid": gid,
                        "title": y_title[:60],
                        "author": y_author[:40],
                        "cover_raw": f"https://image.yes24.com/goods/{gid}/L",
                    })
    except Exception:
        pass

    def find_yes24_spine(title_hint):
        norm = re.sub(r"\s+", "", title_hint).lower()
        for yi in yes24_items:
            ynorm = re.sub(r"\s+", "", yi["title"]).lower()
            if norm and (norm in ynorm or ynorm in norm):
                cand = f"https://image.yes24.com/goods/{yi['gid']}/SIDE/XL"
                try:
                    rc = requests.get(cand, headers={"User-Agent": "Mozilla/5.0"}, timeout=3)
                    if rc.status_code == 200 and len(rc.content) > 500:
                        im = Image.open(io.BytesIO(rc.content))
                        if im.width < im.height * 0.35:
                            return cand
                except Exception:
                    pass
        return ""

    try:
        r = requests.get(
            "https://www.aladin.co.kr/search/wsearchresult.aspx",
            params={"SearchTarget": "Book", "SearchWord": q},
            headers=headers,
            timeout=6,
        )
        if r.status_code == 200:
            blocks = r.text.split('class="ss_book_box"')[1:10]
            seen_titles = set()
            for blk in blocks:
                tm = re.search(r'class=["\']bo3["\'][^>]*>(.*?)</a>', blk, re.S)
                title = html.unescape(re.sub(r"<[^>]+>", "", tm.group(1)).strip()) if tm else ""
                if not title or title in seen_titles:
                    continue
                im = re.search(
                    r"https://image\.aladin\.co\.kr/product/[^\"'\s>]+/(?:cover500|cover200|cover)/[^\"'\s>]+",
                    blk,
                )
                if not im:
                    for cand in re.findall(r"https://image\.aladin\.co\.kr/product/[^\"'\s>]+", blk):
                        if "SpineShelf" not in cand:
                            im = type("M", (), {"group": lambda self, i=0, c=cand: c})()
                            break
                cover_raw = im.group(0) if im else ""
                sm = re.search(
                    r"https://image\.aladin\.co\.kr/product/[^\"'\s>]+SpineShelf[^\"'\s>]+",
                    blk,
                )
                spine_raw = sm.group(0) if sm else ""
                if not spine_raw and len(results) < 3:
                    spine_raw = find_yes24_spine(title)
                am = re.search(r"AuthorSearch[^<]*>([^<]+)<", blk)
                author = html.unescape(am.group(1).strip()) if am else ""
                seen_titles.add(title)
                cover_proxy = (
                    f"api/cover?url={urllib.parse.quote(cover_raw, safe='')}"
                    if cover_raw
                    else ""
                )
                spine_proxy = (
                    f"api/cover?url={urllib.parse.quote(spine_raw, safe='')}&rotate=90"
                    if spine_raw
                    else ""
                )
                results.append(
                    {
                        "title": title[:60],
                        "author": author[:40],
                        "cover_url": cover_proxy,
                        "spine_url": spine_proxy,
                    }
                )
                if len(results) >= 6:
                    break
    except Exception:
        pass

    if not results and yes24_items:
        for yi in yes24_items[:6]:
            s_raw = find_yes24_spine(yi["title"]) if len(results) < 3 else ""
            results.append(
                {
                    "title": yi["title"],
                    "author": yi["author"],
                    "cover_url": f"api/cover?url={urllib.parse.quote(yi['cover_raw'], safe='')}",
                    "spine_url": f"api/cover?url={urllib.parse.quote(s_raw, safe='')}&rotate=90" if s_raw else "",
                }
            )

    if not results:
        try:
            rk = requests.get(
                "https://search.kyobobook.co.kr/search",
                params={"keyword": q},
                headers=headers,
                timeout=5,
            )
            if rk.status_code == 200:
                k_ids = list(dict.fromkeys(re.findall(r"product\.kyobobook\.co\.kr/detail/(S\d+)", rk.text)))[:6]
                for kid in k_ids:
                    c_raw = f"https://contents.kyobobook.co.kr/sih/fit-in/200x0/pdt/{kid}.jpg"
                    results.append(
                        {
                            "title": q[:60],
                            "author": "",
                            "cover_url": f"api/cover?url={urllib.parse.quote(c_raw, safe='')}",
                            "spine_url": "",
                        }
                    )
        except Exception:
            pass

    if not results:
        try:
            r = requests.get(
                "https://openlibrary.org/search.json",
                params={"q": q, "limit": 6},
                timeout=5,
            )
            if r.status_code == 200:
                for d in r.json().get("docs", [])[:6]:
                    title = str(d.get("title", "")).strip()[:60]
                    if not title:
                        continue
                    authors = d.get("author_name") or []
                    author = str(authors[0]).strip()[:40] if authors else ""
                    cid = d.get("cover_i")
                    cover_raw = f"https://covers.openlibrary.org/b/id/{cid}-M.jpg" if cid else ""
                    cover_proxy = (
                        f"api/cover?url={urllib.parse.quote(cover_raw, safe='')}"
                        if cover_raw
                        else ""
                    )
                    results.append(
                        {
                            "title": title,
                            "author": author,
                            "cover_url": cover_proxy,
                        }
                    )
        except Exception:
            pass

    return jsonify({"results": results})


@app.get("/api/cover")
def proxy_cover():
    url = str(request.args.get("url", "")).strip()
    rotate = str(request.args.get("rotate", "")).strip() == "90"
    if not (
        url.startswith("https://image.aladin.co.kr/")
        or url.startswith("https://image.yes24.com/")
        or url.startswith("https://contents.kyobobook.co.kr/")
        or url.startswith("https://covers.openlibrary.org/")
    ):
        return Response(status=400)
    os.makedirs(os.path.join(DATA_DIR, "covers"), exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    suffix = "_r90" if rotate else ""
    cache_path = os.path.join(DATA_DIR, "covers", f"{key}{suffix}.jpg")
    if os.path.exists(cache_path):
        with open(cache_path, "rb") as f:
            return Response(f.read(), mimetype="image/jpeg", headers={"Cache-Control": "public, max-age=86400"})
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200 and r.content:
            content = r.content
            if rotate:
                im = Image.open(io.BytesIO(content)).convert("RGB").transpose(Image.ROTATE_90)
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=88)
                content = buf.getvalue()
            with open(cache_path, "wb") as f:
                f.write(content)
            ctype = "image/jpeg" if rotate else r.headers.get("Content-Type", "image/jpeg")
            return Response(content, mimetype=ctype, headers={"Cache-Control": "public, max-age=86400"})
    except Exception:
        pass
    return redirect(url, code=302)


@app.post("/api/books")
def add_book():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}

    title = str(body.get("title", "")).strip()[:60]
    if not title:
        return jsonify({"error": "책 제목을 입력해 주세요."}), 400

    author = str(body.get("author", "")).strip()[:40]
    try:
        pages = max(10, min(int(body.get("pages", 200)), 3000))
    except (TypeError, ValueError):
        pages = 200
    status = body.get("status", "done")
    if status not in ("done", "reading", "wish"):
        status = "done"
    try:
        rating = max(1, min(int(body.get("rating", 5)), 5))
    except (TypeError, ValueError):
        rating = 5
    review = str(body.get("review", "")).strip()[:200]
    start_date = str(body.get("start_date", "")).strip()[:20]
    end_date = str(body.get("end_date", "")).strip()[:20]
    color = str(body.get("color", "")).strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        color = BOOK_COLORS[len(title) % len(BOOK_COLORS)]
    cover_image = str(body.get("cover_image", "")).strip()
    if cover_image and not (
        cover_image.startswith("data:image/") or cover_image.startswith("api/cover?url=")
    ):
        cover_image = ""
    cover_image = cover_image[:200000]
    spine_image = str(body.get("spine_image", "")).strip()
    if spine_image and not spine_image.startswith("api/cover?url="):
        spine_image = ""
    spine_image = spine_image[:1000]

    cm = calc_cm(pages)
    try:
        current_page = max(0, min(int(body.get("current_page", pages if status == "done" else 0)), pages))
    except (TypeError, ValueError):
        current_page = pages if status == "done" else 0
    now = int(time.time())
    default_name = "은지" if role == "owner" else "새 독서친구"

    with get_db() as conn:
        ensure_member(conn, uid, default_name)
        conn.execute(
            """
            INSERT INTO books (user_id, title, author, pages, current_page, cm, status, rating, review, color, cover_image, spine_image, start_date, end_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (uid, title, author, pages, current_page, cm, status, rating, review, color, cover_image, spine_image, start_date, end_date, now),
        )
        if status == "reading" and current_page > 0:
            conn.execute("UPDATE members SET bonus_coins = bonus_coins + 1 WHERE user_id = ?", (uid,))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.patch("/api/books/<int:book_id>")
def update_book(book_id: int):
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    body = request.get_json(silent=True) or {}
    with get_db() as conn:
        row = conn.execute("SELECT * FROM books WHERE id = ? AND user_id = ?", (book_id, uid)).fetchone()
        if row is None:
            return jsonify({"error": "책을 찾을 수 없어요."}), 404
        title = str(body.get("title", row["title"])).strip()[:60] or row["title"]
        author = str(body.get("author", row["author"])).strip()[:40]
        try:
            pages = max(10, min(int(body.get("pages", row["pages"])), 3000))
        except (TypeError, ValueError):
            pages = row["pages"]
        status = body.get("status", row["status"])
        if status not in ("done", "reading", "wish"):
            status = row["status"]
        try:
            rating = max(1, min(int(body.get("rating", row["rating"])), 5))
        except (TypeError, ValueError):
            rating = row["rating"]
        review = str(body.get("review", row["review"])).strip()[:200]
        spine_image = str(body.get("spine_image", row["spine_image"])).strip()[:1000]
        if spine_image and not spine_image.startswith("api/cover?url="):
            spine_image = row["spine_image"]
        try:
            old_cp = int(row["current_page"] or 0)
        except (TypeError, ValueError):
            old_cp = 0
        if "current_page" in body:
            try:
                current_page = max(0, min(int(body["current_page"]), pages))
            except (TypeError, ValueError):
                current_page = old_cp
        elif status == "done":
            current_page = pages
        else:
            current_page = min(old_cp, pages)
        cm = calc_cm(pages)
        conn.execute(
            """
            UPDATE books
            SET title = ?, author = ?, pages = ?, current_page = ?, cm = ?, status = ?, rating = ?, review = ?, spine_image = ?
            WHERE id = ? AND user_id = ?
            """,
            (title, author, pages, current_page, cm, status, rating, review, spine_image, book_id, uid),
        )
        if status == "reading" and "current_page" in body and current_page != old_cp:
            conn.execute("UPDATE members SET bonus_coins = bonus_coins + 1 WHERE user_id = ?", (uid,))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.delete("/api/books/<int:book_id>")
def delete_book(book_id: int):
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    with get_db() as conn:
        conn.execute("DELETE FROM books WHERE id = ? AND user_id = ?", (book_id, uid))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/nudge")
def send_nudge():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    scope = str(body.get("scope", "user")).strip()
    if scope not in ("user", "group", "all"):
        return jsonify({"error": "잘못된 알림 대상이에요."}), 400
    target_uid = str(body.get("target_user_id", "")).strip()
    try:
        gid = int(body.get("group_id", 1))
    except (TypeError, ValueError):
        gid = 1
    message = str(body.get("message", "")).strip()[:120] or "📚 책 읽을 시간이에요! 오늘 한 챕터 어때요?"
    with get_db() as conn:
        sender = ensure_member(conn, uid, role)
        conn.execute(
            "INSERT INTO nudges (scope, group_id, target_user_id, sender_user_id, sender_name, message, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (scope, gid, target_uid, uid, sender["nickname"], message, int(time.time())),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/guestbook")
def add_guestbook():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    try:
        group_id = int(body.get("group_id", 1))
    except (TypeError, ValueError):
        group_id = 1
    target_uid = str(body.get("target_user_id", "")).strip()
    message = str(body.get("message", "")).strip()[:120]
    if not target_uid or not message:
        return jsonify({"error": "응원 메시지를 입력해 주세요."}), 400
    default_name = "은지" if role == "owner" else "독서친구"
    now = int(time.time())
    with get_db() as conn:
        me_row = ensure_member(conn, uid, default_name)
        target_row = conn.execute("SELECT user_id FROM members WHERE user_id = ?", (target_uid,)).fetchone()
        if target_row is None:
            return jsonify({"error": "대상을 찾을 수 없어요."}), 404
        conn.execute(
            """
            INSERT INTO guestbook (group_id, target_user_id, author_user_id, author_name, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (group_id, target_uid, uid, me_row["nickname"], message, now),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/groups")
def create_group():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    name = str(body.get("name", "")).strip()[:30]
    if not name:
        return jsonify({"error": "그룹 이름을 입력해 주세요."}), 400
    default_name = "은지" if role == "owner" else "새 독서친구"
    now = int(time.time())
    code = f"BK{abs(hash((name, uid, now))) % 10000:04d}"
    with get_db() as conn:
        ensure_member(conn, uid, default_name)
        cur = conn.execute(
            "INSERT INTO groups (name, code, created_by, created_at) VALUES (?, ?, ?, ?)",
            (name, code, uid, now),
        )
        gid = cur.lastrowid
        conn.execute(
            "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (?, ?, ?)",
            (gid, uid, now),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, "new_group_id": gid, **data})


@app.post("/api/groups/join")
def join_group():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    code = str(body.get("code", "")).strip().upper()
    if not code:
        return jsonify({"error": "그룹 초대 코드를 입력해 주세요."}), 400
    default_name = "은지" if role == "owner" else "새 독서친구"
    now = int(time.time())
    with get_db() as conn:
        ensure_member(conn, uid, default_name)
        grow = conn.execute("SELECT id FROM groups WHERE UPPER(code) = ?", (code,)).fetchone()
        if grow is None:
            return jsonify({"error": "해당 초대 코드의 그룹을 찾을 수 없어요."}), 404
        gid = grow["id"]
        conn.execute(
            "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (?, ?, ?)",
            (gid, uid, now),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, "joined_group_id": gid, **data})


@app.patch("/api/groups/<int:group_id>")
def rename_group(group_id: int):
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    body = request.get_json(silent=True) or {}
    name = str(body.get("name", "")).strip()[:30]
    if not name:
        return jsonify({"error": "그룹 이름을 입력해 주세요."}), 400
    with get_db() as conn:
        row = conn.execute("SELECT id FROM groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            return jsonify({"error": "그룹을 찾을 수 없어요."}), 404
        conn.execute("UPDATE groups SET name = ? WHERE id = ?", (name, group_id))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/groups/kick")
def kick_group_member():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    try:
        gid = int(body.get("group_id", 0))
    except (TypeError, ValueError):
        gid = 0
    target_uid = str(body.get("target_user_id", "")).strip()
    if not gid or not target_uid or target_uid == uid:
        return jsonify({"error": "내보낼 멤버를 확인해 주세요."}), 400
    with get_db() as conn:
        grow = conn.execute("SELECT created_by FROM groups WHERE id = ?", (gid,)).fetchone()
        if grow is None:
            return jsonify({"error": "그룹을 찾을 수 없어요."}), 404
        if role != "owner" and grow["created_by"] != uid:
            return jsonify({"error": "방장만 멤버를 내보낼 수 있어요."}), 403
        conn.execute(
            "DELETE FROM group_members WHERE group_id = ? AND user_id = ?",
            (gid, target_uid),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/groups/leave")
def leave_group():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    body = request.get_json(silent=True) or {}
    try:
        gid = int(body.get("group_id", 0))
    except (TypeError, ValueError):
        gid = 0
    with get_db() as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM group_memberships WHERE user_id = ?", (uid,)).fetchone()[0]
        if cnt <= 1:
            return jsonify({"error": "최소 1개의 그룹에는 속해 있어야 해요."}), 400
        conn.execute("DELETE FROM group_memberships WHERE group_id = ? AND user_id = ?", (gid, uid))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/shop/buy")
def buy_item():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    role = request.headers.get("X-User-Role", "owner")
    body = request.get_json(silent=True) or {}
    item_id = str(body.get("item_id", "")).strip()
    item = SHOP_MAP.get(item_id)
    if not item:
        return jsonify({"error": "존재하지 않는 아이템이에요."}), 404
    default_name = "은지" if role == "owner" else "새 독서친구"
    with get_db() as conn:
        m = ensure_member(conn, uid, default_name)
        try:
            owned = json.loads(m.get("owned_items") or "[]")
        except Exception:
            owned = []
        if item_id in owned:
            return jsonify({"error": "이미 가지고 있는 아이템이에요."}), 400
        done_rows = conn.execute(
            "SELECT pages FROM books WHERE user_id = ? AND status = 'done'", (uid,)
        ).fetchall()
        earned = sum(calc_book_coins(r["pages"]) for r in done_rows) + int(m.get("bonus_coins") or 0)
        spent = int(m.get("spent_coins") or 0)
        if earned - spent < item["price"]:
            return jsonify({"error": "코인이 부족해요! 책을 더 완독해 보세요."}), 400
        owned.append(item_id)
        try:
            equipped = json.loads(m.get("equipped") or "{}")
        except Exception:
            equipped = {}
        equipped[item["slot"]] = item_id
        conn.execute(
            "UPDATE members SET spent_coins = ?, owned_items = ?, equipped = ? WHERE user_id = ?",
            (spent + item["price"], json.dumps(owned), json.dumps(equipped), uid),
        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/shop/equip")
def equip_item():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    body = request.get_json(silent=True) or {}
    item_id = str(body.get("item_id", "")).strip()
    slot = str(body.get("slot", "")).strip()
    with get_db() as conn:
        row = conn.execute("SELECT * FROM members WHERE user_id = ?", (uid,)).fetchone()
        if row is None:
            return jsonify({"error": "사용자를 찾을 수 없어요."}), 404
        m = dict(row)
        try:
            owned = json.loads(m.get("owned_items") or "[]")
        except Exception:
            owned = []
        try:
            equipped = json.loads(m.get("equipped") or "{}")
        except Exception:
            equipped = {}
        if item_id == "":
            if slot in equipped:
                del equipped[slot]
        else:
            item = SHOP_MAP.get(item_id)
            if not item or item_id not in owned:
                return jsonify({"error": "보유하지 않은 아이템이에요."}), 400
            if equipped.get(item["slot"]) == item_id:
                del equipped[item["slot"]]
            else:
                equipped[item["slot"]] = item_id
        conn.execute("UPDATE members SET equipped = ? WHERE user_id = ?", (json.dumps(equipped), uid))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.get("/api/weather")
def get_weather():
    mode = "clear"
    label = "맑음"
    try:
        lat = float(request.args.get("lat", 37.5665))
        lon = float(request.args.get("lon", 126.9780))
    except Exception:
        lat, lon = 37.5665, 126.9780
    try:
        r = requests.get(
            f"https://api.open-meteo.com/v1/forecast?latitude={lat:.4f}&longitude={lon:.4f}&current=weather_code",
            timeout=3,
        )
        if r.ok:
            code = int(((r.json() or {}).get("current") or {}).get("weather_code", 0))
            if code in (71, 73, 75, 77, 85, 86):
                mode, label = "snow", "눈"
            elif code in (51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99):
                mode, label = "rain", "비"
            elif code in (1, 2, 3, 45, 48):
                mode, label = "clear", "흐림·맑음"
    except Exception:
        pass
    return jsonify({"ok": True, "mode": mode, "label": label})


@app.post("/api/ad_reward")
def ad_reward():
    init_db()
    uid = request.headers.get("X-User", "local-owner")
    with get_db() as conn:
        ensure_member(conn, uid)
        conn.execute("UPDATE members SET bonus_coins = bonus_coins + 10 WHERE user_id = ?", (uid,))
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "user_id": uid, **data})


@app.post("/api/seed_demo")
def seed_demo():
    init_db()
    now = int(time.time())
    demos = [
        ("demo-ladybug", "콩알", "첫 책 고르는 중! 🐞", None),
        ("demo-bee", "꿀벌", "오늘 30쪽 읽었어요 🐝", ("데미안", "헤르만 헤세", 280, 7.5, "#E9C46A", "지금의 나에게 꼭 필요했던 문장")),
        ("demo-whale", "하늘고래", "2m 돌파! 하늘 산책 중 🐳", ("토지 1", "박경리", 620, 205.0, "#457B9D", "긴 호흡으로 읽으니 여운이 남아요")),
        ("demo-hamster", "볼빵빵", "따뜻한 차랑 독서 타임 ☕", ("달러구트 꿈 백화점", "이미예", 300, 36.0, "#F4A261", "잠들기 전 읽기 딱 좋은 소설")),
        ("demo-cat", "치즈냥", "식빵 굽고 한 챕터 🐱", ("나미야 잡화점의 기적", "히가시노 게이고", 448, 78.0, "#E76F51", "편지 하나하나가 다 이어질 때 소름")),
        ("demo-shiba", "시바", "산책 대신 책탑 쌓기 🐕", ("사피엔스", "유발 하라리", 636, 93.0, "#8AB17D", "인류의 역사를 한눈에 보는 느낌")),
        ("demo-otter", "조약돌", "1m 넘었다! 야호 🦦", ("코스모스", "칼 세이건", 720, 102.0, "#2A9D8F", "밤하늘을 올려다보게 되는 책")),
        ("demo-penguin", "아장", "뒤뚱뒤뚱 독서실 출근 🐧", ("물고기는 존재하지 않는다", "룰루 밀러", 280, 130.0, "#6D597A", "예상치 못한 방향으로 흘러가서 재밌어요")),
        ("demo-panda", "만두", "느긋하게 완독 가보자고 🐼", ("총 균 쇠", "재레드 다이아몬드", 752, 152.0, "#B56576", "두껍지만 술술 읽혀요")),
    ]
    with get_db() as conn:
        for uid, nick, bio, book in demos:
            conn.execute(
                "INSERT OR IGNORE INTO members (user_id, nickname, bio, created_at) VALUES (?, ?, ?, ?)",
                (uid, nick, bio, now),
            )
            conn.execute(
                "UPDATE members SET nickname = ?, bio = ? WHERE user_id = ?",
                (nick, bio, uid),
            )
            conn.execute(
                "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (1, ?, ?)",
                (uid, now),
            )
            if book:
                title, author, pg, cm_val, color, review = book
                existing = conn.execute(
                    "SELECT id FROM books WHERE user_id = ? AND title = ?",
                    (uid, title),
                ).fetchone()
                if not existing:
                    conn.execute(
                        """
                        INSERT INTO books (user_id, title, author, pages, current_page, cm, status, color, review, start_date, end_date, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, 'done', ?, ?, '2026-12-01', '2026-12-14', ?)
                        """,
                        (uid, title, author, pg, pg, cm_val, color, review, now),
                    )
        extra_groups = [
            ("밤샘 북클럽", "NIGHT1", ["130550be-1e8f-4424-a896-b06cd6ab4298", "demo-whale", "demo-cat", "demo-shiba"]),
            ("주말 에세이 모임", "ESSAY2", ["demo-hamster", "demo-otter", "demo-penguin", "demo-panda"]),
            ("SF·판타지 탐험대", "SFCLUB", ["130550be-1e8f-4424-a896-b06cd6ab4298", "demo-otter", "demo-bee", "demo-ladybug"]),
        ]
        for gname, gcode, member_uids in extra_groups:
            grow = conn.execute("SELECT id FROM groups WHERE code = ?", (gcode,)).fetchone()
            if grow is None:
                cur = conn.execute(
                    "INSERT INTO groups (name, code, created_by, created_at) VALUES (?, ?, 'system', ?)",
                    (gname, gcode, now),
                )
                gid = cur.lastrowid
            else:
                gid = grow["id"]
            for muid in member_uids:
                conn.execute(
                    "INSERT OR IGNORE INTO members (user_id, nickname, bio, created_at) VALUES (?, ?, '함께 읽는 친구 📚', ?)",
                    (muid, "독서친구" if not muid.startswith("demo-") else muid.replace("demo-", ""), now),
                )
                conn.execute(
                    "INSERT OR IGNORE INTO group_memberships (group_id, user_id, joined_at) VALUES (?, ?, ?)",
                    (gid, muid, now),
                )
        demo_dates = {
            "모순": "2026-12-03",
            "어린 왕자": "2026-12-07",
            "불편한 편의점": "2026-12-11",
            "아몬드": "2026-12-14",
        }
        for b_title, d_str in demo_dates.items():
            conn.execute(
                "UPDATE books SET end_date = ? WHERE user_id = '130550be-1e8f-4424-a896-b06cd6ab4298' AND title = ? AND end_date = ''",
                (d_str, b_title),
            )
        demo_rows = conn.execute(
            "SELECT id, title, cover_image, spine_image FROM books WHERE user_id LIKE 'demo-%' AND (cover_image = '' OR spine_image = '')"
        ).fetchall()
        if demo_rows:
            from concurrent.futures import ThreadPoolExecutor
            def _lookup(row):
                try:
                    c = app.test_client()
                    resp = c.get(f"/api/book_search?q={urllib.parse.quote(row['title'])}")
                    items = (resp.get_json(silent=True) or {}).get("results") or []
                    best = next((it for it in items if it.get("cover_url") and it.get("spine_url")), items[0] if items else None)
                    return row["id"], row["cover_image"], row["spine_image"], best
                except Exception:
                    return row["id"], row["cover_image"], row["spine_image"], None
            with ThreadPoolExecutor(max_workers=8) as ex:
                for bid, cur_cov, cur_spn, best in ex.map(_lookup, demo_rows):
                    if best:
                        cov = cur_cov or best.get("cover_url") or ""
                        spn = cur_spn or best.get("spine_url") or ""
                        conn.execute(
                            "UPDATE books SET cover_image = ?, spine_image = ? WHERE id = ?",
                            (cov, spn, bid),
                        )
        conn.commit()
        data = build_lobby_data(conn)
    return jsonify({"ok": True, "count": len(data.get("members", [])), **data})

@app.post("/api/fix_covers")
def fix_covers():
    init_db()
    c_map = {
        "모순": "https://image.aladin.co.kr/product/2584/37/cover200/s392131969_1.jpg",
        "어린 왕자": "https://image.aladin.co.kr/product/40385/39/cover200/k912131704_1.jpg",
        "불편한 편의점": "https://image.aladin.co.kr/product/29045/74/cover200/k192836746_2.jpg",
        "아몬드": "https://image.aladin.co.kr/product/31893/32/cover200/k212833749_2.jpg",
    }
    s_map = {
        "모순": "https://image.yes24.com/goods/118579613/SIDE/XL",
        "어린 왕자": "https://image.yes24.com/goods/22818243/SIDE/XL",
        "불편한 편의점": "https://image.yes24.com/goods/99308021/SIDE/XL",
        "아몬드": "https://image.yes24.com/goods/41551151/SIDE/XL",
    }
    with get_db() as conn:
        for title, url in c_map.items():
            conn.execute("UPDATE books SET cover_image = ? WHERE title = ?", (url, title))
        for title, url in s_map.items():
            conn.execute("UPDATE books SET spine_image = ? WHERE title = ?", (url, title))
        conn.commit()
    return jsonify({"ok": True})


@app.get("/privacy")
def privacy_policy():
    return '''<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>북드럭 개인정보처리방침</title>
  <style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; max-width: 680px; margin: 0 auto; padding: 24px 18px; line-height: 1.6; color: #2b231d; background: #faf8f5; }
    h1 { font-size: 22px; font-weight: 800; margin-bottom: 8px; color: #e76f51; }
    h2 { font-size: 16px; font-weight: 700; margin-top: 24px; margin-bottom: 8px; border-bottom: 1.5px solid #ebdcd0; padding-bottom: 4px; }
    p, li { font-size: 14px; color: #55483e; }
    .card { background: #fff; border: 1.5px solid #e2d4c8; border-radius: 14px; padding: 18px; margin-top: 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }
  </style>
</head>
<body>
  <div class="card">
    <h1>📖 북드럭(BookDrug) 개인정보처리방침</h1>
    <p>북드럭(이하 "서비스")은 이용자의 개인정보를 소중히 다루며, 관련 법령을 준수합니다. 본 방침은 구글 플레이 스토어 앱 이용자에게 적용됩니다.</p>

    <h2>1. 수집하는 정보</h2>
    <ul>
      <li><strong>필수 정보:</strong> 기기 식별값(익명 고유 ID), 사용자가 직접 입력한 닉네임, 한 줄 소개</li>
      <li><strong>독서 활동 정보:</strong> 등록한 책 목록, 쪽수, 완독일, 한줄평, 쌓은 책 탑 높이 및 그룹 참여 내역</li>
      <li>서비스는 주민등록번호, 실명, 전화번호 등 민감한 개인정보를 수집하지 않습니다.</li>
    </ul>

    <h2>2. 정보의 이용 목적</h2>
    <ul>
      <li>독서 탑 쌓기, 책꽂이 표시, 그룹 대항전 랭킹 제공</li>
      <li>앱 내 캐릭터 꾸미기 코인 및 상점 아이템 관리</li>
      <li>보상형 광고 시청 확인 및 보상 지급</li>
    </ul>

    <h2>3. 보관 및 파기</h2>
    <p>이용자가 앱을 삭제하거나 탈퇴를 요청할 경우, 관련된 독서 기록 및 식별값은 지체 없이 안전하게 파기됩니다.</p>

    <h2>4. 문의처</h2>
    <p>서비스 이용 및 개인정보 관련 문의사항은 개발자 이메일(ojs3512@gmail.com)로 문의해 주시기 바랍니다.</p>
    <p style="font-size:12px; color:#8d7a6e; margin-top:16px;">시행일자: 2026년 12월 14일</p>
  </div>
</body>
</html>'''

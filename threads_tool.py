#!/usr/bin/env python3
"""🔍 스레드 수사 기록 카드 관리 스크립트 (data/threads.json).

골드박스 데이터(products.json)와는 완전히 별개입니다. 표준 라이브러리만 씁니다.

사용법
  # 1) 새 타래 카드 추가 (맨 앞에 붙음). card.json = 카드 1개(JSON 객체)
  python3 threads_tool.py add --input card.json

  # 2) 전체 검증만
  python3 threads_tool.py check

  # 3) 5일 지난 카드를 data/threads-archive.json 으로 이동
  python3 threads_tool.py archive
  # 3-1) 나이와 상관없이 특정 카드만 아카이브 (게시 실패·보류 정리 등)
  python3 threads_tool.py archive --id t-20261214-2

  # 4) 7일 지나 가격을 다시 실측해야 하는 상품 목록
  python3 threads_tool.py stale

  # 5) 재실측 결과 반영 (상품 번호는 1부터). checked_at 은 생략하면 지금 시각(KST)
  python3 threads_tool.py update --id t-20261203-1 --product 1 --price 13900 --rating 4.8 --reviews 3500
  python3 threads_tool.py update --id t-20261203-1 --product 2 --soldout
  python3 threads_tool.py update --id t-20261203-1 --product 2 --no-soldout --price 9900

카드 형식
  {
    "id": "t-20261203-1",          # t-날짜-그날 몇 번째 타래
    "date": "2026-12-03",
    "slot": "12시",
    "title": "타래 주제 한 줄 (5번 글에서 부르는 이름과 똑같이)",
    "thread_url": "https://www.threads.com/@pi_ddodam/post/...",
    "products": [                   # 1~3개
      {
        "name": "상품명",
        "price": 12900,             # 일반판매가 (쿠폰가 아님). 토스쇼핑 링크는 가격 미노출 시 생략 가능
        "rating": 4.8,
        "reviews": 3210,
        "checked_at": "2026-12-03 11:52",
        "link": "https://link.coupang.com/a/xxxx",   # 또는 토스쇼핑 쉐어링크 https://toss.shopping/_m/xxxx
        "image": "https://... 상품 이미지 주소",
        "soldout": false            # 선택. 품절이면 true → 카드에 '품절' 표시
      }
    ]
  }

카드 바로가기 주소: https://pi-pick.github.io/ddodam/#<id>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "threads.json"
ARCHIVE = HERE / "data" / "threads-archive.json"
KST = timezone(timedelta(hours=9))
PAGE = "https://pi-pick.github.io/ddodam/"

ID_RE = re.compile(r"^t-(\d{8})-(\d+)$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CHECKED_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
LINK_RE = re.compile(r"^(https://link\.coupang\.com/a/[A-Za-z0-9]+|https://toss\.shopping/_m/[A-Za-z0-9]+)$")
TOSS_LINK_RE = re.compile(r"^https://toss\.shopping/_m/[A-Za-z0-9]+$")
THREAD_RE = re.compile(r"^https://(www\.)?threads\.(net|com)/")
IMAGE_RE = re.compile(r"^(https://\S+|(\./)?assets/[A-Za-z0-9._/-]+\.(jpg|jpeg|png|webp))$", re.I)
# 건강기능식품·의료기기는 등록 금지 (발행 규칙 2번)
BANNED = ["건강기능식품", "영양제", "유산균", "프로바이오틱스", "비타민", "오메가3", "루테인", "홍삼", "콜라겐",
          "다이어트보조", "의료기기", "혈압계", "혈당", "체온계", "보청기", "마스크팩 의료", "저주파", "찜질기 의료"]

RECENT_DAYS = 5
RECHECK_DAYS = 7


def now_kst() -> datetime:
    return datetime.now(KST)


def die(msg: str) -> "None":
    print(f"[ERROR] {msg}", file=sys.stderr)
    sys.exit(1)


def load(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8") or "[]")
    except json.JSONDecodeError as e:
        die(f"{path.name} JSON 오류: {e}")
    if isinstance(data, dict) and isinstance(data.get("cards"), list):
        data = data["cards"]
    if not isinstance(data, list):
        die(f"{path.name} 는 카드 배열이어야 합니다.")
    return data


def save(path: Path, cards: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def validate(card: dict, where: str = "카드") -> list[str]:
    errs: list[str] = []
    if not isinstance(card, dict):
        return [f"{where}: 객체가 아닙니다."]
    cid = str(card.get("id", ""))
    m = ID_RE.match(cid)
    if not m:
        errs.append(f"{where}: id 형식은 t-YYYYMMDD-N 이어야 합니다 ({cid!r}).")
    date = str(card.get("date", ""))
    if not DATE_RE.match(date):
        errs.append(f"{where}: date 형식은 YYYY-MM-DD ({date!r}).")
    elif m and m.group(1) != date.replace("-", ""):
        errs.append(f"{where}: id 날짜({m.group(1)})와 date({date})가 다릅니다.")
    if not str(card.get("title", "")).strip():
        errs.append(f"{where}: title 이 비었습니다.")
    if not str(card.get("slot", "")).strip():
        errs.append(f"{where}: slot 이 비었습니다 (예: 12시).")
    turl = str(card.get("thread_url", ""))
    if not THREAD_RE.match(turl):
        errs.append(f"{where}: thread_url 은 스레드 1번 글 주소여야 합니다 ({turl!r}).")
    prods = card.get("products")
    if not isinstance(prods, list) or not 1 <= len(prods) <= 3:
        errs.append(f"{where}: products 는 1~3개여야 합니다.")
        return errs
    for i, p in enumerate(prods, 1):
        w = f"{where} 상품{i}"
        name = str(p.get("name", "")).strip()
        if not name:
            errs.append(f"{w}: name 이 비었습니다.")
        hit = [b for b in BANNED if b in name]
        if hit:
            errs.append(f"{w}: 건강기능식품·의료기기로 보이는 상품은 등록할 수 없습니다 (키워드: {', '.join(hit)}).")
        if not LINK_RE.match(str(p.get("link", ""))):
            errs.append(f"{w}: link 는 쿠팡 파트너스 단축 링크(https://link.coupang.com/a/...) 또는 토스쇼핑 쉐어링크(https://toss.shopping/_m/...)여야 합니다.")
        if isinstance(p.get("price"), int) and p["price"] > 0:
            pass
        elif TOSS_LINK_RE.match(str(p.get("link", ""))):
            pass  # 토스쇼핑은 웹에 가격을 노출하지 않아 price 를 비워 둘 수 있음(카드에는 '가격은 토스 앱에서 확인')
        else:
            errs.append(f"{w}: price 는 일반판매가(원, 정수)여야 합니다.")
        r = p.get("rating")
        if not isinstance(r, (int, float)) or not 0 < r <= 5:
            errs.append(f"{w}: rating 은 0~5 사이 숫자여야 합니다.")
        if not isinstance(p.get("reviews"), int) or p["reviews"] < 0:
            errs.append(f"{w}: reviews 는 정수여야 합니다.")
        if not CHECKED_RE.match(str(p.get("checked_at", ""))):
            errs.append(f"{w}: checked_at 형식은 'YYYY-MM-DD HH:MM' 입니다.")
        img = str(p.get("image", ""))
        if img and not IMAGE_RE.match(img):
            errs.append(f"{w}: image 는 https 주소 또는 assets/ 경로여야 합니다.")
        if "soldout" in p and not isinstance(p["soldout"], bool):
            errs.append(f"{w}: soldout 은 true/false 입니다.")
    return errs


def cmd_check(_: argparse.Namespace) -> int:
    total = 0
    for path in (DATA, ARCHIVE):
        cards = load(path)
        ids = [c.get("id") for c in cards]
        dup = {x for x in ids if ids.count(x) > 1}
        errs = [e for i, c in enumerate(cards) for e in validate(c, f"{path.name}[{i}] {c.get('id', '')}")]
        if dup:
            errs.append(f"{path.name}: 중복 id {sorted(dup)}")
        for e in errs:
            print("[ERROR]", e)
        total += len(errs)
        print(f"[{'OK' if not errs else 'FAIL'}] {path.name}: 카드 {len(cards)}개")
    return 1 if total else 0


def cmd_add(a: argparse.Namespace) -> int:
    try:
        card = json.loads(Path(a.input).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        die(f"입력 파일을 읽지 못했습니다: {e}")
    errs = validate(card)
    if errs:
        for e in errs:
            print("[ERROR]", e)
        return 1
    cards = load(DATA)
    if any(c.get("id") == card["id"] for c in cards + load(ARCHIVE)):
        die(f"이미 있는 id 입니다: {card['id']}")
    cards.insert(0, card)
    save(DATA, cards)
    print(f"[OK] {card['id']} 추가 완료 (상품 {len(card['products'])}개). 총 {len(cards)}개")
    print(f"     카드 주소: {PAGE}#{card['id']}")
    print("     커밋 후 페이지에서 카드가 보이는지, 링크가 열리는지 확인한 다음에 1~5번 글을 발행하세요.")
    return 0


def card_date(c: dict) -> datetime:
    return datetime.strptime(c["date"], "%Y-%m-%d").replace(tzinfo=KST)


def cmd_archive(a: argparse.Namespace) -> int:
    today = now_kst().replace(hour=0, minute=0, second=0, microsecond=0)
    cards, old = load(DATA), load(ARCHIVE)
    ids = list(getattr(a, "id", None) or [])
    keep, move, found = [], [], set()
    for c in cards:
        cid = c.get("id")
        if ids:
            # 특정 카드만: 나이와 상관없이 지정한 카드를 옮긴다.
            if cid in ids:
                found.add(cid)
                move.append(c)
            else:
                keep.append(c)
        elif (today - card_date(c)).days >= RECENT_DAYS:
            move.append(c)
        else:
            keep.append(c)
    missing = [i for i in ids if i not in found]
    if missing:
        die(f"data/threads.json 에 없는 id 입니다: {', '.join(missing)}")
    if not move:
        print("[OK] 옮길 카드가 없습니다.")
        return 0
    archived = sorted(move + old, key=lambda c: (c["date"], c["id"]), reverse=True)
    save(DATA, keep)
    save(ARCHIVE, archived)
    print(f"[OK] {len(move)}개를 archive 로 이동: {', '.join(c['id'] for c in move)}")
    return 0


def cmd_stale(_: argparse.Namespace) -> int:
    now = now_kst()
    rows = []
    for c in load(DATA):
        if (now - card_date(c)).days < RECHECK_DAYS:
            continue
        for i, p in enumerate(c["products"], 1):
            try:
                checked = datetime.strptime(p["checked_at"], "%Y-%m-%d %H:%M").replace(tzinfo=KST)
            except (KeyError, ValueError):
                checked = card_date(c)
            if (now - checked).days >= RECHECK_DAYS:
                rows.append((c["id"], i, p.get("name", ""), p.get("checked_at", ""), p.get("link", "")))
    if not rows:
        print("[OK] 다시 실측할 상품이 없습니다.")
        return 0
    print(f"다시 실측할 상품 {len(rows)}개 (7일 경과):")
    for cid, i, name, checked, link in rows:
        print(f"  - {cid} 상품{i}: {name} (마지막 확인 {checked}) {link}")
    return 0


def cmd_update(a: argparse.Namespace) -> int:
    cards = load(DATA)
    card = next((c for c in cards if c.get("id") == a.id), None)
    if card is None:
        die(f"data/threads.json 에 {a.id} 가 없습니다.")
    if not 1 <= a.product <= len(card["products"]):
        die(f"상품 번호는 1~{len(card['products'])} 입니다.")
    p = card["products"][a.product - 1]
    if a.price is not None:
        p["price"] = a.price
    if a.rating is not None:
        p["rating"] = a.rating
    if a.reviews is not None:
        p["reviews"] = a.reviews
    if a.soldout is not None:
        p["soldout"] = a.soldout
    p["checked_at"] = a.checked_at or now_kst().strftime("%Y-%m-%d %H:%M")
    errs = validate(card)
    if errs:
        for e in errs:
            print("[ERROR]", e)
        return 1
    save(DATA, cards)
    print(f"[OK] {a.id} 상품{a.product} 갱신: {json.dumps(p, ensure_ascii=False)}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="🔍 스레드 수사 기록 카드 관리")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add", help="새 카드를 맨 앞에 추가")
    s.add_argument("--input", required=True, help="카드 1개가 담긴 JSON 파일")
    s.set_defaults(fn=cmd_add)
    sub.add_parser("check", help="전체 검증").set_defaults(fn=cmd_check)
    ar = sub.add_parser("archive", help="5일 지난 카드를 archive 로 이동 (--id 로 특정 카드만)")
    ar.add_argument("--id", action="append", help="이 카드만 아카이브 (여러 번 지정 가능). 생략하면 5일 지난 카드를 모두 이동")
    ar.set_defaults(fn=cmd_archive)
    sub.add_parser("stale", help="7일 지나 재실측할 상품 목록").set_defaults(fn=cmd_stale)
    u = sub.add_parser("update", help="재실측 결과 반영")
    u.add_argument("--id", required=True)
    u.add_argument("--product", type=int, required=True, help="1부터 시작")
    u.add_argument("--price", type=int)
    u.add_argument("--rating", type=float)
    u.add_argument("--reviews", type=int)
    g = u.add_mutually_exclusive_group()
    g.add_argument("--soldout", dest="soldout", action="store_true", default=None)
    g.add_argument("--no-soldout", dest="soldout", action="store_false")
    u.add_argument("--checked-at", help="'YYYY-MM-DD HH:MM' (생략 시 지금, KST)")
    u.set_defaults(fn=cmd_update)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

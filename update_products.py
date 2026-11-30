#!/usr/bin/env python3
"""오늘의 또담 추천템(products.json) 갱신 스크립트.

index.html 은 `products.json` 을 fetch 해서 카드를 그립니다. 이 스크립트는
1) 새 상품 목록을 검증해 `products.json` 을 쓰고,
2) index.html 안의 비상용 사본(`#fallback-data` 스크립트 블록)을 같은 내용으로 맞춥니다.

사용 예
    # 1) 현재 products.json 검증만
    python3 update_products.py --check

    # 2) 새 목록으로 교체 (파일 = products.json 과 같은 형식, 또는 상품 배열만)
    python3 update_products.py --input new_products.json

    # 3) 기준일 직접 지정 (기본: 한국 시간 오늘)
    python3 update_products.py --input new_products.json --date 2026-12-01

상품 한 건의 형식
    {"rank": 1, "emoji": "🧴", "name": "상품명", "price": 16740,
     "original_price": 36000, "discount": 53, "reviews": 63595,
     "badge": "골드박스", "url": "https://link.coupang.com/a/xxxx",
     "image": "assets/thumb-1.jpg"}

필수: name, url(쿠팡 파트너스 단축 링크)
선택: price(원, 숫자), original_price, discount(%), reviews, badge, emoji, rank,
      image(사이트 안의 로컬 썸네일 경로, 예: assets/thumb-1.jpg — 없으면 이모지로 표시)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRODUCTS = HERE / "products.json"
INDEX = HERE / "index.html"

NOTICE = (
    "이 포스팅은 쿠팡 파트너스 활동의 일환으로, "
    "이에 따른 일정액의 수수료를 제공받습니다."
)
URL_RE = re.compile(r"^https://link\.coupang\.com/a/[A-Za-z0-9]+$")
IMAGE_RE = re.compile(r"^(?:\./)?assets/[A-Za-z0-9._-]+\.(?:jpg|jpeg|png|webp)$", re.I)
KST = timezone(timedelta(hours=9))
FALLBACK_RE = re.compile(
    r'(<script type="application/json" id="fallback-data">)(.*?)(</script>)',
    re.S,
)
DEFAULT_EMOJI = ["🧴", "🔥", "🍳", "💄", "✨", "🍊"]


def today_kst() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d")


def die(msg: str) -> "NoReturn":
    print(f"[ERROR] {msg}", file=sys.stderr)
    sys.exit(1)


def load_payload(path: Path) -> dict:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"파일이 없습니다: {path}")
    except json.JSONDecodeError as e:
        die(f"JSON 형식 오류({path}): {e}")

    if isinstance(raw, list):
        return {"products": raw}
    if isinstance(raw, dict):
        return raw
    die("최상위는 객체 또는 상품 배열이어야 합니다.")


def normalize(payload: dict, date: str | None) -> dict:
    items = payload.get("products")
    if not isinstance(items, list):
        die("products 키에 상품 배열이 필요합니다.")
    if not items:
        die("상품이 0건입니다.")
    if len(items) > 12:
        die(f"상품이 너무 많습니다({len(items)}건). 최대 12건까지 권장합니다.")

    out = []
    errors = []
    for i, p in enumerate(items):
        where = f"{i + 1}번째 상품"
        if not isinstance(p, dict):
            errors.append(f"{where}: 객체가 아닙니다")
            continue
        name = str(p.get("name") or "").strip()
        url = str(p.get("url") or "").strip()
        if not name:
            errors.append(f"{where}: name 이 비었습니다")
        if not URL_RE.match(url):
            errors.append(f"{where}: url 이 쿠팡 파트너스 단축 링크 형식이 아닙니다 ({url or '없음'})")

        def as_int(key: str) -> int | None:
            v = p.get(key)
            if v in (None, ""):
                return None
            try:
                n = int(round(float(str(v).replace(",", "").replace("원", "").strip())))
            except (TypeError, ValueError):
                errors.append(f"{where}: {key} 값이 숫자가 아닙니다 ({v!r})")
                return None
            if n < 0:
                errors.append(f"{where}: {key} 가 음수입니다")
                return None
            return n or None

        image = str(p.get("image") or "").strip()
        if image and not IMAGE_RE.match(image):
            errors.append(
                f"{where}: image 는 사이트 안의 로컬 경로여야 합니다 "
                f"(예: assets/thumb-1.jpg) — {image}"
            )
            image = ""

        price = as_int("price")
        original = as_int("original_price")
        discount = as_int("discount")
        reviews = as_int("reviews")

        if price and original and original < price:
            errors.append(f"{where}: original_price 가 price 보다 작습니다")
        if not discount and price and original and original > price:
            discount = int(round((original - price) / original * 100))

        item = {
            "rank": as_int("rank") or i + 1,
            "emoji": str(p.get("emoji") or DEFAULT_EMOJI[i % len(DEFAULT_EMOJI)]).strip(),
            "name": name,
            "price": price or 0,
            "original_price": original or 0,
            "discount": discount or 0,
            "reviews": reviews or 0,
            "badge": str(p.get("badge") or "").strip(),
            "url": url,
        }
        if image:
            item["image"] = image
            if not (HERE / image.replace("./", "")).is_file():
                print(f"[WARN] {where}: 이미지 파일이 아직 없습니다 — {image}")
        out.append(item)

    if errors:
        for e in errors:
            print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)

    out.sort(key=lambda x: x["rank"])
    seen = set()
    for item in out:
        if item["url"] in seen:
            die(f"단축 링크가 중복됩니다: {item['url']}")
        seen.add(item["url"])

    return {
        "updated_at": date or str(payload.get("updated_at") or today_kst()),
        "notice": NOTICE,
        "products": out,
    }


def dump(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def sync_index(data: dict) -> None:
    if not INDEX.exists():
        print(f"[WARN] index.html 이 없어 비상용 사본은 건너뜁니다: {INDEX}")
        return
    html = INDEX.read_text(encoding="utf-8")
    if not FALLBACK_RE.search(html):
        print("[WARN] index.html 에 #fallback-data 블록이 없어 비상용 사본을 맞추지 못했습니다.")
        return
    inline = json.dumps(data, ensure_ascii=False, indent=2)
    inline = "\n".join(
        (line if line.strip() in ("{", "}") else "  " + line) for line in inline.splitlines()
    )
    html = FALLBACK_RE.sub(lambda m: m.group(1) + "\n" + inline + "\n" + m.group(3), html)
    INDEX.write_text(html, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="또담 추천템(products.json) 갱신")
    ap.add_argument("--input", type=Path, help="새 상품 JSON 경로 (없으면 products.json 자체를 검증/정규화)")
    ap.add_argument("--date", help="기준일 YYYY-MM-DD (기본: 한국 시간 오늘)")
    ap.add_argument("--check", action="store_true", help="검증만 하고 파일은 쓰지 않습니다")
    ap.add_argument("--no-index-sync", action="store_true", help="index.html 비상용 사본 동기화 생략")
    args = ap.parse_args()

    if args.date and not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        die("--date 는 YYYY-MM-DD 형식이어야 합니다.")

    src = args.input or PRODUCTS
    data = normalize(load_payload(src), args.date)

    if args.check:
        print(f"[OK] {src.name}: 상품 {len(data['products'])}건, 기준일 {data['updated_at']}")
        for p in data["products"]:
            price = f"{p['price']:,}원" if p["price"] else "가격 미입력"
            thumb = p.get("image") or "이모지"
            print(f"  {p['rank']}. {p['emoji']} {p['name']} — {p['discount'] or '-'}% {price} [{thumb}] {p['url']}")
        return 0

    PRODUCTS.write_text(dump(data), encoding="utf-8")
    if not args.no_index_sync:
        sync_index(data)

    print(f"[OK] products.json 저장 완료 — 상품 {len(data['products'])}건, 기준일 {data['updated_at']}")
    if not args.no_index_sync:
        print("[OK] index.html 비상용 사본 동기화 완료")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

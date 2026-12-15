# 장바구니 탐정 또담 · 프로필 링크 페이지

`@pi_ddodam` 의 링크인바이오(리틀리 대체) 정적 페이지입니다. 빌드 도구 없이 GitHub Pages 로 바로 서빙됩니다.

- 라이브: `https://pi-pick.github.io/ddodam/` (저장소 `pi-pick/ddodam`)
- 구성: `index.html` (디자인·렌더링) · `products.json` (오늘의 추천템 데이터) · `assets/` (프로필·아바타·파비콘·제품 썸네일) · `update_products.py` (데이터 갱신 스크립트)

## 제품 사진 썸네일 (`assets/thumb-N.jpg`)

- 추천템 카드 왼쪽 아이콘은 `image` 가 있으면 제품 사진, 없으면 `emoji` 입니다. 사진은 300×300 JPEG 로 `assets/thumb-1.jpg` ~ `thumb-6.jpg` 에 둡니다.
- 사진은 쿠팡 상품 페이지의 대표 이미지를 받아 흰 배경에 합성·정사각 크롭·리사이즈해 저장합니다(외부 URL 직접 링크 금지).
- **상품을 새로 담을 때**: `thumb-N.jpg` 는 슬롯이 아니라 그 상품의 사진입니다. 새 상품에는 새 사진을 넣거나(같은 파일명으로 교체) `image` 를 아예 빼서 이모지로 표시하세요. 사진과 상품이 어긋나면 안 됩니다.

## 매일 아침 추천템 갱신 (07:10 골드박스 리셋 직후)

1. 오늘 노출할 상품 6종을 `new_products.json` 으로 정리합니다.

   ```json
   {
     "updated_at": "2026-12-01",
     "products": [
       {
         "rank": 1,
         "emoji": "🧴",
         "name": "상품명 그대로",
         "price": 16740,
         "original_price": 36000,
         "discount": 53,
         "reviews": 63595,
         "badge": "골드박스",
         "url": "https://link.coupang.com/a/xxxxxxx"
       }
     ]
   }
   ```

   - 필수: `name`, `url` (쿠팡 파트너스 단축 링크 `https://link.coupang.com/a/…`)
   - 선택: `price`, `original_price`, `discount`, `reviews`, `badge`(골드박스/인기특가), `emoji`, `rank`, `image`
   - `image` 는 사이트 안의 로컬 썸네일 경로(`assets/thumb-1.jpg` 등)만 받습니다. 외부 URL 은 검증에서 거부됩니다(쿠팡 CDN 핫링크 차단 방지). `image` 가 없거나 파일을 못 읽으면 카드는 자동으로 `emoji` 로 돌아갑니다.
   - `discount` 를 비우면 `original_price` 와 `price` 로 자동 계산합니다.
   - 가격은 반드시 **비로그인 일반판매가** 기준으로 적습니다(계정 쿠폰가 금지 — 리틀리 시절 겪은 왜곡 주의).

2. 검증 후 반영합니다.

   ```bash
   python3 update_products.py --check --input new_products.json   # 검증만
   python3 update_products.py --input new_products.json           # products.json + index.html 비상용 사본 갱신
   git add products.json index.html && git commit -m "chore: 오늘의 또담 추천템 갱신 (YYYY-MM-DD)" && git push
   ```

   `--date` 로 기준일을 직접 지정할 수 있고, 생략하면 한국 시간 오늘 날짜가 들어갑니다.
   상품은 1~12건까지 허용하며, 단축 링크 중복은 거부됩니다.

3. 페이지는 `products.json` 을 `cache:no-store` 로 fetch 하므로 Pages 빌드(수십 초~1분) 후 바로 새 카드가 보입니다. fetch 실패 시를 대비해 `index.html` 안 `#fallback-data` 블록에 같은 데이터가 사본으로 들어가고, 스크립트가 항상 이 사본도 함께 맞춥니다.

## 구조 메모

- 페이지 순서: **프로필(소개·뱃지·✉️ 비즈니스 문의 버튼) → 🔥 오늘의 또담 추천템(공정위 고지문 포함) → 주요 채널 5종 → 푸터**. 방문자가 첫 화면에서 오늘의 추천템을 바로 볼 수 있도록 추천템을 채널 링크보다 위에 둡니다.
- `✉️ 비즈니스 문의` 버튼은 프로필 뱃지 바로 아래 `.inquiry` 필 버튼 1개이며 `mailto:ws01corp@gmail.com?subject=[장바구니 탐정 또담] 비즈니스/협업 문의`(subject 는 URL 인코딩)로 연결됩니다. 디자인 통일을 위해 버튼은 1개만 두고 별도 연락처 텍스트는 넣지 않습니다.
- `products.json` 이 유일한 원본입니다. 상품을 손으로 고칠 때는 `index.html` 의 `#fallback-data` 까지 같이 바꾸거나, `update_products.py --check` 로 먼저 검증하세요.
- 공정위 문구는 `index.html` 의 `.notice`(추천템 상단)와 푸터에 고정으로 들어 있습니다. `products.json` 의 `notice` 값은 상단 문구를 덮어쓰는 용도입니다.
- 모든 상품 링크에 `rel="noopener noreferrer sponsored"` 가 붙습니다.
- 개인정보(실명·연락처·주소)는 넣지 않습니다. 예외는 유진 님이 직접 지정한 비즈니스 문의용 메일 주소(`ws01corp@gmail.com`) 하나뿐입니다.

## 주소 메모

2026-12-01 저장소 이름을 `ddodam` 으로 바꾸면서 라이브 주소가 `https://pi-pick.github.io/ddodam/` 입니다. `index.html` 의 절대 URL 4곳(canonical, og:url, og:image, twitter:image)과 '또담 무료 프롬프트 자료실' 버튼(`https://pi-pick.github.io/ddodam-prompts/`)이 이 주소를 씁니다. 저장소 이름을 또 바꾸면 같은 5곳을 함께 고칩니다.

```bash
sed -i 's#pi-pick.github.io/ddodam/#pi-pick.github.io/<새이름>/#g' index.html
```

## 배포

Settings → Pages → Source: *Deploy from a branch*, Branch: `main` / `/ (root)`.
`.nojekyll` 이 있어 Jekyll 처리를 건너뜁니다.


## 🔍 스레드 수사 기록 (파트너스 타래 카드)

골드박스 "오늘의 또담 추천템"(`products.json`, 매일 07시 갱신)과 별개로, 스레드 파트너스 타래 1개 = 카드 1장을 `data/threads.json`에 쌓습니다. 페이지에서는 골드박스 목록 아래 "🔍 스레드 수사 기록" 섹션에 최근 5일 치만 보이고, 카드마다 `https://pi-pick.github.io/ddodam/#<id>` 주소로 바로 갈 수 있습니다. 섹션 맨 위 공정위 문구는 `products.json`의 `notice`(페이지 상단 문구)를 그대로 씁니다. 카드에 토스쇼핑 쉐어링크 상품이 하나라도 있으면 토스 공정위 문구도 함께 표시됩니다.

발행 순서 (반드시 이 순서대로)
1. 1~4번 글 원고 확정
2. 타래 주제와 직접 이어지는 상품 1~3개 선택 (골드박스 상품이 아니어도 됨, 건강기능식품·의료기기 제외)
3. 상품 페이지에서 일반판매가·평점·리뷰 수를 실측하고 확인 시각 기록
4. 쿠팡 파트너스 단축 링크 생성
5. `python3 threads_tool.py add --input card.json` → `data/threads.json` 맨 앞에 추가 → 커밋
6. 페이지에서 카드가 보이는지, 링크가 열리는지 확인 (확인 전에는 다음 단계 금지)
7. 1~4번 글 발행 → 5번 클릭 유도글 발행 (쿠팡 링크 금지, 카드 주소 `pi-pick.github.io/ddodam/#<id>`는 가능, 1~3문장, 카드 제목과 같은 이름)

카드 형식과 명령어는 `threads_tool.py` 맨 위 설명을 보세요.
- `check`: 전체 검증 / `archive`: 5일 지난 카드를 `data/threads-archive.json`으로 이동 (`--id <카드ID>`를 주면 나이와 상관없이 그 카드만 이동)
- `stale`: 7일 지나 다시 실측할 상품 목록 / `update`: 재실측 가격·평점·리뷰·품절(`--soldout`) 반영
- 상품 `link` 는 쿠팡(`https://link.coupang.com/a/…`) 또는 토스쇼핑 쉐어링크(`https://toss.shopping/_m/…`). 토스쇼핑은 웹에 가격을 노출하지 않아 토스 링크 상품은 `price` 를 비워도 됩니다.


## 🛒 오늘의 토스 특가 (`data/toss.json`)

"🔍 스레드 수사 기록" 아래·"또담 판정 기준" 위에 `#toss-deals` 섹션이 있습니다. `data/toss.json`을 fetch 해서 골드박스와 같은 카드 디자인으로 그립니다.

```json
{
  "updated_at": "2026-12-09",
  "notice": "이 포스팅은 토스쇼핑 쉐어링크 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.",
  "price_note": "가격은 토스 앱에서 확인",
  "products": [
    { "rank": 1, "name": "상품명", "url": "https://toss.shopping/_m/xxxxxxxx", "image": "assets/toss-1.jpg",
      "rating": 4.9, "reviews": 29839, "fee": "3%", "price": null, "checked_at": "2026-12-09 14:40" }
  ]
}
```

- 발급: `sharelink.toss.im` 로그인(ws01corp@gmail.com) → 링크 › 추천 링크/상품 조회 → `링크 발급` → 클립보드에 **공정위 문구+상품명+링크**가 복사됩니다. 링크 복사 버튼은 링크 관리에서 다시 누를 수 있습니다(삭제 기능 없음).
- **토스쇼핑은 웹에 가격을 표시하지 않습니다**(카드·상세·`toss.shopping` 상품 페이지 모두 `앱에서 가격 보기`). 그래서 `price` 는 비우고 `price_note` 로 안내합니다. 가격을 알게 되면 `price` 만 채우면 됩니다.
- 이미지는 `assets/toss-N.jpg` (300×300 JPEG). 외부 URL 직접 링크 대신 로컬 저장. 상품이 바뀌면 그 상품 사진으로 교체해야 합니다.

# 단가연구소 · doridoos 공식 링크허브 (`pick.doridoos.store`)

`doridoos`(단가연구소)가 비교한 상품·호텔을 **번호(01, 02…) 하나로 바로 펼쳐 보는** 정적 웹앱입니다.
인포크링크·리틀리 같은 링크 페이지지만, 번호를 누르면 **비교표 + 최저가 링크 + 공정위 대가성 문구**가 한 번에 열립니다.

- 기술: 정적 HTML/CSS/JS + JSON 1개. 빌드 없음, 프레임워크 없음, 의존성 없음.
- 데이터: **`data/items.json`** 하나만 고치고 push하면 사이트가 바로 바뀝니다.
- 딥링크: `https://pick.doridoos.store/#01`, `https://pick.doridoos.store/#02` → 해당 비교표가 자동으로 펼쳐져 맨 위로 올라옵니다.

## 파일 구조

```
index.html              헤더·검색·필터·목록 틀 (내용은 JS가 items.json으로 그림)
assets/styles.css       모바일 우선 디자인 (390px 기준, 다크/라이트 자동 + 수동 토글)
assets/app.js           검색·필터·아코디언·해시 딥링크·정렬 렌더링
assets/logo.png 등      D+₩ 로고·파비콘·OG 이미지
data/items.json         ★ 모든 콘텐츠 데이터 (시리즈 목록)
_headers                Cloudflare Pages 캐시/보안 헤더 (data는 no-cache)
robots.txt, sitemap.xml
scripts/validate_items.py  items.json 형식 검증 (push 전 실행)
scripts/screenshot.py      로컬 서버 + Playwright로 390px 스크린샷
```

## 새 호수(03, 04 … 10) 추가하는 법

1. `data/items.json`의 `items` 배열에서 해당 번호 항목을 바꾸거나 새 객체를 추가합니다.
   - 준비 중 항목(`"status": "coming"`)은 그대로 두고 `"status": "published"`로 바꾸면서 내용을 채우면 됩니다.
2. `python3 scripts/validate_items.py` → `✓ 검증 통과` 확인.
3. commit → `main`에 push. (Cloudflare Pages가 연결돼 있으면 1분 내 자동 반영)
4. 끝. HTML·CSS·JS는 고칠 필요 없습니다.

> 01·02호의 실제 링크·가격은 `work/affiliate-hub/a1-links.json`, `b1-links.json`(2026-12-30 기준)에서 옮겼습니다.
> **수수료율·예상 수익(`commissionPct`, `expectedRevenue`)은 내부 지표라 공개 페이지에 넣지 않습니다.** (검증 스크립트가 차단)

### 상품(생활·단가 / 건강·가전) 항목 서식

```json
{
  "id": "04",
  "category": "living",
  "status": "published",
  "type": "product",
  "title": "키친타올 3겹 60롤 단가 비교",
  "headline": "1m당 24원 vs 51원",
  "subtitle": "한 줄로 비교하는 제목 아래 한 줄 설명",
  "summary": "검색 결과·준비 중 카드에 보이는 한두 문장.",
  "keywords": ["키친타올", "단가", "60롤"],
  "checkedAt": "2027-01-02",
  "unitLabel": "1m당",
  "unitSuffix": "m",
  "disclosure": "이 포스팅은 네이버 쇼핑 커넥트 활동의 일환으로, 판매 발생 시 수수료를 제공받습니다.",
  "offers": [
    {
      "name": "상품 전체 이름 (네이버 쇼핑 그대로)",
      "shortName": "접힌 카드에 보일 짧은 이름",
      "brand": "판매처·브랜드",
      "spec": "60롤",
      "price": 22900,
      "listPrice": 39900,
      "discountPct": 42,
      "unitValue": 24,
      "rating": 4.85,
      "reviews": 1200,
      "note": "한 줄 메모",
      "badge": "1m당 최저가",
      "url": "https://naver.me/XXXX"
    }
  ],
  "notes": ["참고 문장 1", "참고 문장 2"],
  "blog": {
    "label": "블로그 전체 비교표 보기",
    "title": "네이버 블로그 글 제목",
    "url": "https://m.blog.naver.com/dudoski/000000000000",
    "publishedAt": "2027-01-02"
  }
}
```

- `offers`는 **단가(unitValue) 오름차순**으로 넣습니다. 첫 번째(또는 `badge`가 있는 항목)가 파란 강조 카드가 됩니다.
- `unitLabel`(예: `1알당`)은 큰 가격 위 캡션, `unitSuffix`(예: `알`)는 접힌 카드의 `286원/알` 표시에 쓰입니다.
- `headline`은 제목 아래 파란 한 줄(예: `286원 vs 630원`).
- **제휴 채널 배지**: 상품 offer에 `"channel": "coupang"`(쿠팡 로켓배송) 또는 `"channel": "naver"`(네이버 쇼핑 커넥트)를 넣으면 바로가기 버튼 위에 채널 배지가 붙습니다(11호부터). 값이 없으면 배지 없이 기존대로 표시됩니다.
- **제휴 고지 2종 이상**: 한 항목에 쿠팡 파트너스·네이버 커넥트처럼 여러 제휴 채널이 섮였으면 `disclosure` 대신 `"disclosures": ["쿠팡 파트너스 원문", "네이버 쇼핑 커넥트 원문"]` 배열로 넣습니다(펼침 맨 위에 줄바꿈으로 모두 표시). 검증 스크립트는 둘 다 허용합니다.

### 호텔(여행·호텔) 항목 서식

```json
{
  "id": "05",
  "category": "travel",
  "status": "published",
  "type": "hotel",
  "title": "후쿠오카 역세권 호텔 4곳",
  "headline": "7.2만 vs 14.8만",
  "subtitle": "하카타·텐진 1박 가성비 비교",
  "summary": "…",
  "keywords": ["후쿠오카", "호텔", "하카타"],
  "checkedAt": "2027-01-05",
  "unitLabel": "1박 최저가",
  "priceCondition": "2/10(화)~11(수) · 성인 2인 · 세금 포함",
  "disclosure": "이 포스팅은 네이버 여행 커넥트 활동의 일환으로, 예약 발생 시 수수료를 제공받습니다.",
  "offers": [
    {
      "name": "호텔 이름",
      "nameEn": "Hotel Name",
      "shortName": "접힌 카드용 짧은 이름",
      "stars": 4,
      "area": "하카타역 앞",
      "station": "하카타역 도보 3분",
      "stationSub": "텐진역 도보 8분",
      "price": 72000,
      "freeCancelPrice": 78000,
      "freeCancelDeadline": "2027-02-08 23:59",
      "breakfastPrice": 95000,
      "rating": 8.7,
      "naverRating": "4.6/5",
      "naverReviews": 210,
      "note": "한 줄 특징",
      "badge": "1박 최저가",
      "url": "https://naver.me/XXXX"
    }
  ],
  "notes": ["가격 조건·변동 안내"],
  "blog": { "label": "블로그 전체 비교표 보기", "title": "…", "url": "https://m.blog.naver.com/dudoski/…" }
}
```

### 준비 중 카드(호수 예약)

```json
{ "id": "03", "category": "health", "status": "coming", "title": "오메가3 1,000mg당 단가 비교",
  "headline": "준비 중", "summary": "…", "keywords": ["오메가3"], "offers": [] }
```

## 카테고리

`data/items.json`의 `categories`에 정의: `all`(전체) · `living`(생활·단가) · `season`(계절·시즌, 11호부터) · `travel`(여행·호텔) · `health`(건강·가전) · `tech`(디지털·테크).
카테고리를 새로 만들려면 `categories`에 `{"id":"…","label":"…"}`를 추가하고 해당 item의 `category`를 맞추면 됩니다.

## 검색

- `01` → 번호
- `세제`, `퍼실` → 키워드·상품명
- `오사카`, `난바` → 지역·호텔명
- 여러 단어는 공백으로 구분하면 **모두 포함(AND)** 만 표시됩니다.

## 공정위(경제적 이해관계) 표시

- 펼친 영역 **맨 위**에 각 아이템의 `disclosure` 문구를 `제휴 안내` 배지와 함께 표시합니다.
- 모든 제휴 링크는 `rel="noopener noreferrer sponsored"` + 새 창으로 엽니다.
- 문구는 네이버 쇼핑·여행 커넥트 발급 화면의 공식 문구를 그대로 넣습니다.

## 로컬 미리보기 / 검증

```bash
cd work/pick-hub
python3 -m http.server 8787            # http://localhost:8787
python3 scripts/validate_items.py      # 데이터 검증
python3 scripts/screenshot.py          # downloads/pick-hub-preview.png 등 갱신
```

## 배포 (2026-12-31 연결 완료)

- 저장소: GitHub [`doridoos/doridoos-pick`](https://github.com/doridoos/doridoos-pick) (public, `main`)
- 호스팅: Cloudflare Pages 프로젝트 **`doridoos-pick`** — Git 연결(`main` push 시 자동 배포), 빌드 명령 없음, 출력 디렉터리 `/`
  - 기본 주소: https://doridoos-pick.pages.dev
  - 커스텀 도메인: https://pick.doridoos.store (존 `doridoos.store`에 CNAME `pick` → `doridoos-pick.pages.dev`, Cloudflare가 자동 생성)
  - `talk.doridoos.store`·`my-agenttalk` Worker와는 별개 서비스이며 건드리지 않습니다.
- Cloudflare의 GitHub App(`Cloudflare Workers and Pages`) 저장소 접근에 `doridoos-pick`을 추가했습니다(기존 `my-agenttalk-v1` 유지).
- `data/items.json`은 `_headers`의 `no-cache`로 설정해 push 직후 갱신이 바로 보이게 합니다.
- 참고: `doridoos.store` 존에 Cloudflare 관리 robots.txt(콘텐츠 신호)가 켜져 있어 커스텀 도메인의 `/robots.txt`에는 존 관리 문구가 함께 내려옵니다. (`*.pages.dev`는 저장소의 robots.txt 그대로)

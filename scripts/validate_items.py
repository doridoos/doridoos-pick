#!/usr/bin/env python3
"""data/items.json 검증 스크립트 — 새 호수(03, 04…)를 추가한 뒤 push 전에 실행.

사용법: python3 scripts/validate_items.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "items.json"
HTTPS = re.compile(r"^https://\S+$")


def main() -> int:
    errors, warns = [], []
    try:
        data = json.loads(DATA.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"✗ items.json을 읽지 못했습니다: {e}")
        return 1

    cats = {c.get("id") for c in data.get("categories", [])}
    items = data.get("items", [])
    if not isinstance(items, list) or not items:
        errors.append("items 배열이 비어 있습니다")
        items = []

    seen = set()
    last_no = 0
    for idx, it in enumerate(items):
        tag = f"items[{idx}] ({it.get('id', '?')})"
        iid = it.get("id", "")
        if not re.fullmatch(r"\d{2}", str(iid)):
            errors.append(f"{tag}: id는 '01'처럼 두 자리 숫자여야 합니다")
        if iid in seen:
            errors.append(f"{tag}: id 중복")
        seen.add(iid)
        if re.fullmatch(r"\d{2}", str(iid)):
            n = int(iid)
            if n <= last_no:
                warns.append(f"{tag}: 호수가 오름차순이 아닙니다 (앞 호수 {last_no:02d})")
            last_no = max(last_no, n)
        if it.get("category") not in cats - {"all"}:
            errors.append(f"{tag}: category '{it.get('category')}'가 categories에 없습니다")
        if not it.get("title"):
            errors.append(f"{tag}: title 누락")

        status = it.get("status")
        if status == "coming":
            continue
        if status != "published":
            errors.append(f"{tag}: status는 published 또는 coming이어야 합니다")
            continue

        if not it.get("disclosure") and not (isinstance(it.get("disclosures"), list) and it.get("disclosures")):
            errors.append(f"{tag}: disclosure 누락 (disclosure 또는 disclosures 배열)")
        for key in ("headline", "unitLabel"):
            if not it.get(key):
                errors.append(f"{tag}: {key} 누락")
        for j, o in enumerate(it.get("offers") or []):
            ch = o.get("channel")
            if ch is not None and ch not in ("coupang", "naver"):
                errors.append(f"{tag}.offers[{j}]: channel은 coupang 또는 naver여야 합니다 ({ch!r})")
        offers = it.get("offers") or []
        if len(offers) < 2:
            errors.append(f"{tag}: offers가 2개 미만입니다")
        if it.get("type") not in ("product", "hotel"):
            errors.append(f"{tag}: type은 product 또는 hotel이어야 합니다")
        for j, o in enumerate(offers):
            otag = f"{tag}.offers[{j}]"
            if not o.get("name"):
                errors.append(f"{otag}: name 누락")
            if not isinstance(o.get("price"), (int, float)) or o["price"] <= 0:
                errors.append(f"{otag}: price가 양수가 아닙니다")
            if not HTTPS.match(str(o.get("url", ""))):
                errors.append(f"{otag}: url이 https 링크가 아닙니다 ({o.get('url')!r})")
            if it.get("type") == "product":
                if not isinstance(o.get("unitValue"), (int, float)) or o["unitValue"] <= 0:
                    errors.append(f"{otag}: product에는 unitValue가 필요합니다")
                if not it.get("unitSuffix"):
                    errors.append(f"{tag}: product에는 unitSuffix(예: '알')가 필요합니다")
            if it.get("type") == "hotel":
                for key in ("station", "rating"):
                    if not o.get(key):
                        errors.append(f"{otag}: hotel에는 {key}가 필요합니다")
        blog = it.get("blog") or {}
        if not HTTPS.match(str(blog.get("url", ""))):
            errors.append(f"{tag}: blog.url이 https 링크가 아닙니다")
        prices = [o["price"] for o in offers if isinstance(o.get("price"), (int, float))]
        if it.get("type") == "product":
            units = [o.get("unitValue") for o in offers if isinstance(o.get("unitValue"), (int, float))]
            if units and units != sorted(units):
                warns.append(f"{tag}: 상품이 단가 오름차순이 아닙니다")
        elif prices and prices != sorted(prices):
            warns.append(f"{tag}: 호텔이 가격 오름차순이 아닙니다")

    # 공개 페이지에 내부 수익 지표가 섞이지 않았는지
    raw = DATA.read_text(encoding="utf-8")
    for key in ("expectedRevenue", "commissionPct"):
        if key in raw:
            errors.append(f"items.json에 내부 지표 '{key}'가 들어 있습니다 — 공개 페이지에 넣지 마세요")

    for w in warns:
        print("△", w)
    for e in errors:
        print("✗", e)
    if errors:
        print(f"\n검증 실패: 오류 {len(errors)}건, 경고 {len(warns)}건")
        return 1
    pub = sum(1 for x in items if x.get("status") == "published")
    com = sum(1 for x in items if x.get("status") == "coming")
    print(f"✓ 검증 통과 — 공개 {pub}호, 준비 중 {com}호, 경고 {len(warns)}건")
    return 0


if __name__ == "__main__":
    sys.exit(main())

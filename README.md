# 우아화장품 (wooacosme.wooahouse.com)
화장품 성분 사전(식약처 원료성분 약 2.2만) + 국가별 금지·한도 성분 + 기능성화장품 보고품목(업체별) pSEO 정적 사이트.
- 데이터: 식약처 API 4종(data.go.kr 15111774 원료성분, 15111772 사용제한 원료·국가별, 15095680 기능성화장품 보고품목). 키는 환경변수 `API_KEY` 또는 `../hosppass/.env`
- 갱신 순서: `data/raw/*.json` 지우고 `python scripts/fetch_mfds.py`(약 2,600회 호출, 기능성 1,990쪽이 대부분) → `python scripts/prepare_data.py` → 커밋·푸시. `data/raw/`는 커밋 안 함(기능성 원본 수백 MB)
- 빌드: `python scripts/build_site.py` → `_site/` / 검증: `python scripts/check_site.py`
- 성분 종류(추출물·오일 등)는 이름 낱말로 자동 분류. 기능성 업체 페이지는 보고 3건 이상·업체당 최근 300개.

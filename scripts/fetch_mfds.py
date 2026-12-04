# -*- coding: utf-8 -*-
"""식약처 화장품 API 4종 전량 수집 → data/raw/{name}.json (페이지 단위 이어받기).
키: 환경변수 API_KEY 또는 hosppass/.env (값 출력 금지)"""
import os, sys, json, time, math, pathlib, requests
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
KEY = os.environ.get("API_KEY") or [l.split("=", 1)[1].strip() for l in open("C:/개인/wooahouse/hosppass/.env", encoding="utf-8") if l.startswith("API_KEY=")][0]
B = "https://apis.data.go.kr/1471000/"
APIS = {"ingredient": B + "CsmtcsIngdCpntInfoService01/getCsmtcsIngdCpntInfoService01",
        "restrict": B + "CsmtcsUseRstrcInfoService/getCsmtcsUseRstrcInfoService",
        "restrict_natn": B + "CsmtcsUseRstrcInfoService/getCsmtcsUseRstrcNatnInfoService",
        "functional": B + "FtnltCosmRptPrdlstInfoService01/getRptPrdlstInq01"}
N = 100
S = requests.Session()
def page(url, p):
    for t in range(6):
        try:
            r = S.get(url, params={"serviceKey": KEY, "pageNo": p, "numOfRows": N, "type": "json"}, timeout=60)
            j = r.json(); b = j["body"]
            return b["totalCount"], b.get("items") or []
        except Exception as e:
            print("retry", p, str(e)[:60], flush=True); time.sleep(5 * (t + 1))
    raise SystemExit("실패 %s p%d" % (url, p))
for name in (sys.argv[1:] or APIS):
    out = ROOT / "data" / "raw" / (name + ".json")
    part = ROOT / "data" / "raw" / (name + ".part.jsonl")
    if out.exists(): print("skip", name); continue
    have = {}
    if part.exists():
        for l in part.open(encoding="utf-8"):
            d = json.loads(l); have[d["p"]] = d["items"]
    tot, first = page(APIS[name], 1)
    pages = math.ceil(tot / N); have[1] = first
    print(name, tot, "pages", pages, "have", len(have), flush=True)
    with part.open("a", encoding="utf-8") as f:
        for p in range(1, pages + 1):
            if p in have and p != 1: continue
            items = first if p == 1 else page(APIS[name], p)[1]
            have[p] = items
            f.write(json.dumps({"p": p, "items": items}, ensure_ascii=False) + "\n")
            if p % 100 == 0: f.flush(); print(name, p, "/", pages, time.strftime("%H:%M:%S"), flush=True)
    rows = [x for p in sorted(have) for x in have[p]]
    out.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    print("saved", name, len(rows), "of", tot, flush=True)

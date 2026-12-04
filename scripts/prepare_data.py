# -*- coding: utf-8 -*-
"""data/raw/*.json(식약처 API 원본, 커밋 안 함) → data/ingredients.json · data/restricted.json · data/functional.json (빌드 입력, 커밋).
fetch_mfds.py 로 원본을 받은 뒤 실행."""
import json, re, sys, pathlib, collections
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
def load(n): return json.loads((RAW / (n + ".json")).read_text(encoding="utf-8"))
def clean(s): return re.sub(r"\s+", " ", (s or "").replace("^", " ")).strip()

def slugify(s, used):
    b = re.sub(r"[\\/?#%&,;:'\"()\[\]{}<>|*+=!@$^`~·.]+", "-", s.strip())
    b = re.sub(r"\s+", "-", b); b = re.sub(r"-{2,}", "-", b).strip("-")[:80] or "x"
    k, i = b, 2
    while k.lower() in used: k = "%s-%d" % (b, i); i += 1
    used.add(k.lower()); return k

used = set()
# ── 국가별 규제 (성분명 기준으로 묶음)
reg = collections.defaultdict(list); reg_meta = {}
for r in load("restrict"):
    n = clean(r["INGR_STD_NAME"])
    if not n: continue
    reg[n].append([clean(r["COUNTRY_NAME"]), clean(r["REGULATE_TYPE"]), clean(r["LIMIT_COND"])[:600], clean(r["PROVIS_ATRCL"])[:300]])
    m = reg_meta.setdefault(n, {"e": "", "c": "", "y": ""})
    m["e"] = m["e"] or clean(r["INGR_ENG_NAME"]); m["c"] = m["c"] or clean(r["CAS_NO"]); m["y"] = m["y"] or clean(r["INGR_SYNONYM"])
for n in reg:  # 같은 국가·유형 중복 제거
    seen, out = set(), []
    for x in reg[n]:
        k = (x[0], x[1], x[2][:80])
        if k in seen: continue
        seen.add(k); out.append(x)
    reg[n] = sorted(out, key=lambda x: (x[0] != "한국", x[0]))

ING = []
for r in load("ingredient"):
    n = clean(r["INGR_KOR_NAME"])
    if not n: continue
    ING.append({"n": n, "s": slugify(n, used), "e": clean(r["INGR_ENG_NAME"]), "c": clean(r["CAS_NO"]), "o": clean(r["ORIGIN_MAJOR_KOR_NAME"])[:1500], "y": clean(r["INGR_SYNONYM"])[:400], "r": reg.get(n, [])})
names = {x["n"] for x in ING}
RES = []
for n, lst in reg.items():
    if n in names: continue
    m = reg_meta[n]
    RES.append({"n": n, "s": slugify(n, used), "e": m["e"], "c": m["c"], "y": m["y"][:400], "r": lst})
ING.sort(key=lambda x: x["n"]); RES.sort(key=lambda x: x["n"])

# ── 기능성화장품 보고품목: 업체별 묶음 (취하·취소 승인 건 제외)
comp = collections.defaultdict(list); cname = {}
for r in load("functional"):
    if r.get("CANCEL_APPROVAL_YN") == "Y": continue
    seq = r.get("ENTP_SEQ") or ""; nm = clean(r.get("ENTP_NAME"))
    if not seq or not nm: continue
    cname[seq] = nm
    ee = r.get("EE_NAME") or ""
    eff = ""
    if r.get("EFFECT_YN1") == "Y" or "미백" in ee: eff += "미"
    if r.get("EFFECT_YN2") == "Y" or "주름" in ee: eff += "주"
    if r.get("EFFECT_YN3") == "Y" or "자외선" in ee or clean(r.get("SPF")): eff += "자"
    if "염모" in ee or "탈색" in ee: eff += "염"
    if "제모" in ee: eff += "제"
    comp[seq].append([clean(r.get("ITEM_NAME")), r.get("REPORT_DATE") or "", eff, clean(r.get("SPF")), clean(r.get("PA")), clean(r.get("REPORT_FLAG_NAME")), clean(r.get("MANUF_COUNTRY_NAME"))])
cused = set(); FUN = []
for seq, items in comp.items():
    items.sort(key=lambda x: x[1], reverse=True)
    FUN.append({"n": cname[seq], "q": seq, "s": slugify(cname[seq], cused), "cnt": len(items), "i": items[:300]})
FUN.sort(key=lambda x: -x["cnt"])

dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
(ROOT / "data" / "ingredients.json").write_text(dump(ING), encoding="utf-8")
(ROOT / "data" / "restricted.json").write_text(dump(RES), encoding="utf-8")
(ROOT / "data" / "functional.json").write_text(dump(FUN), encoding="utf-8")
tot = sum(c["cnt"] for c in FUN)
print("성분", len(ING), "규제 있는 성분", sum(1 for x in ING if x["r"]), "규제 전용", len(RES), "기능성 업체", len(FUN), "보고품목", tot,
      "3건 이상 업체", sum(1 for c in FUN if c["cnt"] >= 3))

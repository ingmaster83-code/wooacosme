# -*- coding: utf-8 -*-
"""우아화장품 정적 사이트 생성기 (data/*.json → _site/).  사용: python scripts/build_site.py"""
import sys, json, shutil, time, collections
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from common import *

ld = lambda n: json.loads((ROOT / "data" / n).read_text(encoding="utf-8"))
ING, RES, FUN = ld("ingredients.json"), ld("restricted.json"), ld("functional.json")
CONTACT = '<a href="https://wooahouse.com/">WooaHouse</a> 문의 창구'
PER = 500
EFF = {"미": "미백", "주": "주름 개선", "자": "자외선 차단", "염": "염모·탈색", "제": "제모"}

def table(heads, rows, num=()):
    th = "".join('<th%s>%s</th>' % (' class="num"' if i in num else "", h) for i, h in enumerate(heads))
    body = "".join("<tr>%s</tr>" % "".join('<td%s>%s</td>' % (' class="num"' if i in num else "", v) for i, v in enumerate(r)) for r in rows)
    return '<div class="tbl-wrap"><table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (th, body)
def chips(items): return '<div class="chips">%s</div>' % "".join('<a class="chip" href="%s">%s</a>' % (u, esc(t)) for t, u in items)
def ipath(x): return "/ingredient/%s/" % x["s"]
def rpath(x): return "/restricted/%s/" % x["s"]
def link(x, restricted=False): return '<a href="%s">%s</a>' % (rpath(x) if restricted else ipath(x), esc(x["n"]))

CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
MERGE = {"ㄲ": "ㄱ", "ㄸ": "ㄷ", "ㅃ": "ㅂ", "ㅆ": "ㅅ", "ㅉ": "ㅈ"}
def cho(s):
    c = s[:1]
    if "가" <= c <= "힣": k = CHO[(ord(c) - 0xAC00) // 588]; return MERGE.get(k, k)
    return "기타"
CHO_ORDER = ["ㄱ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅅ", "ㅇ", "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ", "기타"]

TYPES = [("추출물", "식물·원료 추출물", ["추출물"]), ("오일", "오일", ["오일"]), ("버터", "버터", ["버터"]), ("발효", "발효 성분", ["발효"]),
         ("펩타이드", "펩타이드", ["펩타이드"]), ("세라마이드", "세라마이드", ["세라마이드"]), ("히알루론산", "히알루론산(하이알루로닉)", ["하이알루로", "히알루론"]),
         ("콜라겐", "콜라겐", ["콜라겐"]), ("비타민", "비타민 계열(레티놀·나이아신·판테놀·토코페롤·아스코빅)", ["레티놀", "레티닐", "나이아신", "판테놀", "토코페", "아스코빅", "비오틴"]),
         ("실리콘", "실리콘(메치콘·실록세인)", ["메치콘", "실록세인"]), ("세정성분", "세정 성분(설페이트·글루코사이드·베타인)", ["설페이트", "글루코사이드", "베타인"]),
         ("애씨드", "산 성분(애씨드)", ["애씨드"]), ("알코올", "알코올류", ["알코올"]), ("꿀-프로폴리스", "꿀·프로폴리스", ["꿀", "프로폴리스"]),
         ("징크-티타늄", "미네랄(징크·티타늄·마그네슘)", ["징크", "티타늄", "마그네슘"]), ("녹차-병풀", "녹차·병풀·어성초", ["녹차", "병풀", "어성초"])]
TYPE_OF = collections.defaultdict(list); MEMBERS = collections.defaultdict(list)
for x in ING:
    for slug, label, kws in TYPES:
        if any(k in x["n"] for k in kws): TYPE_OF[x["s"]].append((slug, label)); MEMBERS[slug].append(x)

def reg_rows(r):
    return [[esc(c), "<b>%s</b>" % esc(t), esc(cond or prov or "-")] for c, t, cond, prov in r]
def reg_summary(n, r):
    if not r: return "식약처 화장품 사용제한 원료정보(한국·EU·중국·아세안 등 국가별 금지·한도 목록)에는 등록되어 있지 않습니다."
    kr = [x for x in r if x[0] == "한국"]
    cs = sorted({x[0] for x in r})
    s = "국가별 화장품 사용제한 원료 목록에 <b>%d개 국가·지역</b>(%s)이 올라 있습니다. " % (len(cs), ", ".join(cs[:8]) + ("…" if len(cs) > 8 else ""))
    if kr: s += "한국에서는 <b>%s</b> 성분입니다." % ("사용 금지" if kr[0][1] == "금지" else ("배합 한도가 정해진" if kr[0][1] == "한도" else kr[0][1]))
    return s

# ───────────────────────── 성분 ─────────────────────────
def page_ing(i):
    x = ING[i]; path = ipath(x)
    nb = ING[max(0, i - 4): i] + ING[i + 1: i + 5]
    types = TYPE_OF.get(x["s"], [])
    eng = (" — " + esc(x["e"])) if x["e"] else ""
    lead = f"<p class=\"lead\"><b>{esc(x['n'])}</b>{'(' + esc(x['e']) + ')' if x['e'] else ''}은(는) 식품의약품안전처 화장품 원료성분 목록에 등록된 성분입니다. {esc(x['o'])}</p>"
    info = [["성분명(한글)", esc(x["n"])], ["영문명(INCI)", esc(x["e"]) or "-"]]
    if x["c"]: info.append(["CAS 번호", esc(x["c"])])
    if x["y"]: info.append(["다른 이름(동의어)", esc(x["y"])])
    if types: info.append(["분류", ", ".join('<a href="/type/%s/">%s</a>' % (s, esc(l)) for s, l in types)])
    reg = ('<h2 class="group-title">🌍 국가별 사용 제한</h2>' + table(["국가·지역", "구분", "조건"], reg_rows(x["r"]))) if x["r"] else ""
    body = f"""
<div class="page-head"><h1>{esc(x['n'])} 성분{eng}</h1><p>화장품 성분 사전 · 정의 · 영문명 · 사용 제한</p></div>
{lead}
{ad()}
<h2 class="group-title">📋 성분 정보</h2>
{table(["항목", "내용"], info)}
<p class="lead">{reg_summary(x['n'], x['r'])}</p>
{reg}
<h2 class="group-title">💡 전성분 표시 읽는 법</h2>
<ul class="lead" style="margin-left:20px"><li>화장품 전성분은 함량이 많은 순서로 적고, 1% 이하 성분과 착향제·착색제는 순서와 상관없이 적을 수 있습니다.</li>
<li>같은 성분이라도 농도·제형·피부 상태에 따라 느낌이 다르므로 새 제품은 귀 뒤나 팔 안쪽에 먼저 발라 보는 것이 좋습니다.</li></ul>
<h2 class="group-title">🔤 가나다순 주변 성분</h2>
{chips([(y['n'], ipath(y)) for y in nb])}
{chips([("성분 사전 " + cho(x['n']), "/ingredient/%s/" % cho(x['n'])), ("국가별 금지·한도 성분", "/country/"), ("기능성화장품", "/functional/")])}
"""
    faq = [(f"{x['n']}은(는) 어떤 성분인가요?", x["o"] or "식약처 화장품 원료성분 목록에 등록된 성분입니다.")]
    if x["e"]: faq.append((f"{x['n']} 영어로 뭐라고 하나요?", f"영문 성분명(INCI)은 {x['e']}입니다."))
    faq.append((f"{x['n']} 사용 제한이 있나요?", reg_summary(x["n"], x["r"]).replace("<b>", "").replace("</b>", "")))
    t = f"{x['n']} 성분 — {x['e']}" if x["e"] else f"{x['n']} 성분 — 정의·사용 제한"
    d = f"{x['n']}" + (f"({x['e']})" if x["e"] else "") + " 화장품 성분 정의, 영문명, 동의어와 국가별 사용 제한. " + x["o"][:60]
    write(path, layout(path, t, d, body, faq, [("홈", "/"), ("성분 사전", "/ingredient/"), (x["n"], path)]), "0.6" if (x["r"] or types) else "0.5")

def page_res(x):
    path = rpath(x)
    kinds = sorted({t for _, t, _, _ in x["r"]})
    info = [["성분명", esc(x["n"])], ["영문명", esc(x["e"]) or "-"]] + ([["CAS 번호", esc(x["c"])]] if x["c"] else []) + ([["다른 이름", esc(x["y"])]] if x["y"] else [])
    body = f"""
<div class="page-head"><h1>{esc(x['n'])} — 화장품 사용 {'·'.join(kinds)} 성분</h1><p>{esc(x['e'])}</p></div>
<p class="lead"><b>{esc(x['n'])}</b>{('(' + esc(x['e']) + ')') if x['e'] else ''}은(는) {reg_summary(x['n'], x['r'])}</p>
{ad()}
{table(["항목", "내용"], info)}
<h2 class="group-title">🌍 국가별 사용 제한</h2>
{table(["국가·지역", "구분", "조건"], reg_rows(x['r']))}
{chips([("국가별 금지·한도 성분", "/country/"), ("성분 사전", "/ingredient/")])}
"""
    faq = [(f"{x['n']}은(는) 화장품에 쓸 수 있나요?", reg_summary(x["n"], x["r"]).replace("<b>", "").replace("</b>", ""))]
    write(path, layout(path, f"{x['n']} — 화장품 사용 {'·'.join(kinds)} 성분 (국가별)", f"{x['n']} {x['e']} 화장품 사용 {'·'.join(kinds)} 성분. 한국·EU·중국·아세안 등 국가별 사용 제한 조건.", body, faq,
                       [("홈", "/"), ("국가별 금지·한도", "/country/"), (x["n"], path)]), "0.5")

def paged(base, title, desc, crumbs, items, row, heads, intro, prio="0.6"):
    pages = max(1, -(-len(items) // PER))
    for p in range(1, pages + 1):
        path = base if p == 1 else "%s%d/" % (base, p)
        part = items[(p - 1) * PER: p * PER]
        nav = chips([("%d쪽" % k, base if k == 1 else "%s%d/" % (base, k)) for k in range(1, pages + 1) if k != p]) if pages > 1 else ""
        body = f"""<div class="page-head"><h1>{esc(title)}{(' (' + str(p) + '쪽)') if p > 1 else ''}</h1><p>{len(items):,}개</p></div><p class="lead">{intro}</p>{ad()}{table(heads, [row(x) for x in part])}{nav}"""
        write(path, layout(path, title + ((" %d쪽" % p) if p > 1 else ""), desc, body, None, crumbs + ([(str(p) + "쪽", path)] if p > 1 else [])), prio if p == 1 else "0.4")

def hubs_ing():
    groups = collections.defaultdict(list)
    for x in ING: groups[cho(x["n"])].append(x)
    for k in CHO_ORDER:
        if not groups[k]: continue
        paged("/ingredient/%s/" % k, "화장품 성분 사전 %s" % k, "화장품 성분 사전 %s으로 시작하는 성분 %d개의 영문명." % (k, len(groups[k])), [("홈", "/"), ("성분 사전", "/ingredient/"), (k, "/ingredient/%s/" % k)],
              groups[k], lambda x: [link(x), esc(x["e"]) or "-", "⚠️" if x["r"] else ""], ["성분", "영문명", "제한"], "%s으로 시작하는 화장품 성분입니다. ⚠️ 표시는 국가별 사용 제한 목록에 있는 성분입니다." % k)
    body = f"""<div class="page-head"><h1>화장품 성분 사전</h1><p>식약처 화장품 원료성분 {len(ING):,}개</p></div>
<p class="lead">화장품 전성분에 나오는 성분 이름을 가나다순으로 찾아보세요. 성분마다 정의, 영문명(INCI), 동의어, 국가별 사용 제한을 정리했습니다.</p>{ad()}
{chips([("%s (%d)" % (k, len(groups[k])), "/ingredient/%s/" % k) for k in CHO_ORDER if groups[k]])}
<h2 class="group-title">🧪 성분 종류별</h2>{chips([(l, "/type/%s/" % s) for s, l, _ in TYPES if MEMBERS[s]])}"""
    write("/ingredient/", layout("/ingredient/", "화장품 성분 사전 — 가나다순 %s개 성분" % "{:,}".format(len(ING)), "식약처 화장품 원료성분 %s개를 가나다순으로. 성분 정의, 영문명, 국가별 사용 제한." % "{:,}".format(len(ING)), body, None, [("홈", "/"), ("성분 사전", "/ingredient/")], coupang=True), "0.9")

def hubs_type():
    for s, l, kws in TYPES:
        m = MEMBERS[s]
        if not m: continue
        paged("/type/%s/" % s, "%s 성분 목록" % l, "화장품 %s 성분 %d개의 영문명과 정의." % (l, len(m)), [("홈", "/"), ("성분 종류", "/type/"), (l, "/type/%s/" % s)],
              m, lambda x: [link(x), esc(x["e"]) or "-", esc(x["o"][:70]) + ("…" if len(x["o"]) > 70 else "")], ["성분", "영문명", "정의"],
              "이름에 ‘%s’가 들어간 화장품 성분 %d개입니다." % ("·".join(kws), len(m)), "0.7")
    rows = [['<a href="/type/%s/">%s</a>' % (s, esc(l)), "{:,}".format(len(MEMBERS[s]))] for s, l, _ in TYPES if MEMBERS[s]]
    body = f"""<div class="page-head"><h1>화장품 성분 종류</h1></div><p class="lead">추출물, 오일, 펩타이드, 세라마이드처럼 이름으로 묶은 성분 목록입니다.</p>{ad()}{table(["종류", "성분 수"], rows, (1,))}"""
    write("/type/", layout("/type/", "화장품 성분 종류 — 추출물·오일·펩타이드·세라마이드", "화장품 성분을 추출물·오일·펩타이드·세라마이드·히알루론산·비타민 계열 등 종류별로 모아 봤습니다.", body, None, [("홈", "/"), ("성분 종류", "/type/")]), "0.8")

def hubs_country():
    ing_by = {x["n"]: (x, False) for x in ING}; ing_by.update({x["n"]: (x, True) for x in RES})
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for x, rflag in ing_by.values():
        for c, t, cond, prov in x["r"]:
            by[c][t].append((x, rflag, cond))
    rows = []
    for c in sorted(by, key=lambda c: (c != "한국", -sum(len(v) for v in by[c].values()))):
        cells = []
        for t in sorted(by[c]):
            lst = sorted(by[c][t], key=lambda z: z[0]["n"])
            base = "/country/%s/%s/" % (c, t.replace("/", "-"))
            paged(base, "%s 화장품 %s 성분" % (c, t), "%s 화장품 %s 성분 %d개와 조건." % (c, t, len(lst)), [("홈", "/"), ("국가별", "/country/"), (c, base)],
                  lst, lambda z: [link(z[0], z[1]), esc(z[0]["e"]) or "-", esc(z[2][:120]) or "-"], ["성분", "영문명", "조건"],
                  "%s에서 화장품에 %s(으)로 분류된 성분입니다. 식약처가 정리한 국가별 화장품 사용제한 원료정보 기준입니다." % (c, t), "0.6")
            cells.append('<a href="%s">%s %s</a>' % (base, esc(t), "{:,}".format(len(lst))))
        rows.append([esc(c), " · ".join(cells)])
    body = f"""<div class="page-head"><h1>국가별 화장품 금지·한도 성분</h1></div><p class="lead">한국, EU, 중국, 아세안, 일본, 미국 등 국가·지역별로 화장품에 쓸 수 없거나(금지) 함량이 제한된(한도) 성분입니다.</p>{ad()}{table(["국가·지역", "목록"], rows)}"""
    write("/country/", layout("/country/", "국가별 화장품 금지·한도 성분 — 한국·EU·중국·아세안", "한국·EU·중국·아세안·일본 등 국가별 화장품 사용 금지·배합 한도 성분 목록(식약처 사용제한 원료정보).", body, None, [("홈", "/"), ("국가별", "/country/")]), "0.9")

# ───────────────────────── 기능성화장품 ─────────────────────────
def fpath(c): return "/functional/company/%s/" % c["s"]
FUN_PAGES = [c for c in FUN if c["cnt"] >= 3]
FSET = {c["q"] for c in FUN_PAGES}
NAMECNT = collections.Counter(c["n"] for c in FUN_PAGES)
def cdisp(c): return c["n"] + (" (업체번호 %s)" % c["q"][-4:] if NAMECNT[c["n"]] > 1 else "")
def eff_txt(e): return ", ".join(EFF[c] for c in e) or "-"

def page_company(c):
    path = fpath(c)
    cnt = collections.Counter(ch for it in c["i"] for ch in it[2])
    latest = c["i"][0][1]
    rows = [[esc(it[0]), "%s.%s.%s" % (it[1][:4], it[1][4:6], it[1][6:8]) if len(it[1]) == 8 else "-", eff_txt(it[2]), " ".join(v for v in (("SPF" + it[3]) if it[3] else "", it[4]) if v) or "-", esc(it[5]) + ((" · " + esc(it[6])) if it[6] else "")] for it in c["i"]]
    lead = (f"<p class=\"lead\"><b>{esc(c['n'])}</b>이(가) 식약처에 보고한 기능성화장품은 <b>{c['cnt']:,}개</b>입니다"
            f"(최근 보고 {latest[:4]}년 {latest[4:6]}월). 효능별로는 " + (", ".join("%s %s개" % (EFF[k], "{:,}".format(v)) for k, v in cnt.most_common()) or "보고된 효능 정보 없음") + f"입니다{' (최근 300개 기준)' if c['cnt'] > 300 else ''}.</p>")
    body = f"""<div class="page-head"><h1>{esc(cdisp(c))} 기능성화장품 목록</h1><p>식약처 기능성화장품 보고품목 {c['cnt']:,}개</p></div>{lead}{ad()}
{table(["제품명", "보고일", "효능", "SPF·PA", "구분"], rows)}
<p class="note">기능성화장품 보고품목은 미백·주름 개선·자외선 차단 등 고시된 기준에 맞춰 식약처에 보고한 제품입니다. 취하·취소된 품목은 제외했습니다.</p>
{chips([("기능성화장품 전체", "/functional/"), ("미백", "/functional/미백/"), ("주름 개선", "/functional/주름-개선/"), ("자외선 차단", "/functional/자외선-차단/"), ("염모·탈색", "/functional/염모·탈색/")])}"""
    write(path, layout(path, f"{cdisp(c)} 기능성화장품 목록 — 보고품목 {c['cnt']:,}개", f"{c['n']}이(가) 식약처에 보고한 기능성화장품 {c['cnt']:,}개(미백·주름·자외선 차단)와 보고일·SPF.", body, None,
                       [("홈", "/"), ("기능성화장품", "/functional/"), (c["n"], path)]), "0.5")

def hubs_functional():
    tot = sum(c["cnt"] for c in FUN)
    for code, name in EFF.items():
        lst = sorted(((c, sum(1 for it in c["i"] if code in it[2])) for c in FUN_PAGES), key=lambda z: -z[1])
        lst = [z for z in lst if z[1] > 0]
        slug = name.replace(" ", "-")
        paged("/functional/%s/" % slug, "%s 기능성화장품 업체" % name, "%s 기능성화장품을 많이 보고한 업체 순위." % name, [("홈", "/"), ("기능성화장품", "/functional/"), (name, "/functional/%s/" % slug)],
              lst, lambda z: ['<a href="%s">%s</a>' % (fpath(z[0]), esc(z[0]["n"])), "{:,}".format(z[1])], ["업체", "%s 보고품목(최근 300개 중)" % name],
              "%s 기능성화장품을 식약처에 보고한 업체입니다. 업체를 누르면 제품 목록을 볼 수 있습니다." % name, "0.8")
    rows = [['<a href="%s">%s</a>' % (fpath(c), esc(c["n"])), "{:,}".format(c["cnt"])] for c in FUN_PAGES[:300]]
    body = f"""<div class="page-head"><h1>기능성화장품 보고품목 — 업체별</h1><p>식약처 보고 {tot:,}개 · 업체 {len(FUN):,}곳</p></div>
<p class="lead">미백, 주름 개선, 자외선 차단, 염모 등 기능성화장품으로 식약처에 보고된 품목을 업체별로 정리했습니다. 보고 건수가 3개 이상인 업체 {len(FUN_PAGES):,}곳의 제품 목록을 볼 수 있습니다.</p>{ad()}
{chips([(v, "/functional/%s/" % v.replace(" ", "-")) for v in EFF.values()])}
<h2 class="group-title">🏭 보고품목 많은 업체 300곳</h2>{table(["업체", "보고품목"], rows, (1,))}"""
    write("/functional/", layout("/functional/", "기능성화장품 보고품목 — 업체별 미백·주름·자외선 차단 제품", "식약처 기능성화장품 보고품목 %s개를 업체별로. 미백·주름 개선·자외선 차단 효능별 업체 순위." % "{:,}".format(tot), body, None, [("홈", "/"), ("기능성화장품", "/functional/")]), "0.9")

# ───────────────────────── 홈·기타 ─────────────────────────
POP = ["나이아신아마이드", "판테놀", "레티놀", "글리세린", "병풀추출물", "소듐하이알루로네이트", "세라마이드엔피", "알부틴", "아데노신", "토코페롤", "스쿠알란", "징크옥사이드", "티타늄디옥사이드", "살리실릭애씨드", "마데카소사이드", "알란토인"]
def page_home():
    idx = [[x["n"], x["s"], x["e"][:40], 0] for x in ING] + [[x["n"], x["s"], x["e"][:40], 1] for x in RES]
    (OUT / "assets" / "idx.json").write_text(json.dumps(idx, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    by = {x["n"]: x for x in ING}
    pop = [(n, ipath(by[n])) for n in POP if n in by]
    body = f"""
<div class="hero"><h1>🧴 화장품 성분 사전 — 이름만 넣으면 끝</h1><p>성분 {len(ING):,}개 정의·영문명 · 국가별 금지·한도 · 기능성화장품 {sum(c['cnt'] for c in FUN):,}개</p></div>
<div class="tool-box"><label for="qq">성분 이름 (한글 또는 영문)</label><input id="qq" type="search" placeholder="예: 나이아신아마이드, retinol" style="width:100%" autocomplete="off"><div class="tool-out" id="res">성분 이름을 2글자 이상 입력하세요.</div></div>
{ad()}
<div class="card-grid">
<a class="card" href="/ingredient/"><b>📖 성분 사전</b><span>가나다순 {len(ING):,}개</span></a>
<a class="card" href="/type/"><b>🧪 성분 종류</b><span>추출물·오일·펩타이드·세라마이드</span></a>
<a class="card" href="/country/"><b>🌍 국가별 금지·한도</b><span>한국·EU·중국·아세안</span></a>
<a class="card" href="/functional/"><b>✨ 기능성화장품</b><span>미백·주름·자외선 차단 업체별</span></a>
</div>
<h2 class="group-title">🔥 많이 찾는 성분</h2>
{chips(pop)}
<p class="lead">우아화장품은 식품의약품안전처의 화장품 원료성분정보, 화장품 사용제한 원료정보, 기능성화장품 보고품목정보를 정리한 사이트입니다. 성분의 효과를 보증하거나 의학적 판단을 대신하지 않습니다.</p>
<script src="/assets/js/search.js"></script>
"""
    faq = [("화장품 성분 정보는 어디서 가져왔나요?", "식품의약품안전처가 공공데이터포털로 제공하는 화장품 원료성분정보·사용제한 원료정보·기능성화장품 보고품목정보입니다."),
           ("금지 성분이 들어간 화장품을 발견하면?", "식약처 의약품안전나라 또는 1577-1255(식약처 민원)로 신고할 수 있습니다. 국가마다 금지·한도 기준이 다르므로 해외 제품은 해당 국가 기준도 확인하세요.")]
    write("/", layout("/", "우아화장품 — 화장품 성분 사전·국가별 금지 성분·기능성화장품 조회", "화장품 전성분 이름으로 성분 정의·영문명(INCI)·국가별 사용 금지·배합 한도를 확인하고, 미백·주름·자외선 차단 기능성화장품 보고품목을 업체별로 찾아보세요.", body, faq), "1.0")

def page_about():
    body = f"""<div class="page-head"><h1>데이터 설명</h1></div>
<p class="lead">식품의약품안전처 공공데이터: 화장품 원료성분정보(성분명·영문명·CAS·기원 및 정의·동의어), 화장품 사용제한 원료정보(국가별 금지·한도와 조건), 기능성화장품 보고품목정보(제품명·업체·보고일·효능·SPF/PA)를 사용했습니다. 취하·취소 승인된 보고품목은 제외했고, 업체 페이지는 보고 3건 이상인 곳만 만들었습니다.</p>
<p class="lead">성분 분류(추출물·오일 등)는 성분 이름에 들어간 낱말로 자동 분류한 것입니다. 의학적 조언이 아니며 최신 규제는 식약처 고시를 확인하세요. 오류 제보는 {CONTACT}로 보내 주세요.</p>"""
    write("/about/", layout("/about/", "데이터 설명", "우아화장품 데이터 출처와 정리 방법.", body, None, [("홈", "/"), ("데이터 설명", "/about/")]), "0.4")
    body = f"""<div class="page-head"><h1>개인정보처리방침</h1></div>
<p class="lead">우아화장품(wooacosme.wooahouse.com)은 회원가입·로그인을 요구하지 않으며 개인정보를 직접 수집하지 않습니다. 검색어는 브라우저 안에서만 처리됩니다.</p>
<h3>자동 수집 정보</h3><p class="lead">Google Analytics로 익명 방문 통계를 수집하며, Google AdSense와 쿠팡 파트너스는 맞춤 광고를 위해 쿠키를 사용할 수 있습니다. (<a href="https://policies.google.com/privacy">Google 개인정보처리방침</a>)</p>
<h3>문의</h3><p class="lead">{CONTACT}</p><p class="note">최종 수정일: 2026년 12월 4일</p>"""
    write("/privacy/", layout("/privacy/", "개인정보처리방침", "우아화장품 개인정보처리방침", body, None, [("홈", "/"), ("개인정보처리방침", "/privacy/")]), sitemap=False)

def make_og():
    f = ROOT / "assets" / "og-image.png"
    if f.exists(): return
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    im = Image.new("RGB", (1200, 630), (190, 24, 93)); dr = ImageDraw.Draw(im)
    def font(sz):
        for n in ("malgunbd.ttf", "malgun.ttf", "NanumGothicBold.ttf"):
            try: return ImageFont.truetype(n, sz)
            except Exception: pass
        return ImageFont.load_default()
    dr.rounded_rectangle((90, 90, 1110, 540), 40, fill=(255, 255, 255))
    dr.text((150, 150), "우아화장품", font=font(110), fill=(131, 24, 67))
    dr.text((150, 300), "화장품 성분 사전 · 금지 성분", font=font(54), fill=(31, 41, 55))
    dr.text((150, 380), "기능성화장품 업체별 조회", font=font(52), fill=(31, 41, 55))
    dr.text((150, 470), "wooacosme.wooahouse.com", font=font(34), fill=(107, 114, 128))
    im.save(f)

def main():
    t0 = time.time(); make_og()
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets", dirs_exist_ok=True)
    for nf in ROOT.glob("naver*.html"): shutil.copy(nf, OUT / nf.name)
    for i in range(len(ING)): page_ing(i)
    for x in RES: page_res(x)
    hubs_ing(); hubs_type(); hubs_country()
    for c in FUN_PAGES: page_company(c)
    hubs_functional(); page_home(); page_about()
    today = time.strftime("%Y-%m-%d")
    chunks = [WRITTEN[i:i + 40000] for i in range(0, len(WRITTEN), 40000)]
    for i, ch in enumerate(chunks):
        urls = "".join("<url><loc>%s%s</loc><lastmod>%s</lastmod><priority>%s</priority></url>" % (BASE, q(p), today, pr) for p, pr in ch)
        (OUT / ("sitemap%s.xml" % ("" if i == 0 else i + 1))).write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls, encoding="utf-8")
    sm = "".join("Sitemap: %s/sitemap%s.xml\n" % (BASE, "" if i == 0 else i + 1) for i in range(len(chunks)))
    (OUT / "robots.txt").write_text("User-agent: *\nAllow: /\n\n" + sm, encoding="utf-8")
    (OUT / "CNAME").write_text("wooacosme.wooahouse.com\n", encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    nf = layout("/404.html", "페이지를 찾을 수 없습니다", "요청한 페이지를 찾을 수 없습니다.", '<div class="page-head"><h1>페이지를 찾을 수 없습니다</h1></div><div class="chips"><a class="chip" href="/">성분 검색</a><a class="chip" href="/ingredient/">성분 사전</a></div>', None, None, noindex=True)
    (OUT / "404.html").write_text(nf, encoding="utf-8")
    print("pages", len(WRITTEN), "elapsed", round(time.time() - t0), "s")

if __name__ == "__main__":
    main()

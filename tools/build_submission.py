"""제출본 묶음을 지금 설계에서 다시 만든다.

    python3 tools/build_submission.py submission-2026-11-26

원본은 저장소의 것들이다 — 소개서·룰북은 문서 모음(docs/index.html)의 탭, 롤카드·엔딩은
핸드아웃(text/핸드아웃.md), 시스템·인물·진실·판결은 기획서(text/기획서.md),
지점표·질문표는 티비 설계(tv/source.html), 카드 글은 cards/cards.py.
Word 모양은 11/22 제출본 파일을 본(reference)으로 쓴다. 11/22 묶음은 읽기만 한다.
"""
import ast
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OLD = ROOT / "submission-2026-11-22"


def pandoc(src_text, fmt, out, ref=None, extra=()):
    cmd = ["pandoc", "-f", fmt, "-o", str(out)] + list(extra)
    if ref:
        cmd += ["--reference-doc", str(ref)]
    subprocess.run(cmd, input=src_text.encode("utf-8"), check=True)


def section(html, sid):
    m = re.search(r'<section class="panel" id="%s"[^>]*>(.*?)</section>' % sid, html, re.S)
    body = m.group(1)
    body = re.sub(r'<nav class="toc">.*?</nav>', "", body, flags=re.S)
    return body


def md_sections(md):
    """'## 제목' 단위로 나눈다."""
    out, cur, buf = {}, None, []
    for line in md.split("\n"):
        if line.startswith("## "):
            if cur:
                out[cur] = "\n".join(buf).strip()
            cur, buf = line[3:].strip(), []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf).strip()
    return out


def demote(md, by=1):
    return re.sub(r"^(#+) ", lambda m: "#" * (len(m.group(1)) + by) + " ", md, flags=re.M)


def find(secs, prefix):
    return next(v for k, v in secs.items() if k.startswith(prefix))


def cards_py():
    tree = ast.parse((ROOT / "cards" / "cards.py").read_text(encoding="utf-8"))
    got = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("CARDS", "SPECIAL_BODY") and node.targets[0].id not in got:
            got[node.targets[0].id] = eval(compile(ast.Expression(node.value), "cards", "eval"), {"dict": dict})
    return got["CARDS"], got["SPECIAL_BODY"]


def tv_data():
    src = (ROOT / "tv" / "source.html").read_text(encoding="utf-8")
    return json.loads(re.search(r"const DEFAULT_DATA\s*=\s*(\{.*?\n\});", src, re.S).group(1))


ACT = {1: "1막 — 현행범 현장", 2: "2막 — 맥주집", 3: "3막 — 반지하"}


def answer_sheet(d, cards, specials, plan):
    by = {c["id"]: c for c in cards}
    L = ["플레이 전에는 열지 않는다. 티비를 쓸 수 없을 때의 종이 진행, 그리고 판결에 쓴다.", "", "# 1. 사진 지점표와 글 카드", ""]
    for act in (1, 2, 3):
        L += [f"## {ACT[act]}", ""]
        for cid, c in d["cards"].items():
            if (c.get("act") or 1) != act:
                continue
            L.append(f"**{cid} {c.get('title','')}** ({c.get('code','')})")
            L.append("")
            if c.get("kind") == "photo":
                for i, h in enumerate(c.get("hotspots", []), 1):
                    t = h["hint"]
                    if h.get("card"):
                        t += f" ▣ 특수 카드 {h['card']}를 꺼낸다"
                    if h.get("pic"):
                        t += f" — 이어지는 사진: {h['pic'].get('cap','')}"
                    L.append(f"{i}. {t}")
                if c["hotspots"] and c.get("gate") is None:
                    pass
            else:
                L.append(c.get("text") or by.get(cid, {}).get("body", ""))
            L.append("")
    L += ["## 특수 카드 — 증언 · 국과수 감정서", ""]
    for s in d.get("specials", []):
        L += [f"**{s['id']} {s.get('title','')}** ({s.get('kind','')}, {s.get('act','')}막)", "", specials.get(s["id"], "").replace("\n\n", "\n\n"), ""]
    L += ["# 2. 막의 질문", "", "| 막 | 누구의 질문 | 질문 | 답 (핵심 낱말이면 된다) | 나타나는 때 |", "|---|---|---|---|---|"]
    for m in d["memory"]:
        for q in m.get("asks", []):
            ans = " / ".join(q.get("answers", [])[:3]) or "—"
            need = q.get("lock", "")
            opt = " (막 전환에 필요 없음)" if q.get("optional") else ""
            L.append(f"| {m['from']}막 | {q['who']}{opt} | {q['ask']} | {ans} | {need} |")
    gates = [m for m in d["memory"] if m.get("gate")]
    if gates:
        L += ["", "1막의 문: 두 질문을 다 맞혀도, 그녀의 방(K6) 사진의 책상 옆 서랍을 찾아야 2막이 열린다."]
    src = (ROOT / "tv" / "source.html").read_text(encoding="utf-8")
    lst = lambda name: ", ".join(json.loads(re.search(name + r"=(\[[^\]]*\])", src).group(1)))
    L += ["", "# 3. 사건의 진실", "", find(plan, "6."), "", find(plan, "7."), "", "# 4. 판결", "",
          "취조서·자수서는 같은 한 문장 「연쇄 살인범은 ______이다.」 형사가 먼저, 범인이 나중에 — 각자 혼자 화면을 쓰고, 둘 다 덮은 뒤 함께 뒤집는다. 플레이어 룰북에는 아래 표를 싣지 않는다.", "",
          "| 빈칸에 이 말이 들어 있으면 | 취조서(형사) | 자수서(범인) |", "|---|---|---|",
          f"| {lst('HER_W')} | 동생의 이름을 적는다 | S2 「나는 하나만 했다」 |",
          f"| {lst('ME_W')} — 또는 그 말만: {lst('ME_SOLO')} | 전부 피의자에게 묶는다 | S1 「전부 내가 했다」 |",
          "| 그 밖의 말 | 그 외의 다른 이름·무제 등 — 나머지는 신원 미상 | 받지 않는다 — 다시 적거나 「쓰지 못했다」 |", "",
          "뒤집으면 판결 화면에 「병실 머리맡의 이름표 — 김서연」이 함께 뜬다.", "",
          demote(find(plan, "10."), 0)]
    return "\n".join(L)


def main(argv):
    out = ROOT / (argv[0] if argv else "submission-2026-11-26")
    out.mkdir(exist_ok=True)
    hub = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    ho = md_sections((ROOT / "text" / "핸드아웃.md").read_text(encoding="utf-8"))
    plan_md = (ROOT / "text" / "기획서.md").read_text(encoding="utf-8")
    plan = md_sections(plan_md)
    cards, specials = cards_py()
    d = tv_data()

    # 1. 소개서 · 3. 규칙서 — 문서 모음 탭 그대로
    pandoc("<h1>쿠키 살인 사건</h1><p>작품 소개서 · 두 사람의 알리바이 2인 머더미스터리 공모전</p>" + section(hub, "intro"), "html", out / "1_게임소개서.docx", OLD / "1_게임소개서.docx")
    # 3. 규칙서 — 플레이어 룰북 PDF (원본 docs/rulebook.html, tools/build_rulebook.py 가 뽑는다)
    shutil.copy(ROOT / "docs" / "쿠키살인사건_룰북.pdf", out / "3_게임규칙서_룰북.pdf")
    for n in ("범인핸드아웃", "형사핸드아웃", "엔딩책자"):   # A5 책자 (tools/build_booklets.py)
        shutil.copy(ROOT / "docs" / f"쿠키살인사건_{n}.pdf", out / f"4_{n}.pdf")

    # 2. 롤카드 및 시스템
    ho_c = find(ho, "범인 HO")
    ho_c = re.sub(r"^### ", "## ", ho_c, flags=re.M)
    role = "\n\n".join([
        "2인 대립형 취조 머더미스터리 · 범인 1명, 형사 1명 · GM 없음 · 약 75분 (취조 50분)",
        "# 1. 시스템", demote(find(plan, "8."), 1),
        "# 2. 캐릭터", demote(find(plan, "5."), 1),
        "# 3. 구성물", demote(find(plan, "9."), 1),
        "# 롤카드 ① — 공용 프롤로그", find(ho, "공용 프롤로그"),
        "# 롤카드 ② — 범인", ho_c,
        "# 롤카드 ③ — 형사", find(ho, "형사 HO"),
    ])
    pandoc(role, "markdown", out / "2_롤카드_및_시스템.docx", OLD / "2_롤카드_및_시스템.docx")

    # 엔딩 책자
    ends = [c for c in cards if c["kind"] == "ending"]
    book = ["판결이 끝난 뒤에 연다. 티비가 부른 엔딩 카드를 뒤집어 읽고, 카드가 가리키면 이 책자의 그 대목을 읽는다. 히든 엔딩이 열렸을 때만 마지막에 그녀의 이야기를 읽는다.", "",
            "# 엔딩 카드 뒷면", ""]
    for c in ends:
        book += [f"## {c['id']} 「{c['code']}」 — {c['title']}", "", f"*{c.get('cond','')}*", "", c.get("back", ""), ""]
    book += ["# 엔딩 S1 — 쿠키는 두 개", "", find(ho, "엔딩 S1"), "", "# 엔딩 S2 — 하나만 했다", "", find(ho, "엔딩 S2"), "", "# 엔딩 S3 — 9시 뉴스", "", find(ho, "엔딩 S3"), "", "# 엔딩 S4 — 푹", "", find(ho, "엔딩 S4"), "",
             "# 그녀의 이야기", "", find(ho, "그녀의 이야기")]
    pandoc("\n".join(book), "markdown", out / "엔딩책자_스포일러.docx", OLD / "엔딩책자_스포일러.docx")

    # 정답 봉투
    pandoc(answer_sheet(d, cards, specials, plan), "markdown", out / "정답봉투_스포일러.docx", OLD / "정답봉투_스포일러.docx")

    # 기획서 전체 (스포일러) — 한 장짜리 HTML
    css = ("body{max-width:860px;margin:2em auto;padding:0 16px;font:16px/1.7 'Gowun Batang',serif;color:#2a2118;background:#f4ead6}"
           "table{border-collapse:collapse;width:100%;margin:1em 0;font-size:14px}td,th{border:1px solid #b9a27a;padding:.4em .6em;vertical-align:top}"
           "th{background:#e6d6b4}h1,h2{font-family:'Nanum Gothic Coding',monospace}")
    pandoc(plan_md, "markdown", out / "5_기획서_전체_스포일러.html",
           extra=["-s", "--metadata", "title=쿠키 살인 사건 — 기획서", "-V", f"header-includes=<style>{css}</style>"])

    # 카드 · 티비
    for src, dst in [("cards/쿠키살인사건_33장_양면인쇄.pdf", "쿠키살인사건_33장_양면인쇄.pdf"),
                     ("cards/쿠키살인사건_앞뒤_전체비교_33장.png", "쿠키살인사건_앞뒤_전체비교_33장.png"),
                     ("tv/index.html", "티비_쿠키살인사건.html")]:
        shutil.copy(ROOT / src, out / dst)
    for f in sorted(out.iterdir()):
        print(f.name, f.stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1:])

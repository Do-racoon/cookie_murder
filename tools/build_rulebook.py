"""플레이어 룰북 — 원본 하나(docs/rulebook.html)에서 PDF 와 문서 모음 룰북 탭을 뽑는다.

    python3 tools/build_rulebook.py           # PDF 를 만들고 룰북 탭을 다시 그린다
    python3 tools/build_rulebook.py --check   # 룰북 탭이 원본과 같은지만 본다 (check.py 용)

룰북 탭은 손으로 고치지 않는다 — docs/rulebook.html 을 고치고 이걸 돌린다.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "rulebook.html"
HUB = ROOT / "docs" / "index.html"
PDF = ROOT / "docs" / "쿠키살인사건_룰북.pdf"


def tab_html():
    """원본의 <!--RB--> 구간을 문서 모음 탭에 맞게 — 쪽 틀과 쪽 번호를 걷어 낸다."""
    src = SRC.read_text(encoding="utf-8")
    body = re.search(r"<!--RB-->(.*?)<!--/RB-->", src, re.S).group(1)
    body = re.sub(r'<div class="folio">.*?</div>', "", body, flags=re.S)
    body = re.sub(r'<section class="page" id="rb\d+">', "", body)
    body = body.replace("</section>", "")
    # 같은 절 제목이 두 쪽에 걸쳐 두 번 나오면 탭에서는 한 번만
    seen = set()

    def once(m):
        if m.group(0) in seen:
            return ""
        seen.add(m.group(0))
        return m.group(0)
    body = re.sub(r"<h2>.*?</h2>", once, body, flags=re.S)
    body = re.sub(r'<table(?![^>]*class="quick")', '<div class="tw"><table', body)
    body = body.replace('<table class="quick"', '<div class="tw"><table class="quick"')
    body = body.replace("</table>", "</table></div>")
    body = re.sub(r"\n\s*\n+", "\n", body).strip()
    lead = ('<p class="lead">2인 취조 머더미스터리. 범인 1명, 형사 1명, GM 없음, 약 75분. 이 룰북은 두 사람이 같이 읽습니다. '
            '각자의 핸드아웃은 혼자 읽습니다. <a href="쿠키살인사건_룰북.pdf">인쇄용 PDF</a></p>')
    return '<div class="read">\n' + lead + "\n" + body + "\n</div>"


def hub_with(tab):
    hub = HUB.read_text(encoding="utf-8")
    return re.sub(r'(<section class="panel" id="rule" role="tabpanel">).*?(</section>)',
                  lambda m: m.group(1) + tab + m.group(2), hub, count=1, flags=re.S)


def make_pdf():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = b.new_page()
        pg.goto(SRC.as_uri())
        pg.evaluate("document.fonts.ready")
        pg.wait_for_timeout(400)
        # 쪽이 넘치면 알린다 — A5 한 쪽에 다 들어가야 한다
        over = pg.evaluate("""[...document.querySelectorAll('.page')].filter(s=>s.scrollHeight>s.clientHeight+2).map(s=>s.id||'cover')""")
        pg.pdf(path=str(PDF), width="148mm", height="210mm", print_background=True,
               margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        b.close()
    return over


def main(argv):
    tab = tab_html()
    if "--check" in argv:
        ok = HUB.read_text(encoding="utf-8") == hub_with(tab)
        print("OK   룰북 탭이 docs/rulebook.html 과 같다" if ok else
              "FAIL 룰북 탭이 docs/rulebook.html 과 다르다 — python3 tools/build_rulebook.py 를 돌려라")
        return 0 if ok else 1
    HUB.write_text(hub_with(tab), encoding="utf-8")
    over = make_pdf()
    print(f"{PDF.relative_to(ROOT)} · 룰북 탭 다시 그림" + (f" · 넘친 쪽: {over}" if over else ""))
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

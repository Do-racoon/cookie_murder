"""핸드아웃 두 권과 엔딩 책자를 A5 PDF 로 뽑는다 — 룰북과 같은 모양.

    python3 tools/build_booklets.py

원문은 text/핸드아웃.md (Claude 문서에서 내보낸 것) 그대로다. 이 스크립트는 글을 고치지 않고
나누고 앉히기만 한다.

핸드아웃의 기억 ①~④·비밀 ①~③은 한 장씩 따로 떼어 봉인하는 묶음이다(사용자, 12/08).
묶음마다 앞표지(봉인 면) → 본문 → 뒤표지로 짝수 쪽을 채워, 양면 인쇄하면 묶음이 낱장 경계에서
나뉜다. 앞표지와 뒤표지를 오른쪽 가장자리에서 스티커로 이으면 뜯기 전에는 안이 보이지 않는다.
겉에는 기억·비밀의 번호만 쓴다 — 제목(「첫 살인」 등)은 안쪽에만.
엔딩 책자는 예전처럼 한 권, 갈래 앞마다 「멈춤」 쪽을 둔다.
"""
import pathlib
import re
import sys

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
HO = ROOT / "text" / "핸드아웃.md"
OUT = ROOT / "docs"
FONTS = (ROOT / "design" / "fonts").as_uri()
IMG = (ROOT / "docs" / "img").as_uri()

CSS = """
@font-face{font-family:"RB Batang";src:url("%(f)s/GowunBatang-400-subset.ttf");font-weight:400}
@font-face{font-family:"RB Batang";src:url("%(f)s/GowunBatang-700-subset.ttf");font-weight:700}
@font-face{font-family:"RB Mono";src:url("%(f)s/NanumGothicCoding-400-subset.ttf");font-weight:400}
@font-face{font-family:"RB Mono";src:url("%(f)s/NanumGothicCoding-700-subset.ttf");font-weight:700}
:root{--paper:#f3ead8;--paper2:#e7d9bd;--kraft:#dcc8a4;--ink:#1b150e;--dim:#5d5039;--rule:#9d865c;--stamp:#9d3528;--bronze:#7d5218}
@page{size:148mm 210mm;margin:15mm 14mm 17mm;background:#f3ead8;
  @bottom-left{content:"쿠키 살인 사건 · %(name)s";font:7pt "RB Mono",monospace;color:#5d5039;border-top:.5pt solid #9d865c;vertical-align:top;padding-top:1.6mm}
  @bottom-right{content:counter(page);font:7pt "RB Mono",monospace;color:#5d5039;border-top:.5pt solid #9d865c;vertical-align:top;padding-top:1.6mm}}
@page:first{margin:0;background:#dcc8a4;@bottom-left{content:none;border:0}@bottom-right{content:none;border:0}}
html{background:var(--paper);-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;font-family:"RB Batang",serif;color:var(--ink);font-size:10.5pt;line-height:1.75;word-break:keep-all}
p{margin:0 0 2.6mm;orphans:2;widows:2}
strong{font-weight:700}
em{font-style:normal;color:var(--dim)}
hr{border:0;border-top:1px solid var(--rule);margin:4mm 0}
.cover{height:210mm;width:148mm;background:var(--kraft);display:flex;flex-direction:column;justify-content:center;text-align:center;padding:0 16mm;box-sizing:border-box;break-after:page}
.cover .kicker{font:700 9pt "RB Mono",monospace;letter-spacing:.2em;color:var(--stamp)}
.cover h1{font-size:28pt;margin:6mm 0 2mm;line-height:1.3}
.cover .sub{font-size:12pt;color:var(--dim)}
.cover .seal{margin:14mm auto 0;border:1.5px solid var(--ink);padding:4mm 5mm;font-size:9.6pt;line-height:1.7;max-width:96mm}
.cover .seal b{display:block;font:700 9pt "RB Mono",monospace;color:var(--stamp);margin-bottom:1.5mm}
.part{break-before:page}
.part h2{font-size:15pt;margin:0 0 1.5mm;line-height:1.35}
.part .when{font:700 8.4pt "RB Mono",monospace;color:var(--paper);background:var(--stamp);display:inline-block;padding:.6mm 2.4mm;margin-bottom:5mm}
.part .when.open{background:var(--ink)}
.part h2+.when{margin-top:1mm}
.rule-line{border-bottom:2px solid var(--ink);margin:0 0 3mm}
.stop{break-before:page;break-after:page;height:178mm;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:var(--dim)}
.cover .face{width:34mm;height:34mm;object-fit:cover;border-radius:50%%;border:1.5px solid var(--ink);margin:0 auto 7mm;display:block;filter:sepia(.25)}
.art{width:100%%;margin:0 0 4mm;border:1px solid var(--rule)}
.stop .big{font:700 30pt "RB Mono",monospace;color:var(--rule);line-height:1}
.stop p{font-size:10pt;margin-top:5mm}
.stop b{color:var(--stamp)}
.sealface{position:relative;height:210mm;width:148mm;background:var(--kraft);display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;padding:0 18mm;box-sizing:border-box;overflow:hidden}
.sealface .kicker{font:700 9pt "RB Mono",monospace;letter-spacing:.2em;color:var(--dim)}
.sealface h1{font-size:40pt;margin:5mm 0 0;line-height:1.2}
.sealface .stamp{margin:10mm auto 9mm;width:34mm;height:34mm;border:2.2px solid var(--stamp);border-radius:50%%;display:flex;align-items:center;justify-content:center;
  font:700 17pt "RB Mono",monospace;letter-spacing:.3em;color:var(--stamp);transform:rotate(-8deg);box-shadow:inset 0 0 0 3px var(--kraft),inset 0 0 0 4px var(--stamp)}
.sealface .how{border-top:1.2px solid var(--ink);border-bottom:1.2px solid var(--ink);padding:3.5mm 0;font-size:10pt;line-height:1.75;max-width:100mm}
.sealface .how b{color:var(--stamp)}
.sticker{position:absolute;right:-11mm;top:50%%;margin-top:-11mm;width:22mm;height:22mm;border:1.2px dashed var(--dim);border-radius:50%%}
.sticker span{position:absolute;right:13mm;top:50%%;transform:translateY(-50%%);font:7pt "RB Mono",monospace;color:var(--dim);white-space:nowrap;writing-mode:vertical-rl}
.sealback{position:relative;height:210mm;width:148mm;background:var(--kraft);display:flex;align-items:flex-end;justify-content:center;padding-bottom:16mm;box-sizing:border-box;overflow:hidden;
  font:7.5pt "RB Mono",monospace;color:var(--dim);letter-spacing:.12em}
.sealback .sticker{right:auto;left:-11mm}
.blank{height:1px}
"""

FOOT = ('<div style="width:100%;margin:0 14mm;font:7pt sans-serif;color:#5d5039;display:flex;justify-content:space-between;'
        'border-top:0.5px solid #9d865c;padding-top:1.5mm"><span>쿠키 살인 사건 · %s</span><span class="pageNumber"></span></div>')


EUL = {"①": "을", "②": "를", "③": "을", "④": "를"}   # 일·이·삼·사 — 받침에 맞춘 조사


def sections(md, level):
    """'#'*level 제목 단위로 (제목, 본문) 목록."""
    pat = re.compile(r"^%s (.+)$" % ("#" * level), re.M)
    hs = list(pat.finditer(md))
    out = []
    for i, m in enumerate(hs):
        end = hs[i + 1].start() if i + 1 < len(hs) else len(md)
        out.append((m.group(1).strip(), md[m.end():end].strip()))
    return out


def clean(md):
    """Claude 문서 내보내기의 찌꺼기만 정리한다 — 글은 건드리지 않는다."""
    md = md.replace("&#32;", "").replace("&#91;", "[").replace("[]()", "").replace("\\]", "]").replace("\\~", "~")
    md = re.sub(r"\n-{3,}\s*$", "", md.strip())          # 끝의 구분선
    # 한 줄 전체가 *…* 인 안내문 속의 굵게 표시가 짝이 안 맞아 별표가 새는 것
    def fix(m):
        inner = m.group(1).replace("**", "").replace("\\[", "[").replace("\\]", "]")
        return "*" + inner + "*"
    md = re.sub(r"^\*(.+)\*$", fix, md, flags=re.M)
    return md


def html(md):
    return markdown.markdown(clean(md), extensions=["sane_lists"])


def stop(label, who):
    return (f'<div class="stop"><div class="big">멈춤</div>'
            f'<p>다음 장은 <b>{label}</b>입니다.<br>{who}</p></div>').replace(">STOP<", ">멈춤<")


def part(title, when, body, open_=False, art=None):
    cls = "when open" if open_ else "when"
    img = f'<img class="art" src="{IMG}/{art}" alt="">' if art else ""
    return f'<section class="part"><h2>{title}</h2><div class="{cls}">{when}</div><div class="rule-line"></div>{img}{html(body)}</section>'


def cover(kicker, title, sub, seal_title, seal, face=None):
    img = f'<img class="face" src="{IMG}/{face}" alt="">' if face else ""
    return (f'<section class="cover">{img}<div class="kicker">{kicker}</div><h1>{title}</h1><div class="sub">{sub}</div>'
            f'<div class="seal"><b>{seal_title}</b>{seal}</div></section>')


def doc(name, inner):
    return (f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{name}</title>'
            f'<style>{CSS % {"f": FONTS, "name": name}}</style></head><body>{inner}</body></html>')


def sealface(who, label, call):
    return (f'<section class="sealface"><div class="kicker">쿠키 살인 사건 · {who}</div><h1>{label}</h1>'
            f'<div class="stamp">봉인</div>'
            f'<div class="how">티비가 <b>{call}</b>고 할 때만 뜯습니다.<br>뜯은 뒤에도 상대에게 보여 주지 않습니다.</div>'
            f'<div class="sticker"><span>봉인 스티커</span></div></section>')


def sealback(who, label):
    return f'<section class="sealback">쿠키 살인 사건 · {who} · {label}<div class="sticker"></div></section>'


def build():
    md = HO.read_text(encoding="utf-8")
    top = dict(sections(md, 2))

    # 범인
    crim = dict(sections(top["범인 HO"], 3))
    mem = [(k, v) for k, v in crim.items() if k.startswith("기억")]
    segs = [("시작", cover("쿠키 살인 사건", "범인", "핸드아웃", "혼자 읽습니다",
                  "지금은 이 책자의 <strong>시작 페이지</strong>만 읽습니다.<br>기억 ①~④는 따로 봉인되어 있습니다. 티비가 "
                  "“▶ 범인: 기억 ①을 읽는다”처럼 부를 때 그 봉인만 뜯습니다.<br>상대에게 보여 주지 않습니다.", face="killer.jpg")
             + part("시작 페이지", "지금 읽습니다", crim["시작 페이지"], open_=True), ("범인", "핸드아웃"))]
    for k, v in mem:
        num = re.search(r"기억 (\S)", k).group(1)
        call = "“▶ 범인: 기억 %s%s 읽는다”" % (num, EUL[num])
        segs.append((f"기억 {num}", sealface("범인", f"기억 {num}", call)
                     + part(k, f"▶ 범인: 기억 {num} — 티비가 부를 때만", v), ("범인", f"기억 {num}")))
    yield "범인핸드아웃", "범인 핸드아웃", segs

    # 형사 — 본문과 비밀 ①~③ 을 가른다
    det = top["형사 HO"]
    pieces = re.split(r"^(\*\*비밀 (\S) — [^*]+\*\*)", det, flags=re.M)
    main = pieces[0]
    secrets = []
    rest_after = ""
    for i in range(1, len(pieces), 3):
        head, num, body = pieces[i], pieces[i + 1], pieces[i + 2]
        # 마지막 비밀 뒤의 다른 절(동생의 이름 등)은 본문으로 되돌린다
        m = re.search(r"^\*\*(?!비밀)[^*]+\*\*", body, flags=re.M)
        if m:
            rest_after += "\n\n" + body[m.start():]
            body = body[:m.start()]
        secrets.append((num, body.strip()))
    segs = [("본문", cover("쿠키 살인 사건", "형사", "핸드아웃", "혼자 읽습니다",
                  "지금은 이 책자의 <strong>본문</strong>만 읽습니다.<br>비밀 ①~③은 따로 봉인되어 있습니다. 티비가 "
                  "“▶ 형사: 비밀 ①을 읽는다”처럼 부를 때 그 봉인만 뜯습니다.<br>상대에게 보여 주지 않습니다.", face="detective.jpg")
             + part("형사", "지금 읽습니다", main + rest_after, open_=True), ("형사", "핸드아웃"))]
    for num, body in secrets:
        call = "“▶ 형사: 비밀 %s%s 읽는다”" % (num, EUL[num])
        segs.append((f"비밀 {num}", sealface("형사", f"비밀 {num}", call)
                     + part(f"비밀 {num}", f"▶ 형사: 비밀 {num} — 티비가 부를 때만", body), ("형사", f"비밀 {num}")))
    yield "형사핸드아웃", "형사 핸드아웃", segs

    # 엔딩 책자
    s1 = next(k for k in top if k.startswith("엔딩 S1"))
    s2 = next(k for k in top if k.startswith("엔딩 S2"))
    s3 = next(k for k in top if k.startswith("엔딩 S3"))
    s4 = next(k for k in top if k.startswith("엔딩 S4"))
    inner = cover("쿠키 살인 사건", "엔딩 책자", "끝까지 덮어 둡니다", "펼치지 않습니다",
                  "티비나 엔딩 카드가 가리킬 때만, 가리킨 쪽만 엽니다.")
    for k, label in [(s1, "엔딩 S1"), (s2, "엔딩 S2"), (s3, "엔딩 S3"), (s4, "엔딩 S4"), ("그녀의 이야기", "숨은 이야기")]:
        inner += stop(label, "티비나 엔딩 카드가 가리킬 때만 넘깁니다.")
        art = {"엔딩 S3": "news-prosecutor.jpg", "숨은 이야기": "family-frame.jpg"}.get(label)
        inner += part(k, "가리킬 때만", top[k], art=art)
    yield "엔딩책자", "엔딩 책자", [("", inner, None)]


def main():
    from playwright.sync_api import sync_playwright
    made = []
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
        def render(name, inner, path):
            tmp = OUT / ".booklet-tmp.html"
            tmp.write_text(doc(name, inner), encoding="utf-8")
            pg = b.new_page()
            pg.goto(tmp.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(300)
            pg.pdf(path=str(path), width="148mm", height="210mm", print_background=True, prefer_css_page_size=True)
            pg.close()
            tmp.unlink()
        from pypdf import PdfReader, PdfWriter
        for slug, name, segs in build():
            w = PdfWriter()
            for seg in segs:
                label, inner, back = seg
                part_pdf = OUT / ".seg.pdf"
                render(f"{name} · {label}" if label else name, inner, part_pdf)
                pages = list(PdfReader(str(part_pdf)).pages)
                if back:  # 봉인 묶음 — 짝수 쪽, 마지막은 뒤표지
                    pad = []
                    if len(pages) % 2 == 0:
                        render(name, '<div class="blank"></div>', OUT / ".blank.pdf")
                        pad += list(PdfReader(str(OUT / ".blank.pdf")).pages)
                    render(name, sealback(*back), OUT / ".back.pdf")
                    pad += list(PdfReader(str(OUT / ".back.pdf")).pages)
                    pages += pad
                for p_ in pages:
                    w.add_page(p_)
            out = OUT / f"쿠키살인사건_{slug}.pdf"
            with open(out, "wb") as f:
                w.write(f)
            for t in (".seg.pdf", ".blank.pdf", ".back.pdf"):
                (OUT / t).unlink(missing_ok=True)
            made.append(f"{out.name}({len(w.pages)}쪽)")
        b.close()
    print(" · ".join(made))


if __name__ == "__main__":
    sys.exit(main())

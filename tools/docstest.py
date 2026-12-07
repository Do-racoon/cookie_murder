# -*- coding: utf-8 -*-
"""문서 모음(docs/index.html)을 헤드리스 크롬으로 열어 검사한다.

    python3 tools/docstest.py
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = ROOT / "docs" / "index.html"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print(("OK   " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""))


def main():
    from playwright.sync_api import sync_playwright
    tk = json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))
    src = TARGET.read_text(encoding="utf-8")
    errors = []

    with sync_playwright() as p:
        chrome = pathlib.Path("/usr/bin/google-chrome")
        b = p.chromium.launch(**({"executable_path": str(chrome)} if chrome.exists() else {}),
                              args=["--allow-file-access-from-files", "--no-sandbox"])
        pg = b.new_page(viewport={"width": 1100, "height": 820})
        pg.on("console", lambda m: errors.append(m.text)
              if m.type == "error" and "Failed to load resource" not in m.text else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(TARGET.as_uri())
        pg.wait_for_timeout(900)

        got = pg.evaluate("""(()=>{const b=getComputedStyle(document.body);
            const t=document.querySelector('.tabs button[aria-selected=true]');
            const h=document.querySelector('h2');
            return {bg:b.backgroundColor, color:b.color, font:b.fontFamily,
                    size:b.fontSize, lh:b.lineHeight,
                    tab:t?getComputedStyle(t).color:null,
                    rule:h?getComputedStyle(h).borderBottomColor:null};})()""")

        def rgb(hex_):
            h = hex_.lstrip("#")
            return "rgb(%d, %d, %d)" % tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

        check("바탕이 방 색이다", got["bg"] == rgb(tk["color"]["bg"]), got["bg"])
        check("글자가 인광색이다", got["color"] == rgb(tk["color"]["phos"]), got["color"])
        check("본문 글꼴이 고운바탕이다", "Gowun Batang" in got["font"], got["font"])
        check("본문이 17px 이다", got["size"] == "17px", got["size"])
        check("고른 탭이 호박색이다", got["tab"] == rgb(tk["color"]["amber"]), got["tab"])
        check("콘솔 오류가 없다", not errors, errors[:3])
        b.close()

    check("옛 다크모드 분기가 없다", "prefers-color-scheme" not in src)
    check("인쇄용 스타일이 있다", "@media print" in src)
    check("구성이 카드 33장이다", "카드 33장" in src and "카드 22장" not in src and "카드 30장" not in src)
    # 플레이어 룰북은 게임 전에 둘이 같이 읽는다 — 그녀·판결의 답이 새어 나오면 안 된다 (2026-12-01)
    import re as _re
    rule = _re.search(r'<section class="panel" id="rule"[^>]*>(.*?)</section>', src, _re.S).group(1)
    leak = [w for w in ["그녀", "동생", "김서연", "다리 위", "마들렌", "전부 내가 했다", "하나만 했다", "갈래", "피의자 →", "→ S1", "→ S2"] if w in rule]
    check("플레이어 룰북에 스포일러(그녀·동생·이름·판결의 답)가 없다", not leak, leak)
    check("엔딩이 열이다", "엔딩은 열" in src and "엔딩은 다섯" not in src and "엔딩은 아홉" not in src)

    print()
    bad = RESULTS.count(False)
    print("%d/%d 통과" % (len(RESULTS) - bad, len(RESULTS)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

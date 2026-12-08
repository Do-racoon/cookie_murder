import re
# -*- coding: utf-8 -*-
"""티비를 헤드리스 크롬으로 열어 검사한다.

    python3 tools/tvtest.py [열어 볼 파일]

기본은 tv/index.html (tools/build.py 가 만든 판). 검사마다 OK/FAIL 한 줄을 찍고,
FAIL 이 하나라도 있으면 종료코드 1 로 끝난다.
"""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGET = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tv" / "index.html"

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(ok)
    print(("OK   " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""))


def main():
    from playwright.sync_api import sync_playwright

    errors = []
    with sync_playwright() as p:
        chrome = pathlib.Path("/usr/bin/google-chrome")
        b = p.chromium.launch(
            # 크롬이 없는 컨테이너에서는 Playwright 에 딸린 chromium 을 쓴다
            **({"executable_path": str(chrome)} if chrome.exists() else {}),
            args=["--allow-file-access-from-files", "--no-sandbox"],
        )
        pg = b.new_page(viewport={"width": 1100, "height": 900})
        # 바깥 CDN(qrcode)은 이 컨테이너에서 못 받는다 — 스크립트 오류만 센다
        pg.on("console", lambda m: errors.append(m.text)
               if m.type == "error" and "Failed to load resource" not in m.text else None)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(TARGET.as_uri())
        pg.wait_for_timeout(900)

        check("콘솔 오류가 없다", not errors, errors[:3])
        ver = pg.evaluate("DEFAULT_DATA.version")
        check("DEFAULT_DATA.version 이 64 이다", ver == 64, ver)

        e2 = pg.evaluate("(DEFAULT_DATA.endings.find(e=>e.id==='E2')||{}).code")
        check("엔딩 E2 코드가 쇼트브레드다", e2 == "쇼트브레드", e2)

        ends = pg.evaluate("DEFAULT_DATA.endings")
        check(
            "엔딩이 열 장이고 id 가 E1~E10 다",
            [e["id"] for e in ends] == ["E%d" % i for i in range(1, 11)],
            [e["id"] for e in ends],
        )
        codes = [e.get("code") for e in ends]
        check("엔딩 쿠키 이름이 열 개 다 다르다", len(set(codes)) == 10, codes)

        keys = pg.evaluate("VQ.map(q=>q.k)")
        check("판결 질문이 기소·자수서 둘이다", keys == ["charge", "confess"], keys)

        grid = pg.evaluate(
            """(()=>{const o={};for(const c of ["all","split","her"])
               for(const f of ["S1","S2","none"])
                 o[c+"/"+f]=VGRID[c+"/"+f];
               return o;})()"""
        )
        check("3×3 아홉 칸이 서로 다른 엔딩 하나씩이다",
              sorted(grid.values()) == ["E%d" % i for i in range(1, 10)], grid)
        check("S1×전부묶기는 E1 이다", grid.get("all/S1") == "E1", grid.get("all/S1"))
        check("못냄×가르기는 E4 다", grid.get("split/none") == "E4", grid.get("split/none"))

        # 알림 띠가 본문 첫 줄을 덮지 않는다 — 화면 아래쪽에 있어야 한다
        box = pg.evaluate("""(()=>{ showTick('검사용 알림'); const t=document.getElementById('ticker');
            const sc=document.querySelector('.screen'); const b=document.getElementById('body');
            const r=t.getBoundingClientRect(), s=sc.getBoundingClientRect(), bb=b.getBoundingClientRect();
            return {hidden:t.hidden, tickTop:r.top, bodyTop:bb.top, scrTop:s.top, scrH:s.height}; })()""")
        check("알림 띠가 보인다", box["hidden"] is False, box)
        check(
            "알림 띠가 화면 아래쪽에 있다",
            box["tickTop"] > box["scrTop"] + box["scrH"] * 0.6,
            box,
        )

        # 티비의 색과 design/tokens.json 이 어긋나지 않는다
        import json as _json
        tk = _json.loads((ROOT / "design" / "tokens.json").read_text(encoding="utf-8"))
        css = pg.evaluate(
            "(()=>{const s=getComputedStyle(document.documentElement);const o={};"
            "for(const v of %s) o[v]=s.getPropertyValue(v).trim(); return o;})()"
            % _json.dumps(list(tk["fromTv"].values()))
        )
        drift = {
            name: (tk["color"][name], css.get(var))
            for name, var in tk["fromTv"].items()
            if css.get(var, "").lower() != tk["color"][name].lower()
        }
        check("tokens.json 의 색이 티비와 같다", not drift, drift)

        sp = pg.evaluate("DEFAULT_DATA.specials||[]")
        check("특수 카드가 다섯 장이다 — 일기장은 핸드아웃", len(sp) == 5, len(sp))
        check(
            "특수 카드 id 가 X2~X6 이다",
            [x.get("id") for x in sp] == ["X2", "X3", "X4", "X5", "X6"],
            [x.get("id") for x in sp],
        )
        diary = pg.evaluate(
            "(DEFAULT_DATA.cards.K6.hotspots||[]).filter(h=>/일기장/.test(h.hint||''))"
        )
        check("일기장 지점은 카드가 아니라 비밀 ③을 가리킨다",
              len(diary) == 1 and not diary[0].get("card")
              and "비밀 ③" in diary[0].get("hint", ""), diary)
        check("특수 카드에 본문이 없다 — 글은 카드에만 있다",
              not any(x.get("text") for x in sp),
              [x["id"] for x in sp if x.get("text")])

        hooked = pg.evaluate(
            "Object.entries(DEFAULT_DATA.cards).flatMap(([id,c])=>"
            "(c.hotspots||[]).filter(h=>h.card).map(h=>id+':'+h.card))"
        )
        check(
            "지점 네 곳에 카드가 매달려 있다",
            sorted(hooked) == ["B3:X5", "B5:X4", "K2:X2", "K6:X3"],
            sorted(hooked),
        )
        check(
            "G1 본문이 X6 을 꺼내라고 한다",
            "X6" in (pg.evaluate("DEFAULT_DATA.cards.G1.text") or ""),
        )
        check(
            "G3 에서 비밀 ③ 지시가 빠졌다",
            "비밀 ③" not in (pg.evaluate("DEFAULT_DATA.cards.G3.text") or ""),
        )

        # 자수서는 언제나 쓸 수 있다 — 3막 범인의 질문은 답이 없는 독백이 됐다 (2026-12-07)
        r = pg.evaluate("""(()=>{ try{ setRoleCode("TV","T9"); start();
          const a=confessOpen(); setVerdict("charge","all"); setVerdict("confess","S1"); const b=(S.verdict||{}).confess;
          setVerdict("confess","none"); const c=S.verdict.confess;
          return {a,b,c}; }catch(err){ return {err:String(err)}; } })()""")
        check("자수서는 처음부터 쓸 수 있다", r.get("a") is True and r.get("b") == "S1", r)
        check("못 썼다는 언제나 고를 수 있다", r.get("c") == "none", r)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; enterCode("G2"); S.found.D.push("G2#0");
          const q=askByKey("herReason"); const before=JSON.stringify(S.memPart.D[3]||[]); setChannel(4); const body=document.getElementById('body').innerText;
          answerMemory("내가 그녀를 기억하고 싶으니까"); const after=JSON.stringify(S.memPart.D[3]||[]);
          enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리"); const line=S.log[0].text;
          return {ask:q.q.ask, mono:!!q.q.monologue, body, before, after, line, act:S.act.D}; })()""")
        check("3막 범인의 질문은 「나는 왜 쿠키를 피에 찍어서 먹을까?」 — 답하지 않는 독백", r["ask"] == "나는 왜 쿠키를 피에 찍어서 먹을까?" and r["mono"] and "답하지 않는다" in r["body"], r["ask"])
        check("독백 질문에는 답이 들어가지 않는다", r["before"] == r["after"], [r["before"], r["after"]])
        check("판결로 넘어갈 때 범인의 독백이 뜬다", r["act"] == 4 and "내가 그녀를 기억하고 싶으니까" in r["line"], r["line"])

        # 문서 모음의 핸드아웃 탭도 새 목표 문구여야 한다
        hub = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        check("문서 모음 핸드아웃 탭에 옛 범인 목표가 없다", "이름을 듣고 나면 선택해야 한다" not in hub)
        check("문서 모음 핸드아웃 탭에 형사 목표 새 문장이 있다 — 동생을 지켜라(스토커)", "동생 곁을 맴돌던 스토커" in hub and "동생의 비밀을 지켜라" not in hub)

        # ── 4차 플레이테스트 뒤 (2026-12-08) ──
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; enterCode("G1"); answerMemory("다리"); const a=S.act.D;
          enterCode("G2"); S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리"); const b=S.act.D;
          const q1=DEFAULT_DATA.memory[0].asks[1]; return {a,b,vic:askHit(q1,"피해자"),her:askHit(q1,"그녀"),sis:askHit(q1,"내 동생")}; })()""")
        check("3막 형사의 질문은 다리 사진(G5)을 연 뒤에야 나타난다 — G1 만 열고는 '다리'가 안 먹는다", r["a"] == 3 and r["b"] == 4, r)
        check("1막 형사의 질문은 '피해자'로는 안 풀린다(그녀·내 동생은 된다)", r["vic"] is False and r["her"] and r["sis"], r)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=2; S.memDone.D=[1]; enterCode("B3"); S.found.D.push("B3#0");
          const q=DEFAULT_DATA.memory[1].asks[1];
          answerMemory("그녀"); const near=S.log[0].text, l0=S.ansLockUntil||0, p0=JSON.stringify(S.memPart.D[2]||[]);
          answerMemory("형사"); const bad=S.log[0].text, l1=S.ansLockUntil>Date.now();
          const n=S.log.length; answerMemory("어머니"); const blocked=S.log.length===n && !(S.memPart.D[2]||[]).length;
          S.ansLockUntil=0; answerMemory("어머니"); answerMemory("피의자"); const passed=[S.act.D, JSON.stringify(S.memWrong||[]), route()];
          S=freshState(); start(); S.act.D=2; S.memDone.D=[1]; enterCode("B3"); S.found.D.push("B3#0"); answerMemory("어머니"); answerMemory("김서연");
          return {ask:q.ask, near, l0, p0, bad, l1, blocked, passed, okAct:S.act.D, okWrong:(S.memWrong||[]).length}; })()""")
        check("2막 형사의 질문은 이름을 적으라고 한다", "이름을 적어라" in r["ask"], r["ask"])
        check("'그녀'·'진짜 범인'은 오답이 아니라 「이름을 성까지 적는다」 — 잠기지도 넘어가지도 않는다", "이름을 성까지" in r["near"] and not r["l0"] and r["p0"] == "[]", r)
        check("틀리면 10초 동안 답이 잠긴다 — 그동안은 맞는 답도 안 들어간다", "10초 동안" in r["bad"] and r["l1"] and r["blocked"], r)
        check("이름이 아닌 답으로 틀린 채 넘어가면 3막, 마들렌은 닫힌다", r["passed"] == [3, '["2#1"]', "plain"], r["passed"])
        check("김서연을 적으면 맞고 3막", r["okAct"] == 3 and r["okWrong"] == 0, r)
        # ── 엔딩 갈래 (2026-12-07: 모든 질문을 맞히면 마들렌) ──
        g = pg.evaluate("""(()=>{ const R={}; const S3=()=>{ S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; };
          const ALL=()=>{ S.memPart.D[1]=[0,1]; S.memPart.D[2]=[0,1]; };
          const lastLog=()=>S.log[0].text;
          try{
          const E=DEFAULT_DATA.endings; R.n=E.length; R.last=E[E.length-1];
          const a3=DEFAULT_DATA.memory.find(m=>m.from===3).asks.map(q=>q.key); R.keys=a3;
          S3(); enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리"); R.det=[route(),confessOpen(),S.act.D];
          S3(); endAct3(); endAct3(); R.end=[route(),S.act.D,lastLog()];
          answerMemory("다리"); R.culBridge=qDone("bridge");
          S3(); ALL(); enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리");
          setVerdict("charge","all"); setVerdict("confess","S1"); setVerdict("open",""); R.both=lastLog(); R.bothRoute=route();
          S3(); ALL(); S.memWrong=["2#1"]; enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리"); R.wrong=[route(), JSON.stringify(verdictPick({charge:"all",confess:"S1"}))];
          S3(); endAct3(); endAct3(); setVerdict("charge","her"); setVerdict("confess","none"); R.none=verdictPick(S.verdict);
          S3(); endAct3(); setChannel(1); setChannel(4); endAct3(); R.arm=S.act.D;
          S3(); setChannel(4); R.act3hint=document.getElementById('body').innerText;
          S=freshState(); start(); setChannel(4); R.act1hint=document.getElementById('body').innerText;
          S3(); endAct3(); const saved=JSON.parse(JSON.stringify(S)); S=migrateState(saved); R.armReload=[!!S.endArm,S.act.D];
          endAct3(); R.armReload.push(S.act.D);
          const bad1=Object.assign(JSON.parse(JSON.stringify(DEFAULT_DATA)),{memory:[]});
          const bad2=JSON.parse(JSON.stringify(DEFAULT_DATA)); bad2.memory[2].asks.reverse();
          R.mig=[JSON.stringify(migrate(bad1).memory)===JSON.stringify(DEFAULT_DATA.memory),
                 JSON.stringify(migrate(bad2).memory)===JSON.stringify(DEFAULT_DATA.memory)];
          }catch(e){ R.err=String(e); } return R; })()""")
        check("갈래 검사가 오류 없이 돈다", "err" not in g, g.get("err"))
        check("엔딩이 열 장이고 마지막이 히든 마들렌이다",
              g.get("n") == 10 and (g.get("last") or {}).get("id") == "E10"
              and (g.get("last") or {}).get("code") == "마들렌" and (g.get("last") or {}).get("hidden") is True, g.get("last"))
        check("3막 질문에 herReason·bridge 이름표", sorted(k or "" for k in (g.get("keys") or [])) == ["bridge", "herReason"], g.get("keys"))
        check("앞 막 질문을 안 맞힌 채 다리만 맞히면 보통 갈래, 자수서는 열려 있다, 4막", g.get("det") == ["plain", True, 4], g.get("det"))
        check("시간이 끝나도 판결로 가고, 범인의 독백이 뜬다", (g.get("end") or [None])[:2] == ["plain", 4] and "내가 그녀를 기억하고 싶으니까" in (g.get("end") or ["","",""])[2], g.get("end"))
        check("시간이 끝난 뒤에는 형사의 질문이 닫힌다", g.get("culBridge") is False, g.get("culBridge"))
        check("모든 질문을 맞히면 고른 엔딩 뒤에 마들렌", g.get("bothRoute") == "both" and "페이스트리" in (g.get("both") or "") and "마들렌" in (g.get("both") or ""), g.get("both"))
        check("2막 형사의 질문을 틀린 채 넘어가면 마들렌은 없다", g.get("wrong") == ["plain", '["E1"]'], g.get("wrong"))
        check("다 못 맞혀도 엔딩은 두 서류가 정한다 (E4 고정 없음)", g.get("none") == ["E5"], g.get("none"))
        check("한 번만 누르고 채널을 옮기면 넘어가지 않는다", g.get("arm") == 3, g.get("arm"))
        check("옛 설계·바꾼 질문은 저장소 질문으로 되돌린다", g.get("mig") == [True, True], g.get("mig"))
        check("3막 화면은 '두 질문을 모두'라고 하지 않고 형사의 질문으로 판결에 간다고 한다",
              "두 질문을 모두 맞혀야" not in (g.get("act3hint") or "") and "형사의 질문을 맞히면 판결" in (g.get("act3hint") or ""))
        check("한 번 누른 뒤 새로고침하면 대기가 풀린다 — 한 번 더 눌러도 판결로 가지 않는다",
              g.get("armReload") == [False, 3, 3], g.get("armReload"))
        check("1막 화면은 여전히 두 질문을 모두 맞혀야 한다고 한다", "두 질문을 모두 맞혀야" in (g.get("act1hint") or ""))

        # ── 서랍 문 · 비비기 멘트 · 히든 엔딩 순서 · 잠금 안내 (2026-11-25 오후) ──
        def tap(card, x, y):
            pg.evaluate(f"(()=>{{ if(!$('shutter').hidden) closeSheet(); viewCard='{card}'; ch=2; render();}})()")
            box = pg.evaluate("(()=>{const L=document.querySelector('.photo .layer')||document.querySelector('.photo'); const r=L.getBoundingClientRect(); return [r.left,r.top,r.width,r.height];})()")
            pg.mouse.click(box[0] + box[2] * x / 100, box[1] + box[3] * y / 100)
            pg.wait_for_timeout(50)
        def fresh1():
            pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K3"); enterCode("K6"); S.found.D.push("K6#0"); })()""")
        last = lambda: pg.evaluate("S.log[0].text")
        fresh1()
        pg.evaluate("""(()=>{ setChannel(4); answerMemory("3년"); answerMemory("그녀"); })()""")
        g1 = [pg.evaluate("S.act.D"), last()]
        check("질문 둘을 맞혀도 서랍 전이면 1막 그대로, 문 안내", g1[0] == 1 and "열지 않은 곳" in g1[1], g1)
        t = pg.evaluate("""(()=>{ let T=""; const o=toast; toast=x=>{T=x;}; setChannel(4); answerMemory("아무거나"); toast=o; return T; })()""")
        check("서랍 전에 답을 넣으면 문 안내 토스트", "열지 않은 곳" in t, t)
        tap("K6", 93, 52)
        logs = pg.evaluate("S.log.slice(0,3).map(l=>l.text).join(' | ')")
        check("서랍을 열면 그 자리에서 2막, 비비기 멘트", pg.evaluate("S.act.D") == 2 and "2막으로" in logs and "비벼서 봐라" in logs, logs)
        sc = pg.evaluate("[ch, document.getElementById('body').innerText]")
        check("질문 먼저 → 서랍을 누르면 사진에 서랍 설명(▶ 형사: 비밀 ③)이 그대로 보인다", sc[0] == 2 and "비밀 ③" in sc[1], [sc[0], sc[1][-200:]])
        fresh1(); tap("K6", 93, 52)
        pg.evaluate("""(()=>{ setChannel(4); answerMemory("3년"); answerMemory("그녀"); })()""")
        logs = pg.evaluate("S.log.map(l=>l.text).join(' | ')")
        check("서랍을 먼저 열면 질문 둘로 바로 2막", pg.evaluate("S.act.D") == 2 and "열지 않은 곳" not in logs, logs[:200])
        fresh1()
        pg.evaluate("""(()=>{ S.found.C.push("K6#3"); setChannel(4); answerMemory("3년"); answerMemory("그녀"); })()""")
        check("범인 시점으로 서랍을 눌러도 문이 열린다", pg.evaluate("S.act.D") == 2)
        fresh1()
        pg.evaluate("""(()=>{ setChannel(4); answerMemory("3년"); answerMemory("그녀"); const j=JSON.parse(JSON.stringify(S)); S=migrateState(j); })()""")
        tap("K6", 93, 52)
        check("옛 판: 질문 둘만 맞힌 저장값에서 서랍을 누르면 2막", pg.evaluate("S.act.D") == 2)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=2; S.memDone.D=[1]; enterCode("B3"); enterCode("B5");
              S.found.D.push("B3#0"); setChannel(4); answerMemory("어머니"); answerMemory("김서연"); const a=S.log[0].text;
              S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); setChannel(4); answerMemory("다리"); const b=S.log[0].text;
              S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; S.memPart.D[1]=[0,1]; S.memPart.D[2]=[0,1]; enterCode("G1"); enterCode("G2"); if(!S.found.D.includes("G2#0")) S.found.D.push("G2#0"); enterCode("G5"); answerMemory("다리");
              setVerdict("charge","all"); setVerdict("confess","S1"); setVerdict("open",""); const c=S.log[0].text; setChannel(4); const d=document.getElementById('body').innerText;
              return {a,b,c,d}; })()""")
        check("2→3 전환에도 비비기 멘트", "3막으로" in r["a"] and "비벼서 봐라" in r["a"], r["a"])
        check("3→판결에는 비비기 멘트 없음", "판결" in r["b"] and "비벼서" not in r["b"], r["b"])
        c = r["c"]
        check("둘 다 맞힌 엔딩 기록: 고른 엔딩 먼저, 다 읽은 뒤 마들렌",
              "다 읽은 뒤" in c and "「마들렌」" in c and c.find("「페이스트리」") < c.find("「마들렌」"), c)
        check("둘 다 맞힌 판결 화면도 같은 순서", "다 읽은 뒤" in r["d"] and "그녀의 이야기" in r["d"])
        # ── 비비기 ──
        def lay(card):
            pg.evaluate(f"(()=>{{ if(!$('shutter').hidden) closeSheet(); viewCard='{card}'; ch=2; render();}})()")
            return pg.evaluate("(()=>{const L=document.querySelector('.photo .layer'); if(!L) return null; const r=L.getBoundingClientRect(); return [r.left,r.top,r.width,r.height];})()")
        def rub(box, pts):
            X = lambda x: box[0] + box[2] * x / 100; Y = lambda y: box[1] + box[3] * y / 100
            pg.mouse.move(X(pts[0][0]), Y(pts[0][1])); pg.mouse.down()
            for x, y in pts[1:]:
                pg.mouse.move(X(x), Y(y), steps=4)
            pg.mouse.up(); pg.wait_for_timeout(60)
        pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K4"); enterCode("K3"); })()""")
        h = pg.evaluate("D.cards.K4.hotspots[0]")
        box = lay("K4"); n0 = pg.evaluate("S.log.length")
        rub(box, [(h["x"] - 15, h["y"]), (h["x"] + 15, h["y"]), (h["x"], h["y"])])
        glow = pg.evaluate("document.querySelectorAll('.photo .glow').length")
        check("비비면 못 찾은 지점 근처에서 빛(.glow)이 생긴다", glow >= 1, glow)
        check("비비기를 지점 위에서 끝내도 지점이 열리지 않는다", pg.evaluate("S.found.D.includes('K4#0')") is False)
        check("비비기는 기록을 남기지 않는다", pg.evaluate("S.log.length") == n0)
        pg.wait_for_timeout(1800)
        check("1.5초 뒤 빛이 사라진다", pg.evaluate("document.querySelectorAll('.photo .glow').length") == 0)
        box = lay("K4"); pg.mouse.click(box[0] + box[2] * h["x"] / 100, box[1] + box[3] * h["y"] / 100); pg.wait_for_timeout(60)
        check("짧게 누르면 지금처럼 열린다", pg.evaluate("S.found.D.includes('K4#0')") is True)
        box = lay("K4"); rub(box, [(h["x"] - 15, h["y"]), (h["x"] + 15, h["y"])])
        check("이미 찾은 지점은 빛나지 않는다", pg.evaluate("[...document.querySelectorAll('.photo .glow')].every(g=>g.dataset.i!=='0')"))
        box = lay("K4"); X = lambda x: box[0] + box[2] * x / 100; Y = lambda y: box[1] + box[3] * y / 100
        pg.mouse.move(X(30), Y(50)); pg.mouse.down(); pg.mouse.move(X(70), Y(50), steps=6); pg.mouse.move(box[0] + box[2] + 40, Y(50), steps=3); pg.mouse.up()
        pg.click(".photo .pbig"); pg.wait_for_timeout(120)
        check("비비다 사진 밖에서 놓은 뒤 ⤢(크게 보기)를 누르면 바로 열린다", pg.evaluate("!!document.querySelector('.bigview')"))
        pg.evaluate("closeSheet()")
        pg.evaluate("(()=>{viewCard='K3'; ch=2; render();})()")
        bb = pg.evaluate("(()=>{const r=document.getElementById('body').getBoundingClientRect(); return [r.left,r.top,r.width,r.height];})()")
        pg.mouse.move(bb[0] + 50, bb[1] + 50); pg.mouse.down(); pg.mouse.move(bb[0] + 200, bb[1] + 60, steps=5); pg.mouse.up()
        check("글 카드에서 끌어도 오류 없음", pg.evaluate("document.querySelectorAll('.glow').length") == 0)

        # ── 휴대폰 터치 (문지른 뒤 첫 탭을 브라우저가 click 으로 안 내 주는 경우) ──
        tctx = b.new_context(**p.devices["iPhone 13"]); tp = tctx.new_page(); tp.goto(pg.url.split("#")[0]); tp.wait_for_timeout(400)
        cdp = tctx.new_cdp_session(tp)
        def T(pts, w=350):
            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": pts[0][0], "y": pts[0][1]}]})
            for x, y in pts[1:]:
                tp.wait_for_timeout(16); cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y}]})
            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}); tp.wait_for_timeout(w)
        def tl(sel):
            return tp.evaluate(f"(()=>{{const L=document.querySelector('{sel}'); if(!L) return null; const r=L.getBoundingClientRect(); return [r.left,r.top,r.width,r.height]}})()")
        tp.evaluate('(()=>{setRoleCode("TV","T9"); S=freshState(); start(); enterCode("K4"); viewCard="K4"; ch=2; render();})()'); tp.wait_for_timeout(200)
        th = tp.evaluate("D.cards.K4.hotspots[0]"); bx = tl(".photo .layer"); TP = lambda x, y: (bx[0] + bx[2] * x / 100, bx[1] + bx[3] * y / 100)
        T([TP(th["x"] - 18 + i * 3, th["y"]) for i in range(13)])
        T([TP(th["x"], th["y"])])
        check("터치: 문지른 뒤 빛난 자리를 바로 탭하면 열린다", tp.evaluate("S.found.D.includes('K4#0')"))
        bx = tl(".photo .layer"); T([TP(20, 50), TP(40, 50), TP(60, 52), TP(80, 50)])
        pb = tl(".photo .pbig"); T([(pb[0] + pb[2] / 2, pb[1] + pb[3] / 2)])
        check("터치: 문지른 뒤 ⤢ 첫 탭에 크게 보기가 열린다", tp.evaluate("!!document.querySelector('.bigview')"))
        tp.evaluate("closeSheet()"); tp.evaluate("(()=>{viewCard='K4'; ch=2; capIdx=null; lastFound=null; render();})()"); tp.wait_for_timeout(700)
        n0 = tp.evaluate("S.log.length"); bx = tl(".photo .layer"); T([TP(th["x"], th["y"])])
        check("터치: 찾은 지점을 한 번 탭하면 한 번만 반응한다(설명 열기)", tp.evaluate("capIdx") == 0, tp.evaluate("[capIdx, !!document.querySelector('.bigview'), S.found.D, S.log.slice(0,2).map(l=>l.text)]"))
        tctx.close()

        # ── 사진 단서 개편 (2026-11-26) ──
        r = pg.evaluate("""(()=>{ const ids=Object.keys(D.cards);
          S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; enterCode("6ㅈ1ㅂ"); enterCode("4ㄹ7ㅎ"); enterCode("2ㄱ0ㅇ");
          const yrs=JSON.stringify(DEFAULT_DATA).match(/20(22|23|24|25|26)[년.]/g);
          return {ids, op:S.opened.D.slice(), g2:D.cards.G2.kind, g2h:(D.cards.G2.hotspots||[])[0]&&D.cards.G2.hotspots[0].hint, yrs}; })()""")
        check("K1·B2·B4 카드가 없다", not set(r["ids"]) & {"K1", "B2", "B4"}, r["ids"])
        check("B6·G4 가 새 코드로 열린다", "B6" in r["op"] and "G4" in r["op"], r["op"])
        check("G2 는 사진 카드이고 지점 1 에 ▶ 범인 기억 ④", r["g2"] == "photo" and "기억 ④" in (r["g2h"] or ""), [r["g2"], r["g2h"]])
        check("티비 설계에 옛 연도(2022~2026)가 없다", not r["yrs"], r["yrs"])
        r = pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K6"); viewCard="K6"; ch=2; render();
          const before=!!document.querySelector('.picview'); S.found.D.push("K6#0"); openPicFor("K6",0); const a=!!document.querySelector('.picview img') && document.querySelector('.picview').innerText.includes('곰인형');
          closeSheet(); const b=!document.querySelector('.picview') && ch===2; return {before,a,b}; })()""")
        check("곰인형 눈 → 이어지는 사진이 뜨고 닫으면 돌아온다", (not r["before"]) and r["a"] and r["b"], r)
        box = pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K6"); viewCard="K6"; ch=2; capIdx=null; lastFound=null; render();
          const r=document.querySelector('.photo .layer').getBoundingClientRect(); return [r.left,r.top,r.width,r.height]; })()""")
        hh = pg.evaluate("D.cards.K6.hotspots[0]")
        pg.mouse.click(box[0] + box[2] * hh["x"] / 100, box[1] + box[3] * hh["y"] / 100); pg.wait_for_timeout(120)
        check("곰인형 눈을 처음 찾으면 확대 사진이 저절로 뜬다", pg.evaluate("!!document.querySelector('.picview img') && document.querySelector('.picview').innerText.includes('곰인형')"))
        pg.evaluate("closeSheet()")
        pg.evaluate("(()=>{viewCard='K6'; ch=2; capIdx=0; render();})()")
        check("설명에 「사진을 본다」 단추가 있다", pg.evaluate("!!document.querySelector('.photo .cap [data-pic]')"))
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=3; S.memDone.D=[1,2]; enterCode("G2"); enterCode("3ㅍ9ㄷ");
          const pre=S.opened.D.includes("G5"); S.found.D.push("G2#0"); enterCode("3ㅍ9ㄷ"); const post=S.opened.D.includes("G5");
          const q=askByKey("bridge").q; return {pre,post,kind:D.cards.G5.kind,n:D.cards.G5.hotspots.length,ask:q.ask,pic:!!q.pic}; })()""")
        check("다리 카드 G5 는 G2 의 쿠키(▶ 기억 ④)를 찾은 뒤에야 열린다", r["pre"] is False and r["post"] is True and r["kind"] == "photo" and r["n"] == 4, r)
        check("3막 형사의 질문은 '피의자가 처음 쿠키를 먹은 곳'이고, 답 뒤의 따로 뜨는 사진은 없다", "처음 쿠키를 먹은 곳" in r["ask"] and not r["pic"], r)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=2; S.memDone.D=[1]; enterCode("8ㅅ5ㄴ");
          return {op:S.opened.D.includes("B7"), n:(D.cards.B7.hotspots||[]).length, act:D.cards.B7.act}; })()""")
        check("맥주집 골목 B7 이 2막에 열리고 지점이 넷", r["op"] and r["n"] == 4 and r["act"] == 2, r)
        r = pg.evaluate("""(()=>({c:["김서연","서연","그녀","동생","피의자","범인","이 남자","모른다","신원 미상"].map(t=>chargeOf(t)),
          k:["나","피의자","김서연","그녀","다리 위 그 애","모른다"].map(t=>confessOf(t)), x:[confessOf("나쁜 사람"), chargeOf("나쁜 놈"), confessOf("나다"), confessOf("내가")]}))()""")
        check("'나'는 혼자 적었을 때만 — '나쁜 사람'은 S1 이 아니다", r["x"] == [None, "split", "S1", "S1"], r["x"])
        check("취조서 「연쇄 살인범은 ___이다」 — 김서연·그녀·동생은 동생, 피의자·범인은 전부, 그 밖은 그 외의 다른 이름·무제 등",
              r["c"] == ["her","her","her","her","all","all","all","split","split"], r["c"])
        check("자수서 같은 문장 — 나·피의자는 S1, 김서연·그녀·다리 위 그 애는 S2, 그 밖은 적지 않은 것",
              r["k"] == ["S1","S1","S2","S2","S2",None], r["k"])
        r = pg.evaluate("""(()=>{ S=freshState(); start(); S.act.D=4; S.memDone.D=[1,2,3];
          const qa=askByKey("herReason"), qb=askByKey("bridge"); S.memPart.D[1]=[0,1]; S.memPart.D[2]=[0,1]; S.memPart.D[3]=[qb.i];
          verdictText("confess","나"); const early=(S.verdict||{}).confess;
          const T=()=>verdictHtml().replace(/<[^>]+>/g," ");
          setChannel(4); const b0=T();
          verdictText("charge","김서연"); const b1=T();
          verdictText("confess","다리 위 그 애"); const v=Object.assign({},S.verdict); const b2=T();
          setVerdict("hide",""); const b3=T(); const logN=S.log.length;
          setVerdict("open",""); const body=T();
          return {early, v, ids:verdictPick(S.verdict), b0, b1, b2, b3, body, called:S.log.length>logN}; })()""")
        check("형사가 먼저 — 취조서 전에는 자수서를 받지 않는다", r["early"] is None, r["early"])
        check("취조서 김서연 × 자수서 그 애 → 동생/S2 → 엔딩 2 와 히든", r["v"].get("charge") == "her" and r["v"].get("confess") == "S2" and r["ids"] == ["E2", "E10"], r)
        import re as _re
        spo = _re.compile("김서연|그녀|동생|다리 위")
        check("판결 안내에는 누구를 적으면 무엇이 되는지가 없다(이름 예시 없음)", not spo.search(r["b0"].split("취조는 끝났다")[-1]), r["b0"])
        check("형사가 적으면 화면에는 '덮었다'만 남고 적은 말은 보이지 않는다", "덮었다" in r["b1"] and "김서연" not in r["b1"], r["b1"][-300:])
        check("범인이 적으면 범인만 볼 카드 안내가 뜨고, 가리면 사라진다", "S2" in r["b2"] and "S2" not in r["b3"] and "다리 위 그 애" not in r["b3"] and "두 서류를 뒤집는다" in r["b3"], [r["b2"][-200:], r["b3"][-200:]])
        check("뒤집으면 두 문장과 엔딩, 병실 이름표 김서연이 함께 뜬다", r["called"] and "김서연" in r["body"] and "다리 위 그 애" in r["body"] and "이름표" in r["body"], r["body"][-400:])
        r = pg.evaluate("""(()=>{ const q=D.memory.find(x=>x.from===3).asks.find(a=>a.key==="herReason");
          const sv=JSON.stringify(S); S.opened.D=[...new Set([...S.opened.D,"G2"])]; S.found.D=S.found.D.filter(k=>k!=="G2#0");
          const a=askOpen("D",q); S.found.D.push("G2#0"); const b=askOpen("D",q); Object.assign(S,JSON.parse(sv)); return {a,b}; })()""")
        check("3막 범인의 질문은 G2 의 쿠키(기억 ④ 지시)를 찾은 뒤에야 뜬다", r["a"] is False and r["b"] is True, r)
        # ── 3차 플레이테스트 뒤 (2026-11-26) ──
        r = pg.evaluate("""(()=>{ const E=D.endings.map(e=>e.id); return {a:endingCall([E[0]]), all:E.map(i=>endingCall([i]))}; })()""")
        bad = [t for t in r["all"] if re.search(r"「[^」]*[가-힣]」을", t) and not re.search(r"「[^」]*[가-힣]」을", t) is None and False]
        def josa_ok(t):
            for m in re.finditer(r"「([^」]+)」(을|를)", t):
                ch = m.group(1)[-1]
                if "가" <= ch <= "힣":
                    jong = (ord(ch) - 0xAC00) % 28
                    if (m.group(2) == "을") != (jong != 0): return False
            return True
        check("엔딩 부르는 말의 을/를이 쿠키 이름 받침에 맞는다", all(josa_ok(t) for t in r["all"]), [t for t in r["all"] if not josa_ok(t)])
        r = pg.evaluate("""(()=>{ S=freshState(); start(); const m=D.memory.find(x=>x.role==="D"&&x.from===1);
          m.asks.forEach((q,i)=>{ if(!S.memPart) S.memPart={}; }); m.asks.forEach(q=>{ (q.need?[].concat(q.need):[]).forEach(n=>{ const [c,h]=n.split("#"); if(!S.opened.D.includes(c)) S.opened.D.push(c); if(h!==undefined) S.found.D.push(n); }); });
          m.asks.forEach(q=>answerMemory(q.answers[0])); const html=renderMemory("D"); return {act:S.act.D, gate:html.includes(GATE_LINE)}; })()""")
        check("1막 질문을 다 풀었는데 서랍이 닫혀 있으면 기억 화면에 그 안내가 남아 있다", r["act"] == 1 and r["gate"], r)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K2"); enterCode("K3"); const a=renderMemory("D"); S.act.D=4; const b=renderMemory("D");
          return {a:(a.match(/열린 카드 ([0-9]+)장/)||[])[1], b4:/4막/.test(b.slice(0,120))}; })()""")
        check("기억 화면의 열린 카드 수는 실제로 연 카드다, 판결 때 '4막'이라 하지 않는다", r["a"] == "2" and not r["b4"], r)
        r = pg.evaluate("""(()=>({only:D.cards.K6.hotspots.some(h=>h.only), b6:D.cards.B6.hotspots.map(h=>h.hint).join(" ")}))()""")
        check("K6 서랍 지점에 쓰이지 않는 only 표시가 없다", not r["only"], r)
        check("B6 은 서연의 집 앞 편의점 — 버스에서 내려 들렀다", "버스" in r["b6"] and "집 앞" in r["b6"], r["b6"])
        r = pg.evaluate("""(()=>{ const st=freshState(); st.started=true; st.opened.D=["K1","K2","B2","B4"]; st.found.D=["K1#0","B4#1","K2#0"];
          S=migrateState(st); setChannel(2); render(); return {op:S.opened.D, fd:S.found.D}; })()""")
        check("옛 판(K1·B2·B4 열림)도 오류 없이, 없는 카드는 걸러 낸다", r["op"] == ["K2"] and r["fd"] == ["K2#0"], r)
        r = pg.evaluate("""(()=>{ const mk=v=>{ const st=freshState(); st.started=true; if(v===null) delete st.ver; else st.ver=v;
            st.found.D=["B5#2","K6#1","G2#0"]; st.misses.D=[{id:"B5",x:1,y:1},{id:"G2",x:2,y:2}]; return migrateState(st); };
          const a=mk(null), b=mk(39), c=mk(D.version);
          return {a:a.found.D, am:a.misses.D.map(m=>m.id), av:a.ver, b:b.found.D, c:c.found.D}; })()""")
        check("40판 전 저장은 지점이 바뀐 카드의 찾은 지점만 비운다", r["a"] == ["G2#0"] and r["am"] == ["G2"] and r["b"] == ["G2#0"] and r["av"] == pg.evaluate("D.version"), r)
        check("지금 판 저장은 찾은 지점을 그대로 둔다", r["c"] == ["B5#2", "K6#1", "G2#0"], r)
        r = pg.evaluate("""(()=>{ S=freshState(); start(); enterCode("K6"); viewCard="K6"; ch=2; render(); bigView("K6");
          S.found.D.push("K6#0"); openPicFor("K6",0); const a=!!document.querySelector('.picview'); document.getElementById('picClose').click();
          const b=!!document.querySelector('.bigview'); closeSheet(); return {a,b}; })()""")
        check("크게 보기에서 연 이어지는 사진을 닫으면 크게 보기로 돌아간다", r["a"] and r["b"], r)

        b.close()

    print()
    bad = RESULTS.count(False)
    print(f"{len(RESULTS) - bad}/{len(RESULTS)} 통과")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

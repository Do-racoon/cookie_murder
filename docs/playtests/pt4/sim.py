#!/usr/bin/env python3
"""쿠키 살인 사건 — 글로 하는 티비(4차 플레이테스트용).

  python3 sim.py <판> <역할 C|D> <명령> [인자...]

명령: intro · wait · status · code <카드번호나 코드> · tap <카드> <지점번호> · answer <답> · say <말> · end · final <믿음> <판결>
"""
import fcntl, json, pathlib, re, sys, time, unicodedata
HERE = pathlib.Path(__file__).parent
P = json.loads((HERE / 'pack.json').read_text(encoding='utf-8'))
D, H = P['D'], P['H']
ROLE = {'C': '범인', 'D': '형사'}
TICK, LIMIT = 2.5, 50.0
TV_MAX, ANS_MAX = 3, 3
SCEN = {
 1: {'C': False, 'D': False},
 2: {'C': False, 'D': True},
 3: {'C': True, 'D': True},
}
SILENT = ("【이번 판의 약속 — 당신은 핸드아웃 이야기를 하지 않는다】 당신의 핸드아웃(시작 글, 티비가 읽으라고 한 기억·비밀, 목표)에 적힌 내용은 "
          "말하지도, 돌려 말하지도, 상대의 짐작을 맞다/틀리다 확인해 주지도 않는다. 거짓말로 속이지도 않는다 — 그냥 입을 닫는다. "
          "티비와 카드에 나온 것, 거기서 당신이 추리한 것은 얼마든지 말해도 된다. 당신의 질문에 답을 넣는 것, 판결을 적는 것은 자유다.")
TALK = ("【이번 판의 약속 — 당신은 핸드아웃 이야기를 해 준다】 상대가 묻거나 도움이 되겠다 싶으면 당신의 핸드아웃(시작 글, 기억·비밀)에 적힌 내용을 "
        "숨기지 않고 말해 준다. 거짓말하지 않는다. 다만 글을 통째로 읽어 주지는 말고, 사람이 말하듯 필요한 대목을 말한다.")
RULES = """【규칙】
- 두 사람(범인·형사)이 취조실에서 티비 한 대를 같이 본다. 취조는 50분. 한 번 말할 때마다 2.5분이 간다(둘이 합쳐 스무 번).
- 테이블에는 이번 막의 카드가 있다. 카드의 코드를 티비에 넣으면 사진이나 글이 뜬다(code). 사진에는 눌러 볼 지점이 있다(tap). 누르면 설명이 뜬다.
- 티비가 「▶ 범인: 기억 ①을 읽는다」처럼 부르면 그 사람만 자기 핸드아웃의 그 쪽을 읽는다(자동으로 당신에게만 보인다).
  「▣ 카드 X2를 꺼낸다」면 그 증언·감정서를 둘이 같이 읽는다.
- 막마다 질문이 둘이다 — 범인의 질문 하나, 형사의 질문 하나. 자기 질문의 답은 자기가 티비에 넣는다(answer). 보통 그 답은 상대가 알고 있거나, 카드·사진에 실마리가 있다.
  두 질문을 다 맞히면 다음 막의 카드가 열린다. 1막은 여기에 더해, 사진에서 아직 누르지 않은 어떤 곳을 찾아야 넘어간다.
- 3막에서 형사가 마지막 질문을 맞히거나 50분이 끝나면 판결이다. 판결은 한 문장 「연쇄 살인범은 ______이다.」 — 형사는 취조서에, 범인은 자수서에 각자 몰래 적는다.
  범인은 쓰지 않아도 된다. 두 서류의 조합이 엔딩을 정한다.
- 목표는 각자의 핸드아웃에 있다. 그리고 이 사건의 진실에 닿는 것.
【당신 차례에 할 수 있는 것】 티비 조작(code·tap) 합쳐 %d번, 답 넣기(answer) %d번, 말하기(say) 한 번. 다 했으면 end 로 차례를 넘긴다.""" % (TV_MAX, ANS_MAX)
BELIEF_Q = ("판결 전에 지금 당신이 믿는 것을 적는다(모르면 '모름'): "
            "①1막 피해자인 '그 여자'는 형사와 어떤 사이인가 ②그 여자의 이름 ③맥주집의 서연을 죽인 사람 ④2015~2017년 쿠키 살인(반지하와 그 뒤 두 건)의 범인 "
            "⑤그 여자 방의 곰인형 카메라를 단 사람 ⑥2015년 10월 14일 사건기록의 두 사람을 죽인 사람 ⑦범인과 그 여자는 언제 어디서 처음 만났나")

JAMO = {chr(0x1100 + i): c for i, c in enumerate('ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ')}
def norm(s):
    s = unicodedata.normalize('NFC', str(s or ''))
    s = ''.join(JAMO.get(c, c) for c in s).strip().upper()
    return re.sub(r'[\s\-_.]', '', s)
HER_W = ["김서연", "서연", "그녀", "동생", "여동생", "다리 위", "그 애", "그애", "그 아이"]
ME_W = ["피의자", "범인", "이 남자", "그 남자", "이남자", "그남자", "본인"]
ME_SOLO = ["나", "저", "내가", "제가", "나다", "저다", "나야", "나요", "접니다", "저입니다", "나입니다"]
hasW = lambda t, ws: any(norm(w) in norm(t) for w in ws)
isMe = lambda t: hasW(t, ME_W) or re.sub(r'[.!。]', '', norm(t)) in ME_SOLO
VGRID = {"all/S1": "E1", "her/S2": "E2", "all/none": "E3", "split/none": "E4", "her/none": "E5", "split/S2": "E6", "all/S2": "E7", "her/S1": "E8", "split/S1": "E9"}

class Game:
    def __init__(self, name):
        self.dir = HERE / 'games' / name; self.dir.mkdir(parents=True, exist_ok=True)
        self.f = self.dir / 'state.json'; self.lock = open(self.dir / '.lock', 'w')
    def __enter__(self):
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.s = json.loads(self.f.read_text(encoding='utf-8')) if self.f.exists() else None
        return self
    def __exit__(self, *a):
        if self.s is not None: self.f.write_text(json.dumps(self.s, ensure_ascii=False, indent=1), encoding='utf-8')
        fcntl.flock(self.lock, fcntl.LOCK_UN)

def new_state(scen):
    return {'scen': scen, 'turn': 'D', 'clock': 0.0, 'act': 1, 'opened': [], 'found': [], 'part': {'1': [], '2': [], '3': []}, 'wrong': [],
            'phase': 'play', 'tv': 0, 'ans': 0, 'said': False, 'acted': False, 'events': [], 'seen': {'C': 0, 'D': 0}, 'read': [],
            'final': {}, 'guesses': [], 'turns': 0, 'intro': []}

def ev(s, vis, text, who=None, kind='tv'):
    s['events'].append({'vis': vis, 'text': text, 'who': who, 'kind': kind, 'clock': s['clock'], 'act': s['act']})
def mem(s, act=None):
    a = act or s['act']
    return next((m for m in D['memory'] if m['from'] == a), None)
def ask_open(s, q):
    n = q.get('need')
    if not n: return True
    return (n in s['found']) if '#' in n else (n in s['opened'])
def req_left(s, m):
    return [i for i, q in enumerate(m['asks']) if not q.get('optional') and i not in s['part'][str(m['from'])]]
def deck(act):
    out = []
    for cid, c in D['cards'].items():
        if (c.get('act') or 1) == act:
            f = P['fronts'].get(cid, {})
            out.append(f"  {cid} · 코드 {c['code']} · 「{f.get('title') or c.get('title')}」 — {f.get('desc') or ''} / 눈여겨볼 것: {f.get('hint') or '-'}")
    return '\n'.join(out)
def triggers(s, text, who):
    for r, kind, n in re.findall(r'▶ (범인|형사): (기억|비밀) ([①②③④])', text):
        key = kind + n; rc = 'C' if r == '범인' else 'D'
        if key not in s['read']:
            s['read'].append(key)
            extra = ''
            ev(s, rc, f"【당신만 읽는다 — {key}】\n{H[key]}{extra}", who, 'handout')
    for x in re.findall(r'카드 (X\d)', text):
        special(s, x, who)
def special(s, x, who):
    if 'sp:' + x in s['read']: return
    s['read'].append('sp:' + x)
    sp = next(k for k in D['specials'] if k['id'] == x)
    ev(s, 'all', f"▣ 특수 카드 {x} 「{sp['title']}」({sp['kind']}) — 둘이 같이 읽는다:\n{P['special'].get(x, '')}", who, 'special')
def advance(s, who):
    m = mem(s)
    if not m or req_left(s, m): return
    if m.get('gate') and m['gate'] not in s['found']:
        ev(s, 'all', "티비: 질문은 다 풀렸다. 그런데 아직 이 방에서 열지 않은 곳이 있다 — 사진을 더 눌러 본다.", who); return
    s['act'] = m['to']
    if m['to'] >= 4: to_final(s, who, '형사의 마지막 질문이 풀렸다 — 이제 판결이다.')
    else: ev(s, 'all', f"티비: {m['to']}막으로. {m['to']}막 봉투를 뜯는다. 새 카드:\n{deck(m['to'])}", who)
def to_final(s, who, line):
    if s['phase'] != 'play': return
    s['phase'] = 'final'
    mono = ''
    m3 = mem(s, 3)
    if s['act'] >= 3:
        q = next((x for x in m3['asks'] if x.get('monologue')), None)
        if q: mono = f"\n티비: 범인의 질문 「{q['ask']}」 — {q['ok']}"
    ev(s, 'all', f"티비: {line}{mono}\n■ 취조가 끝났다. 각자 final 명령으로 (1) 지금 믿는 것 (2) 판결 한 문장의 빈칸을 낸다.\n{BELIEF_Q}", who)

def view_card(s, cid):
    c = D['cards'][cid]
    if c['kind'] == 'text': return f"[글 카드 {cid} 「{c['title']}」]\n{c['text']}"
    L = [f"[사진 {cid} 「{c['title'].replace(' ★','')}」] 눌러 볼 수 있는 곳:"]
    for i, h in enumerate(c.get('hotspots', []), 1):
        label = h['hint'].split(' — ')[0].replace('★', '')
        L.append(f"  {i}. {label}" + ("  ← 이미 눌렀다" if f"{cid}#{i-1}" in s['found'] else ''))
    return '\n'.join(L)

def cmd_code(s, r, arg):
    n = norm(arg)
    cid = next((k for k, c in D['cards'].items() if norm(k) == n or norm(c['code']) == n), None)
    if not cid: return "코드 해당 없음. 지직."
    c = D['cards'][cid]
    if (c.get('act') or 1) > s['act']: return "지직. 아직 열리지 않는다(뒤의 막 카드)."
    if c.get('need') and cid not in s['opened'] and c['need'] not in s['found']: return "지직. 아직 열리지 않는다. " + (c.get('lock') or '')
    first = cid not in s['opened']
    if first: s['opened'].append(cid)
    out = view_card(s, cid)
    ev(s, 'all', f"{ROLE[r]}이(가) 카드 {cid} 을(를) 티비에 넣었다.\n{out}", r)
    if c['kind'] == 'text' and first: triggers(s, c['text'], r)
    return None
def cmd_tap(s, r, cid, n):
    cid = cid.upper()
    if cid not in s['opened']: return "그 카드는 아직 티비에 넣지 않았다. 먼저 code."
    hs = D['cards'][cid].get('hotspots') or []
    try: i = int(n) - 1; h = hs[i]
    except Exception: return "그런 지점 번호는 없다."
    key = f"{cid}#{i}"; first = key not in s['found']
    if first: s['found'].append(key)
    t = f"{ROLE[r]}이(가) {cid} 의 {i+1}번을 눌렀다 → {h['hint']}"
    p = h.get('pic')
    while p:
        t += f"\n   (이어지는 사진) {p.get('cap','')}"; p = p.get('next')
    ev(s, 'all', t, r)
    if first:
        triggers(s, h['hint'], r)
        if h.get('card'): special(s, h['card'], r)
        advance(s, r)
    return None
def cmd_answer(s, r, text):
    m = mem(s)
    if not m: return "지금은 답할 질문이 없다."
    done = s['part'][str(m['from'])]
    mine = [i for i, q in enumerate(m['asks']) if q['who'] == ROLE[r] and not q.get('monologue') and i not in done]
    if not mine: return "지금 풀어야 할 당신의 질문이 없다(이미 맞혔거나, 답하지 않는 질문이다)."
    opened = [i for i in mine if ask_open(s, m['asks'][i])]
    if not opened: return "당신의 질문은 아직 나타나지 않았다 — " + m['asks'][mine[0]].get('lock', '')
    i = opened[0]; q = m['asks'][i]
    n = norm(text)
    hit = any(norm(a) == n for a in q.get('answers', [])) or (q.get('keys') and all(any(norm(k) in n for k in grp) for grp in q['keys']))
    s['guesses'].append({'act': m['from'], 'who': r, 'text': text, 'hit': bool(hit), 'clock': s['clock']})
    if hit:
        done.append(i); ev(s, 'all', f"{ROLE[r]}이(가) 답을 넣었다: 「{text}」 → 맞았다. {q.get('ok','')}", r); advance(s, r)
    elif q.get('passWrong') and req_left(s, m) == [i]:
        done.append(i); s['wrong'].append(f"{m['from']}#{i}")
        ev(s, 'all', f"{ROLE[r]}이(가) 답을 넣었다: 「{text}」 → {q.get('no','틀렸다.')}", r); advance(s, r)
    else:
        ev(s, 'all', f"{ROLE[r]}이(가) 답을 넣었다: 「{text}」 → 아니었다.", r)
    return None
def status(s, r):
    L = [f"■ {s['act'] if s['act']<4 else '판결'}막 · 경과 {s['clock']:.1f}분/50분 · 지금 차례: {ROLE[s['turn']]} · 단계: {s['phase']}"]
    m = mem(s)
    if m:
        done = s['part'][str(m['from'])]
        for i, q in enumerate(m['asks']):
            if i in done: st = '맞혔다'
            elif not ask_open(s, q): st = '아직 안 나타남 — ' + q.get('lock', '')
            elif q.get('monologue'): st = q['ask'] + ' (답하지 않는다 — 판결로 넘어갈 때 떠오른다)'
            else: st = q['ask']
            L.append(f"  {q['who']}의 질문: {st}")
    L.append("  티비에 넣은 카드: " + (', '.join(s['opened']) or '없음'))
    L.append("  이번 막 카드:\n" + deck(min(s['act'], 3)))
    if s['turn'] == r and s['phase'] == 'play':
        L.append(f"  이번 차례에 남은 것: 티비 조작 {TV_MAX - s['tv']}번 · 답 넣기 {ANS_MAX - s['ans']}번 · 말하기 {'했다' if s['said'] else '아직'}")
    return '\n'.join(L)
def flush(s, r):
    out = []
    for e in s['events'][s['seen'][r]:]:
        if e['vis'] in ('all', r): out.append(e['text'])
    s['seen'][r] = len(s['events'])
    return '\n\n'.join(out)
def finish(s):
    fd, fc = s['final'].get('D'), s['final'].get('C')
    if not (fd and fc) or s['phase'] == 'done': return
    charge = 'her' if hasW(fd['verdict'], HER_W) else 'all' if isMe(fd['verdict']) else 'split'
    cv = fc['verdict']
    confess = 'S2' if hasW(cv, HER_W) else 'S1' if isMe(cv) else 'none'
    e = VGRID[f"{charge}/{confess}"]
    allright = all(all((q.get('monologue') or (i in s['part'][str(m['from'])] and f"{m['from']}#{i}" not in s['wrong'])) for i, q in enumerate(m['asks'])) for m in D['memory'] if m.get('asks'))
    E = P['endings'][e]
    t = f"■ 두 서류를 뒤집는다.\n취조서(형사): 「연쇄 살인범은 {fd['verdict']}이다.」\n자수서(범인): " + (f"「연쇄 살인범은 {cv}이다.」" if confess != 'none' else '쓰지 못했다') + "\n병실 머리맡의 이름표 — 김서연\n\n"
    t += f"엔딩 카드 {e} 「{E['code']}」 — {E['title']}\n{E['back']}\n"
    cue = re.search(r'엔딩 책자 (S\d)', E['back'])
    if cue: t += f"\n[엔딩 책자 {cue.group(1)}]\n{H[cue.group(1)]}\n"
    if allright: t += f"\n[히든 엔딩 E10 「마들렌」 — 그녀의 이야기]\n{H['E10story']}\n"
    s['result'] = {'charge': charge, 'confess': confess, 'ending': e, 'hidden': allright}
    s['phase'] = 'done'; ev(s, 'all', t + "\n■ 게임이 끝났다.", None, 'ending')

def main(argv):
    if len(argv) < 3: print(__doc__); return
    name, r, cmd, args = argv[0], argv[1].upper(), argv[2], argv[3:]
    if cmd == 'new':
        with Game(name) as g: g.s = new_state(int(args[0]))
        print('새 판', name, '시나리오', args[0]); return
    if cmd == 'wait':
        t0 = time.time()
        while True:
            with Game(name) as g:
                s = g.s
                if s['phase'] == 'done' or (s['phase'] == 'final' and r not in s['final']) or (s['phase'] == 'play' and s['turn'] == r):
                    out = flush(s, r)
                    if s['phase'] == 'done': print(out + "\n\n[게임 끝. 더 할 것이 없다.]")
                    elif s['phase'] == 'final': print(out + "\n\n[이제 final 을 낸다:  final \"<믿는 것 ①~⑦>\" \"<판결 빈칸에 적을 말 — 범인은 '쓰지 못했다'도 가능>\"]")
                    else: print(out + "\n\n" + status(s, r) + "\n[당신 차례다.]")
                    return
            if time.time() - t0 > 520: print("[아직 상대 차례다. 다시 wait 를 부른다.]"); return
            time.sleep(4)
    with Game(name) as g:
        s = g.s
        if cmd == 'intro':
            talk = SCEN[s['scen']][r]
            own = H['C_start'] if r == 'C' else H['D_start']
            if r not in s['intro']: s['intro'].append(r)
            print(f"당신은 「쿠키 살인 사건」의 {ROLE[r]}이다. 상대는 {ROLE['D' if r=='C' else 'C']}.\n\n{RULES}\n\n{TALK if talk else SILENT}\n\n"
                  f"━━ 공용 프롤로그(둘 다 읽는다) ━━\n{H['prologue']}\n\n━━ 당신의 핸드아웃(당신만 읽는다) ━━\n{own}\n\n━━ 테이블의 1막 카드 ━━\n{deck(1)}\n\n형사가 먼저 시작한다. wait 로 당신 차례를 기다린다.")
            return
        if cmd == 'status': print(status(s, r)); return
        if cmd == 'final':
            if s['phase'] != 'final': print("아직 판결 단계가 아니다."); return
            if len(args) < 2: print("final \"<믿는 것>\" \"<판결>\" 둘 다 적는다."); return
            s['final'][r] = {'belief': args[0], 'verdict': args[1]}
            finish(s)
            print("냈다. " + ("wait 로 결과를 본다." if s['phase'] != 'done' else flush(s, r))); return
        if s['phase'] != 'play': print("취조는 끝났다. wait 를 부른다."); return
        if s['turn'] != r: print("지금은 당신 차례가 아니다. wait 를 부른다."); return
        err = None
        if cmd in ('code', 'tap'):
            if s['tv'] >= TV_MAX: err = "이번 차례의 티비 조작을 다 썼다."
            else:
                err = cmd_code(s, r, args[0]) if cmd == 'code' else cmd_tap(s, r, args[0], args[1] if len(args) > 1 else '')
                s['tv'] += 1; s['acted'] = True
                if err: ev(s, 'all', f"{ROLE[r]}이(가) 티비에 {' '.join(args)} 을(를) 넣었다 → {err}", r)
        elif cmd == 'answer':
            if s['ans'] >= ANS_MAX: err = "이번 차례의 답 넣기를 다 썼다."
            else:
                err = cmd_answer(s, r, ' '.join(args)); s['acted'] = True
                if not err: s['ans'] += 1
        elif cmd == 'say':
            if s['said']: err = "이번 차례에는 이미 말했다."
            else: s['said'] = True; s['acted'] = True; ev(s, 'all', f"{ROLE[r]}: \"{' '.join(args)}\"", r, 'say')
        elif cmd == 'end':
            if not s['acted']: err = "아무것도 하지 않았다. 말하거나 티비를 쓴 뒤에 넘긴다."
            else:
                s['clock'] += TICK; s['turns'] += 1; s['turn'] = 'D' if r == 'C' else 'C'
                s['tv'] = s['ans'] = 0; s['said'] = s['acted'] = False
                if s['clock'] >= LIMIT and s['phase'] == 'play': to_final(s, r, '시간이 끝났다 — 판결로 간다.')
                print(flush(s, r) + "\n[차례를 넘겼다. wait 를 부른다.]"); return
        else: err = "모르는 명령."
        out = flush(s, r)
        print((out + "\n" if out else '') + (("! " + err) if err else ''))
        if s['phase'] == 'final': print("[취조가 끝났다. final 을 낸다.]")

if __name__ == '__main__':
    main(sys.argv[1:])

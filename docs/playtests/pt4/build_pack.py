"""저장소에서 4차 플레이테스트용 자료 묶음(pack.json)을 만든다."""
import ast, json, re, pathlib, sys
ROOT = pathlib.Path('/home/claude/cookie_murder')
OUT = pathlib.Path(__file__).parent / 'pack.json'
src = (ROOT / 'tv/source.html').read_text(encoding='utf-8')
D = json.loads(re.search(r'const DEFAULT_DATA\s*=\s*(\{.*?\n\});', src, re.S).group(1))
t = ast.parse((ROOT / 'cards/cards.py').read_text(encoding='utf-8')); g = {}
for n in t.body:
    if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') in ('CARDS', 'SPECIAL_BODY') and n.targets[0].id not in g:
        g[n.targets[0].id] = eval(compile(ast.Expression(n.value), 'x', 'eval'), {'dict': dict})
md = (ROOT / 'text/핸드아웃.md').read_text(encoding='utf-8')
md = md.replace('&#32;', '').replace('&#91;', '[').replace('\\]', ']').replace('\\[', '[').replace('\\~', '~').replace('[]()', '')
def between(a, b):
    i = md.index(a); j = md.index(b, i + len(a)) if b else len(md)
    return md[i:j].strip()
H = {}
H['prologue'] = between('## 공용 프롤로그', '## 범인 HO')
H['C_start'] = between('### 시작 페이지', '### 기억 ①')
H['기억①'] = between('### 기억 ①', '### 기억 ②')
H['기억②'] = between('### 기억 ②', '### 기억 ③')
H['기억③'] = between('### 기억 ③', '### 기억 ④')
H['기억④'] = between('### 기억 ④', '## 형사 HO')
H['D_start'] = between('## 형사 HO', '**비밀 ①') + '\n\n' + between('**동생의 이름**', '## 그녀의 이야기')
H['비밀①'] = between('**비밀 ①', '**비밀 ②')
H['비밀②'] = between('**비밀 ②', '**비밀 ③')
H['비밀③'] = between('**비밀 ③', '**동생의 이름**')
H['S1'] = between('## 엔딩 S1', '## 엔딩 S2')
H['S2'] = between('## 엔딩 S2', '## 엔딩 S3')
H['S3'] = between('## 엔딩 S3', '## 엔딩 S4')
H['S4'] = between('## 엔딩 S4', None)
H['E10story'] = between('## 그녀의 이야기', '## 엔딩 S1')
fronts = {c['id']: {k: c.get(k) for k in ('code', 'title', 'desc', 'hint', 'kind')} for c in g['CARDS'] if c['kind'] not in ('ending', 'special', 'choice')}
endings = {c['id']: {'code': c['code'], 'title': c['title'], 'back': c['back']} for c in g['CARDS'] if c['kind'] == 'ending'}
json.dump({'D': D, 'H': H, 'fronts': fronts, 'endings': endings, 'special': g['SPECIAL_BODY']}, OUT.open('w', encoding='utf-8'), ensure_ascii=False)
print('version', D['version'], 'cards', len(D['cards']), 'fronts', len(fronts), {k: len(v) for k, v in H.items()})

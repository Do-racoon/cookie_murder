# -*- coding: utf-8 -*-
import os, sys, re, json, pathlib
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent

from PIL import Image, ImageDraw, ImageFont
S=2; W,H=630*S,880*S
# 색·글꼴은 design/tokens.json 하나에서 온다 — 티비가 기준이다
sys.path.insert(0, str(ROOT/'design'))
from build_tokens import load_tokens, rgb
TK=load_tokens()
_C=TK['color']
FD=str(ROOT/'design'/'fonts')+'/'
_FACE={'Regular':('serif','400'),'Medium':('serif','700'),'Bold':('serif','700'),
       'Voice':('voice','400'),                                     # 증언 목소리 — 여기 말고 쓰지 않는다
       'Mono':('mono','400'),'MonoBold':('mono','700'),'Digit':('digit','400')}
def F(sz,w='Regular'):
    kind,wt=_FACE[w]
    return ImageFont.truetype(FD+TK['font'][kind]['ttf'][wt], int(sz*S))
def M(sz,bold=False): return F(sz,'MonoBold' if bold else 'Mono')   # 라벨·코드 — 티비에 치는 글자
def D(sz):            return F(sz,'Digit')                          # 카드 번호 (라틴·숫자만)

# 카드는 종이다 — 빛나는 것은 티비 유리 하나뿐이다
_P=TK['paperColor']
BG=rgb(_P['paper']); LINE=rgb(_P['rule']); PANEL=rgb(_P['paper-2'])
WHITE=rgb(_P['ink']); GRAY=rgb(_P['ink-dim']); DIM=rgb(_P['rule'])
ORA=rgb(_P['bronze']); ORA2=rgb(_P['stamp']); RED=rgb(_P['stamp'])
KRAFT=rgb(_P['kraft'])
from papertex import bag, pinked
def sheet(c, base=None):
    """봉투 종이 한 장. 카드마다 결이 조금씩 다르다."""
    return bag((W,H), base or BG, seed=sum(ord(x) for x in c['id']))
_ACTNAME={'K':'현행범 현장','B':'맥주집','G':'반지하','S':'자수서','E':'엔딩','X':'특수 카드'}
ACT={k:(_ACTNAME[k], rgb(TK['paperAct'][k])) for k in _ACTNAME}

CARDS=[
 dict(id='K2',code='1ㅁ5ㅈ',title='현관과 영수증',kind='photo',desc='302호 현관. 사건이 일어난 밤.',hint='바닥에 떨어진 종이 한 장.'),
 dict(id='K3',code='4ㄷ8ㅇ',title='가방 끈',kind='text',hint='이 끈은 어디서 왔나.',
      body='붉은 가방 끈. 피해자의 집에 있던 물건이 아니다 — 피의자가 가지고 들어왔다. 끈에 피해자의 피, 그리고 더 오래된 다른 피. 품에서는 밀봉된 쿠키 봉지도 나왔다. 안에 쿠키 두 개.'),
 dict(id='K4',code='3ㄴ7ㅁ',title='피해자 — 그녀',kind='photo',desc='피해자의 사건 전 사진.',hint='손에 든 것을 보라.'),
 dict(id='K5',code='9ㅊ4ㄹ',title='피의자',kind='photo',desc='체포 뒤에 찍은 사진.',hint='이마.'),
 dict(id='K6',code='7ㄱ2ㅂ',title='방 안 — 곰인형',kind='photo',desc='302호 방 안.',hint='인형과 눈을 맞춰 보라.'),
 dict(id='B1',code='4ㅈ3ㅋ',title='피해자 — 서연',kind='photo',desc='맥주집에서 찍힌 사진.',hint='가슴의 명찰, 그리고 뒤에 앉은 사람.'),
 dict(id='B3',code='2ㅇ4ㅅ',title='국과수 촬영 — 책상 위 쿠키',kind='photo',desc='맥주집 피해자의 방. 감식 사진.',hint='봉지 안을 들여다보라.'),
 dict(id='B5',code='5ㅂ3ㅈ',title='오락실 친구',kind='photo',desc='사건이 일어난 밤의 오락실.',hint='그녀가 서 있는 자리의 기계.'),
 dict(id='B7',code='8ㅅ5ㄴ',title='맥주집 근처 골목',kind='photo',desc='맥주집 · 보건소 · 편의점 · 오락실. 비 온 뒤 새벽 2시.',hint='무엇이 찍히지 않는가.'),
 dict(id='B6',code='6ㅈ1ㅂ',title='편의점 CCTV',kind='photo',desc='서연의 집 앞 편의점, 새벽 2시 41분.',hint='유리문에 비친 것.'),
 dict(id='G1',code='2ㄷ3ㅌ',title='첫 번째 쿠키 살인',kind='text',hint='날짜와 시각을 보라.',
      body='여성, 20대 후반. 2015년 10월, 달림동 반지하. 손목·발목에 결박 자국, 목에 넓은 압흔 — 벨트. 침입 흔적 없음, 현관은 열려 있었다. 책상에 반으로 쪼갠 쿠키의 반쪽 — 피가 묻지 않았다. 가게 점장을 의심했으나 미제. 처음으로 "쿠키 살인"이라 불린 사건. 사망 추정은 새벽 4시 — 그날 아침, 한 경찰 가족의 발인이 있었다.'),
 dict(id='G2',code='2ㄱ0ㅇ',title='반지하의 책상',kind='photo',desc='첫 번째 쿠키 살인의 방.',hint='남은 쿠키를 맥주집의 것과 견주어 보라.'),
 dict(id='G3',code='6ㄱ6ㅍ',title='그 뒤의 두 건',kind='text',hint='주기를 세어 보라.',
      body='2016년 10월, 2017년 10월. 혼자 사는 여성, 현장에 쿠키. 두 현장 모두 심하게 훼손되어 감식할 것이 남지 않았다. 경찰이 알아낸 것은 주기뿐이다 — 1년에 한 번, 10월. 그 뒤로 경찰들은 그 쿠키를 불길하다며 먹지 않는다. 2018년 10월 맥주집이 네 번째로 기록됐고, 다음은 2019년 10월로 예상했다.'),
 dict(id='G4',code='4ㄹ7ㅎ',title='사건기록 — 2015년 10월 14일',kind='photo',desc='서울중부경찰서 형사과 기록 사진.',hint='핏자국이 어디서 끊기는지 보라.'),
 dict(id='G5',code='3ㅍ9ㄷ',title='달림천 다리 — 2007년 봄',kind='photo',desc='해 질 녘, 난간 위의 두 아이. 범인이 기억 ④를 읽을 때 열린다.',hint='난간 위에 남은 것.'),
 dict(id='S1',title='자수서 — 전부 내가 했다',kind='choice',body='「연쇄 살인범은 나다.」 쿠키 살인 네 건은 전부 내가 했다. 반지하도, 그 뒤의 두 건도, 맥주집도.\n\n형사가 취조서를 적은 뒤, 자수서에 "나"를 적었을 때 뒤집는다. 그녀가 왜 쿠키를 먹는지 알아냈을 때만 쓸 수 있다.',foot='자수서 · 끝까지 봉인'),
 dict(id='S2',title='자수서 — 나는 하나만 했다',kind='choice',body='「연쇄 살인범은 그녀이다.」 나는 하나만 했다 — 맥주집. 나머지는 내 것이 아니다.\n\n형사가 취조서를 적은 뒤, 자수서에 그녀를 적었을 때 뒤집는다. 그녀가 왜 쿠키를 먹는지 알아냈을 때만 쓸 수 있다.',foot='자수서 · 끝까지 봉인'),
 dict(id='E1',code='페이스트리',title='쿠키는 두 개',kind='ending',cond='전부 묶는다 × S1',
      back='결국 쿠키는 달콤했다.\n\n범인은 실소하면서 말했다. 그래. 나다. 당신이나 다른 경찰이나 꼭꼭 씹어먹여줘야 이해를 하네. 결국은 진실에 도착했으니 축하한다고는 해야겠지?\n\n형사는 애써 알고 있는 사실을 외면한 채, 조서에 서명한다.\n\n그래. 이게 우리 둘 다 중요한 걸 지킨거겠지.\n\n▶ 엔딩 책자 S1을 읽는다.'),
 dict(id='E2',code='쇼트브레드',title='하나만 했다',kind='ending',cond='동생의 이름을 적는다 × S2',
      back='결국 쿠키는 씁쓸했다.\n\n그렇다. 나는 경찰이고, 자랑스러운 우리 아버지의 아들이다. 그리고 그런 경찰의 집안에서 범죄자가 나오는 것은 내 탓이다. 내가 책임지고 그녀를 감옥에 넣고 개화시켜야한다. 그래야할 것이다.\n\n범인도 그런 경찰을 보면서 한 마디 했다.\n\n" 이게 맞는거겠지? 난 단지 그녀를 보고 싶었을 뿐이야. 난 몰랐어. 몰랐다구."\n\n그런 범인을 남겨두고 경찰은 서둘러 문을 열었다.\n\n▶ 엔딩 책자 S2를 읽는다.'),
 dict(id='E3',code='진저브레드',title='문을 닫는다',kind='ending',cond='전부 묶는다 × 자수서 못 냄',
      back='결국 쿠키는 향이 났다.\n\n경찰은 범인의 말을 무시하고 그의 이름을 적어냈다. 뭔가를 씌인 것처럼 그렇게 해야한다는 생각만으로 사로잡힌거 같았다.\n\n범인은 아직도 고민중이었다. 아, 그녀의 이름이 뭐였지. 아니 그녀의 이름이 중요했나? 내가 그녀를 어떻게 생각하는지가 더 중요했을텐데. 그렇게 생각하면 이 결말이 그렇게 나쁜게 아닐 수 있겠다는 생각이 들었다.\n\n▶ 엔딩 책자 S3를 읽는다.'),
 dict(id='E4',code='머랭',title='다른 패턴',kind='ending',cond='그 외의 다른 이름·무제 등 × 자수서 못 냄',
      back='결국 쿠키는 바삭했다.\n\n취조가 끝났다. 두 사람은 꿈에서 깨어났다. 최근 유행하는 최면 취조였다.\n\n▶ 엔딩 책자 S3를 읽는다.'),
 dict(id='E5',code='비스코티',title='지키지 못한 쿠키',kind='ending',cond='동생의 이름을 적는다 × 자수서 못 냄',
      back='범인은 끝내 이름을 적지 못했다. 아니 안적고 싶었던 것일지도 모른다.\n\n형사는 떨리는 손으로 그녀의 이름을 취조서에 적어냈다. 범인은 뒤늦게 그것을 보고 외쳤다.\n\n범인 - 넌 결국 버린거야!\n형사 - 아니, 이게 그녀를 위한 길이야.\n\n형사는 자신이 그녀를 감시하고 있다는 것도 이야기했다. 그녀의 집엔 6대의 CCTV와 4대의 카메라가 나왔다. 형사는 그것 때문에 그녀를 살인용의자에서 제외했지만, 이미 이 위치를 알고 있으면 해당 영상은 조작될 수 있다고 말했다. 형사는 스토킹범죄와 주거침입죄로 추가로 자수하였다.\n\n범인 : 살인 미수.\n김서연 : 연쇄살인혐의기소\n형사 : 스토킹범죄·주거침입죄\n\n▶ 엔딩 책자 S3를 읽는다.'),
 dict(id='E6',code='사블레',title='반쪽',kind='ending',cond='그 외의 다른 이름·무제 등 × S2',
      back='쿠키는 반쪽짜리.\n\n형사는 취조를 종료하겠다고 했다. 둘 다 눈을 뜬다. 새하얀 병실이다.\n\n둘 다, 최면 취조가 종료되었다. 그래. 맞아. 최면이었지. 형사도 그제야 이 때까지 최면으로 하고 있던 것이라는 걸 깨닫는다. 그 옆에는 둘 다 말한 내용이 로그로 기록되어 있었다.\n\n형사는 결국 취조로는 아무 것도 얻지 못했다. 어떤 선택도 하지 못했다.\n\n범인은 그녀의 이름을 부르면서 병실을 뛰쳐나가려했다. 주변의 경찰들이 그를 막았다. 그렇게 제압당했다.\n\n검찰은 살인 용의자로 그녀를 다시 넣어서 조사를 진행했다.\n\n형사는 그녀의 집에서 나온 카메라와 CCTV로 인해 주거침입죄 및 스토킹 죄를 처벌 받았고,\n범인은 최근 살인 하나만 인정받아 살인미수 및 살인죄에 기소되었다.\n\n그리고 그녀는 아직도 조사가 진행중이다.\n\n▶ 엔딩 책자 S3를 읽는다.'),
 dict(id='E7',code='랑그드샤',title='푹',kind='ending',cond='전부 묶는다 × S2',
      back='형사는 범인의 이름을 거침없이 썼다. 그게 내 동생을 위하는 길이니까. 하지만, 범인은 동생의 이름을 쓴 것이다.\n\n취조가 끝나고, 검찰은 새로운 용의자의 발견에 분주해졌다. 당연히 친족이라 검사 불가 판정을 받았지만, 형사는 포기하지 않고 범인을 다시 찾아갔다.\n\n"너 동생을 만나고 싶지 않았어?"\n\n음, 범인은 잠시 생각하더니 곧이어 씩 웃으면서 말했다.\n\n그녀는 이제 나만이 구원해줄 수 있을 거에요. 그 오빠는 결국 못구해줬네요. 내가 이제 그녀의 구원자가 될 거에요.\n\n범인은 정말로 기쁜 듯이 웃음지었다. 형사, 아니 그녀의 오빠는 결국 참지 못했다.\n\n푹.\n\n이제 다시 내가 구원자네. 건방진 녀석.'),
 dict(id='E8',code='마카롱',title='엇갈린 쿠키',kind='ending',cond='동생의 이름을 적는다 × S1',
      back='우린 서로 생각한게 통했다고 생각했는데. 범인은 말했다.\n\n이게 바로 그녀를 위한 방법이야. 형사는 말했다.\n\n말도 안돼. 동생을 감옥에 보내고도 형사를 계속할 수 있을거 같아? 넌 날 적었어야했어. 그래야 그녀가 진정으로 행복해지는 길인걸 왜 모르는거야.\n\n이건 우리 남매의 일이다. 범죄자는 자신이 저지른 벌만 죄값을 치뤄야하는 것.\n\n멍청한 놈...\n\n범인 : 살인1회, 살인미수 죄\n서연 : 살인 3회 - 연쇄살인마'),
 dict(id='E9',code='튀일',title='빈 껍데기같은 쿠키',kind='ending',cond='그 외의 다른 이름·무제 등 × S1',
      back='범인은 형사의 대답을 보고 화가 치밀어 오른다.\n\n이 패배자, 멍청한 놈. 결국 도망치기 밖에 못하지.\n넌 그럼 안됐어. 날 고르든, 그녀를 고르든 했어야했어.\n\n형사는 말 없이 눈을 떴다. 흰 공간. 그래 이건 최면 취조실이었다.\n\n범인은 아직 눈을 뜨지 않았다. 결국 이 취조는 누굴 위한 것이었을까. 모르겠다.\n\n형사는 범인이 잡혀들어가는 것을 담담히 보고만 있었다.\n\n▶ 엔딩 책자 S3를 읽는다.'),
 dict(id='E10',code='마들렌',title='그녀의 이야기',kind='ending',cond='두 사람 다 3막의 질문을 맞혔다',
      back='두 사람 다 그녀에게 닿았다.\n\n엔딩 책자의 「그녀의 이야기」를 읽는다.\n\n고른 엔딩을 다 읽은 뒤에 연다.'),
]
VIO=rgb(TK['paperAct']['X']); VIO2=rgb(_P['stamp'])
# 증언·감정서의 본문. 티비는 "카드를 꺼내라"고만 하고, 글은 여기 카드에만 있다.
SPECIAL_BODY={
 'X2': "303호. 혼자 산다. 그 밤 집에 있었다.\n\n『열한 시쯤에 둘이 올라오는 소리를 들었어요. 말소리는 없었고요. 다투는 소리요? 그런 건 없었어요. 조용했어요, 계속.\n\n그러다 짧게 한 번. 비명이라기보단… 숨 막히는 소리요.\n\n제가 112에 걸려고 폰을 찾는데, 그 전에 벌써 계단에 발소리가 났어요. 경찰이요. 5분도 안 됐을 거예요. 그게 좀 이상하죠. 파출소에서 와도 그것보단 걸리는데.』",
 'X3': "피해자: 여성, 20대 후반. 생존. 의식 없음.\n\n목 — 폭 2.5cm 압흔 한 줄. 현장의 붉은 가방 끈과 너비·직조가 일치.\n\n끈 — 피해자의 혈흔. 그리고 더 오래된 다른 사람의 혈흔. 오래된 쪽은 양이 적어 감정 불가.\n\n손 — 손톱 밑에서 타인의 조직 나오지 않음. 팔·손등에 방어흔 없음.\n\n현관 — 잠금 장치 손상 없음. 안쪽에서 열렸다.\n\n피의자 소지품 — 밀봉된 쿠키 봉지. 안에 쿠키 두 개. 피 묻지 않음.\n\n소견: 피해자는 저항하지 않았다.",
 'X4': "이름은 말하지 않았다. 묻는 대로 다 말한다.\n\n『서연 언니요? 알죠. 자주 왔어요.\n\n언니 말고 같이 오던 사람이 있었어요. 목에 까만 거 두른 사람. 이름은 안 가르쳐 줬어요.\n\n그 사람 눈이 이상해요. 웃는데 눈은 안 웃어요. 눈 안에 달 같은 게 들어 있어요.\n\n그 밤에도 왔어요. 새벽 한 시 넘어서. 혼자였고, 금방 갔어요. 서연 언니는 안 왔고요.』",
 'X5': "피해자: 여성, 20대 초반.\n\n머리 — 뒤통수에 함몰. 이것이 먼저다. 이마의 상처는 쓰러지며 생긴 것.\n\n목 — 폭 2.5cm 압흔 한 줄. 다만 사인은 두부 손상. 압흔에 맞는 끈은 현장에 없다.\n\n바닥 — 265mm 운동화 자국. 창에서 책상 쪽으로, 그다음 침대 쪽으로.\n\n침입 — 창. 잠겨 있지 않았다.\n\n쿠키 — 두 조각 모두 피에 적셔 책상에 나란히 놓였다. 피는 피해자의 것.\n\n소견: 들어와서, 뒤에서, 서툴게.",
 'X6': "피해자: 여성, 20대 후반.\n\n목 — 폭 4cm 의 넓은 압흔. 벨트. 손목·발목에 결박 자국. 결박이 먼저, 목이 나중.\n\n손 — 방어흔 없음. 손톱 밑 깨끗.\n\n침입 — 흔적 없음. 현관은 안에서 열려 있었다.\n\n찻잔 — 두 개. 두 번째 잔의 입술 자국이 작다. 잔은 씻겨 있었다. 지문도, 타액도 나오지 않았다.\n\n쿠키 — 반으로 쪼갠 반쪽이 책상에. 피 묻지 않음. 나머지 반쪽은 현장에 없다. 쪼갠 단면에 미량의 혈흔 — 피해자의 것.\n\n소견: 피해자는 범인을 집에 들였다. 감정할 것이 남지 않아 미제로 종결.",
}

def load_specials():
    """특수 카드를 짓는다 — 뼈대는 티비에서, 글은 SPECIAL_BODY 에서.

    티비는 어떤 카드가 몇 막에 어느 사진에서 나오는지만 알고, 본문은 모른다.
    그래서 같은 글이 두 군데 있다가 어긋나는 일이 없다.
    """
    src=(ROOT/'tv'/'source.html').read_text(encoding='utf-8')
    D=json.loads(re.search(r'const DEFAULT_DATA\s*=\s*(\{.*?\n\});',src,re.S).group(1))
    where={}
    for cid,c in D['cards'].items():
        for i,h in enumerate(c.get('hotspots') or []):
            if h.get('card'): where[h['card']]='%s 「%s」의 %d번 지점'%(cid,c['title'].replace(' ★',''),i+1)
        if c.get('kind')=='text':
            for x in D.get('specials') or []:
                if x['id'] in (c.get('text') or ''): where[x['id']]='%s 「%s」의 본문'%(cid,c['title'])
    out=[]
    for x in D.get('specials') or []:
        out.append(dict(id=x['id'],kind='special',title=x['title'],sort=x['kind'],act=x.get('act',1),
                        only=x.get('only'),body=SPECIAL_BODY[x['id']],
                        where=where.get(x['id'],'티비의 지시를 따른다')))
    return out


def wrap(d,text,font,maxw):
    out=[]
    for para in text.split('\n'):
        if para=='': out.append(''); continue
        line=''
        for ch in para:
            if d.textlength(line+ch,font=font)>maxw and line:
                # 줄 머리에 오면 안 되는 문장부호는 앞줄에 붙인다
                if ch in '.,)”"·!?' : line+=ch; out.append(line); line=''; continue
                out.append(line.rstrip()); line=ch.lstrip()
            else: line+=ch
        if line: out.append(line)
    return out
# 63mm 카드에서 단위 25 = 7.1pt 다. 읽히려면 9pt(=단위 32) 쯤은 돼야 한다.
BODY=[34,32,30,28,26,25,24,23,22,21,20,19,18]
CHOICE=[34,32,30,28,27,25]
LEAD=1.68
OVERFLOW=[]
def fit(d,text,maxw,maxh,sizes,lead=1.5,w='Regular',who=''):
    """가장 큰 크기부터 넣어 본다. 제일 작은 크기로도 안 들어가면 적어 둔다."""
    for sz in sizes:
        f=F(sz,w); ls=wrap(d,text,f,maxw); lh=sz*S*lead
        h=sum(lh if l else lh*0.5 for l in ls)
        if h<=maxh: return f,ls,lh
    OVERFLOW.append((who or text[:12], len(text), int(h-maxh)))
    return f,ls,lh
def split_voice(text):
    """증언 본문을 (경찰이 적은 머리말, 증인이 한 말) 로 가른다.

    『 로 열리는 데서부터가 증인의 목소리다. 그 앞은 조서를 적은 사람의 메모다.
    한 장 안에서 적은 사람과 말한 사람이 글꼴로 갈린다.
    """
    i=text.find('『')
    return (text,'') if i<0 else (text[:i].rstrip('\n'), text[i:])
def fit2(d,head,quote,maxw,maxh,sizes,lead=1.5,who=''):
    """글꼴이 다른 두 덩어리를 한 칸에. 둘을 같이 재야 크기가 맞는다."""
    for sz in sizes:
        fa=F(sz); fb=F(sz,'Voice'); lh=sz*S*lead
        la=wrap(d,head,fa,maxw) if head else []
        lb=wrap(d,quote,fb,maxw) if quote else []
        h=sum(lh if l else lh*0.5 for l in la+lb)+(lh*0.5 if la and lb else 0)
        if h<=maxh: return fa,la,fb,lb,lh
    OVERFLOW.append((who or head[:12], len(head)+len(quote), int(h-maxh)))
    return fa,la,fb,lb,lh
def para(d,x,y,ls,f,lh,fill):
    for l in ls:
        if l: d.text((x,y),l,font=f,fill=fill); y+=lh
        else: y+=lh*0.5
    return y
def X(v): return int(v*S)

def base(c):
    im=sheet(c); d=ImageDraw.Draw(im)
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    d.rectangle([X(34),X(43),X(174),X(47)],fill=ACT[c['id'][0]][1])
    k=c['id'][0]; act=ACT[k][0]
    # 막은 섞인 더미에서 갈라내야 하니 네모 탭으로 크게 — 머리글 줄 안에 앉힌다
    n={'K':'1막','B':'2막','G':'3막'}.get(k)
    x=X(40)
    if n:
        af=M(34,True); aw=d.textlength(n,font=af); bx=x+aw+X(24)
        d.rectangle([x,X(62),bx,X(122)],outline=WHITE,width=X(3))
        d.text(((x+bx)//2,X(92)),n,font=af,fill=WHITE,anchor='mm')
        x=bx+X(18)
    d.text((x,X(94)),act,font=F(26),fill=GRAY,anchor='lm')
    d.text((X(588),X(94)),c['id'],font=D(34),fill=WHITE,anchor='rm')
    tf=F(44,'Medium')
    if d.textlength(c['title'],font=tf)>X(548): tf=F(36,'Medium')
    d.text((X(40),X(186)),c['title'],font=tf,fill=WHITE,anchor='lm')
    d.line([X(40),X(228),X(588),X(228)],fill=LINE,width=X(2))
    return im,d
def footer(d,label,big,color=ORA2):
    d.line([X(40),X(739),X(588),X(739)],fill=LINE,width=X(2))
    d.text((X(40),X(772)),label,font=M(21),fill=GRAY,anchor='lm')
    f=M(46,True); w=d.textlength(big,font=f)
    x2,y1,y2=X(588),X(752),X(820)
    d.rectangle([x2-w-X(34),y1,x2,y2],outline=WHITE,width=X(3))
    d.text(((x2-w-X(34)+x2)//2,(y1+y2)//2),big,font=f,fill=WHITE,anchor='mm')
    d.rectangle([X(40),X(838),X(588),X(842)],fill=ORA)
def hintblock(d,hint):
    d.text((X(40),X(622)),'눈여겨볼 것',font=M(18,True),fill=WHITE,anchor='lm')
    d.line([X(188),X(622),X(588),X(622)],fill=LINE,width=X(1))
    f,ls,lh=fit(d,hint,X(548),X(84),[27,25,23,21],1.45)
    para(d,X(40),X(644),ls,f,lh,WHITE)

def front(c):
    if c['kind']=='special': return special_front(c)
    if c['kind']=='ending': return ending_code_side(c)
    im,d=base(c); k=c['kind']
    if k=='photo':
        d.rounded_rectangle([X(40),X(250),X(588),X(588)],radius=X(18),fill=PANEL)
        cx,cy=X(314),X(372)
        for r,wd in ((58,2),(37,2),(10,2)): d.ellipse([cx-X(r),cy-X(r),cx+X(r),cy+X(r)],outline=GRAY,width=X(wd))
        d.line([cx-X(118),cy,cx-X(84),cy],fill=GRAY,width=X(2)); d.line([cx+X(84),cy,cx+X(118),cy],fill=GRAY,width=X(2))
        d.text((cx,X(478)),'현장 사진',font=F(27),fill=GRAY,anchor='mm')
        f,ls,lh=fit(d,c['desc'],X(500),X(70),[23,21],1.4)
        y=X(526)
        for l in ls: d.text((cx,y),l,font=f,fill=GRAY,anchor='mm'); y+=lh
        hintblock(d,c['hint']); footer(d,'증거 식별 코드',c['code'])
    elif k=='text':
        f,ls,lh=fit(d,c['body'],X(560),X(356),BODY,LEAD,who=c['id'])
        para(d,X(36),X(244),ls,f,lh,WHITE)
        hintblock(d,c['hint']); footer(d,'증거 식별 코드',c['code'])
    elif k=='choice':
        f,ls,lh=fit(d,c['body'],X(560),X(316),CHOICE,LEAD,who=c['id'])
        para(d,X(36),X(250),ls,f,lh,WHITE)
        footer(d,c['foot'],c['id'])
    return im

def back_button(c):
    name,col=ACT[c['id'][0]]
    im=sheet(c,KRAFT); d=ImageDraw.Draw(im)
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    d.rectangle([X(0),X(0),W,X(96)],fill=col)
    pinked(d,0,W,X(96),X(14),col,X(26))
    d.text((X(48),X(48)),c['id'],font=D(52),fill=rgb(_P['paper']),anchor='lm')
    # 서류철 겉장에 찍힌 도장
    cx,cy,r=X(314),X(430),X(176)
    d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=WHITE,width=X(7))
    d.ellipse([cx-r+X(16),cy-r+X(16),cx+r-X(16),cy+r-X(16)],outline=WHITE,width=X(2))
    d.text((cx,cy-X(26)),name,font=F(50,'Medium'),fill=WHITE,anchor='mm')
    d.line([cx-X(84),cy+X(22),cx+X(84),cy+X(22)],fill=WHITE,width=X(2))
    d.text((cx,cy+X(62)),'쿠키 살인 사건',font=M(22),fill=WHITE,anchor='mm')
    d.text((X(314),X(754)),'티비에 코드를 넣어 연다',font=M(22),fill=GRAY,anchor='mm')
    d.rectangle([X(40),X(838),X(588),X(842)],fill=col)
    return im
GOLD=(198,170,110)
def ending_code_side(c):
    from cookie import draw_cookie
    im=sheet(c,KRAFT); d=ImageDraw.Draw(im)
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    d.text((X(48),X(92)),'엔딩',font=M(26),fill=GRAY,anchor='lm')
    draw_cookie(im, c['code'], X(315), X(360), X(300))
    d=ImageDraw.Draw(im)
    fz=60 if len(c['code'])<=4 else (52 if len(c['code'])==5 else 46)
    d.text((X(315),X(600)),c['code'],font=F(fz,'Medium'),fill=WHITE,anchor='mm')
    d.rectangle([X(230),X(648),X(400),X(652)],fill=GOLD)
    d.text((X(315),X(724)),'티비가 이 이름을 부르면 뒤집는다',font=F(24),fill=GRAY,anchor='mm')
    d.line([X(60),X(852),X(570),X(852)],fill=(60,64,68),width=X(2))
    for x in (60,566): d.ellipse([X(x-6),X(820),X(x+6),X(832)],fill=LINE)
    return im
def novel_lines(d,text,font,maxw,indent):
    """소설 조판 — 문단 첫 줄 들여쓰기, 대사는 들여 쓰지 않는다. (줄, 들여쓰기, 문단 끝인가) 목록."""
    out=[]
    for pi,para in enumerate(text.split('\n\n')):
        if pi: out.append(None)                                  # 문단 사이
        for li,line in enumerate(para.split('\n')):
            talk=line[:1] in '"“『「[(' 
            ind=indent if (li==0 and not talk) else 0
            ws=wrap(d,line,font,maxw-ind) if ind else wrap(d,line,font,maxw)
            # 들여 쓴 첫 줄 뒤로는 다시 온 폭으로 감는다
            if ind and len(ws)>1:
                rest=line[len(ws[0]):].lstrip()
                ws=[ws[0]]+wrap(d,rest,font,maxw)
            for wi,w in enumerate(ws):
                out.append((w, ind if wi==0 else 0, wi==len(ws)-1))
    return out
def novel_fit(d,text,maxw,maxh,sizes,lead,who):
    for sz in sizes:
        f=F(sz); lh=sz*S*lead
        ls=novel_lines(d,text,f,maxw,sz*S)
        h=sum(lh*0.35 if l is None else lh for l in ls)
        if h<=maxh: return f,ls,lh
    OVERFLOW.append((who, len(text), int(h-maxh)))
    return f,ls,lh
def justify(d,x,y,line,f,width,fill):
    """양쪽 맞춤 — 남는 폭을 글자 사이에 고루 나눈다."""
    n=len(line)
    extra=(width-d.textlength(line,font=f))/max(n-1,1)
    if extra>f.size*0.35: extra=0                               # 너무 벌어지면 맞추지 않는다
    cx=x
    for ch in line:
        d.text((cx,y),ch,font=f,fill=fill); cx+=d.textlength(ch,font=f)+extra
# 엔딩은 A6(105x148)로 뽑는다 — 63:88 그림이 1.67배로 커진다. 단위 20 = 9.4pt.
NOVEL=[30,29,28,27,26,25,24,23,22,21,20,19]
_NOVEL_SZ=[]
def novel_size():
    """열 장이 한 권의 책처럼 같은 크기로 — 가장 긴 글이 들어가는 크기를 모두에 쓴다."""
    if not _NOVEL_SZ:
        d=ImageDraw.Draw(Image.new('RGB',(W,H)))
        best=NOVEL[0]
        for c in CARDS:
            if c['kind']!='ending': continue
            lines=c['back'].split('\n\n'); cue=any(l.startswith('▶') for l in lines)
            body='\n\n'.join(l for l in lines if not l.startswith('▶'))
            for sz in NOVEL:
                f=F(sz); lh=sz*S*1.56
                h=sum(lh*0.35 if l is None else lh for l in novel_lines(d,body,f,X(518),sz*S))
                if h<=X(770 if cue else 820)-X(206): break
            best=min(best,sz)
        _NOVEL_SZ.append(best)
    return _NOVEL_SZ[0]
def back_ending(c):
    """엔딩의 글 쪽 — 소설책의 한 쪽처럼 앉힌다. 장 제목, 들여 쓴 문단, 양쪽 맞춤, 아래에 지시 한 줄."""
    im=sheet(c); d=ImageDraw.Draw(im)
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    # 머리 — 책의 쪽 머리글처럼 작게, 가운데
    d.text((W//2,X(62)),'엔딩  ·  '+c['code'],font=M(19),fill=GRAY,anchor='mm')
    d.text((W//2,X(128)),c['title'],font=F(40,'Medium'),fill=WHITE,anchor='mm')
    d.rectangle([W//2-X(34),X(170),W//2+X(34),X(173)],fill=RED)
    lines=c['back'].split('\n\n')
    cue=[l for l in lines if l.startswith('▶')]
    body='\n\n'.join(l for l in lines if not l.startswith('▶'))
    L,R=X(56),X(574); top=X(206)
    bottom=X(770) if cue else X(820)
    f,ls,lh=novel_fit(d,body,R-L,bottom-top,[novel_size()],1.56,c['id'])
    y=top
    for l in ls:
        if l is None: y+=lh*0.35; continue
        txt,ind,last=l
        if last: d.text((L+ind,y),txt,font=f,fill=WHITE)
        else: justify(d,L+ind,y,txt,f,R-L-ind,WHITE)
        y+=lh
    if cue:
        d.line([X(56),X(790),X(574),X(790)],fill=LINE,width=X(1))
        d.text((X(574),X(818)),cue[0],font=M(20,True),fill=RED,anchor='rm')
    d.text((W//2,X(852)),'— '+c['id']+' —',font=D(22),fill=GRAY,anchor='mm')
    return im
def stamp(im, text, cx, cy, r, color, angle=-11):
    """고무도장 자국 — 비스듬히 찍힌 원형 인장."""
    pad=int(r*1.5)
    lay=Image.new('RGBA',(pad*2,pad*2),(0,0,0,0)); sd=ImageDraw.Draw(lay)
    o=pad
    sd.ellipse([o-r,o-r,o+r,o+r],outline=color+(235,),width=X(6))
    sd.ellipse([o-r+X(13),o-r+X(13),o+r-X(13),o+r-X(13)],outline=color+(150,),width=X(2))
    f=F(40,'Medium'); w=sd.textlength(text,font=f)
    while w>2*r-X(46) and f.size>X(22):
        f=F(int(f.size/S)-3,'Medium'); w=sd.textlength(text,font=f)
    sd.text((o,o-X(8)),text,font=f,fill=color+(235,),anchor='mm')
    sd.line([o-w/2,o+X(26),o+w/2,o+X(26)],fill=color+(150,),width=X(2))
    sd.text((o,o+X(52)),'쿠키 살인 사건',font=M(17),fill=color+(150,),anchor='mm')
    lay=lay.rotate(angle,resample=Image.BICUBIC,center=(o,o))
    im.paste(lay,(cx-pad,cy-pad),lay)


def field(d, y, label, value, vfont=None):
    """양식 한 줄 — 라벨, 밑선, 값."""
    d.text((X(40),y),label,font=M(19),fill=GRAY,anchor='lm')
    d.line([X(40),y+X(21),X(588),y+X(21)],fill=LINE,width=X(1))
    f=vfont or F(27)
    d.text((X(166),y),value,font=f,fill=WHITE,anchor='lm')


def special_front(c):
    """증언·감정서의 앞면 — 라벨이 아니라 서류 겉장이다.

    A6 로 커지면 가운데 패널 하나는 허전하다. 1990년대 조서 겉장처럼 칸을 긋고
    항목을 적고, 한가운데 고무도장을 비스듬히 찍는다.
    """
    im=sheet(c); d=ImageDraw.Draw(im)
    col=ACT[c['id'][0]][1]
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    d.rectangle([X(34),X(43),X(174),X(47)],fill=col)

    d.text((X(40),X(88)),'사건 기록',font=M(22),fill=GRAY,anchor='lm')
    d.text((X(588),X(88)),c['id'],font=D(34),fill=WHITE,anchor='rm')

    # 막은 멀리서도 보여야 한다 — 분류 탭처럼 네모 안에 크게
    af=M(52,True); at='%d막'%c['act']
    aw=d.textlength(at,font=af); bx=X(40)+aw+X(34)
    d.rectangle([X(40),X(128),bx,X(208)],outline=WHITE,width=X(3))
    d.text(((X(40)+bx)//2,X(169)),at,font=af,fill=WHITE,anchor='mm')
    d.text((bx+X(22),X(172)),ACT['KBG'[c['act']-1]][0],font=F(30),fill=GRAY,anchor='lm')

    tf=F(46,'Medium')
    if d.textlength(c['title'],font=tf)>X(548): tf=F(36,'Medium')
    d.text((X(40),X(272)),c['title'],font=tf,fill=WHITE,anchor='lm')
    d.line([X(40),X(318),X(588),X(318)],fill=LINE,width=X(2))

    who='형사만 읽는다' if c.get('only')=='D' else '범인만 읽는다' if c.get('only')=='C' else '둘 다 읽는다'
    field(d,X(374),'문서 종류',c['sort'])
    field(d,X(440),'취급',who)

    stamp(im,c['sort'],X(314),X(624),X(128),WHITE)

    footer(d,'티비가 꺼내라고 할 때 뒤집는다',c['id'])
    d.rectangle([X(40),X(838),X(588),X(842)],fill=col)
    return im


def back_special(c):
    im=sheet(c); d=ImageDraw.Draw(im)
    d.rectangle([X(5),X(5),W-X(6),H-X(6)],outline=LINE,width=X(2))
    d.rectangle([X(34),X(43),X(174),X(47)],fill=VIO)
    d.text((X(40),X(92)),c['sort']+' / '+c['id'],font=M(22),fill=GRAY,anchor='lm')
    if c.get('only')=='D': d.text((X(588),X(92)),'형사만 읽는다',font=F(24,'Medium'),fill=WHITE,anchor='rm')
    d.text((X(40),X(160)),c['title'],font=F(38,'Medium'),fill=WHITE,anchor='lm')
    d.line([X(40),X(206),X(588),X(206)],fill=LINE,width=X(2))
    if c['sort']=='증언':
        fa,la,fb,lb,lh=fit2(d,*split_voice(c['body']),X(560),X(624),BODY,LEAD,who=c['id'])
        y=para(d,X(36),X(224),la,fa,lh,WHITE)
        para(d,X(36),y+lh*0.5,lb,fb,lh,WHITE)
    else:
        f,ls,lh=fit(d,c['body'],X(560),X(624),BODY,LEAD,who=c['id'])
        para(d,X(36),X(224),ls,f,lh,WHITE)
    d.rectangle([X(40),X(838),X(588),X(842)],fill=VIO)
    return im
def back(c):
    cid=c['id']
    if c['kind']=='special': return back_special(c)
    if c['kind']=='ending': return back_ending(c)
    return back_button(c)

CARDS=CARDS+load_specials()

def check_glyphs():
    """카드 글에 글꼴이 못 찍는 글자가 있으면 멈춘다 — 빈 네모로 인쇄되는 사고 방지."""
    sys.path.insert(0, str(ROOT/'design'))
    from make_fonts import check_coverage
    from make_fonts import source_strings
    used=set(source_strings(__file__))
    for c in CARDS:
        for v in c.values():
            if isinstance(v,str): used|=set(v)
    for kind in ('serif','mono'):
        for wt,f in TK['font'][kind]['ttf'].items():
            miss=check_coverage(ROOT/'design'/'fonts'/f, used)
            if miss:
                raise SystemExit('%s 에 없는 글자: %s\n  python3 design/make_fonts.py 를 다시 돌려라'
                                 % (f, ''.join(miss)))

def check_endings():
    """엔딩 카드의 쿠키 이름·제목이 티비 설계와 어긋나면 멈춘다 (옛 졼트브레드 사고 방지)."""
    src=(ROOT/'tv'/'source.html').read_text(encoding='utf-8')
    D=json.loads(re.search(r'const DEFAULT_DATA\s*=\s*(\{.*?\n\});',src,re.S).group(1))
    tv={e['id']:(e['code'],e['title']) for e in D.get('endings') or []}
    mine={c['id']:(c['code'],c['title']) for c in CARDS if c['kind']=='ending'}
    if tv!=mine:
        raise SystemExit('엔딩이 티비와 다르다\n  티비: %s\n  카드: %s'%(tv,mine))

if __name__=='__main__':
    check_endings(); check_glyphs()
    import atexit
    atexit.register(lambda: OVERFLOW and print('칸을 넘친 카드:', OVERFLOW))
    out=sys.argv[1]; os.makedirs(out,exist_ok=True)
    for c in CARDS:
        front(c).save('%s/%s_front.png'%(out,c['id'])); back(c).save('%s/%s_back.png'%(out,c['id']))
    print('ok',len(CARDS))

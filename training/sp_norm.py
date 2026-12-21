# 띄어쓰기 학습·시험 자료를 판독기 기준(2026-12-07 저장소 주인이 정함)으로 맞춘다
# 1 조사는 붙인다  2 '왈'은 띄운다  3 의존 명사는 띄운다(2026-12-16 바꿈. 전에는 붙였다)  4 'ᄒᆞ다'는 앞말에 붙인다  5 인물 이름과 호칭은 붙인다(이부인)
SP_DIR = globals().get('SP_DIR', './')
import gzip, re, unicodedata, collections, sys, json
n = lambda s: unicodedata.normalize('NFC', s)
CL = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]*[ᆨ-ᇿퟋ-ퟻ]*|.', re.S)
syl = lambda w: CL.findall(w)
S = lambda s: [n(x) for x in s.split()]
PART = set(S('의 을 를 ᄅᆞᆯ ᄋᆞᆯ 과 에 은 는 ᄂᆞᆫ ᄋᆞᆫ 으로 ᄋᆞ로 ᄭᅴ ᄭᅴ셔 의게 에셔 의셔'))
PART_N = set(S('이 가 도 와 로 ᄃᆞ려 이며 이오 이라 이니'))                     # 홀로도 쓰는 말(이=이것, 가=가다 등)이라 앞말이 이름씨일 때만
ATT = S('의 을 를 ᄅᆞᆯ ᄋᆞᆯ 이 은 ᄂᆞᆫ 과 로 ᄋᆞ로')
DEP = S('즉 바 줄 쥴 듯 ᄃᆞᆺ ᄯᅳᆺ 것 거 ᄯᆞᄅᆞᆷ ᄲᅮᆫ 뿐 슈 수 리 톄 쳬 양')
DEP_TAIL = set([''] + S('이 을 ᄋᆞᆯ 를 ᄅᆞᆯ 의 은 ᄂᆞᆫ 도 ᄒᆞ ᄒᆞ니 ᄒᆞ고 ᄒᆞ여 ᄒᆞ더라 ᄒᆞᆫ 니 라 이라 이니 업 업ᄉᆞ 업ᄂᆞ 업고 업더라 업다 잇 잇ᄂᆞ 잇고 시 ᄉᆞᆯ ᄉᆞᆫ ᄉᆞᆯ ᄉᆡ 시라 시니'))
TITLE = S('부인 ᄐᆡ부인 태부인 승상 승샹 샹셔 상셔 쇼져 소져 공ᄌᆞ 태ᄌᆞ ᄐᆡᄌᆞ 원슈 원쉬 부마 공쥬 한림 시랑 태부 ᄐᆡ부 각노 각로 태ᄉᆞ ᄐᆡᄉᆞ 낭군 노야 노얘 샹공 상공 쳐ᄉᆞ 학ᄉᆞ ᄒᆞᆨᄉᆞ 어ᄉᆞ 시어ᄉᆞ 도독 장군 쟝군 공 씨')
STOP = set(S('그 뎌 져 두 세 네 모든 여러 졔 그ᄃᆡ 엇던 이런 그런 뎌런 우리 너 나 내 네 ᄒᆞᆫ 일 엇지 다 ᄯᅩ 각 본 쳔 만 ᄇᆡᆨ 왈 즉'))
HAJ = lambda w: w.startswith(n('ᄒᆞ')) and not re.match(n('ᄒᆞᆫ|ᄒᆞᄂᆞᆯ|ᄒᆞ로|ᄒᆞ나|ᄒᆞᆫ가지|ᄒᆞᆫ번'), w)
FIN_NL = re.compile('[\u11ab\u11af]$')   # 받침 ㄴ·ㄹ (현대 글자는 NFD로 풀어 본다)
VERBEND = re.compile(n('(다|라|오|고|니|며|여|셔|치|시|게|지|디|야|뇨|리|면|아|어|히|이)$'))
C = None
def nouns(lines):
    global C
    C = collections.Counter(w for l in lines for w in l.split())
    cnt = collections.Counter()
    for w, k in C.items():
        for a in S('을 를 ᄋᆞᆯ ᄅᆞᆯ 의'):
            if w.endswith(a) and len(syl(w)) > len(syl(a)): cnt[w[:-len(a)]] += k
    return {p for p, k in cnt.items() if k >= 3 and not VERBEND.search(p)}
PREF = None
def attested(prefix, k=3):
    global PREF
    if PREF is None:
        PREF = collections.Counter()
        for w, c in C.items():
            g = syl(w)
            for i in range(2, len(g) + 1): PREF[''.join(g[:i])] += c
    return PREF[prefix] >= k
# 2026-12-11 저장소 주인이 더 정함: 6 수+단위는 띄운다(ᄒᆞᆫ 번, 삼 년)  7 지시어+명사는 띄운다(이 날, 그 ᄯᆡ)
# 8 부정·보조 용언은 붙인다(아니ᄒᆞ다, 못ᄒᆞ다, 갈ᄃᆞᆺᄒᆞ니, 업시ᄒᆞ다)  9 굳은 말은 붙인다(그런고로, 여ᄎᆞ여ᄎᆞ, 엇지ᄒᆞ리오)
NUM = S('여러 두어 몃 몇 ᄒᆞᆫ 한 두 세 셰 네 다ᄉᆞᆺ 다섯 여ᄉᆞᆺ 여섯 닐곱 일곱 여ᄃᆞᆲ 여덟 아홉 열 일 이 삼 ᄉᆞ 사 오 륙 뉵 칠 팔 구 십 ᄇᆡᆨ 백 쳔 천 만')
UNIT = S('번 년 날 ᄃᆞᆯ ᄒᆡ 가지')
NUM_SKIP = set(S('ᄒᆞᆫ가지 한가지 오날 만날 이번 그번'))   # 같은 뜻(한가지로), 오늘, 만나다, 이번은 한 말로 둔다
DEM = S('이 그 뎌 져 저')
DEM_N = S('날 ᄯᆡ ᄯᅢ 때 곳 ᄉᆞ이 사이 일 말 밤 ᄉᆞᄅᆞᆷ 사ᄅᆞᆷ')
NEG = set(S('아니 못'))
LIKE = re.compile(n('(듯|ᄃᆞᆺ|ᄯᅳᆺ)$'))
WITHOUT = set(S('업시 업시도'))
HOW = set(S('엇지 엇디 어지 엇더 엇디ᄒᆞ'))
PUNC_END = re.compile(r'[,.?!:;·…]+$')
def gstart(g, u):
    """글자(음절 묶음) 목록 g가 낱말 u로 시작하나. 'ᄒᆡ'가 'ᄒᆡᆼ'의 앞부분으로 잡히지 않게 음절 단위로 본다."""
    k = syl(u); return g[:len(k)] == k
def split_word(w):
    """수+단위, 지시어+명사를 둘로 나눈다. 나눈 앞뒤 낱말은 붙이기 규칙에서 빼려고 표시한다."""
    g = syl(w)
    if any(gstart(g, s) for s in NUM_SKIP): return None
    for heads, tails, k in ((NUM, UNIT, '수+단위 띄움'), (DEM, DEM_N, '지시어+명사 띄움')):
        for a in heads:
            if not gstart(g, a): continue
            r = g[len(syl(a)):]
            u = next((u for u in tails if gstart(r, u)), None)
            if u and len(r) <= len(syl(u)) + 3: return a, ''.join(r), k
    return None
# 2026-12-15 저장소 주인이 정함: 10 자기 낮춤말 뒤의 한 글자 이름은 띄운다(불초아연은 → 불초아 연은). 사이트 page.src.html의 spHumble과 같게
HUMBLE = S('불초아 불쵸아 불초ᄌᆞ 불쵸ᄌᆞ 쇼ᄌᆞ 소ᄌᆞ 쇼녀 소녀 쇼쳡 소쳡 신쳡')
HUM_P = set(S('은 는 ᄂᆞᆫ 이 의 을 를 ᄋᆞᆯ ᄅᆞᆯ 도 과 와 로 ᄋᆞ로 으로 의게 이라 이니 이오'))
HUM_NOT = set(S('ᄒᆞ 하 등 들 ᄯᅳᆯ 도 이 의 만 은 는 가 ᄂᆡ 네 며 고 ᄭᅴ 게'))
def split_humble(w):
    g = syl(w)
    for h in HUMBLE:
        k = syl(h); r = len(g) - len(k)
        if 2 <= r <= 3 and g[:len(k)] == k and g[len(k)] not in HUM_NOT and ''.join(g[len(k) + 1:]) in HUM_P:
            return h, ''.join(g[len(k):])
    return None
HA_NOT = re.compile(n('ᄒᆞᆫ(갓|가지|ᄀᆞ지|번|날|ᄯᆡ|ᄯᅢ|편|칼|두|ᄉᆞᆷ)|ᄒᆞᄂᆞᆯ|ᄒᆞ로'))   # 한갓, 한가지, 한번, 하늘, 하루는 'ᄒᆞ다'가 아님
# 2026-12-16 저장소 주인이 정함: 3 의존 명사(즉·바·줄·듯·것·ᄲᅮᆫ·슈 등)는 앞말과 띄운다(드른 즉, 못ᄒᆞᆯ 줄). 사이트 page.src.html의 spDep과 같게
# 관형형(받침 ㄴ·ㄹ로 끝나는 말) 바로 뒤에 붙은 의존 명사만 나눈다. 한 글자 앞말은 흔한 관형형만(ᄒᆞᆯ 줄, 갈 듯). 리·양·수·거는 이름씨와 헷갈려 뺀다
DEP_SP = S('즉 바 줄 쥴 듯 ᄃᆞᆺ ᄯᅳᆺ 것 거시 거슬 거ᄉᆞᆯ 거ᄉᆡ 거셰 ᄯᆞᄅᆞᆷ ᄲᅮᆫ 뿐 슈 톄 쳬')   # 거시·거슬은 '것이·것을'을 이어 적은 꼴
DEP_ONE = set(S('ᄒᆞᆫ ᄒᆞᆯ 한 할 갈 간 올 온 볼 본 될 된 알 안 줄 준 쥴 쥰 살 산 날 난 들 든 일 인 홀 혼 술 쓸 쓴 업슨 잇ᄂᆞᆫ 잇슨 업ᄂᆞᆫ 잇ᄉᆞᆯ 업ᄉᆞᆯ 그런 이런 뎌런 엇진'))
DEP_EXC = S('일즉 일쯕 일직 일즙 져근듯 져근덧 져근ᄃᆞᆺ')   # 한 낱말(일찍, 잠깐)이라 나누지 않음
def split_dep(w):
    if any(w.startswith(x) for x in DEP_EXC): return None
    g = syl(w)
    for k in range(1, len(g)):
        pre, rest = ''.join(g[:k]), ''.join(g[k:])
        if not FIN_NL.search(unicodedata.normalize('NFD', g[k - 1])): continue
        if k == 1 and pre not in DEP_ONE: continue
        d = next((d for d in DEP_SP if rest.startswith(d) and rest[len(d):] in DEP_TAIL), None)
        fin = unicodedata.normalize('NFD', g[k - 1])[-1]
        if d == n('즉') and fin != '\u11ab': continue   # 즉은 ㄴ 뒤(ᄒᆞᆫ 즉, 드른 즉)만
        if d == n('슈') and fin != '\u11af': continue   # 슈는 ㄹ 뒤(ᄒᆞᆯ 슈)만. 산슈·인슈 같은 이름씨는 그대로
        if d and not (d == n('즉') and pre in (n('그런'), n('이런'), n('뎌런'), n('져런'), n('블연'), n('불연'))): return pre, rest   # 그런즉·불연즉은 굳은 말
    return None
# 2026-12-21 저장소 주인이 정함: 11 인물 묘사·성어로 쓰는 네 글자 한자어는 붙인다(셩ᄒᆡᆼᄉᆞ덕, 칠쳑장신, ᄃᆡ경실ᄉᆡᆨ)
# 네 글자 한자어인지는 사이트 한자 사전으로 본다: web/hj_dict.json(옛 표기, 장서각 병기)에 네 글자로 있거나,
# 두 글자 가운데 하나 이상이 옛 표기 한자어이고 현대 표기로 바꾸면 web/hj_sy.json(성어 사전)에 있는 말. 숫자만으로 된 말은 뺀다
import os, itertools, json as _json
_WEB = os.path.join(os.path.dirname(os.path.abspath(globals().get('__file__', 'training/sp_norm.py'))), '..', 'web')
HJ_OLD4, HJ_OLD2, HJ_SY4 = set(), set(), set()
def _load_hj():
    if HJ_OLD2: return
    d = _json.load(open(os.path.join(_WEB, 'hj_dict.json')))
    for k in ('a', 'c'):
        for w, h in d[k].items():
            hh = h if isinstance(h, str) else (h[0] if h else '')
            g = syl(n(w))
            if len(g) == 4 and len(hh) == 4: HJ_OLD4.add(n(w))
            if k == 'a' and len(g) == 2: HJ_OLD2.add(n(w))
    HJ_SY4.update(w for w in _json.load(open(os.path.join(_WEB, 'hj_sy.json'))) if len(w) == 4)
_PAL = {'\u1163': '\u1161', '\u1167': '\u1165', '\u116d': '\u1169', '\u1172': '\u116e', '\u1168': '\u1166', '\u1164': '\u1162'}
def _modern(g):   # 옛 표기 한 글자 → 현대 표기 후보들
    d = unicodedata.normalize('NFD', g)
    if not d or not '\u1100' <= d[0] <= '\u1112': return [g]
    i, v, f = d[0], d[1:2], d[2:]
    v = {'\u119e': '\u1161', '\u11a1': '\u1162'}.get(v, v)
    if i in '\u1103\u1110' and v in ('\u1175', '\u1163', '\u1167', '\u116d', '\u1172'): i = {'\u1103': '\u110c', '\u1110': '\u110e'}[i]
    if i in '\u1109\u110c\u110e': v = _PAL.get(v, v)
    if v == '\u1174' and i != '\u110b': v = '\u1175'
    out = [n(i + v + f)]
    for a, bs in (('\u1102', '\u1105\u110b'), ('\u110b', '\u1105\u1102'), ('\u1105', '\u1102\u110b')):
        if i == a: out += [n(b + v + f) for b in bs]
    return out
_NUMS = set(syl(n('일이삼ᄉᆞ사오륙뉵칠팔구십ᄇᆡᆨ백쳔천만')))
_HJ4C = {}
def is_hj4(w):
    r = _HJ4C.get(w)
    if r is None:
        _load_hj(); g = syl(w)
        r = len(g) == 4 and not all(x in _NUMS for x in g) and (w in HJ_OLD4 or ((''.join(g[:2]) in HJ_OLD2 or ''.join(g[2:]) in HJ_OLD2)
            and any(''.join(c) in HJ_SY4 for c in itertools.product(*[_modern(x) for x in g]))))
        _HJ4C[w] = r
    return r
HJ4_TAIL = sorted(set(S('이 을 를 ᄋᆞᆯ ᄅᆞᆯ 은 는 ᄂᆞᆫ ᄋᆞᆫ 의 과 와 로 으로 ᄋᆞ로 에 이라 이오 이니 이며 도 ᄒᆞ ᄒᆞ고 ᄒᆞ니 ᄒᆞ여 ᄒᆞ야 ᄒᆞᆫ ᄒᆞ며 ᄒᆞ더라 ᄒᆞ믈 ᄒᆞ미 ᄒᆞᆷ을 ᄒᆞ시고 ᄒᆞ시니 하고 하니 하여 하야 한')), key=len, reverse=True)
def join_hj4(ws, cnt, ex):
    out = []; i = 0
    while i < len(ws):
        w = ws[i]
        if i + 1 < len(ws) and len(syl(w)) == 2 and PUNC_END.sub('', w) == w:
            g = syl(ws[i + 1]); rest = PUNC_END.sub('', ''.join(g[2:]))
            if len(g) >= 2 and (rest == '' or rest in HJ4_TAIL) and is_hj4(w + ''.join(g[:2])):
                cnt['네 글자 한자어 붙임'] += 1
                if len(ex['네 글자 한자어 붙임']) < 12: ex['네 글자 한자어 붙임'].append(w + ' ' + ws[i + 1])
                out.append(w + ws[i + 1]); i += 2; continue
        out.append(w); i += 1
    return out
# 2026-12-21 저장소 주인이 정함(추천안 그대로): 12 합성 동사는 붙인다(도라오다·나아가다·드러가다·살펴보다·가져오다·니러나다)
# 13 '이ᄀᆞᆺ치'(이같이)는 붙이고 '이 ᄀᆞᆺᄐᆞᆫ'(이 같은)은 띄운다  14 '쇽졀업시·브졀업시·어히업셔' 같은 한 낱말은 붙인다
# 15 의존 명사 'ᄃᆡ(데)·등·쟈(者)'도 띄운다(비ᄒᆞᆯ ᄃᆡ, 신 등, 잇ᄂᆞᆫ 쟤)  16 되풀이 감탄사는 띄운다(ᄋᆡ고 ᄋᆡ고)
# (4 '여러·두어·몃'+단위 띄움은 위의 NUM에 넣음)
def _a(w):   # 아래아를 ㅏ로 바꿔 비교
    return n(unicodedata.normalize('NFD', w).replace('\u119e', '\u1161'))
COMPV = {'도라': ('오', '와', '가', '보', '셔'), '나아': ('가', '오', '와'), '드러': ('가', '오', '와'),
         '살펴': ('보',), '가져': ('오', '가', '와'), '니러': ('나',), '이러': ('나',)}
COMPV = {n(k): tuple(n(x) for x in v) for k, v in COMPV.items()}
DEMS = set(S('이 그 뎌 져 저'))
LIKE_ADV = re.compile(n('^(ᄀᆞᆺ치|갓치|ᄀᆞ치|가치|ᄀᆞᆺ티|ᄀᆞ티|갓티|ᄀᆞᆺ이|갓이)(도|나|ᄂᆞᆫ|는)?$'))
LIKE_ANY = re.compile(n('^(ᄀᆞᆺ|갓|ᄀᆞᄐ|ᄀᆞ트|ᄀᆞᆺᄐ|ᄀᆞᆺ트|갓ᄐ|갓트|ᄀᆞᆺ흐|갓흐|ᄀᆞᆺ흔|갓흔|ᄀᆞᄐᆞ|ᄀᆞᆺᄐᆞ)'))
UPSI_HEAD = set(S('쇽졀 속졀 속절 쇽절 브졀 부졀 브절 부절 어히 어이 ᄒᆞ염 하염 간ᄃᆡ 간데 쳘'))
DEP_D = set(S('ᄃᆡ ᄃᆡ가 ᄃᆡ를 ᄃᆡᄅᆞᆯ ᄃᆡᄂᆞᆫ ᄃᆡ도 ᄃᆡ업다 ᄃᆡ업ᄉᆞ니 데'))
DEP_J = set(S('쟈 쟤 쟈ᄂᆞᆫ 쟈ᄅᆞᆯ 쟈의 쟈도 쟈ㅣ'))
DEUNG_HEAD = set(S('신 쇼신 소신 쳡 신쳡 너희 우리 노신 쇼뎨 소뎨 뎨 졔'))
INTJ = set(S('ᄋᆡ고 애고 ᄋᆡ구 애구 어화 어하'))
def rules_1221(ws, cnt, ex):
    def note(k, s):
        cnt[k] += 1
        if len(ex[k]) < 12: ex[k].append(s)
    out = []
    for w in ws:
        core = PUNC_END.sub('', w); tail = w[len(core):]; g = syl(core)
        # 16 되풀이 감탄사
        if len(g) == 4 and ''.join(g[:2]) == ''.join(g[2:]) and ''.join(g[:2]) in INTJ:
            note('감탄사 되풀이 띄움', w); out += [''.join(g[:2]), ''.join(g[2:]) + tail]; continue
        # 13 지시어+ᄀᆞᆺ다 꼴(이 ᄀᆞᆺᄐᆞᆫ)은 띄움
        if len(g) >= 3 and g[0] in DEMS:
            r = ''.join(g[1:])
            if LIKE_ANY.match(r) and not LIKE_ADV.match(r):
                note('지시어+ᄀᆞᆺ다 띄움', w); out += [g[0], r + tail]; continue
        # 15 의존 명사 ᄃᆡ(ㄹ 뒤)·쟈(ㄴ·ㄹ 뒤)
        done = False
        for k in range(2, len(g)):
            pre, rest = ''.join(g[:k]), ''.join(g[k:])
            fin = unicodedata.normalize('NFD', g[k - 1])[-1]
            if (rest in DEP_D and fin == '\u11af') or (rest in DEP_J and fin in ('\u11ab', '\u11af')):
                note('의존 명사(ᄃᆡ·쟈) 띄움', w); out += [pre, rest + tail]; done = True; break
        if done: continue
        # 15 등(신등 → 신 등)
        for h in DEUNG_HEAD:
            if core.startswith(h) and core[len(h):] in set(S('등 등이 등은 등을 등ᄋᆞᆫ 등의 등이라')) :
                note('의존 명사(등) 띄움', w); out += [h, core[len(h):] + tail]; done = True; break
        if done: continue
        out.append(w)
    # 12 합성 동사, 13 이ᄀᆞᆺ치, 14 ~업시: 갈린 것을 붙임
    res = []
    for w in out:
        p = res[-1] if res else None
        if p is not None and PUNC_END.sub('', p) == p:
            g = syl(w)
            hp = COMPV.get(n(p)) or COMPV.get(_a(p))
            if hp and g and any(_a(g[0]).startswith(_a(x)) for x in hp):
                note('합성 동사 붙임', p + ' ' + w); res[-1] = p + w; continue
            if p in DEMS and LIKE_ADV.match(PUNC_END.sub('', w)):
                note('이ᄀᆞᆺ치 붙임', p + ' ' + w); res[-1] = p + w; continue
            if p in UPSI_HEAD and w.startswith(n('업')):
                note('~업시 한 낱말 붙임', p + ' ' + w); res[-1] = p + w; continue
        res.append(w)
    return res
def norm_line(l, N, cnt, ex):
    ws = []; keep = set()      # keep: 일부러 나눈 낱말 자리(다시 붙이지 않음)
    for w in n(l).split():
        s = split_word(PUNC_END.sub('', w)) if len(syl(w)) >= 2 else None
        hb = split_humble(w) if not s else None
        if not s and not hb:
            dp = split_dep(PUNC_END.sub('', w))
            if dp:
                cnt['의존 명사 띄움'] += 1
                if len(ex['의존 명사 띄움']) < 12: ex['의존 명사 띄움'].append(w)
                keep.update((len(ws), len(ws) + 1)); ws += [dp[0], w[len(dp[0]):]]; continue
        if hb:
            cnt['낮춤말+이름 띄움'] += 1
            if len(ex['낮춤말+이름 띄움']) < 12: ex['낮춤말+이름 띄움'].append(w)
            keep.update((len(ws), len(ws) + 1)); ws += list(hb); continue
        if s:
            a, r, k = s; cnt[k] += 1
            if len(ex[k]) < 12: ex[k].append(w)
            keep.update((len(ws), len(ws) + 1)); ws += [a, w[len(a):]]
        else: ws.append(w)
    out = []
    for i, w in enumerate(ws):
        # 2 왈 띄움 (뒤에 문장부호가 붙은 '쇼왈,'도)
        core = PUNC_END.sub('', w)
        if core.endswith('왈') and len(syl(core)) >= 2 and core != '왈':
            out.append(core[:-1]); out.append('왈' + w[len(core):]); cnt['왈 띄움'] += 1; ex['왈 띄움'].append(w); continue
        p = out[-1] if out else None
        def merge(k):
            cnt[k] += 1
            if len(ex[k]) < 12: ex[k].append(p + ' ' + w)
            out[-1] = p + w
        if i in keep: out.append(w); continue
        if p is not None and p != '왈' and (i - 1) not in keep:
            pc = PUNC_END.sub('', p)
            if pc == p and w.startswith(n('ᄒᆞ')) and not HA_NOT.match(w):
                if p in NEG or LIKE.search(p) or p in WITHOUT: merge('부정·보조 용언 붙임'); continue
                if p in HOW: merge('굳은 말 붙임'); continue
            if pc == p and (p == n('그런') and w.startswith(n('고로')) or p == n('여ᄎᆞ') and w.startswith(n('여ᄎᆞ'))): merge('굳은 말 붙임'); continue
        if p is not None and p != '왈':
            if w in PART: merge('조사 붙임'); continue
            if w in PART_N and not p.endswith('의') and (p in TITLE or (p in N and C[p + w] >= 5 and w not in ('가', '와'))): merge('조사 붙임'); continue
            if HAJ(w) and p in N and C[p + w] >= 2 and not re.search(n('(져|려|거|나|케|노|듯|ᄐᆞᆺ|이)$'), p) and len(syl(p)) >= 2 and attested(p + syl(w)[0]): merge('ᄒᆞ다 붙임'); continue
            t = next((t for t in TITLE if w.startswith(t) and (w == t or w[len(t):] in DEP_TAIL or w[len(t):] in set(ATT) | PART)), None)
            if t and 1 <= len(syl(p)) <= 3 and p not in STOP and not VERBEND.search(p) and not any(p.endswith(a) for a in ATT) and attested(p + t, 2):
                merge('이름+호칭 붙임'); continue
        out.append(w)
    return ' '.join(rules_1221(join_hj4(out, cnt, ex), cnt, ex))
if __name__ == '__main__':
    tr = gzip.open(SP_DIR + 'sp_train3.txt.gz', 'rt').read().split('\n')
    N = nouns(tr)
    for src, dst in [(SP_DIR + a, SP_DIR + b) for a, b in [('sp_train3.txt.gz', 'sp_train4.txt.gz'), ('sp_test.txt.gz', 'sp_test4.txt.gz'), ('sp_test_kohico.txt.gz', 'sp_test_kohico4.txt.gz')]]:
        cnt = collections.Counter(); ex = collections.defaultdict(list)
        L = gzip.open(src, 'rt').read().split('\n'); out = [norm_line(l, N, cnt, ex) for l in L]
        gzip.open(dst, 'wt').write('\n'.join(out))
        print(src, dict(cnt))
        if 'test' in src:
            for k, v in ex.items(): print('  ', k, ' / '.join(v[:12]))

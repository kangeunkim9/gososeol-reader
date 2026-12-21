# 고소설 전사문에 되풀이되는 틀을 세 층위로 뽑는다 (2026-12-21)
#  1 말 덩어리: 표기 차이를 걷어 낸 같은 말이 1~3 어절로 어떻게 띄어 쓰였나 (각셜, 문 왈, 크게 놀나)
#  2 빈칸 구절: 자주 나오는 낱말은 그대로, 나머지는 '~끝 글자'로 바꾼 2~4 어절 틀 (~이 탄식 왈)
#  3 문장 짜임: 어절마다 끝 글자만 남긴 5 어절 뼈대 (~이 ~을 ~고 ~여 ~니)
# 자료(sp_train4.txt.gz)는 저장소에 넣지 않는다. SP_DIR에 두고 돌린다
import gzip, re, sys, json, random, unicodedata, collections
SP_DIR = globals().get('SP_DIR', sys.argv[1] if len(sys.argv) > 1 else './')
NLINE = int(globals().get('SP_NLINE', 400000))
nfc = lambda s: unicodedata.normalize('NFC', s)
CL = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]*[ᆨ-ᇿퟋ-ퟻ]*|.', re.S)
syl = lambda w: CL.findall(w)
PUNCT = re.compile(r'[.,?!:;·…\-"\'“”‘’()\[\]〔〕□〃#|]')

# 표기 차이 걷어 내기: 비교할 때만 쓰고, 정답 띄어쓰기는 원래 글에서 가져온다
V_MAP = {'\u119e': '\u1161', '\u11a1': '\u1162', '\u1163': '\u1161', '\u1167': '\u1165', '\u116d': '\u1169', '\u1172': '\u116e',
         '\u1164': '\u1162', '\u1168': '\u1166'}   # ㅢ↔ㅣ는 합치지 않음(조사 의/이가 섞임)
I_MAP = {'\u1103': '\u110c', '\u1110': '\u110e', '\u111e': '\u1101', '\u1121': '\u1108', '\u1122': '\u1108',
         '\u1123': '\u1108', '\u1127': '\u110d', '\u112d': '\u110a', '\u1132': '\u1108', '\u1133': '\u1108', '\u1134': '\u110a',
         '\u1136': '\u110d', '\u1139': '\u1108', '\u113c': '\u1109', '\u113e': '\u1109', '\u1140': '\u110b', '\u114c': '\u110b',
         '\u1107\u1107': '\u1108'}
F_MAP = {'\u11f0': '\u11bc'}
def onorm_syl(g, first=True, prev_l=False):
    d = unicodedata.normalize('NFD', g)
    if not d or not ('\u1100' <= d[0] <= '\u115f'): return g
    i = 1
    while i < len(d) and '\u1100' <= d[i] <= '\u115f': i += 1
    ini, rest = d[:i], d[i:]
    j = 0
    while j < len(rest) and ('\u1160' <= rest[j] <= '\u11a7' or '\ud7b0' <= rest[j] <= '\ud7c6'): j += 1
    vow, fin = rest[:j], rest[j:]
    ini = I_MAP.get(ini, ini if len(ini) == 1 else ini[-1])
    vow = ''.join(V_MAP.get(c, c) for c in vow)
    if ini in ('\u1109', '\u110c', '\u110e', '\u110b', '\u1102'):   # 샤·쟈·챠, 녀·여 따위는 ㅏ·ㅓ로 (구개음화·두음 차이)
        vow = {'\u1175\u1161': '\u1161'}.get(vow, vow)
    if first and ini == '\u1102' and vow and vow[0] == '\u1175': ini = '\u110b'   # 낱말 첫머리 니↔이
    if prev_l and ini == '\u1102': ini = '\u1105'   # ㄹ 뒤 ㄴ↔ㄹ(흘니↔흘리)
    fin = ''.join(F_MAP.get(c, c) for c in fin)
    return nfc(ini + vow + fin)
CACHE = {}
def onorm(w):
    r = CACHE.get(w)
    if r is None:
        gs = syl(w); o = []
        for i, g in enumerate(gs):
            pl = i > 0 and unicodedata.normalize('NFD', gs[i - 1])[-1:] == '\u11af'
            o.append(onorm_syl(g, i == 0, pl))
        r = CACHE[w] = ''.join(o)
    return r

def lnorm(g):   # 빈칸 끝 글자용: 아래아만 ㅏ로
    return nfc(unicodedata.normalize('NFD', g).replace('\u119e', '\u1161').replace('\u11a1', '\u1162'))
def words(line):
    return [w for w in PUNCT.sub(' ', nfc(line)).split() if w]

def main():
    random.seed(0)
    lines = gzip.open(SP_DIR + globals().get('SP_FILE', 'sp_train4.txt.gz'), 'rt').read().split('\n')
    lines = random.sample(lines, min(NLINE, len(lines)))
    W = [words(l) for l in lines]
    W = [ws for ws in W if ws]
    # 낱말 빈도(표기 걷어 낸 꼴)
    wc = collections.Counter(onorm(w) for ws in W for w in ws)
    TOP = {w for w, _ in wc.most_common(400)}

    # 1 말 덩어리: 띄어쓰기를 뺀 같은 말 → 띄어 쓴 꼴별 수
    L1 = collections.defaultdict(collections.Counter); L1ex = collections.defaultdict(collections.Counter)
    for ws in W:
        nw = [onorm(w) for w in ws]; ln = [len(syl(w)) for w in ws]
        for k in (1, 2, 3):
            for i in range(len(ws) - k + 1):
                tot = sum(ln[i:i + k])
                if not 2 <= tot <= 6: continue
                if k == 1 and ln[i] < 2: continue
                key = ''.join(nw[i:i + k])
                L1[key][tuple(ln[i:i + k])] += 1
                L1ex[key][' '.join(ws[i:i + k])] += 1
    rows1 = []
    for key, c in L1.items():
        f = sum(c.values())
        if f < 40: continue
        multi = sum(v for t, v in c.items() if len(t) > 1)
        if multi < max(3, 0.03 * f): continue   # 거의 늘 한 어절로 쓰는 말은 띄어쓰기 틀이 아님
        (top, tn), = c.most_common(1)
        ex = L1ex[key]
        rep = ex.most_common(1)[0][0].replace(' ', '')   # 가장 흔한 실제 표기
        g = syl(rep)
        def cut(t): 
            pos = 0; o = []
            for n in t: o.append(''.join(g[pos:pos + n])); pos += n
            return ' '.join(o)
        rows1.append({'틀': cut(top), '나온 수': f, '한 가지로 쓴 비율': round(tn / f, 3),
                      '띄어 쓴 꼴들': {cut(t): v for t, v in c.most_common(4)},
                      '실제 표기 예': [e for e, _ in ex.most_common(6)]})
    rows1.sort(key=lambda r: -r['나온 수'])

    # 2 빈칸 구절 / 3 문장 짜임
    def slot(w, keep): 
        o = onorm(w)
        if keep and o in TOP: return lnorm(w)
        g = syl(w)
        return '~' + (lnorm(g[-1]) if len(g) > 1 else '')
    L2 = collections.Counter(); L2ex = collections.defaultdict(list)
    L3 = collections.Counter(); L3ex = collections.defaultdict(list)
    for ws in W:
        s2 = [slot(w, True) for w in ws]; s3 = [slot(w, False) for w in ws]
        for k in (2, 3, 4):
            for i in range(len(ws) - k + 1):
                t = s2[i:i + k]
                nl = sum(1 for x in t if not x.startswith('~'))
                if nl == 0 or nl == k: continue
                key = ' '.join(t); L2[key] += 1
                if len(L2ex[key]) < 6: L2ex[key].append(' '.join(ws[i:i + k]))
        k = 5
        for i in range(len(ws) - k + 1):
            key = ' '.join(s3[i:i + k]); L3[key] += 1
            if len(L3ex[key]) < 6: L3ex[key].append(' '.join(ws[i:i + k]))
    rows2 = [{'틀': k, '나온 수': v, '실제 예': L2ex[k]} for k, v in L2.most_common(3000) if v >= 30]
    rows3 = [{'뼈대': k, '나온 수': v, '실제 예': L3ex[k]} for k, v in L3.most_common(2000) if v >= 15]
    json.dump({'줄 수': len(W), '말덩어리': rows1, '빈칸구절': rows2, '문장짜임': rows3, '자주 낱말': sorted(TOP)},
              open(SP_DIR + 'sp_patterns.json', 'w'), ensure_ascii=False, indent=0)
    print('줄', len(W), '말덩어리', len(rows1), '빈칸구절', len(rows2), '문장짜임', len(rows3))

if __name__ == '__main__': main()

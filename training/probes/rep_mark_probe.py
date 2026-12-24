# 보정(언어 모델)이 반복 부호 〃를 지우는 문제: 지금 방식과 고친 방식을 검증 작품에서 견준다(Colab GPU 권장, 판독 뒤에는 CPU).
#   까닭: 언어 모델의 바탕인 KOHICO 전사문은 원문 '당〃ᄒᆞᆫ'을 '당당ᄒᆞᆫ〃'(글자를 풀어 쓰고 〃는 어절 끝에)으로 적는다. 언어 모델에서 〃가 엉뚱한 자리에만 나와,
#   보정이 그림에 보이는 〃를 지우거나 앞 글자를 한 번 더 적는다.
#   고친 방식: 〃는 언어 모델로 채점하지 않고 고정 점수(RM_REPS)만 주며, 그 뒤 글자를 채점할 때는 문맥의 〃를 앞 글자로 풀어서 본다.
#   채점: 판독과 정답 모두 〃를 앞 글자로(〃〃는 앞 두 글자로) 풀어 견준다. 정답이 이미 글자를 풀어 쓴 것(바로 앞 6글자 안에 XX나 XYXY)이면 그 〃는 그냥 뺀다(〃를 빠뜨리면 글자가 하나 모자란 것으로 셈). 예전 채점은 〃를 빼고 세어 이 문제가 보이지 않았다.
# 쓰는 법(셀): RM_TAG='p15'; exec(requests.get(RAW + 'training/probes/rep_mark_probe.py').text)
import os, re, json, gzip, math, glob, pickle, unicodedata, random, collections, requests, multiprocessing as mp
import numpy as np
RAWG = globals().get('RM_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/'); ROOT = '/content/drive/MyDrive/고소설_판독기'
TAG = globals().get('RM_TAG', 'p15'); REPS = globals().get('RM_REPS', [-0.8, -0.4, 0.0]); LMF = globals().get('RM_LM', ROOT + '/4_말뭉치_비공개/lm7_all_1223_m8.gz')
nfc = lambda s: unicodedata.normalize('NFC', s); HG = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]|[〃々ゝ〱]')
MK = '〃々ゝ〱'
def ex(T, gt=False):   # 〃를 풀어 쓴 글자 목록
    o, i = [], 0
    while i < len(T):
        if T[i] not in MK: o.append(T[i]); i += 1; continue
        k = 1
        while i + k < len(T) and T[i + k] in MK: k += 1
        t = o[-7:]; dup = gt and (any(t[j] == t[j - 1] for j in range(1, len(t))) or any(t[j] == t[j - 2] and t[j - 1] == t[j - 3] for j in range(3, len(t))))
        if not dup: o += o[-k:]
        i += k
    return o
CACHE = f'/content/rm_{TAG}.pkl'
if not os.path.exists(CACHE):
    s = requests.get(RAWG + 'training/eval_set.py', timeout=60).text; s = s[:s.index('if True:   # 셀에서 exec로')]
    a = "    out = {EV_A: [txt[k] for k in keep], EV_B: [x[0] for x in rb]}\n"; assert s.count(a) == 1
    s = s.replace(a, "    LPS.append([np.asarray(ra[k][2], np.float32) for k in keep])\n" + a)
    X = {'__name__': 'rmp', 'EV_A': TAG, 'EV_B': TAG, 'EV_LM': False, 'LPS': []}; exec(s, X)
    WK = [(g, n) for g, ns in X['WORKS'].items() for n in ns] + [('민간 필사본', n) for n in (201, 202, 203)]; F = []; EA, B, toks = X['EA'], X['B'], X['toks']
    for g, n in WK:
        w = X['find_work'](n); raw = EA['read_gt'](X['gt_files'](w))
        if 'adjust' in X:
            try: raw = X['adjust'](w, raw)[1]
            except Exception as e: print('채점 조정 못 읽음', n, e)
        T_ = HG.findall(nfc(raw)); nm = sum(t in MK for t in T_); GT = ex(T_, True)
        voc = {}; Gi = np.array([voc.setdefault(x, len(voc)) for x in GT], np.int64); P = EA['pages'](w); P = P[1:-1] if len(P) > 4 else P; K = 30 if g[0] == '민' else 12; nf = 0
        for i in (sorted({round(i * (len(P) - 1) / (K - 1)) for i in range(K)}) if len(P) > K else range(len(P))):
            try: im0 = P[i][1]()
            except Exception: continue
            for im, side, crops in (B['pilsa_faces'](im0) if '필' in g else [(B['norm_width'](im), sd, None) for im, sd, _ in B['split_spread'](im0)]):
                r = X['face_texts'](im, crops)
                if not r: continue
                A = [x for t in r[TAG] for x in ex(HG.findall(nfc(t)))]
                if len(A) < 20: continue
                a0, b0, d = X['locate']([voc.get(x, -1) for x in A], Gi)
                if d / max(1, b0 - a0) > 0.4: continue
                F.append({'g': g, 'n': n, 'ref': GT[a0:b0], 'lps': X['LPS'][-1]}); nf += 1
        print(g, nfc(os.path.basename(w)), nf, '쪽 / 정답 속 반복 부호', nm, flush=True)
    pickle.dump({'F': F, 'CH': list(EA['CH'])}, open(CACHE, 'wb'))
D = pickle.load(open(CACHE, 'rb')); F, CH = D['F'], D['CH']
J_ = json.loads(gzip.open(LMF).read()); CTX, V_, N_ = J_['ctx'], J_['V'], J_['N']; NEG = -1e30; MEMO = {}
def lmp(h, c):
    k = (h, c); v = MEMO.get(k)
    if v is None:
        e = CTX.get(h)
        if h == '': v = (e[2].get(c, 0) + e[1] / V_) / (e[0] + e[1])
        else: lo = lmp(h[1:], c); v = lo if not e or e[0] == 0 else (e[2].get(c, 0) + e[1] * lo) / (e[0] + e[1])
        MEMO[k] = v
    return v
def lse(a, b):
    if a < -1e29: return b
    if b < -1e29: return a
    m = max(a, b); return m + math.log(math.exp(a - m) + math.exp(b - m))
_S = r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*'; SYLS = [re.compile(_S + '$'), re.compile('(?:' + _S + '){1,2}$')]
def unrep(pre):
    if '〃' not in pre: return pre
    o = ''
    for ch in re.findall('〃+|[^〃]', pre):
        if ch[0] == '〃': m = SYLS[min(len(ch), 2) - 1].search(o); o += m.group(0) if m else ''
        else: o += ch
    return o
def beam(lp, rep=None, al=0.2, be=0.6, Bw=10):   # rep=None: 지금 사이트 방식
    pad = '^' * (N_ - 1); bs = {'': (0.0, NEG)}; thr = math.log(1e-3)
    for row in lp:
        cand = [i for i in np.nonzero(row > thr)[0] if i]; nb = {}
        def add(k, j, v): e = nb.setdefault(k, [NEG, NEG]); e[j] = lse(e[j], v)
        for pre, (pb, pn) in bs.items():
            tot = lse(pb, pn); add(pre, 0, tot + float(row[0])); ctx = (pad + (pre if rep is None else unrep(pre)))[-(N_ - 1):]
            for i in cand:
                ch = CH[i - 1]; lc = float(row[i]); s = rep if rep is not None and ch == '〃' else al * math.log(lmp(ctx, ch)) + be
                if pre and ch == pre[-1]:
                    add(pre, 1, pn + lc)
                    if pb > NEG: add(pre + ch, 1, pb + lc + s)
                else: add(pre + ch, 1, tot + lc + s)
        bs = dict(sorted(nb.items(), key=lambda kv: -lse(*kv[1]))[:Bw])
    return nfc(max(bs.items(), key=lambda kv: lse(*kv[1]))[0])
def job(a):
    from rapidfuzz.distance import Levenshtein as Lv
    i, rep = a; f = F[i]; o = []; m = 0
    for lp in f['lps']: t = HG.findall(beam(lp, rep)); m += t.count('〃'); o += t
    return i, rep, Lv.distance(ex(o), f['ref']), m
RES = {}
with mp.get_context('fork').Pool(max(2, os.cpu_count() - 1)) as pool:
    for i, rep, d, m in pool.imap_unordered(job, [(i, r) for i in range(len(F)) for r in [None] + REPS], chunksize=2): RES[i, rep] = (d, m)
OUT = {}
for g in ('경판', '완판', '필사본', '민간 필사본'):
    I = [i for i, f in enumerate(F) if f['g'] == g]; tot = sum(len(F[i]['ref']) for i in I); W = sorted({F[i]['n'] for i in I})
    if not I: continue
    print(f'\n[{g}] {len(W)}작품 {len(I)}쪽 {tot}자')
    for r in [None] + REPS:
        E = sum(RES[i, r][0] for i in I); by = {n: (sum(RES[i, r][0] for i in I if F[i]['n'] == n), sum(RES[i, None][0] for i in I if F[i]['n'] == n)) for n in W}
        rnd = random.Random(0); bt = sorted(sum(RES[j, r][0] - RES[j, None][0] for j in (rnd.choice(I) for _ in I)) / tot * 100 for _ in range(1000))
        OUT[f'{g}|{r}'] = {'오류율': 100 * E / tot, '반복 부호': sum(RES[i, r][1] for i in I)}
        print(f'  {"지금" if r is None else "고침 " + str(r):8s} {100 * E / tot:5.2f}%  읽은 〃 {sum(RES[i, r][1] for i in I):4d}  나아짐 {sum(a < b for a, b in by.values())} / 나빠짐 {sum(a > b for a, b in by.values())}  차이 [{bt[25]:+.3f}, {bt[974]:+.3f}]', flush=True)
json.dump(OUT, open(ROOT + f'/기록/반복부호_보정_{TAG}.json', 'w'), ensure_ascii=False, indent=1); print('저장 기록/반복부호_보정_' + TAG + '.json')

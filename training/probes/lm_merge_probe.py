# 언어 모델(보정)을 판본별로 나누지 않고 고소설 글을 모두 합치면 나아지는지 재는 시험(Colab, GPU). 사이트는 바꾸지 않는다.
# 까닭(저장소 주인, 2026-12-23): 고소설의 말투는 판본과 관계없이 거의 같고 표기만 다르다. 그러면 자료를 합치는 편이 나을 수 있다.
# 쓰는 법(셀): LM_TAG='p14'; exec(requests.get(RAW + 'training/probes/lm_merge_probe.py').text)
# 견주는 것
#   따로     지금 방식: 경판본·완판본은 lm7_eval(방각본), 필사본은 lm7_pilsa_eval_1215(필사본). 둘 다 검증 작품을 뺀 채점용
#   따로+위키  위에 위키문헌 필사본 전사(wiki_pilsa_lines.zip)를 더함
#   합침     방각본 + 필사본 + 세종 역사 말뭉치 고소설 전사(sp_gojeon_train_noact)
#   합침+위키  합침 + 위키문헌 필사본 전사
#   합침+위키_작게  앞의 것에서 12번 못 나온 3글자 이상 문맥을 버린 것(사이트에 올릴 만한 크기)
# 새로 더하는 글에서 검증 작품 정답과 글자 8개 연쇄가 30% 넘게 겹치는 줄은 뺀다(같은 판의 전사가 섞이지 않게).
# LM_STEP='크기'로 부르면(판독 결과 /content/lps_<TAG>.pkl이 있을 때, GPU 필요 없음) 사이트에 올릴 만하게 줄인 모델끼리 견준다: 드문 문맥을 몇 번 미만에서 버릴지
# 판독(글자별 확률)은 한 번만 하고, 보정만 바꿔 다시 푼다.
import os, re, json, gzip, zipfile, glob, math, time, random, pickle, unicodedata, collections, multiprocessing as mp, gc, requests
import numpy as np, zlib
H8 = lambda t: zlib.crc32(t.encode())
RAWG = globals().get('LM_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/')
ROOT = '/content/drive/MyDrive/고소설_판독기'; nfc = lambda s: unicodedata.normalize('NFC', s); nfd = lambda s: unicodedata.normalize('NFD', s)
TAG = globals().get('LM_TAG', 'p14'); CP = ROOT + '/4_말뭉치_비공개/'
AB = {'경판': [(0.3, 1.0), (0.4, 1.2)], '완판': [(0.1, 0.3), (0.3, 1.0)], '필사본': [(0.2, 0.6), (0.3, 1.0), (0.4, 1.2)], '민간 필사본': [(0.2, 0.6), (0.3, 1.0), (0.4, 1.2)]}   # 첫 값이 사이트 세기

# ---- 1) 판독: eval_set.py의 면 나누기·거르기를 그대로 쓰고, 행마다 글자별 확률을 남긴다 ----
CACHE = f'/content/lps_{TAG}.pkl'
if not os.path.exists(CACHE):
    s = requests.get(RAWG + 'training/eval_set.py', timeout=60).text; s = s[:s.index('if True:   # 셀에서 exec로')]
    a = "    out = {EV_A: [txt[k] for k in keep], EV_B: [x[0] for x in rb]}\n"; assert s.count(a) == 1
    s = s.replace(a, "    LPS.append([np.asarray(ra[k][2], np.float32) for k in keep])\n" + a)
    X = {'__name__': 'lmp', 'EV_A': TAG, 'EV_B': TAG, 'EV_LM': False, 'LPS': []}; exec(s, X)
    WK = [(g, n) for g, ns in X['WORKS'].items() for n in ns] + [('민간 필사본', n) for n in (201, 202, 203)]
    F = []; EA, B, toks = X['EA'], X['B'], X['toks']
    for g, n in WK:
        w = X['find_work'](n); GT = toks(EA['read_gt'](X['gt_files'](w))); voc = {}; Gi = np.array([voc.setdefault(x, len(voc)) for x in GT], np.int64)
        P = EA['pages'](w); P = P[1:-1] if len(P) > 4 else P; K = 30 if g[0] == '민' else 12; nf = 0
        for i in (sorted({round(i * (len(P) - 1) / (K - 1)) for i in range(K)}) if len(P) > K else range(len(P))):
            try: im0 = P[i][1]()
            except Exception: continue
            for im, side, crops in (B['pilsa_faces'](im0) if '필' in g else [(B['norm_width'](im), sd, None) for im, sd, _ in B['split_spread'](im0)]):
                r = X['face_texts'](im, crops)
                if not r: continue
                A = [x for t in r[TAG] for x in toks(t)]
                if len(A) < 20: continue
                a0, b0, d = X['locate']([voc.get(x, -1) for x in A], Gi)
                if d / max(1, b0 - a0) > 0.4: continue
                F.append({'g': g, 'n': n, 'ref': GT[a0:b0], 'raw': d, 'lps': X['LPS'][-1]}); nf += 1
        print(g, nfc(os.path.basename(w)), nf, '쪽', flush=True)
    VG = set()   # 검증 작품 정답 전부의 글자 8개 연쇄
    for w in glob.glob(glob.glob(ROOT + '/8_*')[0] + '/*/*'):
        if os.path.isdir(w):
            try: G = toks(EA['read_gt'](X['gt_files'](w)))
            except Exception: continue
            VG.update(H8(''.join(G[i:i + 8])) for i in range(len(G) - 7))
    pickle.dump({'F': F, 'VG': VG, 'CH': list(EA['CH'])}, open(CACHE, 'wb')); del X, EA, B; gc.collect()
D = pickle.load(open(CACHE, 'rb')); F, VG, CH = D['F'], D['VG'], D['CH']
print('쪽', len(F), '행', sum(len(f['lps']) for f in F), '/ 검증 정답 연쇄', len(VG), flush=True)

# ---- 2) 새로 더할 글 ----
HG = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]|〃'); fix = lambda s: nfc(nfd(s).replace('ᅌ', 'ᄋ'))
def clean(lines, name):
    out, drop = [], 0
    for t in lines:
        g = HG.findall(fix(t))
        for i in range(0, len(g), 24):   # 한 행 길이만큼 끊는다(사이트가 행마다 따로 읽음)
            u = g[i:i + 24]
            if len(u) < 4: continue
            k = [H8(''.join(u[j:j + 8])) in VG for j in range(len(u) - 7)]
            if k and sum(k) / len(k) > 0.3: drop += 1; continue
            out.append(''.join(u))
    print(name, len(out), '행', sum(len(HG.findall(x)) for x in out), '자 / 검증 작품과 겹쳐 뺀 행', drop, flush=True); return out
with zipfile.ZipFile(ROOT + '/2_학습용_행자료/wiki_pilsa_lines.zip') as z: WIKI = [json.loads(l)['text'] for l in z.read('lines.jsonl').decode().splitlines() if l.strip()]
SJ = gzip.open(glob.glob(CP + '**/sp_gojeon_train_noact.txt.gz', recursive=True)[0], 'rt', encoding='utf-8').read().split('\n')
WIKI = clean(WIKI, '위키문헌'); SJ = clean(SJ, '세종 고소설')

# ---- 3) 언어 모델: 납작한 표 {문맥+글자: 횟수}, {문맥: (합, 종류)} ----
N = 7
def load(p):
    j = json.loads(gzip.decompress(open(p, 'rb').read())); C, H = {}, {}
    for h, (tot, ty, d) in j['ctx'].items():
        H[h] = (tot, ty - len(d))   # 둘째 값: 버린 종류 수
        for c, n in d.items(): C[(h + c)] = n
    return C, H, j['V'], set(j['ctx'][''][2])
def count(lines, V0):
    C, H = {}, {}
    us = [[c for c in nfd(t) if c in V0] for t in lines]
    for n in range(N):
        K = collections.Counter()
        for u in us:
            s = '^' * n + ''.join(u); K.update(s[i:i + n + 1] for i in range(len(s) - n))
        tot = collections.Counter(); cut = collections.Counter()
        for k, v in K.items():
            tot[k[:-1]] += v
            if n >= 3 and v < 2: cut[k[:-1]] += 1
            else: C[k] = v
        for h, v in tot.items(): H[h] = (v, cut[h])
        del K
    return C, H
def merge(parts):
    C, H = {}, {}
    for c, h in parts:
        for k, v in c.items(): C[k] = C.get(k, 0) + v
        for k, (a, b) in h.items(): x = H.get(k, (0, 0)); H[k] = (x[0] + a, x[1] + b)
    return C, H
def prune(M, mc):
    C, H = M; C2 = {}; cut = collections.Counter()
    for k, v in C.items():
        if len(k) >= 4 and v < mc: cut[k[:-1]] += 1
        else: C2[k] = v
    keep = {k[:-1] for k in C2}
    return C2, {h: (a, b + cut[h]) for h, (a, b) in H.items() if h in keep}
def final(M):
    C, H = M; ty = collections.Counter(k[:-1] for k in C)
    return C, {h: (a, b + ty[h]) for h, (a, b) in H.items() if ty[h]}

# ---- 4) 보정 빔 탐색(사이트와 같은 계산) ----
NEG = -1e30; THR = math.log(1e-3); PAD = '^' * (N - 1)
def lse(a, b):
    if a < -1e29: return b
    if b < -1e29: return a
    m = max(a, b); return m + math.log(math.exp(a - m) + math.exp(b - m))
def lmp(h, c):
    k = (h, c); v = MEMO.get(k)
    if v is not None: return v
    e = LH.get(h)
    if h == '': v = (LC.get(c, 0) + e[1] / LV) / (e[0] + e[1])
    else:
        lo = lmp(h[1:], c); v = lo if not e else (LC.get(h + c, 0) + e[1] * lo) / (e[0] + e[1])
    if len(MEMO) > 1500000: MEMO.clear()
    MEMO[k] = v; return v
def beam(lp, al, be, Bw=10):
    bs = {'': [0.0, NEG]}
    for row in lp:
        cand = np.nonzero(row[1:] > THR)[0] + 1; nb = {}; r0 = float(row[0])
        def get(k):
            e = nb.get(k)
            if e is None: e = nb[k] = [NEG, NEG]
            return e
        cl = [(CH[i - 1], float(row[i])) for i in cand]
        for pre, (pb, pn) in bs.items():
            tot = lse(pb, pn); e = get(pre); e[0] = lse(e[0], tot + r0); last = pre[-1] if pre else None
            if cl: ctx = (PAD + pre)[-(N - 1):]
            for ch, lc in cl:
                if ch == last:
                    e = get(pre); e[1] = lse(e[1], pn + lc)
                    if pb > NEG: f = get(pre + ch); f[1] = lse(f[1], pb + lc + al * math.log(lmp(ctx, ch)) + be)
                else: f = get(pre + ch); f[1] = lse(f[1], tot + lc + al * math.log(lmp(ctx, ch)) + be)
        bs = dict(sorted(nb.items(), key=lambda kv: -lse(*kv[1]))[:Bw])
    return nfc(max(bs.items(), key=lambda kv: lse(*kv[1]))[0])
def job(a):
    from rapidfuzz.distance import Levenshtein as Lv
    i, al, be = a; f = F[i]; T = [x for lp in f['lps'] for x in HG.findall(beam(lp, al, be)) if x != '〃']
    return i, al, be, Lv.distance(T, f['ref'])
RES = {}   # (이름, 묶음, 세기) → {쪽: 오류 수}
def run(name, M, V, groups):
    global LC, LH, LV, MEMO
    t0 = time.time(); (LC, LH), LV, MEMO = M, V, {}; gc.collect(); gc.freeze()
    J = [(i, al, be) for i, f in enumerate(F) if f['g'] in groups for al, be in AB[f['g']]]; random.Random(0).shuffle(J)
    with mp.get_context('fork').Pool(globals().get('LM_NP') or max(2, os.cpu_count() - 1)) as pool:
        for i, al, be, d in pool.imap_unordered(job, J, chunksize=4): RES.setdefault((name, F[i]['g'], (al, be)), {})[i] = d
    gc.unfreeze(); print(f'[{name}] 문맥 {len(LH):,} 표 {len(LC):,}  {time.time() - t0:.0f}초  ' + '  '.join(f'{g} {ab}: {100 * sum(v.values()) / sum(len(F[i]["ref"]) for i in v):.2f}%' for (n, g, ab), v in RES.items() if n == name), flush=True)

BC, BH, V, V0 = load(CP + 'lm7_eval.gz'); PC, PH, V2, V02 = load(CP + 'lm7_pilsa_eval_1215.gz'); VV = V0 | V02
print('자모 목록', len(V0), len(V02), len(VV), 'V', V, V2, flush=True)
bang, pil = (BC, BH), (PC, PH); PG = ('필사본', '민간 필사본'); KG = ('경판', '완판')
def pack(M, V):   # 사이트 파일 꼴로 눌러 담은 크기
    x = {}
    for k, v in M[0].items(): x.setdefault(k[:-1], [*M[1][k[:-1]], {}])[2][k[-1]] = v
    return gzip.compress(json.dumps({'N': N, 'V': V, 'ctx': x}, ensure_ascii=False, separators=(',', ':')).encode(), 6)
SIZE = {}
if globals().get('LM_STEP') == '크기':
    AB = {'경판': [(0.3, 1.0), (0.2, 0.6)], '완판': [(0.1, 0.3), (0.2, 0.6)], '필사본': [(0.2, 0.6), (0.15, 0.45)], '민간 필사본': [(0.2, 0.6), (0.15, 0.45)]}
    run('따로', final(bang), V, KG); M = final(prune(pil, 12)); SIZE['따로'] = [len(pack(final(bang), V)) / 1e6, len(pack(M, V2)) / 1e6]; run('따로', M, V2, PG)   # 사이트 필사본 모델도 12번 미만을 버린 것
    aw = merge([bang, pil, count(SJ, VV), count(WIKI, VV)]); del bang, pil, BC, BH, PC, PH; gc.collect()
    for mc in (3, 5, 8, 12):
        M = final(prune(aw, mc)); SIZE[f'합침{mc}'] = [len(pack(M, len(VV))) / 1e6]; run(f'합침{mc}', M, len(VV), KG + PG)
    print('파일 크기(MB)', {k: [round(x, 1) for x in v] for k, v in SIZE.items()}, flush=True)
else:
    run('따로', final(bang), V, KG); run('따로', final(pil), V2, PG)
    wk = count(WIKI, VV); run('따로+위키', final(merge([bang, wk])), V, KG); run('따로+위키', final(merge([pil, wk])), V2, PG)
    sj = count(SJ, VV); al_ = merge([bang, pil, sj]); del bang, pil, sj, BC, BH, PC, PH; gc.collect()
    run('합침', final(al_), len(VV), KG + PG)
    aw = merge([al_, wk]); del al_, wk; gc.collect(); run('합침+위키', final(aw), len(VV), KG + PG)
    sm = final(prune(aw, 12)); run('합침+위키_작게', sm, len(VV), KG + PG)

# ---- 5) 보고: 사이트 세기의 '따로'와 견줌 ----
OUT = []
for g in AB:
    base = RES[('따로', g, AB[g][0])]; I = sorted(base); W = sorted({F[i]['n'] for i in I}); nref = {i: len(F[i]['ref']) for i in I}
    print(f'\n[{g}] {len(W)}작품 {len(I)}쪽, 보정 없음 {100 * sum(F[i]["raw"] for i in I) / sum(nref.values()):.2f}%')
    for (n, gg, ab), v in RES.items():
        if gg != g: continue
        tot = 100 * sum(v.values()) / sum(nref.values()); wd = {w: sum(v[i] - base[i] for i in I if F[i]['n'] == w) for w in W}
        r = random.Random(1); bs = []
        for _ in range(2000):
            k = r.choices(I, k=len(I)); bs.append(100 * sum(v[i] - base[i] for i in k) / sum(nref[i] for i in k))
        bs.sort(); row = {'묶음': g, '언어 모델': n, '세기': ab, '오류율': round(tot, 3), '나아짐': sum(x < 0 for x in wd.values()), '나빠짐': sum(x > 0 for x in wd.values()), '차이95': [round(bs[50], 3), round(bs[1950], 3)]}
        OUT.append(row); print(f"  {n:10s} {str(ab):11s} {tot:6.2f}%  나아짐 {row['나아짐']} / 나빠짐 {row['나빠짐']}  차이 {row['차이95']}", flush=True)
json.dump({'모델': TAG, '크기MB': SIZE, '결과': OUT}, open(ROOT + f"/기록/언어모델_합치기{'_크기' if SIZE else ''}_{TAG}_1223.json", 'w'), ensure_ascii=False, indent=1)
if not SIZE:
    ctx = {}
    for k, v in sm[0].items(): ctx.setdefault(k[:-1], [*sm[1][k[:-1]], {}])[2][k[-1]] = v
    b = gzip.compress(json.dumps({'N': N, 'V': len(VV), 'ctx': ctx}, ensure_ascii=False, separators=(',', ':')).encode(), 9); open(CP + 'lm7_all_eval_1223_m12.gz', 'wb').write(b)
    print('저장 언어모델_합치기 / lm7_all_eval_1223_m12.gz', f'{len(b) / 1e6:.1f}MB', flush=True)

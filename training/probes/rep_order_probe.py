# 판독이 원문 '일〃은'을 '일일은〃'으로 적는 것(옛 전사 자료의 버릇)을 규칙으로 바로잡으면 나아지는지 검증 작품에서 잰다(2027-01-01).
# 견주는 것: 지금 사이트 방식 / 규칙 1('일일은〃'만) / 규칙 2(같은 글자 둘 + 한 글자 + 〃) / 규칙 3(한 글자나 두 글자 + 〃). 바뀐 자리를 정답과 함께 모두 찍는다.
# 판독은 rep_mark_probe.py의 앞부분을 그대로 쓴다(사이트 언어 모델 1.1.1과 같은 셈). 쓰는 법(셀): RM_TAG='m2'; exec(requests.get(RAW + 'training/probes/rep_order_probe.py').text)
import requests, collections, random, os, json, multiprocessing as mp
if 'beam' not in globals():
    _s = requests.get(globals().get('RM_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/') + 'training/probes/rep_mark_probe.py', timeout=60).text
    exec(_s[:_s.index('def job(a):')], globals())
def fix(t, rule):   # t: 글자 목록 -> (고친 목록, 바꾼 자리 [(앞뒤 글, 고친 글)])
    o, ch = [], []
    for i, c in enumerate(t):
        if c == '〃' and o and o[-1] != '〃' and not (i + 1 < len(t) and t[i + 1] == '〃'):
            for k in ((1, 2) if rule == 3 else (1,)):
                w = o[-k - 2:]
                if len(w) == k + 2 and w[0] == w[1] and '〃' not in w and w[1] != w[2] and (rule > 1 or w == ['일', '일', '은']):
                    n = [w[0], '〃'] + w[2:]; ch.append((''.join(o[-k - 6:]) + '〃' + ''.join(t[i + 1:i + 4]), ''.join(w) + '〃', ''.join(n))); o[-k - 2:] = n; break
            else: o.append(c)
        else: o.append(c)
    return o, ch
def job2(i):
    from rapidfuzz.distance import Levenshtein as Lv
    f = F[i]; L = [HG.findall(beam(lp, -0.4)) for lp in f['lps']]; R = []
    for r in (0, 1, 2, 3):
        o, c = [], []
        for t in L: a, b = fix(t, r) if r else (t, []); o += a; c += b
        R.append((Lv.distance(ex(o), f['ref']), sum(x == '〃' for x in o), c))
    return i, R
if not globals().get('RO_TEST'):
    with mp.get_context('fork').Pool(max(2, os.cpu_count() - 1)) as pool: RO = dict(pool.imap_unordered(job2, range(len(F)), chunksize=2))
    SAVE = {}
    for g in ('경판', '완판', '필사본', '민간 필사본'):
        I = [i for i, f in enumerate(F) if f['g'] == g]
        if not I: continue
        tot = sum(len(F[i]['ref']) for i in I); W = sorted({F[i]['n'] for i in I}); print(f'\n[{g}] {len(W)}작품 {len(I)}쪽 {tot}자')
        for r in range(4):
            E = sum(RO[i][r][0] for i in I); n = sum(len(RO[i][r][2]) for i in I)
            up = [i for i in I if RO[i][r][0] < RO[i][0][0]]; dn = [i for i in I if RO[i][r][0] > RO[i][0][0]]
            SAVE[f'{g}|{r}'] = [100 * E / tot, n, len(up), len(dn)]; print(f'  {["지금", "규칙 1", "규칙 2", "규칙 3"][r]}  {100 * E / tot:.3f}%  〃 {sum(RO[i][r][1] for i in I)}  바꾼 곳 {n}  나아진 면 {len(up)} / 나빠진 면 {len(dn)}', flush=True)
        C = collections.Counter((a, b) for i in I for _, a, b in RO[i][3][2]); print('  바꾼 꼴(규칙 3):', C.most_common(60))
        for i in I:
            if any(RO[i][r][0] > RO[i][0][0] for r in (1, 2, 3)): print('  나빠진 면', F[i]['n'], [RO[i][r][0] for r in range(4)], RO[i][3][2])
    json.dump(SAVE, open(ROOT + f'/기록/반복부호_순서_{TAG}.json', 'w'), ensure_ascii=False, indent=1); print('끝')

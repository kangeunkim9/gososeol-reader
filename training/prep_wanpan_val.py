# 완판본 시험용 작품 늘리기(Colab, GPU, 2026-12-25). 학습은 하지 않고, 사이트도 바꾸지 않는다.
# 까닭: 완판본 시험 작품이 4종뿐이라 경판본(16종)에 견주어 너무 적다. 용문전(12번)은 간행지가 완산(전주)이라 완판본인데 경판본 묶음에 들어 있었다.
# 하는 일
#   1) 원문 받기(위키미디어 공용, 퍼블릭 도메인): 소대성전 2종, 화용도 2종, 조웅전 상·2권. 후보가 둘이면 여섯 면씩 읽어 정답과 더 잘 맞는 책을 고른다
#   2) 시험용 폴더에 넣기: 24 소대성전(완판43장본), 4 화용도, 204 조웅전(완판 상·2권 각 33장. 정답은 KOHICO 전사). 정답과 15% 넘게 다르면 판이 다른 것으로 보고 넣지 않는다
#   3) 학습에 쓴 자료와 겹치는지 보기: AI허브 목판본 소설(심청전·춘향전)과 고쳐 보낸 면이 시험용 작품과 같은 판인지
#   4) 새 시험 작품의 글을 뺀 채점용 언어 모델 만들기(lm7_eval_wan.gz)
#   5) 경판본 15종, 완판본 8종, 필사본 소설 8종(역사 기록인 계해반정록·산성일기는 뺌)을 지금 사이트 모델로 재기
# 쓰는 법(셀): WV_TAG='p15'; exec(requests.get(RAW + 'training/prep_wanpan_val.py').text)
import os, re, json, gzip, glob, zipfile, shutil, subprocess, sys, unicodedata, urllib.parse, collections, requests
WV_TAG = globals().get('WV_TAG', 'p15'); WV_RAW = globals().get('WV_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/')
WV_ROOT = '/content/drive/MyDrive/고소설_판독기'; _n = lambda s: unicodedata.normalize('NFC', s)
WV_UA = {'User-Agent': 'KoreanWoodblockOCR/0.1 (https://kangeunkim9.github.io; academic research) python-requests'}
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rapidfuzz', 'onnxruntime', 'pymupdf'], check=False)
WV_VD = [os.path.join(WV_ROOT, d) for d in os.listdir(WV_ROOT) if _n(d).startswith('8_')][0]
WV_CP = WV_ROOT + '/4_말뭉치_비공개/'
KPG = json.load(gzip.open(WV_CP + 'kohico_pages.json.gz', 'rt', encoding='utf-8'))
def _txt(v): return v if isinstance(v, str) else '\n'.join(_txt(x) for x in (v.values() if isinstance(v, dict) else v))

# ---- 1) 원문 ----
#   번호: (폴더 이름(없으면 새로 만듦), [(공용 파일, 쓸 쪽 처음, 끝)], 정답을 KOHICO에서 만들 때의 이름들)
CAND = {24: ('24. 소대성전(완판43장본)_방각본_출처미상', [('CNTS-00047982694 소대셩젼.pdf', 1, 90), ('CNTS-00047982693 쇼대성젼.pdf', 1, 92)], None),   # 뒤쪽은 함께 묶인 용문전이라 앞쪽만
        4: ('4. 화용도_방각본_고소설판각본전집', [('CNTS-00047986785 화용도.pdf', 1, 999), ('CNTS-00047986784 화룡도.pdf', 1, 999)], None),
        204: ('204. 조웅전(완판 상·2권)_방각본_국립중앙도서관', [('CNTS-00047993840 됴웅젼.pdf', 3, 134)], ['조웅전_상_완판33장본', '조웅전_2_완판33장본'])}   # 3권은 KOHICO 전사(38장본)와 판이 달라 뺀다
import fitz
def wv_pdf(name, a, b):
    dst = '/content/wv_' + re.sub(r'\W', '_', name) + '.pdf'
    if not os.path.exists(dst):
        r = requests.get('https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(name.replace(' ', '_')), headers=WV_UA, timeout=600); r.raise_for_status()
        assert r.content[:4] == b'%PDF', name + ' PDF가 아님'
        s = fitz.open(stream=r.content, filetype='pdf'); d = fitz.open(); d.insert_pdf(s, from_page=a - 1, to_page=min(b, len(s)) - 1); d.save(dst); print('받음', name, len(s), '쪽 가운데', len(d), '쪽', flush=True)
    return dst
def wv_find(n):
    c = [d for d in glob.glob(WV_VD + '/*/*') if os.path.isdir(d) and re.match(rf'{n}\.\s', _n(os.path.basename(d)))]; return c[0] if c else None

_s = requests.get(WV_RAW + 'training/eval_set.py', timeout=60).text; _s = _s[:_s.index('if True:   # 셀에서 exec로')]
X = {'__name__': 'wv', 'EV_A': WV_TAG, 'EV_B': WV_TAG, 'EV_LM': False, 'EV_PAGES': 6}; exec(_s, X); _pages = X['EA']['pages']
OKW = []
for n, (fold, cs, kk) in CAND.items():
    w = wv_find(n)
    if w is None:
        w = f'{WV_VD}/완성본/{fold}'
        if not kk: print(f'[{n}] 정답 폴더를 못 찾음, 건너뜀'); continue
        os.makedirs(w + '/원문', exist_ok=True)
    if kk and not [f for f in os.listdir(w) if f.endswith('.txt') and '출처' not in _n(f)]:
        assert all(k in KPG for k in kk), 'KOHICO 이름이 다름'
        open(f'{w}/{re.sub(r"[(].*", "", fold.split(". ")[1])}.txt', 'w', encoding='utf-8').write('\n'.join(_txt(KPG[k]) for k in kk))
    best = None
    for name, a, b in cs:
        try: p = wv_pdf(name, a, b)
        except Exception as e: print('  원문 받기 실패', name, repr(e)[:150]); continue
        X['EA']['pages'] = lambda _w, p=p: _pages(p)
        try: r = X['eval_work'](n, '완판')
        except Exception as e: print('  채점 실패', name, repr(e)[:150]); continue
        if not r or not r['읽은 면']: continue
        bad = len(r['뺀 면']); print(f'  {name}: 오류율 {r[WV_TAG]}%, 읽은 면 {r["읽은 면"]}, 정답에 없는 면 {bad}', flush=True)
        key = (bad / r['읽은 면'], r[WV_TAG])
        if best is None or key < best[0]: best = (key, name, p)
    if best and best[0][0] <= 0.35 and 0 < best[0][1] <= 15:
        os.makedirs(w + '/원문', exist_ok=True); dst = f'{w}/원문/{best[1]}'
        if not os.path.exists(dst): shutil.copy(best[2], dst)
        old = [f for f in glob.glob(w + '/**/*', recursive=True) if re.search(r'\.(pdf|jpe?g|png|tiff?)$', f, re.I) and _n(os.path.basename(f)) != _n(best[1]) and not re.search(r'/_', _n(f)[len(_n(w)):])]
        if old: print(f'  [주의] 폴더에 다른 원문 {len(old)}개가 이미 있음: {[_n(os.path.basename(f)) for f in old[:3]]}. 채점할 때는 새 원문만 쓴다')
        open(w + '/출처_원문.txt', 'w', encoding='utf-8').write('원문: 국립중앙도서관, 위키미디어 공용(퍼블릭 도메인) File:' + best[1] + ('\n정답: 국어 역사 자료 말뭉치 2023 ' + ', '.join(kk) if kk else ''))
        OKW.append((n, dst)); print(f'[{n}] 넣음: {best[1]}', flush=True)
    else: print(f'[{n}] 정답과 맞는 원문이 없어 넣지 않음', best and best[:2], flush=True)
X['EA']['pages'] = _pages

# ---- 3) 학습 자료와 겹치는지 ----
tk = X['toks']; g8 = lambda t: {''.join(t[i:i + 6]) for i in range(len(t) - 5)}
VALW = {n: g8(tk(X['EA']['read_gt'](X['gt_files'](X['find_work'](n))))) for n in [15, 35, 36, 25, 12] + [n for n, _ in OKW]}
az = [p for p in (WV_ROOT + '/3_AI허브_원본/aihub/aihub_mokpan_lines_v9.zip', WV_ROOT + '/3_AI허브_원본/aihub/aihub_mokpan_lines.zip') if os.path.exists(p)]
AB = collections.defaultdict(list)
if az:
    with zipfile.ZipFile(az[0]) as z:
        for l in z.read([x for x in z.namelist() if x.endswith('lines.jsonl')][0]).decode().splitlines():
            if l.strip():
                r = json.loads(l)
                if re.search('심청|춘향|전$|젼', _n(r['book'])): AB[_n(r['book'])].append(r['text'])
print('\n[학습 자료와 겹침] 시험용 작품 글(6글자 연쇄)이 학습 자료에 나오는 비율. 같은 판이면 70% 안팎이나 그 이상, 다른 판이면 훨씬 낮다')
for b, ls in AB.items():
    S = set().union(*[g8(tk(t)) for t in ls]) if ls else set()
    hit = {n: round(100 * len(v & S) / max(1, len(v))) for n, v in VALW.items()}; print(' ', b, len(ls), '행', {k: f'{v}%' for k, v in hit.items() if v >= 3}, flush=True)
ID = {n: re.search(r'CNTS-(\d+)', p).group(1) for n, p in OKW}; inb = collections.Counter()
for f in glob.glob(WV_ROOT + '/7_*/**/*.json', recursive=True):
    t = open(f, encoding='utf-8', errors='ignore').read()
    s = _n(' '.join(re.findall(r'"(?:src|commons)"\s*:\s*"([^"]*)"', t)))
    for n, k in ID.items():
        if k in s: inb[n] += 1
print('  고쳐 보낸 면 가운데 새 시험 작품의 면:', dict(inb) or '없음', '(있으면 다음 학습부터 inbox_filter.py로 뺀다. 이미 학습했을 수 있음)')

# ---- 4) 새 시험 작품을 뺀 채점용 언어 모델 ----
WV_LM = WV_CP + 'lm7_eval_wan.gz'
if not os.path.exists(WV_LM):
    a = requests.get(WV_RAW + 'training/build_lm_all.py', timeout=60).text
    k = "M = final(prune(merge(["; assert a.count(k) == 1
    a = a.replace(k, '''KL = [u for kk in KPG_ for u in _T(KPG_[kk]).split('\\n') if re.search('완판|화용도', kk)]
def _sub(M_, c):   # 방각본 전사에 들어 있던 새 시험 작품의 횟수를 뺀다
    C, H = M_
    for k_, v in c[0].items():
        if k_ in C:
            C[k_] -= v
            if C[k_] <= 0: del C[k_]
    for k_, (t, _) in c[1].items():
        if k_ in H: H[k_] = (max(1, H[k_][0] - t), H[k_][1])
    return C, H
KL = [''.join(HG.findall(fix(u))) for u in KL]; print('뺄 글', len(KL), '행', flush=True); BC, BH = _sub((BC, BH), count(KL, VV))
''' + k)
    a = re.sub(r"OUT = CP \+ .*?; open", f"OUT = {WV_LM!r}; open", a); assert WV_LM in a
    a = "import json, gzip\nKPG_ = json.load(gzip.open(%r, 'rt', encoding='utf-8'))\n_T = lambda v: v if isinstance(v, str) else '\\n'.join(_T(x) for x in (v.values() if isinstance(v, dict) else v))\n" % (WV_CP + 'kohico_pages.json.gz') + a
    open('/content/wv_lm.py', 'w', encoding='utf-8').write(a)
    r = subprocess.run([sys.executable, '/content/wv_lm.py'], capture_output=True, text=True); print(r.stdout[-900:]); 
    if r.returncode: print('언어 모델 만들기 실패:', r.stderr[-1200:])
print('채점용 언어 모델', os.path.exists(WV_LM), flush=True)

# ---- 5) 재기 ----
import torch, gc
del X; gc.collect(); torch.cuda.empty_cache()
_f = requests.get(WV_RAW + 'training/eval_set.py', timeout=60).text
k = "    P = EA['pages'](work)\n"; assert _f.count(k) == 1
_f = _f.replace(k, "    P = EA['pages'](WV_SRC.get(n, work))\n")   # 새로 넣은 작품은 고른 원문만 읽는다
Y = {'__name__': 'wv2', 'WV_SRC': dict(OKW), 'EV_A': WV_TAG, 'EV_B': WV_TAG, 'EV_PAGES': 12, 'EV_TAG': '_완판늘림', 'EV_LMFILE': WV_LM if os.path.exists(WV_LM) else WV_CP + 'lm7_all_1223_m8.gz',
     'EV_WORKS': {'경판': [5, 6, 7, 9, 11, 13, 32, 39, 44, 30, 33, 37, 40, 18, 8], '완판': [15, 35, 36, 25, 12] + [n for n, _ in OKW], '필사본': [149, 150, 96, 23, 135, 20, 27, 28]}}
exec(_f, Y)
rs = [r for r in Y['R'] if r['묶음'] == '완판' and r['번호'] != 15]
for q in (WV_TAG, WV_TAG + '+LM'): print(f'완판본에서 심청전(15번)을 빼면 {q}:', round(sum(r[q] * r['정답 글자'] for r in rs) / max(1, sum(r['정답 글자'] for r in rs)), 2), '%')
print('끝')

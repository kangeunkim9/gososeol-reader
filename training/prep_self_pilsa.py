# 전사가 없는 민간 필사본을 두 모델로 읽어, 믿을 만한 행을 고를 재료를 만든다(자기 학습 1단계, Colab GPU). 학습은 하지 않는다.
# 쓰는 법(셀): exec(requests.get(RAW + 'training/prep_self_pilsa.py').text)
#   SP_TAGS=('p15', 'p11')  두 모델. 뒤의 것은 위키문헌 필사본을 배우지 않은 예전 모델이라 틀리는 자리가 다르다
#   SP_ROWS=400  책마다 모을 행 수(면을 책 전체에서 고르게 뽑아 이만큼 차면 멈춤),  SP_ONLY=['김윤전']처럼 책을 고를 수 있음
# 원문: 위키미디어 공용에 퍼블릭 도메인으로 올라온 필사본(국립중앙도서관·국립한글박물관). 시험용 작품과 같은 작품은 넣지 않았다(아래 BAN).
# 하는 일
#   1) 책마다 원문을 받아 판독기와 같은 방식으로 행을 자르고, 두 모델로 읽는다(보정 없음 g, 사이트 보정 b, 가장 자신 없는 글자의 확률 c).
#   2) 시험용 필사본 3종(201~203)도 똑같이 읽어 정답과 맞춰 둔다. 어떤 기준으로 고르면 얼마나 정확한지 재는 데만 쓰고 학습에는 넣지 않는다.
# 결과: '2_학습용_행자료/self_pilsa_parts/<책>.zip'(행 그림 + lines.jsonl), '기록/자기학습_행.jsonl.gz'(글만), 끊기면 다시 돌려 이어 한다.
import os, re, io, sys, json, glob, gzip, math, time, shutil, zipfile, subprocess, unicodedata, collections, requests
import numpy as np
from PIL import Image
RAWG = globals().get('SP_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/'); ROOT = globals().get('SP_ROOT', '/content/drive/MyDrive/고소설_판독기')
TAGS = globals().get('SP_TAGS', ('p15', 'p11')); NROW = globals().get('SP_ROWS', 400); ONLY = globals().get('SP_ONLY'); WORK = globals().get('SP_WORK', '/content/self_src')
nfc = lambda s: unicodedata.normalize('NFC', s)
BAN = ('인향', '이춘풍', '니츈풍', '안락국', '정수경', '졍두경', '심청', '심쳥', '구운몽')
BOOKS = {k: [f'CNTS-{c} {f}.pdf' for f in fs] for k, c, fs in [
    ('김윤전', '00047778891', [f'{i} 金允傳' for i in range(1, 7)]), ('금산사창업연록', '00047778926', ['금산사창업연녹']), ('화진전', '00047778928', ['2 화진젼']),
    ('명월부인전', '00047778943', ['명월부인젼']), ('윤지경전', '00047778951', ['윤지경젼']), ('최호양문록', '00047969821', ['최호양문녹']), ('위씨전행록', '00047969826', ['위씨젼행녹']),
    ('정을선전', '00047969829', ['정울선전']), ('박한림전', '00047969833', ['박할님젼']), ('장화홍련전', '00047969838', ['장화홍련전']), ('쌍열옥소삼몽전', '00047969839', ['쌍열옥소삼몽젼']),
    ('제호연록', '00047969849', ['뎨호연녹']), ('삼관기', '00047980075', ['1 삼관긔']), ('김희경전', '00047982725', ['김희경전']), ('정비전', '00047982765', ['졍비전']), ('권용성전', '00047982781', ['권용셩젼']),
    ('창선감의록', '00047982785', [f'{i} 창션감의록' for i in (1, 2, 3)]), ('장국진전', '00047982787', ['1 장국진젼']), ('김취경전', '00047982792', ['1 김취경젼', '2 김취경젼']), ('소부인전', '00047982794', ['소부인젼']),
    ('옥련전', '00047982807', ['옥련젼']), ('남윤전', '00047982808', ['남뉸젼']), ('이화전', '00047982809', ['니화젼']), ('배시황전', '00047982812', ['배시황전']), ('구래공정충직절기', '00047982822', ['구래공졍튱직졀긔']),
    ('호씨행록전', '00047982828', ['호씨행녹전']), ('정씨복선록', '00047982831', ['1 졍씨복션록', '2 졍씨복션록']), ('현봉쌍의록', '00047982834', ['현봉쌍의록']), ('이진사전', '00047982836', ['이진사젼']),
    ('김상서전', '00047986777', [f'{i} 김상셔젼' for i in (1, 2, 3)]), ('유효공선행록', '00047988003', [f'{i} 뉴효공션행녹' for i in range(2, 7)]), ('김진옥전', '00047993293', ['김진옥젼']), ('강숙경전', '00047993295', ['강숙경전']),
    ('옥단춘전', '00047993297', ['옥단춘전']), ('강릉추월전', '00047996142', ['강능추월젼']), ('이씨효문록', '00068696070', [f'{i} 니씨효문녹' for i in range(2, 6)]), ('김홍전', '00082399744', ['1 김홍젼', '2 김홍젼']),
    ('왕씨정의록', '00089712060', ['왕씨정의록']), ('정진사전', '00089712074', ['뎡진사젼']), ('주주봉전', '00089712169', ['주쥬봉젼']), ('장백전', '00089712170', ['장백젼']), ('정비전2', '00089712181', ['뎡비젼'])]}
BOOKS = {f'{k}_국중': v for k, v in BOOKS.items()}
BOOKS |= {f'{k}_한박': [f + '.djvu'] for k, f in [('강씨접동전', '강씨졉동젼 한구9130'), ('남윤전', '남윤전 (국립한글박물관)'), ('배비장전', '배비장전 (국립한글박물관)'), ('양풍운전', '양풍운전 한구009664'), ('옥난전', '옥난전 한구000156'),
    ('옥하담', '옥하담 한구000158'), ('월하선전', '월하션젼, 한구000088'), ('이대봉전', '이대봉전 한구9288'), ('장익성전', '장익성전 권1 한구002706'), ('장풍운전', '장풍운전 한구000022'), ('장화홍련전', '장화홍련전 한구000075'),
    ('조생원전', '조생원전 한구001400'), ('진대방전', '진대방전 (1910년 필사본)'), ('호씨전', '호씨전 (국립한글박물관)'), ('황월선전', '황월선전 한구000152'), ('김낭자전', '김낭자전 외'), ('김부인열행록', '김부인열행록')]}
BOOKS |= {f'{k}_국중색인': [k + '.djvu'] for k in ('금우젼', '태아션젹강녹', '쇼약난회문금녹', '소야란직금도', '쵸한젼')}
assert not [k for k, v in BOOKS.items() if any(b in nfc(k + ''.join(v)) for b in BAN)], '시험용 작품이 섞임'

# ---------------- 1) 모델과 도구 ----------------
if 'SP_READERS' in globals(): B, RD, G0 = SP_READERS   # 내 컴퓨터 시험용
else:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rapidfuzz', 'onnxruntime', 'pymupdf'], check=False)
    if not shutil.which('ddjvu'): subprocess.run('apt-get -qq update && apt-get -qq install -y djvulibre-bin > /dev/null', shell=True, check=True)
    _s = requests.get(RAWG + 'training/eval_book.py', timeout=60).text; _s = _s[:_s.index('# ---- 완성본 한꺼번에 ----')]
    def _load(tag):
        E = {'__name__': 'sp_' + tag}; exec(_s.replace("'/1_모델/svtrv2_model_p1.pt'", f"'/1_모델/svtrv2_model_{tag}.pt'"), E); return E
    ES = {t: _load(t) for t in TAGS}; torch = ES[TAGS[0]]['torch']; B, G0 = ES[TAGS[0]]['B'], ES[TAGS[0]]['G']
    def _lp(E):
        def f(im):
            with torch.no_grad(): p = E['svm'](torch.from_numpy(E['prep_s'](im))[None].to(E['DEV'])).float()[0]
            return torch.log(p.clamp_min(1e-9)).cpu().numpy()
        return f
    RD = {t: _lp(E) for t, E in ES.items()}
from rapidfuzz.distance import Levenshtein as Lv
HG = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]'); tk = lambda s: HG.findall(nfc(s))
import multiprocessing as mp
def _beam(lp): return G0['beam'](lp, 0.2, 0.6)   # 사이트 보정 세기
POOL = mp.get_context('fork').Pool(max(1, mp.cpu_count()))

def read_rows(crops):
    """행 그림들 → 두 모델의 판독. 보정 없는 두 판독이 40% 넘게 다르면 고를 일이 없으므로 보정은 하지 않는다"""
    rows, jobs = [], []
    for cr in crops:
        r = {'im': cr}
        for i, t in enumerate(TAGS):
            lp = RD[t](cr); a = lp.argmax(-1); m = np.exp(lp.max(-1)); r[f'g{i}'] = G0['greedy'](lp); r[f'c{i}'] = round(float(m[a > 0].min()), 3) if (a > 0).any() else 0.0; r[f'_l{i}'] = lp
        x, y = tk(r['g0']), tk(r['g1'])
        if len(x) < 5: continue
        if Lv.distance(x, y) <= 0.4 * len(x): jobs += [(r, i) for i in (0, 1)]
        rows.append(r)
    for (r, i), b in zip(jobs, POOL.map(_beam, [r[f'_l{i}'] for r, i in jobs], chunksize=4)): r[f'b{i}'] = b
    for r in rows: r.pop('_l0'); r.pop('_l1')
    return rows

# ---------------- 2) 원문 ----------------
UA = {'User-Agent': 'KoreanWoodblockOCR/0.1 (https://kangeunkim9.github.io; academic research) python-requests'}; SRC = {}
def fetch(f):
    os.makedirs(WORK, exist_ok=True); dst = f'{WORK}/{re.sub(chr(92) + "W+", "_", f[:-5] if f.endswith(".djvu") else f[:-4])}{os.path.splitext(f)[1]}'
    for k in range(6):
        try:
            j = requests.get('https://commons.wikimedia.org/w/api.php', params={'action': 'query', 'titles': 'File:' + f, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata', 'format': 'json'}, headers=UA, timeout=90).json()
            i = list(j['query']['pages'].values())[0]['imageinfo'][0]; lic = i['extmetadata'].get('LicenseShortName', {}).get('value', ''); SRC[f] = lic
            if lic != 'Public domain': raise ValueError(f'이용 조건이 퍼블릭 도메인이 아님: {lic}')
            if not (os.path.exists(dst) and os.path.getsize(dst) == i['size']):
                r = requests.get(i['url'].split('?')[0], headers=UA, timeout=900); assert r.status_code == 200 and len(r.content) == i['size'], f'받기 {r.status_code}'; open(dst, 'wb').write(r.content)
            return dst, i['pagecount']
        except ValueError: raise
        except Exception as ex: err = ex; time.sleep(15 * (k + 1))
    raise RuntimeError(f'원문을 못 받음 {f}: {err}')

def page(p, i):
    if p.endswith('.pdf'):
        with B['fitz'].open(p) as d: im = B['page_gray'](d, i)
    else:
        o = f'{WORK}/_p.pgm'; subprocess.run(['ddjvu', '-format=pgm', f'-page={i + 1}', p, o], check=True, stderr=subprocess.DEVNULL); im = Image.open(o).convert('L'); im.load()
    if max(im.size) > 4200:
        k = 4200 / max(im.size); inf = {a: round(b * k) for a, b in im.info.items() if a == 'split_x'}; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); im.info.update(inf)
    return im

def spread(n):
    """0~n-1을 책 전체에 고르게 퍼지는 차례로(어디서 멈춰도 고르게 뽑힘)"""
    return sorted(range(n), key=lambda i: (i * 0.6180339887498949) % 1)

# ---------------- 3) 책마다 ----------------
LD = [os.path.join(ROOT, d) for d in os.listdir(ROOT) if nfc(d).startswith('2_')][0]; PARTS = LD + '/self_pilsa_parts'; os.makedirs(PARTS, exist_ok=True)
KEYS = ('g0', 'b0', 'c0', 'g1', 'b1', 'c1')
def save(name, rows):
    tmp = f'{WORK}/_{name}.zip'; os.makedirs(WORK, exist_ok=True); M = []
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as z:
        for i, r in enumerate(rows):
            q = io.BytesIO(); r['im'].convert('L').save(q, 'JPEG', quality=90); fn = f'lines/{name}_{i:05d}.jpg'; z.writestr(fn, q.getvalue())
            M.append({'img': fn, 'book': name, 'page': r['page'], **{k: r[k] for k in KEYS if k in r}, **{k: r[k] for k in ('gt', 'gt2') if k in r}})
        z.writestr('lines.jsonl', '\n'.join(json.dumps(m, ensure_ascii=False) for m in M))
    shutil.copyfile(tmp, f'{PARTS}/{name}.zip'); os.remove(tmp)

def book(name, fs):
    t0 = time.time(); P = []
    for f in fs: p, n = fetch(f); P += [(p, i, f) for i in range(2, n - 2)]   # 표지와 끝 면은 뺀다
    rows, np_ = [], 0
    for j in spread(len(P)):
        if len(rows) >= NROW: break
        p, i, f = P[j]
        try: faces = B['pilsa_faces'](page(p, i))
        except Exception as ex: print('  못 읽은 면', f, i + 1, ex, flush=True); continue
        np_ += 1
        for _, side, crops in faces:
            for r in read_rows(crops): r['page'] = f'{f}#{i + 1}{side or ""}'; rows.append(r)
    save(name, rows)
    for p in {x[0] for x in P}: os.remove(p)
    same = sum('b0' in r and tk(r['b0']) == tk(r['b1']) for r in rows)
    print(f'[{name}] {np_}면 {len(rows)}행, 두 모델이 똑같이 읽은 행 {same} ({100 * same / max(1, len(rows)):.0f}%)  {time.time() - t0:.0f}초', flush=True)

def calib(name, work, last=None):
    """시험용 작품: 같은 방법으로 읽고 행마다 정답 조각(gt, 둘째 전사는 gt2)을 붙인다. 기준의 정확도를 재는 데만 쓴다"""
    t0 = time.time(); s = requests.get(RAWG + 'training/eval_set.py', timeout=60).text; X = dict(os=os, json=json, nfc=nfc, Lv=Lv, toks=tk); exec(s[s.index('def adjust'):s.index('def agree')], X)
    gf = [f for f in os.listdir(work) if f.endswith('.txt') and not f.startswith('_') and nfc(f) != '출처.txt'][0]
    J, g = X['adjust'](work, open(f'{work}/{gf}', encoding='utf-8-sig').read()); GT = {'gt': tk(g)}
    if J['_둘째']: GT['gt2'] = J['_둘째']
    F = sorted(f for d, _, fn in os.walk(work) for f in (os.path.join(d, x) for x in fn) if f.lower().endswith('.jpg'))[1:-1]; cut = J.get('뺄 면 부터', 10**9)
    F = [f for f in F if int(re.findall(r'\d+', os.path.basename(f))[-1]) < cut]; rows = []
    s = requests.get(RAWG + 'training/prep_book_lines.py', timeout=60).text; Y = dict(np=np, Lv=Lv); exec(s[s.index('def locate'):s.index('def book_lines')], Y)
    for j in spread(len(F)):
        if len(rows) >= NROW: break
        for _, side, crops in B['pilsa_faces'](Image.open(F[j]).convert('L')):
            rs = read_rows(crops); O, c = [], [0]
            for r in rs: O += tk(r['g0']); c.append(len(O))
            if len(O) < 20: continue
            ok = True
            for key, T in GT.items():
                voc = {}; Gi = np.array([voc.setdefault(x, len(voc)) for x in T], np.int64); a, b, d = Y['locate'](np.array([voc.get(x, -1) for x in O], np.int64), Gi)
                if d / len(O) > 0.4: ok = False; break
                W = T[a:b]; pos = [0] * (len(O) + 1)
                for op in Lv.opcodes(O, W):
                    for k in range(op.src_start, op.src_end + 1): pos[k] = op.dest_start + min(k - op.src_start, op.dest_end - op.dest_start)
                for k, r in enumerate(rs): r[key] = ''.join(W[pos[c[k]]:pos[c[k + 1]]])
            if ok:
                for r in rs: r['page'] = os.path.basename(F[j]) + '#' + (side or ''); rows.append(r)
    save(name, rows); print(f'[{name}] 정확도 재기용 {len(rows)}행  {time.time() - t0:.0f}초', flush=True)

VD = [os.path.join(ROOT, d) for d in os.listdir(ROOT) if nfc(d).startswith('8_')]
for no in (201, 202, 203):
    w = [x for x in glob.glob(VD[0] + '/*/*') if nfc(os.path.basename(x)).startswith(f'{no}. ')] if VD else []; nm = f'_시험용_{no}'
    if w and not os.path.exists(f'{PARTS}/{nm}.zip'): calib(nm, w[0])
for name, fs in BOOKS.items():
    if ONLY and not any(o in name for o in ONLY): continue
    if os.path.exists(f'{PARTS}/{name}.zip'): print('이미 있음', name, flush=True); continue
    try: book(name, fs)
    except Exception as ex: print(f'[{name}] 실패: {ex}', flush=True)
POOL.close(); os.makedirs(ROOT + '/기록', exist_ok=True); n = 0
with gzip.open(ROOT + '/기록/자기학습_행.jsonl.gz', 'wt', encoding='utf-8') as o:
    for p in sorted(glob.glob(PARTS + '/*.zip')):
        with zipfile.ZipFile(p) as z: L = z.read('lines.jsonl').decode().splitlines()
        n += len(L); o.writelines(l + '\n' for l in L if l.strip())
json.dump(SRC, open(ROOT + '/기록/자기학습_원문_이용조건.json', 'w'), ensure_ascii=False, indent=1)
print(f'저장 기록/자기학습_행.jsonl.gz {n}행', flush=True)

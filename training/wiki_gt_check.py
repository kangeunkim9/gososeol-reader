# 학습에 쓴 위키문헌 필사본 행(wiki_pilsa_lines.zip) 가운데 전사가 나쁜 것을 찾는다(Colab, GPU). 학습 자료는 고치지 않고 목록만 만든다.
# 쓰는 법(셀): exec(requests.get(RAW + 'training/wiki_gt_check.py').text)     WG_TAG='p15'(읽을 모델)
# 까닭: 위키문헌 전사 일부는 사람이 다듬지 않은 기계 판독문이다(인향전 36번 사진부터. 2026-12-24에 원문과 대조해 확인).
# 방법: 행마다 정답 글과 판독 글(보정 없음)이 고소설 글로서 얼마나 자연스러운지 사이트 언어 모델로 글자당 로그 확률을 재고, 판독에서 정답을 뺀다(d).
#   정답이 더 자연스러우면 0보다 작고, 정답이 깨져 있으면 커진다. 12면씩 뽑아 보니 인향전의 나쁜 8면은 모두 0.9 이상, 멀쩡한 면은 모두 0.7 아래였다.
#   이어진 WG_WIN(10)행을 묶어 d가 WG_CUT(0.8) 이상이면 그 행들을 모두, 한 행만 d가 WG_LINE(2.0) 이상이고 판독과 15% 넘게 다르면 그 행만 의심으로 친다.
#   읽는 모델이 이 행들로 학습한 것이면 정답을 외워 d가 작아지므로, 실제보다 적게 잡힐 수 있다.
# 결과: '기록/위키_학습자료_점검.json'(작품별 셈, 의심 행 그림 이름), '…_모든행.jsonl.gz'(행마다 정답·판독·점수), '기록/위키_학습자료_점검_의심.png'·'_정상.png'(무작위 행 그림. 글은 json의 '보기')
import os, re, io, json, gzip, math, zipfile, random, unicodedata, collections, requests
import numpy as np
from PIL import Image
RAWG = globals().get('WG_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/')
ROOT = globals().get('WG_ROOT', '/content/drive/MyDrive/고소설_판독기'); TAG = globals().get('WG_TAG', 'p15')
WIN = globals().get('WG_WIN', 10); CUT = globals().get('WG_CUT', 0.8); LINE = globals().get('WG_LINE', 2.0)
nfc = lambda s: unicodedata.normalize('NFC', s); nfd = lambda s: unicodedata.normalize('NFD', s)
HG = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]'); tk = lambda s: HG.findall(nfc(nfd(s).replace('ᅌ', 'ᄋ')))   # 옛이응 ㆁ은 학습 때처럼 ㅇ으로 맞춘다(산곤륜전·임진록·곽해룡전이 ㆁ로 적은 곳이 많아 멀쩡한 전사가 의심으로 잡혔음)

if 'WG_READ' in globals(): read = WG_READ   # 시험용: 행 그림 → 판독 글
else:
    s = requests.get(RAWG + 'training/eval_book.py', timeout=60).text; s = s[:s.index('# ---- 완성본 한꺼번에 ----')]
    E = {'__name__': 'wg'}; exec(s.replace("'/1_모델/svtrv2_model_p1.pt'", f"'/1_모델/svtrv2_model_{TAG}.pt'"), E); torch = E['torch']
    def read(im):
        with torch.no_grad(): p = E['svm'](torch.from_numpy(E['prep_s'](im))[None].to(E['DEV'])).float()[0]
        return E['greedy'](torch.log(p.clamp_min(1e-9)).cpu().numpy())

J = json.loads(gzip.decompress(requests.get(RAWG + 'web/lm7.gz.wasm', timeout=300).content)); N, V, C = J['N'], J['V'], J['ctx']; MEMO = {}
def lmp(h, c):
    v = MEMO.get((h, c))
    if v is None:
        e = C.get(h)
        if h == '': v = (e[2].get(c, 0) + e[1] / V) / (e[0] + e[1])
        else:
            lo = lmp(h[1:], c); v = (e[2].get(c, 0) + e[1] * lo) / (e[0] + e[1]) if e else lo
        MEMO[(h, c)] = v
    return v
def score(t):
    """(로그 확률 합, 글자 수)"""
    a, h = 0.0, '^' * (N - 1)
    for c in nfd(''.join(t)): a += math.log(lmp(h, c)); h = (h + c)[-(N - 1):]
    return a, len(t)
def diff(rows):
    g, n, o, m = (sum(r[k] for r in rows) for k in ('g', 'n', 'o', 'm')); return o / max(1, m) - g / max(1, n)

from rapidfuzz.distance import Levenshtein as Lv
ZP = globals().get('WG_ZIP') or [f'{ROOT}/{d}/wiki_pilsa_lines.zip' for d in os.listdir(ROOT) if nfc(d).startswith('2_')][0]
Z = zipfile.ZipFile(ZP); BK = collections.OrderedDict()
for l in Z.read('lines.jsonl').decode().splitlines():
    if l.strip(): r = json.loads(l); BK.setdefault(r['book'], []).append(r)
img = lambda r: Image.open(io.BytesIO(Z.read(r['img']))).convert('L')
SUM, bad, good = {}, [], []
print('d = 판독이 정답보다 자연스러운 정도. 0.8 이상이면 정답이 의심스러움', flush=True)
for b, R in BK.items():
    for r in R:
        r['판독'] = read(img(r)); g, o = tk(r['text']), tk(r['판독'])
        r['g'], r['n'] = score(g); r['o'], r['m'] = score(o); r['e'] = Lv.distance(o, g) / max(1, len(g))
        r['d'] = diff([r]) if o else 0.0; r['의심'] = ''
    for i in range(0, len(R), WIN):
        w = R[i:i + WIN] if len(R) - i >= WIN // 2 else R[-WIN:]   # 끝의 짧은 토막은 앞 행과 함께 본다
        if diff(w) >= CUT:
            for r in w: r['의심'] = '묶음'
    for r in R:
        if not r['의심'] and r['d'] >= LINE and r['e'] > 0.15: r['의심'] = '행'
    q = collections.Counter(r['의심'] for r in R); bad += [r for r in R if r['의심']]; good += [r for r in R if not r['의심']]
    SUM[b] = {'행': len(R), '묶음으로 의심': q['묶음'], '한 행만 의심': q['행'], 'd': round(diff(R), 2), '판독과 다른 비율': round(100 * sum(r['e'] * r['n'] for r in R) / sum(r['n'] for r in R), 1)}
    print(f'{b}: {SUM[b]}', flush=True)
random.seed(1); SH = {}
for name, L in (('의심', bad), ('정상', good)):
    S = random.sample(L, min(30, len(L))); SH[name] = [{k: r[k] for k in ('book', 'img', 'text', '판독', 'd', 'e', '의심')} for r in S]
    if not S: continue
    ims = [(lambda im: im.resize((max(1, round(im.width * 1100 / im.height)), 1100)))(img(r)) for r in S]; half = (len(ims) + 1) // 2; rows = [ims[:half], ims[half:]]
    M = Image.new('L', (max(sum(i.width + 24 for i in q) for q in rows), 2240), 255)
    for k, q in enumerate(rows):
        x = 0
        for i in q: M.paste(i, (x, k * 1130)); x += i.width + 24
    os.makedirs(ROOT + '/기록', exist_ok=True); M.save(f'{ROOT}/기록/위키_학습자료_점검_{name}.png')
with gzip.open(f'{ROOT}/기록/위키_학습자료_점검_모든행.jsonl.gz', 'wt', encoding='utf-8') as f:   # 기준을 바꿔 볼 때 다시 읽지 않아도 되게 모든 행을 남긴다
    for r in (r for R in BK.values() for r in R): f.write(json.dumps({k: r[k] for k in ('book', 'img', 'text', '판독', 'd', 'e', '의심')}, ensure_ascii=False) + '\n')
json.dump({'모델': TAG, '기준': {'묶음 행 수': WIN, '묶음 d': CUT, '한 행 d': LINE}, '작품': SUM, '의심 행': [r['img'] for r in bad], '보기': SH},
          open(f'{ROOT}/기록/위키_학습자료_점검.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f'\n의심 {len(bad)}행 / 전체 {len(bad) + len(good)}행 ({100 * len(bad) / max(1, len(bad) + len(good)):.1f}%)\n저장 기록/위키_학습자료_점검.json', flush=True)

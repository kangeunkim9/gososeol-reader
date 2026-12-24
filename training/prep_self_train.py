# 전사가 없는 민간 필사본을 두 모델로 읽은 행(prep_self_pilsa.py 결과)에서 믿을 만한 행만 골라 학습 묶음을 만든다(자기 학습 2단계, GPU 필요 없음).
# 쓰는 법(셀): exec(requests.get(RAW + 'training/prep_self_train.py').text)
#   고르는 기준: 두 모델의 보정 판독이 글자까지 똑같고, 가장 자신 없는 글자의 확률이 둘 다 ST_CONF(0.5)를 넘고, 네 글자 이상.
#   보정이 반복 부호(〃)를 지운 행은 뺀다(보정이 드문 부호를 지우는 일이 있음, 2026-12-24). 글씨가 쉬운 책에 쏠리지 않게 책마다 ST_CAP(150)행까지.
#   '_시험용_*'(201~203)은 넣지 않는다.
# 결과: '2_학습용_행자료/self_pilsa_lines.zip'. 학습 셀에서 SV_BL_EXTRA에 더한다(같은 묶음을 두 번 적으면 두 번씩 배운다).
import os, json, glob, random, zipfile, shutil, unicodedata
ROOT = globals().get('ST_ROOT', '/content/drive/MyDrive/고소설_판독기'); CONF, CAP = globals().get('ST_CONF', 0.5), globals().get('ST_CAP', 150)
nfc = lambda s: unicodedata.normalize('NFC', s); nfd = lambda s: unicodedata.normalize('NFD', s)
import re
HG = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]')
def pick(r):
    if 'b0' not in r or 'gt' in r or r['book'].startswith('_시험용'): return False
    if nfc(r['b0']) != nfc(r['b1']) or min(r['c0'], r['c1']) <= CONF or len(HG.findall(nfc(r['b0']))) < 4: return False
    return max(r['g0'].count('〃'), r['g1'].count('〃')) == r['b0'].count('〃') and '□' not in r['b0']
def select(rows):
    by = {}
    for r in rows:
        if pick(r): by.setdefault(r['book'], []).append(r)
    rnd = random.Random(1224); return {b: sorted(rnd.sample(v, CAP) if len(v) > CAP else v, key=lambda r: r['img']) for b, v in sorted(by.items())}
if not globals().get('ST_TEST'):
    LD = [os.path.join(ROOT, d) for d in os.listdir(ROOT) if nfc(d).startswith('2_')][0]; meta = []; n0 = 0; nb = 0
    Z = sorted(p for p in glob.glob(LD + '/self_pilsa_parts/*.zip') if not nfc(os.path.basename(p)).startswith('_')); assert len(Z) >= 60, f'책 묶음이 {len(Z)}개뿐'
    with zipfile.ZipFile('/content/_self.zip', 'w', zipfile.ZIP_STORED) as o:
        for p in Z:
            with zipfile.ZipFile(p) as z:
                L = [json.loads(l) for l in z.read('lines.jsonl').decode().splitlines() if l.strip()]; n0 += len(L)
                for b, v in select(L).items():
                    nb += 1
                    for r in v: o.writestr(r['img'], z.read(r['img'])); meta.append({'img': r['img'], 'text': r['b0'], 'book': '자기학습_' + b})
        o.writestr('lines.jsonl', '\n'.join(json.dumps(m, ensure_ascii=False) for m in meta))
    assert not [m for m in meta if '시험용' in m['book']]
    shutil.copyfile('/content/_self.zip', LD + '/self_pilsa_lines.zip'); print(f'self_pilsa_lines.zip: {n0}행 가운데 {len(meta)}행, {nb}책', flush=True)

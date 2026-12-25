# 고소설 OCR에서 고쳐 보낸 면(7_보내준_면)으로 완판본 시험 작품 3종(장풍운전·장경전·삼국지 권3·4)의 정답을 만들고 완판본 10종을 재는 스크립트(Colab). 학습은 하지 않는다.
# 쓰는 법(셀): RAW='https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/'; exec(requests.get(RAW+'training/prep_wanpan_new3.py').text)
# 하는 일: 1) 작품마다 정한 12면이 다 왔는지 보고(같은 면이 여럿이면 마지막에 보낸 것), 면 사진과 정답을 8_검증용_작품/완성본/<번호. 작품>에 넣는다
#          2) 만든 정답이 학습에 쓴 글과 겹치는지(6글자 연쇄) 본다  3) eval_set.py로 완판본을 잰다
# 정답은 판독문을 고쳐 만든 것이라 처음부터 옮긴 정답보다 오류율이 조금 낮게 나올 수 있다. 결과를 알릴 때 함께 밝힌다.
import os, re, json, glob, gzip, shutil, unicodedata, collections, zipfile, requests
N3_ROOT = '/content/drive/MyDrive/고소설_판독기'; N3_RAW = globals().get('RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/')
_n = lambda s: unicodedata.normalize('NFC', s)
N3 = {205: ('장풍운전_완판_국립중앙도서관(1911 卓鐘佶家)', '00047982700', [3, 10, 17, 23, 30, 37, 44, 51, 58, 64, 71, 78]),
      206: ('장경전_완판_국립중앙도서관(1916 梁珍泰家)', '00047982697', [4, 15, 27, 38, 49, 61, 72, 86, 95, 106, 118, 129]),
      207: ('삼국지 권3·4_완판_국립중앙도서관(1917 朴星七書店)', '00047993843', [6, 21, 36, 51, 66, 81, 97, 112, 127, 142, 157, 172])}
VD = glob.glob(N3_ROOT + '/8_*')[0]; GOT = collections.defaultdict(dict)
for f in glob.glob(glob.glob(N3_ROOT + '/7_*')[0] + '/2026-12-2[5-9]/*.json'):
    d = json.load(open(f, encoding='utf-8')); c = _n(str(d.get('commons', '')) + str(d.get('src', '')))
    for n, (_, k, ps) in N3.items():
        if k in c and int(d['page']) in ps and (int(d['page']) not in GOT[n] or GOT[n][int(d['page'])][0]['receivedAt'] < d['receivedAt']): GOT[n][int(d['page'])] = (d, os.path.dirname(f))
TXT = {}
for n, (name, k, ps) in N3.items():
    miss = [p for p in ps if p not in GOT[n]]; assert not miss, f'{name}: 오지 않은 면 {miss}'
    other = [d for d in glob.glob(VD + '/*/*') if re.match(rf'{n}\.\s', _n(os.path.basename(d))) and k not in ''.join(open(x, encoding='utf-8').read() for x in glob.glob(d + '/출처*.txt'))]
    assert not other, f'{n}번을 다른 작품이 쓰고 있음: {other}'
    w = f'{VD}/완성본/{n}. {name}'; os.makedirs(w + '/원문', exist_ok=True); out = []
    for p in ps:
        d, dr = GOT[n][p]; shutil.copy(f"{dr}/{d['imageFile']}", f'{w}/원문/{p:03d}쪽.jpg')
        out.append(f"<pb n='{p}'>\n" + '\n'.join(l['text'] for l in d['lines'] if l.get('text') and not l.get('removed')))
    TXT[n] = '\n'.join(out); open(f'{w}/{name.split("_")[0]}_정답.txt', 'w', encoding='utf-8').write(TXT[n])
    open(w + '/출처_원문.txt', 'w', encoding='utf-8').write(f'원문: 국립중앙도서관, 위키미디어 공용 CNTS-{k}\n면: {ps}\n정답: 고소설 OCR(판독 모델 1.2.0) 판독문을 김강은이 원문과 대조해 고침(2026-12-25)')
    json.dump({'모든 면': True}, open(w + '/_채점_조정.json', 'w', encoding='utf-8'), ensure_ascii=False); print('넣음', name, len(ps), '면', flush=True)
for n, k in {24: '00047982693', 204: '00047993840'}.items():   # 원문 폴더에 책이 여럿이어도 지난번에 잰 책만 읽게 적어 둔다
    w = [d for d in glob.glob(VD + '/*/*') if re.match(rf'{n}\.\s', _n(os.path.basename(d)))][0]; s = [os.path.basename(f) for f in glob.glob(w + '/원문/*') if k in f]; a = w + '/_채점_조정.json'
    assert len(s) == 1, (n, s)
    if not os.path.exists(a): json.dump({'원문': s[0]}, open(a, 'w', encoding='utf-8'), ensure_ascii=False)

# ---- 학습에 쓴 글과 겹치는지 ----
HG3 = re.compile('[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]+[ᆨ-ᇿퟋ-ퟻ]*|[가-힣]'); g6 = lambda s: (lambda t: {''.join(t[i:i + 6]) for i in range(len(t) - 5)})(HG3.findall(_n(re.sub('<[^>]*>', ' ', s))))
S3 = {n: g6(t) for n, t in TXT.items()}; HIT = collections.defaultdict(dict)
def see(name, text):
    g = g6(text)
    for n, v in S3.items(): HIT[n][name] = round(100 * len(v & g) / max(1, len(v)), 1)
_t = lambda v: v if isinstance(v, str) else '\n'.join(_t(x) for x in (v.values() if isinstance(v, dict) else v))
for k, v in json.load(gzip.open(glob.glob(N3_ROOT + '/4_*/kohico_pages.json.gz')[0], 'rt', encoding='utf-8')).items(): see('KOHICO ' + _n(k), _t(v))
for z in glob.glob(N3_ROOT + '/3_AI허브_원본/aihub/aihub_mokpan_lines_v9.zip'):
    B3 = collections.defaultdict(list)
    with zipfile.ZipFile(z) as q:
        for l in q.read([x for x in q.namelist() if x.endswith('lines.jsonl')][0]).decode().splitlines():
            if l.strip(): r = json.loads(l); B3[_n(r['book'])].append(r['text'])
    for b, ls in B3.items(): see('AI허브 ' + b, '\n'.join(ls))
print('\n[겹침] 새 시험 작품의 글(6글자 연쇄)이 다른 전사문에 나오는 비율, 높은 것 셋. 같은 판이면 70% 안팎이나 그 이상')
for n, h in HIT.items(): print(' ', N3[n][0].split('_')[0], sorted(h.items(), key=lambda x: -x[1])[:3], flush=True)

EV_A = EV_B = 'p15'; EV_GROUPS = ['완판']; EV_PAGES = 12; EV_TAG = '_완판10종'
exec(requests.get(N3_RAW + 'training/eval_set.py', timeout=60).text)
assert EV_LMFILE and os.path.exists(EV_LMFILE), '채점용 언어 모델이 없음'
for q in (EV_A, EV_A + '+LM'):
    for nm, rs in (('지난번 7종', [r for r in R if r['번호'] < 205]), ('새 3종', [r for r in R if r['번호'] >= 205])): print(q, nm, round(sum(r[q] * r['정답 글자'] for r in rs) / max(1, sum(r['정답 글자'] for r in rs)), 2), '%')
print('끝. 잰 작품', len(R), '종')

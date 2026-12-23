# 위키문헌 '옛한글 문헌 전자화 프로젝트'의 필사본(원문 사진과 전사문이 면마다 짝지어 있음)을 행 단위 학습 자료와 시험용 작품으로 만드는 스크립트(Colab).
# 쓰는 법(셀): exec(requests.get(RAW + 'training/prep_wiki_pilsa.py').text)     WK_TAG='p11'(행을 맞출 때 쓰는 판독 모델)
# 하는 일
#   1) 색인마다 옮겨진 면의 글을 위키문헌 API로 받고, 원문(djvu)을 받아 그 면만 그림으로 바꾼다.
#   2) 시험용 작품(TEST)은 '8_검증용_작품/완성본/<번호>. 작품_필사본_소장처' 폴더에 원문 그림과 정답 글로 넣는다(eval_set.py가 그대로 읽고, 학습에서는 저절로 빠진다).
#   3) 나머지(TRAIN)는 판독기와 같은 방식으로 행을 자르고 읽어, 그 면의 전사문과 글자 단위로 맞춰 행마다 정답 조각을 붙인다.
#      판독과 35% 넘게 다른 행(전사 오류·줄 어긋남), 못 읽은 글자(□)가 든 행은 뺀다.
#   4) 작품마다 '2_학습용_행자료/wiki_pilsa_parts/'에 남기고(끊겨도 이어 함) '2_학습용_행자료/wiki_pilsa_lines.zip'으로 합친다. 학습은 SV_BL_EXTRA로 부른다.
#   WK_SAMGUK=True(기본)면 KOHICO 삼국지 필사본(국립중앙도서관, 1871) 권3·6·10도 위키미디어 공용의 원문과 맞춰 함께 넣는다.
# 출처: 위키문헌 전사문은 CC BY-SA, 원문 사진의 이용 조건은 받을 때 파일마다 적어 '기록/위키문헌_필사본_출처.json'에 남긴다.
import os, sys, re, io, json, glob, time, shutil, subprocess, zipfile, unicodedata, collections, requests
RAWG = globals().get('WK_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/')
ROOT = '/content/drive/MyDrive/고소설_판독기'; nfc = lambda s: unicodedata.normalize('NFC', s)
UA = {'User-Agent': 'KoreanWoodblockOCR/0.1 (https://kangeunkim9.github.io; academic research) python-requests'}
API = 'https://ko.wikisource.org/w/api.php'
TEST = {   # 시험용(학습에 쓰지 않음). 일부 면이 교정까지 된 작품으로 골랐다(2026-12-23)
    201: ('인향전', ['인향전 (국립한글박물관).djvu']),
    202: ('이춘풍전', ['이춘풍전 한구001344.djvu']),
    203: ('안락국전', ['안락국전 (국립한글박물관).djvu']),
}
TRAIN = {
    '효우창선록': ['효우창선록 상권.djvu', '효우창선록 하.djvu'], '허인전': ['허인전 상권.djvu', '허인전 하권.djvu'],
    '산곤륜전': ['산곤륜전 상.djvu', '산곤륜전 하권.djvu'], '반씨전': ['반씨전 (국립한글박물관).djvu'], '이한림전': ['이한림전 한구009230.djvu'],
    '임진록': ['임진록 한구000160.djvu'], '곽해룡전': ['곽해룡전 79장본.djvu'], '정을선전': ['정을선전 (1897년 필사본).djvu'],
    '정진사전': ['정진사전 권1 (한구000037).djvu', '정진사전 권2 (한구000037).djvu'], '홍계월전': ['홍계월전 한구000023.djvu'],
    '숙영낭자전': ['숙영낭자전 한구1391.djvu'], '양주봉전': ['양주봉전 한구001394.djvu'], '제마무전': ['제마무전 (국립국어원).djvu'],
    '수궁전': ['수궁전 한구000015.djvu'], '이진사전': ['이진사전 한구000030.djvu'], '유문성전': ['유문성전 한구001387.djvu'],
    '주부전': ['주부전 한구001398.djvu'], '둑겁젼': ['둑겁젼 - 섬처사전 한구009248.djvu'], '소한림전': ['소한림전 한구001393.djvu'],
}
WK_TAG = globals().get('WK_TAG', 'p11'); TPL = collections.Counter(); SRC = {}


def api(p):
    for k in range(6):
        try:
            r = requests.get(API, params={**p, 'format': 'json', 'maxlag': 5}, headers=UA, timeout=90)
            j = r.json()
            if 'error' not in j: return j
        except Exception: pass
        time.sleep(5 * (k + 1))
    raise RuntimeError('위키문헌 응답 없음')


def clean(s):
    """위키 문법을 걷어 내고 판면의 글만 남긴다. 못 읽은 글자는 □, 반복 부호는 〃"""
    s = re.sub(r'<noinclude>.*?</noinclude>', '', s, flags=re.S); s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = re.sub(r'<ref\b[^>]*/>', '', s); s = re.sub(r'<ref\b.*?</ref>', '', s, flags=re.S)
    def t(m):
        a = m.group(1).split('|'); n = a[0].strip(); TPL[n] += 1
        arg = [x for x in a[1:] if not re.match(r'\s*[\w가-힣 ]{1,12}=', x)]
        if n in ('?', '??') or re.search('판독|불명|illegible', n): return '□'
        if n.lower() in ('sic', '원문대로') or '오타' in n: return arg[0] if arg else ''
        return max(arg, key=lambda x: len(re.findall(r'[ᄀ-ᇿ가-힣]', x))) if arg else ''
    for _ in range(6):
        s2 = re.sub(r'\{\{([^{}]*)\}\}', t, s)
        if s2 == s: break
        s = s2
    s = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', s); s = re.sub(r'<br\s*/?>', '\n', s); s = re.sub(r'<[^>]*>', '', s)
    s = re.sub(r"'''?", '', s); s = re.sub(r'[〻〱々ᆢ]', '〃', s); s = re.sub(r'[■◯○●�]', '□', s)
    return nfc(s)


def wiki_pages(f):
    """색인의 옮겨진 면 → {면 번호: (글, 교정 단계)}"""
    out, c = {}, {}
    while True:
        j = api({'action': 'query', 'generator': 'proofreadpagesinindex', 'gprppiititle': '색인:' + f, 'prop': 'revisions|proofread', 'rvprop': 'content', 'rvslots': 'main', 'prlimit': 'max', **c})
        for p in j.get('query', {}).get('pages', {}).values():
            m = re.search(r'/(\d+)$', p.get('title', ''))
            if not m: continue
            o = out.setdefault(int(m.group(1)), ['', None])
            if 'revisions' in p: o[0] = clean(p['revisions'][0]['slots']['main']['*'])
            if 'proofread' in p: o[1] = p['proofread'].get('quality')
        c = j.get('continue')
        if not c: break
    return {k: v for k, v in sorted(out.items()) if len(re.findall('[ᄀ-ᄒ가-힣]', unicodedata.normalize('NFD', v[0]))) >= 20 and v[1] != 0}


def djvu(f):
    dst = '/content/wiki_djvu/' + re.sub(r'\W+', '_', f) + '.djvu'; os.makedirs('/content/wiki_djvu', exist_ok=True)
    j = api({'action': 'query', 'titles': '파일:' + f, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata'})
    i = list(j['query']['pages'].values())[0]['imageinfo'][0]
    SRC[f] = {'색인': 'https://ko.wikisource.org/wiki/색인:' + f.replace(' ', '_'), '원문 이용 조건': i.get('extmetadata', {}).get('LicenseShortName', {}).get('value', '')}
    if not (os.path.exists(dst) and os.path.getsize(dst) == i['size']):
        for k in range(6):
            r = requests.get(i['url'].split('?')[0], headers=UA, timeout=600)
            if r.status_code == 200 and len(r.content) == i['size']: open(dst, 'wb').write(r.content); break
            time.sleep(15 * (k + 1))
        else: raise RuntimeError('원문을 못 받음 ' + f)
    return dst


def page_img(dj, n):
    from PIL import Image
    out = f'/content/wiki_djvu/_{os.getpid()}.pgm'
    subprocess.run(['ddjvu', '-format=pgm', f'-page={n}', dj, out], check=True, stderr=subprocess.DEVNULL)
    im = Image.open(out).convert('L'); im.load()
    if max(im.size) > 4200: im = im.resize((round(im.width * 4200 / max(im.size)), round(im.height * 4200 / max(im.size))), Image.LANCZOS)
    return im


if not shutil.which('ddjvu'): subprocess.run('apt-get -qq update && apt-get -qq install -y djvulibre-bin > /dev/null', shell=True, check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rapidfuzz', 'onnxruntime', 'pymupdf'], check=False)
LD = [os.path.join(ROOT, d) for d in os.listdir(ROOT) if nfc(d).startswith('2_')][0]; VD = [os.path.join(ROOT, d) for d in os.listdir(ROOT) if nfc(d).startswith('8_')][0]

# ---- AI허브 필사본과 겹치는지 보기(같은 책이 이미 들어 있으면 시험용으로 쓸 수 없다) ----
with zipfile.ZipFile(ROOT + '/3_AI허브_원본/aihub_pilsa/aihub_pilsa_lines_all.zip') as z:
    AB = collections.Counter(nfc(json.loads(l)['book']) for l in z.read('lines.jsonl').decode().splitlines() if l.strip())
KW = {n: n for n in TRAIN} | {v[0]: v[0] for v in TEST.values()}
print('AI허브 필사본', len(AB), '책. 이름이 겹치는 책:', {k: [b for b in AB if k in b or (k[:-1] in b and len(k) > 3)] for k in KW if any(k in b or (k[:-1] in b and len(k) > 3) for b in AB)}, flush=True)

# ---- 시험용 ----
for no, (name, fs) in TEST.items():
    d = f'{VD}/완성본/{no}. {name}_필사본_국립한글박물관'; done = d + '/원문/_다됨.txt'
    if os.path.exists(done): print('이미 있음', os.path.basename(d)); continue
    assert not [x for x in glob.glob(VD + '/*/*') if nfc(os.path.basename(x)).startswith(f'{no}. ') and nfc(x) != nfc(d)], f'{no}번이 이미 쓰임'
    os.makedirs(d + '/원문', exist_ok=True); T = []
    for k, f in enumerate(fs):
        W = wiki_pages(f); dj = djvu(f)
        for n, (t, q) in W.items(): page_img(dj, n).save(f'{d}/원문/{k + 1}권_{n:03d}.jpg', quality=90); T.append(t)
    open(d + f'/{name}.txt', 'w', encoding='utf-8').write('\n'.join(T).replace('□', ''))
    open(d + '/출처.txt', 'w', encoding='utf-8').write('위키문헌 옛한글 문헌 전자화 프로젝트(전사문 CC BY-SA), 원문 국립한글박물관\n' + '\n'.join(json.dumps(SRC[f], ensure_ascii=False) for f in fs))
    open(done, 'w').write('ok'); print(f'[시험용] {no}. {name}: {len(T)}면, 못 읽은 글자 {sum(t.count("□") for t in T)}', flush=True)

# ---- 학습용 ----
P = {'__name__': 'pbl', 'PB_TAG': WK_TAG, 'PB_MAXPAGES': 160}; exec(requests.get(RAWG + 'training/prep_book_lines.py', timeout=60).text, P)
P['PARTS'] = PARTS = LD + '/wiki_pilsa_parts'; E, B, torch, np, Lv = P['E'], P['B'], P['torch'], P['np'], P['Lv']
P['beam'] = E['greedy']   # 맞추기에는 보정 없는 판독이면 충분하다(훨씬 빠름)
TOK = re.compile(E['HG'].pattern + '|〃|□'); tk = lambda s: TOK.findall(nfc(s))


def wiki_lines(name, fs):
    out, st, t0 = [], collections.Counter(), time.time()
    for f in fs:
        W = wiki_pages(f); dj = djvu(f); ks = list(W)
        for i, n in enumerate(ks):
            st['면'] += 1
            G = (tk(W[n - 1][0])[-80:] if n - 1 in W else []) + tk(W[n][0]) + (tk(W[n + 1][0])[:80] if n + 1 in W else [])   # 면 경계가 조금 어긋난 전사도 맞도록
            voc = {}; Gi = np.array([voc.setdefault(c, len(voc)) for c in G], np.int64)
            try: faces = B['pilsa_faces'](page_img(dj, n))
            except Exception as ex: print('  못 읽은 면', f, n, ex, flush=True); continue
            for _, _, face in faces:
                crops, texts = [], []
                for cr in face:
                    with torch.no_grad(): pr = P['svm'](torch.from_numpy(P['prep_s'](cr))[None].to(P['DEV'])).float()[0]
                    s = E['greedy'](torch.log(pr.clamp_min(1e-9)).cpu().numpy())
                    if len(tk(s)) >= 2: crops.append(cr); texts.append(s)
                O, cut = [], [0]
                for s in texts: O += tk(s); cut.append(len(O))
                if len(O) < 20: continue
                a0, b0, d = P['locate'](np.array([voc.get(c, -1) for c in O], np.int64), Gi); st['쪽'] += 1
                if d / len(O) > 0.5: st['안 맞은 쪽'] += 1; continue
                Gw = G[a0:b0]; pos = [0] * (len(O) + 1)
                for op in Lv.opcodes(O, Gw):
                    for k in range(op.src_start, op.src_end + 1): pos[k] = op.dest_start + min(k - op.src_start, op.dest_end - op.dest_start)
                st['거리'] += d; st['글자'] += len(O)
                for k, cr in enumerate(crops):
                    g, o = Gw[pos[cut[k]]:pos[cut[k + 1]]], O[cut[k]:cut[k + 1]]; st['행'] += 1
                    if len(g) < 4: continue
                    if '□' in g: st['□ 행'] += 1; continue
                    e = Lv.distance(o, g) / len(g)
                    if e <= 0.35: out.append((cr, ''.join(o), ''.join(g), round(e, 3)))
                    else: st['많이 다른 행'] += 1
    print(f"[{name}] {st['면']}면, 쪽 {st['쪽']}(안 맞음 {st['안 맞은 쪽']}), 행 {st['행']} → 쓴 행 {len(out)} (□ {st['□ 행']}, 많이 다름 {st['많이 다른 행']}), 지금 모델과 다른 비율 {100 * st['거리'] / max(1, st['글자']):.1f}%  {time.time() - t0:.0f}초", flush=True)
    for x in out[len(out) // 2:len(out) // 2 + 2]: print('     판독', x[1], '\n     정답', x[2], flush=True)
    return out


JOB = {f'{n}_필사본_위키문헌': fs for n, fs in TRAIN.items()}
for name, fs in JOB.items():
    if os.path.exists(P['part_path'](name)): print('이미 있음', name); continue
    P['save_part'](name, wiki_lines(name, fs))
if globals().get('WK_SAMGUK', True):
    sg = '삼국지_필사본_국립중앙도서관1871'; JOB[sg] = None; w = '/content/' + sg
    if not os.path.exists(P['part_path'](sg)):
        os.makedirs(w + '/원문', exist_ok=True); zf = [x for x in glob.glob(ROOT + '/4_*/**/*.zip', recursive=True) if '2023' in os.path.basename(x)][0]
        with zipfile.ZipFile(zf) as z:
            for v, no in ((3, '570'), (6, '576'), (10, '580')):
                open(f'{w}/권{v:02d}.txt', 'wb').write(z.read([n for n in z.namelist() if n.endswith(f'HXRW2320000{no}.xml')][0]))
                shutil.copy(B['get_commons'](f'File:CNTS-00047982777 {v} 삼국지.pdf', f'/content/sg{v}.pdf'), f'{w}/원문/권{v:02d}.pdf')
        P['save_part'](sg, P['book_lines'](w)[1])

# ---- 합치기 ----
tmp, meta, cnt = '/content/wiki_pilsa_lines.zip', [], {}
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_STORED) as z:
    for w in JOB:
        with zipfile.ZipFile(P['part_path'](w)) as zp:
            L = [json.loads(l) for l in zp.read('lines.jsonl').decode().splitlines() if l.strip()]; cnt[w] = len(L)
            for m in L: z.writestr(m['img'], zp.read(m['img'])); meta.append(m)
    z.writestr('lines.jsonl', '\n'.join(json.dumps(m, ensure_ascii=False) for m in meta))
shutil.copyfile(tmp, LD + '/wiki_pilsa_lines.zip')
sp = ROOT + '/기록/위키문헌_필사본_출처.json'; old = json.load(open(sp)) if os.path.exists(sp) else {}
json.dump({**old, **SRC}, open(sp, 'w'), ensure_ascii=False, indent=1)
print('위키 틀', TPL.most_common(25)); print('이용 조건', collections.Counter(v['원문 이용 조건'] for v in {**old, **SRC}.values()))
print('행 수', cnt, '\n저장 wiki_pilsa_lines.zip', len(meta), '행', flush=True)
del P, E; import gc; gc.collect(); torch.cuda.empty_cache()

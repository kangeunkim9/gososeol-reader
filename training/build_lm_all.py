# 사이트 언어 모델(보정) 1.1.0을 만든다(Colab): 판본별로 나누지 않고 고소설 글을 모두 합친 자모 7-gram 하나.
#   방각본(lm7_eval) + 필사본(lm7_pilsa_eval_1215) + 세종계획 고소설 전사(sp_gojeon_train_noact) + 위키문헌 필사본 전사(wiki_pilsa_lines.zip)
#   네 가지 모두 검증 작품을 뺀 것이라, 사이트 언어 모델에 검증 작품이 들어 있지 않고 채점에도 그대로 쓸 수 있다.
# 만드는 방법은 시험 코드(probes/lm_merge_probe.py)의 것을 그대로 불러 쓴다. 결과: 4_말뭉치_비공개/lm7_all_1223_m8.gz (사이트의 web/lm7.gz.wasm과 같은 파일)
# 쓰는 법(셀): exec(requests.get(RAW + 'training/build_lm_all.py').text)
#   LMA_TAG: 정답 읽는 함수를 빌려 오느라 올리는 판독 모델 이름(결과와 관계없음), LMA_MC: 이 횟수 미만으로 나온 3글자 이상 문맥은 버림
import requests, glob, os
RAWA = globals().get('LMA_RAW', 'https://raw.githubusercontent.com/kangeunkim9/gososeol-reader/main/'); MC = globals().get('LMA_MC', 8)
_p = requests.get(RAWA + 'training/probes/lm_merge_probe.py', timeout=60).text
cut = lambda a, b: _p[_p.index(a):_p.index(b)]
exec(_p[:_p.index('# ---- 1)')])
_s = requests.get(RAWA + 'training/eval_set.py', timeout=60).text; X = {'__name__': 'lma', 'EV_A': globals().get('LMA_TAG', 'p15'), 'EV_LM': False}; X['EV_B'] = X['EV_A']
exec(_s[:_s.index('if True:   # 셀에서 exec로')], X)
VG = set(); nw = 0   # 검증 작품 정답 전부의 글자 8개 연쇄
for w in glob.glob(glob.glob(ROOT + '/8_*')[0] + '/*/*'):
    if os.path.isdir(w):
        try: G_ = X['toks'](X['EA']['read_gt'](X['gt_files'](w)))
        except Exception: continue
        nw += len(G_) > 0; VG.update(H8(''.join(G_[i:i + 8])) for i in range(len(G_) - 7))
print('검증 작품', nw, '연쇄', len(VG), flush=True)
exec(cut('# ---- 2)', '# ---- 4)'))
BC, BH, V, V0 = load(CP + 'lm7_eval.gz'); PC, PH, V2, V02 = load(CP + 'lm7_pilsa_eval_1215.gz'); VV = V0 | V02
M = final(prune(merge([(BC, BH), (PC, PH), count(SJ, VV), count(WIKI, VV)]), MC))
x = {}
for k, v in M[0].items(): x.setdefault(k[:-1], [*M[1][k[:-1]], {}])[2][k[-1]] = v
b = gzip.compress(json.dumps({'N': N, 'V': len(VV), 'ctx': x}, ensure_ascii=False, separators=(',', ':')).encode(), 9)
OUT = CP + f'lm7_all_1223_m{MC}.gz'; open(OUT, 'wb').write(b)
print('저장', os.path.basename(OUT), f'{len(b) / 1e6:.2f}MB 문맥 {len(M[1]):,} 표 {len(M[0]):,}', flush=True)

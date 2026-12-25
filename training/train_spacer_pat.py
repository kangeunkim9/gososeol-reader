# 띄어쓰기 모델을 고소설 상투 틀 중심으로 다시 학습한다 (2026-12-21, train_spacer.py를 바탕으로)
# 1 자료: sp_unify.py로 상투 표현 띄어쓰기를 한 가지로 맞춘 sp_train4_u + 고소설 전용 g_train_u(세종 역사 말뭉치 고소설)
# 2 고소설 자료를 더 자주 뽑는다(SP_MIX)
# 3 상투 틀(sp_patterns.py가 뽑은 말 덩어리·빈칸 구절) 자리의 띄어쓰기는 더 무겁게 채점(SP_PATW)
# 4 표기 바꿔 보이기: ᄒᆞ↔하, 디↔지 따위로 글자를 바꿔 같은 자리에서 끊는 법을 익힘(SP_ORTH)
# 모델 모양과 입출력은 사이트 모델(web/spacer.wasm)과 같다. 자료는 저장소에 넣지 않는다
import gzip, re, json, random, time, collections, sys, unicodedata
import numpy as np, torch, torch.nn as nn
torch.set_num_threads(2); random.seed(0); np.random.seed(0); torch.manual_seed(0)
S = globals().get('SP_DIR', './')
MIX = globals().get('SP_MIX', [('sp_train4_u.txt.gz', 0.55), ('g_train_u.txt.gz', 0.45)])
PATW = globals().get('SP_PATW', 2.0); ORTH = globals().get('SP_ORTH', 0.3)
STEPS = globals().get('SP_STEPS', 8000); OUT = globals().get('SP_OUT', 'spacer_pat')
VOCAB = globals().get('SP_VOCAB', None)   # 사이트 글자 목록을 그대로 쓰려면 spacer_vocab.json
exec(open(globals().get('SP_REPO', '/home/claude/bangakbon-reader') + '/training/probes/sp_patterns.py').read().split("def main():")[0])
CLX = re.compile(r'[ᄀ-ᅟꥠ-꥿]+[ᅠ-ᆧힰ-ퟆ]*[ᆨ-ᇿퟋ-ퟻ]*|.', re.S)
PUN = re.compile(r'[.,?!:;·…\-]')
def prep(line):
    line = PUN.sub(' ', unicodedata.normalize('NFC', line)); line = re.sub(r' +', ' ', line).strip()
    toks, lab = [], []
    for g in CLX.findall(line):
        if g == ' ':
            if lab: lab[-1] = 1
        else: toks.append(g); lab.append(0)
    if lab: lab[-1] = 1
    return toks, lab
PAT = json.load(open(S + globals().get('SP_PATFILE', 'sp_patterns_g.json')))
L1 = {onorm(r['틀'].replace(' ', '')) for r in PAT['말덩어리']}
L2 = {r['틀'] for r in PAT['빈칸구절']}; TOP = set(PAT['자주 낱말'])
def pat_mask(line, n):
    """한 줄에서 상투 틀이 나온 글자 자리 표시(0/1). 정답 어절로 찾는다."""
    ws = [w for w in PUN.sub(' ', nfc(line)).split() if w]
    m = np.zeros(n, np.float32)
    sp = []; a = 0
    for w in ws: g = len(CLX.findall(w)); sp.append((a, a + g)); a += g
    if a != n: return m
    nw = [onorm(w) for w in ws]
    s2 = [lnorm(w) if o in TOP else '~' + (lnorm(CLX.findall(w)[-1]) if len(CLX.findall(w)) > 1 else '') for w, o in zip(ws, nw)]
    for k in (1, 2, 3, 4):
        for i in range(len(ws) - k + 1):
            if (k <= 3 and ''.join(nw[i:i + k]) in L1) or (k >= 2 and ' '.join(s2[i:i + k]) in L2):
                m[sp[i][0]:sp[i + k - 1][1]] = 1
    return m
def load(fn):
    L = [l for l in gzip.open(S + fn, 'rt').read().split('\n') if l.strip()]
    D = [prep(l) for l in L]
    M = [pat_mask(l, len(t)) for l, (t, _) in zip(L, D)]
    return D, M
corp = [(load(f), w) for f, w in MIX]
if VOCAB: V = json.load(open(S + VOCAB))
else:
    cnt = collections.Counter(g for (D, _), _ in corp for t, _ in D for g in t)
    V = ['<pad>', '<unk>'] + [g for g, c in cnt.most_common() if c >= 3][:6000]
idx = {g: i for i, g in enumerate(V)}
# 표기 바꿔 보이기: 글자 → 비슷한 다른 표기 글자들(글자 목록 안에 있는 것만)
def variants(g):
    d = unicodedata.normalize('NFD', g); out = set()
    for a, b in (('\u119e', '\u1161'), ('\u1161', '\u119e'), ('\u11a1', '\u1162'), ('\u1162', '\u11a1')):
        if b != a and a in d: out.add(nfc(d.replace(a, b)))
    if d[:1] == '\u1103' and d[1:2] in ('\u1175', '\u1163', '\u1167', '\u116d', '\u1172'): out.add(nfc('\u110c' + d[1:]))
    if d[:1] == '\u110c' and d[1:2] in ('\u1175',): out.add(nfc('\u1103' + d[1:]))
    if d[:1] == '\u1110' and d[1:2] in ('\u1175', '\u1167'): out.add(nfc('\u110e' + d[1:]))
    if d[:1] in ('\u1109', '\u110c', '\u110e') and d[1:2] in ('\u1163', '\u1167', '\u116d', '\u1172'):
        out.add(nfc(d[0] + {'\u1163': '\u1161', '\u1167': '\u1165', '\u116d': '\u1169', '\u1172': '\u116e'}[d[1]] + d[2:]))
    if d[:1] in ('\u1109', '\u110c', '\u110e') and d[1:2] in ('\u1161', '\u1165', '\u1169', '\u116e'):
        out.add(nfc(d[0] + {'\u1161': '\u1163', '\u1165': '\u1167', '\u1169': '\u116d', '\u116e': '\u1172'}[d[1]] + d[2:]))
    return [idx[x] for x in out if x in idx and x != g]
VAR = {i: variants(g) for g, i in idx.items() if len(g) >= 1}
VAR = {i: v for i, v in VAR.items() if v}
print('글자 종류', len(V), '바꿔 볼 글자', len(VAR), flush=True)
def stream(D, M):
    X = np.array([idx.get(g, 1) for t, _ in D for g in t], np.int64)
    Y = np.array([y for _, l in D for y in l], np.float32)
    W = np.concatenate(M) if M else np.zeros(0, np.float32)
    return X, Y, W
streams = [(stream(*c), w) for c, w in corp]
for (X, Y, W), w in streams: print('자료 글자', len(X), '틀 자리', f'{W.mean()*100:.0f}%', '뽑는 비율', w, flush=True)
probs = np.array([w for _, w in streams]); probs /= probs.sum()
class Spacer(nn.Module):
    def __init__(s, n, e=64, h=128):
        super().__init__(); s.emb = nn.Embedding(n, e)
        s.c = nn.ModuleList([nn.Conv1d(e, h, 5, padding=2)] + [nn.Conv1d(h, h, 5, padding=2 * d, dilation=d) for d in (2, 4)])
        s.out = nn.Conv1d(h, 1, 1)
    def forward(s, x):
        z = s.emb(x).transpose(1, 2)
        for i, c in enumerate(s.c):
            y = torch.relu(c(z)); z = y + z if i else y
        return s.out(z).squeeze(1)
class SpacerDeep(nn.Module):   # 2.0.0 시험: 팽창 합성곱을 6층(1·2·4·8·16·32)으로 늘려 앞뒤로 각각 65글자(모두 131글자)를 봄
    def __init__(s, n, e=96, h=192, dil=(1, 2, 4, 8, 16, 32)):
        super().__init__(); s.emb = nn.Embedding(n, e); s.inp = nn.Conv1d(e, h, 5, padding=2)
        s.c = nn.ModuleList([nn.Conv1d(h, h, 3, padding=d, dilation=d) for d in dil])
        s.n = nn.ModuleList([nn.GroupNorm(1, h) for _ in dil])
        s.out = nn.Conv1d(h, 1, 1)
    def forward(s, x):
        z = torch.relu(s.inp(s.emb(x).transpose(1, 2)))
        for c, g in zip(s.c, s.n): z = z + torch.relu(g(c(z)))
        return s.out(z).squeeze(1)
class SpacerRNN(nn.Module):   # 2.0.0 시험: 합성곱 위에 양방향 GRU 2층을 얹어 줄 전체를 봄
    def __init__(s, n, e=96, h=160):
        super().__init__(); s.emb = nn.Embedding(n, e); s.inp = nn.Conv1d(e, h, 5, padding=2)
        s.rnn = nn.GRU(h, h, num_layers=2, batch_first=True, bidirectional=True); s.out = nn.Linear(2 * h, 1)
    def forward(s, x):
        z = torch.relu(s.inp(s.emb(x).transpose(1, 2))).transpose(1, 2)
        return s.out(s.rnn(z)[0]).squeeze(-1)
ARCH = globals().get('SP_ARCH', 'base')
m = {'base': Spacer, 'deep': SpacerDeep, 'rnn': SpacerRNN}[ARCH](len(V)); print('모델', ARCH, sum(p.numel() for p in m.parameters()), flush=True); opt = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=1e-4)
T = globals().get('SP_T', 256); BS = globals().get('SP_BS', 64)
lossf = nn.BCEWithLogitsLoss(reduction='none')
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=STEPS, pct_start=0.05)
varkeys = np.array(list(VAR.keys())); varset = set(VAR)
t0 = time.time()
for st in range(1, STEPS + 1):
    src = np.random.choice(len(streams), BS, p=probs)
    xs, ys, ws = [], [], []
    for s_ in src:
        (X, Y, W), _ = streams[s_]; a = np.random.randint(0, len(X) - T)
        x = X[a:a + T].copy()
        if ORTH and random.random() < ORTH:   # 표기 바꿔 보이기
            pos = np.nonzero(np.random.rand(T) < 0.15)[0]
            for p in pos:
                v = VAR.get(int(x[p]))
                if v: x[p] = random.choice(v)
        xs.append(x); ys.append(Y[a:a + T]); ws.append(1 + (PATW - 1) * W[a:a + T])
    x = torch.from_numpy(np.stack(xs)); y = torch.from_numpy(np.stack(ys)); wt = torch.from_numpy(np.stack(ws))
    if random.random() < 0.3: x = torch.where(torch.rand_like(x, dtype=torch.float) < 0.03, torch.ones_like(x), x)  # 판독 오류 흉내
    loss = (lossf(m(x), y) * wt).sum() / wt.sum(); opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    if st % 1000 == 0 or st == STEPS: print(st, f'loss {loss.item():.3f}', f'{time.time()-t0:.0f}s', flush=True)
torch.save({'state': m.state_dict(), 'vocab': V}, S + OUT + '.pt')
m.eval()
torch.onnx.export(m, torch.zeros(1, 64, dtype=torch.long), S + OUT + '.onnx', input_names=['x'], output_names=['y'],
                  dynamic_axes={'x': {1: 't'}, 'y': {1: 't'}}, opset_version=17)
import onnx, os
mo = onnx.load(S + OUT + '.onnx'); onnx.save(mo, S + OUT + '.onnx', save_as_external_data=False)   # 사이트는 파일 하나로 읽음
if os.path.exists(S + OUT + '.onnx.data'): os.remove(S + OUT + '.onnx.data')
json.dump(V, open(S + OUT + '_vocab.json', 'w'), ensure_ascii=False)
print('저장', OUT)

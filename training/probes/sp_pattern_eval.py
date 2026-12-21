# 띄어쓰기 모델을 상투 틀(sp_patterns.py가 뽑은 세 층위)이 나온 자리만 따로 채점한다 (2026-12-21)
# 틀 자리 = 정답 글에서 틀과 맞는 어절 묶음. 그 안의 띄움·붙임과 끝자리를 모두 맞혀야 맞힌 것으로 센다
# 쓰는 법: SP_DIR(자료), SP_TESTS(시험 파일들), SP_MODEL(onnx 파일 경로)
import gzip, re, sys, json, collections, unicodedata
import numpy as np
SP_DIR = globals().get('SP_DIR', './')
exec(open(__file__.replace('sp_pattern_eval.py', 'sp_patterns.py')).read().split("def main():")[0])
TESTS = globals().get('SP_TESTS', ['g_test.txt.gz'])
PAT = json.load(open(SP_DIR + globals().get('SP_PATFILE', 'sp_patterns.json')))
L1 = {onorm(r['틀'].replace(' ', '')): r['틀'] for r in PAT['말덩어리']}
L2 = {r['틀'] for r in PAT['빈칸구절']}
L3 = {r['뼈대'] for r in PAT['문장짜임']}
TOP = set(PAT['자주 낱말'])

def site_predict(model_path, vocab_path):
    import onnxruntime as ort
    sess = ort.InferenceSession(open(model_path, 'rb').read())
    SV = json.load(open(vocab_path)); SI = {g: i for i, g in enumerate(SV)}
    def f(X):   # X: 글자 목록 → 뒤 띄움 0/1
        P = []
        for i in range(0, len(X), 20000):
            x = np.array([[SI.get(g, 1) for g in X[i:i + 20000]]], np.int64)
            P += list((sess.run(None, {'x': x})[0][0] > 0).astype(int))
        return P
    return f

def evaluate(pred, files=TESTS):
    out = {}
    for fn in files:
        lines = [l for l in gzip.open(SP_DIR + fn, 'rt').read().split('\n') if l.strip()]
        W = [words(l) for l in lines]; W = [w for w in W if w]
        X, Y, wspan = [], [], []   # 글자, 정답, 줄마다 어절별 (시작, 끝) 글자 자리
        for ws in W:
            sp = []
            for w in ws:
                g = syl(w); a = len(X); X += g; Y += [0] * (len(g) - 1) + [1]; sp.append((a, len(X)))
            wspan.append(sp)
        P = pred(X)
        e = 0
        for sp in wspan: P[sp[-1][1] - 1] = 1   # 줄 끝은 늘 띄움(사이트처럼 줄을 이어 넣을 때 행 끝)
        Pa = np.array(P); Ya = np.array(Y)
        res = {'글자': len(X), '전체 맞춤': float((Pa == Ya).mean())}
        tp = int(((Pa == 1) & (Ya == 1)).sum()); res['F1'] = 2 * tp / max(1, int(Pa.sum()) + int(Ya.sum()))
        inpat = np.zeros(len(X), bool)
        for lev in ('말덩어리', '빈칸구절', '문장짜임'):
            ok = tot = 0; bad = collections.Counter(); seen = collections.Counter(); exs = collections.defaultdict(list)
            for ws, sp in zip(W, wspan):
                s2 = None
                if lev != '말덩어리':
                    keep = lev == '빈칸구절'
                    s2 = []
                    for w in ws:
                        o = onorm(w); g = syl(w)
                        s2.append(lnorm(w) if keep and o in TOP else '~' + (lnorm(g[-1]) if len(g) > 1 else ''))
                ks = (1, 2, 3) if lev == '말덩어리' else ((2, 3, 4) if lev == '빈칸구절' else (5,))
                for k in ks:
                    for i in range(len(ws) - k + 1):
                        if lev == '말덩어리':
                            key = onorm(''.join(ws[i:i + k]))
                            if key not in L1: continue
                            name = L1[key]
                        else:
                            key = ' '.join(s2[i:i + k])
                            if key not in (L2 if lev == '빈칸구절' else L3): continue
                            name = key
                        a, b = sp[i][0], sp[i + k - 1][1]
                        good = bool((Pa[a:b] == Ya[a:b]).all())
                        tot += 1; ok += good; seen[name] += 1; inpat[a:b] = True
                        if not good:
                            bad[name] += 1
                            if len(exs[name]) < 3:
                                exs[name].append(' '.join(ws[i:i + k]) + '  →  ' + ''.join(X[j] + (' ' if Pa[j] else '') for j in range(a, b)).strip())
            res[lev] = {'자리': tot, '맞춤': ok / max(1, tot),
                        '자주 틀린 틀': [(n, seen[n], c, exs[n]) for n, c in bad.most_common(40)]}
        res['틀 자리 글자 비율'] = float(inpat.mean())
        res['틀 밖 맞춤'] = float((Pa[~inpat] == Ya[~inpat]).mean())
        res['틀 안 맞춤'] = float((Pa[inpat] == Ya[inpat]).mean())
        out[fn] = res
    return out

if __name__ == '__main__':
    pred = site_predict(globals().get('SP_MODEL', 'spacer.wasm'), globals().get('SP_VOCAB', 'spacer_vocab.json'))
    r = evaluate(pred)
    json.dump(r, open(SP_DIR + 'sp_pattern_eval.json', 'w'), ensure_ascii=False, indent=1)
    for fn, x in r.items():
        print(fn, '글자', x['글자'], 'F1 %.2f' % (x['F1'] * 100), '틀 안 %.2f / 틀 밖 %.2f (틀 자리 %.0f%%)' % (x['틀 안 맞춤'] * 100, x['틀 밖 맞춤'] * 100, x['틀 자리 글자 비율'] * 100))
        for lev in ('말덩어리', '빈칸구절', '문장짜임'):
            print('  ', lev, '자리', x[lev]['자리'], '통째로 맞힘 %.1f%%' % (x[lev]['맞춤'] * 100))

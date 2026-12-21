# 띄어쓰기 학습 자료에서 같은 상투 표현이 붙었다 띄었다 하는 것을 한 가지로 맞춘다 (2026-12-21)
# sp_norm.py로 기준을 맞춘 뒤 돌린다. 표기 차이(ᄒᆞ/하, 디/지 등)를 걷어 낸 같은 말(1~3 어절)이
# 자료 전체에서 85% 넘게 한 가지로 띄어 쓰였으면 나머지도 그 꼴로 바꾼다. 50~85%로 갈리는 말은 바꾸지 않고 목록으로 남긴다(저장소 주인에게 물을 것)
# 자료는 저장소에 넣지 않는다
import gzip, re, sys, json, collections, unicodedata
SP_DIR = globals().get('SP_DIR', './')
_here = __file__ if '__file__' in globals() else globals().get('SP_REPO', '.') + '/training/sp_unify.py'
exec(open(_here.replace('sp_unify.py', 'probes/sp_patterns.py')).read().split("def main():")[0])
MIN_F = globals().get('UNIFY_MIN', 30); SHARE = globals().get('UNIFY_SHARE', 0.85)
FIXED = globals().get('UNIFY_FIXED', {})   # 저장소 주인이 정한 꼴: {표기 걷어 낸 말: (어절 글자 수, ...)}
SKIP = re.compile(nfc('왈'))   # '왈'은 이미 규칙으로 띄움
FREE1 = set(nfc(x) for x in 'ᄯᅩ 또 다 이 그 뎌 져 내 ᄂᆡ 네 졔 곳 일 말 탄 쇼 문 답 ᄃᆡ 고'.split())   # 홀로 쓰는 한 글자 말: 이걸 앞뒤에 붙이는 쪽으로는 바꾸지 않음

def stats(files):
    C = collections.defaultdict(collections.Counter)
    def windows(l):
        ws = words(l)
        nw = [onorm(w) for w in ws]; ln = [len(syl(w)) for w in ws]
        for k in (1, 2, 3):
            for i in range(len(ws) - k + 1):
                tot = sum(ln[i:i + k])
                if 3 <= tot <= 6: yield ''.join(nw[i:i + k]), tuple(ln[i:i + k]), ws[i:i + k]
    for fn in files:
        for j, l in enumerate(gzip.open(SP_DIR + fn, 'rt')):
            for key, t, _ in windows(l): C[key][t] += 1
            if j % 200000 == 199999 and len(C) > 12_000_000:   # 메모리: 드문 말은 덜어 냄
                for key in [k for k, c in C.items() if sum(c.values()) < 3]: del C[key]
    C = {k: c for k, c in C.items() if len(c) > 1 and sum(c.values()) >= MIN_F}
    EX = collections.defaultdict(collections.Counter)
    for fn in files:
        for l in gzip.open(SP_DIR + fn, 'rt'):
            for key, t, seg in windows(l):
                if key in C and len(EX[key]) < 50: EX[key][' '.join(seg)] += 1
    return C, EX

def _old_stats(files):
    C = collections.defaultdict(collections.Counter); EX = collections.defaultdict(collections.Counter)
    for fn in files:
        for l in gzip.open(SP_DIR + fn, 'rt'):
            ws = words(l)
            if not ws: continue
            nw = [onorm(w) for w in ws]; ln = [len(syl(w)) for w in ws]
            for k in (1, 2, 3):
                for i in range(len(ws) - k + 1):
                    tot = sum(ln[i:i + k])
                    if not 2 <= tot <= 6: continue
                    key = ''.join(nw[i:i + k]); C[key][tuple(ln[i:i + k])] += 1
                    if len(EX[key]) < 50: EX[key][' '.join(ws[i:i + k])] += 1
    return C, EX

def decide(C, EX):
    rule, ask = {}, []
    for key, c in C.items():
        f = sum(c.values())
        if f < MIN_F or len(c) < 2 or SKIP.search(key) or len(syl(key)) < 3: continue   # 두 글자 말(이 다/이다 따위)은 뜻이 갈려 건드리지 않음
        (top, tn), = c.most_common(1); sh = tn / f
        if key in FIXED: rule[key] = tuple(FIXED[key]); continue
        if sh >= SHARE: rule[key] = top
        elif sh >= 0.5 and f >= 40:
            rep = EX[key].most_common(1)[0][0].replace(' ', ''); g = syl(rep)
            def cut(t):
                pos = 0; o = []
                for n in t: o.append(''.join(g[pos:pos + n])); pos += n
                return ' '.join(o)
            ask.append({'말': rep, '나온 수': f, '꼴들': {cut(t): v for t, v in c.most_common(3)}, '예': [e for e, _ in EX[key].most_common(5)]})
    for key, t in FIXED.items(): rule[key] = tuple(t)
    ask.sort(key=lambda r: -r['나온 수'])
    return rule, ask

def apply_line(l, rule, cnt):
    ws = l.split()
    if not ws: return l
    out = []; i = 0
    while i < len(ws):
        done = False
        for k in (3, 2, 1):
            if i + k > len(ws): continue
            seg = ws[i:i + k]
            core = [PUNCT.sub('', w) for w in seg]
            if any(not c for c in core) or any(c != w for c, w in zip(core[:-1], seg[:-1])) or not seg[-1].startswith(core[-1]): continue   # 가운데 문장부호(〃 등)가 있으면 건드리지 않음
            key = onorm(''.join(core))
            t = rule.get(key)
            if t is None: continue
            cur = tuple(len(syl(c)) for c in core)
            if cur == t: out += seg; i += k; done = True; break
            if sum(t) != sum(cur): continue
            cutsT = set(); a = 0
            for n in t[:-1]: a += n; cutsT.add(a)
            a = 0; lost = []
            for j, n in enumerate(cur[:-1]):
                a += n
                if a not in cutsT: lost.append(j)
            if any((cur[j] == 1 and core[j] in FREE1) or (cur[j + 1] == 1 and core[j + 1] in FREE1) for j in lost): continue
            g = syl(''.join(core)); tail = seg[-1][len(core[-1]):]
            pos = 0; new = []
            for n in t: new.append(''.join(g[pos:pos + n])); pos += n
            new[-1] += tail; out += new; i += k; done = True; cnt[' '.join(new)] += 1; break
        if not done: out.append(ws[i]); i += 1
    return ' '.join(out)

if __name__ == '__main__':
    src = globals().get('UNIFY_STATS', ['sp_train4.txt.gz'])
    import os, pickle
    pk = SP_DIR + 'sp_unify_rule.pkl'
    if os.path.exists(pk): rule, ask = pickle.load(open(pk, 'rb'))
    else:
        C, EX = stats(src); rule, ask = decide(C, EX); pickle.dump((rule, ask), open(pk, 'wb'))
    json.dump({'바꾼 규칙 수': len(rule), '물을 것': ask}, open(SP_DIR + 'sp_unify_ask.json', 'w'), ensure_ascii=False, indent=1)
    for a in globals().get('UNIFY_FILES', src):
        cnt = collections.Counter()
        L = gzip.open(SP_DIR + a, 'rt').read().split('\n')
        out = [apply_line(l, rule, cnt) for l in L]
        gzip.open(SP_DIR + a.replace('.txt.gz', '_u.txt.gz'), 'wt').write('\n'.join(out))
        print(a, '바꾼 자리', sum(cnt.values()), cnt.most_common(15))
    print('규칙', len(rule), '물을 것', len(ask))

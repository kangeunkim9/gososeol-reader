# 가계 소개 단락 틀로 띄어쓰기 연습 문장을 만든다 (2026-12-21)
# 고소설 첫머리(와 국문장편에서 새 인물이 나올 때)의 인물·가계 소개는 틀이 같고 칸(성·이름·자·호·관직·지역·시대)만 바뀐다.
# 칸에 다른 말을 채운 문장을 띄어쓰기 기준대로 만들어, 한 글자 성(셩은 니오 명은 …)처럼 모델이 헷갈리는 자리를 익히게 한다.
# 쓰는 법: make(n, seed, split) → 띄어쓴 줄 목록. split='train'/'test'는 이름 글자를 서로 겹치지 않게 나눈다
import random, unicodedata
nfc = lambda s: unicodedata.normalize('NFC', s)
W = lambda s: [nfc(x) for x in s.split()]
SUR = W('니 김 장 댱 소 쇼 진 유 뉴 양 강 황 왕 방 심 님 안 조 됴 셕 셔 엄 신 뎡 졍 화 한 하 위 범 쥬 오 구 셜 남 노 윤 뉵 위 젼 현 홍 이 최 텰')
SUR2 = W('졔갈 ᄉᆞ마 구양 남궁 황보 독고')
NSYL = W('경 홍 희 원 슉 운 영 긔 현 텬 광 셰 쥬 시 ᄐᆡ 명 옥 봉 ᄎᆡ 흥 계 슌 문 무 졍 쳘 셩 윤 린 슈 연 츈 학 진 녕 완 쳥 듁 효 의 덕 셕 환 회 빈 달 션 인 지 ᄇᆡᆨ 형 셥 녕 도 준 뇽 쥰 혁 필 보')
ERA = W('대명 ᄃᆡ명 대송 ᄃᆡ송 대당 ᄃᆡ원 당나라 송나라 명나라 원나라 한나라')
ERA2 = W('졍통 셩화 홍치 가졍 만녁 영낙 션덕 인종됴 신종 태종 고종 건무황졔 홍무')
PLACE1 = W('븍경 남경 쳥쥬 강쥬 탁쥬 셔쥬 소쥬 항쥬 양쥬 하남 산동 관동 영남 호남 금능 낙양 댱안 형쥬 익쥬 녀람 쵸국 강남 셔촉')
PLACE2 = W('뉴화촌 홍쳔부 양쥐부 흥화현 탕음현 금화촌 도화동 ᄇᆡᆨ운동 쳥계촌 남산하 졍양현 쇼샹강')
RANK = W('현ᄉᆡ ᄌᆡ상 명ᄉᆡ 명환 쳐ᄉᆞ 냥반 션ᄇᆡ 은ᄉᆞ 명공')
EXIST = W('이시니 잇스니 잇시니 이스니')
OFF = W('니부상셔 녜부상셔 호부상셔 병부상셔 한님ᄒᆞᆨᄉᆞ 좌승상 우승상 병부시랑 니부시랑 간의태우 태ᄌᆞ소ᄉᆞ 참지졍ᄉᆞ 문연각태학ᄉᆞ 대ᄉᆞ마 좌장군 츄밀ᄉᆞ 어ᄉᆞ태우 됴졍뎐학ᄉᆞ 즁셔령')
OFF_TAIL = W('평진왕 동평후 금평후 졔양공 튱무공 문졍공 진국공 ᄐᆡ부 쇼부')
ANC = W('초공 한고조 송태조 쇼학ᄉᆞ 개국공신 명신 ᄃᆡ현 공ᄌᆞ')
HAS_FIN = lambda s: len(unicodedata.normalize('NFD', s[-1])) == 3 or (len(unicodedata.normalize('NFD', s[-1])) > 2 and '\u11a8' <= unicodedata.normalize('NFD', s[-1])[-1] <= '\u11ff')
def cop(x, kind, r):
    """서술 조사: 받침 있으면 이오/이니/이라, 없으면 오/니/라 (이오→요, 이니도 섞어 씀)"""
    f = HAS_FIN(x)
    if kind == 'o': return x + (r.choice(W('이오 이요')) if f else r.choice(W('오 요')))
    if kind == 'ni': return x + (nfc('이니') if f else nfc('니'))
    return x + (nfc('이라') if f else nfc('라'))
def make(n, seed=0, split='train'):
    r = random.Random(seed)
    syl = NSYL[0::2] if split == 'train' else NSYL[1::2]
    def name(k=None): return ''.join(r.choice(syl) for _ in range(k or r.choice((1, 2, 2, 2))))
    out = []
    for _ in range(n):
        sur = r.choice(SUR + SUR2 if r.random() < 0.1 else SUR)
        era = r.choice((f'{r.choice(ERA)} {r.choice(ERA2)} 년간의', f'{r.choice(ERA)} 시졀에', f'{r.choice(ERA)} 년간에', f'{r.choice(ERA)} {r.choice(ERA2)}의'))
        if r.random() < 0.55:   # 영웅소설·단편형
            head = r.choice(('', nfc('화셜 '), nfc('각셜 '), nfc('차셜 ')))
            place = r.choice((f'{r.choice(PLACE1)} ᄯᅡ에', f'{r.choice(PLACE1)} ᄯᅡᄒᆡ', f'{r.choice(PLACE1)} {r.choice(PLACE2)}의', f'{r.choice(PLACE1)} {r.choice(PLACE2)}에'))
            s = f"{head}{era} {place} {r.choice(W('일위 ᄒᆞᆫ'))} {cop(r.choice(RANK), 'o', r)[:-1] if False else r.choice(RANK) + ('이' if HAS_FIN(r.choice(RANK)) else '')} {r.choice(EXIST)} "
            s = f"{head}{era} {place} {r.choice(W('일위 ᄒᆞᆫ'))} "
            rk = r.choice(RANK); s += f"{rk}{nfc('이') if HAS_FIN(rk) else ''} {r.choice(EXIST)} "
            s += f"{nfc('셩은')} {cop(sur, 'o', r)} {nfc('명은')} {cop(name(), r.choice(('o', 'ni')), r)} "
            if r.random() < 0.6: s += f"{nfc('ᄌᆞᄂᆞᆫ')} {cop(name(2), r.choice(('ni', 'ra')), r)} "
            t = r.random()
            if t < 0.4: s += f"{nfc('ᄃᆡᄃᆡ 명문거족이오')} {r.choice(ANC)}{nfc('의 후예라')} "
            elif t < 0.7: s += f"{nfc('일즉 쇼년등과ᄒᆞ야 벼ᄉᆞᆯ이')} {r.choice(OFF)}{nfc('에 니ᄅᆞ러')} "
            if r.random() < 0.5:
                ws = r.choice(SUR); s += f"{nfc('부인')} {ws}{nfc('시ᄂᆞᆫ')} {ws}{r.choice(OFF)}{nfc('의 ᄯᆞᆯ이라')} "
            if r.random() < 0.4: s += nfc('슬하의 일졈 혈육이 업ᄉᆞ니')
        else:   # 국문장편형
            offs = ' '.join(r.sample(OFF, r.choice((1, 2, 3)))) + ' ' + r.choice(OFF_TAIL)
            s = f"{era} {offs} {sur}{nfc('공의')} {nfc('명은')} {cop(name(2), 'o', r)} {nfc('ᄌᆞᄂᆞᆫ')} {cop(name(2), 'ni', r)} "
            if r.random() < 0.7: s += f"{nfc('별호ᄂᆞᆫ')} {name(2)}{nfc('션ᄉᆡᆼ이라')} "
            s += f"{r.choice(OFF)} {sur}{name()}{nfc('의 장ᄌᆞ요')} {r.choice(OFF)} {sur}{name()}{nfc('의 손이오')} "
            ws = r.choice(SUR); s += f"{r.choice(OFF)} {ws}{name()}{nfc('의 외손이라')}"
            if r.random() < 0.5:
                s += f" {nfc(r.choice(('왕의 일뎨ᄂᆞᆫ', 'ᄎᆞ뎨ᄂᆞᆫ', '필뎨ᄂᆞᆫ')))} {r.choice(OFF)} {sur}{nfc('공의')} {nfc('명은')} {cop(name(2), 'o', r)} {nfc('ᄌᆞᄂᆞᆫ')} {cop(name(2), 'ra', r)}"
        out.append(' '.join(nfc(s).split()))
    return out

# 1권 첫 줄(제목+권차+시대): 유이양문록·홍계월전 첫 면처럼 제목과 권차가 본문에 이어지는 꼴 (2026-12-22)
T_END = W('젼 전 뎐 녹 록 긔 기 연의 긔봉 긔연 삼대록 양문록 ᄒᆡᆼ녹 문취록 츙효록 쌍룡긔')
VOL = W('권지일 권지일 권지일 권지이 권지삼 권지상 권지샹 권지하 권지단 권지초 권일 상권 하권 단권이라 권지일이라 권지단이라 뎨일회 졔일회')
DYN = W('대명 ᄃᆡ명 대송 ᄃᆡ송 ᄃᆡ숑 대당 ᄃᆡ당 ᄃᆡ원 대원 송 숑 명 당 한 원')
EMP = W('인종 신종 진종 태종 ᄐᆡ종 ᄐᆡ죵 고종 문종 영종 현종 셰종 셩종 덕종 무종 태조 ᄐᆡ조')
REIGN = W('졍통 셩화 홍치 가졍 만녁 만력 영낙 션덕 셩홰 슝졍 졍덕 홍무 경ᄐᆡ 텬슌 화평 원풍 희령 경력 ᄀᆡ원 졍관 텬보 지졍 원흥')
def era_any(r):
    d, e, y = r.choice(DYN), r.choice(EMP), r.choice(REIGN)
    t = r.choice(W('의 에'))
    return nfc(r.choice((f'{d} {y} 년간{t}', f'{d} {y} 년간{t}', f'{d} {y} 연간{t}', f'{d} {e} 황뎨 시졀{t}', f'{d} {e} 황졔 시졀{t}', f'{d} {e} 됴{t}' if False else f'{d} {e}됴{t}',
                         f'{d} {y} 말{t}', f'{d} {y} 초{t}', f'{d} 시졀{t}', f'{d} 시졀{t}', f'{d} {e} 시졀{t}', f'{d} {e} 황뎨 {y} 년간{t}')))
def make_open(n, seed=0, split='train'):
    r = random.Random(seed); syl = NSYL[0::2] if split == 'train' else NSYL[1::2]
    body = make(n, seed + 7, split); out = []
    for b in body:
        w = b.split()
        # 만든 가계 소개에서 시대 부분(…의/에로 끝나는 첫 덩이)을 새 시대로 바꾼다
        if w[0] in W('화셜 각셜 차셜'): w = w[1:]
        k = next(i for i, x in enumerate(w) if x.endswith(nfc('년간의')) or x.endswith(nfc('년간에')) or x.endswith(nfc('시졀에')) or (i == 1 and x.endswith(nfc('의'))))
        k = k + 1
        nm = r.choice(SUR) + ''.join(r.choice(syl) for _ in range(r.choice((1, 2, 2)))) if r.random() < .6 else ''.join(r.choice(syl + SUR) for _ in range(r.choice((2, 3, 4))))
        t = nm + r.choice(T_END)
        head = [t, r.choice(VOL)] if r.random() < .75 else [r.choice(VOL)]
        if r.random() < .5: head.append(r.choice(W('화셜 화셜 각셜 화설')))
        out.append(' '.join(head + [era_any(r)] + w[k:]))
    return out
if __name__ == '__main__':
    for l in make(6, 1): print(l)

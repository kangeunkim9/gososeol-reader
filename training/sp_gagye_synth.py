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
if __name__ == '__main__':
    for l in make(6, 1): print(l)

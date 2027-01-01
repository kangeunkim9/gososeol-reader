# web/index.html(GitHub Pages 공개판)을 만든다.  python3 build.py
# 예시 면의 행 경계와 판독 결과는 미리 넣어 둔 것을 쓴다: 첫째(sample.jpg)는 sample_out.json, 나머지(web/samples/*.jpg)는 samples.json. 사이트는 이 가운데 하나를 무작위로 고른다.
import json, os
# 검색 엔진(구글·네이버)과 메신저 미리보기에 쓰는 설명. 쪽마다 (주소, 제목, 설명)
SITE = 'https://kangeunkim9.github.io/gososeol-reader/'
PAGES = {
    'index.html': ('', '옛한글 고소설 OCR', '옛한글 고소설(고전소설) 원문을 판독해 텍스트로 변환해 주는 무료 OCR입니다. 경판본·완판본·한글 필사본의 사진이나 PDF를 넣으면 옛한글 그대로 옮기고, 띄어쓰기와 한자 병기까지 해 줍니다. 성균관대학교 국어국문학과 고전소설 연구실에서 만듭니다.'),
    'about.html': ('about.html', '고소설 OCR 안내 · 옛한글 고소설 OCR', '옛한글 고소설 OCR이 경판본·완판본·한글 필사본을 어떻게 판독하는지, 얼마나 정확한지, 어떤 자료로 학습했고 올린 사진을 어떻게 다루는지 설명합니다.'),
    'hanja.html': ('hanja.html', '한자 자동 병기 · 옛한글 고소설 OCR', '옛한글 고소설 전사문에서 지명·관직명·사자성어·고사를 찾아 한자를 함께 적어 주는 도구입니다.'),
    'contributors.html': ('contributors.html', '함께 고친 사람들 · 옛한글 고소설 OCR', '옛한글 고소설 OCR의 판독문을 고쳐 보내 학습을 도와준 사람들입니다.'),
}
VERIFY = {'google-site-verification': 'zDImbhXK7KVxi7tYM3trXImr4yjvW9yPxEYGqdmZqtE', 'naver-site-verification': '636097002ad9fe95a594eea8167cfd36c49f8266'}   # 구글 서치 콘솔·네이버 서치어드바이저의 소유 확인 코드
def seo(name):
    path, title, desc = PAGES[name]; url = SITE + path
    s = (f'<meta name="description" content="{desc}"><link rel="canonical" href="{url}">'
         f'<meta property="og:type" content="website"><meta property="og:locale" content="ko_KR"><meta property="og:site_name" content="옛한글 고소설 OCR">'
         f'<meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}">'
         f'<meta property="og:image" content="{SITE}og.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="구운몽 원문과 고소설 OCR이 읽은 글">'
         '<meta name="twitter:card" content="summary_large_image">')   # og.jpg: SNS·메신저에 주소를 붙이면 뜨는 그림(2027-01-01)
    if name == 'index.html':
        s += ''.join(f'<meta name="{k}" content="{v}">' for k, v in VERIFY.items() if v)
        s += '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@type': 'WebApplication', 'name': '옛한글 고소설 OCR',
            'alternateName': ['고소설 OCR', '고전소설 OCR', '옛한글 OCR'], 'url': url, 'description': desc, 'inLanguage': 'ko', 'applicationCategory': 'EducationalApplication', 'operatingSystem': 'Web',
            'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'KRW'}, 'creator': {'@type': 'Organization', 'name': '성균관대학교 국어국문학과 고전소설 연구실'}}, ensure_ascii=False) + '</script>'
    return s
def add_seo(name, t):
    a = '</title>'; assert t.count('<title>') == 1 and f'<title>{PAGES[name][1]}</title>' in t, name
    return t.replace(a, a + seo(name), 1)
H = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(f'{H}/sample_out.json', encoding='utf-8'))
# 학습 자료 받는 창구(Apps Script 웹 앱) 주소. inbox_url.txt에 한 줄로 둔다.
INBOX = open(f'{H}/inbox_url.txt').read().strip() if os.path.exists(f'{H}/inbox_url.txt') else ''
src = open(f'{H}/page.src.html', encoding='utf-8').read()
eng = open(f'{H}/engine.js', encoding='utf-8').read()
S = {'kind':'pilsa','url':'sample.jpg','name':'뉴효공션ᄒᆡᆼ녹 권3','title':'뉴효공션ᄒᆡᆼ녹 권3(필사본, 국립중앙도서관 소장) 3쪽','no':3,'W':1500,'H':2377,
     't':J['t'],'bt':J['bt'],'cols':J['cols'],'lines':J.get('beam') or J['greedy'], 'sp':J.get('sp')}   # 예시 면은 사람이 검수한 판독문과 띄어쓰기(beam). greedy는 판독기가 읽은 그대로(시험용)
import hashlib, glob as _g
# 사이트 파일마다 내용 표(앞 8자리)를 넣어, 판독기가 브라우저에 오래 둔 파일 가운데 바뀐 것만 새로 받게 한다
ASSETV = {os.path.basename(p): hashlib.sha1(open(p,'rb').read()).hexdigest()[:8] for p in sorted(_g.glob(f'{H}/../*.wasm') + _g.glob(f'{H}/../charset_*.json') + _g.glob(f'{H}/../spacer_vocab.json')) if not os.path.basename(p).startswith('ort-')}
src = src.replace('/*ASSETV*/{}', json.dumps(ASSETV))
gh = (src.replace('/*ENGINE*/', eng).replace('/*SAMPLE*/', json.dumps([S] + json.load(open(f'{H}/samples.json', encoding='utf-8')), ensure_ascii=False))
         .replace("  github: false,", "  github: true,")
         .replace("inbox: ''", "inbox: " + json.dumps(INBOX)))
assert "lm: 'lm7.gz.wasm'," in gh and "github: true" in gh
SK = ('<!doctype html><html lang="ko"><head><meta charset="utf-8">'
      '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
      '<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}'
      'body{margin:0;font:14px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>'
      '<script data-goatcounter="https://kangeunkim9.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>'
      f'<title>{PAGES["index.html"][1]}</title>' + seo('index.html') + '</head><body>')
assert gh.startswith('<title>옛한글 고소설 OCR</title>'); gh = gh.split('</title>', 1)[1].lstrip()   # 제목은 머리(head)에 넣는다
open(f'{H}/../index.html', 'w', encoding='utf-8').write(SK + gh + '</body></html>\n')
print('web/index.html', len(gh))
# 함께 고친 사람들 페이지
assert INBOX, 'inbox_url.txt가 없습니다'
open(f'{H}/../contributors.html', 'w', encoding='utf-8').write(add_seo('contributors.html', open(f'{H}/contributors.src.html', encoding='utf-8').read().replace('__INBOX__', INBOX)))
print('web/contributors.html')
# 한자 자동 병기 쪽 (판독기의 띄어쓴 글을 새 창에서 받는다)
open(f'{H}/../hanja.html', 'w', encoding='utf-8').write(add_seo('hanja.html', open(f'{H}/hanja.src.html', encoding='utf-8').read()))
print('web/hanja.html')
# 판독기 안내 쪽(어떻게 읽나·정확도·자료와 저장). 첫 화면 머리의 '판독기 안내'에서 연다
open(f'{H}/../about.html', 'w', encoding='utf-8').write(add_seo('about.html', open(f'{H}/about.src.html', encoding='utf-8').read()))
print('web/about.html')
# 검색 엔진에 쪽 목록을 알려 주는 파일
open(f'{H}/../sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'  <url><loc>{SITE}{v[0]}</loc></url>\n' for v in PAGES.values()) + '</urlset>\n')
# 미리 판독한 책 목록 (Colab 대량 판독 결과 .json을 web/pre에 넣으면 '고칠 면 하나 받기'가 엔진 없이 바로 띄운다)
import glob, re
P = f'{H}/../pre'
if os.path.isdir(P):
    books, model = {}, ''
    for f in sorted(glob.glob(P + '/*.json')):
        if f.endswith('/index.json'): continue
        d = json.load(open(f, encoding='utf-8'))
        books[os.path.basename(f)[:-5]] = {'pages': len({q['no'] for q in d['pages']}), 'ok': sum(q['status'] == 'ok' for q in d['pages'])}
        m = re.search(r'v(\d+)', d.get('model', '')); model = (m.group(1) + '차') if m else d.get('model', '')
    json.dump({'model': model, 'books': books}, open(P + '/index.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('web/pre/index.json', len(books), '권')

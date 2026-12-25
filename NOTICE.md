# 이용 조건과 출처

## 1. 프로그램 코드 (CC BY-NC 4.0)
저작권은 김강은·류선희·이신영(성균관대학교 국어국문학과 고전소설 연구실)에게 있습니다. 코드는 [크리에이티브 커먼즈 저작자표시-비영리 4.0 국제 라이선스(CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.ko)로 공개합니다. 저작자를 밝히면 비영리 목적으로 쓰고 고치고 나눌 수 있고, 상업적으로 쓰려면 먼저 허락을 받아야 합니다. 원문은 `LICENSE`에 있습니다. 2026년 12월 7일 이전에 받은 판에는 MIT 라이선스가 적용됩니다.

## 2. 학습된 모델 파일 (CC BY-NC 4.0)
아래 파일은 이용 조건이 있는 자료로 학습해 만들었습니다. [크리에이티브 커먼즈 저작자표시-비영리 4.0 국제 라이선스(CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.ko)로 공개합니다. 저작자(김강은·류선희·이신영, 옛한글 고소설 OCR)와 아래 3의 원자료 출처를 밝히면 비영리 목적으로 쓰고 고치고 나눌 수 있습니다. 상업적으로 쓰려면 저작자와 각 원자료 제공 기관에 먼저 허락을 받아야 합니다.

- 판독 모델 `web/model_v*_*.wasm`, `web/charset_v*.json`
- 언어 모델 `web/lm7.gz.wasm`
- 띄어쓰기 모델 `web/spacer.wasm`, `web/spacer_vocab.json`
- 한자 병기 사전 `web/hj_dict.json`(표기와 한자의 짝, 빈도로 고른 것. 원문 문장은 들어 있지 않습니다)
- 미리 판독한 결과 `web/pre/`

## 3. 원자료 출처
- 원문 사진: 위키미디어 공용(Wikimedia Commons)에 공개된 국립중앙도서관 소장본
- 국립국어원 「국어 역사 자료 말뭉치 2023」(KOHICO): 판독 모델의 학습용 정답, 언어 모델, 띄어쓰기 모델. 전사문과 그것을 행에 맞춘 정답 파일은 이 저장소에 넣지 않습니다.
- AI 허브(aihub.or.kr) 「옛한글 문자인식(OCR) 인공지능 학습용 데이터」: 판독 모델 학습, 언어 모델. 원본 데이터는 재배포할 수 없어 저장소에 넣지 않고 변환 코드만 둡니다. 이 데이터는 비상업적 연구·개발에만 쓸 수 있습니다.
- 한국학중앙연구원 장서각 원문 텍스트(소장 필사본 17종: 국문장편소설·번역소설·실기·궁중 기록 등)의 '표기(漢字)' 병기: 한자 병기 사전.
- 국립국어원 21세기 세종계획 역사 말뭉치(번역소설 교주본 등): 한자 병기 사전. 같은 말뭉치의 고소설 전사문: 띄어쓰기 모델 학습(1.1.0부터), 언어 모델(1.1.0부터). 고소설 16종(양산백전·제마무전·징세비태록·김원전·설인귀전·소대성전(경판 16장본)·신미록·조웅전(경판 30장본)·흥부전·유충열전·이대봉전·심청전(가람본)·토긔젼(가람본)·별주부전(국립중앙도서관본)·무목왕정충록·쌍천기봉) 전사: 판독 모델 학습, 언어 모델. 전사문은 저장소에 넣지 않습니다.
- 한국학중앙연구원 장서각 국문장편소설 전사문: 띄어쓰기 모델 학습. 장서각 필사본 전사: 판독 모델 학습, 언어 모델. 전사문은 저장소에 넣지 않습니다.
- 위키문헌 [옛한글 문헌 전자화 프로젝트](https://ko.wikisource.org/wiki/위키문헌:옛한글_문헌_전자화_프로젝트)의 필사본 전사문(CC BY-SA 4.0, 효우창선록·허인전·산곤륜전·반씨전·이한림전·임진록·곽해룡전·정을선전·정진사전·홍계월전·숙영낭자전·양주봉전·제마무전·수궁전·이진사전·유문성전·주부전·둑겁젼·소한림전)과 원문 사진(대부분 국립한글박물관 소장): 판독 모델 학습(1.1.0부터)과 언어 모델(1.1.0부터).
- 삼국지 필사본(국립중앙도서관 소장, 1871) 원문 사진(위키미디어 공용)과 「국어 역사 자료 말뭉치 2023」 전사문: 판독 모델 학습(1.1.0부터).

## 4. 함께 쓰는 프로그램
- ONNX Runtime Web (Microsoft, MIT 라이선스): 브라우저에서 모델을 실행합니다(`web/vendor/ort-*/`, `web/ort-wasm-simd.wasm`).
- NDLOCR-Lite (일본 국립국회도서관, CC BY 4.0): 필사본 행 찾기에 레이아웃 모델(DEIMv2)을 그대로 씁니다(`web/ndl_layout_*.wasm`). 이 모델에는 Meta의 DINOv3 라이선스도 함께 적용됩니다. 원문 라이선스는 `web/licenses/`에 있습니다.
- 국립국어원 우리말샘 (CC BY-SA 2.0 KR): 한자 병기 쪽에서 후보 한자어의 낱말 뜻풀이를 보여 주려고, 한자 병기 사전의 한자어를 우리말샘 오픈 API의 원어 찾기로 조회해 뜻풀이를 3개까지 모았습니다(`web/hj_gloss.json`, 160자 넘는 풀이는 줄임). 이 파일은 우리말샘과 같은 CC BY-SA 2.0 KR 조건을 따릅니다. 출처: 국립국어원 우리말샘 https://opendict.korean.go.kr
- [libhangul](https://github.com/libhangul/libhangul) 한자 사전 `hanja.txt` (최환진, BSD-3): 한자 병기 쪽에서 후보 한자의 글자 뜻과 음(훈음)을 보여 주려고 한 글자 항목만 뽑았습니다(`web/hj_hun.json`). 4~8글자 한자어(성어)와 두 글자 한자어는 성어 사전과 네 글자 말 후보를 만드는 데 썼습니다(`web/hj_sy.json`, 우리말샘 표제어와 함께). 원문 라이선스는 `web/licenses/libhangul_hanja_BSD-3.txt`에 있습니다.
- Noto Serif CJK KR (본명조, Adobe·Google, SIL OFL 1.1): 판독문·띄어쓴 글·한자 병기의 옛한글을 어느 환경에서나 같은 모양으로 보이려고 한글·옛한글 자모만 뽑은 글꼴(`web/oldhangul.woff2`)을 둡니다. 원문 라이선스는 `web/licenses/NotoSerifCJK_OFL.txt`에 있습니다.
- Noto Sans CJK KR (Adobe·Google, SIL OFL 1.1): 폰 검토 앱이 불러 쓰는 한글·옛한글 글꼴(`web/oldhangul_sans.woff2`). 원문 라이선스는 `web/licenses/NotoSansCJK_OFL.txt`에 있습니다.
- OpenOCR SVTRv2 (Topdu/OpenOCR, Apache-2.0): 지금 판독 모델(1.2.0, `web/model_vsvtrp15_*.wasm`)의 구조와 처음 가중치입니다. 위 자료로 다시 학습했습니다. 원문 라이선스는 `web/licenses/OpenOCR_LICENSE.txt`에 있습니다.
- PDF.js (Mozilla, Apache-2.0): PDF를 브라우저에서 펼칩니다(`web/vendor/pdfjs-3.11.174/`). 원문 라이선스는 `web/licenses/PDFjs_LICENSE.txt`에 있습니다.
- Pretendard (길형진, SIL OFL 1.1)와 IBM Plex Mono (IBM, SIL OFL 1.1): 화면 글꼴(`web/vendor/pretendard/`, `web/vendor/plexmono/`). 원문 라이선스는 `web/licenses/`에 있습니다.
- GoatCounter: 쿠키 없는 익명 이용 통계.

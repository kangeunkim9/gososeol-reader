// 검증 작품 정답 검토 웹 앱(Google Apps Script). 폰에서 정답 의심 자리를 행 그림과 함께 보고 고른다.
// 읽는 것: 드라이브 '고소설_판독기/8_검증용_작품/정답_검토_목록.json'과 '정답_검토_그림/' (Colab의 gt_review_export.py가 만듦)
// 쓰는 것: 같은 폴더의 '정답_검토_결과.json' (Colab 검토 창 gt_review.py와 같은 파일, 같은 꼴)
// 배포: 실행 계정 '나'. 주인용은 액세스 '나만', 다른 검토자용은 '모든 사용자'로 따로 배포하되 같은 버전을 써도 된다.
// 정답 검토(원문 그림·정답)는 접속한 사람이 스크립트 주인과 같은 계정일 때만 열린다. 다른 사람(또는 계정을 알 수 없는 사람)에게는
// 한자 병기 검토만 열린다. 계정을 알 수 없으면 주인이 아닌 것으로 본다(닫힌 쪽이 기본). 예전처럼 코드의 스위치를 바꿔 배포할 필요가 없다(12월 21일).
const isOwner_ = () => {
  const me = Session.getEffectiveUser().getEmail(), who = Session.getActiveUser().getEmail();
  return !!me && !!who && me === who;
};
const ownerOnly_ = () => { if (!isOwner_()) throw new Error('정답 검토는 저장소 주인만 열 수 있어요'); };

const ROOT_NAMES = ['고소설_판독기', '방각본_판독기'];   // 2026-12-20에 이름을 바꿈. 예전 이름도 찾는다
const nfc = s => String(s).normalize('NFC');

// 주소 끝에 ?m=hanja를 붙이면 한자 병기 검토(표기마다 단다/안 단다)를 연다
function doGet(e) {
  const hj = (e && e.parameter && e.parameter.m === 'hanja') || !isOwner_();
  return HtmlService.createHtmlOutputFromFile(hj ? 'hanja' : 'index')
    .setTitle(hj ? '한자 병기 검토' : '정답 검토')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1');
}

function rootsIter_() { for (const n of ROOT_NAMES){ const it = DriveApp.getFoldersByName(n); if (it.hasNext()) return it; } return DriveApp.getFoldersByName(ROOT_NAMES[0]); }
function folder_() {
  const roots = rootsIter_();
  while (roots.hasNext()) {
    const subs = roots.next().getFolders();
    while (subs.hasNext()) {
      const f = subs.next();
      if (nfc(f.getName()).startsWith('8_')) return f;
    }
  }
  throw new Error('드라이브에서 고소설_판독기/8_검증용_작품 폴더를 찾지 못했어요');
}

function sub_(parent, name) {
  const it = parent.getFolders();
  while (it.hasNext()) { const f = it.next(); if (nfc(f.getName()) === name) return f; }
  return null;
}

function file_(parent, name) {
  const it = parent.getFiles();
  while (it.hasNext()) { const f = it.next(); if (nfc(f.getName()) === name) return f; }
  return null;
}

// 목록과 지금까지 고른 것
function getData() {
  ownerOnly_();
  const vd = folder_();
  const lf = file_(vd, '정답_검토_목록.json');
  if (!lf) throw new Error('정답_검토_목록.json이 없어요. Colab에서 gt_review_export.py를 먼저 돌려 주세요.');
  const items = JSON.parse(lf.getBlob().getDataAsString('UTF-8'));
  const rf = file_(vd, '정답_검토_결과.json');
  const res = rf ? JSON.parse(rf.getBlob().getDataAsString('UTF-8')) : {};
  const done = {};
  Object.keys(res).forEach(k => { done[k] = { c: res[k]['고른 것'], fix: res[k]['고칠 글'] || '' }; });
  return { items: items, done: done };
}

// 행 그림 하나(data URL)
function getImage(name) {
  ownerOnly_();
  if (!name) return '';
  const d = sub_(folder_(), '정답_검토_그림');
  const f = d && file_(d, name);
  if (!f) return '';
  return 'data:image/jpeg;base64,' + Utilities.base64Encode(f.getBlob().getBytes());
}

// 고른 것 저장. choice가 빈 값이면 지운다(되돌리기)
function save(item, choice, fix) {
  ownerOnly_();
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const vd = folder_();
    let rf = file_(vd, '정답_검토_결과.json');
    const res = rf ? JSON.parse(rf.getBlob().getDataAsString('UTF-8')) : {};
    if (!choice) delete res[item.rid];
    else {
      const rec = {};
      Object.keys(item).forEach(k => { if (!['id', 'rid', 'img', '다시 읽음'].includes(k)) rec[k] = item[k]; });
      rec['고른 것'] = choice;
      rec['고칠 글'] = (choice === '판독 맞음' || choice === '둘 다 틀림') ? (fix || '') : '';   // 판독 맞음·둘 다 틀림 = 정답을 고쳐야 함(둘 다 틀림은 손으로 쓴 글로)
      res[item.rid] = rec;
    }
    const txt = JSON.stringify(res, null, 0);
    if (rf) rf.setContent(txt); else vd.createFile('정답_검토_결과.json', txt, 'application/json');
    return Object.keys(res).length;
  } finally {
    lock.releaseLock();
  }
}


// ---- 한자 병기 검토 ----
// 읽는 것: '고소설_판독기/기록/한자병기_검토_목록.json' [{id, work, form, n, ctx, sugg:[한자...]}]
// 쓰는 것: 같은 폴더 '한자병기_검토_결과.json' {id: {work, form, c: '단다'|'안 단다'|'모름', hz, fix(제안과 다른 한자로 고쳤으면 true)}}
//   저장소 주인이 아닌 검토자는 이름을 적고, 결과는 '한자병기_검토_결과_<이름>.json'에 따로 쌓인다(판정이 섞이거나 덮이지 않게)
function recDir_() {
  const roots = rootsIter_();
  while (roots.hasNext()) { const f = sub_(roots.next(), '기록'); if (f) return f; }
  throw new Error('드라이브에서 고소설_판독기/기록 폴더를 찾지 못했어요');
}
function resName_(who) {
  if (isOwner_()) return '한자병기_검토_결과.json';
  const w = nfc(who || '').replace(/[^0-9A-Za-z가-힣_-]/g, '').slice(0, 20);
  if (!w) throw new Error('검토자 이름을 적어 주세요');
  return '한자병기_검토_결과_' + w + '.json';
}
function getHanja(who) {
  const owner = isOwner_();
  const d = recDir_(), lf = file_(d, '한자병기_검토_목록.json');
  if (!lf) throw new Error('한자병기_검토_목록.json이 없어요');
  const items = JSON.parse(lf.getBlob().getDataAsString('UTF-8'));
  if (!owner && !who) return { owner, items, done: {} };
  const rf = file_(d, resName_(who));
  return { owner, items, done: rf ? JSON.parse(rf.getBlob().getDataAsString('UTF-8')) : {} };
}
function saveHanja(item, choice, hz, who) {
  const lock = LockService.getScriptLock(); lock.waitLock(20000);
  try {
    const d = recDir_(), name = resName_(who); const rf = file_(d, name);
    const res = rf ? JSON.parse(rf.getBlob().getDataAsString('UTF-8')) : {};
    if (!choice) delete res[item.id];
    else {
      const h = choice === '단다' ? (hz || '') : '';
      res[item.id] = { work: item.work, form: item.form, c: choice, hz: h };
      if (h && !(item.sugg || []).includes(h)) res[item.id].fix = true;   // 제안된 한자가 틀려 검토자가 고쳐 쓴 것
    }
    const txt = JSON.stringify(res);
    if (rf) rf.setContent(txt); else d.createFile(name, txt, 'application/json');
    return Object.keys(res).length;
  } finally { lock.releaseLock(); }
}

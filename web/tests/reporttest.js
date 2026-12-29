// '문제 알리기'에 보던 면 사진·붙인 캡처가 실리는지 보는 시험(창구로는 보내지 않고 가로챈다)
//   cd web/src && python3 build.py && cd ../tests && node reporttest.js
const {chromium}=require('playwright'); const http=require('http'), fs=require('fs'), path=require('path');
const ROOT=path.join(__dirname,'..'), ORT=process.env.ORT_DIR, PORT=+process.env.PORT||8778;
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.wasm':'application/wasm','.json':'application/json','.jpg':'image/jpeg'};
const srv=http.createServer((q,r)=>{ let u=decodeURIComponent(q.url.split('?')[0]); if(u.endsWith('/')) u+='index.html'; const f=path.join(ROOT,u);
  if(!f.startsWith(ROOT)||!fs.existsSync(f)){ r.writeHead(404); return r.end(); } r.writeHead(200,{'content-type':types[path.extname(f)]||'application/octet-stream'}); fs.createReadStream(f).pipe(r); });
srv.listen(PORT, async()=>{
  let ok=false; const b=await chromium.launch();
  try {
    const p=await b.newPage({viewport:{width:1300,height:900}}); const errs=[]; let sent=null;
    p.on('pageerror',e=>errs.push(e.message));
    if (ORT) await p.route(/cdn\.jsdelivr\.net\/npm\/onnxruntime-web@[^/]+\/dist\/(.*)$/, r=>{ const f=path.join(ORT, r.request().url().split('/dist/')[1].split('?')[0]); fs.existsSync(f)? r.fulfill({path:f, contentType:f.endsWith('.wasm')?'application/wasm':'text/javascript'}) : r.abort(); });
    await p.route(/goatcounter|gc\.zgo/, r=>r.abort());
    await p.route(/script\.google/, r=>{ if (r.request().method()==='POST'){ sent=JSON.parse(r.request().postData()); return r.fulfill({contentType:'application/json', body:'{"ok":true,"id":"t"}'}); } r.fulfill({contentType:'application/json', body:'{"ok":true,"counts":{},"contributors":[]}'}); });
    await p.goto(`http://localhost:${PORT}/?sample=${process.env.SAMPLE||0}`); await p.waitForTimeout(1500);
    await p.evaluate(()=>{ if (!CFG.inbox) CFG.inbox='https://script.google.com/macros/s/test/exec'; });
    await p.click('#trySample');
    await p.waitForFunction(()=>state.pages.length && state.pages[0].lines.length && state.pages[0].cols.length, null, {timeout:300000});
    await p.click('#reportOpen'); await p.fill('#reportText','시험: 행이 이상하게 나뉘어요');
    await p.check('#reportPage');
    await p.evaluate(async()=>{ const c=document.createElement('canvas'); c.width=300; c.height=200; c.getContext('2d').fillRect(10,10,50,50); const bl=await new Promise(r=>c.toBlob(r,'image/png')); await reportShot(bl); });
    await p.screenshot({path:'/tmp/report_panel.png', clip:await p.evaluate(()=>{const r=$('reportPanel').getBoundingClientRect();return {x:r.x,y:r.y+scrollY,width:r.width,height:r.height};}), fullPage:true});
    await p.click('#reportSend'); await p.waitForTimeout(1500);
    const jp=s=>s && Buffer.from(s,'base64').slice(0,2).toString('hex')==='ffd8';
    const done=await p.evaluate(()=>!$('reportDone').hidden && $('reportDone').textContent); console.log('done:',done); console.log(JSON.stringify({text:sent&&sent.text, page:sent&&jp(sent.pageImage), pageKB:sent&&sent.pageImage&&Math.round(sent.pageImage.length*.75/1024), pageText:sent&&(sent.pageText||'').slice(0,40), shot:sent&&jp(sent.shot), shown:await p.evaluate(()=>!$('reportPanel').hidden)}));
    if (sent&&sent.pageImage) fs.writeFileSync('/tmp/report_page.jpg', Buffer.from(sent.pageImage,'base64'));
    if (errs.length) console.log('페이지 오류:', errs.slice(0,5));
    ok = done && sent && jp(sent.pageImage) && jp(sent.shot) && sent.pageText && !errs.length;
  } catch(e){ console.log('실패:', e.message); }
  console.log(ok ? '통과' : '실패'); await b.close(); srv.close(); process.exit(ok?0:1);
});

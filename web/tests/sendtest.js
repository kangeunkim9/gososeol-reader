// 학습용으로 보내기가 뒤에서 되는지 시험: 창구는 흉내만 낸다(진짜 창구로는 보내지 않음)
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');const root=path.join(__dirname,'..');
const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.wasm':'application/wasm','.json':'application/json','.jpg':'image/jpeg','.woff2':'font/woff2'};
const s=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);if(u.endsWith('/'))u+='index.html';const f=path.join(root,u);if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r);}).listen(8788,async()=>{
  let bad=0; const ok=(c,m,x)=>{ console.log(c?'통과':'실패',m,x||''); if(!c) bad++; };
  const b=await chromium.launch(), c=await b.newContext({viewport:{width:1366,height:700}}); let mode='slow', got=[];
  await c.route(/goatcounter|gc\.zgo/,r=>r.abort());
  await c.route(/script\.google|script\.googleusercontent/,async r=>{ if(r.request().method()!=='POST') return r.fulfill({json:{ok:true,total:1,counts:{}}});
    const d=JSON.parse(r.request().postData()); if(mode==='fail') return r.abort(); if(mode==='big') return r.fulfill({json:{ok:false,error:'too_large'}});
    if(mode==='hang') return; await new Promise(z=>setTimeout(z,2500)); got.push(d); return r.fulfill({json:{ok:true,id:'x'}}).catch(()=>{}); });
  const open=async()=>{ const p=await c.newPage(); p.on('pageerror',e=>ok(false,'오류 '+e.message)); await p.goto('http://localhost:8788/?cpu'); await p.waitForTimeout(1200); await p.evaluate(()=>{ if(!CFG.inbox) CFG.inbox='https://script.google.com/macros/s/test/exec'; }); return p; };
  const ready=(p,no)=>p.evaluate(async no=>{ const P=state.pages[0]; P.sample=false; P.no=no; P.status='ok'; state.fileKey='t'; state.name='시험'; state.running=false; P.full=P.full||await (await fetch(P.url)).blob(); setView('work'); renderAll(); },no);
  const st=p=>p.evaluate(async()=>({btn:$('sendTrain').textContent,dis:$('sendTrain').disabled,hint:$('trainHint').textContent,left:(await OUTBOX.keys()).length,sending:SENDING}));
  let p=await open(); await ready(p,3); await p.click('#sendTrain'); await p.waitForTimeout(600); let v=await st(p);
  ok(v.dis && /기다리지 않아도/.test(v.hint) && v.left===1 && v.sending===0,'누르자마자 기다리지 않아도 된다고 알림',JSON.stringify(v)); await p.screenshot({path:'/tmp/send.png'});
  await p.waitForTimeout(3000); v=await st(p); ok(!v.dis && /보냈습니다/.test(v.hint) && v.left===0 && got.length===1 && got[0].page===3 && got[0].image.length>1000,'다 보내면 상자가 비고 보냈다고 알림',JSON.stringify(v));
  mode='hang'; await ready(p,4); await p.click('#sendTrain'); await p.waitForTimeout(500);
  mode='slow'; let q=await open(); await q.waitForTimeout(5000); ok(got.length===1,'다른 창이 보내는 중인 면은 겹쳐 보내지 않음'); await q.close();
  await p.close({runBeforeUnload:false}); p=await open(); await p.waitForTimeout(7500); v=await st(p); ok(got.length===2 && got[1].page===4 && v.left===0,'창을 닫아도 다음에 열 때 마저 보냄',got.map(d=>d.page).join());
  mode='fail'; await ready(p,5); await p.click('#sendTrain'); await p.waitForTimeout(900); v=await st(p); ok(!v.dis && /다시 보내요/.test(v.hint) && v.left===1,'끊기면 남겨 두고 알림',v.hint);
  mode='slow'; await p.click('#sendTrain'); await p.waitForTimeout(3300); v=await st(p); ok(v.left===0 && got.length===3,'다시 누르면 보냄');
  mode='big'; await ready(p,6); await p.click('#sendTrain'); await p.waitForTimeout(900); v=await st(p); ok(v.left===0 && /너무 큽니다/.test(v.hint),'받지 못할 것은 남기지 않음',v.hint);
  await b.close(); s.close(); process.exit(bad?1:0); });

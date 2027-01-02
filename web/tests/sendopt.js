// 책을 한 면씩 넘길 때 학습용으로 저절로 보내지 않는지 시험(2027-01-02). 창구는 흉내만 낸다
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');const root=path.join(__dirname,'..');
const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.wasm':'application/wasm','.json':'application/json','.jpg':'image/jpeg','.woff2':'font/woff2'};
const s=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);if(u.endsWith('/'))u+='index.html';const f=path.join(root,u);if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r);}).listen(8789,async()=>{
  let bad=0; const ok=(c,m,x)=>{ console.log(c?'통과':'실패',m,x||''); if(!c) bad++; };
  const b=await chromium.launch(), c=await b.newContext({viewport:{width:1366,height:800}}); let got=[];
  await c.route(/goatcounter|gc\.zgo/,r=>r.abort());
  await c.route(/script\.google|script\.googleusercontent/,async r=>{ if(r.request().method()!=='POST') return r.fulfill({json:{ok:true,total:1,counts:{}}}); got.push(JSON.parse(r.request().postData()).page); return r.fulfill({json:{ok:true,id:'x'}}); });
  const p=await c.newPage(); p.on('pageerror',e=>ok(false,'오류 '+e.message)); await p.goto('http://localhost:8789/?cpu'); await p.waitForTimeout(1500);
  // 예시 면을 여러 쪽짜리 책처럼 꾸민다
  await p.evaluate(async()=>{ if(!CFG.inbox) CFG.inbox='https://script.google.com/macros/s/test/exec'; const P=state.pages[0]; P.full=P.full||await (await fetch(P.url)).blob();
    state.pages=[1,2,3,4,5].map(n=>({...P, no:n, sample:false, status:'ok', checked:false, lines:P.lines.map(l=>({...l,text:l.orig}))})); state.cur=0; state.fileKey='t'; state.name='시험'; state.running=false; state.step={next:6,last:5,want:false}; setView('work'); renderAll(); });
  const v=()=>p.evaluate(()=>({cur:state.cur,auto:$('stepSend').checked,btn:!$('stepSendBtn').hidden,ask:!$('sendAsk').hidden,txt:$('sendAskTxt').textContent,err:state.pages.map(x=>x._sendErr||'').join('')}));
  const next=async()=>{ await p.click('#stepNext'); await p.waitForTimeout(900); return v(); };
  let x=await v(); ok(!x.auto&&x.btn&&!x.ask,'처음에는 꺼져 있고 보내기 단추가 따로 있음',JSON.stringify(x));
  x=await next(); ok(x.cur===1&&got.length===0&&!x.ask,'고치지 않고 넘기면 보내지도 묻지도 않음');
  await p.evaluate(()=>{ const l=state.pages[1].lines[1]; l.text='가'+l.text.slice(1); renderAll(); });
  x=await next(); ok(x.cur===2&&got.length===0&&x.ask&&/2쪽/.test(x.txt),'고친 면을 넘기면 보내지 않고 한 번 물어봄',x.txt); await p.screenshot({path:'/tmp/sendopt.png'});
  await p.setViewportSize({width:390,height:800}); await p.waitForTimeout(300); await p.screenshot({path:'/tmp/sendopt_m.png'}); ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'좁은 화면에서 옆으로 넘치지 않음'); await p.setViewportSize({width:1366,height:800});
  await p.click('#sendAskYes'); await p.waitForTimeout(1200); x=await v(); ok(got.join()==='2'&&!x.ask,'보내기를 누르면 물어본 그 면만 감',got.join());
  await p.evaluate(()=>{ const l=state.pages[2].lines[1]; l.text='나'+l.text.slice(1); renderAll(); });
  await p.click('#stepSendBtn'); await p.waitForTimeout(1200); ok(got.join()==='2,3','보내기 단추로 지금 면만 보냄',got.join());
  x=await next(); ok(x.cur===3&&!x.ask&&got.length===2,'다시 묻지 않음');
  await p.check('#stepSend'); x=await v(); ok(!x.btn,'저절로 보내기를 켜면 보내기 단추는 숨음'); await next(); await p.waitForTimeout(600); ok(got.join()==='2,3,4','켜면 넘어갈 때 보냄',got.join());
  await p.reload(); await p.waitForTimeout(1200); ok((await v()).auto,'켠 것을 기억함');
  await b.close(); s.close(); process.exit(bad?1:0); });

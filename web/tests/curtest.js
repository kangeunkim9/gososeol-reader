// 커서가 있는 글자를 원문 사진에 표시하는지 확인한다.  node curtest.js [이미지] [필사본이면 pilsa]   (SHOT=폴더면 글자마다 오린 그림을 남긴다)
const {chromium}=require('playwright'); const http=require('http'), fs=require('fs'), path=require('path');
const root=path.join(__dirname,'..'), img=process.argv[2], kind=process.argv[3]||'', SHOT=process.env.SHOT;
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript','.wasm':'application/wasm','.json':'application/json','.jpg':'image/jpeg','.woff2':'font/woff2'};
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]); if(u.endsWith('/'))u+='index.html'; const f=path.join(root,u); if(!fs.existsSync(f)){r.writeHead(404);return r.end();} r.writeHead(200,{'content-type':types[path.extname(f)]||'application/octet-stream'}); fs.createReadStream(f).pipe(r);}).listen(8785, async()=>{
  const b=await chromium.launch(); const p=await b.newPage({viewport:{width:1400,height:1000}}); let bad=0; const ck=(n,v)=>{ console.log(v?'통과':'실패',n); if(!v) bad++; };
  p.on('pageerror',e=>{ console.log('pageerror',e.message); bad++; }); p.on('console',m=>{ if (/커서 표시/.test(m.text())){ console.log(m.text()); bad++; } });
  await p.route(/goatcounter|gc\.zgo|script\.google/, r=>r.abort());
  await p.goto('http://localhost:8785/?cpu&sample='+(process.env.SAMPLE||0)+''); await p.waitForTimeout(1500);
  if (img){ if (kind) await p.evaluate(()=>{ const r=document.querySelector('input[name=kind][value=pilsa]'); r.checked=true; r.dispatchEvent(new Event('change')); });
    await p.setInputFiles('#file', img); await p.waitForTimeout(1500); if (!(await p.evaluate(()=>state.running))) await p.click('#go').catch(()=>{}); }
  else await p.click('#trySample');
  await p.waitForFunction(()=>state.running,null,{timeout:60000}).catch(()=>{});
  await p.waitForFunction(()=>!state.running && state.pages.length>0 && state.pages[0].lines.length,null,{timeout:600000}); await p.waitForTimeout(1500);
  const n=await p.evaluate(()=>state.pages[0].lines.length); ck('글자 자리를 모든 행에 남김', await p.evaluate(()=>state.pages[0].lines.every(l=>l.at && toksOf(l.at.s).length===l.at.y.length)));
  await p.evaluate(()=>{ const B=document.getElementById('bench'); if (B.classList.contains('fold')) document.getElementById('foldBtn').click(); });
  const go=(k,i)=>p.evaluate(([k,i])=>{ const tx=document.querySelector(`#textBody .lines li[data-k="${k}"] .tx`), T=toksOf(state.pages[0].lines[k].text); focusLine(tx,T.slice(0,i).join('').length); return T[i]; },[k,i]);
  const at=()=>p.evaluate(()=>new Promise(r=>setTimeout(()=>{ const g=document.querySelector('.curch'); r(g?{at:g.dataset.at,hint:document.getElementById('boxHint').textContent,y:+g.querySelector('rect').getAttribute('y')}:null); },120)));
  await go(2,4); const a=await at(); ck('3행 5번째 '+JSON.stringify(a), a && a.at==='3/5' && a.hint==='3행 5번째 글자');
  await p.keyboard.press('ArrowRight'); const c=await at(); ck('오른쪽 화살표로 다음 글자', c && c.at==='3/6' && c.y>a.y);
  await p.keyboard.press('KeyR'); const d=await at(); ck('치는 중인 글자에 표시 '+d.at, d.at==='3/6'); await p.keyboard.press('KeyK'); await p.keyboard.press('KeyS'); const e=await at(); ck('조합 끝까지 같은 글자', e.at==='3/6');
  await p.keyboard.press('Backspace'); await p.keyboard.press('Backspace'); await p.keyboard.press('Backspace'); await p.keyboard.press('Backspace'); await at();
  const sp=await p.evaluate(()=>{ const tx=spTx(); if (!tx) return null; const P=state.pages[0], n0=toksOf(spLive(P)[0].L.text).filter(g=>!isWS(g)).length, T=toksOf(getT(tx)); let c=0,q=0; while (c<n0+3){ if (!isWS(T[q])) c++; q++; } while (isWS(T[q])) q++; focusLine(tx,T.slice(0,q).join('').length); return spLive(P)[1].k+1; });
  if (sp){ const f=await at(); ck('띄어쓴 글에서도 '+JSON.stringify(f), f && f.at===sp+'/4'); }
  if (SHOT){ const W=await p.evaluate(()=>state.pages[0].W); await p.evaluate(()=>{ document.querySelectorAll('.facs [data-k]').forEach(r=>r.style.display='none'); });
    const out=[]; for (let k=1;k<n && out.length<6;k+=Math.max(1,Math.floor(n/6))){ const m=await p.evaluate(k=>{ // 한 행의 모든 글자 상자를 한꺼번에 그린다
        const svg=document.querySelector('.facs svg'), N=toksOf(state.pages[0].lines[k].text).length; return N; },k); const boxes=[];
      for (let i=0;i<m;i++){ const g=await go(k,i); await at(); boxes.push([g, await p.evaluate(()=>{ const r=document.querySelector('.curch rect'); return r?['x','y','width','height'].map(q=>+r.getAttribute(q)):null; })]); }
      out.push({k,boxes}); }
    fs.writeFileSync(path.join(SHOT,'boxes.json'), JSON.stringify({W,out}));
    const P=await p.evaluate(()=>{ const i=document.querySelector('.facs img'), c=document.createElement('canvas'); c.width=i.naturalWidth; c.height=i.naturalHeight; c.getContext('2d').drawImage(i,0,0); return c.toDataURL('image/jpeg',.9); });
    fs.writeFileSync(path.join(SHOT,'page.jpg'), Buffer.from(P.split(',')[1],'base64')); await go(3,6); await at(); await p.screenshot({path:path.join(SHOT,'shot.png')}); }
  console.log(bad?'실패':'통과'); await b.close(); srv.close(); process.exit(bad?1:0);
});

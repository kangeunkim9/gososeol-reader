// 띄어쓰기 파일이 처음 두 번 끊겨도 스스로 다시 받아 띄어 쓰는지, 계속 끊기면 안내가 뜨고 단추로 되는지 보는 시험
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');const ROOT=path.join(__dirname,'..');
const T={'.html':'text/html; charset=utf-8','.js':'text/javascript','.woff2':'font/woff2','.json':'application/json','.jpg':'image/jpeg','.wasm':'application/wasm'};
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);if(u.endsWith('/'))u+='index.html';const f=path.join(ROOT,u);if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':T[path.extname(f)]||'application/octet-stream'});fs.createReadStream(f).pipe(r);}).listen(8796,async()=>{
 const b=await chromium.launch();let ok=true;
 for(const fail of [2,99]){const p=await (await b.newContext()).newPage();let n=0,lim=fail;await p.route(/goatcounter|gc\.zgo|script\.google/,r=>r.abort());await p.route(/spacer\.wasm/,r=>n++<lim?r.abort():r.continue());
  await p.addInitScript(()=>Object.defineProperty(navigator,'connection',{value:{saveData:true}}));   // 미리 받기를 꺼 두고 잰다
  await p.goto('http://localhost:8796/?sample=0');await p.waitForTimeout(800);
  const res=()=>p.evaluate(()=>{const P=state.pages[state.cur];return {done:!!P.spDone,err:P.spErr||'',st:document.querySelector('.spst')?.textContent,chk:document.querySelector('.spChk')?.hidden,t:spacedOf(P).slice(0,24)};});
  await p.evaluate(()=>{setView('work');const P=state.pages[0];P.sample=false;P.spDone=false;P.spAuto=null;P.lines.forEach(L=>{delete L.sp;delete L.spT;L.brk=false;});renderCurrent();});
  await p.waitForFunction(()=>!state.pages[0].spBusy&&(state.pages[0].spDone||state.pages[0].spErr),null,{timeout:60000});await p.waitForTimeout(200);let a=await res();console.log(fail,n,a);
  if(fail===2) ok=ok&&a.done&&!a.chk; else { ok=ok&&!a.done&&a.chk&&/자동 띄어쓰기/.test(a.st);lim=0;await p.click('.spRe');await p.waitForFunction(()=>state.pages[0].spDone,null,{timeout:60000});await p.waitForTimeout(200);a=await res();console.log('단추 뒤',a);ok=ok&&a.done&&!a.err&&!a.chk; } }
 console.log(ok?'통과':'실패');await b.close();srv.close();process.exit(ok?0:1);});

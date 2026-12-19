// The driving test (20261030j, a dashboard box since 20261030s, maintainer, 2026-10-29): a page opened from the pass box, from circular
// 28819 of 2019, in the notes overlay. English for a non-Italian browser with an IT pill on every block that has an
// Italian twin, and "For American drivers" in English only; Italian alone for an Italian browser.
// Run: node scripts/check_driving_test.js (UILANG=it-IT; SRC= another public_html).
const {JSDOM}=require(process.env.JSDOM||'/tmp/node_modules/jsdom'); const fs=require('fs');
const root=process.env.SRC||require('path').resolve(__dirname,'../public_html');
const LANG=process.env.UILANG||'en-US', IT=LANG.startsWith('it');
const key=n=>{const d=new Date(); d.setDate(d.getDate()+n); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');};
let html=fs.readFileSync(root+'/index.html','utf8').replace(/<script[^>]*src="app\.js[^>]*><\/script>/,'');
const dom=new JSDOM(html,{url:'https://patente.physyapps.com/',runScripts:'dangerously',pretendToBeVisual:true});
const w=dom.window; Object.defineProperty(w.navigator,'language',{value:LANG}); Object.defineProperty(w.navigator,'languages',{value:[LANG]});
w.localStorage.setItem('patente_level','3');
const good=[1,0,1,1,0,2,1,0,1,1,0,1,1,0,1];
w.localStorage.setItem('patente_exam_history',JSON.stringify(good.map((x,i)=>{const d=new Date(); d.setDate(d.getDate()-2-i); return {date:d.toISOString(),correct:30-x,total:30,wrong:x,pass:true,level:3,items:[]};})));
w.localStorage.setItem('patente_exam_date',key(-1));
w.localStorage.setItem('patente_pass_celebrated','1');
w.fetch=async(u)=>{const p=root+'/'+String(u).replace(/^https:\/\/patente\.physyapps\.com\//,'').replace(/\?.*$/,'');return{ok:true,status:200,json:async()=>JSON.parse(fs.readFileSync(p,'utf8')),text:async()=>fs.readFileSync(p,'utf8')}};
w.scrollTo=()=>{}; w.Element.prototype.scrollTo=function(){}; w.Element.prototype.scrollIntoView=function(){}; w.alert=()=>{};
w.matchMedia=()=>({matches:false,addEventListener(){},addListener(){}});
w.speechSynthesis={getVoices:()=>[],cancel(){},speak(){}}; w.SpeechSynthesisUtterance=class extends w.EventTarget{};
const s=w.document.createElement('script'); s.textContent=fs.readFileSync(root+'/app.js','utf8'); w.document.body.appendChild(s);
let fails=0; const ok=(c,m)=>{console.log((c?'ok  ':'FAIL')+' '+m); if(!c)fails++;};
const $=id=>w.document.getElementById(id);
setTimeout(()=>{
  w.italianoComplete=()=>true; w.renderDashboard();
  $('exam-date-box').querySelector('[data-ed=pass]').click();
  const dbox=$('dash-drivetest-box'), tbox=$('dash-topics-box');
  ok(dbox && dbox.tagName==='SECTION' && !dbox.closest('details') && dbox.querySelector(':scope > h2').textContent===(IT?'L’esame di guida':'The driving test') && dbox.nextElementSibling===w.document.querySelector('[data-i18n="next.summary"]').closest('details') && dbox.nextElementSibling.nextElementSibling===tbox,'the driving test section, a heading and its topics with no disclosure around them (20261105o), then the process, then the theory box');
  ok(!!dbox.querySelector('.dt-about > .drive-body') && !dbox.querySelector('.dt-about').open && !dbox.querySelector('.drive-body .topic-card'),'the page is inline in the box, in a closed disclosure under the topic tiles (20261105d)');
  ok(!$('exam-date-box').querySelector('[data-ed=drivetest]'),'the pass box no longer carries a link of its own');
  const body=dbox.querySelector('.drive-body'), txt=body.textContent;
  ok(!$('review-overlay') || $('review-overlay').classList.contains('hidden'),'no overlay opens');
  const heads=[...body.querySelectorAll('h3')].map(h=>h.textContent);
  const folds=[...body.querySelectorAll('details.dt-fold')];
  ok(folds.length===24 && folds.every(d=>!d.open && d.querySelector(':scope > summary h4') && d.children.length>1),'the 24 topic sections of Parts 1 to 3 fold (20261105e), closed, each with its text inside (20261103c): '+folds.map(d=>d.querySelector('h4')?.textContent).join(' | '));
  ok(heads.length===(IT?7:9),'six parts and the summary (20261031b), and the habits in English only: '+heads.join(' | '));
  ok(IT ? /circolare 28819/.test(txt) && /frenata di precisione/.test(txt) : /circular 28819/.test(txt) && /several moves/.test(txt),'the opening names the circular, and the maneuvers are there');
  ok(IT ? !/[a-z] the [a-z]/.test(txt) && !body.querySelector('.rb-it') : true,'an Italian browser sees no English and no pills');
  if(!IT){
    const lis=[...body.querySelectorAll('[data-rb]')];
    const withPill=lis.filter(e=>e.querySelector(':scope > .rb-it')).length;
    ok(withPill===177,'every block with an Italian twin carries an IT pill: '+withPill+' of '+lis.length);
    { const fear=lis.find(e=>/^Many learners dread driving on the autostrada/.test(e.textContent)), fp=fear&&fear.querySelector(':scope > .rb-it');
      if(fp) fp.click();
      const host=fear&&fear.closest('li');
      ok(!!fp && fear.classList.contains('li-cont') && host && /acceleration lane/.test(host.firstChild.textContent||host.textContent) && !heads.includes('If the autostrada frightens you') && /^Molti allievi hanno paura/.test(fp.nextElementSibling.textContent.trim()),'the autostrada-fear text is a second paragraph inside the autostrada bullet (20261031m), with its own pill'); }
    { const sum=lis.find(e=>/^The test has three parts, in order/.test(e.textContent)), sp=sum&&sum.querySelector(':scope > .rb-it');
      if(sp) sp.click();
      ok(!!sp && /^L'esame ha tre fasi, in ordine/.test(sp.nextElementSibling.textContent.trim()) && heads.indexOf('Summary')===6,'the summary (20261031b) comes before the American section, and its first point pairs with its Italian twin'); }
    { const car=lis.find(e=>/^The car\. You take the test in a car with dual controls/.test(e.textContent)), cp=car&&car.querySelector(':scope > .rb-it');
      if(cp) cp.click();
      ok(!!cp && /^L'auto\. Sostieni l'esame su un'auto con i doppi comandi/.test(cp.nextElementSibling.textContent.trim()),'the test car paragraph (20261031f) pairs with its Italian twin'); }
    const permit=lis.find(e=>/residence permit/.test(e.textContent)), pp=permit&&permit.querySelector(':scope > .rb-it');
    if(pp) pp.click();
    ok(!!pp && /permesso di\s+soggiorno in corso di validità/.test(pp.nextElementSibling.textContent) && /41095/.test(permit.innerHTML),'the residence permit paragraph (20261031a) cites 41095 and its pill opens its own Italian twin');
    const habits=heads.indexOf('For American drivers');
    ok(habits===7 && (body.innerHTML.slice(body.innerHTML.indexOf('For American drivers'),body.innerHTML.indexOf('Directions the examiner gives')).match(/<li/g)||[]).length===4 && !/STOP sign/.test(body.innerHTML.slice(body.innerHTML.indexOf('For American drivers'),body.innerHTML.indexOf('Directions the examiner gives'))) && !/parallel parking[\s\S]*rb-it/.test(body.innerHTML.slice(body.innerHTML.indexOf('For American drivers'))),'the American section closes the page with its four points (20261102z) and no pill');
    { const dh=heads.indexOf('Directions the examiner gives');
      const sp=[...body.querySelectorAll('.dt-speak')], said=[];
      w.speakItalian=t=>said.push(t);
      const accosti=sp.find(b=>b.dataset.speak==='Accosti a destra.'); if(accosti) accosti.click();
      const tail=body.innerHTML.slice(body.innerHTML.indexOf('Directions the examiner gives'));
      ok(dh===8 && sp.length===53 && !/rb-it/.test(tail) && said[0]==='Accosti a destra.','the examiner\'s directions (20261031e): last, 53 lines each with a 🔊 that reads its Italian, and no pill'); }
    const first=body.querySelector('.rb-it'); first.click();
    ok(/circolare 28819/.test(first.nextElementSibling.textContent),'the first pill opens its own Italian twin');
    ok(['Reversing (retromarcia)','Turning around (inversione di marcia)','Parking (parcheggio)','Stopping at a given point (frenata di precisione)'].every(h=>[...body.querySelectorAll('h4')].some(e=>e.textContent===h)) && /a pettine/.test(txt) && /a spina di pesce/.test(txt),'each maneuver carries the Italian name the examiner uses (20261030n)');
    const rev=[...lis].find(e=>/^Turn your head/.test(e.textContent));
    ok(rev && /Gira la testa/.test(rev.querySelector('.rb-itxt').textContent),'a step deep in the page pairs with its own twin');
  }
  console.log(fails?`${fails} FAILED`:'all passed'); process.exit(fails?1:0);
},2500);

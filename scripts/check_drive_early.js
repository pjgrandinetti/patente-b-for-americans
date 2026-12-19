// The road test before the theory pass (20261105u, maintainer, 2026-12-19): hidden by default; a Settings switch shows
// the practice below the theory topics with nothing else moved; and "I have already passed the written test" records a
// pass made elsewhere, with no congratulation, no journey and no confetti, which Change my answer undoes.
// Run: node scripts/check_drive_early.js (UILANG=it-IT; SRC= another public_html).
const {JSDOM}=require(process.env.JSDOM||'/tmp/node_modules/jsdom'); const fs=require('fs');
const root=process.env.SRC||require('path').resolve(__dirname,'../public_html');
const LANG=process.env.UILANG||'en-US', IT=LANG.startsWith('it');
let html=fs.readFileSync(root+'/index.html','utf8').replace(/<script[^>]*src="app\.js[^>]*><\/script>/,'');
const dom=new JSDOM(html,{url:'https://patente.physyapps.com/',runScripts:'dangerously',pretendToBeVisual:true});
const w=dom.window; Object.defineProperty(w.navigator,'language',{value:LANG}); Object.defineProperty(w.navigator,'languages',{value:[LANG]});
w.fetch=async(u)=>{const p=root+'/'+String(u).replace(/^https:\/\/patente\.physyapps\.com\//,'').replace(/\?.*$/,'');return{ok:true,status:200,json:async()=>JSON.parse(fs.readFileSync(p,'utf8')),text:async()=>fs.readFileSync(p,'utf8')}};
w.scrollTo=()=>{}; w.Element.prototype.scrollTo=function(){}; w.Element.prototype.scrollIntoView=function(){}; w.alert=()=>{};
w.matchMedia=()=>({matches:false, addEventListener(){}, addListener(){}});
w.speechSynthesis={getVoices:()=>[],cancel(){},speak(){}}; w.SpeechSynthesisUtterance=class extends w.EventTarget{};
const s=w.document.createElement('script'); s.textContent=fs.readFileSync(root+'/app.js','utf8'); w.document.body.appendChild(s);
let fails=0; const ok=(c,m)=>{console.log((c?'ok  ':'FAIL')+' '+m); if(!c)fails++;};
const $=id=>w.document.getElementById(id);
const shown=el=>!!el&&!el.closest('.hidden');
const rowOn=el=>!el.closest('.settings-row').classList.contains('hidden');
setTimeout(()=>{
  w.renderDashboard(); w.openSettings(); 
  const sw=$('set-drive-early'), btn=$('btn-theory-passed');
  ok(!shown($('dash-drivetest-box')),'by default a learner on the theory sees no road test section');
  ok(!!sw && !sw.checked && sw.closest('#sg-levels') && shown(sw),'the switch is in Studying the levels, off');
  ok(new RegExp(IT?'Mostra subito gli esercizi per l’esame di guida':'Show the road test practice now').test(sw.closest('.settings-row').textContent),'the switch is named in the reader\'s language');
  ok(!!btn && btn.closest('#sg-levels') && shown(btn) && btn.textContent===(IT?'Ho già superato l’esame di teoria':'I have already passed the written test'),'the already-passed line is under it');
  const order=[...$('sg-levels').children].map(e=>(e.querySelector('input,button')||{}).id).filter(Boolean);
  ok(order.indexOf('set-drive-early')===order.indexOf('set-mock-early')+1 && order.indexOf('btn-theory-passed')===order.indexOf('set-drive-early')+1,'in order after the early mock option: '+order.join(', '));
  sw.checked=true; sw.dispatchEvent(new w.Event('change'));
  const box=$('dash-drivetest-box'), grid=$('topic-progress-grid');
  const wrap=$('dash-drive-early');
  ok(shown(box) && wrap && wrap.tagName==='DETAILS' && !wrap.open && grid.nextElementSibling===wrap && box.parentNode===wrap && wrap.querySelector('summary').textContent===(IT?'L’esame di guida':'The road test'),'switched on: the section is a closed disclosure right below the theory topics');
  wrap.open=true; wrap.dispatchEvent(new w.Event('toggle')); w.renderDashboard();
  ok($('dash-drive-early').open,'once opened it stays open across a repaint');
  ok(box.querySelectorAll('.topic-card[data-topic]').length===w.eval('DRIVE_TOPICS').length && box.querySelectorAll('.dp-about').length===(IT?2:4),'with every topic tile and the About tiles');
  ok(!w.theoryPassed() && !shown($('dash-topics-box')) && grid.parentNode.id!=='dash-topics-box','nothing else moves: no pass recorded, the theory topics not folded away');
  ok(w.eval('buildProgressBundle().settings.driveEarly')==='1','the choice travels in the sync bundle');
  box.querySelector('.topic-card[data-topic] [data-dp=begin], .topic-card[data-topic] button:not([data-dp=notes])').click();
  ok($('screen-drive') && $('screen-drive').classList.contains('active') || shown($('screen-drive')),'a topic opens its practice page without a pass');
  w.leaveDriveScreen && w.leaveDriveScreen();
  sw.checked=false; sw.dispatchEvent(new w.Event('change'));
  ok(!shown($('dash-drivetest-box')),'switched off: the section goes');
  w.openSettings(); btn.click();
  const ed=$('exam-date-box'), txt=ed.textContent;
  ok(w.theoryPassed() && w.examAttempts().slice(-1)[0].ext===true,'the line records a pass marked as made elsewhere');
  ok($('settings-overlay').classList.contains('hidden'),'Settings closes');
  ok(shown($('dash-drivetest-box')) && !$('dash-drivetest-box').closest('details') && !shown($('dash-drive-early')),'the app is in the road test stage, the section out of its disclosure');
  ok(!/Congratulations|Complimenti/.test(txt) && !/prepared for|Hai studiato/.test(txt) && !w.document.querySelector('.confetti-layer'),'no congratulation, no journey, no confetti');
  ok(new RegExp(IT?'Il tuo esame di guida':'Your road test').test(txt) && /foglio rosa/.test(txt),'the box is headed for the road test and asks for the foglio rosa');
  w.updateSettingsGroups();
  ok(!rowOn(sw) && !rowOn(btn),'after the pass both rows are hidden');
  ed.querySelector('[data-ed=undo]').click(); w.updateSettingsGroups();
  ok(!w.theoryPassed() && !shown($('dash-drivetest-box')) && rowOn(sw) && rowOn(btn) && !w.examDate(),'Change my answer undoes it with no exam date set, and the rows return');
  console.log(fails?fails+' FAILED':'all passed'); process.exit(fails?1:0);
},2500);

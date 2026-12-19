// Practice for the driving test (20261104r, maintainer, 2026-12-18): flashcards in the driving test box. The front is the
// examiner's Italian alone; "Show the answer" reveals the meaning, the steps and what fails it; the learner marks the card
// mastered or keeps it in the drill. Run: node scripts/check_drive_practice.js (UILANG=it-IT; JSDOM= path to jsdom).
const {JSDOM}=require(process.env.JSDOM||'/tmp/node_modules/jsdom'); const fs=require('fs');
const root=process.env.SRC||require('path').resolve(__dirname,'../public_html');
const LANG=process.env.UILANG||'en-US', IT=LANG.startsWith('it');
const key=n=>{const d=new Date(); d.setDate(d.getDate()+n); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');};
let html=fs.readFileSync(root+'/index.html','utf8').replace(/<script[^>]*src="app\.js[^>]*><\/script>/,'');
const dom=new JSDOM(html,{url:'https://patente.physyapps.com/',runScripts:'dangerously',pretendToBeVisual:true});
const w=dom.window; Object.defineProperty(w.navigator,'language',{value:LANG}); Object.defineProperty(w.navigator,'languages',{value:[LANG]});
w.localStorage.setItem('patente_level','3');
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
  console.log('Patente B build '+w.eval('APP_VERSION'));
  w.italianoComplete=()=>true; w.renderDashboard();
  $('exam-date-box').querySelector('[data-ed=pass]').click();
  const box=$('dash-drivetest-box'); box.open=true; box.dispatchEvent(new w.Event('toggle'));
  // The decks are in the box's panel; the drill is on its own screen. P() looks in whichever is showing.
  const panel=()=>box.querySelector('.drive-practice'), scr=()=>$('screen-drive');
  const onDrive=()=>!!scr() && scr().classList.contains('active');
  const P=()=>({querySelector:s=>(onDrive()?scr():panel()).querySelector(s), querySelectorAll:s=>(onDrive()?scr():panel()).querySelectorAll(s)});
  const cards=w.eval('DRIVE_CARDS'), decks=w.eval('DRIVE_DECKS');
  const said=[]; w.speakItalian=t=>said.push(t);
  ok(!!panel() && panel().nextElementSibling===box.querySelector('.drive-body') && !onDrive(),'the deck list sits above the page, and no drill screen is showing');
  // The content itself.
  const ids=new Set(cards.map(c=>c.id));
  ok(ids.size===cards.length && cards.every(c=>decks.some(d=>d.id===c.deck)),'every card has its own id and a deck: '+cards.length+' cards in '+decks.length+' decks');
  ok(cards.every(c=>c.q && c.en && ((c.do&&c.do.length)||(c.know&&c.know.length)||c.a) && Array.isArray(c.fail) && [...(c.do||[]),...(c.know||[]),...c.fail].every(r=>r.length===2 && r[0] && r[1]) && (!c.a || c.aEn)),'every card has its Italian, its meaning, its steps or its answer, and both languages on every line');
  ok(cards.every(c=>!/\bone candidate\b|\bun candidato\b/i.test(JSON.stringify(c))),'no card tells an anecdote');
  const secs=w.eval('DP_SEC'); const body=box.querySelector('.drive-body');
  const heads=[...body.querySelectorAll('h3, h4')].map(h=>h.textContent.trim());
  ok(cards.every(c=>secs[c.sec] && heads.some(h=>h.startsWith(secs[c.sec][IT?'it':'en']))),'every card points at a heading that is on the page');
  { const imgs=cards.filter(c=>c.img);
    ok(imgs.length>=9 && imgs.every(c=>fs.existsSync(root+'/'+c.img)),'every figure on a card is a file of the bank: '+imgs.length);
    const sameQ=cards.filter(c=>cards.some(o=>o!==c && o.q===c.q && o.deck===c.deck));
    ok(sameQ.every(c=>c.tag && c.tag.length===2),'cards that share a question carry a tag for the mastered list'); }
  // The deck list.
  const rows=[...P().querySelectorAll('.dp-deck')];
  ok(rows.length===decks.length && rows.every(r=>r.querySelector('[data-dp=begin]')) && /0 (of|di) \d+/.test(rows[0].textContent),'each deck shows its count and a Begin button');
  // Groups (20261105b): every card sits in exactly one group of its own deck.
  const groups=w.eval('DRIVE_GROUPS');
  { const seen=groups.flatMap(g=>g.cards);
    ok(seen.length===cards.length && new Set(seen).size===cards.length && groups.every(g=>g.en && g.it && g.cards.length>=2 && g.cards.every(id=>cards.find(c=>c.id===id && c.deck===g.deck))),'every card is in exactly one group of its deck: '+groups.length+' groups'); }
  // A page: one group, a row per card, the Italian alone on each.
  rows[0].querySelector('[data-dp=begin]').click();
  const g0=groups.find(g=>g.deck===decks[0].id);
  const items=()=>[...scr().querySelectorAll('.dp-item')], item=id=>scr().querySelector('.dp-item[data-card="'+id+'"]');
  const first=cards.find(c=>c.id===g0.cards[0]), secondC=cards.find(c=>c.id===g0.cards[1]);
  { const n=cards.filter(c=>c.deck===decks[0].id).length, segs=scr().querySelectorAll('#drive-progress-bar .study-progress-seg');
    ok(onDrive() && $('screen-dashboard').classList.contains('hidden') && /^✕ (Exit|Esci)$/.test(scr().querySelector('.study-header #drive-exit').textContent) && !!scr().querySelector('.topic-badge') && scr().querySelector('#drive-card').classList.contains('card'),'the drill opens on a screen of its own, with the study screen\'s header, badge and card (20261104z)');
    ok(new RegExp('^0 (of|di) '+n+' ').test($('drive-progress-label').textContent) && (segs.length===n || segs.length===1) && !scr().querySelector('.study-progress-seg.is-done'),'the progress label and bar count the deck\'s cards: '+$('drive-progress-label').textContent); }
  ok(items().length===g0.cards.length && items().map(i=>i.dataset.card).join()===g0.cards.join() && scr().querySelector('.dp-group').textContent===g0[IT?'it':'en'],'the page holds the first group, one row per card, in order: '+g0.cards.length+' rows');
  ok(items().every(i=>i.querySelector('.dp-q-it') && i.querySelector('[data-dp=show]') && !i.querySelector('.dp-answer')) && !scr().querySelector('#drive-card').textContent.includes(first.en),'each row shows the Italian and a Show button, with no meaning and no answer');
  item(first.id).querySelector('.dp-speak-q').click();
  ok(said[said.length-1]===first.q,'the 🔊 reads the Italian');
  item(first.id).querySelector('[data-dp=show]').click();
  const ans=item(first.id).querySelector('.dp-answer');
  ok(!!ans && scr().querySelectorAll('.dp-answer').length===1 && (IT ? !ans.textContent.includes(first.en) : ans.textContent.includes(first.en)) && ans.querySelectorAll('ol li').length===(first.do||[]).length && ans.querySelectorAll('.dp-fail li').length===first.fail.length && (!first.do || ans.querySelector('ol li').textContent===first.do[0][IT?1:0]),'Show opens that row\'s answer alone: the meaning ('+(IT?'none for an Italian browser':'English')+'), the steps in order and what fails it');
  ok(!!ans.querySelector('[data-dp=mastered]') && !!ans.querySelector('[data-dp=keep]') && !item(first.id).querySelector('[data-dp=show]'),'then Mastered and Keep practicing, in the row');
  // Two rows can be open at once.
  item(secondC.id).querySelector('[data-dp=show]').click();
  ok(scr().querySelectorAll('.dp-answer').length===2,'a second row opens beside the first');
  // Keep practicing closes the row and marks it; Mastered records it.
  item(first.id).querySelector('[data-dp=keep]').click();
  ok(!item(first.id).querySelector('.dp-answer') && item(first.id).classList.contains('is-kept') && !!item(first.id).querySelector('[data-dp=show]') && !w.driveCardMastered(first.id),'Keep practicing closes the row, marks it, and leaves it to be shown again');
  item(secondC.id).querySelector('[data-dp=mastered]').click();
  const second=secondC.id;
  ok(w.driveCardMastered(second) && item(second).classList.contains('is-mastered') && !item(second).querySelector('.dp-answer') && /^1 /.test($('drive-progress-label').textContent) && scr().querySelectorAll('.study-progress-seg.is-done').length===1,'Mastered records the card, keeps its row in view with a mark, and moves the progress bar');
  item(second).querySelector('[data-dp=undo]').click();
  ok(!w.driveCardMastered(second) && !!item(second).querySelector('[data-dp=show]'),'Undo puts it back');
  item(second).querySelector('[data-dp=show]').click(); item(second).querySelector('[data-dp=mastered]').click();
  // Next: the next group; a group fully mastered is skipped; the round returns to what was kept.
  { const gs=groups.filter(g=>g.deck===decks[0].id);
    w.setDriveCardMastered(gs[1].cards,true);
    P().querySelector('[data-dp=next]').click();
    ok(scr().querySelector('#drive-card').dataset.group===gs[2].id && items().length===gs[2].cards.length,'Next opens the next group with a card left, skipping a mastered group');
    w.setDriveCardMastered(gs.slice(2).flatMap(g=>g.cards),true); w.renderDriveScreen();
    P().querySelector('[data-dp=next]').click();
    ok(scr().querySelector('#drive-card').dataset.group===gs[0].id && items().length===gs[0].cards.length-1 && !item(second),'the round comes back to the first group, without the card already mastered');
    w.setDriveCardMastered(gs.flatMap(g=>g.cards).filter(id=>id!==second),false); }
  P().querySelector('[data-dp=stop]').click();
  const row0=P().querySelector('.dp-deck');
  ok(!onDrive() && !$('screen-dashboard').classList.contains('hidden') && box.open && /^1 /.test(row0.querySelector('.dp-count').textContent) && row0.querySelector('[data-dp=begin]').textContent===(IT?'Riprendi':'Resume') && row0.querySelectorAll('.dp-done li').length===1,'Exit returns to the dashboard with the box open: 1 mastered, Resume, and the mastered card listed');
  // Practice again puts one back.
  row0.querySelector('[data-dp=again]').click();
  ok(!w.driveCardMastered(second) && /^0 /.test(P().querySelector('.dp-count').textContent),'Practice again puts a mastered card back');
  // Mastering a whole deck.
  const d0=decks[0].id, all=cards.filter(c=>c.deck===d0);
  w.setDriveCardMastered(all.slice(1).map(c=>c.id),true); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
  P().querySelector('[data-dp=begin]').click();
  ok(items().length===1 && /^(Next|Avanti)$/.test(P().querySelector('[data-dp=next]').textContent),'with one card left the page holds that one row');
  P().querySelector('[data-dp=show]').click(); P().querySelector('[data-dp=mastered]').click();
  ok(/^(Finish|Fine)$/.test(P().querySelector('[data-dp=next]').textContent),'with the deck mastered the button reads Finish');
  P().querySelector('[data-dp=next]').click();
  const r=P().querySelector('.dp-deck');
  ok(!onDrive() && !r.querySelector('[data-dp=begin]') && !!r.querySelector('.dp-all'),'Finish ends the drill, and the deck reads All mastered');
  r.querySelector('[data-dp=restart]').click();
  ok(all.every(c=>!w.driveCardMastered(c.id)) && !!P().querySelector('.dp-deck [data-dp=begin]'),'Start this deck over puts every card back');
  // Audio only.
  const cb=P().querySelector('input[data-dp=hide]'); cb.checked=true; cb.dispatchEvent(new w.Event('change',{bubbles:true}));
  P().querySelector('[data-dp=begin]').click();
  ok(!scr().querySelector('.dp-q-it') && items().every(i=>i.querySelector('.dp-audio-only')),'with the text hidden no row shows its Italian');
  P().querySelector('[data-dp=show]').click();
  ok(items()[0].querySelector('.dp-q-it').textContent===first.q && !items()[1].querySelector('.dp-q-it'),'and a row shows its Italian text once its answer is open');
  P().querySelector('[data-dp=stop]').click();
  cb.checked=false; w.localStorage.removeItem('patente_drive_hide_text'); w.eval('try{localStorage.setItem(DRIVE_HIDE_KEY,"0")}catch(e){}');
  // Sync: card by card, the later choice wins, and both devices' cards are kept.
  const a=cards[0].id, b=cards[1].id, c=cards[2].id;
  w.localStorage.setItem('patente_drive_cards',JSON.stringify({[a]:{m:1,t:100},[b]:{m:1,t:300}}));
  w.mergeDriveCards(JSON.stringify({[a]:{m:0,t:200},[b]:{m:0,t:250},[c]:{m:1,t:50}}));
  ok(!w.driveCardMastered(a) && w.driveCardMastered(b) && w.driveCardMastered(c),'the merge is card by card: a later choice wins, an earlier one loses, and a card only the other device knew is kept');
  ok(typeof w.buildProgressBundle().settings.driveCards==='string','the record travels in the sync bundle');
  // The nav's Begin and Resume (20261104y).
  { const nb=$('nav-resume'), lab=()=>$('nav-resume-label').textContent.trim(), hid=()=>nb.classList.contains('hidden');
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); w.updateResumeButton();
    ok(!hid() && lab()===(IT?'Inizia':'Begin'),'with no card mastered the nav button reads Begin');
    box.open=false; nb.click();
    const first=decks[0].id;
    ok(onDrive() && !!P().querySelector('.dp-item') && w.eval('_dp.deck')===first && lab()===(IT?'Riprendi':'Resume'),'it opens the drill screen on the first deck, and then reads Resume');
    P().querySelector('[data-dp=next]').click();
    const open0=P().querySelector('.dp-card').dataset.group; P().querySelector('[data-dp=show]').click(); w.showScreen('exam'); nb.click();
    ok(onDrive() && P().querySelector('.dp-card').dataset.group===open0 && open0!==groups[0].id && !!P().querySelector('.dp-answer'),'from another screen Resume returns to the same page, with its open answer');
    P().querySelector('[data-dp=stop]').click();
    w.setDriveCardMastered(cards.filter(c=>c.deck===first).map(c=>c.id),true); w.renderDashboard(); nb.click();
    ok(w.eval('_dp.deck')===decks[1].id,'with the first deck mastered it starts the next deck');
    P().querySelector('[data-dp=stop]').click();
    w.setDriveCardMastered(cards.map(c=>c.id),true); w.renderDashboard(); w.updateResumeButton();
    ok(hid(),'with every card mastered the button is hidden');
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.renderDashboard(); }
  // Moving off leads the traffic deck (20261105a): the Ministry's sheet lists it first under driving in traffic.
  { const gd=groups.find(g=>g.deck==='dir'); const lead=cards.find(c=>c.id===gd.cards[0]);
    ok(lead.q==='Vada avanti.' && lead.deck==='dir','"Vada avanti" is the first row of the first page of the traffic deck'); }
  // The link into the page leaves the drill open (20261104z).
  { w.setDriveCardMastered(cards.map(c=>c.id),false); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
    panel().querySelector('[data-dp=begin][data-deck=p2]').click(); P().querySelector('[data-dp=show]').click();
    P().querySelector('[data-dp=page]').click();
    ok(!onDrive() && box.open && !!w.eval('_dp') && w.eval('Object.keys(_dp.shown).length')===1,'"Read this part of the page" goes to the dashboard and keeps the drill for Resume');
    $('nav-resume').click(); P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // Reviewer comments (20261104u): none outside reviewer mode, one ⚑ per card inside it.
  P().querySelector('[data-dp=begin]').click();
  ok(!P().querySelector('.entry-flag'),'no ⚑ on a card outside reviewer mode');
  w.localStorage.setItem('patente_dev','1'); w.renderDriveScreen();
  const fb=P().querySelector('.dp-item .entry-flag'), cid=P().querySelector('.dp-item').dataset.card;
  ok(!!fb && fb.dataset.fnum==='card: '+cid && scr().querySelectorAll('.entry-flag').length===scr().querySelectorAll('.dp-item').length,'in reviewer mode each row carries one ⚑, named by the card\'s id');
  fb.click();
  const form=P().querySelector('.dp-flagrow > .dev-flag');
  ok(!!form && !!P().querySelector('.dp-item'),'the ⚑ opens the comment form and the card stays');
  form.querySelector('.dev-flag-note').value='wrong step'; form.querySelector('.dev-flag-save').click();
  const rec=w.eval('loadFlags()').find(f=>f.number==='card: '+cid), cc=cards.find(c=>c.id===cid);
  ok(!!rec && rec.note==='wrong step' && rec.topic==='Driving test practice' && rec.italian.startsWith(cc.q) && rec.english.startsWith(cc.en),'the saved comment carries the card\'s Italian and English');
  console.log(fails?fails+' FAILED':'all passed'); process.exit(fails?1:0);
},2500);

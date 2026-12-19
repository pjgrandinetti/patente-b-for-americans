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
  // A card: the front holds the Italian alone.
  rows[0].querySelector('[data-dp=begin]').click();
  let card=P().querySelector('.dp-card'); const first=cards.find(c=>c.id===card.dataset.card);
  { const n=cards.filter(c=>c.deck===decks[0].id).length, segs=scr().querySelectorAll('#drive-progress-bar .study-progress-seg');
    ok(onDrive() && $('screen-dashboard').classList.contains('hidden') && /^✕ (Exit|Esci)$/.test(scr().querySelector('.study-header #drive-exit').textContent) && !!scr().querySelector('.topic-badge') && scr().querySelector('#drive-card').classList.contains('card'),'the drill opens on a screen of its own, with the study screen\'s header, badge and card (20261104z)');
    ok(new RegExp('^0 (of|di) '+n+' ').test($('drive-progress-label').textContent) && (segs.length===n || segs.length===1) && !scr().querySelector('.study-progress-seg.is-done'),'the progress label and bar count the deck\'s cards: '+$('drive-progress-label').textContent); }
  ok(card.querySelector('.dp-q-it').textContent===first.q && !card.querySelector('.dp-answer') && !card.textContent.includes(first.en) && !!P().querySelector('[data-dp=show]'),'the front shows the Italian and a Show button, with no meaning and no answer');
  card.querySelector('.dp-speak-q').click();
  ok(said[said.length-1]===first.q,'the 🔊 reads the Italian');
  P().querySelector('[data-dp=show]').click(); card=P().querySelector('.dp-card');
  const ans=card.querySelector('.dp-answer');
  ok(!!ans && (IT ? !ans.textContent.includes(first.en) : ans.textContent.includes(first.en)) && ans.querySelectorAll('ol li').length===(first.do||[]).length && ans.querySelectorAll('.dp-fail li').length===first.fail.length && (!first.do || ans.querySelector('ol li').textContent===first.do[0][IT?1:0]) && (!first.know || [...ans.querySelectorAll('ul li')].some(li=>li.textContent===first.know[0][IT?1:0])),'the answer shows the meaning ('+(IT?'none for an Italian browser':'English')+'), the steps in order and what fails it, in the reader\'s language');
  ok(!!P().querySelector('[data-dp=mastered]') && !!P().querySelector('[data-dp=keep]') && !P().querySelector('[data-dp=show]'),'then Mastered and Keep practicing');
  // Keep practicing sends the card to the back; Mastered takes it out.
  const n0=w.eval('_dp.queue.length');
  P().querySelector('[data-dp=keep]').click();
  ok(w.eval('_dp.queue.length')===n0 && w.eval('_dp.queue[_dp.queue.length-1]')===first.id && !P().querySelector('.dp-answer'),'Keep practicing puts the card at the back, and the next card opens with its answer hidden');
  const second=P().querySelector('.dp-card').dataset.card;
  P().querySelector('[data-dp=show]').click(); P().querySelector('[data-dp=mastered]').click();
  ok(w.eval('_dp.queue.length')===n0-1 && w.driveCardMastered(second) && !w.driveCardMastered(first.id) && /^1 /.test($('drive-progress-label').textContent) && scr().querySelectorAll('.study-progress-seg.is-done').length===1,'Mastered takes the card out of the drill, records it, and moves the progress bar');
  P().querySelector('[data-dp=stop]').click();
  const row0=P().querySelector('.dp-deck');
  ok(!onDrive() && !$('screen-dashboard').classList.contains('hidden') && box.open && /^1 /.test(row0.querySelector('.dp-count').textContent) && row0.querySelector('[data-dp=begin]').textContent===(IT?'Riprendi':'Resume') && row0.querySelectorAll('.dp-done li').length===1,'Exit returns to the dashboard with the box open: 1 mastered, Resume, and the mastered card listed');
  // Practice again puts one back; the drill then holds it.
  row0.querySelector('[data-dp=again]').click();
  ok(!w.driveCardMastered(second) && /^0 /.test(P().querySelector('.dp-count').textContent),'Practice again puts a mastered card back');
  // Mastering a whole deck.
  const d0=decks[0].id, all=cards.filter(c=>c.deck===d0);
  w.setDriveCardMastered(all.slice(1).map(c=>c.id),true); w.renderDashboard();
  P().querySelector('[data-dp=begin]').click();
  P().querySelector('[data-dp=show]').click(); P().querySelector('[data-dp=mastered]').click();
  const r=P().querySelector('.dp-deck');
  ok(!onDrive() && !r.querySelector('[data-dp=begin]') && !!r.querySelector('.dp-all'),'the last card mastered ends the drill, and the deck reads All mastered');
  r.querySelector('[data-dp=restart]').click();
  ok(all.every(c=>!w.driveCardMastered(c.id)) && !!P().querySelector('.dp-deck [data-dp=begin]'),'Start this deck over puts every card back');
  // Audio only.
  const cb=P().querySelector('input[data-dp=hide]'); cb.checked=true; cb.dispatchEvent(new w.Event('change',{bubbles:true}));
  said.length=0; P().querySelector('[data-dp=begin]').click();
  card=P().querySelector('.dp-card'); const c3=cards.find(c=>c.id===card.dataset.card);
  ok(!card.querySelector('.dp-q-it') && !!card.querySelector('.dp-audio-only') && said[0]===c3.q,'with the text hidden the front shows no Italian and the card is read aloud');
  P().querySelector('[data-dp=show]').click();
  ok(P().querySelector('.dp-q-it').textContent===c3.q,'and the answer shows the Italian text');
  P().querySelector('[data-dp=stop]').click();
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
    ok(onDrive() && !!P().querySelector('.dp-card') && w.eval('_dp.deck')===first && lab()===(IT?'Riprendi':'Resume'),'it opens the drill screen on a card of the first deck, and then reads Resume');
    const open0=P().querySelector('.dp-card').dataset.card; w.showScreen('exam'); nb.click();
    ok(onDrive() && P().querySelector('.dp-card').dataset.card===open0,'from another screen Resume returns to the same card');
    P().querySelector('[data-dp=stop]').click();
    w.setDriveCardMastered(cards.filter(c=>c.deck===first).map(c=>c.id),true); w.renderDashboard(); nb.click();
    ok(w.eval('_dp.deck')===decks[1].id,'with the first deck mastered it starts the next deck');
    P().querySelector('[data-dp=stop]').click();
    w.setDriveCardMastered(cards.map(c=>c.id),true); w.renderDashboard(); w.updateResumeButton();
    ok(hid(),'with every card mastered the button is hidden');
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.renderDashboard(); }
  // Moving off leads the traffic deck (20261105a): the Ministry's sheet lists it first under driving in traffic.
  { const lead=cards.find(c=>c.first); let allFirst=true;
    for(let i=0;i<8;i++){ w.startDriveDrill('dir'); if(w.eval('_dp.queue[0]')!==lead.id) allFirst=false; }
    w.eval('_dp=null; _dpVer++'); w.renderDashboard();
    ok(lead && lead.q==='Vada avanti.' && lead.deck==='dir' && allFirst,'"Vada avanti" is in the traffic deck and opens that deck every time, whatever the shuffle'); }
  // The link into the page leaves the drill open (20261104z).
  { w.setDriveCardMastered(cards.map(c=>c.id),false); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
    panel().querySelector('[data-dp=begin][data-deck=p2]').click(); P().querySelector('[data-dp=show]').click();
    P().querySelector('[data-dp=page]').click();
    ok(!onDrive() && box.open && !!w.eval('_dp') && w.eval('_dp.shown'),'"Read this part of the page" goes to the dashboard and keeps the drill for Resume');
    $('nav-resume').click(); P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // Reviewer comments (20261104u): none outside reviewer mode, one ⚑ per card inside it.
  P().querySelector('[data-dp=begin]').click();
  ok(!P().querySelector('.entry-flag'),'no ⚑ on a card outside reviewer mode');
  w.localStorage.setItem('patente_dev','1'); w.renderDriveScreen();
  const fb=P().querySelector('.dp-card .entry-flag'), cid=P().querySelector('.dp-card').dataset.card;
  ok(!!fb && fb.dataset.fnum==='card: '+cid,'in reviewer mode the card carries one ⚑, named by the card\'s id');
  fb.click();
  const form=P().querySelector('.dp-flagrow > .dev-flag');
  ok(!!form && !!P().querySelector('.dp-card'),'the ⚑ opens the comment form and the card stays');
  form.querySelector('.dev-flag-note').value='wrong step'; form.querySelector('.dev-flag-save').click();
  const rec=w.eval('loadFlags()').find(f=>f.number==='card: '+cid), cc=cards.find(c=>c.id===cid);
  ok(!!rec && rec.note==='wrong step' && rec.topic==='Driving test practice' && rec.italian.startsWith(cc.q) && rec.english.startsWith(cc.en),'the saved comment carries the card\'s Italian and English');
  console.log(fails?fails+' FAILED':'all passed'); process.exit(fails?1:0);
},2500);

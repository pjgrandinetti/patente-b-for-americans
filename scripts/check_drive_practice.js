// Practice for the road test (20261104r; by topic since 20261105d): a grid of topic tiles on the main page, each topic a
// page of cards on the drill screen. The front is the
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
  const box=$('dash-drivetest-box');
  // The decks are in the box's panel; the drill is on its own screen. P() looks in whichever is showing.
  const panel=()=>box.querySelector('.drive-practice'), scr=()=>$('screen-drive');
  const onDrive=()=>!!scr() && scr().classList.contains('active');
  const P=()=>({querySelector:s=>(onDrive()?scr():panel()).querySelector(s), querySelectorAll:s=>(onDrive()?scr():panel()).querySelectorAll(s)});
  const cards=w.eval('DRIVE_CARDS'), topics=w.eval('DRIVE_TOPICS'), parts=w.eval('DRIVE_PARTS');
  const said=[]; w.speakItalian=t=>said.push(t); w.confirm=()=>true;
  // Hidden text is the default (20261105i): heard first, then the Italian, then the answer.
  { ok(!panel().querySelector('input[type=checkbox]') && !/Hide the Italian|Nascondi il testo/.test(panel().textContent),'there is no option: the text of a spoken card is always hidden first (20261105l)');
    const tp=topics.find(t=>!cards.find(c=>c.id===t.cards[0]).sit); panel().querySelector('.dp-tile[data-topic="'+tp.id+'"] [data-dp=begin]').click();
    const row=()=>scr().querySelector('.dp-item');
    ok(!row().querySelector('.dp-q-it') && !!row().querySelector('.dp-speak-q') && /^(Show (command|question|remark)|Mostra (il comando|la domanda|l\u2019osservazione))$/.test(row().querySelector('[data-dp=text]').textContent) && !!row().querySelector('[data-dp=show]'),'a spoken row opens with its 🔊, '+row().querySelector('[data-dp=text]').textContent+' and Show the answer, and no text');
    row().querySelector('[data-dp=text]').click();
    ok(!!row().querySelector('.dp-q-it') && !row().querySelector('.dp-answer') && !row().querySelector('[data-dp=text]') && !!row().querySelector('[data-dp=show]') && !scr().querySelectorAll('.dp-item')[1].querySelector('.dp-q-it'),'Show Text reveals that row\'s text alone, with the answer still hidden');
    scr().querySelector('[data-dp=stop]').click();
    w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  ok(box.tagName==='SECTION' && !panel().closest('details') && !!panel() && !box.querySelector('.dt-about') && !onDrive(),'the topics stand on the dashboard outside any disclosure (20261105o), and no page is inline (20261105p)');
  // The content itself.
  const ids=new Set(cards.map(c=>c.id));
  ok(ids.size===cards.length,'every card has its own id: '+cards.length+' cards');
  ok(cards.every(c=>c.q && c.en && ((c.do&&c.do.length)||(c.know&&c.know.length)||c.a) && Array.isArray(c.fail) && [...(c.do||[]),...(c.know||[]),...c.fail].every(r=>r.length===2 && r[0] && r[1]) && (!c.a || c.aEn)),'every card has its Italian, its meaning, its steps or its answer, and both languages on every line');
  ok(cards.every(c=>!/\bone candidate\b|\bun candidato\b/i.test(JSON.stringify(c))),'no card tells an anecdote');
  { const long=cards.filter(c=>c.a && c.a.split(/\s+/).length>12).map(c=>c.id);
    ok(!long.length,'every answer the learner says is short, twelve words at most (20261105m)'+(long.length?': '+long.join(', '):'')); }
  const secs=w.eval('DP_SEC');
  const heads=w.eval('DRIVING_TEST_MD')[IT?'it':'en'].split('\n').filter(l=>/^#{2,3} /.test(l)).map(l=>l.replace(/^#+ /,'').replace(/\*/g,'').trim());
  { const imgs=cards.filter(c=>c.img);
    ok(imgs.length>=9 && imgs.every(c=>fs.existsSync(root+'/'+c.img)),'every figure on a card is a file of the bank: '+imgs.length); }
  // Topics (20261105d): every card in exactly one topic, every topic in a part, with notes on the page.
  { const seen=topics.flatMap(x=>x.cards);
    ok(seen.length===cards.length && new Set(seen).size===cards.length && seen.every(id=>ids.has(id)),'every card is in exactly one topic: '+topics.length+' topics');
    ok(topics.every(x=>x.en && x.it && parts.some(p=>p.id===x.part) && secs[x.sec] && heads.some(h=>h.startsWith(secs[x.sec][IT?'it':'en'])) && (!x.tag || w.eval('DRIVE_TAGS')[x.tag])),'every topic has a part and a section of the page for its notes');
    ok(['Tires','Steering','Brakes','Fluid levels','Lights','Curves','Junctions','Passing and being passed','Roundabouts'].every(n=>topics.some(x=>x.en===n)) && topics.find(x=>x.id==='t-round').cards.includes('dir-rot2') && topics.find(x=>x.id==='t-off').cards[0]==='dir-avanti','the topics follow the examination sheet, with the spoken directions filed under their topics');
    const sit=cards.filter(c=>c.sit);
    ok(sit.length>=15 && sit.every(c=>!/[.]$/.test(c.q)),'the situations the examiner watches are cards of their own: '+sit.length); }
  // The main page: a grid of tiles under each part.
  const tiles=()=>[...panel().querySelectorAll('.dp-tile')], tile=id=>panel().querySelector('.dp-tile[data-topic="'+id+'"]');
  { const hues=[...panel().querySelectorAll('.topic-card')].map(c=>c.style.getPropertyValue('--topic-tint')); ok(hues.every(h=>/^hsl\(/.test(h.trim())) && new Set(hues).size===hues.length,'every tile carries its own tint, as the theory tiles do'); }
  { const after=panel().querySelector('.dp-after-grid'), grids=[...panel().querySelectorAll('.topic-grid')]; ok(after && grids[grids.length-1]===after && after.querySelectorAll('.dp-about').length===1 && after.querySelector('[data-about=a-sum]') && !panel().querySelector('.dp-about-grid:not(.dp-after-grid) [data-about=a-sum]'),'the Summary tile comes after the topics, not among the About tiles'); }
  ok(panel().querySelectorAll('.dp-part').length===parts.length+1 && panel().querySelectorAll('h2.dp-head').length===2 && panel().querySelectorAll('.topic-grid').length===parts.length+2 && tiles().length===topics.length,'the main page shows a grid of topic tiles under each part: '+tiles().length+' tiles');
  const t0=topics[0];
  ok(tile(t0.id).querySelector('.topic-title-it').textContent===t0[IT?'it':'en'] && !!tile(t0.id).querySelector('.topic-bar') && new RegExp('^0 (of|di) '+t0.cards.length+' ').test(tile(t0.id).querySelector('.topic-count').textContent) && !!tile(t0.id).querySelector('.topic-review-btn') && /^(Begin|Inizia)$/.test(tile(t0.id).querySelector('.topic-study-btn').textContent),'a tile has its name, its bar, its count, Concepts and Begin, as a theory tile has');
  // A topic's page.
  tile(t0.id).querySelector('[data-dp=begin]').click();
  const items=()=>[...scr().querySelectorAll('.dp-item')], item=id=>scr().querySelector('.dp-item[data-card="'+id+'"]');
  const first=cards.find(c=>c.id===t0.cards[0]), secondC=cards.find(c=>c.id===t0.cards[1]), second=secondC.id;
  { const n=t0.cards.length, segs=scr().querySelectorAll('#drive-progress-bar .study-progress-seg');
    ok(onDrive() && $('screen-dashboard').classList.contains('hidden') && /^✕ (Exit|Esci)$/.test(scr().querySelector('.study-header #drive-exit').textContent) && scr().querySelector('.topic-badge').textContent===parts[0][IT?'it':'en'] && scr().querySelector('#drive-card').classList.contains('card'),'a topic opens on a screen of its own, with the study screen\'s header, the part in the badge, and the card');
    ok(new RegExp('^0 (of|di) '+n+' ').test($('drive-progress-label').textContent) && (segs.length===n || segs.length===1) && !scr().querySelector('.study-progress-seg.is-done'),'the progress label and bar count the topic\'s cards: '+$('drive-progress-label').textContent); }
  ok(items().map(i=>i.dataset.card).join()===t0.cards.join() && scr().querySelector('.dp-group').textContent===t0[IT?'it':'en'] && !!scr().querySelector('.dp-tag') && !!scr().querySelector('.dp-notes'),'the page holds the topic, one row per card in order, its label from the sheet and a Concepts button');
  ok(cards.filter(c=>!c.sit).every(c=>/[.?]$/.test(c.q)) && cards.filter(c=>c.sit).every(c=>!/[.?]$/.test(c.q)),'a card heard first is a sentence the examiner says, a command, a question or a correction; a situation card is a name, not a sentence: '+cards.filter(c=>!c.sit).length+' spoken, '+cards.filter(c=>c.sit).length+' situations');
  const isSit=i=>!!cards.find(c=>c.id===i.dataset.card).sit, spk=t0.cards.map(id=>cards.find(c=>c.id===id)).filter(c=>!c.sit);
  ok(items().filter(i=>!isSit(i)).length===spk.length && items().filter(i=>!isSit(i)).every(i=>!i.querySelector('.dp-q-it') && i.querySelector('.dp-audio-only') && i.querySelector('[data-dp=show]') && !i.querySelector('.dp-answer')) && !scr().querySelector('#drive-card').textContent.includes(spk[0].en),'each spoken row shows no Italian, a Show button, no meaning and no answer');
  ok(items().filter(isSit).length===4 && items().filter(isSit).every(i=>i.querySelector('.dp-q-it') && !i.querySelector('.dp-audio-only') && !i.querySelector('[data-dp=text]')) && ['p1-sedile','p1-poggiatesta','p1-cintura','p1-porte'].every(id=>cards.find(c=>c.id===id).sit && !/[.?]$/.test(cards.find(c=>c.id===id).q)),'the four checks the examiner only watches are situation cards, named and not spoken (20261106n)');
  item(first.id).querySelector('.dp-speak-q').click();
  ok(said[said.length-1]===first.q,'the 🔊 reads the Italian');
  item(first.id).querySelector('[data-dp=show]').click();
  const ans=item(first.id).querySelector('.dp-answer');
  ok(!!ans && scr().querySelectorAll('.dp-answer').length===1 && (IT ? !ans.textContent.includes(first.en) : ans.textContent.includes(first.en)) && ans.querySelectorAll('ol li').length===(first.do||[]).length && ans.querySelectorAll('.dp-fail li').length===first.fail.length,'Show opens that row\'s answer alone: the meaning ('+(IT?'none for an Italian browser':'English')+'), the steps in order and what fails it');
  item(secondC.id).querySelector('[data-dp=show]').click();
  ok(scr().querySelectorAll('.dp-answer').length===2,'a second row opens beside the first');
  { const ck=item(first.id).querySelector('.dp-check');
    ok(items().every(i=>i.querySelectorAll('.dp-check').length===1) && ck.textContent==='✓' && ck.getAttribute('aria-pressed')==='false' && /(Mark as mastered|Segna come imparata)/.test(ck.title) && !scr().querySelector('[data-dp=keep]') && !/Keep practicing|Da ripassare/.test(scr().querySelector('#drive-card').textContent),'every row has one small check mark with a tooltip, and there is no Keep practicing'); }
  item(second).querySelector('[data-dp=mastered]').click();
  ok(w.driveCardMastered(second) && item(second).classList.contains('is-mastered') && /^1 /.test($('drive-progress-label').textContent) && scr().querySelectorAll('.study-progress-seg.is-done').length===1,'Mastered records the card, keeps its row in view with a mark, and moves the progress bar');
  ok(item(second).querySelector('.dp-check').classList.contains('is-on') && item(second).querySelector('.dp-check').getAttribute('aria-pressed')==='true' && /(Tap to practice this card again|Tocca per ripassare ancora)/.test(item(second).querySelector('.dp-check').title),'the check mark is filled on a mastered row, and says a tap takes it back');
  item(second).querySelector('[data-dp=undo]').click();
  ok(!w.driveCardMastered(second) && !!item(second).querySelector('[data-dp=show]'),'Undo puts it back');
  item(second).querySelector('[data-dp=show]').click(); item(second).querySelector('[data-dp=mastered]').click();
  // Concepts (20261105e): each topic has a notes page of its own, cut from the road test page.
  { const rows=topics.map(x=>{ const key=w.driveNotesKey(x.id), e=w.driveNotesEntry(key); if(!e) return {id:x.id,bad:'no entry'};
      const en=w.reviewBlocks(key,'en').length, it=w.reviewBlocks(key,'it').length, pairs=Object.keys(e.pairs).length;
      const head=l=>(e[l].split('\n')[0]||'').replace(/^#+ /,'');
      return {id:x.id,en,it,pairs,ok:it>=2 && pairs===it && (x.enOnly?en>it:en===it) && head('en').startsWith(secs[x.sec].en) && head('it').startsWith(secs[x.sec].it)}; });
    const bad=rows.filter(r=>!r.ok);
    ok(!bad.length,'every topic has its own notes page in both languages, paired block for block'+(bad.length?': '+JSON.stringify(bad):''));
    const own=new Set(topics.map(x=>x.sec));
    ok(own.size===topics.length,'no two topics share a notes page: '+own.size+' sections for '+topics.length+' topics');
    scr().querySelector('.dp-notes').click();
    const ov=$('review-overlay'), rb=$('review-body');
    const h=rb.querySelector('h3, h4');
    ok(ov && !ov.classList.contains('hidden') && $('review-title').textContent===t0[IT?'it':'en'] && h && h.classList.contains('hidden') && rb.querySelectorAll('h3, h4').length===1 && rb.querySelectorAll('li').length===5 && (IT ? !rb.querySelector('.rb-it') : rb.querySelectorAll('.rb-it').length===5) && onDrive(),'Concepts opens the topic\'s own page over the drill, titled with the topic (20261105f) and without a repeated heading: its one section, with '+(IT?'no pills':'an IT pill on each line'));
    $('review-close-float').click(); }
  // Next: the next topic with a card left; a mastered topic is skipped; the round returns.
  w.setDriveCardMastered(topics[1].cards,true);
  P().querySelector('[data-dp=next]').click();
  ok(scr().querySelector('#drive-card').dataset.group===topics[2].id,'Next opens the next topic with a card left, skipping a mastered topic');
  w.setDriveCardMastered(topics.slice(2).flatMap(x=>x.cards),true); w.renderDriveScreen();
  P().querySelector('[data-dp=next]').click();
  ok(scr().querySelector('#drive-card').dataset.group===t0.id && items().length===t0.cards.length && item(second).classList.contains('is-mastered'),'the round comes back to the first topic, which still shows its mastered card with its mark');
  w.setDriveCardMastered(topics.slice(1).flatMap(x=>x.cards),false);
  P().querySelector('[data-dp=stop]').click();
  ok(!onDrive() && !$('screen-dashboard').classList.contains('hidden') && /^1 /.test(tile(t0.id).querySelector('.topic-count').textContent) && /^(Resume|Riprendi)$/.test(tile(t0.id).querySelector('.topic-study-btn').textContent) && tile(t0.id).querySelector('.topic-bar').dataset.cardCleared==='1','Exit returns to the main page with the box open: the tile reads 1 mastered and Resume');
  // Mastering everything.
  w.setDriveCardMastered(cards.map(c=>c.id).filter(id=>id!==first.id),true); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
  ok(/^(Review|Rivedi)$/.test(tile(topics[1].id).querySelector('.topic-study-btn').textContent) && tile(topics[1].id).classList.contains('dp-tile-done'),'a mastered topic reads Review');
  tile(t0.id).querySelector('[data-dp=begin]').click();
  ok(/^(Next|Avanti)$/.test(P().querySelector('[data-dp=next]').textContent),'with a card left the button reads Next');
  item(first.id).querySelector('[data-dp=show]').click(); item(first.id).querySelector('[data-dp=mastered]').click();
  ok(/^(Finish|Fine)$/.test(P().querySelector('[data-dp=next]').textContent),'with every card mastered the button reads Finish');
  P().querySelector('[data-dp=next]').click();
  ok(!onDrive() && tiles().every(x=>x.classList.contains('dp-tile-done')),'Finish returns to the main page, with every tile mastered');
  panel().querySelector('[data-dp=restart]').click();
  ok(cards.every(c=>!w.driveCardMastered(c.id)) && /^(Begin|Inizia)$/.test(tile(t0.id).querySelector('.topic-study-btn').textContent),'Start every topic over puts every card back');
  // Resume after a relaunch continues from the topic last opened.
  { const T=w.eval('DRIVE_TOPICS'), left=tp=>tp.cards.some(c=>!w.driveCardMastered(c));
    const open=T.filter(left), mid=open[Math.min(5,open.length-1)];
    tile(mid.id).querySelector('[data-dp=begin]').click(); scr().querySelector('#drive-exit').click();
    w.eval('_dp = null'); w.resumeDrivePractice();
    ok(open.length>2 && mid.id!==open[0].id && scr().querySelector('#drive-card').dataset.group===mid.id,'after a relaunch, Resume opens the topic last opened, not the first with a card left');
    const keep=mid.cards.filter(c=>!w.driveCardMastered(c)); w.setDriveCardMastered(keep,true);
    w.eval('_dp = null'); w.resumeDrivePractice();
    const after=T[(T.indexOf(mid)+1+T.slice(T.indexOf(mid)+1).concat(T).findIndex(left))%T.length];
    ok(scr().querySelector('#drive-card').dataset.group===after.id,'when that topic has nothing left, Resume opens the next topic with a card left');
    w.setDriveCardMastered(keep,false); scr().querySelector('#drive-exit').click(); }
  // The silent-switch line, on an iPhone or iPad only.
  { tile(t0.id).querySelector('[data-dp=begin]').click();
    ok(!scr().querySelector('.dp-silent'),'off an iPhone the practice page says nothing about the silent switch');
    scr().querySelector('#drive-exit').click();
    const ua=w.navigator.userAgent; Object.defineProperty(w.navigator,'userAgent',{value:'Mozilla/5.0 (iPhone; CPU iPhone OS 27_0 like Mac OS X)',configurable:true});
    tile('t-lights').querySelector('[data-dp=begin]').click();
    ok(/(ringer on|suoneria attiva)/.test((scr().querySelector('.dp-silent')||{}).textContent||''),'on an iPhone a page with spoken cards says the audio needs the ringer on');
    scr().querySelector('#drive-exit').click();
    Object.defineProperty(w.navigator,'userAgent',{value:ua,configurable:true}); }
  // "Ends the test at once", on the cards the circular's list covers.
  { const EC=w.eval('DRIVE_ENDS_CARDS'), EN=w.eval('DRIVE_ENDS');
    ok(Object.keys(EC).length===23 && Object.keys(EC).every(id=>cards.some(c=>c.id===id)) && Object.values(EC).every(ks=>ks.length && ks.every(k=>EN[k] && EN[k].length===2)),'twenty-three cards name a case that ends the test at once, each an existing card and a listed case');
    tile('t-junction').querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=all]').click();
    const st=item('sit-stop'), un=items().find(i=>!EC[i.dataset.card]);
    ok(st && st.querySelector('.dp-ends-h').textContent===(IT?'Conclude subito l\u2019esame':'Ends the test at once') && st.querySelectorAll('.dp-ends li').length===2 && st.querySelector('.dp-fail-h').textContent===(IT?'Errori da evitare':'Mistakes to avoid'),'the label sits inside the answer, after the mistakes to avoid');
    ok(items().every(i=>/(in danger|in pericolo)/.test((i.querySelector('.dp-ends')||{}).textContent||'')) && st.querySelectorAll('.dp-ends li').length===2,'every card of a topic in traffic says that a danger ends the test, after its own case');
    scr().querySelector('[data-dp=all]').click(); scr().querySelector('#drive-exit').click();
    for (const tid of ['t-rev','t-off']) { tile(tid).querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=all]').click();
      ok(items().every(i=>/(a second time|una seconda volta)/.test((i.querySelector('.dp-ends')||{}).textContent||'')),'every card of '+tid+' says that the same mistake made twice ends the test');
      scr().querySelector('[data-dp=all]').click(); scr().querySelector('#drive-exit').click(); }
    tile(st.dataset.card && 't-junction').querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=all]').click();
    ok(!scr().querySelector('.dp-item-head .dp-ends, .dp-item-head .dp-ends-h'),'nothing marks a card on its front');
    scr().querySelector('[data-dp=all]').click(); scr().querySelector('#drive-exit').click(); }
  // Italian words inside an English line are in italics, never as asterisks.
  { tile('t-steer').querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=all]').click();
    const ems=[...scr().querySelectorAll('.dp-answer em[lang=it]')].map(x=>x.textContent);
    ok(!/\*/.test(scr().querySelector('#drive-card').textContent) && (IT ? ems.length===0 : ['clacson','frecce','luci','tergicristalli'].every(x=>ems.includes(x))),'an Italian word in an English card line is drawn in italics, with no asterisk on screen');
    scr().querySelector('[data-dp=all]').click(); scr().querySelector('#drive-exit').click(); }
  // Previous: the topic just before, mastered or not; none on the first topic.
  { const T=w.eval('DRIVE_TOPICS'), grp=()=>scr().querySelector('#drive-card').dataset.group;
    tile(T[0].id).querySelector('[data-dp=begin]').click();
    ok(!scr().querySelector('[data-dp=prev]') && !!scr().querySelector('[data-dp=next]'),'the first topic has no Previous');
    scr().querySelector('#drive-exit').click(); tile(T[2].id).querySelector('[data-dp=begin]').click();
    const pb=scr().querySelector('[data-dp=prev]');
    ok(!!pb && pb.textContent===(IT?'‹ Precedente':'‹ Previous'),'a later topic offers Previous beside Next');
    const was=T[1].cards.filter(c=>!w.driveCardMastered(c)); w.setDriveCardMastered(T[1].cards,true);
    pb.click();
    ok(grp()===T[1].id,'Previous opens the topic just before, even when every card in it is mastered');
    w.setDriveCardMastered(was,false); scr().querySelector('#drive-exit').click(); }
  // The questions outside the Ministry's sheet: a last group that does not count.
  { const T=w.eval('DRIVE_TOPICS'), X=T.filter(tp=>w.driveExtra(tp)), C=T.filter(tp=>!w.driveExtra(tp)), grp=()=>scr().querySelector('#drive-card').dataset.group;
    const nb=$('nav-resume'), heads=[...w.document.querySelectorAll('.drive-practice h4.dp-part')].map(h=>h.textContent);
    ok(X.map(x=>x.id).join()==='t-warn,t-break,t-neo' && T.slice(-3).every(tp=>w.driveExtra(tp)) && heads.indexOf(IT?'Domande che un esaminatore può fare':'Questions an examiner may ask')===4 && /(do not count toward your progress|non contano per i tuoi progressi)/.test(w.document.querySelector('.drive-practice .dp-extra-note').textContent),'the three question topics form a last group, with a line saying they are not counted');
    const was=cards.filter(c=>w.driveCardMastered(c.id)).map(c=>c.id);
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.setDriveCardMastered(C.flatMap(tp=>tp.cards),true);
    w.eval('_dp=null; _dpVer++'); w.renderDashboard(); w.updateResumeButton();
    ok(nb.classList.contains('hidden') && X.every(tp=>tp.cards.some(c=>!w.driveCardMastered(c))),'with every counted card mastered the nav button is gone, although the question cards are not mastered');
    tile(C[C.length-1].id).querySelector('[data-dp=begin]').click();
    ok(/^(Finish|Fine)$/.test(scr().querySelector('[data-dp=next]').textContent),'and the last counted topic reads Finish');
    scr().querySelector('#drive-exit').click();
    w.setDriveCardMastered(C[0].cards,false); w.localStorage.setItem('patente_drive_last',X[0].id); w.eval('_dp=null; _dpVer++'); w.resumeDrivePractice();
    ok(grp()===C[0].id,'Resume never opens a question topic, even when one was opened last');
    scr().querySelector('#drive-exit').click(); tile(C[C.length-1].id).querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=next]').click();
    ok(grp()===C[0].id,'Next from the last counted topic comes round to the first, not into the questions');
    scr().querySelector('#drive-exit').click(); tile(X[0].id).querySelector('[data-dp=begin]').click();
    ok(!scr().querySelector('[data-dp=prev]') && /^(Next|Avanti)$/.test(scr().querySelector('[data-dp=next]').textContent) && !!scr().querySelector('.dp-extra-note'),'a question topic opens from its tile, with the note, Next and no Previous into the counted topics');
    scr().querySelector('[data-dp=next]').click(); scr().querySelector('[data-dp=next]').click();
    ok(grp()===X[2].id && /^(Finish|Fine)$/.test(scr().querySelector('[data-dp=next]').textContent) && !!scr().querySelector('[data-dp=prev]'),'Next runs through the question topics, and the last reads Finish');
    scr().querySelector('#drive-exit').click();
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.setDriveCardMastered(was,true); w.localStorage.removeItem('patente_drive_last'); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // An opened topic reads Resume, and the tile where Resume goes is marked.
  { const T=w.eval('DRIVE_TOPICS'), lab=id=>tile(id).querySelector('.topic-study-btn').textContent, B=IT?'Inizia':'Begin', R=IT?'Riprendi':'Resume';
    const was=cards.filter(c=>w.driveCardMastered(c.id)).map(c=>c.id);
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.localStorage.removeItem('patente_drive_last'); w.localStorage.removeItem('patente_drive_seen'); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
    ok(lab(T[1].id)===B && !w.document.querySelector('.drive-practice .dp-here'),'before any topic is opened every tile reads Begin and none is marked');
    tile(T[0].id).querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=next]').click(); scr().querySelector('[data-dp=next]').click(); scr().querySelector('#drive-exit').click();
    w.eval('_dp=null; _dpVer++'); w.renderDashboard();
    ok(lab(T[0].id)===R && lab(T[1].id)===R && lab(T[2].id)===R && lab(T[3].id)===B,'a topic opened with no card checked reads Resume, and one never opened reads Begin');
    const here=[...w.document.querySelectorAll('.drive-practice .dp-here')];
    ok(here.length===1 && here[0].dataset.topic===T[2].id && here[0].querySelector('.dp-here-tag').textContent===(IT?'Sei qui':'You are here'),'the one tile where Resume goes carries the mark');
    w.resumeDrivePractice();
    ok(scr().querySelector('#drive-card').dataset.group===T[2].id,'and Resume opens that topic');
    scr().querySelector('#drive-exit').click();
    w.setDriveCardMastered(was,true); w.localStorage.removeItem('patente_drive_last'); w.localStorage.removeItem('patente_drive_seen'); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // The label on a hidden spoken card says what kind of thing is said.
  { const kinds=cards.filter(c=>!c.sit).map(c=>w.driveSaidKind(c)), n=k=>kinds.filter(x=>x===k).length;
    ok(n('dp.audioAsk')===29 && n('dp.audioSay')===6 && n('dp.audioCmd')===46 && w.driveSaidKind(cards.find(c=>c.id==='corr-non-superato'))==='dp.audioSay','the spoken cards sort into 29 questions, 6 remarks and 46 commands');
    tile('t-lights').querySelector('[data-dp=begin]').click();
    ok(item('p1-anabb').querySelector('.dp-audio-only').textContent===(IT?'Comando a voce':'Audio command') && item('p1-spia-abb').querySelector('.dp-audio-only').textContent===(IT?'Domanda a voce':'Audio question') && item('p1-anabb').querySelector('[data-dp=text]').textContent===(IT?'Mostra il comando':'Show command') && item('p1-spia-abb').querySelector('[data-dp=text]').textContent===(IT?'Mostra la domanda':'Show question'),'a hidden command reads Audio command, and a hidden question Audio question');
    scr().querySelector('#drive-exit').click(); }
  // Part 1 and the questions carry no red label; they cannot end the test that way.
  { tile('t-tires').querySelector('[data-dp=begin]').click(); scr().querySelector('[data-dp=all]').click();
    ok(!scr().querySelector('.dp-ends'),'a Part 1 check carries no Ends the test label');
    scr().querySelector('[data-dp=all]').click(); scr().querySelector('#drive-exit').click(); }
  // A card's own mistakes never repeat what the red label says.
  ok(cards.every(c=>(c.fail||[]).every(f=>!/ends the test|fails the test|conclude (subito )?l.esame/.test(f[0]+' '+f[1]))),'no Mistakes to avoid line says that something ends the test; the red label says it once');
  // Show all text and answers.
  { tile(t0.id).querySelector('[data-dp=begin]').click();
    const allBtn=()=>scr().querySelector('[data-dp=all]');
    ok(allBtn() && allBtn().textContent===(IT?'Mostra tutto il testo e le risposte':'Show all text and answers') && !scr().querySelector('.dp-answer'),'the topic page offers Show all text and answers, with nothing open yet');
    const n0=said.length; allBtn().click();
    ok(items().every(i=>i.querySelector('.dp-q-it') && i.querySelector('.dp-answer')) && allBtn().textContent===(IT?'Nascondi tutto il testo e le risposte':'Hide all text and answers') && said.length===n0,'one tap opens the text and the answer of every row, and reads nothing aloud');
    allBtn().click();
    ok(!scr().querySelector('.dp-answer') && items().filter(i=>!isSit(i)).every(i=>i.querySelector('.dp-audio-only')),'a second tap closes them, and the spoken rows are audio only again');
    scr().querySelector('#drive-exit').click(); }
  // A picture that gives the answer away waits; one the question is about shows.
  { tile('t-lights').querySelector('[data-dp=begin]').click();
    const lit=item('p1-anabb');
    ok(lit && !lit.querySelector('.dp-img') && cards.filter(c=>c.img && !c.sit && !c.imgQ).length===5,'a command card hides its picture while it is audio only');
    lit.querySelector('[data-dp=text]').click();
    ok(!!item('p1-anabb').querySelector('.dp-img') && !item('p1-abb').querySelector('.dp-img'),'Show Text brings that card\'s picture back, and only that card\'s');
    scr().querySelector('#drive-exit').click(); tile('t-warn').querySelector('[data-dp=begin]').click();
    ok(cards.filter(c=>c.imgQ).length===5 && cards.filter(c=>c.imgQ).every(c=>/questa spia/.test(c.q)) && items().filter(i=>cards.find(c=>c.id===i.dataset.card).imgQ).every(i=>i.querySelector('.dp-img') && i.querySelector('.dp-audio-only')),'a warning light the question points at shows its picture from the start');
    scr().querySelector('#drive-exit').click(); }
  // An open answer shows its row's Italian.
  tile(t0.id).querySelector('[data-dp=begin]').click();
  P().querySelector('[data-dp=show]').click();
  item(spk[0].id).querySelector('[data-dp=show]').click();
  ok(item(spk[0].id).querySelector('.dp-q-it').textContent===spk[0].q && !item(spk[1].id).querySelector('.dp-q-it'),'a spoken row shows its Italian text once its answer is open');
  P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++'); w.renderDashboard();
  // A situation card says that nothing is spoken.
  {
    const tj=topics.find(x=>x.id==='t-off'); tile(tj.id).querySelector('[data-dp=begin]').click();
    const sitId=tj.cards.find(id=>cards.find(c=>c.id===id).sit), saidId=tj.cards.find(id=>!cards.find(c=>c.id===id).sit);
    const it2=id=>scr().querySelector('.dp-item[data-card="'+id+'"]');
    ok(!!it2(sitId).querySelector('.dp-q-it') && !it2(sitId).querySelector('.dp-audio-only') && !it2(saidId).querySelector('.dp-q-it') && !!it2(saidId).querySelector('.dp-audio-only'),'a situation card shows its text and a spoken card hides it (20261105h)');
    P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  { const ts=topics.find(x=>x.id==='t-curve'); tile(ts.id).querySelector('[data-dp=begin]').click();
    P().querySelector('[data-dp=show]').click();
    ok(!!scr().querySelector('.dp-answer .dp-sit'),'a situation card says that the examiner says nothing there');
    P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // About the test (20261105p): four pages that belong to no topic, each a notes page of its own.
  { const ab=w.eval('DRIVE_ABOUT'), shown=[...panel().querySelectorAll('.dp-about')];
    ok(shown.length===(IT?2:3) && shown.every(e=>e.querySelector('[data-dp=notes]') && !e.querySelector('[data-dp=begin]')) && panel().querySelector('.dp-about-grid').compareDocumentPosition(tile(t0.id))&4,'the About tiles come first, each with one Read button');
    const open=id=>{ panel().querySelector('.dp-about[data-about="'+id+'"] [data-dp=notes]').click(); return $('review-body'); };
    const closeIt=()=>$('review-close-float').click();
    let b=open('a-how'); const tx=b.textContent;
    ok($('review-title').textContent===ab[0][IT?'it':'en'] && (IT? /circolare 28819/.test(tx) && /Dove si svolge/.test(tx) && /Che cosa studiare/.test(tx) && /conclude subito/.test(tx) : /circular 28819/.test(tx) && /Where it takes place/.test(tx) && /even in an empty parking lot/.test(tx) && /What to study\. What you need to know for each part is in the practice topics/.test(tx) && /What ends the test at once/.test(tx)) && !/Part 1: getting ready|Prima fase: la preparazione|Every maneuver begins with a turn signal|Part 3: driving in traffic/.test(tx) && b.querySelectorAll('h4').length===0 && tx.split(/\s+/).length<(IT?1100:2200),'How the test works is short: its own section, where to study, and what ends the test, with no part openings ('+tx.split(/\s+/).length+' words)');
    if(!IT){ const lis=[...b.querySelectorAll('[data-rb]')]; ok(lis.length>20 && lis.filter(e=>e.querySelector(':scope > .rb-it')).length>=lis.length-1,'and its blocks pair with their Italian twins: '+lis.filter(e=>e.querySelector(':scope > .rb-it')).length+' of '+lis.length); }
    closeIt(); b=open('a-sum');
    ok($('review-title').textContent===(IT?'Riepilogo':'Summary') && b.querySelectorAll('ol > li, li').length>=7,'the Summary is a page of its own');
    closeIt();
    if(!IT){ b=open('a-us'); ok($('review-title').textContent==='For American drivers' && b.querySelector('ul').querySelectorAll(':scope > li').length===8 && !b.querySelector('.rb-it') && $('review-lang').classList.contains('hidden'),'For American drivers is English only, with no language switch, and opens at Italiano too');
      ok(b.querySelectorAll('.dt-speak').length===54 && [...b.querySelectorAll('h3')].some(h=>h.textContent.trim()==='Directions the examiner gives' && !h.classList.contains('hidden')),'and closes with Directions the examiner gives, under its own heading, with its 54 spoken lines'); ok(!w.eval('DRIVE_ABOUT').some(a=>a.id==='a-dir'),'no fourth tile'); closeIt(); } }
  // Sync: card by card, the later choice wins, and both devices' cards are kept.
  const a=cards[0].id, b=cards[1].id, c=cards[2].id;
  w.localStorage.setItem('patente_drive_cards',JSON.stringify({[a]:{m:1,t:100},[b]:{m:1,t:300}}));
  w.mergeDriveCards(JSON.stringify({[a]:{m:0,t:200},[b]:{m:0,t:250},[c]:{m:1,t:50}}));
  ok(!w.driveCardMastered(a) && w.driveCardMastered(b) && w.driveCardMastered(c),'the merge is card by card: a later choice wins, an earlier one loses, and a card only the other device knew is kept');
  ok(typeof w.buildProgressBundle().settings.driveCards==='string','the record travels in the sync bundle');
  // The nav's Begin and Resume (20261104y).
  { const nb=$('nav-resume'), lab=()=>$('nav-resume-label').textContent.trim(), hid=()=>nb.classList.contains('hidden');
    w.localStorage.removeItem('patente_drive_last');
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); w.updateResumeButton();
    ok(!hid() && lab()===(IT?'Inizia':'Begin'),'with no card mastered the nav button reads Begin');
    nb.click();
    ok(onDrive() && w.eval('_dp.topic')===t0.id && lab()===(IT?'Riprendi':'Resume'),'it opens the first topic, and then reads Resume');
    P().querySelector('[data-dp=next]').click();
    const open0=P().querySelector('.dp-card').dataset.group; P().querySelector('[data-dp=show]').click(); w.showScreen('exam'); nb.click();
    ok(onDrive() && P().querySelector('.dp-card').dataset.group===open0 && open0===topics[1].id && !!P().querySelector('.dp-answer'),'from another screen Resume returns to the same topic, with its open answer');
    P().querySelector('[data-dp=stop]').click(); w.eval('_dp=null; _dpVer++');
    w.setDriveCardMastered(t0.cards,true); w.renderDashboard(); nb.click();
    ok(w.eval('_dp.topic')===topics[1].id,'with the first topic mastered it starts the next topic');
    P().querySelector('[data-dp=stop]').click();
    w.setDriveCardMastered(cards.map(c=>c.id),true); w.renderDashboard(); w.updateResumeButton();
    ok(hid(),'with every card mastered the button is hidden');
    w.setDriveCardMastered(cards.map(c=>c.id),false); w.eval('_dp=null; _dpVer++'); w.renderDashboard(); }
  // Reviewer comments (20261104u): none outside reviewer mode, one ⚑ per card inside it.
  tile(t0.id).querySelector('[data-dp=begin]').click();
  ok(!P().querySelector('.entry-flag'),'no ⚑ on a card outside reviewer mode');
  w.localStorage.setItem('patente_dev','1'); w.renderDriveScreen();
  const fb=P().querySelector('.dp-item .entry-flag'), cid=P().querySelector('.dp-item').dataset.card;
  ok(!!fb && fb.dataset.fnum==='card: '+cid && scr().querySelectorAll('.entry-flag').length===scr().querySelectorAll('.dp-item').length,'in reviewer mode each row carries one ⚑, named by the card\'s id');
  fb.click();
  const form=P().querySelector('.dp-flagrow > .dev-flag');
  ok(!!form && !!P().querySelector('.dp-item'),'the ⚑ opens the comment form and the card stays');
  ok(JSON.stringify([...form.querySelectorAll('select option')].map(o=>o.value))===JSON.stringify(['cardsaid','cardwrong','cardadd','translation','question','other']),'a card\'s comment form offers choices written for a card');
  form.querySelector('.dev-flag-note').value='wrong step'; form.querySelector('.dev-flag-save').click();
  const rec=w.eval('loadFlags()').find(f=>f.number==='card: '+cid), cc=cards.find(c=>c.id===cid);
  ok(!!rec && rec.note==='wrong step' && rec.topic==='Road test practice' && rec.italian.startsWith(cc.q) && rec.english.startsWith(cc.en),'the saved comment carries the card\'s Italian and English');
  console.log(fails?fails+' FAILED':'all passed'); process.exit(fails?1:0);
},2500);

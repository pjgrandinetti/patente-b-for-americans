// The learner's own records (exam date, exam outcome, foglio rosa, driving
// test) travel between devices on their own clocks, not on the Settings
// dialog's one clock (maintainer, 2026-11-26: the driving test date did not
// sync). Two jsdom windows as two devices; sync is modelled by handing one's
// bundle to the other's mergeDeviceState.
// Run: node scripts/check_record_sync.js (SRC=app.js to test another build).
const fs = require('fs');
let JSDOM; try { ({ JSDOM } = require(process.env.JSDOM || 'jsdom')); } catch { ({ JSDOM } = require('/tmp/node_modules/jsdom')); }
const PUB = require('path').join(__dirname, '..', 'public_html') + '/';
const html = fs.readFileSync(PUB + 'index.html', 'utf8').replace(/<script[^>]*src="app\.js"[^>]*><\/script>/, '');
const SRC = fs.readFileSync(process.env.SRC || (PUB + 'app.js'), 'utf8');
let pass = 0, fail = 0; const ck = (c, m) => { if (c) pass++; else { fail++; console.log('  ✗', m); } };
const wait = ms => new Promise(r => setTimeout(r, ms));
function boot() {
  const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://patente.physyapps.com/', pretendToBeVisual: true });
  const w = dom.window;
  const u = require('util'); w.TextEncoder = u.TextEncoder; w.TextDecoder = u.TextDecoder;
  Object.defineProperty(w, 'crypto', { value: require('crypto').webcrypto, configurable: true });
  w.fetch = async url => {
    const f = String(url).replace(/^https?:\/\/[^/]+\//, '').replace(/^\//, '').split('?')[0];
    const b = fs.readFileSync(PUB + f); return { ok: true, status: 200, json: async () => JSON.parse(b), text: async () => b.toString() };
  };
  w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = function () {};
  const sc = w.document.createElement('script'); sc.textContent = SRC; w.document.body.appendChild(sc);
  return w;
}
const sync = (from, to) => to.mergeDeviceState(JSON.parse(JSON.stringify(from.buildProgressBundle())));
const FR = { iss: '2026-10-30', exp: '2027-10-29' };
(async () => {
  const A = boot(), B = boot();
  await wait(2500);
  // 1. The plain case: A records, B pulls.
  A.saveFoglioRosa(FR); await wait(5);
  A.saveDriveTest({ d: '2026-12-18', a: [] }); await wait(5);
  sync(A, B);
  ck(B.driveTest().d === '2026-12-18', 'a driving test date set on A arrives on B');
  ck(B.foglioRosa() && B.foglioRosa().exp === FR.exp, 'the foglio rosa dates arrive on B');
  // 2. The reported case: B changes an unrelated setting AFTER A records a new
  //    date and BEFORE B has pulled it. B's Settings clock is then the newer one.
  A.saveDriveTest({ d: '2026-12-21', a: [] }); await wait(5);
  B.setQuickMode(false); await wait(5);
  sync(A, B);
  ck(B.driveTest().d === '2026-12-21', 'the date still arrives when B touched a setting in between');
  ck(B.quickMode() === false, 'and B keeps the setting it changed');
  sync(B, A);
  ck(A.driveTest().d === '2026-12-21', 'A keeps its date after pulling B back');
  ck(A.quickMode() === false, 'and A takes B\'s newer setting');
  // 3. Removing the date travels too, and is not undone by the older copy.
  await wait(5); A.saveDriveTest({ d: null, a: [] }); await wait(5);
  sync(A, B);
  ck(B.driveTest().d === null, 'removing the date on A removes it on B');
  sync(B, A);
  ck(A.driveTest().d === null, 'and B does not hand the old date back');
  // 4. Two records changed on two devices both survive.
  await wait(5); A.saveDriveTest({ d: '2026-12-18', a: [] });
  await wait(5); B.saveFoglioRosa({ iss: '2026-10-30', exp: '2027-10-30' }); await wait(5);
  sync(A, B); sync(B, A);
  ck(A.driveTest().d === '2026-12-18' && B.driveTest().d === '2026-12-18', 'the date set on A is on both');
  ck(A.foglioRosa().exp === '2027-10-30' && B.foglioRosa().exp === '2027-10-30', 'the foglio rosa edited on B is on both');
  // 5. The theory exam date and its outcome behave the same way.
  await wait(5); A.localStorage.setItem('patente_exam_outcome', '[]');
  A.setExamDate('2027-01-15'); await wait(5);
  B.setQuickMode(true); await wait(5);
  sync(A, B);
  ck(B.localStorage.getItem('patente_exam_date') === '2027-01-15', 'a theory exam date arrives although B touched a setting');
  // 6. A bundle from a build without the per-record clocks changes nothing it should not.
  const old = JSON.parse(JSON.stringify(B.buildProgressBundle()));
  delete old.settings.recT; old.settings.t = 1; old.settings.driveTest = null;
  A.mergeDeviceState(old);
  ck(A.driveTest().d === '2026-12-18', 'an older build\'s stale bundle does not erase the date');
  const erase = JSON.parse(JSON.stringify(B.buildProgressBundle()));
  delete erase.settings.recT; erase.settings.t = Date.now() + 60000; erase.settings.driveTest = null;
  A.mergeDeviceState(erase);
  ck(A.driveTest().d === '2026-12-18', 'nor does an older build\'s NEWER bundle with no date');
  const give = JSON.parse(JSON.stringify(B.buildProgressBundle()));
  delete give.settings.recT; give.settings.t = Date.now() + 120000;
  give.settings.driveTest = JSON.stringify({ d: '2026-12-22', a: [] });
  A.mergeDeviceState(give);
  ck(A.driveTest().d === '2026-12-22', 'an older build\'s newer bundle may still change the date');
  console.log(fail ? `${pass} passed, ${fail} FAILED` : `all ${pass} record-sync checks passed`);
  process.exit(fail ? 1 : 0);
})();

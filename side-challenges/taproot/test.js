// node test.js
const assert = require('node:assert');
const T = require('./engine.js');

const { reports, errors } = T.parse(T.SAMPLE);
assert.deepStrictEqual(errors, []);
assert.strictEqual(reports.length, 12);

const r = T.analyse(reports);
const names = r.origins.map(o => o.report.source);
assert.deepStrictEqual(names, ['@pipewatch_77', 'Water company', 'Mill St resident', 'Hospital duty officer', 'Anonymous caller'],
  'origins: ' + names.join(', '));
assert.strictEqual(r.origins[0].echoes.length, 7);
assert.ok(r.origins[0].burst);

// the demo moment: counting every report says yes, counting origins says no
assert.strictEqual(r.naive.term, 'Likely', 'naive ' + r.naive.p);
assert.strictEqual(r.term, 'Highly unlikely', 'independent ' + r.p);
assert.strictEqual(r.loadBearing.report.source, 'Water company');

// certainty drift: hedged origin, asserted copy
const drifted = r.origins.filter(o => o.drift).map(o => o.report.source);
assert.deepStrictEqual(drifted, ['@pipewatch_77']);

// pulling a source changes the judgement
const water = reports.find(x => x.source === 'Water company');
assert.ok(T.analyse(reports, new Set([water.id])).p > r.p);

// a denial that quotes the claim is not an echo of it
const denial = T.parse(`09:00 | a | E4 | for | the station is closed due to a chemical leak
09:05 | b | B2 | against | claims the station is closed due to a chemical leak are false`).reports;
assert.strictEqual(T.cluster(denial).length, 2);

// bad input is reported, not swallowed
assert.strictEqual(T.parse('nonsense\n25:00 | a | A1 | for | x').errors.length, 2);
assert.strictEqual(T.analyse([]).term, 'Realistic possibility');
assert.strictEqual(T.parse('2026-13-40 | a | A1 | for | x\n2026-12-01 25:00 | a | A1 | for | x').errors.length, 2);

// live events span days: order and bursts follow the date, not just the clock
const days = T.parse(`2026-12-02 08:00 | late | B2 | for | the port was closed by the navy today
2026-12-01 23:55 | early | C3 | for | the port was closed by the navy today
2026-12-03 | dated | B2 | against | port open, ships moving normally`).reports;
assert.strictEqual(T.cluster(days)[0].report.source, 'early');
assert.strictEqual(T.cluster(days)[0].echoes[0].report.source, 'late');
assert.ok(days[0].minutes - days[1].minutes === 485);

// handles starting with @ stay text in spreadsheets
assert.ok(T.csv(r).includes('"\'@pipewatch_77"'));
assert.ok(T.brief('Was the water tampered with?', r).includes('independent origins'));

// ICD 203: likelihood and confidence never share a sentence
assert.ok(!T.brief('q', r).split(/[.\n]/).some(s => s.includes(r.term.toLowerCase()) && /confidence/i.test(s)));

// the large scenario: viral footage and a copied rumour collapse; strong sources disagree
const big = T.analyse(T.parse(T.SCENARIOS[1].text).reports);
assert.strictEqual(big.origins.length, 12);
assert.strictEqual(big.naive.term, 'Highly likely');
assert.strictEqual(big.term, 'Realistic possibility');
assert.strictEqual(big.origins.find(o => o.report.source === '@kessel_spotter').echoes.length, 13);
assert.ok(big.origins.some(o => o.report.source === 'VerifyDesk'), 'a debunk quoting the image is not an echo');

// CSV round trip: our own export imports back, handles and all
const back = T.fromCsv(T.csv(r));
assert.ok(!back.error, back.error);
assert.deepStrictEqual(T.parse(back.text).reports.map(x => x.source), r.origins.map(o => o.report.source));
assert.strictEqual(T.parse(T.fromCsv('time,source,reliability,credibility,stance,text\n09:00,"Smith, J",B,2,for,"said ""yes""\nthen left"').text).reports[0].text, 'said "yes" then left');
assert.ok(T.fromCsv('a,b\n1,2').error);

// same link and same source both mean "not independent"
const link = T.analyse(T.parse('09:00 | Blog A | D4 | for | Leak shows the plan https://ex.ample/doc1\n09:30 | Paper B | C3 | for | New documents emerge, see https://ex.ample/doc1').reports);
assert.strictEqual(link.origins.length, 1);
assert.strictEqual(link.origins[0].echoes[0].reason, 'same link');
const self = T.analyse(T.parse('09:00 | Ann | C3 | for | the bridge is closed\n10:00 | Ann | C3 | for | totally different words about traffic\n11:00 | Ann | C3 | against | it reopened').reports);
assert.strictEqual(self.origins.length, 2, 'same source, same stance folds; a change of stance does not');

// collection tasks point at the weak spots
const todo = T.tasks(r).join('\n');
assert.ok(todo.includes('Corroborate Water company'));
assert.ok(todo.includes('Go back to @pipewatch_77'));
assert.ok(todo.includes('coordinated amplification'));
assert.ok(T.brief('q', r).includes('## Collection tasks'));

// the timeline ends where the analysis ends
const tl = T.timeline(reports);
assert.strictEqual(tl[tl.length - 1].p, r.p);
assert.ok(tl[0].p > 0.5 && tl[tl.length - 1].p < 0.5, 'origins view starts for, ends against');
assert.strictEqual(big.origins.length, 12);

console.log(`ok: ${reports.length} reports -> ${r.origins.length} origins; every-report ${r.naive.term} (${r.naive.p.toFixed(2)}) vs origins ${r.term} (${r.p.toFixed(2)}), ${r.confidence} confidence`);

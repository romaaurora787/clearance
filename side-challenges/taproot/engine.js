// Taproot engine: collapse echoes into independent origins, then judge the claim from origins only.
// Runs in the browser (script tag) and in node (require).
(function (root) {
  'use strict';

  // ---- calibration knobs. These weights are our assumption, not a standard. ----
  const RELIABILITY = { A: 1, B: 0.8, C: 0.6, D: 0.35, E: 0.15, F: 0.25 };   // Admiralty letter
  const CREDIBILITY = { 1: 1, 2: 0.8, 3: 0.6, 4: 0.35, 5: 0.15, 6: 0.4 };    // Admiralty digit
  const EVIDENCE_STRENGTH = 1.5;  // log-odds moved by one A1 origin
  const SAME_TEXT = 0.4;          // share of the shorter post's word triples found in the other
  const BURST = { copies: 3, minutes: 10 };

  const BANDS = [ // UK PHIA yardstick; gaps between bands split at the midpoint
    [0.075, 'Remote chance'], [0.225, 'Highly unlikely'], [0.375, 'Unlikely'],
    [0.525, 'Realistic possibility'], [0.775, 'Likely'], [0.925, 'Highly likely'],
    [1.01, 'Almost certain'],
  ];
  const HEDGED = /\b(may|might|maybe|possibly|reportedly|apparently|allegedly|unconfirmed|not confirmed|no confirmation|rumou?r|i think|i hear|seems|not sure|wonder|could be|can't confirm)\b/i;
  const ASSERTED = /\b(confirmed|definitely|official|proven|breaking|certainly|100%)/i;

  // One report per line:  YYYY-MM-DD HH:MM (or a date, or HH:MM) | source | grade | for/against/neutral | text
  function parse(input) {
    const reports = [], errors = [];
    input.split(/\r?\n/).forEach((line, i) => {
      if (!line.trim() || line.trim().startsWith('#')) return;
      const parts = line.split('|').map(s => s.trim());
      const [time, source, grade, stance] = parts;
      const text = parts.slice(4).join(' | ');
      // ponytail: dates count as UTC days; an HH:MM-only line sorts before every dated line, so don't mix them
      const t = /^(\d{4}-\d{2}-\d{2})?\s*(?:([01]?\d|2[0-3]):([0-5]\d))?$/.exec(time || '');
      const day = t && t[1] ? Date.parse(t[1] + 'T00:00Z') / 60000 : 0;
      const g = /^([A-F])([1-6])$/i.exec(grade || '');
      const s = (stance || '').toLowerCase();
      if (!t || !(t[1] || t[2]) || Number.isNaN(day) || !source || !g || !['for', 'against', 'neutral'].includes(s) || !text) {
        errors.push(`Line ${i + 1}: expected "YYYY-MM-DD HH:MM (or a date, or HH:MM) | source | A1-F6 | for/against/neutral | text"`);
        return;
      }
      reports.push({
        id: reports.length, time, minutes: day + (t[2] ? t[2] * 60 + +t[3] : 0), source, text,
        grade: g[1].toUpperCase() + g[2], stance: s,
        certainty: HEDGED.test(text) ? -1 : ASSERTED.test(text) ? 1 : 0,
      });
    });
    return { reports, errors };
  }

  function triples(text) {
    const words = text.toLowerCase().replace(/https?:\/\/\S+/g, ' ').match(/[a-z0-9']+/g) || [];
    const out = new Set();
    for (let i = 0; i + 2 < words.length; i++) out.add(words.slice(i, i + 3).join(' '));
    return out;
  }

  // ponytail: word-triple overlap catches copy-paste and light edits, not paraphrase or translation.
  // Upgrade path: sentence embeddings. Until then, add "via @source" to a line you know is a copy.
  function why(early, late) {
    if (early.stance !== late.stance) return null; // a denial quoting a claim is not an echo of it
    const media = /\[img:([\w-]+)\]/.exec(late.text);
    if (media && early.text.includes(media[0])) return 'same image';
    if ((early.text.match(/https?:\/\/\S+/g) || []).some(u => late.text.includes(u))) return 'same link';
    // whole-name match only; names under 4 characters would match ordinary words
    const name = early.source.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    if (early.source.length >= 4 && new RegExp(`(^|[^\\w@])${name}($|\\W)`, 'i').test(late.text)) return 'cites it';
    const a = triples(early.text), b = triples(late.text);
    const small = Math.min(a.size, b.size);
    if (!small) return null;
    let shared = 0;
    for (const x of a) if (b.has(x)) shared++;
    return shared / small >= SAME_TEXT ? 'near-identical text' : null;
  }

  // ponytail: O(n^2) pairwise compare, fine for a few thousand reports.
  function cluster(reports) {
    const ordered = [...reports].sort((a, b) => a.minutes - b.minutes || a.id - b.id);
    const origins = [], home = new Map();
    for (const r of ordered) {
      let found = null;
      for (const [other, origin] of home) {
        const reason = why(other, r);
        if (reason) { found = { origin, reason, parent: other }; break; }
      }
      // a source repeating itself is not corroboration, even in new words
      if (!found) for (const [other, origin] of home) {
        if (other.source.toLowerCase() === r.source.toLowerCase() && other.stance === r.stance) { found = { origin, reason: 'same source', parent: other }; break; }
      }
      if (found) {
        found.origin.echoes.push({ report: r, reason: found.reason, parent: found.parent });
        home.set(r, found.origin);
      } else {
        const origin = { report: r, echoes: [] };
        origins.push(origin);
        home.set(r, origin);
      }
    }
    return origins;
  }

  const weight = r => RELIABILITY[r.grade[0]] * CREDIBILITY[r.grade[1]];
  const sign = r => (r.stance === 'for' ? 1 : r.stance === 'against' ? -1 : 0);
  const probability = reports =>
    1 / (1 + Math.exp(-EVIDENCE_STRENGTH * reports.reduce((sum, r) => sum + sign(r) * weight(r), 0)));
  const term = p => BANDS.find(([upper]) => p < upper)[1];

  function confidence(live) {
    const sided = live.filter(r => sign(r));
    const strong = sided.filter(r => weight(r) >= 0.45);
    const up = sided.filter(r => sign(r) > 0).reduce((s, r) => s + weight(r), 0);
    const down = sided.filter(r => sign(r) < 0).reduce((s, r) => s + weight(r), 0);
    const contested = Math.min(up, down) > 0.5 * Math.max(up, down);
    if (strong.length >= 3 && !contested) return 'High';
    if (strong.length >= 2) return 'Moderate';
    return 'Low';
  }

  function drift(origin) {
    const worst = origin.echoes.filter(e => e.report.certainty > origin.report.certainty)
      .sort((a, b) => b.report.certainty - a.report.certainty || a.report.minutes - b.report.minutes)[0];
    return worst ? worst.report : null;
  }

  function burst(origin) {
    const times = [origin.report, ...origin.echoes.map(e => e.report)].map(r => r.minutes);
    return times.some(start => times.filter(t => t >= start && t - start <= BURST.minutes).length > BURST.copies);
  }

  // excluded: ids of origin reports the analyst has pulled out
  function analyse(reports, excluded = new Set()) {
    const origins = cluster(reports);
    for (const o of origins) { o.drift = drift(o); o.burst = burst(o); }
    const live = origins.map(o => o.report).filter(r => !excluded.has(r.id));
    const p = probability(live);
    let loadBearing = null;
    for (const r of live.filter(x => sign(x))) {
      const without = probability(live.filter(x => x !== r));
      const shift = Math.abs(p - without);
      if (!loadBearing || shift > loadBearing.shift) loadBearing = { report: r, shift, p: without, term: term(without) };
    }
    const naive = probability(reports.filter(r => !excluded.has(r.id)));
    return {
      origins, p, term: term(p), confidence: confidence(live), loadBearing,
      naive: { p: naive, term: term(naive) },
    };
  }

  // Direction for the next cycle: what to collect to make this judgement sounder
  function tasks(result, excluded = new Set()) {
    const live = result.origins.filter(o => !excluded.has(o.report.id));
    const out = [], lb = result.loadBearing;
    if (lb) out.push(`Corroborate ${lb.report.source} (${lb.report.grade}, ${lb.report.stance}) from an independent source. Without it the judgement moves to ${lb.term.toLowerCase()}.`);
    const lean = result.p >= 0.5 ? 1 : -1, side = lean > 0 ? 'for' : 'against';
    const strong = live.filter(o => sign(o.report) === lean && weight(o.report) >= 0.45);
    if (strong.length < 2) out.push(`${strong.length ? 'Only one strong independent origin supports' : 'No strong independent origin supports'} the leading view (${side}). Task a second, independent source before reporting.`);
    const top = s => live.filter(o => sign(o.report) === s).sort((a, b) => weight(b.report) - weight(a.report))[0];
    const f = top(1), a = top(-1);
    if (f && a && weight(f.report) >= 0.45 && weight(a.report) >= 0.45)
      out.push(`Resolve ${f.report.source} (for) against ${a.report.source} (against). What would each expect to be seen next, and can that be checked?`);
    for (const o of live.filter(o => o.drift)) out.push(`Go back to ${o.report.source}. ${o.drift.source} states firmly what it only hedged.`);
    for (const o of live.filter(o => o.burst)) out.push(`Check the accounts that copied ${o.report.source} within minutes for coordinated amplification: account age, shared wording, timing.`);
    return out.length ? out : ['No obvious gaps. Keep watching for new independent origins.'];
  }

  // how belief would have looked at each moment, counting every report vs origins only
  // ponytail: re-runs analyse per step, sampled to 60 steps; make it incremental if imports get large
  function timeline(reports, excluded = new Set()) {
    const times = [...new Set(reports.map(r => r.minutes))].sort((a, b) => a - b);
    const step = Math.max(1, Math.ceil(times.length / 60));
    const picked = times.filter((_, i) => i % step === 0 || i === times.length - 1);
    return picked.map(m => {
      const r = analyse(reports.filter(x => x.minutes <= m), excluded);
      return { minutes: m, naive: r.naive.p, p: r.p };
    });
  }

  function brief(claim, result, excluded = new Set()) {
    const live = result.origins.filter(o => !excluded.has(o.report.id));
    const line = o => `| ${o.report.time} | ${o.report.source} | ${o.report.grade} | ${o.report.stance} | ${o.echoes.length} | ${o.report.text.replace(/\|/g, '/')} |`;
    const lb = result.loadBearing;
    const drifted = live.filter(o => o.drift);
    const count = result.origins.reduce((n, o) => n + 1 + o.echoes.length, 0);
    return [
      '# EXERCISE: intelligence assessment', '',
      `**Question:** ${claim}`, '',
      '## Bottom line',
      `It is **${result.term.toLowerCase()}** that this is true. Analytical confidence is **${result.confidence.toLowerCase()}**.`,
      `${count} reports reduce to ${result.origins.length} independent origins.`, '',
      '## What the judgement depends on',
      lb ? `Most sensitive to ${lb.report.source} (${lb.report.grade}, ${lb.report.stance}). Without it: ${lb.term.toLowerCase()}.` : 'No evidence for or against.',
      '', '## Origins', '| Time | Source | Grade | Stance | Echoes | Report |', '|---|---|---|---|---|---|',
      ...live.map(line), '',
      '## Warnings',
      ...(drifted.length ? drifted.map(o => `- Certainty inflated: ${o.report.source} → ${o.drift.source} (${o.drift.time}) states it more firmly than the origin.`) : ['- No certainty drift found.']),
      ...live.filter(o => o.burst).map(o => `- Possible coordinated amplification of ${o.report.source}'s claim.`),
      '', '## Collection tasks',
      ...tasks(result, excluded).map(t => `- ${t}`),
      '', '## Analyst to complete',
      '- Alternative explanations and why they rank lower:',
      '- Information gaps:',
      '- This judgement would change if:',
      '- Valid until (time):',
      '- Recommended action:', '',
      '_Probability terms follow the PHIA yardstick. Numbers behind them come from our own weighting of Admiralty grades and are a prompt for the analyst, not a verdict._',
    ].join('\n');
  }

  // spreadsheet formula injection: handles like "@name" or "=..." must stay text
  const cell = v => `"${String(v).replace(/^([=+\-@\t\r])/, "'$1").replace(/"/g, '""')}"`;
  const csv = result => [
    ['time', 'source', 'grade', 'stance', 'echoes', 'text'],
    ...result.origins.map(o => [o.report.time, o.report.source, o.report.grade, o.report.stance, o.echoes.length, o.report.text]),
  ].map(row => row.map(cell).join(',')).join('\n');

  // RFC 4180-style CSV: quoted cells may hold commas, quotes ("") and line breaks
  function csvRows(s) {
    const rows = []; let row = [], cell = '', q = false;
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (q) { if (c === '"') { if (s[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
      else if (c === '"') q = true;
      else if (c === ',') { row.push(cell); cell = ''; }
      else if (c === '\n' || c === '\r') { if (c === '\r' && s[i + 1] === '\n') i++; row.push(cell); rows.push(row); row = []; cell = ''; }
      else cell += c;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows.filter(r => r.some(c => c.trim()));
  }

  // CSV with a header row (time, source, grade or reliability + credibility, stance, text) -> report lines
  function fromCsv(input) {
    const rows = csvRows(input.replace(/^﻿/, ''));
    if (!rows.length) return { error: 'The CSV file is empty.' };
    const head = rows[0].map(h => h.trim().toLowerCase());
    const col = (...names) => head.findIndex(h => names.includes(h));
    const t = col('time', 'date', 'datetime'), s = col('source'), g = col('grade'), rel = col('reliability'),
      cred = col('credibility'), st = col('stance'), x = col('text', 'report');
    if (t < 0 || s < 0 || st < 0 || x < 0 || (g < 0 && (rel < 0 || cred < 0)))
      return { error: 'The CSV needs a header row with: time, source, grade, stance, text' };
    const un = v => (v || '').replace(/^'(?=[=+\-@\t\r])/, ''); // undo our own export's formula guard
    const flat = v => un(v).replace(/[|\r\n]+/g, ' ').trim();
    const line = r => [flat(r[t]), flat(r[s]), g >= 0 ? flat(r[g]) : flat(r[rel]) + flat(r[cred]), flat(r[st]),
      un(r[x]).replace(/[\r\n]+/g, ' ').trim()].join(' | ');
    return { text: rows.slice(1).map(line).join('\n') };
  }

  // Fictional demo scenario
  const SAMPLE = `# HH:MM | source | grade | for/against/neutral | text
08:02 | @pipewatch_77 | E4 | for | My tap water smells odd this morning, wonder if Harbourford treatment works got hacked? Not sure
08:09 | @HarbourAlerts_ | E4 | for | Tap water smells odd, Harbourford treatment works possibly hacked
08:11 | @citywatch_uk | E4 | for | BREAKING: Harbourford treatment works hacked, do not drink the tap water h/t @pipewatch_77
08:12 | @mcr_now | E4 | for | BREAKING: Harbourford treatment works hacked, do not drink the tap water!!
08:12 | @north_eye | E4 | for | Harbourford treatment works hacked, do not drink the tap water. Share now
08:13 | @daily_harbour | E4 | for | CONFIRMED: Harbourford treatment works hacked, do not drink the water via @citywatch_uk
08:25 | Harbour Gazette | B3 | for | Hackers have tampered with Harbourford water, according to @daily_harbour
08:40 | Regional Wire | B3 | for | Water tampering confirmed in Harbourford, Harbour Gazette reports
08:30 | Water company | B2 | against | Mains flushing on the east side may cause a chlorine smell. No cyber incident detected
08:35 | Mill St resident | C2 | against | Crew with flushing equipment on Mill Street since 7am, water cloudy then cleared
08:50 | Hospital duty officer | B3 | neutral | No admissions linked to drinking water so far today
08:55 | Anonymous caller | D4 | for | My neighbour at the works says control screens were behaving strangely last night`;

  // Fictional larger scenario: viral footage, a copied rumour, and two strong sources that disagree
  const SAMPLE_BIG = `# HH:MM | source | grade | for/against/neutral | text
05:40 | Haulier on route 9 | C3 | neutral | Route 9 west of Kessel closed overnight by military police, told to divert
05:50 | Forest road farmer | C2 | for | Heard tracked vehicles on the forest road all night, the ground is churned up this morning
06:05 | @kessel_spotter | E4 | for | Tanks heading toward the Kessel crossing? Can't confirm, could be old footage [img:convoy-01]
06:11 | @borderwatch_eu | E4 | for | Tanks moving to Kessel right now [img:convoy-01]
06:14 | @osint_flash | E4 | for | BREAKING: Varnian armour heading for Kessel crossing [img:convoy-01]
06:15 | @eastfront_news | E4 | for | BREAKING: Varnian armour heading for Kessel crossing [img:convoy-01]
06:16 | @mil_tracker99 | E4 | for | Varnian tanks at Kessel. This is happening [img:convoy-01]
06:18 | @realtalk_kessel | E5 | for | CONFIRMED Varnian tanks massing at Kessel [img:convoy-01]
06:22 | @viral_hub | E5 | for | Varnian tanks at Kessel, RT [img:convoy-01]
06:25 | @war_updates | E4 | for | Kessel: Varnian armour on the move [img:convoy-01]
06:31 | @news_aggregator | E4 | for | Video: tanks near the Kessel crossing [img:convoy-01]
06:40 | @newsroom_live | E4 | for | Reports of Varnian tanks massing near Kessel, footage via @kessel_spotter
06:50 | @varnia_insider | D5 | for | Sources tell me the assault on Kessel begins tonight after dark
07:02 | @kessel_now | E5 | for | The assault on Kessel begins tonight after dark, sources say
07:03 | @truth_east | E5 | for | Assault on Kessel begins tonight after dark. Prepare
07:04 | @alert_central | E5 | for | URGENT the assault on Kessel begins tonight after dark
07:06 | @frontline_feed | E5 | for | assault on Kessel begins tonight after dark, share widely
07:10 | Continental Wire | B3 | for | Social media footage appears to show Varnian armour near the Kessel crossing, posted by @kessel_spotter
07:20 | @patriot_kessel | E5 | for | They say the assault on Kessel begins tonight after dark
07:30 | Morning Herald | C3 | for | Varnian tanks reported near Kessel, Continental Wire says
07:45 | Talk radio host | E4 | for | Everyone is saying it, Varnian tanks are at Kessel, the Morning Herald has it
08:00 | Varnian Defence Ministry | C3 | against | Units in the western district are on a scheduled winter exercise. No movement toward the border
08:05 | Evening Courier | C3 | for | Fears of a Varnian build-up as footage of tanks near Kessel spreads, Continental Wire reports
08:10 | @drone_dave | E3 | for | Flew near the river road at dawn, saw a column of covered lorries heading west, no tanks visible
08:20 | VerifyDesk | B2 | against | The convoy footage circulating since 06:05 matches 2019 exercise video, reverse image search finds the original [img:convoy-01]
08:30 | Varnia State TV | C4 | against | Defence ministry: western units on scheduled winter exercise, no movement toward the border
08:45 | @factcheck_fan | D3 | against | VerifyDesk says the Kessel tank footage is from 2019
09:00 | Morning Herald | C3 | against | Correction: footage of tanks near Kessel is old, VerifyDesk finds
09:40 | OrbitView | B2 | for | Imagery from 09:10 shows about 30 armoured vehicles at a staging area 12 km west of the Kessel crossing, not present on Monday
09:55 | Kessel border police | B2 | against | Crossing open, traffic normal, no military vehicles seen at or near the checkpoint this morning
10:05 | @sat_nerd | D3 | for | New OrbitView imagery: around 30 armoured vehicles at a staging area 12 km west of the Kessel crossing
10:20 | @kessel_local | C3 | against | Kessel border police say the crossing is open and traffic is normal
10:30 | Continental Wire | B3 | for | Satellite firm OrbitView says about 30 armoured vehicles are at a staging area near Kessel
11:00 | Foreign Office travel advice | B2 | neutral | Travel advice for the Kessel region unchanged, situation being monitored
11:10 | Morning Herald | C3 | for | Satellite pictures show armoured vehicles 12 km from Kessel, OrbitView says
11:20 | Civil aviation notice | A2 | neutral | No airspace restrictions issued for the Kessel region
11:50 | Kessel mayor | C2 | neutral | Schools open as normal, the council is monitoring reports`;

  const SCENARIOS = [
    { name: 'Harbourford water', claim: 'Has Harbourford water treatment been hacked? (fictional)', text: SAMPLE },
    { name: 'Kessel border', claim: 'Is Varnia massing armour to cross at Kessel? (fictional)', text: SAMPLE_BIG },
  ];

  const api = { parse, cluster, analyse, brief, csv, term, weight, fromCsv, tasks, timeline, BANDS, SAMPLE, SCENARIOS };
  if (typeof module !== 'undefined') module.exports = api;
  else root.Taproot = api;
})(this);

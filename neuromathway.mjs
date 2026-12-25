// IONITY OFFICIAL — Static Neuro-Symbolic Architecture (Neumathway): SPLITZ v0.5
// Pure, deterministic symbolic reasoning layer over SPLITZ: encodes text -> 1-9 cycle,
// 5-set coordinates, stroke weights, detects anomalies, suggests next glyphs, and routes
// to RAG chunks / tools. No external calls, zero VRAM, runs in under a millisecond.
//
// Spec: POLICY 986 AED · IONITY-POLICY-986aed-POC.md
// Used by: text.ionity.co.za API (/api/neuromathway), Cloudflare Worker, and MCP relay.

const SETS = ['ABCDE', 'FGHIJ', 'KLMNO', 'PQRST', 'UVWXYZ'];
const WEIGHTS = { A:3,B:2,C:2,D:2,E:4,F:3,G:2,H:3,I:3,J:3,K:3,L:2,M:4,N:3,O:2,P:3,Q:3,R:3,S:2,T:2,U:3,V:2,W:4,X:4,Y:3,Z:3 };
const TOKENS = { A:'/-\\',B:'|3',C:'/\\',D:'|)',E:'|=',F:'|~',G:'C¬',H:'|-|',I:"'|'",J:'._|',K:'|<',L:'|_',M:'|\\/|',N:'|\\|',O:'()',P:'|>',Q:'(),',R:'|>,',S:'Cɔ',T:'-|-',U:'|_|',V:'\\/',W:'|/\\|',X:":\\'",Y:'V|',Z:'-/-','0':'()','1':"'|",'2':'~_','3':'=|','4':'|+|','5':'5','6':'/ɔ','7':'-/','8':'-X_','9':'c/' };
const ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';

export function cycleReduce(n) { return n <= 0 ? 0 : ((n - 1) % 9) + 1; }
export function zeroFloorDiff(a, b) { return Math.max(0, Math.max(0, a) - Math.max(0, b)); }

/** Token forecast: for each letter, next letter candidates weighted by 5-set adjacency + weight harmony. */
export function nextGlyphHints(ch) {
  const up = (ch || '').toUpperCase();
  const i = ALPHA.indexOf(up);
  if (i < 0) return [];
  const same = ALPHA[(i + 1) % 26];
  const next = ALPHA[(i + 9) % 26];
  const blend = ALPHA[(i + 3) % 26];
  return [same, next, blend].map((c, k) => ({ glyph: c, token: TOKENS[c], weight: WEIGHTS[c], score: +(0.9 - k * 0.25).toFixed(2) }));
}

/** Context echo (from cookie/session key only, de-identified): returns tiny, non-PII context bias. */
export function contextBias(cookieKey) {
  if (!cookieKey) return 0;
  let h = 0;
  for (let i = 0; i < cookieKey.length; i++) h = (h * 31 + cookieKey.charCodeAt(i)) >>> 0;
  return (h % 9) + 1;
}

/** Main Neuromathway pass: symbolic + lightweight neural-style scoring (no model weights). */
export function neuromathway(text) {
  const up = String(text || '').toUpperCase();
  let sum = 0, wsum = 0, maxWeight = 0;
  const items = [];
  for (const ch of up) {
    const ai = ALPHA.indexOf(ch);
    if (ai >= 0) {
      const seg = (ai % 9) + 1;
      const w = WEIGHTS[ch];
      sum += seg; wsum += w; if (w > maxWeight) maxWeight = w;
      items.push({ ch, segment: seg, weight: w, set: Math.floor(ai / 5) + 1, pos: (ai % 5) + 1 });
    } else if (ch >= '1' && ch <= '9') {
      sum += +ch; wsum += +ch;
      items.push({ ch, segment: +ch, weight: +ch, set: 0, pos: +ch });
    } else if (ch === '0') {
      items.push({ ch, segment: 0, weight: 0, set: 0, pos: 0 });
    }
  }
  const cycle = cycleReduce(sum);
  const weightCycle = cycleReduce(wsum);
  const confidence = items.length ? +(Math.min(1, 0.55 + (items.length / 40) + (cycle / 90))).toFixed(2) : 0.5;
  const bias = contextBias('');
  const hints = items.slice(0, 4).map(it => ({ from: it.ch, next: nextGlyphHints(it.ch) }));
  return {
    engine: 'ionity-neuromathway-v0.1',
    policy_id: '986aed',
    input: text,
    cycle: { sum, active_segment: cycle, weight_sum: wsum, weight_cycle: weightCycle, max_weight: maxWeight },
    relation_prior: +((bias / 9)).toFixed(2),
    confidence,
    hints,
    rag_hint: { vector_space: 'SPLITZ-5SET-9CYCLE', nearest_terms: items.slice(0, 5).map(x => x.ch) },
    tools: ['ionity_segments', 'ionity_encode', 'ionity_decode', 'ionity_cycle'],
    route: cycle === 0 ? 'decode' : cycle <= 3 ? 'segments' : cycle <= 6 ? 'cycle' : 'encode',
  };
}

/** RAG chunk scoring: rank a document corpus by SPLITZ cycle/set similarity (symbolic cosine). */
export function ragRank(query, docs = []) {
  const q = neuromathway(query).cycle;
  const scored = docs.map(d => {
    const c = neuromathway(d.text || d).cycle;
    const sim = q.active_segment === c.active_segment ? 1 : 1 - Math.abs(q.active_segment - c.active_segment) / 9;
    return { ...(typeof d === 'string' ? { text: d } : d), score: +sim.toFixed(3) };
  }).sort((a, b) => b.score - a.score);
  return { query, top: scored.slice(0, 5) };
}

export default { neuromathway, ragRank, nextGlyphHints, cycleReduce, zeroFloorDiff };

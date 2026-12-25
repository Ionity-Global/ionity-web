
/* Ionity Global — text.ionity.co.za static API + MCP helper.
   Works in browsers (Web Crypto SHA-256 -> deterministic local codec) and
   Node/Deno/Bun (fetch). Exposes window.IonityAPI and module.exports. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.IonityAPI = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  const SETS = ["ABCDE", "FGHIJ", "KLMNO", "PQRST", "UVWXYZ"];
  const WEIGHTS = { A: 3, B: 2, C: 2, D: 2, E: 4, F: 3, G: 2, H: 3, I: 3, J: 3, K: 3, L: 2, M: 4, N: 3, O: 2, P: 3, Q: 3, R: 3, S: 2, T: 2, U: 3, V: 2, W: 4, X: 4, Y: 3, Z: 3 };
  const TEXT_STENCIL = {
    A: "/-\\", B: "|3", C: "/\\", D: "|)", E: "|=", F: "|~", G: "C¬", H: "|-|", I: "'|'", J: "._|",
    K: "|<", L: "|_", M: "|\\/|", N: "|\\|", O: "()", P: "|>", Q: "(),", R: "|>,", S: "Cɔ", T: "-|-",
    U: "|_|", V: "\\/", W: "|/\\|", X: ",\\'", Y: "V|", Z: "-/-",
    "0": "()", "1": "'|", "2": "~_", "3": "=|", "4": "|+|", "5": "5", "6": "/ɔ", "7": "-/", "8": "-X_", "9": "c/",
    "!": "'!", "?": "^?", ".": "·", ",": ",", ":": ":", ";": ";", "-": "-", "+": "+", "=": "=", "*": "*",
    "/": "/", "\\": "\\", "^": "^", "<": "<", ">": ">", "(": "(", ")": ")", "[": "[", "]": "]", "{": "{", "}": "}",
    "|": "|", "_": "_", "~": "~", "@": "@", "#": "#", "$": "$", "%": "%", "&": "&", " ": "   "
  };
  const REV = {}, REV_LONG = [];
  for (const [ch, tok] of Object.entries(TEXT_STENCIL)) if (ch !== " ") REV[tok] = ch;
  for (const [ch, tok] of Object.entries(TEXT_STENCIL)) if (ch !== " ") REV_LONG.push([ch, tok]);
  REV_LONG.sort((a, b) => b[1].length - a[1].length);

  function cycleReduce(n) { return n <= 0 ? 0 : ((n - 1) % 9) + 1; }
  function zeroFloorDiff(a, b) { return Math.max(0, Math.max(0, a) - Math.max(0, b)); }
  function toTextStencil(text) {
    return text.toUpperCase().split(" ").map(w => [...w].map(c => TEXT_STENCIL[c] || c).join(" ")).join("   ");
  }
  function fromTextStencil(encoded) {
    return encoded.split("   ").map(w => w.split(" ").filter(Boolean).map(tok => {
      if (REV[tok]) return REV[tok];
      let out = "", i = 0;
      while (i < tok.length) {
        let hit = false;
        for (const [ch, t] of REV_LONG) if (tok.startsWith(t, i)) { out += ch; i += t.length; hit = true; break; }
        if (!hit) out += tok[i++];
      }
      return out;
    }).join("")).join(" ");
  }
  function toSegments(text) {
    let weightTotal = 0; const breakdown = [];
    const words = text.toUpperCase().split(" ").map(word => {
      let out = "";
      for (const ch of word) {
        let found = false;
        for (let s = 0; s < SETS.length; s++) {
          const p = SETS[s].indexOf(ch);
          if (p >= 0) { out += `${p + 1},${s + 1}.`; breakdown.push({ char: ch, pos: p + 1, set: s + 1, code: `${p + 1},${s + 1}.`, weight: WEIGHTS[ch] }); weightTotal += WEIGHTS[ch]; found = true; break; }
        }
        if (!found && ch >= "0" && ch <= "9") { out += `0,${ch}.`; breakdown.push({ char: ch, pos: 0, set: +ch, code: `0,${ch}.`, weight: +ch }); weightTotal += +ch; }
      }
      return out;
    }).filter(Boolean);
    return { policy_id: "986aed", plain: text, encoded: words.join(" "), weight_sum: weightTotal, weight_cycle_1_9: cycleReduce(weightTotal), breakdown };
  }
  function fromSegments(code) {
    return code.trim().split(/\s+/).map(w => w.split(".").filter(Boolean).map(tok => {
      const m = tok.match(/^(\d+),(\d+)$/); if (!m) return tok;
      const p = +m[1], s = +m[2];
      if (p === 0) return String(s);
      return (SETS[s - 1] && SETS[s - 1][p - 1]) ? SETS[s - 1][p - 1] : tok;
    }).join("")).join(" ");
  }
  const ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
  function cycle(text) {
    let total = 0; const items = [];
    for (const ch of text.toUpperCase()) {
      const ai = ALPHA.indexOf(ch);
      if (ai >= 0) { const seg = (ai % 9) + 1; total += seg; items.push({ char: ch, segment: seg, token: TEXT_STENCIL[ch] }); }
      else if (ch >= "1" && ch <= "9") { const seg = +ch; total += seg; items.push({ char: ch, segment: seg, token: TEXT_STENCIL[ch] }); }
      else if (ch === "0") items.push({ char: "0", segment: 0, token: TEXT_STENCIL["0"] });
    }
    return { text, items, raw_sum: total, completed_cycles: total > 0 ? Math.floor(total / 9) : 0, active_segment: cycleReduce(total) };
  }
  function toPua(text) {
    return [...text].map(ch => { const cp = ch.codePointAt(0); return cp >= 0x20 && cp <= 0x7E ? String.fromCodePoint(0xE000 + cp - 0x20) : ch; }).join("");
  }
  function fromPua(text) {
    return [...text].map(ch => { const cp = ch.codePointAt(0); return cp >= 0xE000 && cp <= 0xE05E ? String.fromCharCode(0x20 + cp - 0xE000) : ch; }).join("");
  }
  function spec() { return fetch(new URL("./ionity.schema.json", location.href).toString()).then(r => r.json()); }

  const MCP_ENDPOINT = "https://text.ionity.co.za/api/mcp";
  async function mcp(method, params) {
    const r = await fetch(MCP_ENDPOINT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: Date.now() % 100000, method, params: params || {} })
    });
    return r.json();
  }
  return { SETS, WEIGHTS, TEXT_STENCIL, cycleReduce, zeroFloorDiff, toTextStencil, fromTextStencil, toSegments, fromSegments, cycle, toPua, fromPua, spec, mcp, MCP_ENDPOINT };
});

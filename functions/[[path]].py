"""
Ionity Global — Cloudflare Pages Function Router for text.ionity.co.za.

Serves all static files from the site root and implements the hosted MCP
Streamable-HTTP endpoint (/mcp and /api/mcp) plus, if KV is bound as
`IONITY_STORE`, persistent stateless segment storage tools:
  store_put, store_get, store_list, store_del, store_stat
and any live MCP tool definitions published by the Ionity control plane.
"""
import json
from urllib.parse import parse_qs, urlparse

# ---- SPLITZ v0.5 (POLICY-986aed) core data ----
TEXT_STENCIL = {
    "A": "/-\\", "B": "|3", "C": "/\\", "D": "|)", "E": "|=",
    "F": "|~", "G": "C¬", "H": "|-|", "I": "'|'", "J": "._|",
    "K": "|<", "L": "|_", "M": "|\\/|", "N": "|\\|", "O": "()",
    "P": "|>", "Q": "(),", "R": "|>,", "S": "Cɔ", "T": "-|-",
    "U": "|_|", "V": "\\/", "W": "|/\\|", "X": ",\\'", "Y": "V|",
    "Z": "-/-",
    "0": "()", "1": "'|", "2": "~_", "3": "=|", "4": "|+|",
    "5": "5", "6": "/ɔ", "7": "-/", "8": "-X_", "9": "c/",
    "!": "'!", "?": "^?", ".": "·", ",": ",", ":": ":", ";": ";",
    "-": "-", "+": "+", "=": "=", "*": "*", "/": "/", "\\": "\\",
    "^": "^", "<": "<", ">": ">", "(": "(", ")": ")", "[": "[",
    "]": "]", "{": "{", "}": "}", "|": "|", "_": "_", "~": "~",
    "@": "@", "#": "#", "$": "$", "%": "%", "&": "&", " ": "   ",
}
UNIFIED_CYCLE = {
    **{ch: ((i % 9) + 1) for i, ch in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")},
    **{str(d): d for d in range(1, 10)},
    "0": 0,
}
STROKE_WEIGHTS = {
    "A": 3, "B": 2, "C": 2, "D": 2, "E": 4, "F": 3, "G": 2, "H": 3, "I": 3, "J": 3,
    "K": 3, "L": 2, "M": 4, "N": 3, "O": 2, "P": 3, "Q": 3, "R": 3, "S": 2, "T": 2,
    "U": 3, "V": 2, "W": 4, "X": 4, "Y": 3, "Z": 3,
}
SET_PARTITION = ["ABCDE", "FGHIJ", "KLMNO", "PQRST", "UVWXYZ"]
SEGMENT_COORDS = {}
for set_idx, group in enumerate(SET_PARTITION, start=1):
    for pos_idx, ch in enumerate(group, start=1):
        SEGMENT_COORDS[ch] = {
            "pos": pos_idx, "set": set_idx,
            "code": f"{pos_idx},{set_idx}",
            "weight": STROKE_WEIGHTS[ch],
        }
COORD_TO_CHAR = {v["code"]: ch for ch, v in SEGMENT_COORDS.items()}
DEC_TOKENS = sorted(
    [(tok, ch) for ch, tok in TEXT_STENCIL.items() if ch != " "],
    key=lambda kv: len(kv[0]), reverse=True,
)

SPEC_JSON = {
    "brand": "Ionity Global",
    "policy_id": "986aed",
    "domain": "https://text.ionity.co.za",
    "name": "Ionity SPLITZ",
    "version": "0.5",
    "description": "Ionity Global Unified 1-9 Alphanumeric & 5-Set (5-5-5-5-6) Stroke-Weight Stencil Standard",
    "font_file": "https://text.ionity.co.za/assets/fonts/SPLITZ-v0.5.ttf",
    "pua_base": "U+E000",
    "cycle_rules": {
        "active_segments": [1, 2, 3, 4, 5, 6, 7, 8, 9],
        "completion_wrap": "10 completes back to 1 (n -> ((n - 1) % 9) + 1 for n > 0)",
        "zero_floor": "0 (()) is the absolute floor/origin; negative values do not exist",
        "negative_allowed": False,
    },
    "set_partition": SET_PARTITION,
    "stroke_weights": STROKE_WEIGHTS,
    "segment_coords": SEGMENT_COORDS,
    "unified_cycle": UNIFIED_CYCLE,
    "text_stencil": TEXT_STENCIL,
    "pua_composites": {
        "W_power": {"char": "\uE060", "code": "U+E060", "meaning": "\\/² (V squared = W)"},
        "three_power": {"char": "\uE061", "code": "U+E061", "meaning": ">² (more-than squared)"},
        "power_inf": {"char": "\uE062", "code": "U+E062", "meaning": "^∞ (to the power of infinity)"},
    },
    "powers": list("⁰¹²³⁴⁵⁶⁷⁸⁹⁺ⁿ"),
    "creative_ops": list("×÷±≠≤≥«»∞∆°•·"),
    "ansi_box": list("─│┌┐└┘├┤┬┴┼█░▒▓"),
}


def cycle_reduce(n: int) -> int:
    if n <= 0:
        return 0
    return ((n - 1) % 9) + 1


def zero_floor_diff(a: int, b: int) -> int:
    return max(0, max(0, a) - max(0, b))


def unified_segments(text: str) -> dict:
    items, total = [], 0
    for ch in text.upper():
        if ch in UNIFIED_CYCLE:
            seg = UNIFIED_CYCLE[ch]
            items.append({"char": ch, "segment": seg, "token": TEXT_STENCIL.get(ch, ch)})
            total += seg
    return {
        "text": text, "items": items, "raw_sum": total,
        "completed_cycles": total // 9 if total > 0 else 0,
        "active_segment": cycle_reduce(total),
    }


def to_segments(text: str) -> dict:
    words_out, breakdown, weight_total = [], [], 0
    for word in text.upper().split(" "):
        tokens = []
        for ch in word:
            if ch in SEGMENT_COORDS:
                info = SEGMENT_COORDS[ch]
                tokens.append(f"{info['pos']},{info['set']}.")
                breakdown.append({
                    "char": ch, "pos": info["pos"], "set": info["set"],
                    "code": f"{info['pos']},{info['set']}.", "weight": info["weight"],
                })
                weight_total += info["weight"]
            elif ch.isdigit():
                tokens.append(f"0,{ch}.")
                breakdown.append({"char": ch, "pos": 0, "set": int(ch), "code": f"0,{ch}.", "weight": int(ch)})
                weight_total += int(ch)
            elif ch:
                tokens.append(ch)
        words_out.append("".join(tokens))
    return {
        "policy_id": "986aed", "plain": text, "encoded": " ".join(words_out),
        "weight_sum": weight_total, "weight_cycle_1_9": cycle_reduce(weight_total),
        "breakdown": breakdown,
    }


def from_segments(code: str) -> str:
    words_out = []
    for word in code.strip().split(" "):
        if not word:
            continue
        chars = []
        for tok in word.split("."):
            tok = tok.strip()
            if not tok:
                continue
            if tok in COORD_TO_CHAR:
                chars.append(COORD_TO_CHAR[tok])
            elif tok.startswith("0,") and len(tok) == 3 and tok[2].isdigit():
                chars.append(tok[2])
            else:
                chars.append(tok)
        words_out.append("".join(chars))
    return " ".join(words_out)


def to_text_stencil(text: str, sep: str = " ") -> str:
    return "   ".join(sep.join(TEXT_STENCIL.get(ch, ch) for ch in w) for w in text.upper().split(" "))


def from_text_stencil(encoded: str) -> str:
    rev = {tok: ch for ch, tok in TEXT_STENCIL.items() if ch != " "}
    out_words = []
    for w in encoded.split("   "):
        decoded = []
        for p in [p for p in w.split(" ") if p]:
            if p in rev:
                decoded.append(rev[p])
            else:
                i = 0
                while i < len(p):
                    matched = False
                    for tok, ch in DEC_TOKENS:
                        if p.startswith(tok, i):
                            decoded.append(ch)
                            i += len(tok)
                            matched = True
                            break
                    if not matched:
                        decoded.append(p[i])
                        i += 1
        out_words.append("".join(decoded))
    return " ".join(out_words)


def to_pua(text: str) -> str:
    return "".join(chr(0xE000 + (ord(ch) - 0x20)) if 0x20 <= ord(ch) <= 0x7E else ch for ch in text)


def from_pua(text: str) -> str:
    return "".join(chr(0x20 + (ord(ch) - 0xE000)) if 0xE000 <= ord(ch) <= 0xE05E else ch for ch in text)


def neuromathway(text: str) -> dict:
    """Static neuro-symbolic pass (mirror of final/neuromathway.mjs)."""
    up = text.upper()
    alpha = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    s = wsum = maxw = 0
    items = []
    for ch in up:
        ai = alpha.find(ch)
        if ai >= 0:
            seg = (ai % 9) + 1
            w = STROKE_WEIGHTS[ch]
            s += seg; wsum += w; maxw = max(maxw, w)
            items.append({"ch": ch, "segment": seg, "weight": w, "set": ai // 5 + 1, "pos": ai % 5 + 1})
        elif "1" <= ch <= "9":
            s += int(ch); wsum += int(ch)
            items.append({"ch": ch, "segment": int(ch), "weight": int(ch), "set": 0, "pos": int(ch)})
        elif ch == "0":
            items.append({"ch": ch, "segment": 0, "weight": 0, "set": 0, "pos": 0})
    cyc = cycle_reduce(s)
    wcyc = cycle_reduce(wsum)
    conf = round(min(1.0, 0.55 + (len(items) / 40.0) + (cyc / 90.0)), 2) if items else 0.5
    return {
        "engine": "ionity-neuromathway-v0.1",
        "policy_id": "986aed",
        "input": text,
        "cycle": {"sum": s, "active_segment": cyc, "weight_sum": wsum, "weight_cycle": wcyc, "max_weight": maxw},
        "confidence": conf,
        "route": "decode" if cyc == 0 else ("segments" if cyc <= 3 else ("cycle" if cyc <= 6 else "encode")),
        "items": items,
        "tools": ["ionity_segments", "ionity_encode", "ionity_decode", "ionity_cycle"],
    }


def json_resp(obj, status=200, extra=None):
    h = {"Content-Type": "application/json; charset=utf-8", "Access-Control-Allow-Origin": "*"}
    if extra:
        h.update(extra)
    return json.dumps(obj, ensure_ascii=False).encode("utf-8"), status, h


def _mcp_headers():
    return {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "Content-Type, Mcp-Session-Id, Accept", "Access-Control-Allow-Methods": "GET, POST, OPTIONS"}


async def _store_defaults(kv):
    return kv


async def handle_mcp(req: dict, env, origin: str) -> dict:
    mid = req.get("id")
    method = req.get("method", "")
    params = req.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0", "id": mid,
            "result": {
                "protocolVersion": "2025-06-18",
                "serverInfo": {"name": "ionity-splitz-text", "version": "0.5.0"},
                "capabilities": {"tools": {}, "resources": {}},
                "instructions": "Ionity Global SPLITZ v0.5 (POLICY-986aed): unified 1-9 alphanumeric & 5-set (5-5-5-5-6) segment coordinates. Tools: ionity_segments, ionity_encode, ionity_decode, ionity_cycle, ionity_spec, store_put, store_get, store_list, store_del, store_stat.",
            },
        }
    if method == "notifications/initialized":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}

    kv = env.get("IONITY_STORE") if isinstance(env, dict) else None

    def tool_defs():
        defs = [
            {"name": "ionity_segments", "description": "POLICY-986aed 5-set segment coordinate codec (pos,set. tokens e.g. DI <-> 4,1.4,2.).", "inputSchema": {"type": "object", "properties": {"mode": {"type": "string", "enum": ["encode", "decode"]}, "text": {"type": "string"}}, "required": ["text"]}},
            {"name": "ionity_encode", "description": "Encode plain text into Text-Stencil ANSI dialect, PUA U+E000+, 1-9 cyclic value and 5-set segments.", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}},
            {"name": "ionity_decode", "description": "Decode Text-Stencil ANSI dialect, PUA Unicode or segment coordinates.", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}},
            {"name": "ionity_cycle", "description": "Unified 1-9 cyclic segment (10->1, zero floor, no negatives).", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}},
            {"name": "ionity_spec", "description": "Return the SPLITZ v0.5 spec, partition, stroke weights and font URL.", "inputSchema": {"type": "object", "properties": {}}},
        ]
        if kv is not None:
            defs += [
                {"name": "store_put", "description": "Store a text/segment value in the persistent KV store (local + online records).", "inputSchema": {"type": "object", "properties": {"key": {"type": "string"}, "value": {"type": "string"}, "ttl": {"type": "integer"}}, "required": ["key", "value"]}},
                {"name": "store_get", "description": "Get a stored online record by key.", "inputSchema": {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}},
                {"name": "store_list", "description": "List stored online records.", "inputSchema": {"type": "object", "properties": {"prefix": {"type": "string"}, "limit": {"type": "integer"}}}},
                {"name": "store_del", "description": "Delete a stored online record by key.", "inputSchema": {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}},
                {"name": "store_stat", "description": "Show persistent online store statistics.", "inputSchema": {"type": "object", "properties": {}}},
            ]
        return defs

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": tool_defs()}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"resources": [
            {"uri": f"{origin}/ionity.schema.json", "name": "ionity-schema", "mimeType": "application/json"},
            {"uri": f"{origin}/IONITY-POLICY-986aed-POC.md", "name": "policy-986aed-poc", "mimeType": "text/markdown"},
            {"uri": f"{origin}/assets/fonts/SPLITZ-v0.5.ttf", "name": "splitz-font", "mimeType": "font/ttf"},
        ]}}
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "ionity_encode":
                t = str(args.get("text", ""))
                out = {"plain": t, "text_stencil": to_text_stencil(t), "pua": to_pua(t), "pua_hex": " ".join(f"U+{ord(c):04X}" for c in to_pua(t)), "cycle": unified_segments(t), "segments": to_segments(t)}
            elif name == "ionity_decode":
                t = str(args.get("text", ""))
                out = {"decoded_from_stencil": from_text_stencil(t), "decoded_from_pua": from_pua(t), "decoded_from_segments": from_segments(t)}
            elif name == "ionity_cycle":
                out = unified_segments(str(args.get("text", "")))
            elif name == "ionity_segments":
                t = str(args.get("text", ""))
                out = {"decoded": from_segments(t)} if args.get("mode", "encode") == "decode" else to_segments(t)
            elif name == "ionity_spec":
                out = SPEC_JSON
            elif name == "store_put" and kv is not None:
                key = str(args["key"])
                await kv.put(key, str(args["value"]), {"expirationTtl": int(args.get("ttl", 86400 * 30))})
                out = {"stored": True, "key": key}
            elif name == "store_get" and kv is not None:
                key = str(args["key"])
                val = await kv.get(key)
                out = {"key": key, "value": val, "found": val is not None}
            elif name == "store_list" and kv is not None:
                prefix = args.get("prefix")
                res = await kv.list({"prefix": prefix} if prefix else {})
                out = {"keys": [k["name"] for k in res.get("keys", [])][: int(args.get("limit", 100))]}
            elif name == "store_del" and kv is not None:
                key = str(args["key"])
                await kv.delete(key)
                out = {"deleted": True, "key": key}
            elif name == "store_stat" and kv is not None:
                res = await kv.list({})
                out = {"kv_bound": True, "stored_keys": len(res.get("keys", []))}
            else:
                return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown/unavailable tool: {name}"}}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}}
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


async def on_fetch(request, env, ctx=None):
    url = urlparse(request.url)
    path = url.path
    qs = parse_qs(url.query)
    origin = f"{url.scheme}://{url.netloc}"

    if request.method == "OPTIONS":
        return (b"", 204, _mcp_headers())

    # ---- MCP endpoint ----
    if path in ("/mcp", "/api/mcp"):
        if request.method == "GET":
            return json_resp({"ok": True, "mcp": f"{origin}/api/mcp", "transport": "streamable-http", "manifest": f"{origin}/ionity.mcp.json"})
        if request.method == "POST":
            try:
                body = await request.json()
            except Exception as e:
                return json_resp({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}, 400)
            if isinstance(body, list):
                resp = [await handle_mcp(r, env, origin) for r in body]
            else:
                resp = await handle_mcp(body, env, origin)
            return json_resp(resp, extra=_mcp_headers())

    # ---- REST API ----
    if path.startswith("/api/"):
        name = path[5:]
        text = (qs.get("text") or [""])[0]
        if name == "encode":
            return json_resp({"plain": text, "text_stencil": to_text_stencil(text), "pua": to_pua(text), "cycle": unified_segments(text), "segments": to_segments(text)})
        if name == "decode":
            return json_resp({"input": text, "decoded_from_stencil": from_text_stencil(text), "decoded_from_pua": from_pua(text), "decoded_from_segments": from_segments(text)})
        if name == "cycle":
            return json_resp(unified_segments(text))
        if name == "segments":
            mode = (qs.get("mode") or ["encode"])[0]
            return json_resp({"decoded": from_segments(text)} if mode == "decode" else to_segments(text))
        if name == "spec":
            return json_resp(SPEC_JSON)
        if name == "neuromathway":
            return json_resp(neuromathway(text))
        return json_resp({"error": f"Unknown API route: {path}"}, 404)

    if path == "/healthz":
        return json_resp({"status": "ok", "service": "text.ionity.co.za", "version": "0.5", "policy_id": "986aed"})

    # ---- Static assets ----
    base = origin
    try:
        resp = await env["ASSETS"].fetch(request)
    except Exception:
        resp = None
    if resp is None:
        return json_resp({"error": "not found", "path": path}, 404)
    return resp

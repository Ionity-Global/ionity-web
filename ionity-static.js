
/* Static-host API shim: when /api/encode etc. are not backed by a function,
   compute the same responses locally via IonityAPI so the live page works. */
(function () {
  if (!window.fetch || !window.IonityAPI) return;
  const origFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    const url = typeof input === "string" ? input : (input && input.url) || "";
    if (url.startsWith("/api/") && !url.endsWith(".js")) {
      try {
        const u = new URL(url, location.href);
        const t = u.searchParams.get("text") || "";
        const mode = u.searchParams.get("mode") || "encode";
        let body;
        if (url.startsWith("/api/encode")) body = { plain: t, text_stencil: IonityAPI.toTextStencil(t), pua: IonityAPI.toPua(t), cycle: IonityAPI.cycle(t), segments: IonityAPI.toSegments(t) };
        else if (url.startsWith("/api/decode")) body = { input: t, decoded_from_stencil: IonityAPI.fromTextStencil(t), decoded_from_pua: IonityAPI.fromPua(t), decoded_from_segments: IonityAPI.fromSegments(t) };
        else if (url.startsWith("/api/cycle")) body = IonityAPI.cycle(t);
        else if (url.startsWith("/api/segments")) body = mode === "decode" ? { decoded: IonityAPI.fromSegments(t) } : IonityAPI.toSegments(t);
        else if (url.startsWith("/api/spec")) body = null;
        if (body !== undefined && body !== null) {
          return Promise.resolve(new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } }));
        }
      } catch (e) { /* fall through */ }
    }
    return origFetch(input, init);
  };
})();

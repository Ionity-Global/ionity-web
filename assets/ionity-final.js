/* IONITY OFFICIAL — text.ionity.co.za · SPLITZ v0.5 runtime.
   3D pointer/view parallax + card tilt + glare spotlight. Degrades silently. */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const fine = matchMedia('(pointer:fine)').matches;
  const root = document.documentElement;
  const MAX = 6; // degrees

  // ---- global pointer parallax (backdrop / grid / stars / orbs) ----
  let tx = 0, ty = 0, cx = 0, cy = 0, raf = null;
  function loop() {
    cx += (tx - cx) * 0.08; cy += (ty - cy) * 0.08;
    root.style.setProperty('--px', cx.toFixed(4));
    root.style.setProperty('--py', cy.toFixed(4));
    // header subtle tilt
    const head = document.querySelector('header.official');
    if (head) head.classList.toggle('tilt', Math.abs(cx) > 0.02 || Math.abs(cy) > 0.02);
    if (Math.abs(tx - cx) > 0.001 || Math.abs(ty - cy) > 0.001) raf = requestAnimationFrame(loop); else raf = null;
  }
  function poke() { if (!raf && !reduce) raf = requestAnimationFrame(loop); }
  if (fine && !reduce) {
    window.addEventListener('pointermove', (e) => {
      tx = (e.clientX / innerWidth) * 2 - 1;
      ty = (e.clientY / innerHeight) * 2 - 1;
      poke();
    }, { passive: true });
  }

  // ---- per-element 3D tilt + glare + spotlight ----
  const sel = '.card, .stat, .tool, .wcard, .setcard, .hero h1';
  let pRaf = 0, lastEv = null;
  function apply() {
    pRaf = 0;
    if (!lastEv) return;
    const el = lastEv.target && lastEv.target.closest ? lastEv.target.closest(sel) : null;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const nx = (lastEv.clientX - r.left) / r.width;
    const ny = (lastEv.clientY - r.top) / r.height;
    el.style.setProperty('--mx', (nx * 100).toFixed(1) + '%');
    el.style.setProperty('--my', (ny * 100).toFixed(1) + '%');
    if (!el.classList.contains('card')) {
      el.style.transform = `perspective(900px) rotateY(${((nx - .5) * MAX * 1.2).toFixed(2)}deg) rotateX(${((.5 - ny) * MAX).toFixed(2)}deg) translateZ(6px)`;
    }
  }
  if (fine && !reduce) {
    document.addEventListener('pointermove', (e) => {
      lastEv = e;
      if (!pRaf) pRaf = requestAnimationFrame(apply);
    }, { passive: true });
    document.addEventListener('pointerleave', () => {
      document.querySelectorAll(sel).forEach(el => { el.style.transform = ''; });
    }, { passive: true });
    document.querySelectorAll('.card').forEach(card => {
      card.addEventListener('pointermove', (e) => {
        const r = card.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width, ny = (e.clientY - r.top) / r.height;
        card.style.transform = `perspective(1200px) rotateY(${((nx - .5) * 5).toFixed(2)}deg) rotateX(${((.5 - ny) * 4).toFixed(2)}deg) translateZ(2px)`;
      }, { passive: true });
      card.addEventListener('pointerleave', () => { card.style.transform = ''; }, { passive: true });
    });
  }
})();

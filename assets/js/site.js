/* c0d3xpl0it site script: theme, generative banners, post helpers. */
(function () {
  "use strict";

  var root = document.documentElement;
  var reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------- theme toggle ---------- */
  var toggle = document.getElementById("theme-toggle");
  function themeLabel() {
    if (!toggle) return;
    var icon = toggle.querySelector(".theme-icon");
    if (icon) icon.textContent = root.getAttribute("data-theme") === "light" ? "light" : "dark";
  }
  themeLabel();
  if (toggle) {
    toggle.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
      themeLabel();
      drawAll();
    });
  }

  /* ---------- seeded randomness ---------- */
  function hashString(str) {
    var h = 1779033703 ^ str.length;
    for (var i = 0; i < str.length; i++) {
      h = Math.imul(h ^ str.charCodeAt(i), 3432918353);
      h = (h << 13) | (h >>> 19);
    }
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    h = Math.imul(h ^ (h >>> 13), 3266489909);
    return (h ^= h >>> 16) >>> 0;
  }
  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6d2b79f5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function cssVar(name) { return getComputedStyle(root).getPropertyValue(name).trim(); }

  /* ---------- generative "signal field" art ----------
     Every post gets a deterministic abstract banner derived from its title:
     interference patterns rendered as terminal glyphs. */
  var RAMPS = [" .:-=+*#%@", " .:+x*X#", " .-~=≈#", " ..oO0@", " .·:░▒▓█"];
  var MODES = ["interference", "flow", "lattice"];

  function makeField(seed, forceMode) {
    var r = mulberry32(hashString(seed));
    var mode = MODES[Math.floor(r() * MODES.length)];
    if (forceMode && MODES.indexOf(forceMode) !== -1) mode = forceMode;
    var ramp = RAMPS[Math.floor(r() * RAMPS.length)];
    var sources = [];
    var n = 2 + Math.floor(r() * 3);
    for (var i = 0; i < n; i++) {
      sources.push({ x: r(), y: r(), f: 14 + r() * 26, p: r() * Math.PI * 2, w: 0.5 + r() });
    }
    var k = { a: 2 + r() * 5, b: 2 + r() * 5, c: 1 + r() * 4, d: r() * Math.PI * 2, rot: r() * Math.PI };
    var accents = r();
    function value(x, y, t, aspect) {
      var v = 0, i, s, dx, dy;
      var ya = y * aspect;
      if (mode === "interference") {
        var wsum = 0;
        for (i = 0; i < sources.length; i++) {
          s = sources[i]; dx = x - s.x; dy = (y - s.y) * aspect;
          v += Math.sin(Math.sqrt(dx * dx + dy * dy) * s.f - t + s.p) * s.w; wsum += s.w;
        }
        v /= wsum;
      } else if (mode === "flow") {
        var wx = x * k.a + Math.sin(ya * k.b * 2 + k.d + t * 0.6) * 0.9;
        var wy = ya * k.b + Math.cos(x * k.a * 1.5 - t * 0.4) * 0.9;
        v = Math.sin(wx * 3 + Math.sin(wy * 2.2) * k.c) * Math.cos(wy * 2.4 - t * 0.5);
      } else {
        var cr = Math.cos(k.rot), sr = Math.sin(k.rot);
        var u = (x * cr - ya * sr) * k.a * 4, w = (x * sr + ya * cr) * k.b * 4;
        v = Math.sin(u + t) * Math.sin(w - t * 0.7) + 0.5 * Math.sin((u + w) * 0.5 + k.d);
        v /= 1.5;
      }
      var vx = x - 0.5, vy = y - 0.5;
      return v * (1 - Math.min(1, (vx * vx + vy * vy) * 1.3));
    }
    return { value: value, ramp: ramp, mode: mode, accents: accents, hash: hashString(seed) };
  }

  var arts = [];

  function draw(art, t) {
    var c = art.canvas, ctx = art.ctx;
    var w = c.clientWidth, h = c.clientHeight;
    if (!w || !h) return;
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) {
      c.width = Math.round(w * dpr); c.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    var bg = cssVar("--surface") || "#10151c";
    var fg = cssVar("--primary-color") || "#3ddc97";
    var a2 = cssVar("--accent-2") || "#5ccfe6";
    var a3 = cssVar("--accent-3") || "#ffcc66";
    var muted = cssVar("--secondary-color") || "#7d8a9c";
    var hot = art.field.accents < 0.5 ? a2 : a3;

    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, w, h);

    var cell = art.variant === "thumb" ? 8 : (w < 500 ? 10 : 12);
    var cols = Math.ceil(w / (cell * 0.62)), rows = Math.ceil(h / cell);
    var cw = w / cols, ch = h / rows;
    ctx.font = "500 " + Math.round(cell * 0.95) + "px 'JetBrains Mono', monospace";
    ctx.textBaseline = "middle";
    ctx.textAlign = "center";
    var ramp = art.field.ramp, L = ramp.length - 1;
    var hr = mulberry32(art.field.hash);
    var aspect = Math.max(h / w, 0.34);

    for (var j = 0; j < rows; j++) {
      for (var i = 0; i < cols; i++) {
        var x = (i + 0.5) / cols, y = (j + 0.5) / rows;
        var v = art.field.value(x, y, t, aspect);
        var m = Math.pow(Math.min(1, Math.abs(v) * 1.25), 1.5);
        var noise = hr();
        var px = (i + 0.5) * cw, py = (j + 0.5) * ch;
        if (m < 0.16) {
          if ((i + j) % 2 === 0) {
            ctx.globalAlpha = 0.16;
            ctx.fillStyle = muted;
            ctx.fillText(".", px, py);
          }
          continue;
        }
        var chr = ramp.charAt(1 + Math.min(L - 1, Math.floor(m * L)));
        if (chr === " ") continue;
        ctx.globalAlpha = 0.3 + 0.7 * m;
        ctx.fillStyle = (m > 0.62 && noise < 0.3) ? hot : (v < 0 ? muted : fg);
        ctx.fillText(chr, px, py);
      }
    }
    ctx.globalAlpha = 1;

    if (art.variant !== "thumb") {
      var label = "seed:0x" + ("00000000" + art.field.hash.toString(16)).slice(-8) + "  mode:" + art.field.mode;
      ctx.font = "500 11px 'JetBrains Mono', monospace";
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      var tw = ctx.measureText(label).width;
      ctx.fillStyle = bg;
      ctx.globalAlpha = 0.85;
      ctx.fillRect(8, h - 24, tw + 12, 18);
      ctx.globalAlpha = 1;
      ctx.fillStyle = muted;
      ctx.fillText(label, 14, h - 11);
    }
  }

  function drawAll() {
    for (var i = 0; i < arts.length; i++) draw(arts[i], arts[i].t || 0);
  }

  var canvases = document.querySelectorAll("canvas.gen-art");
  for (var ci = 0; ci < canvases.length; ci++) {
    var cv = canvases[ci];
    var ctx2 = cv.getContext && cv.getContext("2d");
    if (!ctx2) continue;
    arts.push({
      canvas: cv, ctx: ctx2, variant: cv.getAttribute("data-variant") || "banner",
      field: makeField(cv.getAttribute("data-seed") || "c0d3xpl0it", cv.getAttribute("data-mode")), t: 0
    });
  }
  drawAll();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(drawAll);
  if (window.ResizeObserver) {
    var ro = new ResizeObserver(function () { drawAll(); });
    for (var ri = 0; ri < arts.length; ri++) ro.observe(arts[ri].canvas);
  } else {
    window.addEventListener("resize", drawAll);
  }

  /* the hero art drifts slowly; banners and thumbnails stay still */
  var hero = null;
  for (var hi = 0; hi < arts.length; hi++) if (arts[hi].variant === "hero") hero = arts[hi];
  if (hero && !reduceMotion) {
    var last = 0, visible = true;
    if (window.IntersectionObserver) {
      new IntersectionObserver(function (es) { visible = es[0].isIntersecting; }).observe(hero.canvas);
    }
    (function loop(ts) {
      if (visible && !document.hidden && ts - last > 90) {
        hero.t = ts / 2600; draw(hero, hero.t); last = ts;
      }
      requestAnimationFrame(loop);
    })(0);
  }

  /* ---------- typed prompt on the home page ---------- */
  var typed = document.querySelector(".typed");
  if (typed && !reduceMotion) {
    var full = typed.getAttribute("data-text") || typed.textContent;
    typed.textContent = "";
    var pos = 0;
    setTimeout(function step() {
      typed.textContent = full.slice(0, ++pos);
      if (pos < full.length) setTimeout(step, 55 + Math.random() * 70);
    }, 700);
  }

  /* ---------- post helpers ---------- */
  var body = document.querySelector(".post-body, .prose");
  if (body) {
    var tables = body.querySelectorAll("table");
    for (var ti = 0; ti < tables.length; ti++) {
      var tb = tables[ti];
      if (tb.closest(".highlight") || (tb.parentNode && tb.parentNode.classList.contains("table-wrap"))) continue;
      var wrap = document.createElement("div");
      wrap.className = "table-wrap";
      tb.parentNode.insertBefore(wrap, tb);
      wrap.appendChild(tb);
      if (tb.rows[0] && tb.rows[0].cells.length >= 6) tb.classList.add("is-wide");
    }

    var blocks = body.querySelectorAll("div.highlighter-rouge");
    for (var bi = 0; bi < blocks.length; bi++) {
      (function (block) {
        var m = block.className.match(/language-([\w+-]+)/);
        var lang = m ? m[1] : "text";
        if (lang === "plaintext") lang = "text";
        var head = document.createElement("div");
        head.className = "code-head";
        var l = document.createElement("span");
        l.className = "lang"; l.textContent = lang;
        var btn = document.createElement("button");
        btn.type = "button"; btn.className = "copy-btn"; btn.textContent = "copy";
        btn.addEventListener("click", function () {
          var code = block.querySelector("pre code") || block.querySelector("pre");
          var text = code ? code.innerText : "";
          function done() { btn.textContent = "copied"; setTimeout(function () { btn.textContent = "copy"; }, 1400); }
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(text).then(done, function () { btn.textContent = "error"; });
          } else {
            var ta = document.createElement("textarea");
            ta.value = text; document.body.appendChild(ta); ta.select();
            try { document.execCommand("copy"); done(); } catch (e) {}
            document.body.removeChild(ta);
          }
        });
        head.appendChild(l); head.appendChild(btn);
        block.insertBefore(head, block.firstChild);
      })(blocks[bi]);
    }

    var toc = document.querySelector("details.toc");
    var heads = document.querySelectorAll(".post-body h2[id]");
    if (toc && heads.length >= 3) {
      var list = toc.querySelector(".toc-list");
      for (var hj = 0; hj < heads.length; hj++) {
        var li = document.createElement("li");
        var a = document.createElement("a");
        a.href = "#" + heads[hj].id;
        a.textContent = heads[hj].textContent;
        li.appendChild(a); list.appendChild(li);
      }
      toc.hidden = false;
    }
  }

  /* ---------- tag filter on /posts/ ---------- */
  var filter = document.querySelector(".tag-filter");
  if (filter) {
    var buttons = filter.querySelectorAll(".tag");
    var rows = document.querySelectorAll(".ls-row");
    var groups = document.querySelectorAll(".year-group");
    var empty = document.querySelector(".empty-filter");
    function apply(tag) {
      var shown = 0;
      for (var b = 0; b < buttons.length; b++) {
        buttons[b].classList.toggle("active", buttons[b].getAttribute("data-tag") === tag);
      }
      for (var r = 0; r < rows.length; r++) {
        var tags = (" " + (rows[r].getAttribute("data-tags") || "") + " ");
        var ok = !tag || tags.indexOf(" " + tag + " ") !== -1;
        rows[r].hidden = !ok;
        if (ok) shown++;
      }
      for (var g = 0; g < groups.length; g++) {
        groups[g].hidden = !groups[g].querySelector(".ls-row:not([hidden])");
      }
      if (empty) empty.hidden = shown > 0;
      try {
        var url = new URL(window.location.href);
        if (tag) url.searchParams.set("tag", tag); else url.searchParams.delete("tag");
        history.replaceState(null, "", url.toString());
      } catch (e) {}
    }
    filter.addEventListener("click", function (ev) {
      var btn = ev.target.closest(".tag");
      if (btn) apply(btn.getAttribute("data-tag") || "");
    });
    var initial = "";
    try { initial = new URL(window.location.href).searchParams.get("tag") || ""; } catch (e) {}
    apply(initial);
  }
})();

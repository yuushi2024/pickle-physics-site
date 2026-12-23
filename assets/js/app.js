/* ==========================================================================
   Pickle Physics — front-end behaviour
   Pure vanilla JS: hero arena simulation, next-drop countdown, match filter.
   All content is in the HTML already; nothing here is required to read it.
   ========================================================================== */
(function () {
  "use strict";

  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  /* ---------------- hero arena: bouncing spheres ---------------- */

  function initArena() {
    var canvas = document.getElementById("arena");
    if (!canvas) return;
    var ctx = canvas.getContext("2d");
    if (!ctx) return;

    var COLORS = ["#00e5ff", "#b388ff", "#ffd600", "#00ffa3"];
    var balls = [];
    var w = 0;
    var h = 0;
    var dpr = 1;
    var cx = 0;
    var cy = 0;
    var R = 0;
    var running = true;
    var last = 0;
    var tickAngle = 0;

    function resize() {
      var rect = canvas.getBoundingClientRect();
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = Math.max(rect.width, 1);
      h = Math.max(rect.height, 1);
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      cx = w / 2;
      cy = h * 0.5;
      R = Math.min(w, h) * 0.44;

      if (!balls.length) {
        for (var i = 0; i < COLORS.length; i++) {
          var a = (Math.PI * 2 * i) / COLORS.length + 0.4;
          balls.push({
            color: COLORS[i],
            r: 9 + (i % 2) * 3,
            x: cx + Math.cos(a) * R * 0.55,
            y: cy + Math.sin(a) * R * 0.55,
            vx: Math.cos(a + 1.1) * 62,
            vy: Math.sin(a + 1.1) * 62,
            trail: []
          });
        }
      } else {
        for (var j = 0; j < balls.length; j++) {
          var b = balls[j];
          var dx = b.x - cx;
          var dy = b.y - cy;
          var d = Math.hypot(dx, dy);
          var max = R - b.r - 2;
          if (d > max && d > 0) {
            b.x = cx + (dx / d) * max;
            b.y = cy + (dy / d) * max;
          }
          b.trail.length = 0;
        }
      }
      draw();
    }

    function drawRing() {
      ctx.save();
      ctx.translate(cx, cy);

      ctx.beginPath();
      ctx.arc(0, 0, R, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(0, 229, 255, 0.16)";
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(0, 0, R * 0.66, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(179, 136, 255, 0.1)";
      ctx.stroke();

      ctx.rotate(tickAngle);
      for (var i = 0; i < 72; i++) {
        var a = (Math.PI * 2 * i) / 72;
        var inner = R + 6;
        var outer = R + (i % 6 === 0 ? 16 : 10);
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * inner, Math.sin(a) * inner);
        ctx.lineTo(Math.cos(a) * outer, Math.sin(a) * outer);
        ctx.strokeStyle =
          i % 6 === 0 ? "rgba(0, 229, 255, 0.32)" : "rgba(160, 180, 255, 0.12)";
        ctx.stroke();
      }
      ctx.restore();
    }

    function drawBall(b) {
      ctx.save();
      if (b.trail.length > 1) {
        for (var i = 1; i < b.trail.length; i++) {
          var p0 = b.trail[i - 1];
          var p1 = b.trail[i];
          var t = i / b.trail.length;
          ctx.beginPath();
          ctx.moveTo(p0.x, p0.y);
          ctx.lineTo(p1.x, p1.y);
          ctx.strokeStyle = b.color;
          ctx.globalAlpha = 0.18 * t;
          ctx.lineWidth = b.r * 1.1 * t;
          ctx.lineCap = "round";
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
      var g = ctx.createRadialGradient(
        b.x - b.r * 0.3,
        b.y - b.r * 0.35,
        b.r * 0.15,
        b.x,
        b.y,
        b.r * 1.9
      );
      g.addColorStop(0, "#ffffff");
      g.addColorStop(0.22, b.color);
      g.addColorStop(0.55, b.color);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.beginPath();
      ctx.arc(b.x, b.y, b.r * 1.9, 0, Math.PI * 2);
      ctx.fillStyle = g;
      ctx.globalAlpha = 0.42;
      ctx.fill();

      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
      ctx.fillStyle = b.color;
      ctx.shadowColor = b.color;
      ctx.shadowBlur = 18;
      ctx.fill();
      ctx.restore();
    }

    function draw() {
      ctx.clearRect(0, 0, w, h);
      drawRing();
      for (var i = 0; i < balls.length; i++) drawBall(balls[i]);
    }

    function step(dt) {
      for (var i = 0; i < balls.length; i++) {
        var b = balls[i];
        b.x += b.vx * dt;
        b.y += b.vy * dt;

        var dx = b.x - cx;
        var dy = b.y - cy;
        var d = Math.hypot(dx, dy);
        var max = R - b.r - 1;
        if (d > max) {
          var nx = dx / d;
          var ny = dy / d;
          var dot = b.vx * nx + b.vy * ny;
          b.vx -= 2 * dot * nx;
          b.vy -= 2 * dot * ny;
          b.x = cx + nx * max;
          b.y = cy + ny * max;
        }

        b.trail.push({ x: b.x, y: b.y });
        if (b.trail.length > 18) b.trail.shift();
      }
      tickAngle += dt * 0.12;
    }

    function loop(ts) {
      if (!running) return;
      if (!last) last = ts;
      var dt = Math.min((ts - last) / 1000, 0.05);
      last = ts;
      step(dt);
      draw();
      requestAnimationFrame(loop);
    }

    window.addEventListener("resize", resize, { passive: true });
    resize();

    if (reduced) {
      running = false;
      return;
    }

    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (e) {
          if (e.isIntersecting && !running) {
            running = true;
            last = 0;
            requestAnimationFrame(loop);
          } else if (!e.isIntersecting) {
            running = false;
          }
        });
      },
      { threshold: 0.05 }
    );
    io.observe(canvas);

    running = true;
    requestAnimationFrame(loop);
  }

  /* ---------------- next drop countdown (18:00 JST) ---------------- */

  function initCountdown() {
    var el = document.getElementById("countdown");
    if (!el) return;
    var schedule = el.getAttribute("data-schedule") || "18:00";
    var parts = schedule.split(":");
    var hh = parseInt(parts[0], 10) || 18;
    var mm = parseInt(parts[1], 10) || 0;
    var JST = 9 * 60; // minutes offset from UTC
    var nextLabel = el.getAttribute("data-next") || "";
    var prefix = nextLabel ? nextLabel + " · in " : "";

    function pad(n) {
      return (n < 10 ? "0" : "") + n;
    }

    function tick() {
      var now = new Date();
      // minutes since midnight UTC
      var utcMin = now.getUTCHours() * 60 + now.getUTCMinutes();
      var sec = now.getUTCSeconds();
      var jstMin = (utcMin + JST) % 1440;
      var target = hh * 60 + mm;
      var diff = target - (jstMin + sec / 60);
      if (diff <= 0) diff += 1440;

      var total = Math.round(diff * 60);
      var h = Math.floor(total / 3600);
      var m = Math.floor((total % 3600) / 60);
      var s = total % 60;

      if (h >= 1) {
        el.textContent = prefix + h + "h " + pad(m) + "m";
      } else {
        el.textContent = prefix + pad(m) + "m " + pad(s) + "s";
      }
      el.setAttribute(
        "datetime",
        "PT" + h + "H" + m + "M" + s + "S"
      );
    }

    tick();
    setInterval(tick, 1000);
  }

  /* ---------------- match filter ---------------- */

  function initFilter() {
    var chips = Array.prototype.slice.call(
      document.querySelectorAll(".chip[data-filter]")
    );
    var cards = Array.prototype.slice.call(document.querySelectorAll(".match"));
    var empty = document.getElementById("matches-empty");
    if (!chips.length || !cards.length) return;

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        var filter = chip.getAttribute("data-filter");
        chips.forEach(function (c) {
          c.classList.toggle("is-active", c === chip);
          c.setAttribute("aria-pressed", c === chip ? "true" : "false");
        });
        var shown = 0;
        cards.forEach(function (card) {
          var win = card.getAttribute("data-winner");
          var show = filter === "all" || win === filter;
          card.classList.toggle("is-hidden", !show);
          if (show) shown++;
        });
        if (empty) empty.hidden = shown > 0;
      });
    });
  }

  /* ---------------- scroll reveal + topbar ---------------- */

  function initReveal() {
    var targets = document.querySelectorAll(
      ".section__head, .champion, .standings, .match, .fighter, .about__text, .lab-card, .follow__link"
    );
    if (!targets.length) return;

    if (reduced || !("IntersectionObserver" in window)) {
      targets.forEach(function (t) {
        t.classList.add("reveal", "is-in");
      });
      return;
    }

    targets.forEach(function (t) {
      t.classList.add("reveal");
    });

    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-in");
            io.unobserve(entry.target);
          }
        });
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.05 }
    );
    targets.forEach(function (t) {
      io.observe(t);
    });
  }

  function initTopbar() {
    var bar = document.getElementById("topbar");
    if (!bar) return;
    function onScroll() {
      bar.classList.toggle("is-stuck", window.scrollY > 12);
    }
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  function initYear() {
    var y = document.getElementById("year");
    if (y) y.textContent = String(new Date().getFullYear());
  }

  function boot() {
    initArena();
    initCountdown();
    initFilter();
    initReveal();
    initTopbar();
    initYear();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();

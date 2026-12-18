(() => {
  var Vt = (t, e) => [t[0] - e[0], t[1] - e[1]];
  var oe = (t, e) => t[0] * e[0] + t[1] * e[1],
    st = (t, e) => t[0] * e[1] - t[1] * e[0];
  var T = (t, e) => Math.hypot(t[0] - e[0], t[1] - e[1]),
    bt = (t) => {
      let e = Math.hypot(t[0], t[1]) || 1;
      return [t[0] / e, t[1] / e];
    },
    pt = (t, e) => bt([e[0] - t[0], e[1] - t[1]]),
    Lt = (t, e) => [(t[0] + e[0]) / 2, (t[1] + e[1]) / 2];
  var _ = (t, e) => t[0] * e[0] + t[1] * e[1] + t[2] * e[2],
    U = (t, e) => [t[1] * e[2] - t[2] * e[1], t[2] * e[0] - t[0] * e[2], t[0] * e[1] - t[1] * e[0]];
  var C = (t) => {
      let e = Math.hypot(t[0], t[1], t[2]) || 1;
      return [t[0] / e, t[1] / e, t[2] / e];
    },
    yt = (t, e) => [t[0] - e[0], t[1] - e[1], t[2] - e[2]];
  var W = (t, e) => [t[0] * e, t[1] * e, t[2] * e],
    O = 180 / Math.PI,
    vt = (t, e, n) => Math.max(e, Math.min(n, t));
  function F(t, e) {
    let n = Math.abs(t[0] * e[0] + t[1] * e[1]) / (Math.hypot(t[0], t[1]) * Math.hypot(e[0], e[1]) || 1);
    return Math.acos(Math.min(1, n)) * O;
  }
  function mt(t, e) {
    let n = Math.atan2(st(t, e), oe(t, e));
    return n > Math.PI / 2 ? (n -= Math.PI) : n < -Math.PI / 2 && (n += Math.PI), n;
  }
  function ot(t, e, n, r) {
    let a = st(e, r);
    if (Math.abs(a) < 1e-12) return null;
    let o = st(Vt(n, t), r) / a;
    return [t[0] + e[0] * o, t[1] + e[1] * o, o];
  }
  function G(t, e) {
    let n = e.length,
      r = t.map((o, m) => [...o, e[m]]);
    for (let o = 0; o < n; o++) {
      let m = o;
      for (let h = o + 1; h < n; h++) Math.abs(r[h][o]) > Math.abs(r[m][o]) && (m = h);
      if (Math.abs(r[m][o]) < 1e-300) return null;
      if (m !== o) {
        let h = r[o];
        (r[o] = r[m]), (r[m] = h);
      }
      let b = r[o][o];
      for (let h = o + 1; h < n; h++) {
        let v = r[h][o] / b;
        if (v) for (let E = o; E <= n; E++) r[h][E] -= v * r[o][E];
      }
    }
    let a = new Array(n).fill(0);
    for (let o = n - 1; o >= 0; o--) {
      let m = r[o][n];
      for (let b = o + 1; b < n; b++) m -= r[o][b] * a[b];
      a[o] = m / r[o][o];
    }
    return a.every(Number.isFinite) ? a : null;
  }
  function re(t) {
    let e = t.length,
      n = [];
    for (let r = 0; r < e; r++) {
      let a = new Array(e).fill(0);
      a[r] = 1;
      let o = G(t, a);
      if (!o) return null;
      n.push(o);
    }
    return t.map((r, a) => n.map((o) => o[a]));
  }
  function nt(t) {
    let e = Math.hypot(t[0], t[1], t[2]);
    if (e < 1e-12)
      return [
        [1, -t[2], t[1]],
        [t[2], 1, -t[0]],
        [-t[1], t[0], 1],
      ];
    let n = [t[0] / e, t[1] / e, t[2] / e],
      r = Math.cos(e),
      a = Math.sin(e),
      o = 1 - r;
    return [
      [r + n[0] * n[0] * o, n[0] * n[1] * o - n[2] * a, n[0] * n[2] * o + n[1] * a],
      [n[1] * n[0] * o + n[2] * a, r + n[1] * n[1] * o, n[1] * n[2] * o - n[0] * a],
      [n[2] * n[0] * o - n[1] * a, n[2] * n[1] * o + n[0] * a, r + n[2] * n[2] * o],
    ];
  }
  var rt = (t, e) => t.map((n) => [0, 1, 2].map((r) => n[0] * e[0][r] + n[1] * e[1][r] + n[2] * e[2][r])),
    Pt = (t, e) => [_(t[0], e), _(t[1], e), _(t[2], e)];
  function qt(t) {
    let e = C([t[0][0], t[1][0], t[2][0]]),
      n = [t[0][1], t[1][1], t[2][1]];
    n = C(yt(n, W(e, _(e, n))));
    let r = U(e, n);
    return [
      [e[0], n[0], r[0]],
      [e[1], n[1], r[1]],
      [e[2], n[2], r[2]],
    ];
  }
  function ce(t, e, n) {
    let r = t + n,
      a = Math.sqrt(Math.max(0, ((t - n) * (t - n)) / 4 + e * e)),
      o = r / 2 + a,
      m = r / 2 - a,
      b = Math.abs(e) > 1e-12 ? [o - n, e] : t >= n ? [1, 0] : [0, 1];
    return (b = bt(b)), { l1: o, l2: m, v1: b, v2: [-b[1], b[0]] };
  }
  function wt(t, e) {
    let n = 0,
      r = 0,
      a = 0;
    for (let d = 0; d < t.length; d++) {
      let i = e ? e[d] : 1;
      (n += i), (r += i * t[d][0]), (a += i * t[d][1]);
    }
    (r /= n), (a /= n);
    let o = 0,
      m = 0,
      b = 0;
    for (let d = 0; d < t.length; d++) {
      let i = e ? e[d] : 1,
        u = t[d][0] - r,
        y = t[d][1] - a;
      (o += i * u * u), (m += i * y * y), (b += i * u * y);
    }
    let h = ce(o, b, m),
      v = h.v1,
      E = 1 / 0,
      k = -1 / 0;
    for (let d of t) {
      let i = (d[0] - r) * v[0] + (d[1] - a) * v[1];
      i < E && (E = i), i > k && (k = i);
    }
    return {
      c: [r, a],
      d: v,
      rms: Math.sqrt(Math.max(0, h.l2) / n),
      t0: E,
      t1: k,
      a: [r + v[0] * E, a + v[1] * E],
      b: [r + v[0] * k, a + v[1] * k],
      len: k - E,
    };
  }
  function Z(t, e, n = {}) {
    let r = n.iters ?? 60,
      a = e.length,
      o = e.slice(),
      m = t(o),
      b = $t(m),
      h = n.lambda ?? 0.001,
      v = null,
      E = (k, d) => {
        let i = [];
        for (let u = 0; u < a; u++) {
          let y = (n.step ? n.step[u] : 1e-6) * Math.max(1, Math.abs(k[u])),
            S = k.slice();
          S[u] += y;
          let $ = t(S),
            l = new Float64Array(d.length);
          for (let M = 0; M < d.length; M++) l[M] = ($[M] - d[M]) / y;
          i.push(l);
        }
        return i;
      };
    for (let k = 0; k < r; k++) {
      v = E(o, m);
      let d = [],
        i = new Array(a).fill(0);
      for (let y = 0; y < a; y++) {
        d.push(new Array(a).fill(0));
        let S = v[y];
        for (let $ = 0; $ < m.length; $++) i[y] += S[$] * m[$];
      }
      for (let y = 0; y < a; y++)
        for (let S = y; S < a; S++) {
          let $ = v[y],
            l = v[S],
            M = 0;
          for (let g = 0; g < m.length; g++) M += $[g] * l[g];
          d[y][S] = d[S][y] = M;
        }
      let u = !1;
      for (let y = 0; y < 10; y++) {
        let S = d.map((s, p) => s.map((w, A) => (p === A ? w * (1 + h) + 1e-12 : w))),
          $ = G(
            S,
            i.map((s) => -s),
          );
        if (!$) {
          h *= 10;
          continue;
        }
        let l = o.map((s, p) => s + $[p]),
          M = t(l),
          g = $t(M);
        if (Number.isFinite(g) && g < b) {
          let s = (b - g) / (b || 1);
          (o = l), (m = M), (b = g), (h = Math.max(1e-9, h * 0.3)), (u = !0), s < 1e-10 && (k = r);
          break;
        }
        h *= 10;
      }
      if (!u) break;
    }
    return { p: o, cost: b, r: m, J: n.wantJ ? E(o, m) : null };
  }
  function $t(t) {
    let e = 0;
    for (let n of t) e += n * n;
    return e;
  }
  function jt(t) {
    let e = t.length,
      n = [];
    for (let r = 0; r < e; r++) n.push(new Array(e).fill(0));
    for (let r = 0; r < e; r++)
      for (let a = r; a < e; a++) {
        let o = 0,
          m = t[r],
          b = t[a];
        for (let h = 0; h < m.length; h++) o += m[h] * b[h];
        n[r][a] = n[a][r] = o;
      }
    for (let r = 0; r < e; r++) n[r][r] += 1e-12;
    return re(n);
  }
  function tt(t, e) {
    let n = Math.abs(t);
    return n <= e ? t : Math.sign(t) * Math.sqrt(e * (2 * n - e));
  }
  function Ct(t, e) {
    return Math.sign(t) * e * Math.sqrt(Math.log1p((t / e) * (t / e)));
  }
  function N(t) {
    let e = 1 / 0,
      n = 1 / 0,
      r = -1 / 0,
      a = -1 / 0;
    for (let o of t)
      o[0] < e && (e = o[0]), o[0] > r && (r = o[0]), o[1] < n && (n = o[1]), o[1] > a && (a = o[1]);
    return {
      x0: e,
      y0: n,
      x1: r,
      y1: a,
      w: r - e,
      h: a - n,
      diag: Math.hypot(r - e, a - n),
      c: [(e + r) / 2, (n + a) / 2],
    };
  }
  function ae(t, e) {
    if (t.length < 2) return t.slice();
    let n = 0;
    for (let v = 1; v < t.length; v++) n += T(t[v - 1], t[v]);
    if (n < 1e-9) return [t[0]];
    let r = Math.max(2, Math.round(n / e) + 1),
      a = n / (r - 1),
      o = [t[0].slice(0, 2)],
      m = 0,
      b = 1,
      h = t[0];
    for (let v = 1; v < r - 1; v++) {
      let E = v * a;
      for (; b < t.length; ) {
        let k = T(h, t[b]);
        if (m + k >= E) {
          let d = (E - m) / (k || 1),
            i = [h[0] + (t[b][0] - h[0]) * d, h[1] + (t[b][1] - h[1]) * d];
          (m = E), (h = i), o.push(i);
          break;
        }
        (m += k), (h = t[b]), b++;
      }
    }
    return o.push(t[t.length - 1].slice(0, 2)), o;
  }
  function ie(t) {
    let e = t.length,
      n = {
        x: new Float64Array(e + 1),
        y: new Float64Array(e + 1),
        xx: new Float64Array(e + 1),
        yy: new Float64Array(e + 1),
        xy: new Float64Array(e + 1),
      },
      r = 0,
      a = 0;
    for (let o of t) (r += o[0]), (a += o[1]);
    (r /= e), (a /= e);
    for (let o = 0; o < e; o++) {
      let m = t[o][0] - r,
        b = t[o][1] - a;
      (n.x[o + 1] = n.x[o] + m),
        (n.y[o + 1] = n.y[o] + b),
        (n.xx[o + 1] = n.xx[o] + m * m),
        (n.yy[o + 1] = n.yy[o] + b * b),
        (n.xy[o + 1] = n.xy[o] + m * b);
    }
    return (o, m) => {
      let b = m - o + 1,
        h = n.x[m + 1] - n.x[o],
        v = n.y[m + 1] - n.y[o],
        E = n.xx[m + 1] - n.xx[o] - (h * h) / b,
        k = n.yy[m + 1] - n.yy[o] - (v * v) / b,
        d = n.xy[m + 1] - n.xy[o] - (h * v) / b,
        i = (E + k) / 2 - Math.sqrt(Math.max(0, ((E - k) * (E - k)) / 4 + d * d));
      return { sse: Math.max(0, i), m: b };
    };
  }
  function kt(t) {
    let e = wt(t);
    for (let n = 0; n < 4; n++) {
      let r = Math.max(0.8, e.rms * 1.5),
        a = t.map((m) => {
          let b = Math.abs((m[0] - e.c[0]) * e.d[1] - (m[1] - e.c[1]) * e.d[0]) / r;
          return 1 / (1 + b * b);
        });
      e = { ...wt(t, a) };
    }
    return e;
  }
  var le = { step: 2, rmsAbs: 1.25, rmsRel: 0.016, minSeg: 7 };
  function Ft(t, e = {}) {
    let n = { ...le, ...e },
      r = 0;
    for (let l = 1; l < t.length; l++) r += T(t[l - 1], t[l]);
    let a = Math.max(n.step, r / 700),
      o = ae(t, a);
    if (o.length < 2) return { segs: [], curve: !1, pts: o };
    let m = o.length,
      b = ie(o),
      h = (l, M) => T(o[l], o[M]),
      v = (l, M) => {
        let { sse: g, m: s } = b(l, M),
          p = h(l, M);
        return Math.sqrt(g / s) <= Math.max(n.rmsAbs, n.rmsRel * p);
      },
      E = new Array(m).fill(1 / 0),
      k = new Array(m).fill(1 / 0),
      d = new Array(m).fill(-1);
    (E[0] = 0), (k[0] = 0);
    for (let l = 1; l < m; l++) {
      let M = 0;
      for (let g = l - 1; g >= 0; g--) {
        if (E[g] === 1 / 0) continue;
        if (!v(g, l)) {
          if (++M > 40 && l - g > 60) break;
          continue;
        }
        let s = E[g] + 1,
          p = k[g] + b(g, l).sse;
        (s < E[l] || (s === E[l] && p < k[l])) && ((E[l] = s), (k[l] = p), (d[l] = g));
      }
      E[l] === 1 / 0 && ((E[l] = E[l - 1] + 1), (k[l] = k[l - 1]), (d[l] = l - 1));
    }
    let i = [];
    for (let l = m - 1; l > 0; l = d[l]) i.push([d[l], l]);
    i.reverse();
    for (let l = 0; l < i.length - 1; l++) {
      let M = i[l],
        g = i[l + 1],
        s = M[1],
        p = b(M[0], M[1]).sse + b(g[0], g[1]).sse;
      for (let w = Math.max(M[0] + 2, M[1] - 8); w <= Math.min(g[1] - 2, M[1] + 8); w++) {
        let A = b(M[0], w).sse + b(w, g[1]).sse;
        A < p && ((p = A), (s = w));
      }
      (M[1] = s), (g[0] = s);
    }
    let u = i.map(([l, M]) => ({ i: l, j: M })),
      y = (l) => ((l.line = kt(o.slice(l.i, l.j + 1))), (l.len = l.line.len), l);
    u.forEach(y);
    for (let l = 0; l < u.length - 1; ) {
      let M = u[l],
        g = u[l + 1];
      if (F(M.line.d, g.line.d) < 7) {
        let s = y({ i: M.i, j: g.j }),
          p = s.len;
        if (s.line.rms <= Math.max(n.rmsAbs * 1.6, n.rmsRel * 1.6 * p)) {
          u.splice(l, 2, s);
          continue;
        }
      }
      l++;
    }
    let S = Math.max(...u.map((l) => l.len));
    u = u.filter((l, M) => {
      let g = M === 0 || M === u.length - 1;
      if (u.length === 1) return l.len >= n.minSeg;
      if (g) {
        let s = u[M === 0 ? 1 : M - 1];
        return l.len >= Math.max(n.minSeg * 1.6, 0.14 * s.len, 0.06 * S);
      }
      return l.len >= Math.max(n.minSeg, 0.05 * S);
    });
    for (let l = 0; l < u.length - 1; l++) {
      let M = u[l],
        g = u[l + 1],
        s = ot(M.line.c, M.line.d, g.line.c, g.line.d);
      (M.linkNext = !0),
        (g.linkPrev = !0),
        s && F(M.line.d, g.line.d) > 12 && ((M.cornerEnd = [s[0], s[1]]), (g.cornerStart = [s[0], s[1]]));
    }
    let $ = !1;
    if (u.length >= 4) {
      let l = u.map((p) => p.len).sort((p, w) => p - w),
        M = l[l.length >> 1],
        g = 0,
        s = 0;
      for (let p = 0; p < u.length - 1; p++) {
        let w = st(u[p].line.d, u[p + 1].line.d) * Math.sign(fe(u[p], u[p + 1])),
          A = Math.sign(w);
        A === g && s++, (g = A);
      }
      M < 0.2 * r && s >= u.length - 3 && ($ = !0);
    }
    for (let l of u) {
      let M = l.line,
        g = o[l.i];
      (g[0] - M.c[0]) * M.d[0] + (g[1] - M.c[1]) * M.d[1] > 0 &&
        (l.line = { ...M, d: [-M.d[0], -M.d[1]], a: M.b, b: M.a, t0: -M.t1, t1: -M.t0 }),
        (l.pts = o.slice(l.i, l.j + 1));
    }
    return { segs: u, curve: $, pts: o, length: r };
  }
  function fe(t, e) {
    let n = pt(t.line.a, t.line.b),
      r = pt(e.line.a, e.line.b);
    return n[0] * r[0] + n[1] * r[1] || 1;
  }
  function ct(t, e) {
    return (e[0] - t.c[0]) * t.d[0] + (e[1] - t.c[1]) * t.d[1];
  }
  function Et(t, e) {
    return Math.abs((e[0] - t.c[0]) * t.d[1] - (e[1] - t.c[1]) * t.d[0]);
  }
  function Bt(t, e, n = {}) {
    let r = kt(t);
    return {
      pts: t,
      c: r.c,
      d: r.d,
      a: r.a,
      b: r.b,
      len: r.len,
      rms: r.rms,
      t0: r.t0,
      t1: r.t1,
      members: e,
      ...n,
    };
  }
  function Tt(t, e = {}) {
    if (!t.length) return [];
    let n = t.flatMap((k) => [k.line.a, k.line.b]),
      r = N(n).diag || 1,
      a = e.tolPerp ?? Math.max(3.5, 0.012 * r),
      o = e.tolAng ?? 5,
      m = t.map((k, d) => Bt(k.pts, [d], { hidden: !!k.hidden, tool: k.hidden ? "h" : "s", pieces: 1 })),
      b = () =>
        m.flatMap((k, d) => [
          { p: k.a, i: d },
          { p: k.b, i: d },
        ]),
      h = !0,
      v = 0;
    for (; h && v++ < 400; ) {
      h = !1;
      let k = m.map((d, i) => i).sort((d, i) => m[i].len - m[d].len);
      t: for (let d of k)
        for (let i of k) {
          if (d === i) continue;
          let u = m[d],
            y = m[i];
          if (y.len > u.len) continue;
          // Склейка из повторного разбора: пунктир и его короткое продолжение на той же прямой.
          if (glued(t, u.members, y.members)) {
            if (cutConflict(t, u.members, y.members) || F(u.d, y.d) > 12) continue;
            let R = Bt([...u.pts, ...y.pts], [...u.members, ...y.members], { hidden: u.hidden, pieces: u.pieces + y.pieces, tool: u.tool });
            if (!(R.rms > Math.max(3, a))) {
              (m[d] = R), m.splice(i, 1), (h = !0);
              break t;
            }
            continue;
          }
          if (u.tool !== y.tool) continue;
          let S = y.len < 40;
          if (F(u.d, y.d) > (S ? o * 2.4 : o)) continue;
          let $ = Et(u, y.a),
            l = Et(u, y.b),
            M = a * (S ? 1.2 : 1),
            g = [ct(u, y.a), ct(u, y.b)].sort((c, f) => c - f),
            s = Math.min(g[1], u.t1) - Math.max(g[0], u.t0);
          // Обводка: линия проведена второй раз почти поверх первой — допускаем сдвиг побольше.
          s >= 0.6 * Math.min(y.len, u.len) &&
            F(u.d, y.d) <= 2.5 &&
            !S &&
            (M = Math.max(1.8 * M, 0.035 * Math.min(u.len, y.len)));
          if ($ > M || l > M) continue;
          let
            p = !1,
            w = u.hidden && y.hidden,
            A = u.pieces + y.pieces;
          if (s >= 0.3 * y.len || s >= 0.6 * Math.min(y.len, u.len)) p = !0;
          else if (s > -1) p = !0;
          else {
            let c = -s;
            if (c <= Math.max(26, 1.4 * Math.min(u.len, y.len)) && c < 0.25 * r) {
              let f = g[0] > u.t1 ? u.t1 : g[1],
                x = g[0] > u.t1 ? g[0] : u.t0;
              b().some((I) => {
                if (I.i === d || I.i === i) return !1;
                let L = m[I.i];
                if (L.tool !== u.tool || F(L.d, u.d) < 20) return !1;
                let P = ct(u, I.p),
                  V = Math.max(4, a);
                return P > f - V && P < x + V && Et(u, I.p) < a * 1.5;
              }) || ((p = !0), (u.hidden || y.hidden || (u.len < 60 && y.len < 60)) && (w = !0));
            }
          }
          if (!p || cutConflict(t, u.members, y.members)) continue;
          let R = Bt([...u.pts, ...y.pts], [...u.members, ...y.members], {
            hidden: w,
            pieces: A,
            tool: u.tool,
          });
          if (!(R.rms > Math.max(2.5, a * 0.7))) {
            (m[d] = R), m.splice(i, 1), (h = !0);
            break t;
          }
        }
    }
    let E = e.minLen ?? Math.max(10, 0.03 * r);
    return (
      (m = m.filter((k) => k.len >= E)),
      m.forEach((k) => {
        if (k.pieces >= 3 && !k.hidden) {
          let d = k.members
              .map((S) => {
                let $ = t[S];
                return [ct(k, $.line.a), ct(k, $.line.b)].sort((l, M) => l - M);
              })
              .sort((S, $) => S[0] - $[0]),
            i = 0,
            u = 0,
            y = -1 / 0;
          for (let [S, $] of d)
            S > y + 3 && i++, (u += Math.max(0, $ - Math.max(S, y))), (y = Math.max(y, $));
          i >= 3 && u < 0.8 * k.len && (k.hidden = !0);
        }
      }),
      m.forEach((k, d) => {
        k.id = d;
      }),
      m
    );
  }
  function dt(t, e) {
    return (e[0] - t.c[0]) * t.d[0] + (e[1] - t.c[1]) * t.d[1];
  }
  function Ot(t) {
    let e = 0,
      n = 0,
      r = 0,
      a = 0,
      o = 0;
    for (let b of t) {
      let h = [-b.d[1], b.d[0]],
        v = h[0] * b.c[0] + h[1] * b.c[1],
        E = 1;
      (e += E * h[0] * h[0]),
        (n += E * h[0] * h[1]),
        (r += E * h[1] * h[1]),
        (a += E * h[0] * v),
        (o += E * h[1] * v);
    }
    return G(
      [
        [e, n],
        [n, r],
      ],
      [a, o],
    );
  }
  function Dt(t, e, n = 1) {
    let r = t.length,
      a = N(t.flatMap((s) => [s.a, s.b])).diag || 1,
      o = Math.max(10, 0.045 * a) * n,
      m = Math.max(14, 0.07 * a) * n,
      b = [],
      h = new Map();
    t.forEach((s, p) =>
      s.members.forEach((w) => {
        let A = e[w];
        if (!A) return;
        let R = dt(s, A.line.a),
          c = dt(s, A.line.b);
        h.set(w, {
          line: p,
          start: Math.abs(R - s.t0) < Math.abs(R - s.t1) ? 0 : 1,
          end: Math.abs(c - s.t0) < Math.abs(c - s.t1) ? 0 : 1,
        });
      }),
    );
    for (let s = 0; s < r; s++)
      for (let p = s + 1; p < r; p++) {
        let w = t[s],
          A = t[p];
        if (F(w.d, A.d) < 10) continue;
        let R = ot(w.c, w.d, A.c, A.d);
        if (!R) continue;
        let c = [R[0], R[1]],
          f = (L) => {
            let P = dt(L, c),
              V = P - L.t0,
              q = L.t1 - P,
              X = Math.abs(V) < Math.abs(q) ? 0 : 1,
              j = X === 0 ? V : q,
              Q = Math.min(0.34 * L.len, m);
            return j < -o || j > Q ? null : { e: X, out: Math.max(0, -j), in: Math.max(0, j) };
          },
          x = f(w),
          z = f(A);
        if (!x || !z) continue;
        let I = x.out + z.out + 0.6 * (x.in + z.in);
        b.push({ i: s, ei: x.e, j: p, ej: z.e, X: c, cost: I / (o + m) });
      }
    for (let [s, p] of h) {
      let w = e[s];
      if (!w.linkNext) continue;
      let A = h.get(s + 1);
      if (!A || A.line === p.line || e[s + 1].stroke !== w.stroke) continue;
      let R = t[p.line],
        c = t[A.line];
      if (F(R.d, c.d) < 10) continue;
      let f = ot(R.c, R.d, c.c, c.d);
      f && b.push({ i: p.line, ei: p.end, j: A.line, ej: A.start, X: [f[0], f[1]], cost: -1 });
    }
    b.sort((s, p) => s.cost - p.cost);
    let v = [...Array(2 * r).keys()],
      E = new Map();
    for (let s = 0; s < 2 * r; s++) E.set(s, [s]);
    let k = (s) => (v[s] === s ? s : (v[s] = k(v[s])));
    for (let s of b) {
      let p = k(2 * s.i + s.ei),
        w = k(2 * s.j + s.ej);
      if (p === w) continue;
      let A = E.get(p),
        R = E.get(w),
        c = [...A, ...R];
      if (c.length > 3) continue;
      let f = c.map((z) => z >> 1);
      if (new Set(f).size !== f.length) continue;
      let x = Ot(f.map((z) => t[z]));
      x &&
        (f.some((z, I) => {
          let L = t[z],
            P = dt(L, x),
            q = (c[I] & 1) === 0 ? P - L.t0 : L.t1 - P;
          return q < -o * 1.3 || q > Math.min(0.4 * L.len, m * 1.3);
        }) ||
          ((v[w] = p), E.set(p, c), E.delete(w)));
    }
    let d = [],
      i = new Array(2 * r).fill(-1);
    for (let [s, p] of E) {
      if (p.length < 2) continue;
      let w = p.map((c) => t[c >> 1]),
        A = Ot(w) || w[0].a,
        R = d.length;
      d.push({ p: A, ends: p.slice(), loose: [] }), p.forEach((c) => (i[c] = R));
    }
    let u = (s) => {
        let p = t[s >> 1];
        return s & 1 ? p.b : p.a;
      },
      y = Math.max(16, 0.06 * a) * n,
      S = [...Array(2 * r).keys()].filter((s) => i[s] < 0);
    for (let s of S) {
      let p = u(s),
        w = s >> 1,
        A = -1,
        R = y;
      d.forEach((c, f) => {
        if (c.ends.length >= 3 || c.ends.some((z) => z >> 1 === w)) return;
        let x = T(p, c.p);
        x < R && ((R = x), (A = f));
      }),
        A >= 0 && (d[A].ends.push(s), d[A].loose.push(s), (i[s] = A));
    }
    let $ = S.filter((s) => i[s] < 0),
      l = [];
    for (let s = 0; s < $.length; s++)
      for (let p = s + 1; p < $.length; p++) {
        let w = $[s],
          A = $[p];
        if (w >> 1 === A >> 1) continue;
        let R = T(u(w), u(A));
        R < y && l.push([R, w, A]);
      }
    l.sort((s, p) => s[0] - p[0]);
    for (let [, s, p] of l) {
      if (i[s] >= 0 || i[p] >= 0) continue;
      let w = u(s),
        A = u(p),
        R = d.length;
      d.push({ p: [(w[0] + A[0]) / 2, (w[1] + A[1]) / 2], ends: [s, p], loose: [s, p] }), (i[s] = i[p] = R);
    }
    let M = [];
    t.forEach((s, p) => {
      let w = i[2 * p],
        A = i[2 * p + 1];
      M.push({ line: p, u: w, v: A, ok: w >= 0 && A >= 0 && w !== A });
    });
    let g = d.map(() => new Map());
    return (
      M.forEach((s) => {
        s.ok && (g[s.u].has(s.v) ? (s.dup = !0) : (g[s.u].set(s.v, s.line), g[s.v].set(s.u, s.line)));
      }),
      { V: d, E: M, adj: g, vOf: i, size: a, tol: { gapTol: o, overAbs: m, looseTol: y } }
    );
  }
  function Xt(t) {
    let e = new Array(t.V.length).fill(!1),
      n = [];
    for (let r = 0; r < t.V.length; r++) {
      if (e[r]) continue;
      let a = [r],
        o = [];
      for (e[r] = !0; a.length; ) {
        let m = a.pop();
        o.push(m);
        for (let b of t.adj[m].keys()) e[b] || ((e[b] = !0), a.push(b));
      }
      n.push(o);
    }
    return n;
  }
  var J = [1, 2, 4],
    at = (t, e) => {
      let n = t ^ e;
      return n === 1 ? 0 : n === 2 ? 1 : n === 4 ? 2 : -1;
    },
    ue = [
      [0, 1, 2],
      [0, 2, 1],
      [1, 0, 2],
      [1, 2, 0],
      [2, 0, 1],
      [2, 1, 0],
    ],
    _t = [],
    he = (t) => (t[0] > t[1]) + (t[0] > t[2]) + (t[1] > t[2]);
  for (let t of ue)
    for (let e = 0; e < 8; e++) {
      let n = (e & 1) + ((e >> 1) & 1) + ((e >> 2) & 1);
      (he(t) + n) % 2 ||
        _t.push((r) => {
          let a = 0;
          for (let o = 0; o < 3; o++) r & J[o] && (a |= J[t[o]]);
          return a ^ e;
        });
    }
  var Nt = [];
  for (let t = 0; t < 8; t++)
    for (let e = 0; e < 3; e++) {
      let n = t ^ J[e];
      n > t && Nt.push([t, n, e]);
    }
  var K = [];
  for (let t = 0; t < 3; t++)
    for (let e of [0, 1]) {
      let n = [0, 1, 2].filter((a) => a !== t),
        r = e ? J[t] : 0;
      K.push({ axis: t, side: e, v: [r, r | J[n[0]], r | J[n[0]] | J[n[1]], r | J[n[1]]] });
    }
  function Ut(t, e, n, r = 2) {
    let a = t.slice().sort((l, M) => e.adj[M].size - e.adj[l].size);
    if (a.length < 3 || a.length > 12) return [];
    let o = [];
    for (let l of a) for (let [M, g] of e.adj[l]) l < M && o.push([l, M, g]);
    if (o.length < 3) return [];
    let m = [],
      b = new Set([a[0]]),
      h = [a[0]];
    for (; h.length; ) {
      let l = h.shift();
      m.push(l);
      for (let M of [...e.adj[l].keys()].sort((g, s) => e.adj[s].size - e.adj[g].size))
        !b.has(M) && t.includes(M) && (b.add(M), h.push(M));
    }
    let v = new Map(),
      E = new Array(8).fill(-1),
      k = new Map(),
      d = 0,
      i = -1,
      u = () => {
        let l = 0;
        for (let [M, g] of o) {
          let s = v.get(M),
            p = v.get(g);
          s >= 0 && p >= 0 && at(s, p) >= 0 && l++;
        }
        return l;
      },
      y = 0,
      S = (l) => {
        if (++y > 2e5) return;
        if (l === m.length) {
          let s = u();
          if (s < 3 || s < i - 2) return;
          i = Math.max(i, s);
          let p = m.map((A) => v.get(A)),
            w = null;
          for (let A of _t) {
            let R = p.map((c) => (c < 0 ? 9 : A(c))).join(",");
            (w === null || R < w) && (w = R);
          }
          k.has(w) || k.set(w, { lab: new Map(v), explained: s, unmapped: d });
          return;
        }
        let M = m[l],
          g = l === 0 ? [0] : [0, 1, 2, 3, 4, 5, 6, 7];
        for (let s of g) {
          if (E[s] >= 0) continue;
          let p = !0;
          for (let w of e.adj[M].keys()) {
            let A = v.get(w);
            if (!(A === void 0 || A < 0) && at(s, A) < 0) {
              p = !1;
              break;
            }
          }
          p && (v.set(M, s), (E[s] = M), S(l + 1), (E[s] = -1), v.delete(M));
        }
        d < r && l > 0 && (d++, v.set(M, -1), S(l + 1), v.delete(M), d--);
      };
    S(0);
    let $ = [];
    for (let l of k.values()) {
      if (l.explained < i - 1) continue;
      let M = new Map();
      for (let [R, c, f] of o) {
        let x = l.lab.get(R),
          z = l.lab.get(c);
        if (x >= 0 && z >= 0) {
          let I = at(x, z);
          I >= 0 && M.set(f, I);
        }
      }
      let g = [[], [], []];
      for (let [R, c] of M) g[c].push(n[R].d);
      let s = 0,
        p = 0;
      for (let R of g)
        for (let c = 0; c < R.length; c++)
          for (let f = c + 1; f < R.length; f++) {
            let x = F(R[c], R[f]);
            (s += x), x > 50 && p++;
          }
      let w = g.filter((R) => R.length).length,
        A = l.explained * 10 - l.unmapped * 6 - p * 25 - s * 0.05 - (w < 3 ? 30 : 0);
      $.push({
        lab: l.lab,
        fam: M,
        explained: l.explained,
        unmapped: l.unmapped,
        score: A,
        nEdgesIn: o.length,
        comp: t,
      });
    }
    return $.sort((l, M) => M.score - l.score), $;
  }
  function Jt(t, e, n) {
    let r = [];
    for (let a of e.E) {
      if (a.ok || t.fam.has(a.line)) continue;
      let o = a.u >= 0 ? a.u : a.v;
      if (o < 0) continue;
      let m = t.lab.get(o);
      if (m === void 0 || m < 0) continue;
      let b = n[a.line],
        h = -1,
        v = 14;
      for (let E = 0; E < 3; E++) {
        let k = m ^ J[E],
          d = !1;
        for (let [y, S] of t.lab) S === k && e.adj[o].has(y) && (d = !0);
        if (d) continue;
        let i = [...t.fam].filter(([, y]) => y === E).map(([y]) => n[y].d);
        if (!i.length) continue;
        let u = Math.min(...i.map((y) => F(y, b.d)));
        u < v && ((v = u), (h = E));
      }
      h >= 0 && (t.fam.set(a.line, h), r.push({ line: a.line, from: m, to: m ^ J[h], vertex: o }));
    }
    return (t.dangling = r), t;
  }
  function At(t, e) {
    let n = t.length,
      r = (c) => [(c[0] - e.o[0]) / e.s, (c[1] - e.o[1]) / e.s],
      a = t.map((c) => r(Lt(c.a, c.b))),
      o = t.map((c) => c.d),
      m = t.map((c) => c.len / e.s / 2),
      b = (c, f) => {
        let x = a[f],
          z = c[0] - x[0] * c[2],
          I = c[1] - x[1] * c[2],
          L = Math.hypot(z, I);
        return L < 1e-12 ? 0 : (m[f] * (o[f][0] * I - o[f][1] * z)) / L;
      },
      h = 0.004,
      v = (c) =>
        t.map((f, x) => {
          let z = b(c, x);
          return Math.sign(z) * h * Math.sqrt(Math.log1p((z / h) ** 2));
        }),
      E = (c) => v(c).reduce((f, x) => f + x * x, 0),
      k = [],
      d = 0,
      i = 0;
    o.forEach((c, f) => {
      let x = c[0] * o[0][0] + c[1] * o[0][1] < 0 ? -1 : 1;
      (d += x * c[0] * m[f]), (i += x * c[1] * m[f]);
    }),
      k.push(C([d, i, 0]));
    for (let c = 0; c < n; c++)
      for (let f = c + 1; f < n; f++) {
        let x = U([a[c][0], a[c][1], 1], [a[c][0] + o[c][0], a[c][1] + o[c][1], 1]),
          z = U([a[f][0], a[f][1], 1], [a[f][0] + o[f][0], a[f][1] + o[f][1], 1]),
          I = C(U(x, z));
        Number.isFinite(I[0]) && k.push(I);
      }
    let u = k[0],
      y = E(u);
    for (let c of k) {
      let f = E(c);
      f < y && ((y = f), (u = c));
    }
    let S = (c) => {
      let f = C(U(c, Math.abs(c[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0]));
      return [f, U(c, f)];
    };
    for (let c = 0; c < 3; c++) {
      let [f, x] = S(u),
        z = u,
        I = (P) => C([0, 1, 2].map((V) => z[V] + P[0] * f[V] + P[1] * x[V])),
        L = Z((P) => v(I(P)), [0, 0], { iters: 40 });
      u = I(L.p);
    }
    u[2] < 0 && (u = u.map((c) => -c));
    let $ = (() => {
        let c = 1 / 0;
        for (let f = 0; f < 180; f += 0.5) {
          let x = f / O,
            z = E([Math.cos(x), Math.sin(x), 0]);
          z < c && (c = z);
        }
        return c;
      })(),
      l = t.map((c, f) => {
        let x = a[f],
          z = [u[0] - x[0] * u[2], u[1] - x[1] * u[2]];
        return { ang: mt(z, o[f]) * O, w: c.len };
      }),
      M = l.reduce((c, f) => c + f.w, 0) || 1,
      g = Math.sqrt(l.reduce((c, f) => c + f.w * f.ang * f.ang, 0) / M),
      s = Math.max(0, ...l.map((c) => Math.abs(c.ang))),
      p = [e.s * u[0] + e.o[0] * u[2], e.s * u[1] + e.o[1] * u[2], u[2]],
      w = Math.abs(u[2]) > 1e-9,
      A = w ? [p[0] / p[2], p[1] / p[2]] : null,
      R = 0;
    for (let c = 0; c < n; c++) for (let f = c + 1; f < n; f++) R = Math.max(R, F(o[c], o[f]));
    return {
      v: p,
      vn: u,
      pt: A,
      dirInf: [u[0], u[1]],
      res: l,
      rms: g,
      maxAbs: s,
      spread: R,
      cost: y,
      parCost: $,
      n,
      distNorm: w ? Math.hypot(u[0], u[1]) / Math.abs(u[2]) : 1 / 0,
    };
  }
  function gt(t, e) {
    let n = [],
      r = [];
    for (let d = 0; d < 3; d++)
      for (let i = d + 1; i < 3; i++) {
        let u = C(t[d]),
          y = C(t[i]);
        n.push([u[0] * y[2] + y[0] * u[2], u[1] * y[2] + y[1] * u[2], u[2] * y[2]]),
          r.push(-(u[0] * y[0] + u[1] * y[1]));
      }
    let a = e ? e.w : 0.001,
      o = e ? e.c : [0, 0];
    n.push([a, 0, 0]),
      r.push(-a * o[0]),
      n.push([0, a, 0]),
      r.push(-a * o[1]),
      n.push([0, 0, a * 0.001]),
      r.push(0);
    let m = [0, 1, 2].map((d) => [0, 1, 2].map((i) => n.reduce((u, y) => u + y[d] * y[i], 0))),
      b = [0, 1, 2].map((d) => n.reduce((i, u, y) => i + u[d] * r[y], 0)),
      h = G(m, b);
    if (!h) return { ok: !1 };
    let v = [-h[0], -h[1]],
      E = h[2] - h[0] * h[0] - h[1] * h[1],
      k = 0;
    for (let d = 0; d < 3; d++)
      for (let i = d + 1; i < 3; i++) {
        let u = C(t[d]),
          y = C(t[i]),
          S = C([u[0] - v[0] * u[2], u[1] - v[1] * u[2], Math.sqrt(Math.max(E, 1e-9)) * u[2]]),
          $ = C([y[0] - v[0] * y[2], y[1] - v[1] * y[2], Math.sqrt(Math.max(E, 1e-9)) * y[2]]);
        k = Math.max(k, Math.abs(90 - Math.acos(Math.max(-1, Math.min(1, _(S, $)))) * O));
      }
    return { ok: E > 0, c: v, f2: E, f: E > 0 ? Math.sqrt(E) : 0, worst: k };
  }
  function Ht(t) {
    for (let e = 0; e < 3; e++) {
      let n = t[e],
        r = t[(e + 1) % 3],
        a = t[(e + 2) % 3],
        o = [r[0] - n[0], r[1] - n[1]],
        m = [a[0] - n[0], a[1] - n[1]],
        b =
          Math.acos(
            Math.max(-1, Math.min(1, (o[0] * m[0] + o[1] * m[1]) / (Math.hypot(...o) * Math.hypot(...m)))),
          ) * O;
      if (b >= 90) return { i: e, ang: b };
    }
    return null;
  }
  var it = (t) => [(t & 1) - 0.5, ((t >> 1) & 1) - 0.5, ((t >> 2) & 1) - 0.5];
  function Gt(t, e, n) {
    let r = rt(nt([t[0], t[1], t[2]]), e),
      a = Math.exp(t[5]),
      o = [t[3] * a, t[4] * a, a],
      m = n.size * Math.exp(t[6]),
      b = [n.c0[0] + n.size * t[7], n.c0[1] + n.size * t[8]],
      h = n.box ? [Math.exp(t[9]), Math.exp(t[10]), Math.exp(-t[9] - t[10])] : [1, 1, 1],
      v = [];
    for (let k = 0; k < 8; k++) {
      let d = it(k);
      v.push(
        [0, 1, 2].map((i) => r[i][0] * d[0] * h[0] + r[i][1] * d[1] * h[1] + r[i][2] * d[2] * h[2] + o[i]),
      );
    }
    let E = v.map((k) => [b[0] + (m * k[0]) / k[2], b[1] + (m * k[1]) / k[2]]);
    return { R: r, T: o, f: m, c: b, D: h, X: v, P: E };
  }
  function pe(t) {
    return K.map((e) => {
      let n = W([t.R[0][e.axis], t.R[1][e.axis], t.R[2][e.axis]], e.side ? 1 : -1),
        r = [0, 1, 2].map((a) => e.v.reduce((o, m) => o + t.X[m][a], 0) / 4);
      return _(n, C(r)) < 0;
    });
  }
  function me(t) {
    return [0, 1, 2].map((e) => {
      let n = [t.R[0][e], t.R[1][e], t.R[2][e]];
      return [t.c[0] * n[2] + t.f * n[0], t.c[1] * n[2] + t.f * n[1], n[2]];
    });
  }
  function xt(t) {
    let e = 0;
    for (let n of t.X) e = Math.max(e, Math.atan(Math.hypot(n[0], n[1]) / Math.max(n[2], 1e-9)) * O);
    return e;
  }
  function H(t, e) {
    let n = e.size,
      r = e.sigma ?? Math.max(2, 0.012 * n),
      a = { size: n, c0: e.c0, box: !!e.box },
      o = e.camera === "plausible",
      m = o ? (e.cSigma ?? 0.45 * (e.page || 3 * n)) / n : 3,
      b = o ? 31 : 70,
      h = o ? 1.2 : 0.4,
      v = r * 1.4,
      E = e.loss === "cauchy" ? (s) => Ct(s, 1.2) : (s) => tt(s, 3),
      k = e.cam ? Math.log(e.cam.f / n) : 0,
      d = e.cam ? [(e.cam.c[0] - e.c0[0]) / n, (e.cam.c[1] - e.c0[1]) / n] : null,
      i = (s) => (p) => {
        let w = Gt(p, s, a),
          A = [],
          R = 0;
        for (let f of w.X) f[2] < 0.05 * w.T[2] && (R += (0.05 * w.T[2] - f[2]) / w.T[2]);
        for (let f of t.V) {
          let x = w.P[f.l],
            z = f.w ?? 1;
          A.push(E((x[0] - f.p[0]) / r) * z, E((x[1] - f.p[1]) / r) * z);
        }
        for (let f of t.L) {
          let x = w.P[f.la],
            z = w.P[f.lb],
            I = [z[0] - x[0], z[1] - x[1]],
            L = Math.hypot(I[0], I[1]) || 1,
            P = (q) => ((q[0] - x[0]) * I[1] - (q[1] - x[1]) * I[0]) / L / v,
            V = f.w ?? 1;
          A.push(E(P(f.a)) * V, E(P(f.b)) * V);
        }
        if (t.vis && t.vis.length) {
          let f = K.map((x) => {
            let z = [
                w.R[0][x.axis] * (x.side ? 1 : -1),
                w.R[1][x.axis] * (x.side ? 1 : -1),
                w.R[2][x.axis] * (x.side ? 1 : -1),
              ],
              I = C([0, 1, 2].map((L) => x.v.reduce((P, V) => P + w.X[V][L], 0) / 4));
            return _(z, I);
          });
          for (let x of t.vis) A.push(Math.max(0, f[x] + 0.03) * 60);
          for (let x of t.hid || []) A.push(Math.max(0, -f[x] + 0.03) * 60);
        }
        e.cam
          ? A.push((p[6] - k) * 300, (p[7] - d[0]) * 300, (p[8] - d[1]) * 300)
          : A.push(p[7] / m, p[8] / m);
        let c = xt(w);
        // Куб не должен «уезжать» в точку: при сильно вытянутом рисунке устойчивая функция потерь
        // иначе выгоднее всего сжимает куб, и правильного куба на листе не видно.
        let xs = w.P.map((q) => q[0]),
          ys = w.P.map((q) => q[1]),
          ext = Math.hypot(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys));
        A.push(Math.max(0, Math.log((0.2 * n) / Math.max(ext, 1e-6 * n))) * 20);
        return A.push(Math.max(0, c - b) * h), A.push(R * 200), a.box && A.push(p[9] / 2.5, p[10] / 2.5), A;
      },
      u = [],
      y = (s, p, w) => {
        s = qt(s);
        let A = [0, 0, 0, 0, 0, 0, Math.log(p / n), (w[0] - e.c0[0]) / n, (w[1] - e.c0[1]) / n];
        a.box && A.push(0, 0);
        let R = [],
          c = [];
        for (let z of t.V) {
          let I = it(z.l),
            L = Pt(s, I),
            P = z.p[0] - w[0],
            V = z.p[1] - w[1];
          R.push([-p, 0, P]), c.push(p * L[0] - P * L[2]), R.push([0, -p, V]), c.push(p * L[1] - V * L[2]);
        }
        if (R.length < 3) return;
        let f = [0, 1, 2].map((z) => [0, 1, 2].map((I) => R.reduce((L, P) => L + P[z] * P[I], 0))),
          x = G(
            f,
            [0, 1, 2].map((z) => R.reduce((I, L, P) => I + L[z] * c[P], 0)),
          );
        !x ||
          x[2] <= 0.6 ||
          ((A[3] = x[0] / x[2]), (A[4] = x[1] / x[2]), (A[5] = Math.log(x[2])), u.push({ R0: s, p: A }));
      };
    if (e.starts) for (let s of e.starts) u.push({ R0: s.R0, p: s.p.slice() });
    if (!e.startsOnly && e.vps && e.vps.every(Boolean)) {
      let s = { o: e.c0, s: n },
        p = e.vps.map((R) => [(R[0] - s.o[0] * R[2]) / s.s, (R[1] - s.o[1] * R[2]) / s.s, R[2]]),
        w = gt(p, { c: [0, 0], w: 0.05 }),
        A = [];
      e.cam
        ? A.push({ f: e.cam.f, c: e.cam.c })
        : w.ok &&
          w.f > 0.2 &&
          w.f < 60 &&
          A.push({ f: w.f * n, c: [e.c0[0] + w.c[0] * n, e.c0[1] + w.c[1] * n] });
      for (let R of [1.5, 3, 8]) A.push({ f: R * n, c: e.c0 });
      for (let R of A) {
        let c = p.map((f) =>
          C([f[0] * n - (R.c[0] - e.c0[0]) * f[2], f[1] * n - (R.c[1] - e.c0[1]) * f[2], R.f * f[2]]),
        );
        for (let f = 0; f < 8; f++) {
          let x = W(c[0], f & 1 ? -1 : 1),
            z = W(c[1], f & 2 ? -1 : 1),
            I = W(c[2], f & 4 ? -1 : 1);
          _(U(x, z), I) < 0 ||
            y(
              [
                [x[0], z[0], I[0]],
                [x[1], z[1], I[1]],
                [x[2], z[2], I[2]],
              ],
              R.f,
              R.c,
            );
        }
      }
    }
    if (!e.startsOnly && t.V.length >= 4) {
      let s = [0, 1].map((p) => {
        let w = [...Array(4)].map(() => [0, 0, 0, 0]),
          A = [0, 0, 0, 0];
        t.V.forEach((R) => {
          let c = [...it(R.l), 1];
          for (let f = 0; f < 4; f++) {
            A[f] += c[f] * R.p[p];
            for (let x = 0; x < 4; x++) w[f][x] += c[f] * c[x];
          }
        });
        for (let R = 0; R < 3; R++) w[R][R] += 1e-6;
        return G(w, A);
      });
      if (s[0] && s[1]) {
        let p = s[0].slice(0, 3),
          w = s[1].slice(0, 3),
          A = (Math.hypot(...p) + Math.hypot(...w)) / 2 || 1,
          R = C(p),
          c = yt(w, W(R, _(R, w)));
        c = C(c);
        let f = [R, c, U(R, c)];
        if (Math.abs(A) > 1e-9)
          for (let x of e.cam ? [e.cam.f / n] : [2, 5, 12]) y(f, x * n, e.cam ? e.cam.c : [e.c0[0], e.c0[1]]);
      }
    }
    if (!e.startsOnly && u.length < 6)
      for (let s = 0; s < 24; s++) {
        let p = nt([((s % 3) - 1) * 0.9, ((((s / 3) | 0) % 4) - 1.5) * 0.8, ((s / 12) | 0) * 1.6 - 0.8]);
        for (let w of [2.5, 8]) y(rt(p, nt([0.6, 0.7, 0])), w * n, e.c0);
      }
    if (!u.length) return null;
    let S = u.map((s) => ({ ...s, ...Z(i(s.R0), s.p, { iters: 6 }) })).sort((s, p) => s.cost - p.cost),
      $ = [];
    for (let s of S) {
      if ($.length >= (e.maxTop ?? 5)) break;
      $.push(s);
    }
    S = $.map((s) => ({
      R0: s.R0,
      ...Z(i(s.R0), s.p, { iters: e.iters ?? 120, wantJ: !!e.uncertainty }),
    })).sort((s, p) => s.cost - p.cost);
    let l = S[0],
      M = Gt(l.p, l.R0, a),
      g = { ...M, p: l.p, R0: l.R0, cost: l.cost, sigma: r, cone: xt(M), vis: pe(M), vps: me(M), box: a.box };
    if (
      ((g.vRes = t.V.map((s) => ({
        l: s.l,
        p: s.p,
        q: M.P[s.l],
        d: Math.hypot(M.P[s.l][0] - s.p[0], M.P[s.l][1] - s.p[1]),
      }))),
      (g.rms = Math.sqrt(g.vRes.reduce((s, p) => s + p.d * p.d, 0) / (g.vRes.length || 1))),
      e.uncertainty && l.J)
    ) {
      let s = jt(l.J);
      if (s) {
        let p = l.r.length,
          w = l.p.length,
          A = Math.max((1.5 / r) ** 2, l.cost / Math.max(1, p - w));
        if (((g.cov = s.map((R) => R.map((c) => c * A))), a.box)) {
          let R = (c) => {
            let f = 0;
            for (let x = 0; x < 2; x++) for (let z = 0; z < 2; z++) f += c[x] * c[z] * g.cov[9 + x][9 + z];
            return Math.sqrt(Math.max(0, f));
          };
          g.dimSig = { "01": R([1, -1]), "02": R([2, 1]), 12: R([1, 2]) };
        }
        g.fSig = Math.sqrt(Math.max(0, g.cov[6][6]));
      }
    }
    return g;
  }
  function Qt(t) {
    let e = Math.cbrt(t.D[0] * t.D[1] * t.D[2]);
    return t.D.map((n) => n / e);
  }
  function Rt(t, e) {
    let n = t.filter((g) => g.fits.free && g.fits.box);
    if (n.length < 2) return null;
    let r = Math.max(...t.map((g) => g.size)),
      a = e.c0,
      o = Math.hypot(e.page.w, e.page.h),
      m = e.target === "cube",
      b = n.map((g) => g.fits.box.f).sort((g, s) => g - s),
      h = b[b.length >> 1],
      v = n.map((g) => g.fits.box.c[0]).sort((g, s) => g - s),
      E = n.map((g) => g.fits.box.c[1]).sort((g, s) => g - s),
      k = [Math.log(h / r), (v[v.length >> 1] - a[0]) / r, (E[E.length >> 1] - a[1]) / r],
      d = m ? 6 : 8,
      i = n.map((g) => g.fits.box.R),
      u = [...k];
    n.forEach((g) => {
      let s = g.fits.box,
        p = s.T[2];
      u.push(0, 0, 0, s.T[0] / p, s.T[1] / p, Math.log((p * h) / s.f)),
        m || u.push(Math.log(s.D[0]), Math.log(s.D[1]));
    });
    let y = (g) => {
        let s = r * Math.exp(g[0]),
          p = [a[0] + r * g[1], a[1] + r * g[2]];
        return n.map((w, A) => {
          let R = g.slice(3 + A * d, 3 + (A + 1) * d),
            c = rt(nt([R[0], R[1], R[2]]), i[A]),
            f = Math.exp(R[5]),
            x = [R[3] * f, R[4] * f, f],
            z = m ? [1, 1, 1] : [Math.exp(R[6]), Math.exp(R[7]), Math.exp(-R[6] - R[7])],
            I = [...Array(8)].map((L, P) => {
              let V = it(P);
              return [0, 1, 2].map(
                (q) => c[q][0] * V[0] * z[0] + c[q][1] * V[1] * z[1] + c[q][2] * V[2] * z[2] + x[q],
              );
            });
          return {
            R: c,
            T: x,
            D: z,
            X: I,
            f: s,
            c: p,
            P: I.map((L) => [p[0] + (s * L[0]) / L[2], p[1] + (s * L[1]) / L[2]]),
          };
        });
      },
      $ = Z(
        (g) => {
          let s = y(g),
            p = [];
          return (
            n.forEach((w, A) => {
              let R = s[A],
                c = Math.max(2, 0.012 * w.size);
              for (let f of w.obs.V) {
                let x = R.P[f.l];
                p.push(tt((x[0] - f.p[0]) / c, 3), tt((x[1] - f.p[1]) / c, 3));
              }
              for (let f of w.obs.L) {
                let x = R.P[f.la],
                  z = R.P[f.lb],
                  I = [z[0] - x[0], z[1] - x[1]],
                  L = Math.hypot(...I) || 1,
                  P = (V) => ((V[0] - x[0]) * I[1] - (V[1] - x[1]) * I[0]) / L / (c * 1.4);
                p.push(tt(P(f.a), 3), tt(P(f.b), 3));
              }
              for (let f of R.X) f[2] < 0.05 * R.T[2] && p.push(200);
              p.push(Math.max(0, xt(R) - 31) * 1.2);
            }),
            p.push(g[1] / ((0.45 * o) / r), g[2] / ((0.45 * o) / r)),
            p
          );
        },
        u,
        { iters: 150 },
      ),
      l = y($.p),
      M = t.map((g) => {
        let s = n.indexOf(g);
        if (s < 0) return null;
        let p = l[s],
          w = g.obs.V.map((A) => ({
            l: A.l,
            p: A.p,
            q: p.P[A.l],
            d: Math.hypot(p.P[A.l][0] - A.p[0], p.P[A.l][1] - A.p[1]),
          }));
        return { ...p, vRes: w, rms: Math.sqrt(w.reduce((A, R) => A + R.d * R.d, 0) / (w.length || 1)) };
      });
    return { f: l[0].f, c: l[0].c, boxes: M, cost: $.cost };
  }
  var lt = [1, 2, 4],
    B = [
      "\u043E\u0440\u0430\u043D\u0436\u0435\u0432\u044B\u0435",
      "\u0441\u0438\u043D\u0438\u0435",
      "\u0440\u043E\u0437\u043E\u0432\u044B\u0435",
    ],
    de = [
      "\u043E\u0440\u0430\u043D\u0436\u0435\u0432\u044B\u0445",
      "\u0441\u0438\u043D\u0438\u0445",
      "\u0440\u043E\u0437\u043E\u0432\u044B\u0445",
    ],
    et = (t, e = 1) => String(Math.round(t * 10 ** e) / 10 ** e).replace(".", ","),
    D = (t) => t[0].toUpperCase() + t.slice(1);
  function Kt(t, e, n) {
    let { fits: r, vps: a, famLines: o } = t,
      m = n.target,
      b = r.free,
      h = m === "cube" ? r.cube : r.box,
      v = t.size,
      E = t.lineIds.reduce((c, f) => c + e[f].len, 0) / (t.lineIds.length || 1),
      k = [],
      d = [],
      i = { families: [], issues: k, good: d },
      u = [0, 1, 2].map((c) => {
        let f = t.obs.vis.map((I) => K[I]).find((I) => I.axis === c);
        if (f) return f.side;
        if (!b) return 0;
        let x = 0,
          z = 0;
        for (let I = 0; I < 8; I++) I & lt[c] ? (z += b.X[I][2]) : (x += b.X[I][2]);
        return z < x ? 1 : 0;
      });
    (i.nearSide = u), (i.nearLabel = u.reduce((c, f, x) => c | (f ? lt[x] : 0), 0));
    let y = 0,
      S = 0;
    for (let c = 0; c < 3; c++) {
      let f = [...t.fam].filter(([, V]) => V === c).map(([V]) => V),
        x = a[c],
        z = { k: c, n: f.length, ids: f, vp: x, status: "few", perLine: [] };
      if ((i.families.push(z), !x)) continue;
      z.spread = x.spread;
      let I = x.spread < 1.3 || x.distNorm > 60;
      z.parallel = I;
      let L = 0,
        P = 0;
      if (
        (f.forEach((V) => {
          let [q, X] = t.edgeOf.get(V),
            j = e[V],
            Q = (q & lt[c] ? 1 : 0) === u[c] ? q : X,
            Y = t.vOfLabel[Q] >= 0 ? t.obsV.find((se) => se.l === Q).p : j.a,
            ft = T(j.a, Y) < T(j.b, Y) ? j.b : j.a,
            ut = T(j.a, Y) < T(j.b, Y) ? j.a : j.b,
            St = [ft[0] - ut[0], ft[1] - ut[1]],
            ht = x.v,
            It = [ht[0] - ut[0] * ht[2], ht[1] - ut[1] * ht[2]];
          St[0] * It[0] + St[1] * It[1] > 0 ? (L += j.len) : (P += j.len);
        }),
        // слабое «расхождение» почти параллельных рёбер при рисунке, который настоящая коробка
        // повторяет почти точно, — дрожание руки, а не обратная перспектива
        (z.diverge = !I && P > L && x.spread > Math.max(2.2, 2 * x.rms) && !(x.spread < 4 && b && b.rms / E < 0.012)),
        f.length >= 3
          ? ((z.rms = x.rms),
            (z.maxAbs = x.maxAbs),
            (z.perLine = f.map((V, q) => ({ li: V, ang: x.res[q].ang }))),
            z.perLine.forEach((V) => {
              Math.abs(V.ang) >= 3 && (V.ang > 0 ? S++ : y++);
            }),
            (z.status = z.diverge ? "diverge" : x.maxAbs < 3 ? "ok" : "nonconv"))
          : (z.status = z.diverge ? "diverge" : "few"),
        !I && !z.diverge && x.pt)
      ) {
        let V = N(t.obsV.map((q) => q.p)).c;
        z.vpDist = T(x.pt, V) / v;
      }
    }
    let $ = i.families.filter((c) => c.n >= 3 && c.rms !== void 0),
      l = $.reduce((c, f) => c + f.n, 0) || 1;
    if (
      ((i.convRms = $.length ? Math.sqrt($.reduce((c, f) => c + f.n * f.rms * f.rms, 0) / l) : null),
      a.every(Boolean))
    ) {
      let c = i.families.map((V) => (V.parallel ? "par" : "fin")),
        f = c.filter((V) => V === "par").length,
        x = { nPar: f },
        z = t.norm,
        I = a.map((V, q) => (c[q] === "par" ? [V.vn[0], V.vn[1], 0] : V.vn));
      if (f === 0) {
        let V = a.map((X) => X.pt),
          q = Ht(V);
        q && ((x.impossible = !0), (x.obtuse = q));
      } else if (f === 1) {
        let V = c.indexOf("par"),
          [q, X] = [0, 1, 2].filter((Y) => Y !== V),
          j = a[q].pt,
          Q = a[X].pt;
        if (j && Q) {
          let Y = [Q[0] - j[0], Q[1] - j[1]],
            ft = a[V].dirInf;
          (x.perpErr = 90 - F(Y, ft)), (x.parFam = V), (x.horizonFams = [q, X]);
        }
      } else if (f === 2) {
        let [V, q] = [0, 1, 2].filter((X) => c[X] === "par");
        (x.perpErr = 90 - F(a[V].dirInf, a[q].dirInf)), (x.parFams = [V, q]);
      }
      let L = [(n.c0[0] - z.o[0]) / z.s, (n.c0[1] - z.o[1]) / z.s],
        P = gt(I, { c: L, w: f ? 0.3 : 0.001 });
      if (P.ok && !x.impossible) {
        (x.f = P.f * z.s), (x.c = [z.o[0] + P.c[0] * z.s, z.o[1] + P.c[1] * z.s]);
        let V = 0;
        for (let q of t.obsV) V = Math.max(V, Math.atan(T(q.p, x.c) / x.f) * O);
        x.cone = V;
      } else f === 0 && (x.impossible = !0);
      i.camera = x;
    }
    b && (i.implied = { f: b.f, c: b.c, cone: b.cone, rms: b.rms, rel: b.rms / E }), (i.scale = E);
    let M = r.box && r.box.dimSig ? r.box : b;
    if (M && M.D) {
      let c = Qt(M),
        f = M.dimSig || {},
        x = [
          [0, 1],
          [0, 2],
          [1, 2],
        ].map(([I, L]) => ({ i: I, j: L, lr: Math.log(M.D[I] / M.D[L]), s: f[`${I}${L}`] ?? 0.2 }));
      i.props = { r: c, pairs: x, determined: x.every((I) => I.s < 0.12) };
      let z = [0, 1, 2].sort((I, L) => Math.abs(Math.log(c[L])) - Math.abs(Math.log(c[I])))[0];
      (i.props.worst = z),
        (i.props.spread = Math.max(...M.D) / Math.min(...M.D)),
        (i.props.excess = Math.max(0, ...x.map((I) => Math.abs(I.lr) - 1.5 * I.s)));
      // Насколько куб хуже коробки повторяет рисунок (в долях длины ребра). В некоторых ракурсах
      // (почти фронтальный вид, слабая перспектива) длину рёбер вглубь не отличить от силы
      // перспективы: коробка «находит» вытянутую глубину, хотя куб подходит почти так же хорошо.
      // На стенде у правильных кубов разрыв не больше ~2%, у вытянутых в 1,45 раза — от 3%.
      r.cube && r.box && E > 0 && (i.props.gap = Math.sqrt(Math.max(0, r.cube.rms ** 2 - r.box.rms ** 2)) / E);
      // решает это сравнение, только если сами пропорции по ракурсу определяются неточно
      i.props.cubeOk = i.props.gap !== void 0 && i.props.gap <= 0.025 && !i.props.determined;
    }
    // Мерка пропорций: настоящий куб с тем же ближним углом, теми же направлениями рёбер и той же
    // камерой, что у восстановленной коробки. Его углы — куда должны приходить рёбра рисунка.
    // если рисунок объясняется кубом, мерка строится от правильного куба (того же, что слой «Правильный куб»)
    let GM = i.props && i.props.cubeOk && r.cube && r.cube.X ? { ...r.cube, D: [1, 1, 1] } : M;
    GM && GM.D && GM.X && (i.guide = propGuide(t, GM, i.nearLabel, E));
    // показываем мерку, только когда пропорции действительно не кубические
    i.guide &&
      (i.guide.edges.forEach((q) => q.off && Math.abs(Math.log(i.guide.fam[q.k])) < 0.06 && (q.off = !1)),
      // а исправлять есть что только на самих рёбрах из ближнего угла
      (i.guide.show = m === "cube" && !!i.props && i.props.excess > 0.07 && !i.props.cubeOk && i.guide.edges.some((q) => q.off)));
    let g = i.nearLabel;
    if (t.vOfLabel[g] >= 0 && [0, 1, 2].every((c) => t.vOfLabel[g ^ lt[c]] >= 0) && t.obs.vis.length >= 3) {
      let c = t.obsV.find((I) => I.l === g).p,
        x = [0, 1, 2]
          .map((I) => t.obsV.find((L) => L.l === (g ^ lt[I])).p)
          .map((I) => Math.atan2(I[1] - c[1], I[0] - c[0])),
        z = [0, 1, 2].sort((I, L) => x[I] - x[L]);
      i.y = {
        p: c,
        angles: z.map((I, L) => {
          let P = z[(L + 1) % 3],
            V = x[P] - x[I];
          return L === 2 && (V += 2 * Math.PI), { k1: I, k2: P, deg: V * O, mid: x[I] + V / 2 };
        }),
      };
    }
    if (h) {
      (i.answer = { rms: h.rms, rel: h.rms / E, corners: h.vRes, cone: h.cone }), (i.lineFix = []);
      for (let [c, [f, x]] of t.edgeOf) {
        let z = e[c],
          I = h.P[f],
          L = h.P[x],
          P = mt([L[0] - I[0], L[1] - I[1]], z.d) * O;
        i.lineFix.push({ li: c, ang: P });
      }
    }
    let s = i.camera || {};
    i.families.forEach((c) => {
      if (c.status === "diverge") {
        let f = c.spread < 4;
        (c.weakDiverge = f),
          k.push({
            sev: f ? 2 : 3,
            kind: "diverge",
            fams: [c.k],
            title: f
              ? `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u0441\u043B\u0435\u0433\u043A\u0430 \u0440\u0430\u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0432\u0433\u043B\u0443\u0431\u044C`
              : `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u0440\u0430\u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0432\u0433\u043B\u0443\u0431\u044C`,
            text: f
              ? `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u043F\u043E\u0447\u0442\u0438 \u043F\u0430\u0440\u0430\u043B\u043B\u0435\u043B\u044C\u043D\u044B, \u043D\u043E \u0434\u0430\u043B\u044C\u043D\u0438\u0435 \u0440\u0430\u0437\u0432\u0435\u0434\u0435\u043D\u044B \u0441\u0438\u043B\u044C\u043D\u0435\u0435 \u0431\u043B\u0438\u0436\u043D\u0438\u0445 (\u043D\u0430 ${et(c.spread)}\xB0). \u0423\u0445\u043E\u0434\u044F \u0432\u0434\u0430\u043B\u044C, \u043F\u0430\u0440\u0430\u043B\u043B\u0435\u043B\u044C\u043D\u044B\u0435 \u0440\u0451\u0431\u0440\u0430 \u0434\u043E\u043B\u0436\u043D\u044B \u0441\u0431\u043B\u0438\u0436\u0430\u0442\u044C\u0441\u044F \u0438\u043B\u0438 \u0445\u043E\u0442\u044F \u0431\u044B \u043E\u0441\u0442\u0430\u0432\u0430\u0442\u044C\u0441\u044F \u043F\u0430\u0440\u0430\u043B\u043B\u0435\u043B\u044C\u043D\u044B\u043C\u0438.`
              : `\u0427\u0435\u043C \u0434\u0430\u043B\u044C\u0448\u0435 \u043E\u0442 \u0437\u0440\u0438\u0442\u0435\u043B\u044F, \u0442\u0435\u043C \u0434\u0430\u043B\u044C\u0448\u0435 ${B[c.k]} \u0440\u0451\u0431\u0440\u0430 \u0434\u0440\u0443\u0433 \u043E\u0442 \u0434\u0440\u0443\u0433\u0430 (\u0440\u0430\u0437\u0432\u043E\u0440\u043E\u0442 ${et(c.spread)}\xB0). \u042D\u0442\u043E \u043E\u0431\u0440\u0430\u0442\u043D\u0430\u044F \u043F\u0435\u0440\u0441\u043F\u0435\u043A\u0442\u0438\u0432\u0430: \u043F\u0430\u0440\u0430\u043B\u043B\u0435\u043B\u044C\u043D\u044B\u0435 \u0440\u0451\u0431\u0440\u0430, \u0443\u0445\u043E\u0434\u044F \u0432\u0434\u0430\u043B\u044C, \u0434\u043E\u043B\u0436\u043D\u044B \u0441\u0431\u043B\u0438\u0436\u0430\u0442\u044C\u0441\u044F.`,
          });
      }
    });
    let p = b ? b.rms / E : 1,
      w = p < 0.022,
      A = (c) => {
        let f = i.families[c];
        return f.n >= 3 && f.spread >= 4 && f.status !== "diverge";
      };
    // Если настоящая коробка с настоящей камерой повторяет рисунок почти точно (fitsWell),
    // выводы по отдельным точкам схода не могут быть грубой ошибкой: точки схода почти
    // параллельных рёбер определяются очень неточно.
    let fitsWell = p < 0.012,
      vpReliable = [0, 1, 2].every(A);
    fitsWell && s.perpErr !== void 0 && (s.perpErrSoft = !0);
    if (
      (s.obtuse && ![0, 1, 2].every(A) && ((s.impossible = !1), (s.unreliable = !0)),
      fitsWell && s.impossible && ((s.impossible = !1), (s.marginal = !0)),
      s.horizonFams && !s.horizonFams.every(A) && (s.perpErrSoft = !0),
      s.impossible && s.obtuse && w && s.obtuse.ang < 95 && ((s.impossible = !1), (s.marginal = !0)),
      s.impossible && !s.obtuse && w && ((s.impossible = !1), (s.marginal = !0)),
      s.perpErr !== void 0 && w && Math.abs(s.perpErr) < 8 && (s.perpErrSoft = !0),
      s.impossible && s.obtuse)
    ) {
      let c = s.obtuse.i;
      k.push({
        sev: w ? 2 : 3,
        kind: "camera",
        fams: [c],
        title:
          "\u0422\u0430\u043A\u0438\u0435 \u0442\u043E\u0447\u043A\u0438 \u0441\u0445\u043E\u0434\u0430 \u043D\u0435 \u0434\u0430\u044E\u0442 \u043F\u0440\u044F\u043C\u044B\u0445 \u0443\u0433\u043B\u043E\u0432",
        text: `\u0422\u0440\u0435\u0443\u0433\u043E\u043B\u044C\u043D\u0438\u043A \u0438\u0437 \u0442\u0440\u0451\u0445 \u0442\u043E\u0447\u0435\u043A \u0441\u0445\u043E\u0434\u0430 \u0442\u0443\u043F\u043E\u0443\u0433\u043E\u043B\u044C\u043D\u044B\u0439 (\u0443\u0433\u043E\u043B \u0443 \u0442\u043E\u0447\u043A\u0438 ${de[c]} \u0440\u0451\u0431\u0435\u0440 \u2014 ${Math.round(s.obtuse.ang)}\xB0). \u0423 \u043D\u0430\u0441\u0442\u043E\u044F\u0449\u0435\u0439 \u043A\u043E\u0440\u043E\u0431\u043A\u0438 \u043E\u043D \u0432\u0441\u0435\u0433\u0434\u0430 \u043E\u0441\u0442\u0440\u043E\u0443\u0433\u043E\u043B\u044C\u043D\u044B\u0439, \u0438\u043D\u0430\u0447\u0435 \u0443\u0433\u043B\u044B \u043C\u0435\u0436\u0434\u0443 \u0440\u0451\u0431\u0440\u0430\u043C\u0438 \u043D\u0435 \u043F\u0440\u044F\u043C\u044B\u0435. \u041E\u0431\u044B\u0447\u043D\u043E \u044D\u0442\u043E \u0437\u043D\u0430\u0447\u0438\u0442, \u0447\u0442\u043E ${B[c]} \u0440\u0451\u0431\u0440\u0430 \u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0441\u043B\u0438\u0448\u043A\u043E\u043C \u0441\u0438\u043B\u044C\u043D\u043E \u0438\u043B\u0438 \u0432 \u0434\u0440\u0443\u0433\u0443\u044E \u0441\u0442\u043E\u0440\u043E\u043D\u0443.`,
      });
    }
    if (
      (s.perpErr !== void 0 &&
        Math.abs(s.perpErr) > 3 &&
        !s.perpErrSoft &&
        (s.parFam !== void 0
          ? k.push({
              sev: Math.abs(s.perpErr) > 7 ? 3 : 2,
              kind: "camera",
              fams: [s.parFam],
              title: `${D(B[s.parFam])} \u0440\u0451\u0431\u0440\u0430 \u043D\u0435 \u043F\u0435\u0440\u043F\u0435\u043D\u0434\u0438\u043A\u0443\u043B\u044F\u0440\u043D\u044B \u0433\u043E\u0440\u0438\u0437\u043E\u043D\u0442\u0443`,
              text: `${D(B[s.parFam])} \u0440\u0451\u0431\u0440\u0430 \u043F\u0430\u0440\u0430\u043B\u043B\u0435\u043B\u044C\u043D\u044B \u0434\u0440\u0443\u0433 \u0434\u0440\u0443\u0433\u0443 \u2014 \u0437\u043D\u0430\u0447\u0438\u0442, \u043E\u043D\u0438 \u0434\u043E\u043B\u0436\u043D\u044B \u0438\u0434\u0442\u0438 \u043F\u043E\u0434 \u043F\u0440\u044F\u043C\u044B\u043C \u0443\u0433\u043B\u043E\u043C \u043A \u043B\u0438\u043D\u0438\u0438 \u0447\u0435\u0440\u0435\u0437 \u0434\u0432\u0435 \u0434\u0440\u0443\u0433\u0438\u0435 \u0442\u043E\u0447\u043A\u0438 \u0441\u0445\u043E\u0434\u0430 (\u0433\u043E\u0440\u0438\u0437\u043E\u043D\u0442\u0443). \u0421\u0435\u0439\u0447\u0430\u0441 \u043E\u0442\u043A\u043B\u043E\u043D\u0435\u043D\u0438\u0435 ${Math.round(Math.abs(s.perpErr))}\xB0.`,
            })
          : s.parFams &&
            k.push({
              sev: 2,
              kind: "camera",
              fams: s.parFams,
              title:
                "\u041F\u0435\u0440\u0435\u0434\u043D\u044F\u044F \u0433\u0440\u0430\u043D\u044C \u0434\u043E\u043B\u0436\u043D\u0430 \u0431\u044B\u0442\u044C \u043F\u0440\u044F\u043C\u043E\u0443\u0433\u043E\u043B\u044C\u043D\u0438\u043A\u043E\u043C",
              text: `${D(B[s.parFams[0]])} \u0438 ${B[s.parFams[1]]} \u0440\u0451\u0431\u0440\u0430 \u043D\u0435 \u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F, \u0437\u043D\u0430\u0447\u0438\u0442, \u044D\u0442\u0430 \u0433\u0440\u0430\u043D\u044C \u0441\u043C\u043E\u0442\u0440\u0438\u0442 \u043F\u0440\u044F\u043C\u043E \u043D\u0430 \u0442\u0435\u0431\u044F. \u0422\u043E\u0433\u0434\u0430 \u0443\u0433\u043E\u043B \u043C\u0435\u0436\u0434\u0443 \u043D\u0438\u043C\u0438 \u0434\u043E\u043B\u0436\u0435\u043D \u0431\u044B\u0442\u044C 90\xB0, \u0430 \u0441\u0435\u0439\u0447\u0430\u0441 \u043E\u043D \u043E\u0442\u043B\u0438\u0447\u0430\u0435\u0442\u0441\u044F \u043D\u0430 ${Math.round(Math.abs(s.perpErr))}\xB0.`,
            })),
      i.families.forEach((c) => {
        if (c.status !== "nonconv") return;
        let f = c.perLine.slice().sort((x, z) => Math.abs(z.ang) - Math.abs(x.ang))[0];
        k.push({
          sev: c.maxAbs > 6 ? 2 : 1,
          slight: c.maxAbs <= 4.5,
          kind: "conv",
          fams: [c.k],
          line: f.li,
          title: `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u043D\u0435 \u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0432 \u043E\u0434\u043D\u0443 \u0442\u043E\u0447\u043A\u0443`,
          text: `\u0421\u0438\u043B\u044C\u043D\u0435\u0435 \u0432\u0441\u0435\u0433\u043E \u0432\u044B\u0431\u0438\u0432\u0430\u0435\u0442\u0441\u044F \u043E\u0434\u043D\u0430 \u043B\u0438\u043D\u0438\u044F: ${et(Math.abs(f.ang))}\xB0 ${f.ang > 0 ? "\u21BB \u043F\u043E \u0447\u0430\u0441\u043E\u0432\u043E\u0439" : "\u21BA \u043F\u0440\u043E\u0442\u0438\u0432 \u0447\u0430\u0441\u043E\u0432\u043E\u0439"} \u043E\u0442 \u043E\u0431\u0449\u0435\u0439 \u0442\u043E\u0447\u043A\u0438 \u0441\u0445\u043E\u0434\u0430. \u0420\u0430\u0437\u0431\u0440\u043E\u0441 \u043F\u043E \u0441\u0435\u043C\u0435\u0439\u0441\u0442\u0432\u0443 \u2014 ${et(c.rms)}\xB0.`,
        });
      }),
      m === "cube" && i.props && i.props.excess > 0.07 && !i.props.cubeOk)
    ) {
      let gd = i.guide,
        c = gd ? [0, 1, 2].sort((x, z) => Math.abs(Math.log(gd.fam[z])) - Math.abs(Math.log(gd.fam[x])))[0] : i.props.worst,
        f = gd ? gd.fam[c] : i.props.r[c],
        others = [0, 1, 2].filter((x) => x !== c),
        pct = Math.round(Math.abs(f - 1) * 100);
      k.push({
        sev: i.props.excess > 0.2 && (i.props.determined || !(i.props.gap !== void 0 && i.props.gap <= 0.04)) ? 2 : 1,
        kind: "props",
        fams: [c],
        title: f > 1 ? `${D(B[c])} рёбра слишком длинные для куба` : `${D(B[c])} рёбра слишком короткие для куба`,
        text: gd
          ? `У настоящей коробки, которая получается из рисунка, ${B[c]} рёбра ${f > 1 ? "длиннее" : "короче"} ${others.map((x) => de[x]).join(" и ")} в ${et(f > 1 ? f : 1 / f, 2)} раза${pct ? ` (на ${pct}%)` : ""}. ${f > 1 ? "Укороти" : "Продли"} их до зелёных отметок на холсте: там кончались бы рёбра настоящего куба с тем же ближним углом и тем же взглядом.`
          : `Если восстановить по рисунку настоящую коробку, ${B[c]} рёбра у неё в ${et(f > 1 ? f : 1 / f, 2)} раза ${f > 1 ? "длиннее" : "короче"} среднего.`,
      });
    }
    let R = vpReliable && s.cone !== void 0 ? s.cone : i.implied ? i.implied.cone : s.cone;
    i.cone = R;
    if (
      (R > 34 &&
        k.push({
          sev: R > 45 ? 2 : 1,
          kind: "distort",
          title:
            "\u041F\u0435\u0440\u0441\u043F\u0435\u043A\u0442\u0438\u0432\u0430 \u0441\u043B\u0438\u0448\u043A\u043E\u043C \u0441\u0438\u043B\u044C\u043D\u0430\u044F",
          text: `\u0427\u0442\u043E\u0431\u044B \u0443\u0432\u0438\u0434\u0435\u0442\u044C \u043A\u043E\u0440\u043E\u0431\u043A\u0443 \u0442\u0430\u043A, \u0433\u043B\u0430\u0437 \u0434\u043E\u043B\u0436\u0435\u043D \u0431\u044B\u0442\u044C \u043E\u0447\u0435\u043D\u044C \u0431\u043B\u0438\u0437\u043A\u043E: \u043A\u0440\u0430\u0439 \u043A\u043E\u0440\u043E\u0431\u043A\u0438 \u043D\u0430 ${Math.round(R)}\xB0 \u043E\u0442 \u0446\u0435\u043D\u0442\u0440\u0430 \u0432\u0437\u0433\u043B\u044F\u0434\u0430 (\u043A\u043E\u043C\u0444\u043E\u0440\u0442\u043D\u043E \u0434\u043E 30\xB0). \u0412 \u0442\u0430\u043A\u043E\u043C \u0432\u0438\u0434\u0435 \u043A\u0443\u0431 \u0432\u044B\u0433\u043B\u044F\u0434\u0438\u0442 \u0438\u0441\u043A\u0430\u0436\u0451\u043D\u043D\u044B\u043C. \u041E\u0442\u043E\u0434\u0432\u0438\u043D\u044C \u0442\u043E\u0447\u043A\u0438 \u0441\u0445\u043E\u0434\u0430 \u0434\u0430\u043B\u044C\u0448\u0435.`,
        }),
      i.families.forEach((c) => {
        c.vpDist !== void 0 &&
          c.vpDist < 0.9 &&
          R > 28 &&
          c.status !== "diverge" &&
          k.push({
            sev: 1,
            kind: "strong",
            fams: [c.k],
            title: `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0441\u043B\u0438\u0448\u043A\u043E\u043C \u0440\u0435\u0437\u043A\u043E`,
            text: "\u0422\u043E\u0447\u043A\u0430 \u0441\u0445\u043E\u0434\u0430 \u043F\u043E\u0447\u0442\u0438 \u0443 \u0441\u0430\u043C\u043E\u0439 \u043A\u043E\u0440\u043E\u0431\u043A\u0438. \u0422\u0430\u043A \u0431\u044B\u0432\u0430\u0435\u0442, \u0442\u043E\u043B\u044C\u043A\u043E \u0435\u0441\u043B\u0438 \u0441\u043C\u043E\u0442\u0440\u0435\u0442\u044C \u043D\u0430 \u043D\u0435\u0451 \u0432 \u0443\u043F\u043E\u0440.",
          });
      }),
      i.y && i.y.angles.some((c) => c.deg < 89))
    ) {
      let c = Math.min(...i.y.angles.map((f) => f.deg));
      k.push({
        sev: 1,
        kind: "y",
        title:
          "\u041E\u0441\u0442\u0440\u044B\u0439 \u0443\u0433\u043E\u043B \u0443 \u0431\u043B\u0438\u0436\u043D\u0435\u0439 \u0432\u0435\u0440\u0448\u0438\u043D\u044B",
        text: `\u041E\u0434\u0438\u043D \u0438\u0437 \u0443\u0433\u043B\u043E\u0432 \xABY\xBB \u0443 \u0431\u043B\u0438\u0436\u043D\u0435\u0439 \u0432\u0435\u0440\u0448\u0438\u043D\u044B \u2014 ${Math.round(c)}\xB0. \u041F\u0440\u0438 \u043E\u0431\u044B\u0447\u043D\u043E\u043C \u0432\u0437\u0433\u043B\u044F\u0434\u0435 \u0432\u0441\u0435 \u0442\u0440\u0438 \u0431\u043E\u043B\u044C\u0448\u0435 90\xB0; \u043C\u0435\u043D\u044C\u0448\u0435 \u0431\u044B\u0432\u0430\u0435\u0442 \u0442\u043E\u043B\u044C\u043A\u043E \u0443 \u043A\u0440\u0430\u044F \u043E\u0447\u0435\u043D\u044C \u0448\u0438\u0440\u043E\u043A\u043E\u0433\u043E \u043A\u0430\u0434\u0440\u0430.`,
      });
    }
    if (
      (i.families.forEach((c) => {
        c.n > 0 &&
          c.n < 3 &&
          d.push({
            kind: "few",
            text: `${D(B[c.k])}: ${c.n === 1 ? "\u043E\u0434\u043D\u043E \u0440\u0435\u0431\u0440\u043E" : "\u0434\u0432\u0430 \u0440\u0435\u0431\u0440\u0430"} \u2014 \u043F\u0440\u043E\u0432\u0435\u0440\u0438\u0442\u044C \u0438\u0445 \u0441\u0445\u043E\u0434\u0438\u043C\u043E\u0441\u0442\u044C \u043D\u0435\u043B\u044C\u0437\u044F (\u0447\u0435\u0440\u0435\u0437 \u0434\u0432\u0435 \u043B\u0438\u043D\u0438\u0438 \u0432\u0441\u0435\u0433\u0434\u0430 \u043F\u0440\u043E\u0445\u043E\u0434\u0438\u0442 \u043E\u0431\u0449\u0430\u044F \u0442\u043E\u0447\u043A\u0430). \u0414\u043E\u0440\u0438\u0441\u0443\u0439 \u0435\u0449\u0451 \u0440\u0435\u0431\u0440\u043E \u044D\u0442\u043E\u0433\u043E \u043D\u0430\u043F\u0440\u0430\u0432\u043B\u0435\u043D\u0438\u044F, \u0445\u043E\u0442\u044F \u0431\u044B \u043D\u0435\u0432\u0438\u0434\u0438\u043C\u043E\u0435.`,
          });
      }),
      y + S >= 3 &&
        (y === 0 || S === 0) &&
        k.push({
          sev: 0,
          kind: "bias",
          title:
            "\u041E\u0448\u0438\u0431\u043A\u0438 \u0432 \u043E\u0434\u043D\u0443 \u0441\u0442\u043E\u0440\u043E\u043D\u0443",
          text: `\u0412\u0441\u0435 \u0437\u0430\u043C\u0435\u0442\u043D\u044B\u0435 \u043E\u0442\u043A\u043B\u043E\u043D\u0435\u043D\u0438\u044F \u043F\u043E\u0432\u0451\u0440\u043D\u0443\u0442\u044B ${y ? "\u043F\u0440\u043E\u0442\u0438\u0432 \u0447\u0430\u0441\u043E\u0432\u043E\u0439 \u21BA" : "\u043F\u043E \u0447\u0430\u0441\u043E\u0432\u043E\u0439 \u21BB"}: \u043F\u043E\u0445\u043E\u0436\u0435 \u043D\u0430 \u043F\u0440\u0438\u0432\u044B\u0447\u043A\u0443 \u0440\u0443\u043A\u0438. \u041F\u043E\u043F\u0440\u043E\u0431\u0443\u0439 \u043F\u043E\u0432\u043E\u0440\u0430\u0447\u0438\u0432\u0430\u0442\u044C \u043B\u0438\u0441\u0442 \u0438\u043B\u0438 \u043F\u0440\u043E\u0432\u043E\u0434\u0438\u0442\u044C \u043B\u0438\u043D\u0438\u0438 \u043E\u0442 \u043F\u043B\u0435\u0447\u0430.`,
        }),
      i.answer)
    ) {
      let c = i.answer.corners.slice().sort((f, x) => x.d - f.d)[0],
        // p — насколько даже лучшая настоящая коробка (с любыми пропорциями) не совпадает с рисунком
        sevImpl = p > 0.018 ? 2 : p > 0.013 ? 1 : 0,
        sevCorner = c ? (c.d > 0.11 * E ? 2 : c.d > Math.max(9, 0.055 * E) ? 1 : 0) : 0;
      c &&
        Math.max(sevImpl, sevCorner) > 0 &&
        k.push({
          sev: Math.max(sevImpl, sevCorner),
          impl: p,
          kind: "corner",
          label: c.l,
          title:
            "\u0423\u0433\u043E\u043B \u0437\u0430\u043C\u0435\u0442\u043D\u043E \u043D\u0435 \u043D\u0430 \u043C\u0435\u0441\u0442\u0435",
          text: `\u0421\u0430\u043C\u044B\u0439 \u043D\u0435\u0442\u043E\u0447\u043D\u044B\u0439 \u0443\u0433\u043E\u043B \u2014 \u0432 ${Math.round(c.d)} \u043F\u0438\u043A\u0441. \u043E\u0442 \u043F\u0440\u0430\u0432\u0438\u043B\u044C\u043D\u043E\u0433\u043E ${m === "cube" ? "\u043A\u0443\u0431\u0430" : "\u043A\u043E\u0440\u043E\u0431\u043A\u0438"}. \u041F\u0443\u043D\u043A\u0442\u0438\u0440 \u043D\u0430 \u0445\u043E\u043B\u0441\u0442\u0435 \u043F\u043E\u043A\u0430\u0437\u044B\u0432\u0430\u0435\u0442, \u043A\u0443\u0434\u0430 \u0435\u0433\u043E \u0441\u0434\u0432\u0438\u043D\u0443\u0442\u044C.${sevImpl >= 2 ? ` Такую картинку не даёт ни одна настоящая коробка: даже самая похожая расходится с рисунком в среднем на ${Math.round(p * E)} пикс. в углах.` : ""}`,
        });
    }
    return (
      (i.looseFrac = n.looseFrac || 0),
      n.looseCount &&
        k.push({
          sev: i.looseFrac > 0.08 ? 2 : 1,
          kind: "loose",
          title:
            n.looseCount === 1
              ? "\u041E\u0434\u043D\u0430 \u043B\u0438\u043D\u0438\u044F \u043D\u0435 \u0441\u0442\u0430\u043B\u0430 \u0440\u0435\u0431\u0440\u043E\u043C"
              : `${n.looseCount} \u043B\u0438\u043D\u0438\u0439 \u043D\u0435 \u0441\u0442\u0430\u043B\u0438 \u0440\u0451\u0431\u0440\u0430\u043C\u0438`,
          text:
            (i.looseFrac > 0.08
              ? "Проверка неполная: эти линии в оценке не участвуют, поэтому балл может быть завышен. "
              : "") + "\u0421\u0435\u0440\u044B\u0435 \u043B\u0438\u043D\u0438\u0438 \u043D\u0435 \u0443\u0434\u0430\u043B\u043E\u0441\u044C \u043F\u0440\u0438\u0432\u044F\u0437\u0430\u0442\u044C \u043A \u0443\u0433\u043B\u0430\u043C \u043A\u043E\u0440\u043E\u0431\u043A\u0438. \u041E\u0431\u044B\u0447\u043D\u043E \u044D\u0442\u043E \u0440\u0435\u0431\u0440\u043E, \u043A\u043E\u0442\u043E\u0440\u043E\u0435 \u043D\u0435 \u0434\u043E\u0445\u043E\u0434\u0438\u0442 \u0434\u043E \u0443\u0433\u043B\u0430, \u0438\u043B\u0438 \u043E\u0434\u043D\u0430 \u043B\u0438\u043D\u0438\u044F, \u043F\u0440\u043E\u0432\u0435\u0434\u0451\u043D\u043D\u0430\u044F \u0447\u0435\u0440\u0435\u0437 \u0434\u0432\u0430 \u0440\u0435\u0431\u0440\u0430 \u0431\u0435\u0437 \u0438\u0437\u043B\u043E\u043C\u0430.",
        }),
      (i.misplaced = n.misplaced || []),
      i.misplaced.length &&
        k.push({
          sev: 2,
          kind: "misplaced",
          lines: i.misplaced.map((x) => x.line),
          off: misOff(i.misplaced),
          title: i.misplaced.some((x) => x.hidden) ? "Невидимые рёбра нарисованы не там" : "Рёбра нарисованы не там",
          text: `${i.misplaced.length === 1 ? "Эта линия идёт" : "Эти линии идут"} вдоль рёбер ${m === "cube" ? "куба" : "коробки"}, но в стороне от них${i.misplaced.some((x) => x.corner) ? ": задний угол нарисован в " + Math.round(misOff(i.misplaced)) + " пикс. от своего места" : " — до " + Math.round(misOff(i.misplaced)) + " пикс"}. ${i.misplaced.some((x) => x.hidden) ? "Задний (невидимый) угол должен быть там, где сходятся рёбра из соседних углов в свои точки схода. " : ""}Зелёный пунктир «${m === "cube" ? "Правильный куб" : "Правильная коробка"}» показывает, где ${i.misplaced.length === 1 ? "она должна" : "они должны"} идти.`,
          fix: i.misplaced.map((x) => ({ line: x.line, p: x.pa, q: x.pb })),
        }),
      k.sort((c, f) => f.sev - c.sev),
      $.forEach((c) => {
        c.status === "ok" &&
          d.push({
            kind: "ok",
            text: `${D(B[c.k])} \u0440\u0451\u0431\u0440\u0430 \u0441\u0445\u043E\u0434\u044F\u0442\u0441\u044F \u0432 \u043E\u0434\u043D\u0443 \u0442\u043E\u0447\u043A\u0443 (\u0440\u0430\u0437\u0431\u0440\u043E\u0441 ${et(c.rms)}\xB0)`,
          });
      }),
      m === "cube" &&
        i.props &&
        ((i.props.excess <= 0.07 && i.props.determined) || i.props.cubeOk) &&
        d.push({
          kind: "ok",
          text: "\u041F\u0440\u043E\u043F\u043E\u0440\u0446\u0438\u0438 \u043A\u0430\u043A \u0443 \u043A\u0443\u0431\u0430",
        }),
      R !== void 0 &&
        R <= 34 &&
        !s.impossible &&
        d.push({
          kind: "ok",
          text: `\u0422\u043E\u0447\u043A\u0438 \u0441\u0445\u043E\u0434\u0430 \u0441\u043E\u0433\u043B\u0430\u0441\u043E\u0432\u0430\u043D\u044B: \u0442\u0430\u043A\u043E\u0439 \u0432\u0438\u0434 \u0434\u0430\u0451\u0442 \u043D\u0430\u0441\u0442\u043E\u044F\u0449\u0430\u044F \u043A\u0430\u043C\u0435\u0440\u0430 (\u043A\u0440\u0430\u0439 \u043A\u043E\u0440\u043E\u0431\u043A\u0438 \u0432 ${Math.round(R)}\xB0 \u043E\u0442 \u0446\u0435\u043D\u0442\u0440\u0430 \u0432\u0437\u0433\u043B\u044F\u0434\u0430)`,
        }),
      (i.score = ge(i, m, E)),
      i
    );
  }
  function propGuide(t, M, n0, E) {
    // сторона куба — по среднему из трёх направлений (медиана): обычно два направления нарисованы
    // верно, и мерка подсказывает, что поправить только в третьем
    let side = M.D.slice().sort((a, b) => a - b)[1],
      ref = M.D.indexOf(side),
      Xn = M.X[n0],
      Y = [...Array(8)].map((_, k) =>
        [0, 1, 2].map((q) => Xn[q] + [0, 1, 2].reduce((a, j) => a + M.R[q][j] * side * (((k >> j) & 1) - ((n0 >> j) & 1)), 0)),
      );
    if (Y.some((y) => !(y[2] > 0.02 * Xn[2]))) return null;
    let P = Y.map((y) => [M.c[0] + (M.f * y[0]) / y[2], M.c[1] + (M.f * y[1]) / y[2]]),
      obsN = t.obsV.find((v) => v.l === n0),
      // совмещаем ближний угол мерки с нарисованным
      sh = obsN ? [obsN.p[0] - P[n0][0], obsN.p[1] - P[n0][1]] : [0, 0];
    P = P.map((p) => [p[0] + sh[0], p[1] + sh[1]]);
    let fam = M.D.map((d) => d / side),
      // меньше ~6% рука не различает — такие расхождения не показываем
      tol = Math.max(6, 0.06 * E),
      corners = t.obsV
        .filter((v) => v.l !== n0)
        .map((v) => {
          let q = P[v.l],
            d = Math.hypot(q[0] - v.p[0], q[1] - v.p[1]);
          return { l: v.l, p: v.p, q, d, off: d > tol };
        }),
      // три ребра из ближнего угла: где должен быть их конец вдоль нарисованной линии
      near = [0, 1, 2].map((j) => {
        let l2 = n0 ^ lt[j],
          o = t.obsV.find((v) => v.l === l2),
          A = obsN ? obsN.p : P[n0],
          q = P[l2],
          dir = [q[0] - A[0], q[1] - A[1]],
          L = Math.hypot(...dir) || 1;
        // конец ребра: дальний угол, а если он не собран — дальний конец нарисованной линии этого ребра
        let endP = o ? o.p : null;
        if (!endP) {
          let ln = (t.obsL || []).find((q) => (q.la === n0 && q.lb === l2) || (q.la === l2 && q.lb === n0));
          ln && (endP = Math.hypot(ln.a[0] - A[0], ln.a[1] - A[1]) > Math.hypot(ln.b[0] - A[0], ln.b[1] - A[1]) ? ln.a : ln.b);
        }
        if (!endP) return { k: j, l: l2, q, have: !1 };
        let cur = ((endP[0] - A[0]) * dir[0] + (endP[1] - A[1]) * dir[1]) / L;
        return { k: j, l: l2, q, end: endP, ratio: cur / L, pct: Math.round((cur / L - 1) * 100), have: !0, off: Math.abs(cur - L) > tol && Math.abs(cur / L - 1) > 0.06 };
      });
    return { near: n0, P, fam, ref, corners, edges: near, tol, any: corners.some((c) => c.off) };
  }
  function Mt(t, e, n) {
    return vt((100 * (n - t)) / (n - e), 0, 100);
  }
  function ge(t, e, n) {
    let r = [];
    if (
      (t.convRms !== null &&
        t.convRms !== void 0 &&
        r.push({
          key: "conv",
          name: "\u0421\u0445\u043E\u0434\u0438\u043C\u043E\u0441\u0442\u044C \u0440\u0451\u0431\u0435\u0440",
          val: Mt(t.convRms, 0.8, 6),
          w: 0.3,
        }),
      t.implied &&
        r.push({
          key: "cons",
          name: "\u0421\u043E\u0433\u043B\u0430\u0441\u043E\u0432\u0430\u043D\u043D\u043E\u0441\u0442\u044C \u043F\u0435\u0440\u0441\u043F\u0435\u043A\u0442\u0438\u0432\u044B",
          val: Mt(t.implied.rel, 0.012, 0.08),
          w: 0.2,
        }),
      e === "cube" &&
        t.props &&
        r.push({
          key: "props",
          name: "\u041F\u0440\u043E\u043F\u043E\u0440\u0446\u0438\u0438 \u043A\u0443\u0431\u0430",
          // рисунок объясняется кубом — пропорции верные: 90–100 по тому, насколько куб хуже коробки
          val: t.props.cubeOk ? Mt(t.props.gap, 0, 0.25) : Mt(t.props.excess, 0.04, 0.45),
          w: 0.2,
        }),
      t.answer &&
        r.push({
          key: "answer",
          name:
            e === "cube"
              ? "\u0411\u043B\u0438\u0437\u043E\u0441\u0442\u044C \u043A \u043F\u0440\u0430\u0432\u0438\u043B\u044C\u043D\u043E\u043C\u0443 \u043A\u0443\u0431\u0443"
              : "\u0411\u043B\u0438\u0437\u043E\u0441\u0442\u044C \u043A \u043F\u0440\u0430\u0432\u0438\u043B\u044C\u043D\u043E\u0439 \u043A\u043E\u0440\u043E\u0431\u043A\u0435",
          val: Mt(t.answer.rel, 0.015, 0.12),
          w: 0.3,
        }),
      !r.length)
    )
      return null;
    let a = r.reduce((h, v) => h + v.w, 0),
      o = r.reduce((h, v) => h + v.val * v.w, 0) / a;
    (o = 0.75 * o + 0.25 * Math.min(...r.map((h) => h.val))),
      t.families.some((h) => h.status === "diverge" && !h.weakDiverge)
        ? (o = Math.min(o, 45))
        : t.families.some((h) => h.status === "diverge") && (o = Math.min(o, 68)),
      t.camera && t.camera.impossible && (o = Math.min(o, 55));
    // рёбра, нарисованные в стороне от своих мест (обычно невидимый угол), — ошибка построения
    t.misplaced && t.misplaced.length && (o = Math.min(o, 62 - Math.min(20, (misOff(t.misplaced) / Math.max(1, t.misplaced[0].off / t.misplaced[0].relOff)) * 100)));
    let partial = (t.looseFrac || 0) > 0.08;
    partial && (o = Math.min(o, 70));
    let m = t.cone;
    m > 34 && (o -= Math.min(20, (m - 34) * 1.2)),
      (o = Math.round(vt(o, 0, 100))),
      r.forEach((h) => (h.val = Math.round(h.val)));
    let b =
      o >= 90
        ? "\u043E\u0442\u043B\u0438\u0447\u043D\u043E"
        : o >= 75
          ? "\u0445\u043E\u0440\u043E\u0448\u043E"
          : o >= 60
            ? "\u043D\u0435\u043F\u043B\u043E\u0445\u043E"
            : "\u043D\u0430\u0434\u043E \u043F\u043E\u0440\u0430\u0431\u043E\u0442\u0430\u0442\u044C";
    return partial && (b = "проверка неполная"), { total: o, grade: b, parts: r, partial };
  }
  function Wt(t, e, n) {
    let r = t
      .map((d, i) => {
        let u = d.fits.free;
        if (!u || !u.cov) return null;
        let y = [6, 7, 8].map((M) => [6, 7, 8].map((g) => u.cov[M][g])),
          S = d.size,
          $ = [Math.log(u.f), u.c[0], u.c[1]],
          l = [
            [y[0][0], y[0][1] * S, y[0][2] * S],
            [y[1][0] * S, y[1][1] * S * S, y[1][2] * S * S],
            [y[2][0] * S, y[2][1] * S * S, y[2][2] * S * S],
          ];
        return (
          (l[0][0] += 0.0036),
          (l[1][1] += (0.03 * u.f) ** 2),
          (l[2][2] += (0.03 * u.f) ** 2),
          { i, x: $, C: l, Ci: Yt(l), f: u.f }
        );
      })
      .filter(Boolean);
    if (r.length < 2) return null;
    let a = [0, 1, 2].map((d) => xe(r.map((i) => i.x[d]))),
      o = (d, i) => {
        let u = d.x.map((y, S) => y - i[S]);
        return Math.sqrt(
          Math.max(
            0,
            u.reduce((y, S, $) => y + S * u.reduce((l, M, g) => l + d.Ci[$][g] * M, 0), 0),
          ),
        );
      };
    for (let d = 0; d < 12; d++) {
      let i = [
          [0, 0, 0],
          [0, 0, 0],
          [0, 0, 0],
        ],
        u = [0, 0, 0];
      r.forEach((S) => {
        let $ = o(S, a),
          l = 1 / (1 + ($ * $) / 4);
        for (let M = 0; M < 3; M++) {
          u[M] += l * S.Ci[M].reduce((g, s, p) => g + s * S.x[p], 0);
          for (let g = 0; g < 3; g++) i[M][g] += l * S.Ci[M][g];
        }
      });
      let y = Yt(i);
      if (!y) break;
      a = [0, 1, 2].map((S) => y[S].reduce(($, l, M) => $ + l * u[M], 0));
    }
    let m = Math.exp(a[0]),
      b = [a[1], a[2]],
      h = { f: m, c: b, issues: [] };
    r.forEach((d) => {
      let i = o(d, a),
        u = d.x[0] - a[0],
        y = Math.hypot(d.x[1] - b[0], d.x[2] - b[1]) / m,
        S = i > 3 && (Math.abs(u) > 0.25 || y > 0.2);
      h.issues.push({ box: d.i, d: i, fRatio: Math.exp(u), dc: y, odd: S });
    });
    let v = h.issues.filter((d) => !d.odd).map((d) => t[d.box]),
      E = { f: m, c: b };
    if (v.length >= 2) {
      let d = Rt(v, n);
      d && (E = { f: d.f, c: d.c });
    }
    h.issues.forEach((d) => {
      let i = t[d.box],
        u = i.fits.free,
        y = H(i.obs, {
          c0: n.c0,
          page: Math.hypot(n.page.w, n.page.h),
          size: i.size,
          box: !0,
          camera: "free",
          cam: E,
          vps: i.vps.map((S) => S && S.v),
        });
      (d.fixedRel = y ? y.rms / i.size : 1),
        (d.ownRel = u.rms / i.size),
        (d.fixedFit = y),
        d.odd && d.fixedRel < Math.max(0.02, 2 * d.ownRel) && (d.odd = !1);
    });
    let k = h.issues.filter((d) => !d.odd).map((d) => t[d.box]);
    if (k.length >= 2) {
      let d = Rt(k, n);
      d && ((h.fit = d), (h.f = d.f), (h.c = d.c));
    }
    return (h.horizon = Me(t, h)), h;
  }
  function xe(t) {
    let e = t.slice().sort((n, r) => n - r);
    return e[e.length >> 1];
  }
  function Yt(t) {
    let [e, n, r] = t[0],
      [a, o, m] = t[1],
      [b, h, v] = t[2],
      E = o * v - m * h,
      k = -(a * v - m * b),
      d = a * h - o * b,
      i = e * E + n * k + r * d;
    return Math.abs(i) < 1e-300
      ? null
      : [
          [E / i, -(n * v - r * h) / i, (n * m - r * o) / i],
          [k / i, (e * v - r * b) / i, -(e * m - r * a) / i],
          [d / i, -(e * h - n * b) / i, (e * o - n * a) / i],
        ];
  }
  function Me(t, e) {
    if (!e.fit) return null;
    let n = e.fit.boxes.filter(Boolean).map((r) => [0, 1, 2].map((a) => [r.R[0][a], r.R[1][a], r.R[2][a]]));
    if (n.length < 2) return null;
    for (let r = 0; r < 3; r++) {
      let a = n[0][r],
        o = n.map((v) =>
          v.findIndex((E) => Math.abs(E[0] * a[0] + E[1] * a[1] + E[2] * a[2]) > Math.cos(6 / O)),
        );
      if (o.some((v) => v < 0)) continue;
      let m = e.f,
        b = e.c,
        h = a;
      return {
        n: [h[0], h[1], h[2]],
        f: m,
        c: b,
        line: [h[0] / m, h[1] / m, h[2] - (h[0] * b[0] + h[1] * b[1]) / m],
        upFam: o,
      };
    }
    return null;
  }
  function te(t, e = {}) {
    let n = zt(),
      m = [],
      b = [];
    t.forEach((i, u) => {
      if (!i.pts || i.pts.length < 2) return;
      let y = Ft(i.pts);
      if (y.curve) {
        b.push(u);
        return;
      }
      y.segs.forEach((S) => m.push({ ...S, stroke: u, hidden: !!i.hidden }));
    });
    let v = analyzeSegs(m, b, e);
    // Повторный разбор: возможно, два ребра слились в одну линию (пологий излом, угол на продолжении
    // соседнего ребра, или в ракурсе «углом к зрителю» рёбра от ближнего и невидимого угла легли на
    // одну прямую). Признаки: часть линий не стала рёбрами или ни одна настоящая коробка не подходит.
    // Разрезаем подозрительные линии и разбираем заново; разрез оставляем, только если он объясняет
    // рисунок заметно лучше. Число попыток фиксировано, чтобы результат не зависел от скорости компьютера.
    // «Пересчитать с нуля» (deep): порог ниже, попыток и вариантов больше
    let deep = !!e.deep,
      want = (x) => (deep ? unexplainedFrac(x) > 0.015 || fitBadness(x) > 0.012 : needsRetry(x));
    if (v.lines.length >= 7 && v.lines.length <= (deep ? 30 : 18) && want(v)) {
      let attempts = 0;
      // предварительный результат сразу, уточнённый — следом
      e.onPartial && ((v.ms = zt() - n), e.onPartial(v));
      for (let round = 0; round < (deep ? 5 : 3) && want(v); round++) {
        let improved = !1;
        for (let cand of cutCandidates(m, v.lines).slice(0, deep ? 8 : 4)) {
          if (attempts++ >= (e.maxRetries ?? (deep ? 8 : 4))) break;
          // повторные разборы — с обычным набором масштабов, иначе «с нуля» слишком долго
          let v2 = analyzeSegs(cand.m, b, { ...e, deep: !1 });
          v2.dropped = (v.dropped || 0) + (cand.drop || 0);
          if (v2.boxes.length >= v.boxes.length && parseQuality(v2) < parseQuality(v) - (deep ? 0.006 : 0.015)) {
            (v = v2), (m = cand.m), (improved = !0);
            break;
          }
        }
        if (!improved) break;
      }
    }
    return (v.ms = zt() - n), v;
  }
  // Насколько плохо даже лучшая настоящая коробка повторяет рисунок (среднее по коробкам).
  // насколько ребро не на месте: сдвиг нарисованного заднего угла, если он найден, иначе отступ линии от ребра
  const misOff = (ms) => (ms.some((x) => x.corner) ? Math.max(...ms.filter((x) => x.corner).map((x) => x.off)) : Math.max(...ms.map((x) => x.off)));
  function matchLoose(bx, L, loose, target) {
    let F = (target === "cube" ? bx.fits.cube : bx.fits.box) || bx.fits.free,
      out = { partial: [], misplaced: [] };
    if (!F || !F.P || !loose.length) return out;
    let P = F.P,
      size = bx.size || N(P).diag,
      tol = Math.max(6, 0.035 * size),
      E = [];
    for (let I = 0; I < 8; I++) for (let c = 0; c < 3; c++) I & lt[c] || E.push([I, I | lt[c], c]);
    // невидимые рёбра: оба конца не на видимых гранях (у подгонки — видимость граней vis)
    let visV = new Set(((bx.obs && bx.obs.vis) || []).flatMap((f) => (K[f] ? K[f].v : []))),
      hull = convexHull(P),
      inside = (q) => pointInPoly(q, hull),
      cand = [];
    for (let i of loose) {
      let l = L[i];
      if (l.len < 0.08 * size) continue;
      let d = bt([l.b[0] - l.a[0], l.b[1] - l.a[1]]),
        best = null;
      for (let [I, J, c] of E) {
        let pa = P[I],
          pb = P[J],
          e = [pb[0] - pa[0], pb[1] - pa[1]],
          Le = Math.hypot(e[0], e[1]) || 1,
          u = [e[0] / Le, e[1] / Le],
          ang = (Math.acos(Math.min(1, Math.abs(d[0] * u[0] + d[1] * u[1]))) * 180) / Math.PI;
        if (ang > 12) continue;
        let n = [-u[1], u[0]],
          pr = (q) => [((q[0] - pa[0]) * u[0] + (q[1] - pa[1]) * u[1]) / Le, Math.abs((q[0] - pa[0]) * n[0] + (q[1] - pa[1]) * n[1])],
          [tA, oA] = pr(l.a),
          [tB, oB] = pr(l.b);
        if (Math.min(tA, tB) < -0.25 || Math.max(tA, tB) > 1.25) continue;
        let off = Math.max(oA, oB);
        (!best || off < best.off) && (best = { line: i, edge: [I, J], c, off, relOff: off / size, pa, pb, hidden: visV.size ? !visV.has(I) || !visV.has(J) : !1 });
      }
      if (!best) continue;
      best.off <= tol ? out.partial.push(best) : inside([(l.a[0] + l.b[0]) / 2, (l.a[1] + l.b[1]) / 2]) && cand.push(best);
    }
    // ребро не на месте — только угол: две и больше таких линии разных направлений сходятся концами
    // (одиночная линия вдоль ребра внутри коробки бывает вспомогательной: середина грани, деление)
    let near = (p, q) => Math.hypot(p[0] - q[0], p[1] - q[1]) <= 2.5 * tol;
    out.misplaced = cand.filter((x) =>
      cand.some((y) => y !== x && y.c !== x.c && [L[x.line].a, L[x.line].b].some((p) => [L[y.line].a, L[y.line].b].some((q) => near(p, q)))),
    );
    // нарисованный невидимый угол: «лишние» линии внутри коробки сходятся концами в одну точку;
    // сравниваем её с невидимым углом подогнанной коробки (рёбра от сдвинутого угла идут и под другим углом)
    let hid = [...Array(8).keys()].filter((I) => visV.size && !visV.has(I));
    if (hid.length === 1) {
      let H = P[hid[0]],
        done = new Set([...out.partial, ...out.misplaced].map((x) => x.line)),
        rest = loose.filter((i) => !done.has(i) && L[i].len >= 0.08 * size && inside([(L[i].a[0] + L[i].b[0]) / 2, (L[i].a[1] + L[i].b[1]) / 2]));
      for (let x of rest)
        for (let y of rest) {
          if (y <= x) continue;
          let pr = null;
          for (let p of [L[x].a, L[x].b]) for (let q of [L[y].a, L[y].b]) near(p, q) && (!pr || Math.hypot(p[0] - q[0], p[1] - q[1]) < pr.d) && (pr = { d: Math.hypot(p[0] - q[0], p[1] - q[1]), Q: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2] });
          if (!pr) continue;
          let dx = L[x].b[0] - L[x].a[0],
            dy = L[x].b[1] - L[x].a[1],
            ex = L[y].b[0] - L[y].a[0],
            ey = L[y].b[1] - L[y].a[1],
            ang = (Math.acos(Math.min(1, Math.abs(dx * ex + dy * ey) / (Math.hypot(dx, dy) * Math.hypot(ex, ey)))) * 180) / Math.PI;
          // угол, а не продолжение одной линии
          if (ang < 25) continue;
          let off = Math.hypot(pr.Q[0] - H[0], pr.Q[1] - H[1]);
          if (off <= 1.5 * tol) continue;
          for (let i of [x, y])
            out.misplaced.some((m) => m.line === i) ||
              out.misplaced.push({ line: i, corner: pr.Q, should: H, off, relOff: off / size, hidden: !0, pa: H, pb: pr.Q });
        }
    }
    return out;
  }
  function convexHull(P) {
    let pts = P.map((p) => p.slice()).sort((a, b) => a[0] - b[0] || a[1] - b[1]),
      cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]),
      lo = [],
      up = [];
    for (let p of pts) {
      for (; lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0; ) lo.pop();
      lo.push(p);
    }
    for (let p of pts.slice().reverse()) {
      for (; up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0; ) up.pop();
      up.push(p);
    }
    return lo.slice(0, -1).concat(up.slice(0, -1));
  }
  function pointInPoly(q, poly) {
    let inn = !1;
    for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      let [xi, yi] = poly[i],
        [xj, yj] = poly[j];
      yi > q[1] != yj > q[1] && q[0] < ((xj - xi) * (q[1] - yi)) / (yj - yi) + xi && (inn = !inn);
    }
    return inn;
  }
  function fitBadness(v) {
    let r = v.boxes.map((x) => (x.diag && x.diag.implied ? x.diag.implied.rel : 0.2));
    return r.length ? r.reduce((g, s) => g + s, 0) / r.length : 0.2;
  }
  function needsRetry(v) {
    return unexplainedFrac(v) > 0.04 || fitBadness(v) > 0.03;
  }
  // Меньше — лучше: неразобранные линии плюс несогласованность с настоящей коробкой.
  function parseQuality(v) {
    return unexplainedFrac(v) + Math.min(0.25, fitBadness(v));
  }
  // Доля длины линий, которые не удалось сделать рёбрами коробки.
  function unexplainedFrac(v) {
    // отброшенные при повторном разборе обрывки считаются неразобранными: выбросить линию «просто так» не выгодно
    let dr = v.dropped || 0,
      tot = v.lines.reduce((g, s) => g + s.len, 0) + dr || 1;
    return (v.loose.reduce((g, s) => g + v.lines[s].len, 0) + dr) / tot;
  }
  // Отрезок, ориентированный от первой точки к последней (как в разбиении штриха).
  function mkSeg(pts, base) {
    let l = kt(pts);
    let g = pts[0];
    (g[0] - l.c[0]) * l.d[0] + (g[1] - l.c[1]) * l.d[1] > 0 &&
      (l = { ...l, d: [-l.d[0], -l.d[1]], a: l.b, b: l.a, t0: -l.t1, t1: -l.t0 });
    return { ...base, line: l, len: l.len, pts };
  }
  // Две линии нельзя сливать, если между ними проведён разрез (части одного разреза по разные стороны).
  function cutConflict(segs, A, Bm) {
    for (let i of A)
      for (let c of segs[i].cut || [])
        for (let j of Bm) for (let d of segs[j].cut || []) if (c.id === d.id && c.side !== d.side) return !0;
    return !1;
  }
  // Две линии склеены повторным разбором: у их отрезков одна метка склейки с разных сторон.
  function glued(segs, A, Bm) {
    for (let i of A)
      for (let g of segs[i].glue || [])
        for (let j of Bm) for (let q of segs[j].glue || []) if (g.id === q.id && g.side !== q.side) return !0;
    return !1;
  }
  var cutSeq = 0;
  // Разрезает отрезок по индексу точки; обе части помнят разрез и не сольются обратно.
  function splitSeg(s, k, id) {
    let P = s.pts,
      A = P.slice(0, k + 1),
      Bq = P.slice(k),
      la = wt(A),
      lb = wt(Bq),
      X = ot(la.c, la.d, lb.c, lb.d),
      corner = X && F(la.d, lb.d) > 12 ? [X[0], X[1]] : P[k],
      { linkNext: ln, linkPrev: lp, cornerEnd: ce0, cornerStart: cs0, ...rest } = s,
      cut = s.cut || [],
      s1 = mkSeg(A, { ...rest, cut: [...cut, { id, side: 0 }], linkNext: !0, cornerEnd: corner }),
      s2 = mkSeg(Bq, { ...rest, cut: [...cut, { id, side: 1 }], linkPrev: !0, cornerStart: corner });
    return lp && (s1.linkPrev = !0), cs0 && (s1.cornerStart = cs0), ln && (s2.linkNext = !0), ce0 && (s2.cornerEnd = ce0), [s1, s2];
  }
  // Разрез линии L в точке с параметром t0 (вдоль L): режем отрезки, которые через неё проходят,
  // остальным отрезкам линии помечаем сторону.
  function cutLineAt(m, L, t0) {
    let id = ++cutSeq,
      repl = new Map(),
      any = !1;
    for (let i of L.members) {
      let s = m[i],
        ts = s.pts.map((p) => ct(L, p)),
        lo = Math.min(...ts),
        hi = Math.max(...ts),
        mg = Math.max(4, 0.08 * (hi - lo));
      if (t0 > lo + mg && t0 < hi - mg && s.pts.length >= 6) {
        let k = 1,
          bd = 1 / 0;
        ts.forEach((tv, j) => {
          let dd = Math.abs(tv - t0);
          j > 1 && j < ts.length - 2 && dd < bd && ((bd = dd), (k = j));
        });
        // сторона куска — по положению вдоль L, а не по порядку точек в штрихе
        let parts = splitSeg(s, k, id).map((q) => {
          let mt = q.pts.reduce((g, p) => g + ct(L, p), 0) / q.pts.length;
          return { ...q, cut: [...(s.cut || []), { id, side: mt < t0 ? 0 : 1 }] };
        });
        repl.set(i, parts), (any = !0);
      } else {
        let side = (lo + hi) / 2 < t0 ? 0 : 1;
        repl.set(i, [{ ...s, cut: [...(s.cut || []), { id, side }] }]);
      }
    }
    // разрез имеет смысл, если что-то разрезано или линия собрана из кусков с обеих сторон
    let sides = new Set([...repl.values()].flat().flatMap((s) => (s.cut || []).filter((c) => c.id === id).map((c) => c.side)));
    if (!any && sides.size < 2) return null;
    let out = [];
    m.forEach((s, i) => (repl.has(i) ? out.push(...repl.get(i)) : out.push(s)));
    return out;
  }
  // «Расклеить» линию по штрихам: группы штрихов, идущие друг за другом (а не поверх друг друга),
  // больше не сливаются. Штрихи не режутся — важно, когда два ребра перекрываются на участке.
  function unmergeLine(m, L, t0) {
    if (L.members.length < 2) return null;
    let id = ++cutSeq,
      span = (i) => {
        let ts = m[i].pts.map((p) => ct(L, p));
        return [Math.min(...ts), Math.max(...ts)];
      },
      mem = L.members.map((i) => ({ i, sp: span(i) })),
      sides = mem.map(({ sp }) => ((sp[0] + sp[1]) / 2 < t0 ? 0 : 1));
    if (new Set(sides).size < 2) return null;
    // сторона 0 и сторона 1 не должны лежать друг на друге почти целиком (это обводка)
    let lo = mem.filter((q, k) => !sides[k]),
      hi = mem.filter((q, k) => sides[k]),
      a = [Math.min(...lo.map((q) => q.sp[0])), Math.max(...lo.map((q) => q.sp[1]))],
      b = [Math.min(...hi.map((q) => q.sp[0])), Math.max(...hi.map((q) => q.sp[1]))],
      ov = Math.min(a[1], b[1]) - Math.max(a[0], b[0]);
    if (ov > 0.5 * Math.min(a[1] - a[0], b[1] - b[0])) return null;
    let side = new Map(mem.map((q, k) => [q.i, sides[k]]));
    return m.map((s, i) => (side.has(i) ? { ...s, cut: [...(s.cut || []), { id, side: side.get(i) }] } : s));
  }
  // Кандидаты на разрез: Т-стыки (конец одной линии упирается в середину другой) и пологие изломы.
  function cutCandidates(m, lines) {
    let all = m.flatMap((s) => s.pts),
      diag = N(all).diag || 1,
      tol = Math.max(8, 0.02 * diag),
      out = [],
      outJ = [],
      seen = [];
    lines.forEach((L, li) => {
      if (L.len < 0.08 * diag) return;
      lines.forEach((M2, mi) => {
        if (mi === li || F(L.d, M2.d) < 15) return;
        for (let E of [M2.a, M2.b]) {
          if (Et(L, E) > tol) continue;
          let t0 = ct(L, E),
            fr = (t0 - L.t0) / (L.len || 1);
          if (fr < 0.12 || fr > 0.88 || seen.some((q) => q.li === li && Math.abs(q.t - t0) < tol)) continue;
          seen.push({ li, t: t0 });
          let m2 = cutLineAt(m, L, t0),
            m3 = unmergeLine(m, L, t0);
          m2 && out.push({ m: m2, score: 1e4 + L.len * Math.min(fr, 1 - fr) });
          m3 && out.push({ m: m3, score: 1e4 + L.len * Math.min(fr, 1 - fr) + 1 });
        }
      });
    });
    // Пунктир, продолженный коротким сплошным куском (дорисовано карандашом или распознано на картинке
    // как сплошная линия): обычно куски разного вида не сливаются, а если у стыка начинается ещё одна линия,
    // стык принимается за угол. Тогда угол коробки встаёт на конец пунктира, и всё у дальнего торца
    // разваливается. Склеиваем такие пары: кусок лежит на продолжении линии и заметно короче неё.
    lines.forEach((L) => {
      lines.forEach((S) => {
        if (S === L || L.hidden === S.hidden || S.len > 0.5 * L.len || S.len < 0.02 * diag || F(L.d, S.d) > 10) return;
        let ends = [S.a, S.b],
          k = ends.findIndex((p) => Math.min(Math.hypot(p[0] - L.a[0], p[1] - L.a[1]), Math.hypot(p[0] - L.b[0], p[1] - L.b[1])) <= tol);
        if (k < 0) return;
        let far = ends[1 - k],
          tf = ct(L, far),
          ext = tf > L.t1 ? tf - L.t1 : L.t0 - tf;
        if (ext < 0.6 * S.len || Et(L, far) > tol + 0.18 * S.len) return;
        let id = ++cutSeq,
          side = new Map([...L.members.map((i) => [i, 0]), ...S.members.map((i) => [i, 1])]);
        outJ.push({ m: m.map((s, i) => (side.has(i) ? { ...s, glue: [...(s.glue || []), { id, side: side.get(i) }] } : s)), score: 2e4 + S.len });
      });
    });
    out.push(...outJ);
    // короткий обрывок (крючок, хвост штриха), который мешает собрать углы
    let lens = lines.map((L) => L.len).sort((a, b) => a - b),
      med = lens[lens.length >> 1] || 1;
    lines.forEach((L) => {
      if (L.len > 0.22 * med) return;
      let gone = new Set(L.members);
      out.push({ m: m.filter((_, i) => !gone.has(i)), drop: L.len, score: 5e3 + (0.22 * med - L.len) });
    });
    m.forEach((s, i) => {
      let P = s.pts;
      if (!P || P.length < 12 || s.len < 0.06 * diag) return;
      let sse = (Q) => {
          let l = wt(Q);
          return l.rms * l.rms * Q.length;
        },
        whole = sse(P),
        best = null;
      for (let k = 4; k <= P.length - 5; k++) {
        let c = sse(P.slice(0, k + 1)) + sse(P.slice(k));
        (!best || c < best.c) && (best = { k, c });
      }
      if (!best) return;
      let la = wt(P.slice(0, best.k + 1)),
        lb = wt(P.slice(best.k)),
        ang = F(la.d, lb.d);
      if (ang < 4 || Math.min(la.len, lb.len) < 0.12 * (la.len + lb.len) || best.c > 0.35 * whole) return;
      out.push({ m: m.slice(0, i).concat(splitSeg(s, best.k, ++cutSeq), m.slice(i + 1)), score: ang * Math.min(la.len, lb.len) });
    });
    return out.sort((a, b) => b.score - a.score);
  }
  function analyzeSegs(m, b, e) {
    let r = e.target || "cube",
      a = e.page || { w: 1600, h: 1e3 },
      o = e.center || [a.w / 2, a.h / 2];
    let h = Tt(m),
      v = { segs: m, lines: h, curves: b, boxes: [], loose: [], ms: 0, target: r };
    if (h.length < 3) return (v.error = "few-lines"), v;
    let E = N(h.flatMap((i) => [i.a, i.b])).diag,
      k = null;
    for (let i of e.deep ? [1, 0.6, 1.6, 0.8, 1.25, 2.2] : [1, 0.6, 1.6]) {
      let u = Dt(h, m, i),
        y = Xt(u).filter((g) => g.length >= 3),
        S = [];
      for (let g of y) {
        let s = Ut(g, u, h).slice(0, 4),
          p = null;
        for (let w of s) {
          Jt(w, u, h);
          let A = be(w, u, h);
          if (!A) continue;
          let R = N(A.obsV.map((x) => x.p).concat(A.lineIds.flatMap((x) => [h[x].a, h[x].b]))).diag || E,
            c = H(A.obs, {
              box: !0,
              camera: "free",
              c0: o,
              page: Math.hypot(a.w, a.h),
              size: R,
              vps: A.vps.map((x) => x && x.v),
            });
          if (!c) continue;
          let f =
            c.cost / Math.max(1, A.obs.V.length + A.obs.L.length) +
            (A.nExplained < 7 ? (7 - A.nExplained) * 2 : 0);
          (!p || f < p.q) && (p = { q: f, B: A, F: c, rd: w, bs: R });
        }
        p && S.push(p);
      }
      let $ = new Set(S.flatMap((g) => g.B.lineIds)),
        l =
          h.filter((g, s) => !$.has(s)).reduce((g, s) => g + s.len, 0) /
          (h.reduce((g, s) => g + s.len, 0) || 1),
        M = S.reduce((g, s) => g + s.q, 0) + 40 * l - 5 * S.length;
      (!k || M < k.q) && (k = { q: M, boxes: S, G: u, scale: i });
    }
    v.graph = k.G;
    let d = new Set();
    for (let i of k.boxes) {
      let { B: u, F: y, bs: S } = i;
      u.lineIds.forEach((p) => d.add(p));
      let $ = { c0: o, page: Math.hypot(a.w, a.h), size: S, vps: u.vps.map((p) => p && p.v) },
        l = H(u.obs, { ...$, box: !0, camera: "free", uncertainty: !0 }) || y,
        M = Zt(u, $, !1, !1, l),
        g = Zt(u, $, !0, !0, l),
        s = { ...u, size: S, fits: { free: l, cube: M, box: g } };
      v.boxes.push(s);
    }
    v.loose = h.map((i, u) => u).filter((i) => !d.has(i));
    // «лишние» линии против рёбер подогнанной коробки: недорисованное ребро — часть коробки,
    // ребро того же направления в стороне (обычно невидимый угол не там) — ошибка
    // список v.loose не меняется: по нему решается, нужен ли повторный разбор
    let gone = new Set();
    if (v.boxes[0]) {
      let mt = matchLoose(v.boxes[0], h, v.loose, r);
      gone = new Set([...mt.partial, ...mt.misplaced].map((x) => x.line));
      v.boxes[0].partialEdges = mt.partial;
      v.boxes[0].misplaced = mt.misplaced;
    }
    let looseLeft = v.loose.filter((i) => !gone.has(i)),
      tot = h.reduce((g, s) => g + s.len, 0) + (v.dropped || 0) || 1,
      goneLen = [...gone].reduce((g, i) => g + h[i].len, 0);
    return (
      v.boxes.forEach((i, u) => {
        i.diag = Kt(i, h, {
          target: r,
          c0: o,
          page: a,
          looseCount: u === 0 ? looseLeft.length : 0,
          looseFrac: u === 0 ? Math.max(0, unexplainedFrac(v) - goneLen / tot) : 0,
          misplaced: u === 0 ? i.misplaced : [],
        });
      }),
      v.boxes.length || ((v.error = "no-box"), (v.fallback = ye(h, o))),
      v.boxes.length > 1 && (v.scene = Wt(v.boxes, h, { target: r, c0: o, page: a })),
      v
    );
  }
  var zt = () => (typeof performance < "u" ? performance.now() : Date.now());
  function Zt(t, e, n, r, seed) {
    let a = { ...e, box: n, camera: "plausible", loss: "cauchy" },
      // свободная подгонка — дополнительная стартовая точка: без неё оптимизация иногда
      // застревает в худшем локальном минимуме (особенно на маленьких рисунках)
      o = H(t.obs, seed && seed.p ? { ...a, starts: [{ R0: seed.R0, p: seed.p.slice(0, n ? 11 : 9) }] } : a);
    if (!o || o.rms / e.size < 0.018 || t.obs.V.length < 6)
      return (
        r &&
          o &&
          (o =
            H(t.obs, {
              ...a,
              starts: [{ R0: o.R0, p: o.p }],
              startsOnly: !0,
              maxTop: 1,
              iters: 30,
              uncertainty: !0,
            }) || o),
        o
      );
    for (let m of t.obs.V) {
      let b = {
          ...t.obs,
          V: t.obs.V.map((E) => (E === m ? { ...E, w: 0 } : E)),
          L: t.obs.L.map((E) => (E.la === m.l || E.lb === m.l ? { ...E, w: 0.1 } : E)),
        },
        h = H(b, { ...a, loss: "huber", maxTop: 2, iters: 60 });
      if (!h) continue;
      let v = H(t.obs, { ...a, starts: [{ R0: h.R0, p: h.p }], startsOnly: !0, maxTop: 1, iters: 60 });
      v && v.cost < o.cost && (o = v);
    }
    return (
      r &&
        o &&
        (o =
          H(t.obs, {
            ...a,
            starts: [{ R0: o.R0, p: o.p }],
            startsOnly: !0,
            maxTop: 1,
            iters: 30,
            uncertainty: !0,
          }) || o),
      o
    );
  }
  function be(t, e, n) {
    let r = [],
      a = new Array(8).fill(-1);
    for (let [l, M] of t.lab) M >= 0 && (r.push({ l: M, p: e.V[l].p, v: l }), (a[M] = l));
    if (r.length < 4) return null;
    let o = [],
      m = new Map(),
      b = [],
      h = new Map();
    for (let [l, M] of t.fam) {
      let g = e.E[l],
        s,
        p;
      if (g.ok && t.lab.get(g.u) >= 0 && t.lab.get(g.v) >= 0) (s = t.lab.get(g.u)), (p = t.lab.get(g.v));
      else {
        let A = (t.dangling || []).find((R) => R.line === l);
        if (!A) continue;
        (s = A.from), (p = A.to);
      }
      if (at(s, p) !== M) continue;
      let w = n[l];
      o.push({ la: s, lb: p, a: w.a, b: w.b, len: w.len, line: l }), m.set(l, M), b.push(l), h.set(l, [s, p]);
    }
    let v = new Map();
    for (let [l, [M, g]] of h) {
      let s = Math.min(M, g) + "-" + Math.max(M, g),
        p = !!n[l].hidden,
        w = v.get(s);
      v.set(s, { hidden: w ? w.hidden && p : p, lines: [...(w ? w.lines : []), l] });
    }
    let E = [...v.values()].filter((l) => !l.hidden).length,
      k = [],
      d = [];
    K.forEach((l, M) => {
      let g = [0, 1, 2, 3].map((s) => {
        let p = l.v[s],
          w = l.v[(s + 1) % 4];
        return v.get(Math.min(p, w) + "-" + Math.max(p, w));
      });
      g.some((s) => s && s.hidden) ? d.push(M) : E <= 10 && g.every((s) => s && !s.hidden) && k.push(M);
    });
    let i = [[], [], []];
    for (let [l, M] of m) i[M].push(n[l]);
    let u = b.flatMap((l) => [n[l].a, n[l].b]),
      y = N(u),
      S = { o: y.c, s: y.diag || 1 },
      $ = i.map((l) => (l.length >= 2 ? At(l, S) : null));
    return {
      obs: { V: r, L: o, vis: k, hid: d },
      obsV: r,
      obsL: o,
      fam: m,
      lineIds: b,
      edgeOf: h,
      drawn: v,
      vps: $,
      famLines: i,
      norm: S,
      vOfLabel: a,
      nExplained: b.length,
      solid: E,
      transparent: E >= 11,
      reading: t,
    };
  }
  function ye(t, e) {
    if (t.length < 3) return null;
    let n = t.map((h) => {
        let v = Math.atan2(h.d[1], h.d[0]);
        return [Math.cos(2 * v), Math.sin(2 * v)];
      }),
      r = [n[0]];
    for (; r.length < Math.min(3, t.length); ) {
      let h = 0,
        v = -1;
      n.forEach((E, k) => {
        let d = Math.min(...r.map((i) => Math.hypot(E[0] - i[0], E[1] - i[1])));
        d > v && ((v = d), (h = k));
      }),
        r.push(n[h]);
    }
    let a = new Array(t.length).fill(0);
    for (let h = 0; h < 25; h++)
      n.forEach((v, E) => {
        let k = 0,
          d = 1e9;
        r.forEach((i, u) => {
          let y = Math.hypot(v[0] - i[0], v[1] - i[1]);
          y < d && ((d = y), (k = u));
        }),
          (a[E] = k);
      }),
        r.forEach((v, E) => {
          let k = 0,
            d = 0;
          n.forEach((u, y) => {
            a[y] === E && ((k += u[0]), (d += u[1]));
          });
          let i = Math.hypot(k, d);
          i && (r[E] = [k / i, d / i]);
        });
    let o = N(t.flatMap((h) => [h.a, h.b])),
      m = { o: o.c, s: o.diag || 1 },
      b = [0, 1, 2].map((h) => {
        let v = t.map((E, k) => k).filter((E) => a[E] === h);
        return {
          ids: v,
          vp:
            v.length >= 2
              ? At(
                  v.map((E) => t[E]),
                  m,
                )
              : null,
        };
      });
    return { fam: a, fams: b };
  }
  var ee = [],
    ve = [
      [0, 1, 2],
      [0, 2, 1],
      [1, 0, 2],
      [1, 2, 0],
      [2, 0, 1],
      [2, 1, 0],
    ];
  for (let t of ve)
    for (let e = 0; e < 8; e++)
      ee.push((n) => {
        let r = 0;
        for (let a = 0; a < 3; a++) n & (1 << a) && (r |= 1 << t[a]);
        return r ^ e;
      });
  function we(t, e) {
    let n = null;
    for (let m of ee) {
      let b = 0;
      for (let h of t.obsV) {
        let v = e.P[m(h.l)];
        b += (v[0] - h.p[0]) ** 2 + (v[1] - h.p[1]) ** 2;
      }
      (!n || b < n.c) && (n = { c: b, s: m });
    }
    let r = t.obsV.map((m) => {
        let b = e.P[n.s(m.l)];
        return {
          l: m.l,
          p: m.p,
          q: b,
          d: Math.hypot(b[0] - m.p[0], b[1] - m.p[1]),
          given: e.given.includes(n.s(m.l)),
        };
      }),
      a = r.filter((m) => !m.given),
      // пока новых углов нет, сравнивать не с чем (раньше тут выходило «0 пикс.» и 100 баллов)
      o = a.length ? Math.sqrt(a.reduce((m, b) => m + b.d * b.d, 0) / a.length) : null;
    return { corners: r, rms: o, nNew: a.length, map: [...Array(8)].map((m, b) => n.s(b)) };
  }
  function ke(t, e) {
    let n = {
      ms: t.ms,
      error: t.error,
      curves: t.curves,
      loose: t.loose,
      target: t.target,
      lines: t.lines.map((r) => ({ a: r.a, b: r.b, c: r.c, d: r.d, len: r.len, hidden: !!r.hidden })),
      boxes: t.boxes.map((r) => ({
        lineIds: r.lineIds,
        fam: [...r.fam],
        edgeOf: [...r.edgeOf],
        obsV: r.obsV.map((a) => ({ l: a.l, p: a.p })),
        vis: r.obs.vis,
        transparent: r.transparent,
        size: r.size,
        vps: r.vps.map((a) =>
          a
            ? {
                pt: a.pt,
                v: a.v,
                dirInf: a.dirInf,
                rms: a.rms,
                maxAbs: a.maxAbs,
                spread: a.spread,
                res: a.res,
              }
            : null,
        ),
        fits: Object.fromEntries(
          Object.entries(r.fits).map(([a, o]) => [
            a,
            o
              ? {
                  P: o.P,
                  X: o.X,
                  R: o.R,
                  f: o.f,
                  c: o.c,
                  D: o.D,
                  vis: o.vis,
                  vps: o.vps,
                  cone: o.cone,
                  rms: o.rms,
                  vRes: o.vRes,
                }
              : null,
          ]),
        ),
        diag: r.diag,
      })),
      scene: t.scene
        ? {
            f: t.scene.f,
            c: t.scene.c,
            horizon: t.scene.horizon,
            issues: t.scene.issues.map(({ fixedFit: r, ...a }) => a),
          }
        : null,
      fallback: t.fallback || null,
    };
    return e && n.boxes.length && (n.truth = we(t.boxes[0], e)), n;
  }
  function ne(t, e, n) {
    return ke(te(t, e), n);
  }
  // ---------- эллипсы (основания цилиндров) ----------
  // Подгонка эллипса по точкам: метод Халира–Флюссера (прямой МНК с условием эллипса), в нормированных координатах.
  function fitEllipse(P) {
    if (P.length < 6) return null;
    let mx = 0,
      my = 0;
    for (let p of P) (mx += p[0]), (my += p[1]);
    (mx /= P.length), (my /= P.length);
    let s = 0;
    for (let p of P) s += Math.hypot(p[0] - mx, p[1] - my);
    s = s / P.length || 1;
    let S1 = [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
      S2 = [[0, 0, 0], [0, 0, 0], [0, 0, 0]],
      S3 = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
    for (let p of P) {
      let x = (p[0] - mx) / s,
        y = (p[1] - my) / s,
        d1 = [x * x, x * y, y * y],
        d2 = [x, y, 1];
      for (let i = 0; i < 3; i++)
        for (let j = 0; j < 3; j++) (S1[i][j] += d1[i] * d1[j]), (S2[i][j] += d1[i] * d2[j]), (S3[i][j] += d2[i] * d2[j]);
    }
    let inv = inv3(S3);
    if (!inv) return null;
    // T = −S3⁻¹ S2ᵀ, M = S1 + S2 T, M' = C1⁻¹ M
    let S2t = [0, 1, 2].map((i) => [0, 1, 2].map((j) => S2[j][i])),
      Tm = mul3(inv, S2t).map((r) => r.map((x) => -x)),
      M = add3(S1, mul3(S2, Tm)),
      Mp = [M[2].map((x) => x / 2), M[1].map((x) => -x), M[0].map((x) => x / 2)],
      best = null;
    for (let lam of eig3real(Mp)) {
      let A = Mp.map((r, i) => r.map((x, j) => x - (i === j ? lam : 0))),
        cands = [U(A[0], A[1]), U(A[0], A[2]), U(A[1], A[2])],
        v = cands.sort((a, b) => Math.hypot(...b) - Math.hypot(...a))[0];
      if (Math.hypot(...v) < 1e-14) continue;
      let cond = 4 * v[0] * v[2] - v[1] * v[1];
      cond > 0 && (!best || cond > best.cond) && (best = { cond, v });
    }
    if (!best) return null;
    let a1 = best.v,
      a2 = [0, 1, 2].map((i) => Tm[i][0] * a1[0] + Tm[i][1] * a1[1] + Tm[i][2] * a1[2]);
    return conicToEllipse([...a1, ...a2], mx, my, s);
  }
  function inv3(m) {
    let [a, b, c] = m[0],
      [d, e, f] = m[1],
      [g, h, i] = m[2],
      A = e * i - f * h,
      B = -(d * i - f * g),
      Cc = d * h - e * g,
      det = a * A + b * B + c * Cc;
    if (Math.abs(det) < 1e-18) return null;
    return [
      [A / det, -(b * i - c * h) / det, (b * f - c * e) / det],
      [B / det, (a * i - c * g) / det, -(a * f - c * d) / det],
      [Cc / det, -(a * h - b * g) / det, (a * e - b * d) / det],
    ];
  }
  const mul3 = (A, B) => A.map((r) => [0, 1, 2].map((j) => r[0] * B[0][j] + r[1] * B[1][j] + r[2] * B[2][j])),
    add3 = (A, B) => A.map((r, i) => r.map((x, j) => x + B[i][j]));
  // вещественные собственные числа 3×3 (корни характеристического многочлена)
  function eig3real(M) {
    let tr = M[0][0] + M[1][1] + M[2][2],
      c1 = M[0][0] * M[1][1] - M[0][1] * M[1][0] + M[0][0] * M[2][2] - M[0][2] * M[2][0] + M[1][1] * M[2][2] - M[1][2] * M[2][1],
      det = M[0][0] * (M[1][1] * M[2][2] - M[1][2] * M[2][1]) - M[0][1] * (M[1][0] * M[2][2] - M[1][2] * M[2][0]) + M[0][2] * (M[1][0] * M[2][1] - M[1][1] * M[2][0]),
      // λ³ − tr λ² + c1 λ − det = 0 → подстановка λ = t + tr/3
      p = c1 - (tr * tr) / 3,
      q = (-2 * tr * tr * tr) / 27 + (tr * c1) / 3 - det,
      sh = tr / 3,
      D = (q * q) / 4 + (p * p * p) / 27;
    if (D > 1e-15 * (1 + Math.abs(q))) {
      let u = Math.cbrt(-q / 2 + Math.sqrt(D)),
        v = Math.cbrt(-q / 2 - Math.sqrt(D));
      return [u + v + sh];
    }
    let r = Math.sqrt(Math.max(0, -p / 3)),
      phi = Math.acos(Math.max(-1, Math.min(1, r > 1e-15 ? (-q / 2) / (r * r * r) : 0)));
    return [0, 1, 2].map((k) => 2 * r * Math.cos((phi - 2 * Math.PI * k) / 3) + sh);
  }
  // коника Ax²+Bxy+Cy²+Dx+Ey+F (в нормированных координатах) → центр, полуоси, угол большой оси
  function conicToEllipse(k, mx, my, s) {
    let [A, B, C, D, E, Fc] = k,
      den = B * B - 4 * A * C;
    if (den >= 0) return null;
    let x0 = (2 * C * D - B * E) / den,
      y0 = (2 * A * E - B * D) / den,
      F0 = A * x0 * x0 + B * x0 * y0 + C * y0 * y0 + D * x0 + E * y0 + Fc,
      th = 0.5 * Math.atan2(B, A - C),
      ct = Math.cos(th),
      st = Math.sin(th),
      Ap = A * ct * ct + B * ct * st + C * st * st,
      Cp = A * st * st - B * ct * st + C * ct * ct;
    if (!(-F0 / Ap > 0 && -F0 / Cp > 0)) return null;
    let ax = Math.sqrt(-F0 / Ap) * s,
      by = Math.sqrt(-F0 / Cp) * s,
      e = { c: [x0 * s + mx, y0 * s + my], a: ax, b: by, ang: th };
    // a — большая полуось, ang — её направление
    e.a < e.b && ((e = { c: e.c, a: by, b: ax, ang: th + Math.PI / 2 }));
    e.ang = ((e.ang % Math.PI) + Math.PI) % Math.PI;
    return e;
  }
  // расстояние точки до эллипса (по лучу из центра) и угол параметра
  function ellDist(e, p) {
    let dx = p[0] - e.c[0],
      dy = p[1] - e.c[1],
      c = Math.cos(e.ang),
      s = Math.sin(e.ang),
      u = dx * c + dy * s,
      v = -dx * s + dy * c,
      k = Math.hypot(u / e.a, v / e.b) || 1e-9;
    return { d: Math.abs(1 - 1 / k) * Math.hypot(u, v), t: Math.atan2(v / e.b, u / e.a) };
  }
  // Почти прямые куски полилинии (деление в точке наибольшего отклонения, как у Дугласа—Пекера).
  function straightRuns(P, minLen = 16) {
    let out = [],
      go = (i, j) => {
        let a = P[i],
          b = P[j],
          L = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (L < minLen || j - i < 3) return;
        let n = [(a[1] - b[1]) / L, (b[0] - a[0]) / L],
          worst = 0,
          k = -1;
        for (let m = i + 1; m < j; m++) {
          let d = Math.abs((P[m][0] - a[0]) * n[0] + (P[m][1] - a[1]) * n[1]);
          d > worst && ((worst = d), (k = m));
        }
        if (worst <= Math.max(2.2, 0.025 * L)) out.push(P.slice(i, j + 1));
        else go(i, k), go(k, j);
      };
    go(0, P.length - 1);
    return out;
  }
  // ---------- эллипсы по туши ----------
  // Маска туши → расстояние до ближайшей туши (в клетках), двухпроходное приближение 3-4.
  function inkDistance(ink) {
    let { W, H, data } = ink,
      D = new Float32Array(W * H),
      INF = 1e9;
    for (let i = 0; i < W * H; i++) D[i] = data[i] ? 0 : INF;
    for (let y = 0; y < H; y++)
      for (let x = 0; x < W; x++) {
        let i = y * W + x,
          v = D[i];
        if (!v) continue;
        x > 0 && (v = Math.min(v, D[i - 1] + 3));
        if (y > 0) {
          v = Math.min(v, D[i - W] + 3);
          x > 0 && (v = Math.min(v, D[i - W - 1] + 4));
          x < W - 1 && (v = Math.min(v, D[i - W + 1] + 4));
        }
        D[i] = v;
      }
    for (let y = H - 1; y >= 0; y--)
      for (let x = W - 1; x >= 0; x--) {
        let i = y * W + x,
          v = D[i];
        if (!v) continue;
        x < W - 1 && (v = Math.min(v, D[i + 1] + 3));
        if (y < H - 1) {
          v = Math.min(v, D[i + W] + 3);
          x < W - 1 && (v = Math.min(v, D[i + W + 1] + 4));
          x > 0 && (v = Math.min(v, D[i + W - 1] + 4));
        }
        D[i] = v;
      }
    for (let i = 0; i < W * H; i++) D[i] /= 3;
    // направление штрихов: структурный тензор сглаженной маски (окно 5×5). У нескольких петель наброска
    // кольца направление общее — оно сохраняется и там, где скелет превращается в кашу.
    let Bm = new Float32Array(W * H);
    for (let y = 1; y < H - 1; y++)
      for (let x = 1; x < W - 1; x++) {
        let i = y * W + x,
          sum = 0;
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) sum += data[i + dy * W + dx];
        Bm[i] = sum / 9;
      }
    let Jxx = new Float32Array(W * H),
      Jxy = new Float32Array(W * H),
      Jyy = new Float32Array(W * H);
    for (let y = 1; y < H - 1; y++)
      for (let x = 1; x < W - 1; x++) {
        let i = y * W + x,
          gx = Bm[i + 1] - Bm[i - 1],
          gy = Bm[i + W] - Bm[i - W];
        (Jxx[i] = gx * gx), (Jxy[i] = gx * gy), (Jyy[i] = gy * gy);
      }
    let box = (A) => {
      let T = new Float32Array(W * H),
        O = new Float32Array(W * H);
      for (let y = 0; y < H; y++) {
        let acc = 0;
        for (let x = -2; x < W; x++) {
          x + 2 < W && (acc += A[y * W + x + 2]), x - 3 >= 0 && (acc -= A[y * W + x - 3]);
          x >= 0 && (T[y * W + x] = acc);
        }
      }
      for (let x = 0; x < W; x++) {
        let acc = 0;
        for (let y = -2; y < H; y++) {
          y + 2 < H && (acc += T[(y + 2) * W + x]), y - 3 >= 0 && (acc -= T[(y - 3) * W + x]);
          y >= 0 && (O[y * W + x] = acc);
        }
      }
      return O;
    };
    return { ...ink, D, Jxx: box(Jxx), Jxy: box(Jxy), Jyy: box(Jyy) };
  }
  // Маска из штрихов (если картинки нет: рисунок мышью, стенд): линии толщиной ~2 на сетке с клеткой 1.
  function strokeInk(strokes) {
    let all = strokes.flatMap((s) => s.pts || []);
    if (!all.length) return null;
    let b = N(all),
      ox = Math.floor(b.x0) - 4,
      oy = Math.floor(b.y0) - 4,
      W = Math.ceil(b.w) + 9,
      H = Math.ceil(b.h) + 9;
    if (W * H > 6e6) return null;
    let data = new Uint8Array(W * H);
    for (let s of strokes) {
      let P = s.pts ? ae(s.pts, 0.7) : [];
      for (let p of P)
        for (let dy = -1; dy <= 1; dy++)
          for (let dx = -1; dx <= 1; dx++) {
            let x = Math.round(p[0] - ox) + dx,
              y = Math.round(p[1] - oy) + dy;
            x >= 0 && y >= 0 && x < W && y < H && (data[y * W + x] = 1);
          }
    }
    return { W, H, f: 1, ox: ox - 0.5, oy: oy - 0.5, data };
  }
  // Оценка эллипса по туши: какая доля контура покрыта штрихом, который идёт вдоль эллипса
  // (не поперёк), и не лежит на прямой длиной с полуось эллипса и больше.
  function ellScorer(ink, lines) {
    let { W, H, f, D } = ink,
      ox = ink.ox || 0,
      oy = ink.oy || 0,
      cellOf = (p) => {
        let x = Math.round((p[0] - ox) / f - 0.5),
          y = Math.round((p[1] - oy) / f - 0.5);
        return x < 0 || y < 0 || x >= W || y >= H ? -1 : y * W + x;
      },
      along = (i, tg) => {
        let a = ink.Jxx[i],
          b = ink.Jxy[i],
          cc = ink.Jyy[i],
          tr = a + cc;
        if (tr < 1e-6) return !1;
        // слабая согласованность — пересечение линий или клякса
        if (Math.sqrt((a - cc) * (a - cc) + 4 * b * b) / tr < 0.25) return !1;
        let th = 0.5 * Math.atan2(2 * b, a - cc);
        return Math.abs(Math.cos(th) * tg[0] + Math.sin(th) * tg[1]) < 0.5;
      },
      // карта: длина самой длинной прямой в пределах 2,5 от клетки (точка контура на прямой длиной
      // с полуось эллипса — довод за прямую, а не за эллипс)
      lineLen = new Float32Array(W * H);
    for (let l of lines) {
      if (l.len < 8) continue;
      let n = Math.ceil(l.len / (0.7 * f));
      for (let i = 0; i <= n; i++) {
        let px = l.a[0] + ((l.b[0] - l.a[0]) * i) / n,
          py = l.a[1] + ((l.b[1] - l.a[1]) * i) / n,
          cx = Math.round((px - ox) / f - 0.5),
          cy = Math.round((py - oy) / f - 0.5),
          r = Math.ceil(2.5 / f);
        for (let dy = -r; dy <= r; dy++)
          for (let dx = -r; dx <= r; dx++) {
            let x = cx + dx,
              y = cy + dy;
            x >= 0 && y >= 0 && x < W && y < H && dx * dx + dy * dy <= r * r && lineLen[y * W + x] < l.len && (lineLen[y * W + x] = l.len);
          }
      }
    }
    // кусок дуги эллипса бывает почти прямым, но не длиннее ~1,6 полуоси
    let onLine = (k, a) => lineLen[k] >= Math.max(8, 1.6 * a);
    return (e, n = 72) => {
      let tol = Math.max(2.2, 0.06 * e.b + 1),
        c = Math.cos(e.ang),
        s = Math.sin(e.ang),
        good = 0,
        runs = [];
      for (let i = 0; i < n; i++) {
        let t = (i / n) * 2 * Math.PI,
          u = e.a * Math.cos(t),
          v = e.b * Math.sin(t),
          p = [e.c[0] + u * c - v * s, e.c[1] + u * s + v * c],
          du = -e.a * Math.sin(t),
          dv = e.b * Math.cos(t),
          tg = bt([du * c - dv * s, du * s + dv * c]),
          k = cellOf(p),
          h = k >= 0 && D[k] * f <= tol && along(k, tg) && !onLine(k, e.a);
        h && good++, runs.push(h);
      }
      let gap = 0,
        cur = 0;
      for (let k = 0; k < 2 * n; k++) runs[k % n] ? (cur = 0) : (gap = Math.max(gap, ++cur));
      return { curve: good / n, gap: Math.min(gap, n) / n };
    };
  }
  // Цилиндры: две почти параллельные линии одной точки схода — его стороны. Эллипсы (торцы и соосные
  // кольца) ищем только на их средней линии, короткой осью на точку схода. Так набросок кольца из
  // нескольких петель находится, а в густой штриховке не появляются случайные эллипсы.
  function cylinderEllipses(lines, vps, ink, rawLines, diag) {
    if (!ink || !ink.Jxx) return [];
    let score = ellScorer(ink, rawLines),
      cand = lines.filter((l) => l.vp >= 0 && (l.state === "ok" || l.state === "err" || l.state === "warn") && l.len >= 12),
      dirTo = (P, p) => (P.pt ? bt([P.pt[0] - p[0], P.pt[1] - p[1]]) : P.dir),
      found = [],
      pairs = [];
    for (let x = 0; x < cand.length; x++)
      for (let y = x + 1; y < cand.length; y++) cand[x].vp === cand[y].vp && pairs.push([cand[x], cand[y]]);
    pairs.sort((p, q) => Math.min(q[0].len, q[1].len) - Math.min(p[0].len, p[1].len));
    let tried = 0;
    for (let [A, B] of pairs) {
      {
        let dA = bt([A.b[0] - A.a[0], A.b[1] - A.a[1]]),
          dB = bt([B.b[0] - B.a[0], B.b[1] - B.a[1]]);
        if (F(dA, dB) > 10) continue;
        let mA = [(A.a[0] + A.b[0]) / 2, (A.a[1] + A.b[1]) / 2],
          mB = [(B.a[0] + B.b[0]) / 2, (B.a[1] + B.b[1]) / 2],
          m = [(mA[0] + mB[0]) / 2, (mA[1] + mB[1]) / 2],
          u = dirTo(vps[A.vp], m),
          nrm = [-u[1], u[0]],
          d = Math.abs((mB[0] - mA[0]) * nrm[0] + (mB[1] - mA[1]) * nrm[1]);
        // стороны цилиндра: обе длиннее его ширины, ширина — не больше 8% рисунка
        if (d < 5 || d > 0.08 * diag || Math.min(A.len, B.len) < 1.2 * d) continue;
        if (++tried > 30) break;
        let ts = [A.a, A.b, B.a, B.b].map((p) => (p[0] - m[0]) * u[0] + (p[1] - m[1]) * u[1]),
          tA = [ts[0], ts[1]].sort((p, q) => p - q),
          tB = [ts[2], ts[3]].sort((p, q) => p - q),
          ov = Math.min(tA[1], tB[1]) - Math.max(tA[0], tB[0]);
        if (ov < 0.3 * Math.min(A.len, B.len)) continue;
        // средняя линия: смещение середины поперёк оси
        let mid = (((mA[0] + mB[0]) / 2 - m[0]) * nrm[0] + ((mA[1] + mB[1]) / 2 - m[1]) * nrm[1]),
          t0 = Math.min(...ts) - 1.2 * d,
          t1 = Math.max(...ts) + 1.2 * d,
          base = Math.atan2(u[1], u[0]) + Math.PI / 2,
          best = [];
        // грубый перебор: положение на оси, размер, сплюснутость, небольшой поворот
        for (let t = t0; t <= t1; t += Math.max(1.5, 0.2 * d))
          for (let ka of [0.45, 0.53, 0.62, 0.8, 1.05, 1.35, 1.75, 2.3, 3])
            for (let r = 0.25; r <= 0.86; r += 0.12) {
              let a = ka * d,
                e = { c: [m[0] + u[0] * t + nrm[0] * mid, m[1] + u[1] * t + nrm[1] * mid], a, b: r * a, ang: base };
              if (e.b < 2.5) continue;
              // сначала грубо по 24 точкам контура, полностью — только у перспективных
              if (score(e, 24).curve < 0.33) continue;
              let sc = score(e);
              sc.curve >= 0.42 && best.push({ e, ...sc });
            }
        best.sort((p, q) => q.curve - p.curve);
        for (let bc of best.slice(0, 6)) {
          // уточнение: мелкие шаги вокруг лучшего
          let e = bc.e,
            sc = bc;
          for (let it = 0; it < 3; it++)
            for (let [dc, da, dr, dg] of [
              [1, 0, 0, 0],
              [-1, 0, 0, 0],
              [0, 1, 0, 0],
              [0, -1, 0, 0],
              [0, 0, 1, 0],
              [0, 0, -1, 0],
              [0, 0, 0, 1],
              [0, 0, 0, -1],
            ]) {
              let e2 = {
                  c: [e.c[0] + u[0] * dc * 0.06 * d, e.c[1] + u[1] * dc * 0.06 * d],
                  a: e.a * (1 + 0.05 * da),
                  b: Math.min(e.a * (1 + 0.05 * da) * 0.95, e.b * (1 + 0.06 * dr)),
                  ang: e.ang + (dg * 4 * Math.PI) / 180,
                },
                s2 = score(e2);
              s2.curve > sc.curve && ((e = e2), (sc = { ...s2 }));
            }
          if (sc.curve < 0.6 || sc.gap > 0.35) continue;
          // торец (полуось ~ половина ширины): обе стороны цилиндра кончаются у его контура;
          // соосное кольцо пошире — нарисовано почти целиком
          if (e.a < 0.68 * d) {
            let touch = (L0) => Math.min(ellDist(e, L0.a).d, ellDist(e, L0.b).d) <= Math.max(3, 0.6 * e.b);
            if (!touch(A) || !touch(B) || sc.curve < 0.62) continue;
          } else if (sc.curve < 0.75) continue;
          // поворот: пробуем повернуть эллипс — если повёрнутый ложится на тушь заметно лучше, так и нарисовано
          for (let g = -36; g <= 36; g += 4) {
            if (!g) continue;
            for (let dr of [0.9, 1, 1.1]) {
              let e2 = { c: e.c, a: e.a, b: Math.min(0.95 * e.a, e.b * dr), ang: base + (g * Math.PI) / 180 },
                s2 = score(e2);
              s2.curve > sc.curve && ((e = e2), (sc = s2));
            }
          }
          // поворот относительно правильного (короткая ось на точку схода)
          let dev = ((((e.ang - base) * 180) / Math.PI) % 180 + 270) % 180 - 90;
          found.push({ c: e.c, a: e.a, b: e.b, ang: e.ang, base, vp: A.vp, sides: [A.id, B.id], curve: sc.curve, gap: sc.gap, dev, curve0: score({ ...e, ang: base }).curve });
        }
      }
    }
    // одинаковые находки (разные пары сторон, соседние шаги) — одна, лучшая
    found.sort((p, q) => q.curve - p.curve);
    let out = [];
    for (let e of found)
      out.some((o) => Math.hypot(o.c[0] - e.c[0], o.c[1] - e.c[1]) < 0.5 * o.a && Math.abs(o.a - e.a) < 0.35 * o.a) || out.push(e);
    return out;
  }
  // ---------- Проверка рисунка целиком ----------
  // Любые прямые: находим общие точки схода (перебор пар линий и уточнение), горизонт и третью точку,
  // отмечаем линии, которые почти идут в точку схода, но мимо, и точки схода не на горизонте.
  // Отдельно — коробки, которые узнаёт обычный разбор. Координаты — пиксели картинки.
  function eig3min(A) {
    // собственный вектор симметричной 3×3 при наименьшем собственном числе (метод Якоби)
    let a = A.map((r) => r.slice()),
      V = [
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
      ];
    for (let sweep = 0; sweep < 30; sweep++) {
      let off = Math.abs(a[0][1]) + Math.abs(a[0][2]) + Math.abs(a[1][2]);
      if (off < 1e-14) break;
      for (let [p, q] of [
        [0, 1],
        [0, 2],
        [1, 2],
      ]) {
        if (Math.abs(a[p][q]) < 1e-18) continue;
        let th = (a[q][q] - a[p][p]) / (2 * a[p][q]),
          t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)),
          c = 1 / Math.sqrt(t * t + 1),
          s = t * c;
        for (let k = 0; k < 3; k++) {
          let akp = a[k][p],
            akq = a[k][q];
          (a[k][p] = c * akp - s * akq), (a[k][q] = s * akp + c * akq);
        }
        for (let k = 0; k < 3; k++) {
          let apk = a[p][k],
            aqk = a[q][k];
          (a[p][k] = c * apk - s * aqk), (a[q][k] = s * apk + c * aqk);
        }
        for (let k = 0; k < 3; k++) {
          let vkp = V[k][p],
            vkq = V[k][q];
          (V[k][p] = c * vkp - s * vkq), (V[k][q] = s * vkp + c * vkq);
        }
      }
    }
    let i = [0, 1, 2].sort((x, y) => a[x][x] - a[y][y])[0];
    return [V[0][i], V[1][i], V[2][i]];
  }
  function analyzeWhole(strokes, opt = {}) {
    let t0 = zt(),
      m = [],
      cm = [],
      curveStrokes = [],
      // штрих, который целиком ложится на эллипс (основание цилиндра одним движением), — эллипс, а не
      // многоугольник из коротких прямых
      allD = N(strokes.flatMap((s) => (s.pts && s.pts.length ? [s.pts[0], s.pts[s.pts.length - 1]] : []))).diag || 1,
      strokeEll = [];
    strokes.forEach((s, u) => {
      if (!s.pts || s.pts.length < 2) return;
      if (opt.ellipses !== !1 && s.pts.length >= 10) {
        let P = ae(s.pts, 2),
          e = P.length >= 12 && fitEllipse(P);
        if (e && e.b / e.a >= 0.1 && e.a <= 0.25 * allD && e.b >= 3) {
          let ds = P.map((p) => ellDist(e, p)),
            rms = Math.sqrt(ds.reduce((g, q) => g + q.d * q.d, 0) / ds.length),
            cover = new Set(ds.map((q) => Math.floor(((q.t + Math.PI) / (2 * Math.PI)) * 36) % 36)).size * 10;
          if (cover >= 200 && rms <= Math.max(0.9, 0.03 * (e.a + e.b))) {
            strokeEll.push({ ...e, n: P.length, cover, pts: P });
            return;
          }
        }
      }
      let y = Ft(s.pts);
      if (y.curve) {
        // изогнутый штрих: его точки — кандидаты в эллипсы, длинные прямые куски — кандидаты в линии
        curveStrokes.push(s.pts);
        // небрежная прямая от руки после распознавания — волнистая линия: делим штрих на почти прямые куски
        // с допуском под руку (2,5% длины), а не по строгим правилам
        // только куски, которые занимают большую часть штриха (у эллипса это хорды — они не нужны)
        let sd = N(s.pts).diag;
        straightRuns(ae(s.pts, 2)).forEach((P) => {
          let S = mkSeg(P, { stroke: u, hidden: !!s.hidden, fromCurve: !0 });
          S.len >= 0.5 * sd && cm.push(S);
        });
        return;
      }
      y.segs.forEach((S) => m.push({ ...S, stroke: u, hidden: !!s.hidden }));
    });
    let bbA = N([...m, ...cm].length ? [...m, ...cm].flatMap((q) => [q.line.a, q.line.b]) : [[0, 0]]);
    for (let S of cm) S.len >= Math.max(18, 0.04 * bbA.diag) && m.push(S);
    // склейка кусков: допуск от размера одного предмета, а не всего рисунка (иначе сливаются соседние параллельные рёбра)
    let bb0 = N(m.length ? m.flatMap((q) => [q.line.a, q.line.b]) : [[0, 0]]),
      raw0 = m.length ? Tt(m, { tolPerp: Math.max(3, 0.004 * bb0.diag), minLen: opt.minLen === 0 ? undefined : opt.minLen ?? 8 }) : [],
      // эллипсы: по скелету картинки (если есть) или по точкам изогнутых штрихов; точки на длинных прямых не в счёт
      dA = bbA.diag || 1,
      longL = raw0.filter((l) => l.len >= Math.max(40, 0.1 * dA)),
      nearLine = (p) =>
        longL.some((l) => {
          let t = (p[0] - l.c[0]) * l.d[0] + (p[1] - l.c[1]) * l.d[1];
          return t >= l.t0 - 2 && t <= l.t1 + 2 && Math.abs((p[0] - l.c[0]) * l.d[1] - (p[1] - l.c[1]) * l.d[0]) < Math.max(2.5, 0.004 * dA, 1.5 * (l.rms || 0) + 1);
        }),
      // точки для эллипсов: скелет картинки (или точки штрихов) без точек на прямых длиной от 16 единиц.
      // Стороны цилиндра и рёбра коробочки уходят (иначе маленький цилиндр целиком «похож» на эллипс),
      // а дуги, которые распознавание порезало на короткие кусочки, остаются.
      ePts = (opt.skel || strokes.flatMap((st) => (st.pts && st.pts.length >= 2 ? ae(st.pts, 1.5) : [])))
        .filter((p) => !nearLine(p)),
      inkM = opt.ellipses === !1 ? null : inkDistance(opt.ink || strokeInk(strokes) || { W: 1, H: 1, f: 1, data: new Uint8Array(1) }),
      // эллипсы, отмеченные вручную (5+ точек по контуру): им доверяем, как эллипсу одним штрихом
      userEll = (opt.userEll || [])
        .map((P, k) => {
          let e = P && P.length >= 5 && fitEllipse(P);
          return e && e.a < 2 * dA ? { ...e, cover: 360, n: P.length, pts: P, user: k + 1 } : null;
        })
        .filter(Boolean),
      ells = opt.ellipses === !1 ? userEll : [...strokeEll, ...userEll],
      _dbg = opt.debug && ((opt.debug.ePts = ePts), (opt.debug.inkM = inkM), (opt.debug.raw0 = raw0)),
      onEll = (p, es = ells) => es.some((e) => ellDist(e, p).d <= Math.max(2.5, 0.08 * (e.a + e.b))),
      // линии, которые лежат на эллипсе, — его куски, а не рёбра (бок узкого эллипса почти прямой,
      // но длиннее 1,6 большой полуоси кусок дуги не бывает)
      raw = raw0.filter((l) => {
        let es = ells.filter((e) => l.len < 1.6 * e.a),
          k = 0;
        if (!es.length) return !0;
        for (let i = 0; i <= 8; i++) onEll([l.a[0] + ((l.b[0] - l.a[0]) * i) / 8, l.a[1] + ((l.b[1] - l.a[1]) * i) / 8], es) && k++;
        return k < 6;
      }),
      curves = curveStrokes.filter((P) => P.filter((p) => onEll(p)).length < 0.5 * P.length && P.length > 4).length,
      bb = N(raw.length ? raw.flatMap((l) => [l.a, l.b]) : [[0, 0]]),
      diag = bb.diag || 1,
      c0 = bb.c,
      sc = diag / 2,
      eIn = Math.max(2.5, 0.003 * diag),
      minLen = Math.max(12, 0.02 * diag),
      res = { lines: [], vps: [], horizon: null, issues: [], boxes: [], ellipses: [], curves, size: diag, center: c0, nRaw: raw.length };
    if (raw.length < 3) return (res.error = "few-lines"), (res.ms = zt() - t0), res;
    let L = raw.map((l, i) => {
      let p = [(l.a[0] - c0[0]) / sc, (l.a[1] - c0[1]) / sc],
        q = [(l.b[0] - c0[0]) / sc, (l.b[1] - c0[1]) / sc],
        h = [p[1] - q[1], q[0] - p[0], p[0] * q[1] - p[1] * q[0]],
        n = Math.hypot(h[0], h[1]) || 1,
        // допуск: конец линии может уйти на eIn от прямой на точку схода, плюс 1° на неточность руки
        sT = Math.min(Math.sin((9 * Math.PI) / 180), eIn / Math.max(l.len / 2, 1) + Math.sin((0.7 * Math.PI) / 180)),
        tau = (Math.asin(sT) * 180) / Math.PI;
      return {
        id: i,
        a: l.a,
        b: l.b,
        len: l.len,
        d: l.d,
        hidden: !!l.hidden,
        // прямой кусок изогнутого штриха (скоба, дуга, спуск) — не ребро
        curve: !!(l.members && l.members.length && l.members.every((j) => m[j] && m[j].fromCurve)),
        h: h.map((x) => x / n),
        mid: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2],
        hl: l.len / sc / 2,
        tau,
        sTau: sT,
        use: l.len >= minLen,
      };
    });
    // синус угла между линией и направлением от её середины на точку схода v (однородные координаты)
    // точка схода лежит за концом линии: точка на самой линии или у её конца — это угол, где линии встречаются
    let sinTo = (l, v) => {
        let q = Math.hypot(v[0] - v[2] * l.mid[0], v[1] - v[2] * l.mid[1]);
        if (q < 1.5 * Math.abs(v[2]) * l.hl) return 1;
        return Math.min(1, Math.abs(l.h[0] * v[0] + l.h[1] * v[1] + l.h[2] * v[2]) / Math.max(q, 1e-12));
      },
      // одна и та же прямая, нарисованная кусками, — не повод для точки схода
      collinear = (x, y) =>
        F(x.d, y.d) < 3 &&
        Math.abs(x.h[0] * y.mid[0] + x.h[1] * y.mid[1] + x.h[2]) * sc < 3 * eIn &&
        Math.abs(y.h[0] * x.mid[0] + y.h[1] * x.mid[1] + y.h[2]) * sc < 3 * eIn,
      distinct = (ids) => {
        let reps = [];
        for (let i of ids) reps.some((j) => collinear(L[i], L[j])) || reps.push(i);
        return reps.length;
      },
      inliersOf = (v, pool) => pool.filter((i) => sinTo(L[i], v) <= L[i].sTau),
      refine = (ids) => {
        let A = [
          [0, 0, 0],
          [0, 0, 0],
          [0, 0, 0],
        ];
        for (let i of ids) {
          let h = L[i].h,
            w = L[i].len;
          for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) A[r][c] += w * h[r] * h[c];
        }
        return eig3min(A);
      },
      used = L.filter((l) => l.use).map((l) => l.id),
      // предметы: линии, которые касаются друг друга концами или упираются в середину
      comp = L.map((l) => l.id),
      root = (i) => (comp[i] === i ? i : (comp[i] = root(comp[i]))),
      tolC = Math.max(6, 0.015 * diag),
      dSeg = (p, l) => {
        let v = [l.b[0] - l.a[0], l.b[1] - l.a[1]],
          t = Math.max(0, Math.min(1, ((p[0] - l.a[0]) * v[0] + (p[1] - l.a[1]) * v[1]) / (v[0] * v[0] + v[1] * v[1] || 1)));
        return Math.hypot(p[0] - l.a[0] - t * v[0], p[1] - l.a[1] - t * v[1]);
      };
    for (let x of used)
      for (let y of used)
        x < y && Math.min(dSeg(L[x].a, L[y]), dSeg(L[x].b, L[y]), dSeg(L[y].a, L[x]), dSeg(L[y].b, L[x])) < tolC && (comp[root(x)] = root(y));
    let compOf = L.map((l) => root(l.id)),
      compSize = (() => {
        let bbs = new Map();
        for (let i of used) {
          let c = root(i),
            b = bbs.get(c) || [1 / 0, 1 / 0, -1 / 0, -1 / 0];
          for (let p of [L[i].a, L[i].b]) (b[0] = Math.min(b[0], p[0])), (b[1] = Math.min(b[1], p[1])), (b[2] = Math.max(b[2], p[0])), (b[3] = Math.max(b[3], p[1]));
          bbs.set(c, b);
        }
        return new Map([...bbs].map(([c, b]) => [c, Math.hypot(b[2] - b[0], b[3] - b[1])]));
      })(),
      // группа из одних коротких для своего предмета линий (меньше 6 линий, ни одной длиннее 10% размера
      // предмета) — случайное схождение мелочи с разных концов большого предмета, а не точка схода.
      // Мерим по предмету, а не по всему рисунку: у маленькой коробки на широкой сцене рёбра короткие.
      weak = (ids) => ids.length < 6 && Math.max(...ids.map((i) => L[i].len / (compSize.get(compOf[i]) || diag))) < 0.1,
      // жадный поиск точек схода в наборе линий
      detect = (pool) => {
        let out = [];
        for (let round = 0; round < 10 && pool.length >= 3; round++) {
          let cand = pool.slice().sort((x, y) => L[y].len - L[x].len).slice(0, 60),
            best = null;
          for (let x = 0; x < cand.length; x++)
            for (let y = x + 1; y < cand.length; y++) {
              let A = L[cand[x]],
                B = L[cand[y]];
              if (collinear(A, B)) continue;
              let v = U(A.h, B.h),
                nv = Math.hypot(...v);
              if (nv < 1e-12) continue;
              v = v.map((z) => z / nv);
              let sc2 = 0,
                ins = [];
              for (let i of pool) {
                let s = sinTo(L[i], v) / L[i].sTau;
                s <= 1 && ((sc2 += L[i].len * (1 - s * s)), ins.push(i));
              }
              if (ins.length < 3 || (best && sc2 <= best.sc)) continue;
              best = { sc: sc2, v, ins };
            }
          if (!best) break;
          let v = best.v,
            ins = best.ins;
          for (let it = 0; it < 4; it++) {
            let v2 = refine(ins),
              ins2 = inliersOf(v2, pool);
            if (ins2.length < 3) break;
            (v = v2), (ins = ins2);
          }
          if (distinct(ins) < 3) {
            // три куска одной прямой — точку схода не определяют; убираем лучший кандидат из перебора
            pool = pool.filter((i) => i !== ins[0]);
            continue;
          }
          // несколько коротких линий с разных концов большого предмета случайно сходятся где угодно:
          // группа из одних коротких линий (ни одной длиннее 4 минимальных, вместе меньше четверти рисунка)
          // точкой схода не считается
          if (weak(ins)) {
            pool = pool.filter((i) => !ins.includes(i));
            continue;
          }
          out.push({ v, ids: ins }), (pool = pool.filter((i) => !ins.includes(i)));
        }
        return out;
      },
      vps = [];
    // точка схода «внизу или вверху»: направление на неё от середины рисунка ближе 30° к вертикали
    // вертикальная группа: сами линии почти вертикальны (точка схода «вглубь» над рисунком — не вертикаль)
    let isVertIds = (ids) => {
        let w = 0,
          c = 0;
        for (let i of ids) (w += L[i].len), (c += L[i].len * Math.abs(L[i].d[1]));
        return c / (w || 1) > Math.cos((20 * Math.PI) / 180);
      },
      comps = new Map();
    for (let i of used) comps.has(compOf[i]) ? comps.get(compOf[i]).push(i) : comps.set(compOf[i], [i]);
    for (let ids of comps.values()) ids.length >= 3 && vps.push(...detect(ids));
    // общие точки у разных предметов: объединяем, если все линии обоих сходятся в одну
    for (let merged = !0; merged; ) {
      merged = !1;
      let best = null;
      for (let x = 0; x < vps.length; x++)
        for (let y = x + 1; y < vps.length; y++) {
          let ids = [...vps[x].ids, ...vps[y].ids],
            v = refine(ids),
            rs = ids.map((i) => sinTo(L[i], v) / L[i].sTau),
            worst = Math.max(...rs),
            mean = rs.reduce((g, r) => g + r * r, 0) / rs.length;
          // вертикали разных предметов почти параллельны — их объединяем мягче
          (isVertIds(vps[x].ids) && isVertIds(vps[y].ids) ? worst <= 1.2 : worst <= 1 && mean <= 0.3) && (!best || worst < best.worst) && (best = { x, y, v, ids, worst });
        }
      best && ((vps[best.x] = { v: best.v, ids: best.ids }), vps.splice(best.y, 1), (merged = !0));
    }
    // линии без своей точки (одиночки, мелкие предметы) — к любой подходящей
    let has = new Set(vps.flatMap((P) => P.ids)),
      rest = used.filter((i) => !has.has(i));
    // по линиям без своего предмета — только весомые группы: короткие линии из разных концов рисунка
    // случайно сходятся где угодно
    vps.push(...detect(rest.filter((i) => L[i].len >= 1.5 * minLen)).filter((P) => P.ids.reduce((g, i) => g + L[i].len, 0) >= 0.2 * diag));
    vps.forEach((P) => (P.comps = new Set(P.ids.map((i) => compOf[i]))));
    // Точка схода для линии: сначала свои — в них сходятся ещё хотя бы две линии того же предмета.
    // Чужая точка подходит, только если ни одно направление своего предмета не близко (≤10°):
    // иначе кривое ребро коробки «пряталось» в случайно подходящей точке соседней коробки.
    let pick = (l, list) => {
      let own = { k: -1, r: 1 / 0, s: 1 },
        any = { k: -1, r: 1 / 0, s: 1 };
      list.forEach((P, k) => {
        let s = sinTo(l, P.v),
          r = s / l.sTau,
          mine = P.ids.filter((i) => i !== l.id && compOf[i] === compOf[l.id]).length >= 2;
        mine && r < own.r && (own = { k, r, s });
        r < any.r && (any = { k, r, s });
      });
      return own.k >= 0 && (own.r <= 1 || own.s <= Math.sin(Math.PI / 18) || any.r > 1) ? own : any;
    };
    // переразложение: каждая линия — к лучшей точке; точки уточняются; слабые точки распускаются
    for (let it = 0; it < 3 && vps.length; it++) {
      let use = L.filter((l) => l.use),
        groups = vps.map(() => []);
      for (let l of use) {
        let c = pick(l, vps);
        c.k >= 0 && c.r <= 1 && groups[c.k].push(l.id);
      }
      vps = vps
        .map((P, k) => ({ v: groups[k].length >= 3 ? refine(groups[k]) : P.v, ids: groups[k], comps: new Set(groups[k].map((i) => compOf[i])) }))
        .filter((P) => P.ids.length >= 3 && distinct(P.ids) >= 3 && !weak(P.ids));
    }
    // в пиксели: конечная точка или направление (бесконечно далёкая точка)
    let far = 60 * diag;
    res.vps = vps.map((P, k) => {
      let [x, y, w] = P.v,
        X = x * sc + c0[0] * w,
        Y = y * sc + c0[1] * w,
        fin = Math.abs(w) > 1e-12 && Math.hypot(X / w - c0[0], Y / w - c0[1]) < far,
        pt = fin ? [X / w, Y / w] : null,
        dir = fin ? null : bt([x, y]),
        len = P.ids.reduce((g, i) => g + L[i].len, 0);
      return { k, pt, dir, hv: P.v, n: P.ids.length, len, ids: P.ids.slice(), kind: "other" };
    });
    // отнесение всех линий к точкам схода: r — отклонение в долях допуска
    let lines = L.map((l) => {
      let c = pick(l, vps),
        best = c.k,
        bs = c.r,
        bang = (Math.asin(c.s) * 180) / Math.PI;
      // короткие линии в поиске точек не участвуют, но показываются: в цвет точки, если в неё идут
      if (!l.use) return { id: l.id, a: l.a, b: l.b, len: l.len, hidden: l.hidden, comp: compOf[l.id], vp: bs <= 1 ? best : -1, ang: bang, r: bs, tau: l.tau, state: "short" };
      return { id: l.id, a: l.a, b: l.b, len: l.len, hidden: l.hidden, comp: compOf[l.id], vp: best, ang: bang, r: bs, tau: l.tau, state: best >= 0 && bs <= 1 ? "ok" : "free" };
    });
    // направление «вниз» для горизонта: на третью точку схода, если вертикали сходятся
    let downOf = (P) => (P.pt ? bt([P.pt[0] - c0[0], P.pt[1] - c0[1]]) : bt(P.dir)),
      vert = null;
    res.vps.forEach((P) => isVertIds(P.ids) && (!vert || P.len > vert.len) && (vert = P));
    vert && (vert.kind = "vert");
    res.vps.forEach((P) => P !== vert && isVertIds(P.ids) && (P.kind = "vert2"));
    let nDown = vert ? downOf(vert) : [0, 1];
    nDown[1] < 0 && (nDown = [-nDown[0], -nDown[1]]);
    let u = [-nDown[1], nDown[0]],
      fams = res.vps.filter((P) => P !== vert && P.kind !== "vert2"),
      // лучшая точка схода семейства на горизонте высоты h (в долях sc от середины): {cost, max, v}
      onHorizon = (P, h) => {
        let ids = P.ids,
          W2 = ids.reduce((g, i) => g + L[i].len, 0),
          ev = (v) => {
            let c = 0,
              mx = 0;
            for (let i of ids) {
              let r = sinTo(L[i], v) / L[i].sTau;
              (c += L[i].len * r * r), r > mx && (mx = r);
            }
            return { cost: c / W2, max: mx, v };
          },
          pt = (th) => (Math.abs(th) >= Math.PI / 2 - 1e-9 ? [u[0], u[1], 0] : [nDown[0] * h + u[0] * Math.tan(th), nDown[1] * h + u[1] * Math.tan(th), 1]),
          best = ev([u[0], u[1], 0]),
          bi = -1;
        for (let k = 0; k <= 180; k++) {
          let th = ((k - 90) / 90) * (Math.PI / 2) * 0.999,
            e = ev(pt(th));
          e.cost < best.cost && ((best = e), (bi = k));
        }
        if (bi >= 0) {
          let lo = ((bi - 91) / 90) * (Math.PI / 2) * 0.999,
            hi = ((bi - 89) / 90) * (Math.PI / 2) * 0.999;
          for (let k = 0; k < 24; k++) {
            let m1 = lo + (hi - lo) / 3,
              m2 = hi - (hi - lo) / 3;
            ev(pt(m1)).cost < ev(pt(m2)).cost ? (hi = m2) : (lo = m1);
          }
          let e = ev(pt((lo + hi) / 2));
          e.cost < best.cost && (best = e);
        }
        return best;
      },
      fits = (e) => e.max <= 1.5 && e.cost <= 0.35;
    if (fams.length) {
      // высота горизонта: при которой на нём умещается больше всего линий (по длине)
      let hs = [];
      for (let k = -60; k <= 60; k++) hs.push(k * 0.1);
      fams.forEach((P) => P.pt && hs.push(((P.pt[0] - c0[0]) * nDown[0] + (P.pt[1] - c0[1]) * nDown[1]) / sc));
      let bestH = null;
      for (let h of hs) {
        let es = fams.map((P) => onHorizon(P, h)),
          good = es.reduce((g, e, i) => g + (fits(e) ? fams[i].len : 0), 0),
          cost = es.reduce((g, e, i) => g + Math.min(e.cost, 9) * fams[i].len, 0);
        (!bestH || good > bestH.good + 1e-6 || (Math.abs(good - bestH.good) < 1e-6 && cost < bestH.cost)) && (bestH = { h, es, good, cost });
      }
      // уточнение высоты рядом с лучшей
      for (let step of [0.03, 0.01, 0.003])
        for (let d of [-2, -1, 1, 2]) {
          let h = bestH.h + d * step,
            es = fams.map((P) => onHorizon(P, h)),
            good = es.reduce((g, e, i) => g + (fits(e) ? fams[i].len : 0), 0),
            cost = es.reduce((g, e, i) => g + Math.min(e.cost, 9) * fams[i].len, 0);
          (good > bestH.good + 1e-6 || (Math.abs(good - bestH.good) < 1e-6 && cost < bestH.cost)) && (bestH = { h, es, good, cost });
        }
      let h0 = bestH.h * sc;
      res.horizon = { n: nDown, h: h0, hn: bestH.h, p: [c0[0] + nDown[0] * h0, c0[1] + nDown[1] * h0], dir: u, defined: fams.some((P) => P.pt) };
      fams.forEach((P, i) => {
        let e = bestH.es[i],
          lev = P.pt ? (P.pt[0] - c0[0]) * nDown[0] + (P.pt[1] - c0[1]) * nDown[1] : null;
        P.kind = P.pt ? "hor" : Math.abs(P.dir[0] * nDown[0] + P.dir[1] * nDown[1]) < Math.sin((4 * Math.PI) / 180) ? "front" : "incl";
        P.onH = fits(e);
        P.off = lev === null ? 0 : lev - h0;
        if (fits(e)) return;
        P.kind = "off";
        P.offFar = e.max > 2.2; // далеко от горизонта (ошибка), а не чуть в стороне (заметка)
        // точка посреди рисунка — скорее наклонное направление (скос, рукоять, крыша),
        // чем неточно нарисованные горизонтальные линии: это заметка, а не ошибка
        // (внутри рамки своего же предмета: у горизонтальных рёбер, уходящих вглубь, так не бывает)
        // (рамка предмета — всех линий тех предметов, к которым относятся линии группы)
        let cs = new Set(P.ids.map((i) => compOf[i])),
          fb = N(L.filter((l) => l.use && cs.has(compOf[l.id])).flatMap((l) => [l.a, l.b])),
          mg = 0.05 * fb.diag,
          inside = P.pt && P.pt[0] > fb.x0 - mg && P.pt[0] < fb.x1 + mg && P.pt[1] > fb.y0 - mg && P.pt[1] < fb.y1 + mg,
          // или почти прямо над / под рисунком, вне его рамки: так сходятся наклонные линии (рукоять, скос),
          // а не горизонтальные, нарисованные неточно
          inBB = P.pt && P.pt[0] > bb.x0 && P.pt[0] < bb.x1 && P.pt[1] > bb.y0 && P.pt[1] < bb.y1,
          steep = P.pt && !inBB && Math.abs(P.off) > Math.hypot(P.pt[0] - c0[0], P.pt[1] - c0[1]) * Math.sin(Math.PI / 4);
        if (inside || steep) {
          P.kind = "incl";
          res.issues.push({
            sev: 1,
            kind: "incl",
            title: `Наклонное направление (ТС ${P.k + 1})`,
            text: "Эти линии сходятся далеко от горизонта — так сходятся наклонные линии: скос, рукоять, крыша. Если они должны быть горизонтальными, поправь их наклон.",
            vps: [P.k],
            lines: P.ids,
          });
          return;
        }
        res.issues.push({
          sev: e.max > 2.2 ? 2 : 1,
          kind: "offhor",
          title: `Точка схода ${P.k + 1} ${P.off < 0 ? "выше" : "ниже"} горизонта`,
          text:
            (fams.length === 2 ? "Две точки схода горизонтальных линий должны лежать на одном горизонте, перпендикулярном вертикалям. " : "Горизонтальные линии любых предметов, как бы они ни были повёрнуты, сходятся на одном горизонте — на уровне глаз. ") +
            "Если это не наклонные линии (крыша, лестница, дорога в гору), поправь их наклон.",
          vps: [P.k],
          lines: P.ids,
        });
      });
      // третья точка схода и горизонт должны быть по разные стороны от середины рисунка
      if (vert && vert.pt) {
        let vl = (vert.pt[0] - c0[0]) * nDown[0] + (vert.pt[1] - c0[1]) * nDown[1],
          dist = Math.hypot(vert.pt[0] - c0[0], vert.pt[1] - c0[1]);
        dist < 12 * diag &&
          h0 > 0.35 * diag &&
          vl > 0 &&
          res.issues.push({
            sev: 2,
            kind: "vert3",
            title: "Вертикали сходятся не в ту сторону",
            text: "Горизонт ниже рисунка — значит, мы смотрим снизу вверх, и вертикали должны сходиться вверх, а не вниз.",
            vps: [vert.k],
          });
      }
    }
    // Второй проход: у предмета в направлении часто всего три ребра, а если одно кривое — два.
    // Двух линий мало для точки схода, но если они сходятся на уже найденном горизонте, это направление:
    // по нему проверяются остальные линии предмета.
    if (res.horizon && res.horizon.defined) {
      let hn = res.horizon.hn,
        toPx = (v) => {
          let [x, y, w] = v,
            X = x * sc + c0[0] * w,
            Y = y * sc + c0[1] * w,
            fin = Math.abs(w) > 1e-12 && Math.hypot(X / w - c0[0], Y / w - c0[1]) < far;
          return { pt: fin ? [X / w, Y / w] : null, dir: fin ? null : bt([x, y]) };
        };
      for (let round = 0; round < 8; round++) {
        let free = lines.filter((l) => l.state === "free" && !isVertIds([l.id])),
          best = null;
        for (let x = 0; x < free.length; x++)
          for (let y = x + 1; y < free.length; y++) {
            let A = L[free[x].id],
              B = L[free[y].id];
            if (compOf[A.id] !== compOf[B.id] || collinear(A, B) || F(A.d, B.d) > 30) continue;
            let e = onHorizon({ ids: [A.id, B.id] }, hn);
            if (e.max > 1) continue;
            let ids = free.filter((l) => compOf[l.id] === compOf[A.id] && sinTo(L[l.id], e.v) <= L[l.id].sTau).map((l) => l.id);
            if (distinct(ids) < 2 || weak(ids)) continue;
            let len = ids.reduce((g, i) => g + L[i].len, 0);
            (!best || len > best.len) && (best = { v: e.v, ids, len });
          }
        if (!best) break;
        let k = vps.length,
          px = toPx(best.v);
        vps.push({ v: best.v, ids: best.ids, comps: new Set(best.ids.map((i) => compOf[i])) });
        res.vps.push({ k, ...px, hv: best.v, n: best.ids.length, len: best.len, ids: best.ids.slice(), kind: "hor", onH: !0, pair: !0 });
        for (let i of best.ids) Object.assign(lines[i], { state: "ok", vp: k, ang: (Math.asin(sinTo(L[i], best.v)) * 180) / Math.PI, r: sinTo(L[i], best.v) / L[i].sTau });
      }
      // свободные линии — ещё раз к точкам, теперь и к найденным по горизонту
      for (let l of lines) {
        if (l.state !== "free") continue;
        let c = pick(L[l.id], vps);
        Object.assign(l, { vp: c.k, r: c.r, ang: (Math.asin(c.s) * 180) / Math.PI });
        c.k >= 0 && c.r <= 1 && (l.state = "ok");
      }
    }
    // Один глаз — один «объектив»: у коробки две горизонтальные точки схода на горизонте, и для прямого угла
    // между её сторонами (t1 − p)(t2 − p) = −F, где p — точка взгляда на горизонте, F одно на весь рисунок.
    // Коробка с точками схода намного ближе или дальше друг от друга, чем у остальных, нарисована «другой камерой».
    if (res.horizon && res.horizon.defined) {
      let u2 = res.horizon.dir,
        tOf = (P) => (P.pt[0] - c0[0]) * u2[0] + (P.pt[1] - c0[1]) * u2[1],
        pairs = [];
      let byComp = new Map();
      res.vps.forEach((P) => {
        if (!P.pt || P.kind !== "hor" || Math.hypot(P.pt[0] - c0[0], P.pt[1] - c0[1]) > 8 * diag) return;
        let cnt = new Map();
        for (let i of P.ids) cnt.set(compOf[i], (cnt.get(compOf[i]) || 0) + 1);
        for (let [c, n] of cnt) n >= 2 && (byComp.has(c) ? byComp.get(c).push(P) : byComp.set(c, [P]));
      });
      for (let [c, Ps] of byComp) Ps.length === 2 && pairs.push({ c, P: Ps, t: Ps.map(tOf).sort((a, b) => a - b) });
      if (pairs.length >= 3) {
        let lo = Math.max(...pairs.map((q) => q.t[0])),
          hi = Math.min(...pairs.map((q) => q.t[1])),
          best = null;
        // p — между точками каждой пары; выбираем, где F у пар ближе всего друг к другу (с лёгкой тягой к середине)
        for (let k = 0; k <= 200 && lo < hi; k++) {
          let p = lo + ((hi - lo) * (k + 0.5)) / 201,
            lf = pairs.map((q) => Math.log((p - q.t[0]) * (q.t[1] - p))),
            m = lf.slice().sort((a, b) => a - b)[lf.length >> 1],
            dev = lf.reduce((g, x) => g + Math.min(Math.abs(x - m), 1.5), 0) + 0.3 * Math.abs(p) / diag;
          (!best || dev < best.dev) && (best = { dev, p, m, lf });
        }
        best &&
          pairs.forEach((q, i) => {
            let ratio = Math.exp((best.lf[i] - best.m) / 2);
            if (ratio > 0.55 && ratio < 1.8) return;
            res.issues.push({
              // заметка, а не ошибка: вывод косвенный (точка взгляда на горизонте оценивается по самим коробкам)
              sev: 1,
              kind: "lens",
              title: ratio < 1 ? "У предмета слишком сильная перспектива" : "У предмета слишком слабая перспектива",
              text:
                (ratio < 1 ? "Его точки схода намного ближе друг к другу" : "Его точки схода намного дальше друг от друга") +
                ", чем у остальных предметов, — как будто его рисовали с другого расстояния. У всех предметов, которые видит один глаз, перспектива одинаково сильная: проверь, как быстро сходятся его рёбра.",
              vps: q.P.map((P) => P.k),
              lines: q.P.flatMap((P) => P.ids.filter((j) => compOf[j] === q.c)),
            });
          });
      }
    }
    // Только три точки схода (по умолчанию): две на горизонте и вертикали. Группы линий, сошедшиеся в свою
    // точку вне горизонта (наклонное направление, точка далеко ниже / выше горизонта; вертикали одной коробки,
    // сгруппированные отдельно, остаются вертикалями),
    // своей точкой не объясняются: их линии — ошибка «не идёт ни в одну из трёх точек схода».
    // Недостающая точка схода. В сцене (горизонт и вертикали) направлений три: два на горизонте и вертикали.
    // Если на горизонте нашлась только одна точка, а рёбра третьего направления (вглубь) не сходятся друг с
    // другом, своей точки у них нет — и раньше они оставались «не с чем сравнить». Но где-то на горизонте она
    // должна быть: берём точку, в которую идёт больше всего этих рёбер (по длине), и остальные проверяем по ней.
    let implied = null;
    if (opt.strict3 !== !1 && res.horizon && res.horizon.defined && vert) {
      let onH = res.vps.filter((P) => P.kind === "hor" && P.onH);
      if (onH.length === 1) {
        let H1 = onH[0],
          angTo = (i, P) => (Math.asin(Math.min(1, sinTo(L[i], P.hv))) * 180) / Math.PI,
          // линии третьего направления: без своей точки (направление, которое сходится вне горизонта, — куб,
          // повёрнутый как угодно, — не «недостающее»), не к первой точке и не вертикали (у тех — свои ошибки)
          dirOk = (l) => !L[l.id].curve && !isVertIds([l.id]) && angTo(l.id, H1) >= 12 && angTo(l.id, vert) >= 12,
          // третье направление того же предмета: у него есть и рёбра к первой точке, и вертикали (посторонние
          // штрихи с другого конца листа точку не задают)
          own = new Set(H1.ids.map((i) => compOf[i]).filter((c) => vert.ids.some((j) => compOf[j] === c))),
          long = lines.filter((l) => l.state === "free" && L[l.id].use && L[l.id].len >= 0.08 * diag && dirOk(l) && own.has(compOf[l.id])).map((l) => l.id),
          longOk = long.filter((i) => long.filter((j) => compOf[j] === compOf[i]).length >= 2);
        if (distinct(longOk) >= 2) {
          // и короткие рёбра того же направления (торец длинной коробки): их тоже проверяем
          let comps = new Set(longOk.map((i) => compOf[i])),
            cand = lines
              .filter((l) => (l.state === "free" || l.state === "short") && l.len >= 0.025 * diag && dirOk(l) && comps.has(compOf[l.id]))
              .map((l) => l.id),
            h = res.horizon.hn,
            // где на горизонте может быть точка: прямой угол с первой точкой при разумном объективе. Если середина
            // рисунка — точка взгляда, то t1·t3 = −f² (t — вдоль горизонта от середины): точка — по другую
            // сторону, при f от 0,5 до 5 размеров рисунка
            t1 = H1.pt ? ((H1.pt[0] - c0[0]) * u[0] + (H1.pt[1] - c0[1]) * u[1]) / sc : null,
            D2 = (diag / sc) ** 2,
            allowed = (t) => t1 === null || Math.abs(t1) < 1e-9 || (t * t1 < 0 && Math.abs(t) >= (0.25 * D2) / Math.abs(t1) && Math.abs(t) <= (25 * D2) / Math.abs(t1)),
            ptv = (t) => [nDown[0] * h + u[0] * t, nDown[1] * h + u[1] * t, 1],
            // поправка всех рёбер направления наименьшая: устойчивое среднее (ребро дальше четырёх допусков на
            // точку не влияет — одно грубо неверное ребро её не тянет)
            ev = (t) => {
              let v = ptv(t),
                c = 0;
              for (let i of cand) {
                let r = sinTo(L[i], v) / L[i].sTau;
                c += L[i].len * Math.min(r * r, 16);
              }
              return { c, t, v };
            },
            best = null;
          for (let k = -720; k <= 720; k++) {
            let t = Math.tan((k / 720) * (Math.PI / 2) * 0.9995);
            if (!allowed(t)) continue;
            let e = ev(t);
            (!best || e.c < best.c) && (best = e);
          }
          if (best) {
            for (let step of [0.01, 0.002])
              for (let k = -10; k <= 10; k++) {
                let th = Math.atan(best.t) + k * step;
                if (Math.abs(th) >= Math.PI / 2) continue;
                let t = Math.tan(th);
                if (!allowed(t)) continue;
                let e = ev(t);
                e.c < best.c && (best = e);
              }
            let v = best.v,
              X = v[0] * sc + c0[0],
              Y = v[1] * sc + c0[1],
              ids = cand.filter((i) => sinTo(L[i], v) <= L[i].sTau),
              k = res.vps.length;
            implied = { k, cand };
            vps.push({ v, ids, comps: new Set(ids.map((i) => compOf[i])) });
            res.vps.push({ k, pt: [X, Y], dir: null, hv: v, n: ids.length, len: ids.reduce((g, i) => g + L[i].len, 0), ids: ids.slice(), kind: "hor", onH: !0, implied: !0, of: cand.length });
            for (let i of cand) {
              let l = lines[i],
                s2 = sinTo(L[i], v);
              Object.assign(l, { vp: k, r: s2 / L[i].sTau, ang: (Math.asin(s2) * 180) / Math.PI, fam3: !0 });
              l.state = l.r <= 1 ? "ok" : "free";
            }
            // точки вне горизонта больше не нужны: их линии — к одной из трёх точек
            for (let P of res.vps) P.kind === "off" && (P.dropAll = !0);
          }
        }
      }
    }
    let strictErr = [];
    if (opt.strict3 !== !1 && res.vps.length) {
      // точка чуть в стороне от горизонта — неточность руки (заметка), её линии остаются при ней
      // параллельные линии почти вдоль горизонта (до 10°) — направление «вдоль картины», не лишнее
      let hn2 = res.horizon && res.horizon.n,
        nearFront = (P) => !P.pt && hn2 && Math.abs(P.dir[0] * hn2[0] + P.dir[1] * hn2[1]) < Math.sin(Math.PI / 18),
        // в ошибку — только весомые группы (4+ линии, суммарно от 30% размера рисунка)
        isHeavy = (P) => P.len >= 0.3 * diag && P.n >= 4,
        // наклонная группа убирается всегда (мелкая — просто не проверяется); точка далеко от горизонта —
        // только весомая: у мелкой остаётся своя точка и ошибка «точка ниже / выше горизонта»
        // сцена — есть горизонт: две точки на нём и вертикали; иначе (куб, повёрнутый как угодно, без «пола») —
        // три самых весомых направления, остальные лишние
        scene = res.vps.filter((P) => P.kind === "hor").length >= 2 && res.vps.some((P) => P.kind === "vert"),
        top3 = new Set(
          res.vps
            .slice()
            .sort((x, y) => y.len - x.len)
            .slice(0, 3)
            .map((P) => P.k),
        ),
        drop = new Set(
          res.vps
            .filter((P) => (scene ? (P.kind === "incl" && !nearFront(P)) || (P.kind === "off" && ((P.offFar && isHeavy(P)) || P.dropAll)) : !top3.has(P.k) && P.kind !== "vert" && P.kind !== "vert2"))
            .map((P) => P.k),
        ),
        heavy = new Set([...drop].filter((k) => isHeavy(res.vps[k])));
      if (drop.size && drop.size < res.vps.length) {
        let keepK = res.vps.map((P) => P.k).filter((k) => !drop.has(k)),
          remap = new Map(keepK.map((k, j) => [k, j])),
          keepV = keepK.map((k) => vps[k]);
        res.issues = res.issues.filter((it) => !((it.kind === "incl" || it.kind === "offhor") && it.vps && it.vps.some((k) => drop.has(k))));
        res.issues.forEach((it) => it.vps && (it.vps = it.vps.filter((k) => remap.has(k)).map((k) => remap.get(k))));
        vps = keepV;
        res.vps = keepK.map((k, j) => ({ ...res.vps[k], k: j }));
        vert && (vert = res.vps.find((P) => P.kind === "vert") || null);
        for (let l of lines) {
          let was = l.vp,
            wasDropped = drop.has(was) && (l.state === "ok" || l.state === "free"),
            // кусок изогнутого штриха и короткая деталь (скоба, спуск — до 8% рисунка) в три точки схода
            // идти не обязаны: они остаются непроверенными, но своей точки схода не получают
            wasHeavy = wasDropped && heavy.has(was) && !L[l.id].curve && L[l.id].len >= 0.08 * diag;
          if (l.state === "short") {
            let c = pick(L[l.id], vps);
            Object.assign(l, { vp: c.k >= 0 && c.r <= 1 ? c.k : -1, r: c.r, ang: (Math.asin(c.s) * 180) / Math.PI });
            continue;
          }
          let c = pick(L[l.id], vps);
          Object.assign(l, { vp: c.k, r: c.r, ang: (Math.asin(c.s) * 180) / Math.PI });
          if (c.k >= 0 && c.r <= 1) {
            l.state === "free" || wasDropped ? (l.state = "ok") : 0;
            continue;
          }
          if (wasHeavy) (l.state = "err"), (l.strict = !0), strictErr.push(l);
          else (l.state === "ok" || wasDropped) && (l.state = "free");
          // линии точки вне горизонта, снятой ради недостающей точки, проверяются по трём точкам
          wasDropped && implied && res.vps[was] && res.vps[was].dropAll && (l.fam3 = !0);
        }
      }
    }
    // Как надо для рёбер третьего направления — согласованно, а не каждое вокруг своего конца (иначе одно ребро
    // держится за ближний угол, другое за дальний, и вместе они не складываются в коробку): все — от угла ближней
    // грани (конец дальше от точки схода) к точке схода; дальний угол — там, где этот луч пересекает вертикаль,
    // на которой он нарисован (вертикали проверены отдельно).
    let fam3Fix = (l, P) => {
      let [piv, oth] = Math.hypot(l.a[0] - P.pt[0], l.a[1] - P.pt[1]) >= Math.hypot(l.b[0] - P.pt[0], l.b[1] - P.pt[1]) ? [l.a, l.b] : [l.b, l.a],
        dir = bt([P.pt[0] - piv[0], P.pt[1] - piv[1]]),
        len = l.len,
        best = null;
      for (let m of lines) {
        if (m.id === l.id || !isVertIds([m.id]) || (m.state !== "ok" && m.state !== "err" && m.state !== "warn")) continue;
        let e = Math.min(Math.hypot(m.a[0] - oth[0], m.a[1] - oth[1]), Math.hypot(m.b[0] - oth[0], m.b[1] - oth[1]));
        if (e > 0.06 * diag || (best && e >= best.e)) continue;
        // пересечение луча piv + s·dir с прямой вертикали
        let w = [m.b[0] - m.a[0], m.b[1] - m.a[1]],
          den = dir[0] * w[1] - dir[1] * w[0];
        if (Math.abs(den) < 1e-9) continue;
        let s2 = ((m.a[0] - piv[0]) * w[1] - (m.a[1] - piv[1]) * w[0]) / den;
        s2 > 0.3 * l.len && s2 < 2.5 * l.len && (best = { e, s: s2 });
      }
      best && (len = best.s);
      return { p: piv, q: [piv[0] + dir[0] * len, piv[1] + dir[1] * len] };
    };
    // линии мимо точки схода
    let ends = L.filter((l) => l.use).flatMap((l) => [
        { p: l.a, i: l.id },
        { p: l.b, i: l.id },
      ]),
      nearEnd = (p, id) => Math.min(1e9, ...ends.filter((e) => e.i !== id).map((e) => T(e.p, p)));
    for (let l of lines) {
      if (l.state !== "free" || l.vp < 0) continue;
      let P = res.vps[l.vp];
      // в режиме трёх точек у линий третьего направления (и снятых с точки вне горизонта) другой точки нет:
      // они проверяются по ближайшей из трёх и при большем повороте
      if (l.ang > (l.fam3 ? 60 : 10)) continue;
      // другое объяснение: линия вместе с соседней линией своего предмета сходится в точку на горизонте —
      // значит, у них своё направление (соседняя линия лишь случайно попала в чужую точку схода)
      // (только когда доводов мало: у предмета в этой точке схода не больше двух линий)
      let mine = P.ids.filter((i) => i !== l.id && compOf[i] === compOf[l.id]);
      if (!l.fam3 && res.horizon && res.horizon.defined && !isVertIds([l.id]) && mine.length <= 2) {
        let alt = L.some(
          (m2) =>
            mine.includes(m2.id) &&
            !isVertIds([m2.id]) &&
            F(m2.d, L[l.id].d) < 30 &&
            !collinear(m2, L[l.id]) &&
            onHorizon({ ids: [l.id, m2.id] }, res.horizon.hn).max <= 1,
        );
        if (alt) continue;
      }
      l.state = l.r > 1.6 ? "err" : "warn";
      if (l.fam3 && P.pt) {
        l.fix = fam3Fix(l, P);
        continue;
      }
      // поворачиваем вокруг конца, который держится за остальной рисунок (угол)
      let [piv, oth] = nearEnd(l.a, l.id) <= nearEnd(l.b, l.id) ? [l.a, l.b] : [l.b, l.a],
        dir = P.pt ? bt([P.pt[0] - piv[0], P.pt[1] - piv[1]]) : P.dir;
      (oth[0] - piv[0]) * dir[0] + (oth[1] - piv[1]) * dir[1] < 0 && (dir = [-dir[0], -dir[1]]);
      l.fix = { p: piv, q: [piv[0] + dir[0] * l.len, piv[1] + dir[1] * l.len] };
    }
    // как надо для линий вне трёх точек: от угла, за который линия держится, — в ближайшую из трёх точек
    for (let l of strictErr) {
      let P = res.vps[l.vp];
      if (!P) continue;
      let [piv, oth] = nearEnd(l.a, l.id) <= nearEnd(l.b, l.id) ? [l.a, l.b] : [l.b, l.a],
        dir = P.pt ? bt([P.pt[0] - piv[0], P.pt[1] - piv[1]]) : P.dir;
      (oth[0] - piv[0]) * dir[0] + (oth[1] - piv[1]) * dir[1] < 0 && (dir = [-dir[0], -dir[1]]);
      l.fix = { p: piv, q: [piv[0] + dir[0] * l.len, piv[1] + dir[1] * l.len] };
    }
    // Эллипсы — основания цилиндров. Короткая ось эллипса идёт вдоль оси цилиндра, то есть на точку схода
    // этой оси. Ось узнаём по сторонам цилиндра (линиям, которые касаются эллипса и идут вдоль короткой оси),
    // а если сторон нет — по ближайшей точке схода.
    // цилиндры по сторонам: торцы и соосные кольца на средней линии пары сторон
    let tc = zt(),
      cylE = opt.ellipses === !1 ? [] : cylinderEllipses(lines, res.vps, inkM, raw0, dA);
    opt.debug && (opt.debug.cylMs = zt() - tc);
    // линии, которые лежат на этих эллипсах, — их куски (бок узкого эллипса распознаётся как прямая)
    for (let l of lines) {
      let es = cylE.filter((e) => l.len < 1.6 * e.a && !e.sides.includes(l.id));
      if (!es.length) continue;
      let k = 0;
      for (let i = 0; i <= 8; i++) onEll([l.a[0] + ((l.b[0] - l.a[0]) * i) / 8, l.a[1] + ((l.b[1] - l.a[1]) * i) / 8], es) && k++;
      k >= 6 && (l.state = "ell");
    }
    let cylOut = cylE.map((e) => {
      let ratio = e.b / e.a,
        dev = Math.abs(e.dev),
        rot = ratio <= 0.85 && dev >= 18 && e.curve - e.curve0 >= 0.12;
      return {
        c: e.c,
        a: e.a,
        b: e.b,
        ang: e.ang,
        cover: Math.round(e.curve * 360),
        vp: e.vp,
        by: "sides",
        sides: e.sides,
        dev,
        tol: 18,
        state: ratio > 0.85 ? "round" : rot ? "err" : "ok",
        fixAng: rot ? e.base : void 0,
      };
    });
    res.ellipses = ells.map((e, i) => {
      let mAx = [-Math.sin(e.ang), Math.cos(e.ang)],
        ratio = e.b / e.a,
        dirTo = (P) => (P.pt ? bt([P.pt[0] - e.c[0], P.pt[1] - e.c[1]]) : P.dir),
        acute = (u, v) => (Math.acos(Math.min(1, Math.abs(u[0] * v[0] + u[1] * v[1]))) * 180) / Math.PI,
        vote = new Map(),
        sides = [];
      for (let l of lines) {
        if (l.vp < 0 || !(l.state === "ok" || l.state === "err" || l.state === "warn")) continue;
        let d = bt([l.b[0] - l.a[0], l.b[1] - l.a[1]]);
        if (acute(d, mAx) > (e.user ? 40 : 25)) continue;
        if (Math.min(ellDist(e, l.a).d, ellDist(e, l.b).d) > (e.user ? Math.max(6, 0.6 * e.b) : Math.max(4, 0.3 * e.b))) continue;
        vote.set(l.vp, (vote.get(l.vp) || 0) + l.len), sides.push(l.id);
      }
      let k = -1,
        by = "";
      for (let [v, w] of vote) (k < 0 || w > vote.get(k)) && (k = v);
      k >= 0 && (by = "sides");
      if (k < 0) {
        let bd = e.user ? 35 : 20;
        res.vps.forEach((P, j) => {
          let d = acute(mAx, dirTo(P));
          d < bd && ((bd = d), (k = j));
        });
        k >= 0 && (by = "near");
      }
      let out = { i, c: e.c, a: e.a, b: e.b, ang: e.ang, cover: e.cover, loops: e.loops || 1, vp: k, by, sides: sides.filter((id) => lines[id].vp === k), state: "free", user: e.user };
      // половинка эллипса без сторон цилиндра — просто кривая (скоба, дуга), не основание цилиндра
      if (e.cover < 180 && by !== "sides") return null;
      if (k < 0) return out;
      let to = dirTo(res.vps[k]),
        dev = acute(mAx, to),
        // правило «короткая ось — на точку схода» приближённое: в стороне от центра взгляда настоящий
        // эллипс повёрнут на несколько градусов, поэтому допуск с запасом
        tol = 12 + 5 * ratio * ratio;
      out.dev = dev;
      out.tol = tol;
      // почти круглый эллипс или неполный — направление короткой оси ненадёжно: показываем, но не судим
      out.state = ratio > 0.75 ? "round" : dev <= tol ? "ok" : e.cover >= 220 ? "err" : "unsure";
      // как надо: тот же эллипс, повёрнутый так, чтобы короткая ось смотрела на точку схода
      out.state === "err" && (out.fixAng = Math.atan2(to[1], to[0]) + Math.PI / 2);
      return out;
    });
    res.ellipses = [...res.ellipses.filter(Boolean), ...cylOut].map((e, i) => ((e.i = i), e));
    let badE = res.ellipses.filter((e) => e.state === "err");
    badE.forEach((e) =>
      res.issues.push({
        // чуть сверх допуска — заметка (в стороне от центра взгляда эллипс и сам чуть повёрнут), дальше — ошибка
        sev: e.dev > e.tol + 8 ? 2 : 1,
        kind: "ellipse",
        title: `Эллипс${e.user ? ` ${e.user}` : ""} повёрнут на ${Math.round(e.dev)}°`,
        text: `Короткая ось эллипса (основания цилиндра) должна идти вдоль оси цилиндра — в точку схода ТС ${e.vp + 1}${e.by === "sides" ? ", куда идут его стороны" : ""}. Зелёный пунктир — эллипс, повёрнутый как надо.`,
        lines: e.sides,
        vps: [e.vp],
        ells: [e.i],
      }),
    );
    // Незамкнутые углы — без подгонки, по самим линиям: длинное ребро должно упираться концами в другие линии
    // (угол, соседнее ребро, эллипс, дуга) или пересекать их с небольшим выносом за угол. Конец, к которому
    // не подходит ничего, висит в воздухе: угол не замкнут — предмет не дорисован или развалился.
    let openEnds = [];
    if (opt.openEnds !== !1) {
      let ellPts = (res.ellipses || []).flatMap((e) =>
          [...Array(24).keys()].map((k) => {
            let t = (k / 24) * 2 * Math.PI,
              ca = Math.cos(e.ang),
              sa = Math.sin(e.ang),
              x = e.a * Math.cos(t),
              y = e.b * Math.sin(t);
            return [e.c[0] + x * ca - y * sa, e.c[1] + x * sa + y * ca];
          }),
        ),
        softPts = [...curveStrokes.flat(), ...ellPts],
        dSeg = (p, a, b) => {
          let vx = b[0] - a[0],
            vy = b[1] - a[1],
            t = Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy || 1)));
          return Math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy);
        },
        inter = (a, b, c, d) => {
          let r = [b[0] - a[0], b[1] - a[1]],
            s2 = [d[0] - c[0], d[1] - c[1]],
            den = r[0] * s2[1] - r[1] * s2[0];
          if (Math.abs(den) < 1e-9) return null;
          let w = [c[0] - a[0], c[1] - a[1]];
          return { t: (w[0] * s2[1] - w[1] * s2[0]) / den, u: (w[0] * r[1] - w[1] * r[0]) / den };
        },
        W = opt.w || 1e9,
        Hh = opt.h || 1e9,
        inkNear = (p, l, tol) => {
          let ink = inkM;
          if (!ink || !ink.data) return !1;
          let f = ink.f || 1,
            ox = ink.ox || 0,
            oy = ink.oy || 0,
            own = Math.max(2.5, 0.35 * tol),
            cx = (p[0] - ox) / f - 0.5,
            cy = (p[1] - oy) / f - 0.5,
            R = Math.ceil(tol / f);
          for (let dy = -R; dy <= R; dy++)
            for (let dx = -R; dx <= R; dx++) {
              let x = Math.round(cx) + dx,
                y = Math.round(cy) + dy;
              if (x < 0 || y < 0 || x >= ink.W || y >= ink.H || !ink.data[y * ink.W + x]) continue;
              let q = [(x + 0.5) * f + ox, (y + 0.5) * f + oy];
              if (Math.hypot(q[0] - p[0], q[1] - p[1]) > tol) continue;
              if (dSeg(q, l.a, l.b) > own) return !0;
            }
          // пунктир: тушь на продолжении линии в трёх допусках (следующий штрих)
          let qq = Math.hypot(l.a[0] - p[0], l.a[1] - p[1]) < 1e-6 ? l.b : l.a,
            dir = bt([p[0] - qq[0], p[1] - qq[1]]),
            nrm = [-dir[1], dir[0]];
          for (let t = tol; t <= 3 * tol; t += Math.max(1, f))
            for (let o = -own; o <= own; o += Math.max(1, f)) {
              let x = Math.round((p[0] + dir[0] * t + nrm[0] * o - ox) / f - 0.5),
                y = Math.round((p[1] + dir[1] * t + nrm[1] * o - oy) / f - 0.5);
              if (x >= 0 && y >= 0 && x < ink.W && y < ink.H && ink.data[y * ink.W + x]) return !0;
            }
          return !1;
        };
      for (let l of lines) {
        if ((l.state !== "ok" && l.state !== "err" && l.state !== "warn") || l.len < 0.06 * diag) continue;
        // допуск на зазор в углу: у распознанной картинки линия обрывается за несколько пикселей до угла
        let size = compSize.get(compOf[l.id]) || diag,
          tol = Math.max(10, 0.06 * size);
        for (let [p, q] of [
          [l.a, l.b],
          [l.b, l.a],
        ]) {
          // у края картинки линию мог обрезать кадр
          if (p[0] < 6 || p[1] < 6 || p[0] > W - 6 || p[1] > Hh - 6) continue;
          let ok = L.some((m) => {
            if (m.id === l.id) return !1;
            if (dSeg(p, m.a, m.b) <= tol) return !0;
            // вынос за угол: ребро пересекает линию m недалеко от своего конца
            let x = inter(q, p, m.a, m.b);
            if (x && x.t >= 0.75 && x.t <= 1 && x.u >= -0.05 && x.u <= 1.05) return !0;
            // пунктир: на продолжении линии (в трёх допусках) — следующий кусок той же прямой
            if (F(m.d, L[l.id].d) > 6) return !1;
            let dir = bt([p[0] - q[0], p[1] - q[1]]);
            return [m.a, m.b].some((e) => {
              let ax = (e[0] - p[0]) * dir[0] + (e[1] - p[1]) * dir[1],
                pe = Math.abs((e[0] - p[0]) * dir[1] - (e[1] - p[1]) * dir[0]);
              return ax > 0 && ax <= 3 * tol && pe <= Math.max(3, 0.35 * tol);
            });
          });
          ok || (ok = softPts.some((c) => Math.hypot(c[0] - p[0], c[1] - p[1]) <= tol));
          // тушь у конца, кроме самой линии: угол, до которого распознавание не довело линию, следующий
          // кусок пунктира, чужой штрих — конец не висит
          ok || (ok = inkNear(p, l, tol));
          ok || openEnds.push({ line: l.id, p, r: tol });
        }
      }
    }
    res.openEnds = openEnds;
    openEnds.length &&
      res.issues.push({
        sev: 2,
        kind: "open",
        title: openEnds.length === 1 ? "Ребро не доходит до угла" : `${openEnds.length} ${plural(openEnds.length, "конец ребра висит", "конца рёбер висят", "концов рёбер висят")} в воздухе`,
        text: "К этим концам рёбер не подходит ни одна линия: угол не замкнут — предмет не дорисован или развалился. Красный кружок — открытый конец; доведи ребро до угла, где оно встречается с соседними рёбрами.",
        lines: [...new Set(openEnds.map((o) => o.line))],
      });
    // Режим трёх точек: длинная прямая, которая так и не пошла ни в одну из трёх точек схода, — ошибка, а не
    // «не с чем сравнить» (иначе рисунок, где часть линий никуда не сходится, получал полный балл). Кривые,
    // эллипсы и короткие штрихи (до 8% рисунка) — не проверяются.
    if (opt.strict3 !== !1 && vps.length) {
      // две такие линии одного предмета, сходящиеся в точку на горизонте (допуск вдвое свободнее), — своё
      // направление (предмет повёрнут иначе, у его рёбер вглубь лишь две линии), а не ошибка
      let cand = lines.filter((l) => l.state === "free" && !L[l.id].curve && L[l.id].len >= 0.08 * diag),
        own = new Set();
      // (пара — с любой линией предмета: вторая линия направления могла случайно попасть в чужую точку)
      if (res.horizon && res.horizon.defined)
        for (let l of cand)
          for (let m of lines) {
            if (m.id === l.id || m.state === "short" || m.state === "ell" || own.has(l.id)) continue;
            let A = L[l.id],
              B = L[m.id];
            if (compOf[A.id] !== compOf[B.id] || collinear(A, B) || F(A.d, B.d) > 30) continue;
            onHorizon({ ids: [A.id, B.id] }, res.horizon.hn).max <= (m.state === "free" ? 2 : 1.0) && own.add(A.id);
          }
      for (let l of cand) {
        if (own.has(l.id)) continue;
        let c = pick(L[l.id], vps),
          P = res.vps[c.k];
        if (!P) continue;
        Object.assign(l, { vp: c.k, r: c.r, ang: (Math.asin(c.s) * 180) / Math.PI, state: "err", strict: !0 });
        let [piv, oth] = nearEnd(l.a, l.id) <= nearEnd(l.b, l.id) ? [l.a, l.b] : [l.b, l.a],
          dir = P.pt ? bt([P.pt[0] - piv[0], P.pt[1] - piv[1]]) : P.dir;
        (oth[0] - piv[0]) * dir[0] + (oth[1] - piv[1]) * dir[1] < 0 && (dir = [-dir[0], -dir[1]]);
        l.fix = { p: piv, q: [piv[0] + dir[0] * l.len, piv[1] + dir[1] * l.len] };
      }
    }
    let errs = lines.filter((l) => l.state === "err"),
      errFam3 = errs.filter((l) => l.fam3),
      errMiss = errs.filter((l) => !l.strict && !l.fam3),
      errOut = errs.filter((l) => l.strict),
      warns = lines.filter((l) => l.state === "warn");
    errOut.length &&
      res.issues.unshift({
        sev: 2,
        kind: "notvp",
        title:
          errOut.length === 1
            ? "Линия не идёт ни в одну из трёх точек схода"
            : `${errOut.length} ${plural(errOut.length, "линия не идёт", "линии не идут", "линий не идут")} ни в одну из трёх точек схода`,
        text: "Проверка по трём точкам схода: две на горизонте и вертикали. Эти линии сходятся в свою, лишнюю точку — их наклон не согласован с остальным рисунком. Пунктир показывает, как линия шла бы в ближайшую из трёх точек. Если это задуманная наклонная деталь (скос, рукоять, крыша), выключи кнопку «3 точки схода».",
        lines: errOut.map((l) => l.id),
      });
    if (errFam3.length && implied) {
      let P = res.vps[implied.k],
        n = P ? P.of : errFam3.length;
      res.issues.unshift({
        sev: 2,
        kind: "fam3",
        title: `Рёбра вглубь не сходятся в одну точку схода`,
        text:
          `У параллельных рёбер, уходящих вглубь, одна точка схода на горизонте — третья, кроме точки рёбер вправо и вертикалей. ` +
          `Здесь ${n} ${plural(n, "ребро", "ребра", "рёбер")} этого направления идут вразнобой. ТС ${implied.k + 1} поставлена на горизонт так, чтобы поправка была наименьшей ` +
          `(и чтобы углы коробки могли быть прямыми). Пунктир — как провести красные рёбра: от углов ближней грани в эту точку; дальний угол — там, где пунктир пересекает вертикаль.`,
        lines: errFam3.map((l) => l.id),
        vps: [implied.k],
      });
    }
    errMiss.length &&
      res.issues.unshift({
        sev: 2,
        kind: "miss",
        title: errMiss.length === 1 ? "Одна линия не сходится в точку схода" : `${errMiss.length} ${plural(errMiss.length, "линия", "линии", "линий")} не сходятся в точки схода`,
        text: "Красные линии почти идут в точку схода своего направления, но проходят мимо. Пунктир показывает, как линия должна идти от угла, за который она держится.",
        lines: errMiss.map((l) => l.id),
      });
    warns.length &&
      res.issues.push({
        sev: 1,
        kind: "near",
        title: `${warns.length} ${plural(warns.length, "линия чуть мимо", "линии чуть мимо", "линий чуть мимо")} точки схода`,
        text: "Оранжевые линии чуть-чуть не попадают в точку схода. Если это отдельное направление (наклонная линия, предмет повёрнут иначе) — всё в порядке; если нет — поправь.",
        lines: warns.map((l) => l.id),
      });
    res.vps.length || res.issues.push({ sev: 1, kind: "novp", title: "Не нашёл точек схода", text: "Для проверки нужно хотя бы три линии одного направления. Нарисуй крупнее или убери лишнее (штриховку, текст)." });
    res.lines = lines;
    // коробки целиком: камера и пропорции (режим кубов — opt.cubes)
    try {
      res.boxFits = boxFits(res, opt);
    } catch (e) {
      res.boxFits = [];
      res.boxFitError = String(e);
    }
    let useLen = lines.filter((l) => l.state !== "short" && l.state !== "ell").reduce((g, l) => g + l.len, 0) || 1,
      okLen = lines.filter((l) => l.state === "ok").reduce((g, l) => g + l.len, 0),
      errLen = errs.reduce((g, l) => g + l.len, 0),
      warnLen = warns.reduce((g, l) => g + l.len, 0);
    res.stats = {
      n: lines.length,
      ok: lines.filter((l) => l.state === "ok").length,
      err: errs.length,
      warn: warns.length,
      free: lines.filter((l) => l.state === "free").length,
      short: lines.filter((l) => l.state === "short").length,
      okFrac: okLen / useLen,
      ell: res.ellipses.length,
      ellOk: res.ellipses.filter((e) => e.state === "ok").length,
      ellErr: res.ellipses.filter((e) => e.state === "err").length,
    };
    // балл: доля длины линий без ошибок, минус точки схода не на горизонте и перекос
    let pen = res.issues.reduce((g, i) => g + (i.kind === "offhor" ? (i.sev === 2 ? 10 : 4) : i.kind === "vert3" ? 12 : i.kind === "lens" ? 4 : i.kind === "ellipse" ? (i.sev === 2 ? 6 : 2) : i.kind === "cube" || i.kind === "camera" ? (i.sev === 2 ? 12 : 4) : i.kind === "open" ? Math.min(20, 8 * i.lines.length) : 0), 0);
    // непроверенные линии (ни в одну точку схода и не ошибка — кривые, обрывки) тоже не «верно»: полбалла
    let freeLen = lines.filter((l) => l.state === "free").reduce((g, l) => g + l.len, 0);
    res.score = res.vps.length ? Math.max(0, Math.round(100 * (1 - (errLen + 0.25 * warnLen + 0.5 * freeLen) / useLen) - pen)) : null;
    freeLen >= 0.04 * useLen &&
      res.issues.push({
        sev: 1,
        kind: "unchecked",
        title: `${res.stats.free} ${plural(res.stats.free, "линия не проверена", "линии не проверены", "линий не проверено")}`,
        text: "Серые линии не удалось сравнить ни с одной точкой схода: это кривые, обрывки или линии, которые не идут ни в одну из найденных точек. Они не считаются верными и снижают балл. Если это рёбра — проверь, куда они должны сходиться.",
        lines: lines.filter((l) => l.state === "free").map((l) => l.id),
      });
    opt.boxes !== !1 && wholeBoxes(strokes, opt, res, raw.length);
    return (res.ms = zt() - t0), res;
  }
  // Коробки по отдельности — обычным разбором (если линий не слишком много).
  function wholeBoxes(strokes, opt, res, nRaw) {
    res.boxes = [];
    if (nRaw > (opt.maxBoxLines || 70)) return (res.boxSkipped = !0), res;
    try {
      let page = { w: opt.w || 1600, h: opt.h || 1e3 },
        v = te(strokes, { target: opt.cubes ? "cube" : "box", page, center: res.center, maxRetries: 2 });
      res.boxes = (v.boxes || [])
        .filter((b) => b.lineIds && b.lineIds.length >= 7)
        .map((b) => ({
          score: b.diag && b.diag.score ? b.diag.score.total : null,
          grade: b.diag && b.diag.score ? b.diag.score.grade : "",
          issues: (b.diag ? b.diag.issues : []).filter((i) => i.kind !== "loose").slice(0, 4).map((i) => ({ sev: i.sev, title: i.title })),
          all: (b.diag ? b.diag.issues : []).map((i) => ({ sev: i.sev, kind: i.kind, title: i.title, text: i.text })),
          // направления, где у коробки меньше трёх рёбер, и «проверка неполная» (линии в её области не стали рёбрами)
          few: b.diag && b.diag.families ? b.diag.families.filter((c) => c.n > 0 && c.n < 3).length : 0,
          partial: !!(b.diag && b.diag.score && b.diag.score.partial),
          segs: b.lineIds.map((i) => [v.lines[i].a, v.lines[i].b]),
          P: b.fits && b.fits.box ? b.fits.box.P : null,
          // как надо: правильная коробка (в режиме кубов — куб), подогнанная к рисунку
          fixP: b.fits ? ((opt.cubes ? b.fits.cube : b.fits.box) || b.fits.free || {}).P || null : null,
        }));
      let cx = (b) => b.segs.reduce((g, q) => g + q[0][0] + q[1][0], 0) / (2 * b.segs.length);
      res.boxes.sort((a, b) => cx(a) - cx(b));
    } catch (e) {
      res.boxError = String(e);
    }
    return res;
  }
  // ── Коробки целиком: камера по трём точкам схода и пропорции рёбер в пространстве ──
  // Три направления рёбер коробки перпендикулярны: три конечные точки схода дают остроугольный треугольник,
  // пересечение его высот — центр взгляда, отсюда фокусное расстояние. По камере ребро переводится в
  // пространство (глубина переносится по рёбрам от угла), и выходят длины рёбер с точностью до масштаба.
  // Тот же расчёт, что в прототипе proto/sketchcheck/boxes.py.
  const BOX_FAR = 20, // точка дальше 20 размеров предмета может считаться бесконечной
    BOX_OBTUSE = 98, // тупой угол треугольника точек схода больше этого — камеры нет
    BOX_CUBE = 1.35; // куб: отношение длин рёбер больше этого — «не куб»
  const v2 = {
    sub: (a, b) => [a[0] - b[0], a[1] - b[1]],
    add: (a, b) => [a[0] + b[0], a[1] + b[1]],
    mul: (a, k) => [a[0] * k, a[1] * k],
    dot: (a, b) => a[0] * b[0] + a[1] * b[1],
    len: (a) => Math.hypot(a[0], a[1]),
  };
  function solve2(M, y) {
    let det = M[0][0] * M[1][1] - M[0][1] * M[1][0];
    return Math.abs(det) < 1e-9 ? null : [(y[0] * M[1][1] - M[0][1] * y[1]) / det, (M[0][0] * y[1] - y[0] * M[1][0]) / det];
  }
  function boxCam(V, ctr, size, page) {
    let far = (v) => !v.pt || v2.len(v2.sub(v.pt, ctr)) > BOX_FAR * size;
    V.forEach((v) => (v._far = !v.pt));
    let r = boxCam1(V, ctr, page);
    if (!r.K && V.some((v) => v.pt && far(v))) {
      V.forEach((v) => (v._far = far(v)));
      let r2 = boxCam1(V, ctr, page);
      if (r2.K || !r.cam) return r2;
      V.forEach((v) => (v._far = !v.pt));
    }
    // треугольник чуть тупой (неточность руки): самая дальняя точка — почти на бесконечности
    if (!r.K && !r.cam && V.filter((v) => v.pt).length === 3) {
      let k = V.reduce((m, v, j) => (v2.len(v2.sub(v.pt, ctr)) > v2.len(v2.sub(V[m].pt, ctr)) ? j : m), 0);
      V.forEach((v, j) => (v._far = j === k));
      let r2 = boxCam1(V, ctr, page);
      if (r2.K) return r2;
      V.forEach((v) => (v._far = !v.pt));
    }
    return r;
  }
  function boxCam1(V, ctr, page) {
    let fin = V.filter((v) => !v._far).map((v) => v.pt),
      p,
      f2;
    if (fin.length === 3) {
      let [a, b, c] = fin,
        q = solve2([v2.sub(c, b), v2.sub(c, a)], [v2.dot(v2.sub(c, b), a), v2.dot(v2.sub(c, a), b)]);
      if (!q) return { K: null, cam: null };
      p = q;
      let dots = [-v2.dot(v2.sub(a, p), v2.sub(b, p)), -v2.dot(v2.sub(a, p), v2.sub(c, p)), -v2.dot(v2.sub(b, p), v2.sub(c, p))];
      if (Math.min(...dots) <= 0) {
        let ang = (x, y, z) => {
            let u = v2.sub(y, x),
              w = v2.sub(z, x);
            return (Math.acos(Math.max(-1, Math.min(1, v2.dot(u, w) / v2.len(u) / v2.len(w)))) * 180) / Math.PI;
          },
          mx = Math.max(ang(a, b, c), ang(b, a, c), ang(c, a, b));
        return { K: null, cam: mx > BOX_OBTUSE ? { why: "obtuse", angle: mx } : null };
      }
      f2 = dots[0];
    } else if (fin.length === 2) {
      // центр взгляда — на отрезке между точками, ближе всего к середине картинки; камеры нет,
      // только если вся картинка вне отрезка
      let [a, b] = fin,
        L = v2.len(v2.sub(b, a)),
        d = v2.mul(v2.sub(b, a), 1 / L),
        ts = page.corners.map((q) => v2.dot(v2.sub(q, a), d));
      if (!(Math.min(...ts) < L && Math.max(...ts) > 0)) return { K: null, cam: { why: "outside" } };
      let t = Math.max(0.1 * L, Math.min(0.9 * L, v2.dot(v2.sub(page.ctr, a), d)));
      p = v2.add(a, v2.mul(d, t));
      f2 = t * (L - t);
    } else return { K: null, cam: null };
    let f = Math.sqrt(f2);
    return { K: { f, p }, cam: { f, p } };
  }
  // однородная точка схода в «камерные» координаты и обратно: K·d, где d = K⁻¹·v / |K⁻¹·v|
  function boxW(v, K, ctr) {
    let vh = v.pt && !v._far ? [v.pt[0], v.pt[1], 1] : v.pt ? [...bt(v2.sub(v.pt, ctr)), 0] : [v.dir[0], v.dir[1], 0],
      d = [(vh[0] - K.p[0] * vh[2]) / K.f, (vh[1] - K.p[1] * vh[2]) / K.f, vh[2]],
      n = Math.hypot(...d);
    d = d.map((x) => x / n);
    let w = [K.f * d[0] + K.p[0] * d[2], K.f * d[1] + K.p[1] * d[2], d[2]];
    return (w.d = d), w;
  }
  function boxEdgeLengths(Ls, groups, V, K, size, ctr) {
    let W = V.map((v) => boxW(v, K, ctr)),
      tol = 0.08 * size,
      cl = [];
    groups.forEach((g, f) =>
      g.forEach((i) =>
        [Ls[i].a, Ls[i].b].forEach((p) => {
          let c = cl.find((c) => v2.len(v2.sub(v2.mul(c.s, 1 / c.n), p)) < tol);
          c ? ((c.s = v2.add(c.s, p)), c.n++, c.f.add(f)) : cl.push({ s: [...p], n: 1, f: new Set([f]) });
        }),
      ),
    );
    let C = cl.map((c) => v2.mul(c.s, 1 / c.n)),
      corner = cl.map((c) => c.f.size >= 2),
      near = (p) => {
        let j = -1,
          bd = Infinity;
        C.forEach((c, k) => {
          let d = v2.len(v2.sub(c, p));
          d < bd && ((bd = d), (j = k));
        });
        return bd < tol && corner[j] ? j : -1;
      },
      edges = [];
    groups.forEach((g, f) =>
      g.forEach((i) => {
        // обрывок штриха — не ребро от угла до угла
        if (Ls[i].len < 2.5 * tol) return;
        let a = near(Ls[i].a),
          b = near(Ls[i].b);
        a >= 0 && b >= 0 && a !== b && edges.push([a, b, f]);
      }),
    );
    if (!edges.length) return null;
    let deg = new Map();
    edges.forEach(([a, b, f]) => [a, b].forEach((x) => (deg.has(x) || deg.set(x, new Set()), deg.get(x).add(f))));
    let cnt = (c) => edges.filter((e) => e[0] === c || e[1] === c).length,
      root = [...deg.keys()].reduce((r, c) => (deg.get(c).size > deg.get(r).size || (deg.get(c).size === deg.get(r).size && cnt(c) > cnt(r)) ? c : r)),
      depth = new Map([[root, 1]]),
      out = [[], [], []],
      sgn = [0, 0, 0],
      queue = [root],
      seen = new Set();
    while (queue.length) {
      let c0 = queue.shift();
      edges.forEach(([a, b, f], k) => {
        if ((a !== c0 && b !== c0) || seen.has(k)) return;
        seen.add(k);
        let o = a === c0 ? b : a,
          w = W[f],
          z0 = depth.get(c0),
          ci = C[o],
          q = [w[0] - ci[0] * w[2], w[1] - ci[1] * w[2]],
          t = v2.dot(v2.mul(v2.sub(ci, C[c0]), z0), q) / v2.dot(q, q);
        c0 === root && sgn[f] === 0 && (sgn[f] = Math.sign(t) || 1);
        out[f].push(Math.abs(t));
        depth.has(o) || (depth.set(o, z0 + t * w[2]), queue.push(o));
      });
    }
    return { len: out, corners: C.filter((_, k) => corner[k]), root: C[root], sgn, W };
  }
  // ровно три точки схода на предмет: кучки по направлению → уточнение точек и переразбивка линий
  function eig3min(M) {
    // собственный вектор наименьшего собственного числа симметричной 3×3 (Якоби)
    let A = M.map((r) => r.slice()),
      Vv = [
        [1, 0, 0],
        [0, 1, 0],
        [0, 0, 1],
      ];
    for (let sweep = 0; sweep < 30; sweep++) {
      let off = Math.abs(A[0][1]) + Math.abs(A[0][2]) + Math.abs(A[1][2]);
      if (off < 1e-14) break;
      for (let [p, q] of [
        [0, 1],
        [0, 2],
        [1, 2],
      ]) {
        if (Math.abs(A[p][q]) < 1e-18) continue;
        let th = (A[q][q] - A[p][p]) / (2 * A[p][q]),
          t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)),
          c = 1 / Math.sqrt(t * t + 1),
          s = t * c;
        for (let k = 0; k < 3; k++) {
          let akp = A[k][p],
            akq = A[k][q];
          A[k][p] = c * akp - s * akq;
          A[k][q] = s * akp + c * akq;
        }
        for (let k = 0; k < 3; k++) {
          let apk = A[p][k],
            aqk = A[q][k];
          A[p][k] = c * apk - s * aqk;
          A[q][k] = s * apk + c * aqk;
        }
        for (let k = 0; k < 3; k++) {
          let vkp = Vv[k][p],
            vkq = Vv[k][q];
          Vv[k][p] = c * vkp - s * vkq;
          Vv[k][q] = s * vkp + c * vkq;
        }
      }
    }
    let j = [0, 1, 2].reduce((m, k) => (A[k][k] < A[m][m] ? k : m), 0);
    return [Vv[0][j], Vv[1][j], Vv[2][j]];
  }
  function boxVpFit(N, w, idx) {
    let M = [
      [0, 0, 0],
      [0, 0, 0],
      [0, 0, 0],
    ];
    for (let j of idx) {
      let [ax, ay, bx, by] = N[j],
        l = [ay - by, bx - ax, ax * by - ay * bx],
        n = Math.hypot(l[0], l[1]) || 1;
      l = l.map((x) => x / n);
      for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) M[r][c] += w[j] * l[r] * l[c];
    }
    return eig3min(M);
  }
  function boxSinTo(seg, v) {
    let [ax, ay, bx, by] = seg,
      d = bt([bx - ax, by - ay]),
      m = [(ax + bx) / 2, (ay + by) / 2],
      sg = Math.sign(v[2] || 1),
      u = [(v[0] - m[0] * v[2]) * sg, (v[1] - m[1] * v[2]) * sg],
      n = Math.hypot(u[0], u[1]) || 1e-12;
    return Math.abs(d[0] * (u[1] / n) - d[1] * (u[0] / n));
  }
  function boxFitThree(Ls, ids) {
    if (ids.length < 6) return null;
    let P = ids.flatMap((i) => [Ls[i].a, Ls[i].b]),
      mn = [Math.min(...P.map((p) => p[0])), Math.min(...P.map((p) => p[1]))],
      mx = [Math.max(...P.map((p) => p[0])), Math.max(...P.map((p) => p[1]))],
      c = P.reduce((g, p) => v2.add(g, p), [0, 0]).map((x) => x / P.length),
      sc = Math.max(mx[0] - mn[0], mx[1] - mn[1]) / 2 || 1,
      N = ids.map((i) => [(Ls[i].a[0] - c[0]) / sc, (Ls[i].a[1] - c[1]) / sc, (Ls[i].b[0] - c[0]) / sc, (Ls[i].b[1] - c[1]) / sc]),
      w = ids.map((i) => Ls[i].len),
      X = N.map(([ax, ay, bx, by]) => {
        let th = Math.atan2(by - ay, bx - ax);
        return [Math.cos(2 * th), Math.sin(2 * th)];
      }),
      rnd = (() => {
        let s = 12345;
        return () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648);
      })(),
      choose = (p) => {
        let tot = p.reduce((g, x) => g + x, 0),
          r = rnd() * tot;
        for (let k = 0; k < p.length; k++) if ((r -= p[k]) <= 0) return k;
        return p.length - 1;
      },
      d2 = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2,
      best = null;
    for (let tr = 0; tr < 12; tr++) {
      let cen = [X[choose(w)]];
      for (let k = 0; k < 2; k++) {
        let dd = X.map((x, j) => Math.min(...cen.map((q) => d2(x, q))) * w[j]);
        cen.push(dd.some((x) => x > 0) ? X[choose(dd)] : X[0]);
      }
      let lab = X.map((x) => [0, 1, 2].reduce((m, k) => (d2(x, cen[k]) < d2(x, cen[m]) ? k : m), 0)),
        small = () => [0, 1, 2].some((k) => lab.filter((x) => x === k).length < 2),
        fitV = () => [0, 1, 2].map((k) => boxVpFit(N, w, lab.map((x, j) => (x === k ? j : -1)).filter((j) => j >= 0)));
      for (let it = 0; it < 15 && !small(); it++) {
        let V = fitV(),
          nl = N.map((s) => [0, 1, 2].reduce((m, k) => (boxSinTo(s, V[k]) < boxSinTo(s, V[m]) ? k : m), 0));
        if (nl.every((x, j) => x === lab[j])) break;
        lab = nl;
      }
      if (small()) continue;
      let V = fitV(),
        err = N.map((s) => Math.min(...V.map((v) => boxSinTo(s, v)))),
        cost = err.reduce((g, e, j) => g + w[j] * e * e, 0);
      (!best || cost < best.cost) && (best = { cost, lab: lab.slice(), V, err });
    }
    if (!best) return null;
    let lim = Math.sin((10 * Math.PI) / 180),
      groups = [0, 1, 2].map((k) => ids.filter((_, j) => best.lab[j] === k && best.err[j] < lim)),
      V = best.V.map((v) =>
        Math.abs(v[2]) * 1e4 < Math.hypot(v[0], v[1]) ? { pt: null, dir: bt([v[0], v[1]]) } : { pt: [(v[0] / v[2]) * sc + c[0], (v[1] / v[2]) * sc + c[1]], dir: null },
      );
    return { groups, V };
  }
  // точка схода по линиям ids (в px): конечная точка или направление
  function boxVpOf(Ls, ids) {
    let P = ids.flatMap((i) => [Ls[i].a, Ls[i].b]),
      c = P.reduce((g, p) => v2.add(g, p), [0, 0]).map((x) => x / P.length),
      sc = Math.max(...P.map((p) => Math.max(Math.abs(p[0] - c[0]), Math.abs(p[1] - c[1])))) || 1,
      N = ids.map((i) => [(Ls[i].a[0] - c[0]) / sc, (Ls[i].a[1] - c[1]) / sc, (Ls[i].b[0] - c[0]) / sc, (Ls[i].b[1] - c[1]) / sc]),
      v = boxVpFit(
        N,
        ids.map((i) => Ls[i].len),
        N.map((_, j) => j),
      );
    return Math.abs(v[2]) * 1e4 < Math.hypot(v[0], v[1]) ? { pt: null, dir: bt([v[0], v[1]]) } : { pt: [(v[0] / v[2]) * sc + c[0], (v[1] / v[2]) * sc + c[1]], dir: null };
  }
  // штрихи одного направления на одной прямой — одно ребро (поперёк ближе 3% предмета, промежуток до 25%)
  function boxJoinEdges(Ls, group, size) {
    let segs = group.map((i) => ({ a: Ls[i].a.slice(), b: Ls[i].b.slice() })).sort((p, q) => v2.len(v2.sub(q.b, q.a)) - v2.len(v2.sub(p.b, p.a))),
      out = [];
    for (let q of segs) {
      let host = out.find((e) => {
        let L = v2.len(v2.sub(e.b, e.a)),
          u = v2.mul(v2.sub(e.b, e.a), 1 / L),
          n = [-u[1], u[0]];
        if (Math.max(Math.abs(v2.dot(v2.sub(q.a, e.a), n)), Math.abs(v2.dot(v2.sub(q.b, e.a), n))) > 0.03 * size) return !1;
        let t = [v2.dot(v2.sub(q.a, e.a), u), v2.dot(v2.sub(q.b, e.a), u)].sort((x, y) => x - y);
        if (t[0] - L > 0.25 * size || -t[1] > 0.25 * size) return !1;
        let lo = Math.min(0, t[0]),
          hi = Math.max(L, t[1]),
          a0 = e.a;
        e.a = v2.add(a0, v2.mul(u, lo));
        e.b = v2.add(a0, v2.mul(u, hi));
        return !0;
      });
      host || out.push(q);
    }
    return out.map((e) => ({ a: e.a, b: e.b, len: v2.len(v2.sub(e.b, e.a)) }));
  }
  // куски рисунка, чьи рамки перекрываются или почти касаются, — один предмет (набросок рвёт линии)
  function boxObjects(Ls, ids) {
    let comps = new Map();
    ids.forEach((i) => (comps.has(Ls[i].comp) ? comps.get(Ls[i].comp).push(i) : comps.set(Ls[i].comp, [i])));
    let bb = [...comps.values()].map((m) => {
      let P = m.flatMap((i) => [Ls[i].a, Ls[i].b]);
      return { lo: [Math.min(...P.map((p) => p[0])), Math.min(...P.map((p) => p[1]))], hi: [Math.max(...P.map((p) => p[0])), Math.max(...P.map((p) => p[1]))], m };
    });
    for (let merged = !0; merged; ) {
      merged = !1;
      outer: for (let x = 0; x < bb.length; x++)
        for (let y = x + 1; y < bb.length; y++) {
          let A = bb[x],
            B = bb[y],
            g = 0.08 * Math.max(v2.len(v2.sub(A.hi, A.lo)), v2.len(v2.sub(B.hi, B.lo)));
          if (Math.max(A.lo[0], B.lo[0]) - Math.min(A.hi[0], B.hi[0]) <= g && Math.max(A.lo[1], B.lo[1]) - Math.min(A.hi[1], B.hi[1]) <= g) {
            bb[x] = { lo: [Math.min(A.lo[0], B.lo[0]), Math.min(A.lo[1], B.lo[1])], hi: [Math.max(A.hi[0], B.hi[0]), Math.max(A.hi[1], B.hi[1])], m: [...A.m, ...B.m] };
            bb.splice(y, 1);
            merged = !0;
            break outer;
          }
        }
    }
    return bb.map((b) => b.m);
  }
  const fmtRatio = (r) =>
    r
      .slice()
      .sort((a, b) => a - b)
      .map((x) => x.toFixed(1).replace(".", ","))
      .join(" : ");
  function boxOne(cand, page, cubes) {
    let { Ls, all, groups, V0, vps, fit3 } = cand,
      ids = groups.flat(),
      tot = all.reduce((g, i) => g + Ls[i].len, 0);
    if (!ids.length || ids.reduce((g, i) => g + Ls[i].len, 0) < 0.85 * tot || Math.min(...groups.map((g) => g.length)) < 3) return null;
    let P = ids.flatMap((i) => [Ls[i].a, Ls[i].b]),
      lo = [Math.min(...P.map((p) => p[0])), Math.min(...P.map((p) => p[1]))],
      hi = [Math.max(...P.map((p) => p[0])), Math.max(...P.map((p) => p[1]))],
      size = v2.len(v2.sub(hi, lo)),
      ctr = v2.mul(v2.add(lo, hi), 0.5),
      V = V0.map((v) => ({ pt: v.pt, dir: v.dir })),
      { K, cam } = boxCam(V, ctr, size, page),
      // точка схода по трём коротким рёбрам неточна: ошибки — только когда нарисованы все рёбра (≥ 4)
      full = Math.min(...groups.map((g) => g.length)) >= 4,
      box = { bbox: [lo, hi], vps, fit3, full, pts: V0.map((v) => v.pt), cam, lines: fit3 ? cand.src : ids, state: "" },
      issues = [];
    if (!K) {
      if (full && cam) {
        box.state = "err";
        issues.push(
          cam.why === "obtuse"
            ? { sev: 2, kind: "camera", title: `Точки схода коробки не дают прямых углов`, text: `Рёбра коробки идут в три точки схода, но треугольник из них тупой (угол ${Math.round(cam.angle)}°). Три взаимно перпендикулярных направления так не сходятся ни при какой точке зрения: какое-то семейство рёбер сходится не туда.` }
            : { sev: 2, kind: "camera", title: "Коробка не между точками схода", text: "При двух точках схода центр взгляда лежит между ними; здесь весь рисунок оказался в стороне — так коробку не увидеть." },
        );
      }
      return { box, issues };
    }
    let el = boxEdgeLengths(Ls, groups, V, K, size, ctr);
    if (!el || el.len.some((x) => !x.length)) return { box, issues };
    let med = el.len.map((x) => {
        let s = x.slice().sort((a, b) => a - b),
          n = s.length;
        return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
      }),
      mn = Math.min(...med),
      ratio = med.map((m) => m / mn),
      multi = el.len.filter((x) => x.length >= 2),
      spread = multi.length ? Math.max(...multi.map((x) => (Math.min(...x) > 0 ? Math.max(...x) / Math.min(...x) : 9))) : 1,
      txt = fmtRatio(ratio);
    Object.assign(box, { ratio, spread, corners: el.corners, state: "ok" });
    // как надо: куб с равными рёбрами (средняя из трёх длин) при той же камере, от того же ближнего угла
    if (cubes && el.sgn.every((x) => x)) {
      let Lc = med.slice().sort((a, b) => a - b)[1],
        X0 = [(el.root[0] - K.p[0]) / K.f, (el.root[1] - K.p[1]) / K.f, 1],
        Pc = [...Array(8).keys()].map((m) => {
          let X = X0.slice();
          for (let f = 0; f < 3; f++) if (m & (1 << f)) for (let k = 0; k < 3; k++) X[k] += el.sgn[f] * Lc * el.W[f].d[k];
          return X[2] > 1e-6 ? [(K.f * X[0]) / X[2] + K.p[0], (K.f * X[1]) / X[2] + K.p[1]] : null;
        });
      Pc.every(Boolean) && (box.fix = { P: Pc, E: [...Array(8).keys()].flatMap((m) => [0, 1, 2].filter((f) => !(m & (1 << f))).map((f) => [m, m | (1 << f)])) });
    }
    if (cubes && full && Math.max(...ratio) > BOX_CUBE) {
      box.state = "err";
      issues.push({ sev: 2, kind: "cube", title: `Не куб: рёбра ${txt}`, text: `Если восстановить камеру по точкам схода и перевести рёбра в пространство, их длины относятся как ${txt}. У куба все рёбра равны — какое-то направление вытянуто или сжато.${box.fix ? " Зелёный пунктир — куб с равными рёбрами при той же камере, от того же ближнего угла." : ""}` });
    } else if (cubes && Math.max(...ratio) > BOX_CUBE) {
      box.state = "warn";
      issues.push({ sev: 1, kind: "cube", title: `Похоже, не куб: рёбра ${txt}`, text: "Нашлись не все рёбра, поэтому мерка неточна." });
    } else issues.push({ sev: 0, kind: "prop", title: `Пропорции коробки ${txt}`, text: "Длины рёбер в пространстве, восстановленные по точкам схода." });
    // ребро, частично закрытое другим предметом, тоже выходит короче — заметка, не ошибка
    spread > 1.6 && issues.push({ sev: 1, kind: "uneven", title: `Параллельные рёбра коробки разной длины (до ${spread.toFixed(1).replace(".", ",")} раза)`, text: "У коробки параллельные рёбра равны; здесь по перспективе они вышли разной длины." });
    return { box, issues };
  }
  function boxFits(res, opt) {
    let Ls = res.lines,
      P = Ls.flatMap((l) => [l.a, l.b]);
    if (!P.length) return [];
    let lo = [Math.min(...P.map((p) => p[0])), Math.min(...P.map((p) => p[1]))],
      hi = [Math.max(...P.map((p) => p[0])), Math.max(...P.map((p) => p[1]))],
      page = { ctr: v2.mul(v2.add(lo, hi), 0.5), corners: [lo, hi, [lo[0], hi[1]], [hi[0], lo[1]]] },
      used = Ls.filter((l) => l.state !== "short" && l.state !== "ell").map((l) => l.id),
      cands = [],
      objs = new Map();
    // обычный путь: семейства — точки схода общего разбора внутри предмета
    used.forEach((i) => {
      let c = Ls[i].comp;
      objs.has(c) || objs.set(c, new Map());
      let m = objs.get(c);
      m.has(Ls[i].vp) ? m.get(Ls[i].vp).push(i) : m.set(Ls[i].vp, [i]);
    });
    for (let fam of objs.values()) {
      let all = [...fam.values()].flat(),
        ks = [...fam.keys()].filter((k) => k >= 0 && fam.get(k).length >= 2);
      // одна коробка: 12 рёбер, повторы штриха и пунктир — не больше 24 линий
      if (ks.length < 3 || all.length > 24) continue;
      ks.sort((x, y) => fam.get(y).reduce((g, i) => g + Ls[i].len, 0) - fam.get(x).reduce((g, i) => g + Ls[i].len, 0));
      ks = ks.slice(0, 3);
      // точки схода — заново по рёбрам самой коробки: общая точка рисунка тянется линиями других предметов
      // у недостающей точки (рёбра направления не сходятся) — она сама: по разбегающимся рёбрам точку не найти
      let V0 = ks.map((k) => (res.vps[k] && res.vps[k].implied ? { pt: res.vps[k].pt, dir: res.vps[k].dir } : boxVpOf(Ls, fam.get(k))));
      cands.push({ Ls, all, groups: ks.map((k) => fam.get(k)), V0, vps: ks, fit3: !1, area: null });
    }
    // режим кубов: ровно три точки схода на предмет, штрихи ребра сшиты (для предметов, которые обычный путь не взял)
    if (opt.cubes)
      for (let m of boxObjects(Ls, used)) {
        let Q = m.flatMap((i) => [Ls[i].a, Ls[i].b]),
          size = Math.hypot(Math.max(...Q.map((p) => p[0])) - Math.min(...Q.map((p) => p[0])), Math.max(...Q.map((p) => p[1])) - Math.min(...Q.map((p) => p[1]))),
          big = m.filter((i) => Ls[i].len >= 0.06 * size);
        if (big.length > 60) continue;
        let fit = boxFitThree(Ls, big);
        if (!fit) continue;
        let L2 = [],
          g2 = fit.groups.map((g) => {
            let j = boxJoinEdges(Ls, g, size),
              ids = j.map((_, k) => L2.length + k);
            L2.push(...j);
            return ids;
          });
        big.filter((i) => !fit.groups.some((g) => g.includes(i))).forEach((i) => L2.push({ a: Ls[i].a, b: Ls[i].b, len: Ls[i].len }));
        cands.push({ Ls: L2, all: L2.map((_, k) => k), groups: g2, V0: fit.V, vps: [], fit3: !0, area: new Set(m), src: big });
      }
    let done = cands.map((c) => ({ c, r: boxOne(c, page, !!opt.cubes) })).filter((x) => x.r),
      reg = done.filter((x) => !x.c.fit3),
      chosen = [];
    // на предмет: обычный путь, если он нашёл коробку полностью; иначе подбор трёх точек
    done
      .filter((x) => x.c.fit3)
      .forEach((x) => {
        let over = reg.filter((y) => y.c.all.some((i) => x.c.area.has(i)));
        if (!over.length || (x.r.box.full && !over.some((y) => y.r.box.full))) {
          chosen.push(x.r);
          reg = reg.filter((y) => !over.includes(y));
        }
      });
    chosen = [...reg.map((y) => y.r), ...chosen];
    let out = [];
    chosen.forEach(({ box, issues }) => {
      box.i = out.length;
      out.push(box);
      issues.forEach((it) => res.issues.push({ ...it, box: box.i, lines: box.lines }));
    });
    return out;
  }
  function plural(n, one, few, many) {
    let a = n % 10,
      b = n % 100;
    return a === 1 && b !== 11 ? one : a >= 2 && a <= 4 && (b < 12 || b > 14) ? few : many;
  }
  self.__internals = { diag: Kt, buildGraph: Dt, cutCandidates, analyzeSegs, parseQuality, analyze: te, segment: Ft, mergeLines: Tt, fit: H, fitConstrained: Zt, analyzeWhole, fitEllipse, cylinderEllipses, inkDistance, ellScorer };
  self.onmessage = (t) => {
    let { id: e, strokes: n, opt: r, truth: a } = t.data;
    try {
      if (r && r.whole) {
        // сначала общий разбор (быстро), потом коробки по отдельности
        let res = analyzeWhole(n, { ...r, boxes: !1 });
        if (r.boxes === !1) return void self.postMessage({ id: e, result: res });
        self.postMessage({ id: e, result: res, partial: !0 });
        let t1 = zt();
        wholeBoxes(n, r, res, res.nRaw);
        return (res.boxMs = zt() - t1), void self.postMessage({ id: e, result: res });
      }
      let onPartial = (v) => self.postMessage({ id: e, result: ke(v, a), partial: !0 });
      self.postMessage({ id: e, result: ne(n, { ...r, onPartial }, a) });
    } catch (o) {
      self.postMessage({ id: e, error: String((o && o.stack) || o) });
    }
  };
})();

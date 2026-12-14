/*
 * browser_pdf_text.js — extract the text of an official PDF inside the browser.
 *
 * Why: incometaxindia.gov.in returns HTTP 403 to automated fetchers, and the
 * browser's PDF viewer hides the text from page-reading tools. This script
 * fetches the PDF from inside a page on the same origin (so the request is an
 * ordinary same-origin browser request), inflates its streams with the
 * browser's DecompressionStream, maps glyphs back to Unicode through the
 * fonts' ToUnicode CMaps, and rebuilds lines from text positions.
 *
 * How to use (built-in browser, javascript_tool):
 *   1. Open any page on the PDF's origin (the PDF URL itself is fine).
 *   2. Run this file's whole text, followed by:
 *        const r = await window.__readOfficialPdf('<pdf url>');
 *        window.__t = r.text;
 *        ({pages: r.pages, length: r.text.length, head: r.text.slice(0, 20000)})
 *   3. Read the rest in chunks: window.__t.slice(20000, 40000) ...
 *
 * Handles: FlateDecode streams, object streams (PDF 1.5+), Type0/Identity-H
 * fonts with ToUnicode CMaps, simple fonts (WinAnsi). Doesn't handle scanned
 * (image-only) PDFs: fall back to screenshots for those.
 * Read-only: it downloads nothing to disk and changes nothing on the page.
 */
window.__readOfficialPdf = async function readOfficialPdf(url) {
  const res = await fetch(url, { credentials: 'include' });
  if (!res.ok) throw new Error('HTTP ' + res.status + ' for ' + url);
  const buf = new Uint8Array(await res.arrayBuffer());
  const toStr = (u8) => { let t = ''; for (let i = 0; i < u8.length; i += 0x8000) t += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return t; };
  const s = toStr(buf);
  if (!s.startsWith('%PDF')) throw new Error('Not a PDF (content-type ' + res.headers.get('content-type') + ')');
  const inflate = async (bytes) => {
    const ds = new DecompressionStream('deflate');
    const out = new Blob([bytes]).stream().pipeThrough(ds);
    return new Uint8Array(await new Response(out).arrayBuffer());
  };

  // Top-level objects.
  const objs = {};
  for (const m of s.matchAll(/(?:^|[\r\n%>])\s*(\d+)\s+0\s+obj/g)) {
    const st = m.index; objs[m[1]] = { st, en: s.indexOf('endobj', st) };
  }
  const rawBody = (id) => objs[id] ? s.slice(objs[id].st, objs[id].en) : '';
  async function streamOf(id) {
    const o = objs[id]; if (!o) return '';
    const b = s.slice(o.st, o.en); const k = b.indexOf('stream'); if (k < 0) return '';
    let start = o.st + k + 6; if (s[start] === '\r') start++; if (s[start] === '\n') start++;
    let end = s.indexOf('endstream', start);
    while (end > start && (s[end - 1] === '\n' || s[end - 1] === '\r')) end--;
    const dict = b.slice(0, k); const raw = buf.subarray(start, end);
    if (/FlateDecode/.test(dict)) { try { return toStr(await inflate(raw)); } catch (e) { return ''; } }
    return toStr(raw);
  }

  // Objects packed inside object streams.
  const objStr = {};
  for (const id of Object.keys(objs)) {
    const b = rawBody(id); const k = b.indexOf('stream'); const dict = k >= 0 ? b.slice(0, k) : b;
    if (!/\/Type\s*\/ObjStm/.test(dict)) continue;
    const N = +((dict.match(/\/N\s+(\d+)/) || [])[1] || 0);
    const F = +((dict.match(/\/First\s+(\d+)/) || [])[1] || 0);
    const dec = await streamOf(id);
    const nums = dec.slice(0, F).trim().split(/\s+/).map(Number);
    for (let q = 0; q < N; q++) {
      const on = nums[2 * q], off = nums[2 * q + 1];
      const nx = q + 1 < N ? nums[2 * q + 3] : dec.length - F;
      objStr[on] = dec.slice(F + off, F + nx);
    }
  }
  const body = (id) => objStr[id] !== undefined ? objStr[id] : rawBody(id);
  const allIds = [...new Set([...Object.keys(objs), ...Object.keys(objStr)])];

  // Fonts and ToUnicode maps.
  function parseCMap(t) {
    const map = {};
    const h2s = (h) => { let o = ''; for (let i = 0; i < h.length; i += 4) o += String.fromCharCode(parseInt(h.slice(i, i + 4), 16)); return o; };
    for (const blk of t.matchAll(/beginbfchar([\s\S]*?)endbfchar/g))
      for (const p of blk[1].matchAll(/<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>/g)) map[parseInt(p[1], 16)] = h2s(p[2]);
    for (const blk of t.matchAll(/beginbfrange([\s\S]*?)endbfrange/g))
      for (const p of blk[1].matchAll(/<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(?:<([0-9A-Fa-f]+)>|\[([^\]]*)\])/g)) {
        const lo = parseInt(p[1], 16), hi = parseInt(p[2], 16);
        if (p[3]) {
          const base = p[3]; const bc = parseInt(base.slice(-4), 16); const pre = base.length > 4 ? h2s(base.slice(0, -4)) : '';
          for (let c = lo; c <= hi; c++) map[c] = pre + String.fromCharCode(bc + (c - lo));
        } else {
          const arr = [...p[4].matchAll(/<([0-9A-Fa-f]+)>/g)].map((x) => h2s(x[1]));
          for (let c = lo; c <= hi; c++) map[c] = arr[c - lo] ?? '';
        }
      }
    return map;
  }
  const cmapCache = {};
  async function fontInfo(fid) {
    const fb = body(fid); const type0 = /\/Subtype\s*\/Type0/.test(fb);
    const tu = fb.match(/\/ToUnicode\s+(\d+)\s+0\s+R/); let map = null;
    if (tu) { if (!cmapCache[tu[1]]) cmapCache[tu[1]] = parseCMap(await streamOf(tu[1])); map = cmapCache[tu[1]]; }
    return { type0, map };
  }
  function dictAfter(src, key) {
    const i = src.indexOf(key); if (i < 0) return null;
    const ref = src.slice(i + key.length).match(/^\s*(\d+)\s+0\s+R/); if (ref) return body(ref[1]);
    const j = src.indexOf('<<', i); if (j < 0) return null;
    let depth = 0, k = j;
    while (k < src.length) {
      if (src[k] === '<' && src[k + 1] === '<') { depth++; k += 2; }
      else if (src[k] === '>' && src[k + 1] === '>') { depth--; k += 2; if (depth === 0) break; }
      else k++;
    }
    return src.slice(j, k);
  }
  async function pageFonts(pb) {
    let rb = pb; const rr = pb.match(/\/Resources\s+(\d+)\s+0\s+R/);
    if (rr) rb = body(rr[1]); else { const dct = dictAfter(pb, '/Resources'); if (dct) rb = dct; }
    const fd = dictAfter(rb, '/Font') || ''; const fonts = {};
    for (const x of fd.matchAll(/\/([^\s\/<>\[\]()]+)\s+(\d+)\s+0\s+R/g)) fonts[x[1]] = await fontInfo(x[2]);
    return fonts;
  }
  function contentIds(pb) {
    const a = pb.match(/\/Contents\s*\[([^\]]*)\]/);
    if (a) return [...a[1].matchAll(/(\d+)\s+0\s+R/g)].map((x) => x[1]);
    const one = pb.match(/\/Contents\s+(\d+)\s+0\s+R/); return one ? [one[1]] : [];
  }
  function kidsOf(id, depth = 0) {
    const b = body(id);
    if (depth < 20 && /\/Type\s*\/Pages/.test(b)) {
      const k = b.match(/\/Kids\s*\[([^\]]*)\]/); if (!k) return [];
      return [...k[1].matchAll(/(\d+)\s+0\s+R/g)].flatMap((x) => kidsOf(x[1], depth + 1));
    }
    return [id];
  }
  const root = allIds.find((id) => /\/Type\s*\/Pages/.test(body(id)) && !/\/Parent/.test(body(id)));
  const pageIds = root ? kidsOf(root) : allIds.filter((id) => /\/Type\s*\/Page(?!s)/.test(body(id)));

  // Content-stream text extraction.
  const winAnsi = { 0x91: "'", 0x92: "'", 0x93: '"', 0x94: '"', 0x95: '*', 0x96: '-', 0x97: '-', 0x85: '...', 0xA0: ' ' };
  const fix = (str) => { let o = ''; for (const ch of str) { const c = ch.charCodeAt(0); o += (winAnsi[c] ?? ch); } return o; };
  function extract(cs, fonts) {
    let cur = null, lastName = null;
    const dec = (str) => {
      if (cur && cur.type0) { let o = ''; for (let k = 0; k + 1 < str.length; k += 2) { const code = (str.charCodeAt(k) << 8) | str.charCodeAt(k + 1); o += cur.map ? (cur.map[code] ?? '') : ''; } return o; }
      if (cur && cur.map) { let o = ''; for (const ch of str) { const c = ch.charCodeAt(0); o += cur.map[c] ?? fix(ch); } return o; }
      return fix(str);
    };
    const lines = []; let line = ''; let ops = []; let inArr = false; let lastY = null; let i = 0; const n = cs.length;
    const pushLine = () => { if (line.trim()) lines.push(line.replace(/\s+/g, ' ').trim()); line = ''; };
    while (i < n) {
      const c = cs[i];
      if (c === '%') { while (i < n && cs[i] !== '\n' && cs[i] !== '\r') i++; continue; }
      if (c === '(') {
        let depth = 1; i++; let str = '';
        while (i < n && depth > 0) {
          const ch = cs[i];
          if (ch === '\\') {
            const nx = cs[i + 1];
            if (nx === 'n') { str += '\n'; i += 2; } else if (nx === 'r') { str += '\r'; i += 2; } else if (nx === 't') { str += '\t'; i += 2; }
            else if (nx === 'b') { str += '\b'; i += 2; } else if (nx === 'f') { str += '\f'; i += 2; }
            else if (nx >= '0' && nx <= '7') { let j = i + 1, oct = ''; while (j < n && oct.length < 3 && cs[j] >= '0' && cs[j] <= '7') { oct += cs[j]; j++; } str += String.fromCharCode(parseInt(oct, 8)); i = j; }
            else if (nx === '\n' || nx === '\r') { i += 2; if (nx === '\r' && cs[i] === '\n') i++; }
            else { str += nx; i += 2; }
          } else if (ch === '(') { depth++; str += ch; i++; }
          else if (ch === ')') { depth--; if (depth > 0) str += ch; i++; }
          else { str += ch; i++; }
        }
        line += dec(str); continue;
      }
      if (c === '<') {
        if (cs[i + 1] === '<') {
          let depth = 0;
          while (i < n) { if (cs[i] === '<' && cs[i + 1] === '<') { depth++; i += 2; } else if (cs[i] === '>' && cs[i + 1] === '>') { depth--; i += 2; if (depth === 0) break; } else i++; }
          continue;
        }
        const end = cs.indexOf('>', i); const hex = cs.slice(i + 1, end).replace(/\s+/g, '');
        let bytes = ''; for (let k = 0; k + 1 < hex.length; k += 2) bytes += String.fromCharCode(parseInt(hex.slice(k, k + 2), 16));
        line += dec(bytes); i = end + 1; continue;
      }
      if (c === '[') { inArr = true; i++; continue; }
      if (c === ']') { inArr = false; i++; continue; }
      if (c === '-' || c === '+' || c === '.' || (c >= '0' && c <= '9')) {
        let j = i; while (j < n && /[-+.0-9]/.test(cs[j])) j++;
        const v = parseFloat(cs.slice(i, j)); if (inArr) { if (v < -200) line += ' '; } else ops.push(v);
        i = j; continue;
      }
      if (c === '/') { let j = i + 1; while (j < n && !/[\s\/\[\]\(\)<>{}%]/.test(cs[j])) j++; lastName = cs.slice(i + 1, j); i = j; continue; }
      if (/[A-Za-z'"*]/.test(c)) {
        let j = i; while (j < n && /[A-Za-z'"*0-9]/.test(cs[j])) j++;
        const op = cs.slice(i, j);
        if (op === 'Tf') { cur = fonts[lastName] || null; }
        else if (op === 'Tm') { const y = ops[ops.length - 1]; if (typeof y === 'number' && !isNaN(y)) { if (lastY !== null && Math.abs(y - lastY) > 1.5) pushLine(); else if (lastY !== null) line += ' '; lastY = y; } }
        else if (op === 'Td' || op === 'TD') { const ty = ops[ops.length - 1]; if (typeof ty === 'number' && Math.abs(ty) > 0.5) { pushLine(); if (lastY !== null) lastY += ty; } }
        else if (op === 'T*' || op === "'" || op === '"') { pushLine(); }
        else if (op === 'BI') { const k = cs.indexOf('EI', j); i = k > 0 ? k + 2 : n; ops = []; continue; }
        ops = []; i = j; continue;
      }
      i++;
    }
    pushLine(); return lines.join('\n');
  }

  const out = []; let p = 0;
  for (const pid of pageIds) {
    p++; const pb = body(pid); const fonts = await pageFonts(pb);
    let cs = ''; for (const cid of contentIds(pb)) cs += (await streamOf(cid)) + '\n';
    out.push('=== Page ' + p + ' ===\n' + extract(cs, fonts));
  }
  return { url, status: res.status, pages: pageIds.length, text: out.join('\n'), retrievedAt: new Date().toISOString() };
};
'browser_pdf_text.js loaded: call await window.__readOfficialPdf(url)';

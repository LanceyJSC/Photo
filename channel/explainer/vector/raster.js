// Rasterises SVG frames with Chromium. Reads jobs on stdin, one per line:
//   <svg path> TAB <out path> TAB <width> TAB <height> TAB <scale> TAB <png|jpeg> TAB <quality>
// and answers "ok" (or "err <message>") on stdout for each, in order.
const { chromium } = require('playwright');
const readline = require('readline');
(async () => {
  const browser = await chromium.launch();
  const pages = {};
  async function pageFor(w, h, s) {
    const key = `${w}x${h}@${s}`;
    if (!pages[key]) {
      const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: s });
      pages[key] = await ctx.newPage();
    }
    return pages[key];
  }
  const rl = readline.createInterface({ input: process.stdin });
  for await (const line of rl) {
    if (!line.trim()) continue;
    const [svg, out, w, h, s, fmt, q] = line.split('\t');
    try {
      const p = await pageFor(Number(w), Number(h), Number(s));
      await p.goto('file://' + svg);
      const opt = { path: out, type: fmt };
      if (fmt === 'jpeg') opt.quality = Number(q || 92);
      await p.screenshot(opt);
      process.stdout.write('ok\n');
    } catch (e) {
      process.stdout.write('err ' + String(e).replace(/\s+/g, ' ') + '\n');
    }
  }
  await browser.close();
})();

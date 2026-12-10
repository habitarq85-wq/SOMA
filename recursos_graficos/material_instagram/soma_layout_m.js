const puppeteer = require('puppeteer');
(async () => {
  const browser = await puppeteer.launch({ args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  for (const vp of [{w:390,h:844},{w:844,h:390},{w:667,h:375}]) {
    const page = await browser.newPage();
    await page.setViewport({ width: vp.w, height: vp.h });
    await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
    await page.evaluate(() => {
      const secs = document.querySelectorAll('section');
      secs[secs.length-2].scrollIntoView({ block: 'start' });
    });
    await new Promise(r => setTimeout(r, 500));
    await page.evaluate(() => { document.querySelectorAll('.interactive-list li')[1].click(); });
    await new Promise(r => setTimeout(r, 600));
    const out = await page.evaluate(() => {
      const tipo = [...document.querySelectorAll('#render-cotizador .rc-opts.two .rc-opt')].map(b => { const r = b.getBoundingClientRect(); return {t:b.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width)}; });
      const nivel = [...document.querySelectorAll('#renderNivelOpts .rc-opt')].map(b => { const r = b.getBoundingClientRect(); return {t:b.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width)}; });
      return { tipo, nivel, overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth };
    });
    console.log(vp.w + 'x' + vp.h, JSON.stringify(out));
    await page.close();
  }
  await browser.close();
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });

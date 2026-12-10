const puppeteer = require('puppeteer');
(async () => {
  const browser = await puppeteer.launch({ args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1366, height: 768 });
  await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
  await page.evaluate(() => {
    const secs = document.querySelectorAll('section');
    secs[secs.length-2].scrollIntoView({ block: 'start' });
  });
  await new Promise(r => setTimeout(r, 500));
  await page.evaluate(() => { document.querySelectorAll('.interactive-list li')[1].click(); });
  await new Promise(r => setTimeout(r, 600));
  const out = await page.evaluate(() => {
    const panel = document.getElementById('render-cotizador').getBoundingClientRect();
    const tipo = [...document.querySelectorAll('#render-cotizador .rc-opts.two .rc-opt')].map(b => { const r = b.getBoundingClientRect(); return {t:b.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width)}; });
    const nivel = [...document.querySelectorAll('#renderNivelOpts .rc-opt')].map(b => { const r = b.getBoundingClientRect(); return {t:b.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y), w:Math.round(r.width)}; });
    const labelTipo = document.querySelector('#render-cotizador .rc-block .rc-label').getBoundingClientRect();
    const labels = [...document.querySelectorAll('#render-cotizador .rc-label')].map(l => { const r = l.getBoundingClientRect(); return {t:l.textContent.trim(), x:Math.round(r.x), y:Math.round(r.y)}; });
    return { panel: {x:Math.round(panel.x), w:Math.round(panel.width)}, tipo, nivel, labels };
  });
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });

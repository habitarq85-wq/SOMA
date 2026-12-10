const puppeteer = require('puppeteer');
(async () => {
  const browser = await puppeteer.launch({ args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push('JS: ' + e.message));
  page.on('console', m => { if (m.type() === 'error' && !/favicon|401/.test(m.text())) errors.push('CONSOLE: ' + m.text()); });
  await page.setViewport({ width: 1366, height: 768 });
  await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
  await page.evaluate(() => {
    const secs = document.querySelectorAll('section');
    secs[secs.length-2].scrollIntoView({ block: 'start' });
  });
  await new Promise(r => setTimeout(r, 500));
  await page.evaluate(() => { document.querySelectorAll('.interactive-list li')[1].click(); });
  await new Promise(r => setTimeout(r, 600));

  const out = {};
  // botones de tipo
  out.tipoButtons = await page.evaluate(() => {
    return [...document.querySelectorAll('#render-cotizador .rc-opts.two .rc-opt')].map(b => b.textContent.trim());
  });
  // alineación y tamaño de botones de nivel (tipo calculadora)
  out.nivelButtons = await page.evaluate(() => {
    return [...document.querySelectorAll('#renderNivelOpts .rc-opt')].map(b => {
      const r = b.getBoundingClientRect();
      return { txt: b.textContent.trim(), w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.x), y: Math.round(r.y) };
    });
  });
  // tooltips por defecto (interior)
  out.tipsInterior = await page.evaluate(() => {
    return [...document.querySelectorAll('#renderNivelOpts .rc-opt')].map(b => b.getAttribute('data-tip'));
  });
  // cambiar a exterior → tooltips deben cambiar
  await page.evaluate(() => {
    document.querySelectorAll('#render-cotizador .rc-opts.two .rc-opt')[1].click();
  });
  await new Promise(r => setTimeout(r, 300));
  out.tipsExterior = await page.evaluate(() => {
    return [...document.querySelectorAll('#renderNivelOpts .rc-opt')].map(b => b.getAttribute('data-tip'));
  });
  out.totalExterior = await page.evaluate(() => document.getElementById('renderTotal').textContent);
  // volver a interior y nivel alto
  await page.evaluate(() => {
    document.querySelectorAll('#render-cotizador .rc-opts.two .rc-opt')[0].click();
  });
  await new Promise(r => setTimeout(r, 200));
  await page.evaluate(() => {
    document.querySelectorAll('#renderNivelOpts .rc-opt')[2].click();
  });
  await new Promise(r => setTimeout(r, 300));
  out.totalInteriorAlto = await page.evaluate(() => document.getElementById('renderTotal').textContent);

  out.errores = errors;
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });

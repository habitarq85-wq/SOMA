const puppeteer = require('puppeteer');
(async () => {
  const browser = await puppeteer.launch({ args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  const page = await browser.newPage();
  await page.setViewport({ width: 1366, height: 768 });
  await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
  await page.evaluate(() => {
    const secs = document.querySelectorAll('section');
    secs[secs.length-1].scrollIntoView({ block: 'start' });
  });
  await new Promise(r => setTimeout(r, 500));
  const res = await page.evaluate(() => {
    const sec = document.querySelectorAll('section')[document.querySelectorAll('section').length-1];
    const wrap = document.querySelector('.services-wrapper');
    const menu = document.querySelector('.interactive-list');
    const visual = document.getElementById('services-visual');
    const cap = document.querySelector('.sv-caption');
    const cont = document.querySelector('.contacto-block');
    const secs = document.querySelectorAll('section')[document.querySelectorAll('section').length-1];
    const r = (el) => { const b = el.getBoundingClientRect(); return { top: Math.round(b.top), h: Math.round(b.height), bottom: Math.round(b.bottom) }; };
    return {
      sec: r(secs), wrap: r(wrap), menu: r(menu), visual: r(visual),
      cap: r(cap), cont: r(cont), vh: window.innerHeight
    };
  });
  console.log(JSON.stringify(res, null, 2));
  await browser.close();
})().catch(e => { console.error('FATAL', e.message); process.exit(1); });

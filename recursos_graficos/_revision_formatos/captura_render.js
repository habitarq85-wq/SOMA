const puppeteer = require('puppeteer');
const path = require('path');

(async () => {
  const browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
  const page = await browser.newPage();

  const viewports = [
    { name: 'render_desktop', w: 1366, h: 768, mobile: false, x: 790, y: 250, wc: 440, hc: 300 },
    { name: 'render_movil_h', w: 844, h: 390, mobile: true, x: 40, y: 60, wc: 440, hc: 340 },
    { name: 'render_movil_v', w: 390, h: 844, mobile: true, x: 10, y: 380, wc: 380, hc: 340 },
  ];

  for (const vp of viewports) {
    await page.setViewport({ width: vp.w, height: vp.h, isMobile: vp.mobile, hasTouch: vp.mobile });
    await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
    await new Promise(r => setTimeout(r, 700));
    await page.evaluate(() => {
      const s = document.querySelector('section:last-of-type');
      if (s) s.scrollIntoView({ block: 'start' });
    });
    await new Promise(r => setTimeout(r, 300));
    await page.evaluate(() => { document.querySelectorAll('.interactive-list li')[1].click(); });
    await new Promise(r => setTimeout(r, 500));
    await page.screenshot({ path: path.join(__dirname, vp.name + '.png'), clip: { x: vp.x, y: vp.y, width: vp.wc, height: vp.hc } });
    console.log(vp.name + ' ok');
  }

  await browser.close();
})();

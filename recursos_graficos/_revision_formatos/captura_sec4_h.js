const puppeteer = require('puppeteer');
const path = require('path');

const OUT = __dirname;

(async () => {
  const browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
  const page = await browser.newPage();

  const viewports = [
    { name: 'movil_h_sec4', w: 844, h: 390 },
    { name: 'movil_h_small_sec4', w: 667, h: 375 },
  ];

  for (const vp of viewports) {
    await page.setViewport({ width: vp.w, height: vp.h, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
    await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
    await new Promise(r => setTimeout(r, 700));
    await page.evaluate(() => {
      const s = document.querySelector('section:last-of-type');
      if (s) s.scrollIntoView({ block: 'start' });
    });
    await new Promise(r => setTimeout(r, 500));
    await page.screenshot({ path: path.join(OUT, vp.name + '.png') });
    console.log(vp.name + ' capturado (' + vp.w + 'x' + vp.h + ')');
  }

  await browser.close();
})();

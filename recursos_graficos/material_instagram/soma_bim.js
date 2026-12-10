const puppeteer = require('puppeteer');

(async () => {
  const browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
  const page = await browser.newPage();
  const viewports = [
    { name: 'Desktop 1366', w: 1366, h: 768, mobile: false },
    { name: 'Tablet 768', w: 768, h: 1024, mobile: true },
    { name: 'Movil 390', w: 390, h: 844, mobile: true },
    { name: 'Movil 480', w: 480, h: 800, mobile: true },
  ];
  for (const vp of viewports) {
    await page.setViewport({ width: vp.w, height: vp.h, isMobile: vp.mobile, hasTouch: vp.mobile });
    await page.goto('http://127.0.0.1:8080/', { waitUntil: 'networkidle2', timeout: 30000 });
    await new Promise(r => setTimeout(r, 600));
    await page.evaluate(() => {
      const s = document.querySelector('section:last-of-type');
      if (s) s.scrollIntoView({ block: 'start' });
    });
    await new Promise(r => setTimeout(r, 300));
    await page.evaluate(() => document.querySelectorAll('.interactive-list li')[2].click());
    await new Promise(r => setTimeout(r, 400));
    const d = await page.evaluate(() => {
      const el = document.getElementById('bim-cotizador');
      const vis = document.getElementById('services-visual');
      const elR = el.getBoundingClientRect();
      const visR = vis.getBoundingClientRect();
      const btns = Array.from(document.querySelectorAll('.rc-opt[data-grp="bimTipo"]'));
      const rs = btns.map(b => { const r = b.getBoundingClientRect(); return { w: Math.round(r.width), h: Math.round(r.height) }; });
      const disciplinas = document.querySelectorAll('.rc-opt[data-grp="bimDisciplina"]').length;
      return {
        h: Math.round(elR.height), visH: Math.round(visR.height),
        dentro: Math.round(elR.height) <= Math.round(visR.height),
        btnsTipo: rs.length, widths: [...new Set(rs.map(x => x.w))], heights: [...new Set(rs.map(x => x.h))],
        botonesDisciplina: disciplinas,
        bimCfgDisciplina: (typeof bimCfg !== 'undefined' ? bimCfg.disciplina : 'undefined')
      };
    });
    console.log('[' + vp.name + ']', JSON.stringify(d));
  }
  await browser.close();
})();

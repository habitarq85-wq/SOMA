const puppeteer = require('puppeteer');
const path = require('path');
const fs = require('fs');

const BASE = __dirname;
const OUTPUT = path.join(BASE, 'publicaciones');

const files = [
  { html: 'post_01a_errores_1.html', png: 'post_01a_errores_1.png' },
  { html: 'post_01b_errores_2.html', png: 'post_01b_errores_2.png' },
  { html: 'post_02_filosofia.html', png: 'post_02_filosofia.png' },
  { html: 'post_03_arquitecto_vs_maestro.html', png: 'post_03_arquitecto_vs_maestro.png' },
  { html: 'post_04_proceso_10_pasos.html', png: 'post_04_proceso_10_pasos.png' },
  { html: 'post_05_casa_alina.html', png: 'post_05_casa_alina.png' },
  { html: 'post_06a_tiny_houses.html', png: 'post_06a_tiny_houses.png' },
  { html: 'post_06b_tiny_houses.html', png: 'post_06b_tiny_houses.png' },
  { html: 'post_07_cohousing.html', png: 'post_07_cohousing.png' },
  { html: 'post_08_coliving.html', png: 'post_08_coliving.png' },
  { html: 'post_09_conversion.html', png: 'post_09_conversion.png' },
  { html: 'post_10_5_formas.html', png: 'post_10_5_formas.png' },
  { html: 'post_11_error_contexto.html', png: 'post_11_error_contexto.png' },
  { html: 'post_12_error_orientacion.html', png: 'post_12_error_orientacion.png' },
  { html: 'post_13_error_jerarquia.html', png: 'post_13_error_jerarquia.png' },
  { html: 'post_14_error_iluminacion.html', png: 'post_14_error_iluminacion.png' },
  { html: 'post_15_error_escala.html', png: 'post_15_error_escala.png' },
  { html: 'post_16_error_flexibilidad.html', png: 'post_16_error_flexibilidad.png' },
  { html: 'post_17_error_conectividad.html', png: 'post_17_error_conectividad.png' },
  { html: 'post_18_error_forma_funcion.html', png: 'post_18_error_forma_funcion.png' },
  { html: 'post_19_error_instalaciones.html', png: 'post_19_error_instalaciones.png' },
  { html: 'post_20_error_presupuesto.html', png: 'post_20_error_presupuesto.png' },
];

(async () => {
  const browser = await puppeteer.launch({ headless: 'new', args: ['--no-sandbox'] });
  if (!fs.existsSync(OUTPUT)) fs.mkdirSync(OUTPUT, { recursive: true });
  for (const f of files) {
    if (!fs.existsSync(path.join(BASE, f.html))) continue;
    const htmlPath = `file://${path.join(BASE, f.html)}`;
    const outPath = path.join(OUTPUT, f.png);
    const page = await browser.newPage();
    await page.setViewport({ width: 800, height: 800 });
    await page.goto(htmlPath, { waitUntil: 'networkidle0', timeout: 20000 });
    await page.screenshot({ path: outPath, type: 'png' });
    console.log(`✅ ${f.png}`);
    await page.close();
  }
  await browser.close();
  console.log('🏁 Todos generados');
})();

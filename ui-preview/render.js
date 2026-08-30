const { chromium } = require('playwright');
(async () => {
  const [html, out, w, h, scale] = process.argv.slice(2);
  const b = await chromium.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
  const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +scale });
  await p.goto('file:///' + html.replace(/\\/g, '/'));
  await p.waitForTimeout(400);
  await p.screenshot({ path: out, fullPage: true });
  await b.close();
  console.log('saved', out);
})().catch(e => { console.error('ERR', e.message.split(String.fromCharCode(10))[0]); process.exit(1); });

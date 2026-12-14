import assert from 'node:assert/strict';
import {chromium} from 'playwright';
import {createServer} from 'node:http';
import {readFileSync, readdirSync, statSync, mkdirSync} from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.argv[2]);
const staged = process.argv[3] === '--candidate';
const files = readdirSync(root, {recursive:true}).filter(f => (!staged || f.split(path.sep)[0]==='v0.5') && path.basename(f) === 'index.html');
assert.ok(files.length);
const mime = {'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2','.svg':'image/svg+xml'};
const server = createServer((req,res) => {
  let file = path.resolve(root, '.' + decodeURIComponent(new URL(req.url,'http://localhost').pathname));
  try {
    assert.ok(!path.relative(root,file).startsWith('..'));
    if (statSync(file).isDirectory()) file = path.join(file,'index.html');
    res.setHeader('Content-Type',mime[path.extname(file)] || 'application/octet-stream');
    res.end(readFileSync(file));
  } catch {res.writeHead(404).end();}
});
const browser = await chromium.launch();
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const base = `http://127.0.0.1:${server.address().port}`;
const failures = [];
try {
  const page = await browser.newPage();
  await page.route('**/*', r => r.request().url().startsWith(base+'/') ? r.continue() : r.abort());
  page.on('pageerror',e=>failures.push(e.message));
  page.on('response',r=>{if(r.status()>=400 && (staged || !r.url().endsWith('/versions.json'))) failures.push(r.url());});
  if(staged) {
    for(const entry of ['/','/latest/']) {
      await page.goto(base+entry);
      await page.waitForURL(base+'/v0.5/',{timeout:5000});
      await page.locator('.md-version').first().waitFor({state:'attached',timeout:5000});
    }
    const links=JSON.parse(process.argv[4]);
    assert.ok(links.length>=20);
    for(const [old,url,id] of links){
      await page.goto(base+old,{waitUntil:'commit'});
      await page.waitForURL(u=>u.pathname===url && decodeURIComponent(u.hash.slice(1))===id,{timeout:5000});
      assert.ok(await page.evaluate(id=>!!document.getElementById(id),id));
    }
    console.log({redirects:links.length});
  }
  let total=0;
  for (const file of files) {
    const route = '/'+file.replaceAll('\\','/').replace(/index.html$/,'');
    await page.goto(base+route);
    const math = await page.locator('.arithmatex').count();
    if (/terminology|change-log/.test(file)) assert.ok(math, file);
    total += math;
    const bad = await page.locator('.arithmatex:not(:has(.katex)),.katex-error').allTextContents();
    if(bad.length) failures.push([file,bad.slice(0,4)]);
    if (await page.locator('.md-content').count()) assert.equal(await page.locator('.spec-status').count(),1,file);
    if(await page.locator('header a[lang]').count()) {
      await page.keyboard.press('Tab');
      await page.keyboard.press('Tab');
      assert.ok(await page.locator('header a[lang]:focus').count());
      await page.keyboard.press('Enter');
      await page.waitForURL(base+(route==='/'?'/en/':'/'), {timeout:5000});
    }
    {
      for(const width of [375,1440]) {
        await page.setViewportSize({width,height:850});
        await page.goto(base+route+'?theme='+(width===375?'dark':'light'));
        await page.evaluate(()=>document.fonts.ready);
        if(width===375) {
          const white = await page.locator('.md-typeset table:not([class])').evaluateAll(tables=>tables.some(t=>getComputedStyle(t).backgroundColor==='rgb(255, 255, 255)'));
          assert.equal(white,false,`Light table in dark mode on ${file}`);
        }
        if(math) await page.locator('.arithmatex').first().scrollIntoViewIfNeeded();
        await page.waitForFunction(()=>document.documentElement.scrollWidth === innerWidth,null,{timeout:3000}).catch(async()=>{
          console.log(await page.evaluate(()=>[...document.querySelectorAll('body *')].filter(e=>e.scrollWidth>e.clientWidth+25 && e.clientWidth>100).slice(0,12).map(e=>[e.tagName,e.className,e.clientWidth,e.scrollWidth,getComputedStyle(e).overflowX])));
          failures.push(file);
        });
        if(!staged && process.argv[3]) {
          mkdirSync(process.argv[3],{recursive:true});
          await page.screenshot({path:path.join(process.argv[3],`${file.replaceAll(/[\\/]/g,'-')}-${width}.png`)});
        }
      }
    }
  }
  console.log({pages:files.length,math:total});
  assert.deepEqual(failures,[]);
} finally {await browser.close();server.close();}

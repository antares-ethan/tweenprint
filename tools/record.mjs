// Record the bundled report in offline Chrome for each README.
import {mkdir,writeFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import {chromium} from 'playwright-core';
import gifenc from 'gifenc';
import {PNG} from 'pngjs';
const {GIFEncoder,quantize,applyPalette}=gifenc;
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
  await mkdir('docs',{recursive:true});
  for (const lang of ['en','zh']){
    const page=await browser.newPage({offline:true,reducedMotion:'reduce',viewport:{width:992,height:605}});
    await page.goto(pathToFileURL('artifacts/'+lang+'/index.html').href);
    const gif=GIFEncoder();
    async function frame(delay){
      await page.evaluate(()=>Promise.all([...document.images].filter(i=>i.src).map(i=>i.decode())));
      const {data,width,height}=PNG.sync.read(await page.screenshot());
      const palette=quantize(data,256);
      gif.writeFrame(applyPalette(data,palette),width,height,{palette,delay,repeat:0});
    }
    await page.addStyleTag({content:`
      body{font-size:16px}main{width:94%;padding:10px 0 20px}
      header,details,footer{display:none}.lead{margin:10px 0 7px}
      .lead h1{font-size:32px}.lead p{margin-top:4px}.player{margin:8px 0}
      .eyebrow{margin:8px 0 10px}.plotbox{padding:12px 16px}#plot{height:104px}
      .plotbox .row{margin-bottom:3px}#rate{font-size:14px}.viewport{border-radius:12px}
    `});
    await page.locator('#rate').selectOption('.5');
    const times=await page.evaluate(()=>JSON.parse(document.getElementById('data').textContent).samples.map(s=>s.t));
    // Seek the live report, including real source frames and the CSS animation.
    for(let i=0;i<times.length;i+=2) {
      await page.locator('#seek').evaluate((el,t)=>{
        el.value=t;el.dispatchEvent(new Event('input'));
      },times[i]);
      await frame(i===0?700:i===60?1200:i===34?400:70);
    }
    gif.finish();
    await writeFile('docs/demo-'+lang+'.gif',gif.bytes());
    console.log(lang,gif.bytes().length,'bytes');
    await page.close();
  }
}finally{await browser.close()}

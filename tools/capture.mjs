import {chromium} from 'playwright-core';
import {mkdir,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const dir='artifacts/orbit-frames';
await mkdir(dir,{recursive:true});
const browser=await chromium.launch({headless:true,channel:'chrome'});
try{
  const page=await browser.newPage({offline:true,viewport:{width:800,height:400}});
  await page.goto(new URL('gesture.html',import.meta.url).href);
  const positions=[];
  for(let i=0;i<61;i++){
    positions.push(await page.evaluate(t=>window.seek(t),i*1000/60));
    await page.screenshot({path:join(dir,String(i).padStart(3,'0')+'.png')});
  }
  await writeFile('artifacts/orbit-positions.json',JSON.stringify(positions));
  console.log('Recorded',positions.length,'browser frames. First and last',positions[0],positions.at(-1));
}finally{await browser.close()}

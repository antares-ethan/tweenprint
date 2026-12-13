import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';

const browser=await chromium.launch({headless:true,channel:"chrome"});
const errors=[];
try{
 const folder=process.argv[2]||'artifacts/en';
 const p=await browser.newPage({offline:true,viewport:{width:1210,height:880}});
 // Deliberately disable real clipboard access. Assert the local manual-copy fallback instead.
 await p.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{value:undefined}));
 const requests=[];
 p.on("pageerror",e=>errors.push(e.message));
 p.on("console",m=>{if(m.type()==="error")errors.push(m.text().slice(0,120));});
 p.on('request',r=>{if(!r.url().startsWith('data:'))requests.push(r.url().substring(0,100))});
 await p.goto(pathToFileURL(folder+'/index.html').href);
 await p.screenshot({path:folder+'/desktop.png',fullPage:true});
 assert.deepEqual(errors,[]);
 const demo=await p.evaluate(()=>JSON.parse(document.querySelector('#data').textContent).demo);
 if(demo){
  const truth=JSON.parse(await readFile(new URL('orbit-positions.json',import.meta.url)));
  const result=await p.evaluate(points=>{
   const screen=document.querySelector('#token'),times=document.querySelector('#seek');
   const errors=points.map(([t,x,y])=>{
    times.value=t;times.dispatchEvent(new Event('input'));
    const m=new DOMMatrixReadOnly(getComputedStyle(screen).transform);
    return Math.hypot(x-80-m.m41,y-193-m.m42);
   });
   return {samples:errors.length,mean:errors.reduce((a,b)=>a+b,0)/errors.length,maximum:Math.max(...errors)};
  },truth);
  console.log('CSS vs original browser trajectory',result);assert.ok(result.maximum<2);
  await p.locator('#seek').press('Home');
  await p.locator('#seek').press('ArrowRight');
  assert.ok(Math.abs(Number(await p.locator('#seek').inputValue())-16.667)<.1);
  await p.locator('#rate').selectOption('2');
  await p.locator('#play').click();
  await p.waitForFunction(()=>Number(document.querySelector('#seek').value)>=999);
  await p.locator('#seek').press('Home');
  await p.locator('#copy').click();
  assert.equal(await p.locator('#manual').inputValue(),await readFile(folder+'/motion.css','utf8'));
  await p.locator('#manual').evaluate(el=>el.hidden=true);
 }else{
  await p.locator('#seek').press('End');
  const extra=await p.evaluate(()=>{
    const data=JSON.parse(document.querySelector('#data').textContent);
    const css=new DOMMatrixReadOnly(getComputedStyle(document.querySelector('#token')).transform);
    const final=data.samples.at(-1);
    return {error:Math.hypot(final.x-css.m41,final.y-css.m42),frames:data.previews.length,hidden:document.querySelector('#capture').hidden};
  });
  assert.ok(extra.error<.001);assert.equal(extra.hidden,!extra.frames);
  console.log('Custom motion replay',extra);

 }
 for(const width of [1280,940,768,390,320]){
  await p.setViewportSize({width,height:824});
  if(width===390)await p.screenshot({path:folder+'/mobile.png',fullPage:true});
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width);
 }
 console.log(requests);assert.equal(requests.length,1);
 assert.deepEqual(errors,[]);
}finally{await browser.close()}

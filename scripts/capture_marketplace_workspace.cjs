/* Real Crochet UI/controller; original synthetic mesh; isolated substitute SDK.
 * MIT, copyright (c) 2026 Victor Fernandes. Does not control a native browser/app.
 */
const fs=require('fs'),path=require('path'),readline=require('readline');
const {spawn,execFileSync}=require('child_process'),{pathToFileURL}=require('url');
const {chromium}=require(process.env.ORCA_PLAYWRIGHT_MODULE||'playwright');
const root=path.resolve(__dirname,'..'),python=process.env.ORCA_TEST_PYTHON||'python';
const output=process.env.ORCA_MARKETPLACE_OUTPUT||path.join(root,'assets/marketplace');
fs.mkdirSync(output,{recursive:true});
execFileSync(python,['-B',path.join(__dirname,'ui_test_host.py'),'--html'],{cwd:root});
if(process.env.ORCA_MARKETPLACE_FIXTURE){
 fs.copyFileSync(process.env.ORCA_MARKETPLACE_FIXTURE,path.join(root,'test-output/fixture.3mf'));
}else{
 execFileSync(python,['-B',path.join(__dirname,'build_marketplace_fixture.py')],{cwd:root});
}
const worker=spawn(python,['-B',path.join(__dirname,'ui_test_host.py'),'--mock-plate'],{cwd:root,stdio:['pipe','pipe','inherit']});
const queue=[];
readline.createInterface({input:worker.stdout}).on('line',line=>{const next=queue.shift();if(next)next(JSON.parse(line));});
function host(message){return new Promise(resolve=>{queue.push(resolve);worker.stdin.write(JSON.stringify(message)+'\n');});}
(async()=>{let browser;const errors=[];
 try{
  browser=await chromium.launch({headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader'],...(process.env.ORCA_CHROMIUM_PATH?{executablePath:process.env.ORCA_CHROMIUM_PATH}:{})});
  for(const [language,suffix]of [['pt','pt-BR'],['en','en']]){
   const page=await browser.newPage({viewport:{width:1100,height:870},deviceScaleFactor:1});
   page.on('pageerror',e=>errors.push(e.message));await page.exposeFunction('__hostCall',host);
   await page.addInitScript(()=>{let receive;window.orca={onMessage:fn=>receive=fn,postMessage:p=>window.__hostCall(p).then(out=>out.forEach(m=>receive(m)))};});
   await page.goto(pathToFileURL(path.join(root,'test-output/page.html')).href);
   await page.waitForFunction(()=>initReceived&&!document.getElementById('btn-import-plate').disabled);
   await page.selectOption('#language-select',language);
   await page.locator('#btn-import-plate').click();
   await page.waitForFunction(()=>!importPending&&(originalGeometry||plateObjects.length>0),{},{timeout:120000});
   if(await page.evaluate(()=>plateObjects.length>1)){
    await page.locator('#object-select').selectOption(await page.evaluate(()=>plateObjects[0].key));
   }
   await page.waitForFunction(()=>originalGeometry&&!importPending&&!previewPending,{},{timeout:120000});
   await page.evaluate(()=>document.fonts.ready);
   await page.screenshot({path:path.join(output,'source-original-'+suffix+'.png')});
   await page.locator('#surface-select').selectOption('1');
   await page.screenshot({path:path.join(output,'source-selection-'+suffix+'.png')});
   await page.locator('#btn-preview').click();
   await page.waitForFunction(()=>currentApplyCrochet()&&!previewPending,{},{timeout:240000});
   await page.screenshot({path:path.join(output,'source-workspace-'+suffix+'.png')});
   await page.locator('canvas').first().screenshot({path:path.join(output,'source-result-'+suffix+'.png')});
   const info=await page.evaluate(()=>({faces:lastGeometry.triangles,selected:[...selectedSurfaceIds],parts:originalGeometry.meshes.map(m=>({name:m.name,face_count:m.face_count,colors:m.colors})),applyEnabled:!document.getElementById('btn-apply').disabled}));
   fs.writeFileSync(path.join(output,'source-provenance-'+suffix+'.json'),JSON.stringify({language,realPluginUI:true,realGeometryCalculation:true,nativeHost:false,substitutePlateSDK:true,originalProceduralFixture:!process.env.ORCA_MARKETPLACE_FIXTURE,userApprovedExample:!!process.env.ORCA_MARKETPLACE_FIXTURE,...info},null,2));
   await page.close();console.log('Captured actual Crochet UI: '+suffix);
  }
  if(errors.length)throw Error(errors.join('\n'));
 }finally{if(browser)await browser.close();worker.stdin.end();worker.kill();}
})().catch(error=>{console.error(error);worker.kill();process.exitCode=1;});

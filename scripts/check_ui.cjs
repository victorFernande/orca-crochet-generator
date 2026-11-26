// Real Chromium/WebGL and Python controller/geometry; substitute plate SDK, isolated AppData.
const fs=require('fs'),path=require('path'),{spawn,execFileSync}=require('child_process');
const assert=require('node:assert/strict'),{pathToFileURL}=require('url'),readline=require('readline');
const {chromium}=require(process.env.ORCA_PLAYWRIGHT_MODULE||'playwright');
const root=path.resolve(__dirname,'..'),python=process.env.ORCA_TEST_PYTHON||'python';
execFileSync(python,['-B',path.join(__dirname,'ui_test_host.py'),'--html'],{cwd:root});
const worker=spawn(python,['-B',path.join(__dirname,'ui_test_host.py'),'--mock-plate'],{cwd:root,stdio:['pipe','pipe','inherit']});
const pending=[],exportedFiles=[],errors=[];
readline.createInterface({input:worker.stdout}).on('line',line=>{const next=pending.shift();if(next)next(JSON.parse(line));});
function host(message){return new Promise(resolve=>{pending.push(messages=>{for(const m of messages)if(m.path)exportedFiles.push(m.path);resolve(messages);});worker.stdin.write((typeof message==='string'?message:JSON.stringify(message))+'\n');});}
(async()=>{let browser;
 try{
  browser=await chromium.launch({headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  for(const mode of ['page','dock']){
   await host({type:'test_select_plate',index:0});
   const page=await browser.newPage({viewport:mode==='page'?{width:1500,height:950}:{width:460,height:1000}});
   page.on('pageerror',e=>errors.push(e.message));await page.exposeFunction('__hostCall',host);
   await page.addInitScript(()=>{let receive;window.sent=[];window.orca={onMessage:fn=>receive=fn,postMessage:p=>{window.sent.push(p);return window.__hostCall(p).then(out=>out.forEach(m=>receive(m)));}};});
   await page.goto(pathToFileURL(path.join(root,'test-output',mode+'.html')).href);
   await page.waitForFunction(()=>initReceived&&!document.getElementById('btn-import-plate').disabled);
   await page.selectOption('#language-select','pt');
   assert.equal(await page.evaluate(()=>importReady||!!originalGeometry||importPending||previewPending),false,'Opening the plugin loaded geometry');
   assert.equal(await page.evaluate(()=>window.sent.some(m=>m.type==='import_from_plate'||m.type==='preview')),false,'Opening the plugin requested an import');
   await page.screenshot({path:path.join(root,'test-output',mode+'-empty.png'),fullPage:true});
   await page.locator('#btn-import-plate').click();
   await page.waitForFunction(()=>plateObjects.length===2&&!importPending,{},{timeout:120000});
   assert.equal(await page.evaluate(()=>importReady||!!originalGeometry||previewPending),false,'Catalog imported geometry before choosing an object');
   assert.equal(await page.evaluate(()=>window.sent.some(m=>m.type==='preview')),false,'Catalog started a mesh preview');
   assert.equal(await page.locator('#object-picker').isVisible(),true);
   assert.equal(await page.locator('#object-select option').count(),3);
   assert.equal(await page.locator('#object-select option[value=all]').count(),0);
   await page.screenshot({path:path.join(root,'test-output',mode+'-object-choice.png'),fullPage:true});
   await page.selectOption('#object-select','2:0');
   await page.waitForFunction(()=>originalGeometry&&!previewPending,{},{timeout:120000});
   assert.equal(await page.evaluate(()=>lastGeometry.triangles),4,'Imported all objects instead of the chosen one');
   assert.ok(await page.evaluate(()=>lastGeometry.bounds[0][0]>=30&&lastGeometry.bounds[1][0]<=50));
   assert.equal(await page.evaluate(()=>window.sent.some(m=>m.type==='preview'&&m.apply_crochet)),false,'Object choice calculated crochet');
   await page.selectOption('#object-select','1:0');
   await page.waitForFunction(()=>!importPending&&!previewPending&&selectedObjectKey==='1:0',{},{timeout:120000});
   assert.equal(await page.evaluate(()=>lastGeometry.triangles),4,'Neighbor geometry was imported');
   assert.equal(await page.evaluate(()=>lastImportedSummary.plate_index),0);
   await page.addStyleTag({content:'html,body{background:#fff!important;color:#222!important}select{background:#fff!important;color:#111!important}h1,label{color:#222}'});
   const contrast=await page.evaluate(()=>[document.body,document.querySelector('.app'),document.getElementById('surface-select'),document.getElementById('language-select')].map(el=>getComputedStyle(el).backgroundColor));
   assert.deepEqual(contrast,['rgb(22, 25, 30)','rgb(22, 25, 30)','rgb(32, 40, 49)','rgb(32, 40, 49)']);
   assert.equal(await page.locator('button:visible').count(),3);assert.equal(await page.locator('select').count(),3);assert.equal(await page.locator('input').count(),0);
   assert.equal(await page.locator('#language-select option').count(),10);
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);assert.equal(await page.locator('#btn-preview').isEnabled(),false);
   assert.equal(await page.locator('#model-name').innerText(),'Parte_A · Bandeja 1');
   await page.screenshot({path:path.join(root,'test-output',mode+'-original.png'),fullPage:true});
   const hit=await page.evaluate(()=>{const r=canvas.getBoundingClientRect();for(let y=.25;y<.8;y+=.1)for(let x=.15;x<.9;x+=.1){const px=r.left+r.width*x,py=r.top+r.height*y,id=pickSurface(px,py);if(id)return{x:px,y:py,id};}return null;});
   assert.ok(hit,'GPU picking');
   const before=await page.evaluate(()=>window.sent.filter(m=>m.type==='preview').length);
   await page.mouse.click(hit.x,hit.y);
   assert.equal(await page.evaluate(()=>crochetCalculated),false);
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);
   assert.equal(await page.locator('#btn-preview').isEnabled(),true);
   assert.equal(await page.locator('#preview-progress').isVisible(),false);
   assert.equal(await page.evaluate(()=>lastGeometry===originalGeometry),true);
   assert.equal(await page.evaluate(()=>window.sent.filter(m=>m.type==='preview').length),before,'Selection started geometry work');
   await page.screenshot({path:path.join(root,'test-output',mode+'-selected.png'),fullPage:true});
   await page.locator('#btn-preview').click();
   assert.equal(await page.locator('#preview-progress').isVisible(),true);
   assert.equal(await page.locator('progress').getAttribute('value'),null,'No fabricated percentages');
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);
   await page.screenshot({path:path.join(root,'test-output',mode+'-loading.png'),fullPage:true});
   await page.waitForFunction(()=>currentApplyCrochet()&&!previewPending,{},{timeout:120000});
   assert.equal(await page.locator('#preview-progress').isVisible(),false);
   assert.equal(await page.locator('#btn-apply').isEnabled(),true);
   assert.equal(await page.evaluate(()=>gl.getError()),0);
   // Calculated Preview must show true material colors, even with a surface selected.
   const previewColors=await page.evaluate(()=>{
    function pixels(){renderCanvas();const out=new Uint8Array(canvas.width*canvas.height*4);gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,out);return out;}
    const selected=pixels(),saved=selectedSurfaceIds;selectedSurfaceIds=new Set();updateSelectionTexture();const clear=pixels();
    selectedSurfaceIds=saved;updateSelectionTexture();renderCanvas();
    return selected.every((value,index)=>value===clear[index]);
   });
   assert.ok(previewColors,'Selection tint changed the material colors in the calculated Preview');
   await page.evaluate(()=>{window.approvedGeometry=lastGeometry;window.approvedId=requestId;});
   for(const code of ['pt','en','es','it','fr','de','ja','ru','cs','zh']){
    await page.selectOption('#language-select',code);
    await page.waitForFunction(code=>language===code&&document.documentElement.lang===code,code);
    const state=await page.evaluate(()=>({translated:[...document.querySelectorAll('[data-i18n]')].every(el=>el.textContent===t(el.dataset.i18n)),
     kept:lastGeometry===window.approvedGeometry&&requestId===window.approvedId&&currentApplyCrochet(),overflow:document.documentElement.scrollWidth>innerWidth}));
    assert.ok(state.translated,code);assert.ok(state.kept,'Language switch invalidated preview');assert.equal(state.overflow,false,'Overflow in '+code);
    await page.screenshot({path:path.join(root,'test-output',mode+'-locale-'+code+'.png'),fullPage:true});
   }
   assert.equal(await page.evaluate(()=>window.sent.filter(m=>m.type==='preview').length),before+1,'Language switch calculated geometry');
   await page.selectOption('#language-select','pt');
   await page.screenshot({path:path.join(root,'test-output',mode+'.png'),fullPage:true});
   await page.selectOption('#surface-select','');
   assert.equal(await page.evaluate(()=>lastGeometry===originalGeometry&&!crochetCalculated&&!previewPending),true);
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);
   await page.selectOption('#surface-select',String(hit.id));
   assert.equal(await page.evaluate(()=>window.sent.filter(m=>m.type==='preview').length),before+1,'Reselection calculated geometry');
   // Cancel an in-flight preview by changing selection; stale completion cannot return.
   await page.locator('#btn-preview').click();await page.selectOption('#surface-select','all');
   assert.equal(await page.evaluate(()=>!previewPending&&!crochetCalculated&&lastGeometry===originalGeometry),true);
   assert.equal(await page.locator('#preview-progress').isVisible(),false);
   await page.locator('#btn-preview').click();
   await page.waitForFunction(()=>currentApplyCrochet()&&!previewPending,{},{timeout:120000});
   await page.locator('#btn-apply').click();await page.waitForFunction(()=>applied&&!actionPending,{},{timeout:120000});
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);
   await page.locator('#btn-import-plate').click();
   await page.waitForFunction(()=>!importPending&&!importReady&&plateObjects.length===2,{},{timeout:120000});
   assert.equal(await page.locator('#btn-apply').isEnabled(),false);
   await page.selectOption('#object-select','2:0');
   await page.waitForFunction(()=>!applied&&!importPending&&!previewPending&&lastGeometry===originalGeometry&&selectedObjectKey==='2:0',{},{timeout:120000});
   assert.equal(await page.evaluate(()=>crochetCalculated),false,'Switching objects reused an approved preview');
   await page.evaluate(()=>{window.beforePlateSwitch=lastGeometry;});
   await host({type:'test_select_plate',index:1});
   assert.equal(await page.evaluate(()=>lastGeometry===window.beforePlateSwitch&&lastImportedSummary.plate_index===0),true,'Plate change automatically imported geometry');
   await page.locator('#btn-import-plate').click();
   await page.waitForFunction(()=>!importPending&&!previewPending&&lastImportedSummary?.plate_index===1&&lastGeometry===originalGeometry,{},{timeout:120000});
   assert.equal(await page.evaluate(()=>lastGeometry.triangles),4);
   assert.equal(await page.locator('#object-picker').isVisible(),false,'Single-object plate should import directly after the explicit click');
   assert.ok(await page.evaluate(()=>lastGeometry.bounds[0][0]>=300),'Wrong plate instance/transform');
   assert.equal(await page.locator('#model-name').innerText(),'Outra_bandeja · Bandeja 2');
   await page.evaluate(()=>{window.secondPlateGeometry=lastGeometry;});
   await host({type:'test_select_plate',index:2});
   await page.locator('#btn-import-plate').click();
   await page.waitForFunction(()=>!importPending&&statusState.key==='error_empty_plate',{},{timeout:120000});
   assert.equal(await page.evaluate(()=>lastGeometry===window.secondPlateGeometry&&lastImportedSummary.plate_index===1),true,'Empty plate imported objects from another plate');
   await page.close();
  }
  assert.deepEqual(errors,[]);for(const file of exportedFiles)assert.ok(fs.existsSync(file)&&fs.statSync(file).size>84);
  fs.writeFileSync(path.join(root,'test-output/ui-report.json'),JSON.stringify({status:'passed',modes:['page','dock'],exports:exportedFiles.length,errors,nativeHost:false,substitutePlateSdk:true,controls:{buttons:3,selects:3,objectSelectorConditional:true},gpuSurfacePicking:true,explicitPreview:true,cancellation:true,languages:10,previewColorsUnchangedBySelection:true,manualPlateImport:true,activePlateOnly:true,chosenObjectOnly:true,noMeshBeforeChoice:true,emptyPlateDoesNotFallback:true},null,2));
  console.log('PASS: explicit Preview, progress, cancellation, approved mesh apply, all 10 languages preserve geometry; page/dock. Native SDK substituted.');
 }finally{if(browser)await browser.close();worker.stdin.end();worker.kill();}
})().catch(e=>{console.error(e);worker.kill();process.exitCode=1;});

// Render exactly the supplied file through the real controller and WebGL UI.
// No fallback/example model and no access to the user's real plugin data.
const fs=require('fs'),path=require('path'),{spawn,execFileSync}=require('child_process');
const readline=require('readline'),{pathToFileURL}=require('url');
const {chromium}=require(process.env.ORCA_PLAYWRIGHT_MODULE||'playwright');
const root=path.resolve(__dirname,'..'),source=path.resolve(process.argv[2]||'');
if(!process.argv[2]||!fs.statSync(source).isFile())throw Error('Supply the selected STL/3MF path');
const output=path.resolve(process.argv[3]||path.join(root,'test-output/imported-review'));
const referenceOnly=process.argv.includes('--reference-only');
const label=process.env.ORCA_REVIEW_LABEL||path.basename(source,path.extname(source));
const frontYaw=Number(process.env.ORCA_REVIEW_FRONT_YAW||0);
fs.mkdirSync(output,{recursive:true});
const python=process.env.ORCA_TEST_PYTHON||'python';
execFileSync(python,['-B',path.join(__dirname,'ui_test_host.py'),'--html'],{cwd:root});
const worker=spawn(python,['-B',path.join(__dirname,'ui_test_host.py')],{cwd:root,stdio:['pipe','pipe','inherit']});
const pending=[],exportedFiles=[];
readline.createInterface({input:worker.stdout}).on('line',line=>{
 const item=pending.shift();if(item)item(JSON.parse(line));
});
const host=message=>new Promise(resolve=>{
 pending.push(messages=>{for(const m of messages)if(m.path)exportedFiles.push(m.path);resolve(messages);});
 worker.stdin.write((typeof message==='string'?message:JSON.stringify(message))+'\n');
});
(async()=>{
 let browser;
 try{
  browser=await chromium.launch({headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await browser.newPage({viewport:{width:1600,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.exposeFunction('__hostCall',host);
  await page.addInitScript(()=>{
   let receive;window.orca={onMessage:fn=>receive=fn,postMessage:p=>window.__hostCall(p).then(out=>out.forEach(m=>{if(m.path)window.reviewExported=m.path;receive(m);}))};
  });
  await page.goto(pathToFileURL(path.join(root,'test-output/page.html')).href);
  await page.waitForFunction(()=>initReceived&&currentParams?.studio_mode==='modifier');
  if(await page.evaluate(()=>importReady||!!lastGeometry))throw Error('Unexpected preloaded object');
  // Explicit developer analysis import; no file button in the product UI.
  await page.evaluate(file=>sendToHost({type:'import_model',filename:file.name,data:file.data}),
   {name:path.basename(source),data:fs.readFileSync(source).toString('base64')});
  await page.waitForFunction(()=>importReady&&lastGeometry?.request_id===requestId,{},{timeout:120000});
  const original=await page.evaluate(()=>({name:currentParams.name,triangles:lastGeometry.triangles,bounds:lastGeometry.bounds}));
  if(original.name!==path.basename(source,path.extname(source)))throw Error('Selected file identity changed');
  await page.evaluate(()=>{rotY=.7;rotX=.4;zoom=1.25;renderCanvas();});
  await page.locator('#gl-canvas').screenshot({path:path.join(output,label+'-original.png')});
  if(referenceOnly){
   for(const [view,yaw] of [['frente',frontYaw],['costas',frontYaw+Math.PI],['lateral',frontYaw+Math.PI/2]]){
    await page.evaluate(y=>{rotY=y;rotX=.18;zoom=1.25;renderCanvas();},yaw);
    await page.locator('#gl-canvas').screenshot({path:path.join(output,label+'-'+view+'.png')});
   }
   await page.screenshot({path:path.join(output,label+'-interface-original.png')});
   if(await page.evaluate(()=>crochetCalculated))throw Error('A referência não deve receber textura novamente');
   if(errors.length)throw Error(errors.join('\n'));
   fs.writeFileSync(path.join(output,'ui-review.json'),JSON.stringify({source,original,modified:null,
    referenceOnly:true,crochetApplied:false,analysisFileImport:true,errors,status:'passed',nativeHost:false},null,2));
   console.log(JSON.stringify({status:'passed',source,referenceOnly:true,originalFaces:original.triangles,output}));
   return;
  }
  await page.selectOption('#surface-select',process.env.ORCA_REVIEW_SURFACE_ID||'all');
  await page.locator('#btn-preview').click();
  await page.waitForFunction(()=>crochetCalculated&&lastGeometry?.request_id===requestId&&!previewPending,{},{timeout:180000});
  const modified=await page.evaluate(()=>({name:currentParams.name,triangles:lastGeometry.triangles,bounds:lastGeometry.bounds,
   relief:currentParams.relief_depth_mm,yarn:currentParams.yarn_diameter_mm,sampled:lastGeometry.sampled,
   previewFaces:lastGeometry.meshes.reduce((n,m)=>n+m.face_count,0)}));
  if(modified.sampled||modified.previewFaces!==modified.triangles)throw Error('Preview dropped surface triangles');
  if(modified.relief!==.5)throw Error('Unexpected relief height');
  await page.locator('#gl-canvas').screenshot({path:path.join(output,label+'-croche-0p5mm.png')});
  await page.screenshot({path:path.join(output,label+'-interface.png')});
  await page.evaluate(()=>sendToHost({type:'export_file',format:'3mf',params:currentParams,apply_crochet:true}));
  await page.waitForFunction(()=>window.reviewExported,{},{timeout:120000});
  if(errors.length)throw Error(errors.join('\n'));
  const exported=exportedFiles.at(-1);
  fs.copyFileSync(exported,path.join(output,label+'_Croche_Delicado_0p5mm.3mf'));
  fs.writeFileSync(path.join(output,'ui-review.json'),JSON.stringify({source,original,modified,errors,status:'passed',nativeHost:false},null,2));
  console.log(JSON.stringify({status:'passed',source,originalFaces:original.triangles,resultFaces:modified.triangles,output}));
 }finally{if(browser)await browser.close();worker.stdin.end();worker.kill();}
})().catch(e=>{console.error(e);worker.kill();process.exitCode=1;});

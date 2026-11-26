const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(path.join(__dirname,'../src/crochet_studio/studio_workflow.py'),'utf8');
const code=source.match(/WORKFLOW_JS = r"""([\s\S]*?)"""/)[1],nodes=new Map(),sent=[];
function element(id){if(!nodes.has(id))nodes.set(id,{disabled:false,textContent:'',value:'',dataset:{},options:[],replaceChildren(){},appendChild(){}});return nodes.get(id);}
const context={document:{getElementById:element},currentParams:{name:'User model'},importReady:true,plateAvailable:true,lastGeometry:{apply_crochet:false},surfaceCatalog:[{id:4}],
 requestId:1,crochetCalculated:false,selectedSurfaceIds:new Set(),clearTimeout(){},t:k=>k,showStatus(){},sendToHost:p=>sent.push(p),loadGeometry(){},updateSelectionTexture(){},renderCanvas(){}};
vm.createContext(context);vm.runInContext(code,context);
vm.runInContext("originalGeometry=lastGeometry;refreshSurfaceOptions=()=>{}",context);element('surface-select').options=[{value:'all'}];
context.refreshActionButtons();context.applyToPlate();assert.equal(sent.length,0);
context.chooseSurface('all');assert.equal(sent.filter(m=>m.type==='preview').length,0,'Selection must never calculate texture');
context.generatePreview();assert.equal(sent.at(-1).type,'preview');assert.equal(sent.at(-1).apply_crochet,true);
assert.equal(element('preview-progress').hidden,false);assert.equal(element('btn-apply').disabled,true);
vm.runInContext("previewPending=false;crochetCalculated=true;previewSignature=selectionSignature()",context);
context.applyToPlate();assert.equal(sent.at(-1).type,'apply_to_plate');assert.equal(sent.at(-1).preview_request_id,context.requestId);
const count=sent.length;context.applyToPlate();assert.equal(sent.length,count,'Duplicate apply while busy');
console.log('PASS: selection does not compute, explicit Preview starts loading, Apply requires the approved preview.');

"""Explicit preview workflow; selecting surfaces never starts geometry work."""
WORKFLOW_JS = r"""
let importPending=false,previewPending=false,actionPending=false,applied=false,lastImportedSummary=null;
let originalGeometry=null,previewSignature='',pendingCrochet=false,pollTimer=null,progressPhase='preparing';
let operationId=0,operationTimer=null,operationAction='';
let plateObjects=[],objectCatalogId=null,objectPlateIndex=null,selectedObjectKey='';
function objectName(item){const name=item.name||t('object_number',{number:item.number});return plateObjects.filter(o=>o.name===item.name).length>1?name+' ('+item.number+')':name;}
function refreshObjectOptions(){
 const select=document.getElementById('object-select');select.replaceChildren();
 const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent=t('object_placeholder');placeholder.disabled=true;select.appendChild(placeholder);
 for(const item of plateObjects){const option=document.createElement('option');option.value=item.key;option.textContent=objectName(item);select.appendChild(option);}
 select.value=selectedObjectKey;document.getElementById('object-picker').hidden=plateObjects.length<2;
 const help=document.getElementById('empty-help');help.dataset.i18n=plateObjects.length>1&&!importReady?'object_help':'empty_help';help.textContent=t(help.dataset.i18n);
}
function onPlateObjects(msg){if(msg.operation_id!=null&&msg.operation_id!==operationId)return;
 stopOperationPolling();invalidatePreview();importPending=false;actionPending=false;applied=false;importReady=false;lastImportedSummary=null;
 plateObjects=msg.objects||[];objectCatalogId=msg.catalog_id;objectPlateIndex=msg.plate_index;selectedObjectKey='';
 originalGeometry=null;lastGeometry=null;vertexCount=0;surfaceCatalog=[];selectedSurfaceIds=new Set();
 document.getElementById('preview-empty').hidden=false;document.getElementById('viewer-hint').hidden=true;
 refreshModelName();refreshObjectOptions();refreshSurfaceOptions();renderCanvas();showStatus('choose_object',{number:objectPlateIndex+1});refreshActionButtons();
}
function chooseObject(key){if(importPending||actionPending||!objectCatalogId||!plateObjects.some(o=>o.key===key))return;
 invalidatePreview();if(originalGeometry&&lastGeometry!==originalGeometry){loadGeometry(originalGeometry);updateSelectionTexture();renderCanvas();}
 stopOperationPolling();operationId++;operationAction='import_plate_object';importPending=true;showStatus('importing');refreshActionButtons();
 sendToHost({type:'import_plate_object',async:true,operation_id:operationId,catalog_id:objectCatalogId,object_key:key});
}
function stopOperationPolling(){clearTimeout(operationTimer);operationTimer=null;}
function onOperationProgress(msg){if(msg.operation_id!==operationId||(!importPending&&!actionPending))return;
 stopOperationPolling();if(msg.state==='cancelled'){if(importPending)finishImportError('error_generic');else{actionPending=false;showStatus('error_generic',{},true);refreshActionButtons();}return;}
 const id=operationId;operationTimer=setTimeout(()=>{if(id===operationId&&(importPending||actionPending))sendToHost({type:'operation_status',operation_id:id});},200);
}
function currentIntensity(){const value=Number(currentParams.crochet_intensity??100);return Number.isFinite(value)?Math.max(0,Math.min(100,Math.round(value))):100;}
function selectionSignature(){return [...selectedSurfaceIds].sort((a,b)=>a-b).join(',')+':'+currentIntensity();}
function setIntensity(value){if(!originalGeometry||importPending||actionPending||applied)return;
 const number=Number(value);if(!Number.isFinite(number))return;
 const intensity=Math.max(0,Math.min(100,Math.round(number)));if(intensity===currentIntensity())return;
 const wasCrochet=!!lastGeometry?.apply_crochet;currentParams.crochet_intensity=intensity;invalidatePreview();
 if(wasCrochet)loadGeometry(originalGeometry);
 updateSelectionTexture();renderCanvas();showStatus(selectedSurfaceIds.size?'selection_ready':'choose_surface');refreshActionButtons();
}
function currentApplyCrochet(){return crochetCalculated&&selectedSurfaceIds.size>0&&previewSignature===selectionSignature();}
function refreshActionButtons(){
 document.getElementById('btn-import-plate').disabled=!plateAvailable||importPending||actionPending;
 document.getElementById('object-select').disabled=importPending||actionPending;
 document.getElementById('surface-select').disabled=!originalGeometry||importPending||actionPending||applied;
 document.getElementById('crochet-intensity').disabled=!originalGeometry||importPending||actionPending||applied;
 document.getElementById('crochet-intensity').value=String(currentIntensity());
 document.getElementById('intensity-value').textContent=currentIntensity()+'%';
 document.getElementById('btn-preview').disabled=!originalGeometry||!selectedSurfaceIds.size||importPending||previewPending||actionPending||applied;
 document.getElementById('btn-preview').textContent=t(previewPending&&pendingCrochet?'preview_working':'preview_button');
 document.getElementById('btn-apply').disabled=!currentApplyCrochet()||importPending||previewPending||actionPending||applied;
 document.getElementById('btn-apply').textContent=t(actionPending?'apply_working':applied?'applied_button':'apply_button');
 document.getElementById('import-label').textContent=t(plateObjects.length>1?'refresh_objects':importReady?'refresh_button':'import_button');
 document.getElementById('preview-progress').hidden=!(previewPending&&pendingCrochet);
 document.getElementById('preview-phase').textContent=t('phase_'+progressPhase);
 document.getElementById('viewer-state').textContent=t(importPending?'importing':previewPending?'loading_model':lastGeometry?(currentApplyCrochet()?'crochet_preview':'original'):plateObjects.length>1?'object_placeholder':'viewer_name');
}
function stopPolling(){clearTimeout(pollTimer);pollTimer=null;}
function invalidatePreview(){stopPolling();requestId++;previewPending=false;pendingCrochet=false;crochetCalculated=false;previewSignature='';sendToHost({type:'cancel_preview'});}
function startGeometryRequest(applyCrochet){
 stopPolling();requestId++;previewPending=true;pendingCrochet=applyCrochet;crochetCalculated=false;progressPhase='preparing';
 showStatus(applyCrochet?'phase_preparing':'loading_model');refreshActionButtons();
 sendToHost({type:'preview',async:true,params:{...currentParams,selected_surface_ids:[...selectedSurfaceIds]},apply_crochet:applyCrochet,request_id:requestId});
}
function onPreviewProgress(msg){if(msg.request_id!==requestId||!previewPending)return;
 if(msg.state==='cancelled'){finishPreviewError('error_generic');return;}
 progressPhase=msg.phase||'preparing';refreshActionButtons();stopPolling();const id=requestId;
 pollTimer=setTimeout(()=>{if(previewPending&&id===requestId)sendToHost({type:'preview_status',request_id:id});},200);
}
function generatePreview(){refreshActionButtons();if(document.getElementById('btn-preview').disabled)return;startGeometryRequest(true);}
function finishPreviewError(key,message){stopPolling();previewPending=false;pendingCrochet=false;crochetCalculated=false;previewSignature='';showStatus(key||'error_generic',{},true,message);refreshActionButtons();}
function importFromPlate(){if(!plateAvailable||importPending||actionPending)return;
 invalidatePreview();if(originalGeometry&&lastGeometry!==originalGeometry){loadGeometry(originalGeometry);updateSelectionTexture();renderCanvas();}
 stopOperationPolling();operationId++;operationAction='import_from_plate';
 importPending=true;showStatus('importing');refreshActionButtons();sendToHost({type:'import_from_plate',async:true,operation_id:operationId});
}
function finishImportError(key,message){stopOperationPolling();importPending=false;refreshObjectOptions();showStatus(key||'error_generic',{},true,message);refreshActionButtons();}
function surfaceName(surface){return surface.region_count>1?surface.part_name+' · '+t('surface_number',{number:surface.region_index}):(surface.part_name||surface.name);}
function refreshModelName(){const plate=lastImportedSummary?.plate_index;document.getElementById('model-name').textContent=importReady?currentParams.name+(Number.isInteger(plate)?' · '+t('plate_label',{number:plate+1}):''):t('viewer_name');}
function refreshSurfaceOptions(){
 const select=document.getElementById('surface-select'),value=select.value;select.replaceChildren();
 function option(value,label){const el=document.createElement('option');el.value=value;el.textContent=label;select.appendChild(el);}
 option('',t('surface_placeholder'));if(importReady)option('all',t('surface_all'));
 const largest=new Map();for(const surface of surfaceCatalog)largest.set(surface.part_index,Math.max(largest.get(surface.part_index)||0,surface.faces));
 const choices=surfaceCatalog.filter(s=>s.faces>=Math.max(1,(largest.get(s.part_index)||0)*.001)).slice(0,256);
 for(const surface of choices)option(String(surface.id),surfaceName(surface));
 for(const id of selectedSurfaceIds)if(!choices.some(s=>s.id===id)){const surface=surfaceCatalog.find(s=>s.id===id);if(surface)option(String(id),surfaceName(surface));}
 select.value=value;
 document.getElementById('selection-note').textContent=selectedSurfaceIds.size?t(value==='all'?'selected_all':'selected_one'):'';
}
function onModelImported(msg){
 if(msg.operation_id!==undefined&&msg.operation_id!==operationId)return;stopOperationPolling();
 invalidatePreview();importPending=false;actionPending=false;applied=false;importReady=true;lastImportedSummary=msg;
 surfaceCatalog=msg.surface_items||[];selectedSurfaceIds=new Set();originalGeometry=null;lastGeometry=null;vertexCount=0;
 plateObjects=msg.objects||[];objectCatalogId=msg.catalog_id||null;objectPlateIndex=msg.plate_index;selectedObjectKey=msg.selected_object?.key||'';
 const name=msg.selected_object?(msg.selected_object.name||t('object_number',{number:msg.selected_object.number})):msg.filename;
 currentParams={...currentParams,studio_mode:'modifier',name:name.replace(/\.(3mf|stl)$/i,''),active_color_slots:(msg.slots||[]).map(s=>s.slot_id),disabled_part_indices:[],selected_surface_ids:[],auto_configure_slicer:false};
 refreshModelName();refreshObjectOptions();document.getElementById('surface-select').value='';refreshSurfaceOptions();renderCanvas();startGeometryRequest(false);
}
function chooseSurface(value){if(!originalGeometry||importPending||actionPending||applied)return;
 if(value&&value!=='all'&&!surfaceCatalog.some(s=>s.id===Number(value)))return;
 const wasCrochet=!!lastGeometry?.apply_crochet;invalidatePreview();
 selectedSurfaceIds=value==='all'?new Set(surfaceCatalog.map(s=>s.id)):new Set(value?[Number(value)]:[]);
 currentParams.selected_surface_ids=[...selectedSurfaceIds];
 if(wasCrochet)loadGeometry(originalGeometry);
 const select=document.getElementById('surface-select');
 if(value&&!Array.from(select.options).some(o=>o.value===String(value))){const option=document.createElement('option');option.value=String(value);option.textContent=surfaceName(surfaceCatalog.find(s=>s.id===Number(value)));select.appendChild(option);}
 select.value=String(value);refreshSurfaceOptions();updateSelectionTexture();renderCanvas();showStatus(selectedSurfaceIds.size?'selection_ready':'choose_surface');refreshActionButtons();
}
function selectSurfaceAt(id){if(surfaceCatalog.some(s=>s.id===id))chooseSurface(selectedSurfaceIds.size===1&&selectedSurfaceIds.has(id)?'':String(id));}
function applyToPlate(){refreshActionButtons();if(document.getElementById('btn-apply').disabled)return;
 stopOperationPolling();operationId++;operationAction='apply_to_plate';
 actionPending=true;showStatus('applying');refreshActionButtons();sendToHost({type:'apply_to_plate',async:true,operation_id:operationId,name:currentParams.name,surface_ids:[...selectedSurfaceIds],crochet_intensity:currentIntensity(),preview_request_id:requestId});
}
"""

"""Offline WebGL2 preview with GPU surface picking and no secondary controls."""
RENDERER_JS = r"""
const canvas=document.getElementById('gl-canvas'),gl=canvas.getContext('webgl2',{antialias:true,alpha:true});
let rotX=.32,rotY=-.5,zoom=1.2,requestId=0,vertexCount=0,lastGeometry=null;
let bounds=[[0,0,0],[1,1,1]],vertexData=null,maxSurfaceId=0;
let program,pickProgram,buffer,selectionTexture,selectionWidth=1,pickTarget,pickTexture,pickDepth;
const transformSource=`in vec3 aPosition;in float aSurface;uniform vec3 uCenter;uniform float uYaw,uPitch,uSpan,uAspect;flat out float vSurface;
void position(){vec3 p=aPosition-uCenter;float c=cos(uYaw),s=sin(uYaw);float x=c*p.x-s*p.y,d=s*p.x+c*p.y;
float y=cos(uPitch)*p.z-sin(uPitch)*d,z=sin(uPitch)*p.z+cos(uPitch)*d;
gl_Position=vec4(x/(uSpan*uAspect),y/uSpan,-z/(uSpan*8.0),1.0);vSurface=aSurface;}`;
function makeProgram(vertex,fragment){function shader(type,code){const s=gl.createShader(type);gl.shaderSource(s,code);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
 const p=gl.createProgram();gl.attachShader(p,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(p,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return p;}
if(gl){
 program=makeProgram('#version 300 es\n'+transformSource+`in vec3 aNormal,aColor;out vec3 vColor;void main(){position();float light=.4+.6*max(0.,dot(normalize(aNormal),normalize(vec3(-.4,-.6,.9))));vColor=aColor*light;}`,
 `#version 300 es
 precision highp float;precision highp int;in vec3 vColor;flat in float vSurface;out vec4 frag;uniform sampler2D uSelection;uniform int uSelectionWidth;
 void main(){int id=int(vSurface+.5);float selected=texelFetch(uSelection,ivec2(id%uSelectionWidth,id/uSelectionWidth),0).r;frag=vec4(mix(vColor,vec3(.14,.84,.69),selected*.48),1.);}`);
 pickProgram=makeProgram('#version 300 es\n'+transformSource+'void main(){position();}',`#version 300 es
 precision highp float;precision highp int;flat in float vSurface;out vec4 frag;void main(){uint id=uint(vSurface+.5);frag=vec4(float(id&255u),float((id>>8u)&255u),float((id>>16u)&255u),255.)/255.;}`);
 buffer=gl.createBuffer();selectionTexture=gl.createTexture();pickTarget=gl.createFramebuffer();pickTexture=gl.createTexture();pickDepth=gl.createRenderbuffer();
}else showStatus('error_webgl',{},true);
function typedBuffer(value,Type){const binary=atob(value),bytes=new Uint8Array(binary.length);for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);return new Type(bytes.buffer);}
function setGeometry(msg){if(msg.request_id!==requestId||!previewPending||!!msg.apply_crochet!==pendingCrochet)return;
 stopPolling();previewPending=false;crochetCalculated=!!msg.apply_crochet;previewSignature=crochetCalculated?selectionSignature():'';
 if(!msg.apply_crochet)originalGeometry=msg;
 pendingCrochet=false;loadGeometry(msg);showStatus(crochetCalculated?'preview_ready':'choose_surface');refreshActionButtons();renderCanvas();}
function loadGeometry(msg){bounds=msg.bounds;lastGeometry=msg;
 const count=msg.meshes.reduce((sum,p)=>sum+(p.face_count||p.faces.length),0);vertexData=new Float32Array(count*30);let offset=0;maxSurfaceId=0;
 for(const part of msg.meshes){const palette={};for(const [slot,hex]of Object.entries(part.colors))palette[slot]=[1,3,5].map(k=>parseInt(hex.slice(k,k+2),16)/255);
  const packed=part.encoding==='base64-le',positions=packed?typedBuffer(part.vertices,Float32Array):part.vertices.flat(),normals=packed?typedBuffer(part.normals,Float32Array):part.normals.flat();
  const faces=packed?typedBuffer(part.faces,Uint32Array):part.faces.flat(),slots=packed?typedBuffer(part.slots,Uint32Array):part.slots;
  const surfaces=part.surface_ids?(packed?typedBuffer(part.surface_ids,Uint32Array):part.surface_ids):null;
  for(let i=0;i<faces.length;i++){const j=faces[i]*3,fi=Math.floor(i/3),color=palette[String(slots[fi])]||[.7,.55,.35],sid=surfaces?surfaces[fi]:0;
   for(let k=0;k<3;k++){vertexData[offset+k]=positions[j+k];vertexData[offset+3+k]=normals[j+k];vertexData[offset+6+k]=color[k];}
   vertexData[offset+9]=sid;maxSurfaceId=Math.max(maxSurfaceId,sid);offset+=10;}}
 vertexCount=count*3;
 if(gl){gl.bindBuffer(gl.ARRAY_BUFFER,buffer);gl.bufferData(gl.ARRAY_BUFFER,vertexData,gl.STATIC_DRAW);updateSelectionTexture();}
 document.getElementById('preview-empty').hidden=true;document.getElementById('viewer-hint').hidden=false;}
function updateSelectionTexture(){if(!gl)return;selectionWidth=Math.max(1,Math.ceil(Math.sqrt(maxSurfaceId+1)));const data=new Uint8Array(selectionWidth*selectionWidth);if(!lastGeometry?.apply_crochet)for(const id of selectedSurfaceIds)if(id<=maxSurfaceId)data[id]=255;
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,selectionTexture);gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,selectionWidth,selectionWidth,0,gl.RED,gl.UNSIGNED_BYTE,data);
 for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);}
function prepareProgram(p){gl.useProgram(p);gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 for(const [name,size,offset]of [['aPosition',3,0],['aNormal',3,12],['aColor',3,24],['aSurface',1,36]]){const loc=gl.getAttribLocation(p,name);if(loc<0)continue;gl.enableVertexAttribArray(loc);gl.vertexAttribPointer(loc,size,gl.FLOAT,false,40,offset);}
 const center=bounds[0].map((v,k)=>(v+bounds[1][k])/2),diagonal=Math.hypot(...bounds[1].map((v,k)=>v-bounds[0][k]));gl.uniform3fv(gl.getUniformLocation(p,'uCenter'),center);gl.uniform1f(gl.getUniformLocation(p,'uYaw'),rotY);gl.uniform1f(gl.getUniformLocation(p,'uPitch'),rotX);
 gl.uniform1f(gl.getUniformLocation(p,'uSpan'),Math.max(1,diagonal*.58)/Math.min(1,canvas.width/canvas.height)/zoom);gl.uniform1f(gl.getUniformLocation(p,'uAspect'),canvas.width/canvas.height);}
function renderCanvas(){if(!gl)return;const ratio=Math.min(2,window.devicePixelRatio||1),w=Math.max(1,Math.round(canvas.clientWidth*ratio)),h=Math.max(1,Math.round(canvas.clientHeight*ratio));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);if(!vertexCount)return;gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.DITHER);prepareProgram(program);
 gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,selectionTexture);gl.uniform1i(gl.getUniformLocation(program,'uSelection'),0);gl.uniform1i(gl.getUniformLocation(program,'uSelectionWidth'),selectionWidth);gl.drawArrays(gl.TRIANGLES,0,vertexCount);}
function pickSurface(clientX,clientY){if(!gl||!vertexCount||importPending||actionPending||applied)return 0;
 const rect=canvas.getBoundingClientRect(),x=Math.floor((clientX-rect.left)*canvas.width/rect.width),y=canvas.height-1-Math.floor((clientY-rect.top)*canvas.height/rect.height);if(x<0||y<0||x>=canvas.width||y>=canvas.height)return 0;
 gl.bindTexture(gl.TEXTURE_2D,pickTexture);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,canvas.width,canvas.height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.bindRenderbuffer(gl.RENDERBUFFER,pickDepth);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,canvas.width,canvas.height);gl.bindFramebuffer(gl.FRAMEBUFFER,pickTarget);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,pickTexture,0);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,pickDepth);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE){renderCanvas();return 0;}gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.disable(gl.BLEND);gl.disable(gl.DITHER);prepareProgram(pickProgram);gl.drawArrays(gl.TRIANGLES,0,vertexCount);
 const pixel=new Uint8Array(4);gl.readPixels(x,y,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);const id=pixel[0]+256*pixel[1]+65536*pixel[2];renderCanvas();return id;}
let pointer=null;
canvas.addEventListener('pointerdown',e=>{pointer={id:e.pointerId,x:e.clientX,y:e.clientY,lastX:e.clientX,lastY:e.clientY,drag:false};canvas.setPointerCapture(e.pointerId);});
canvas.addEventListener('pointermove',e=>{if(!pointer||pointer.id!==e.pointerId)return;if(Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>5)pointer.drag=true;if(pointer.drag){rotY+=(e.clientX-pointer.lastX)*.012;rotX=Math.max(-1.5,Math.min(1.5,rotX+(e.clientY-pointer.lastY)*.012));renderCanvas();}pointer.lastX=e.clientX;pointer.lastY=e.clientY;});
canvas.addEventListener('pointerup',e=>{if(pointer&&!pointer.drag){const id=pickSurface(e.clientX,e.clientY);if(id)selectSurfaceAt(id);}pointer=null;});canvas.addEventListener('pointercancel',()=>pointer=null);
canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(.25,Math.min(5,zoom*Math.exp(-e.deltaY*.001)));renderCanvas();},{passive:false});
"""

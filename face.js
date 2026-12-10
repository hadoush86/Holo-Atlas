/* Face tracking for Hologram mode: front camera -> MediaPipe face detector (both eyes) -> head position.
   Works wherever the browser allows the camera (e.g. Safari over HTTPS). The Claude viewer refuses the camera. */
(function(){
const FT=window.FaceTrack={live:false,state:'off',x:0,y:0,z:1,last:0,label:'',devs:[],di:-1,err:''};
/* One Euro filter: strong smoothing when still, low lag when moving */
function OE(mc,beta,dc){let x=null,dx=0,t=0;const al=(c,dt)=>{const r=2*Math.PI*c*dt;return r/(r+1)};
 return (v,now)=>{if(x===null){x=v;t=now;return v}const dt=Math.max(1e-3,(now-t)/1000);t=now;const d=(v-x)/dt;dx+=al(dc,dt)*(d-dx);const c=mc+beta*Math.abs(dx);x+=al(c,dt)*(v-x);return x}}
let fx=OE(1.2,6,1),fy=OE(1.2,6,1),fs=OE(.8,2,1);
let det=null,vid=null,stream=null,raf=0,bx=null,by=0,bz=0,t0=0,lastTs=-1,prev=null,cv=null,cx=null;
const base=new URL('face/',location.href).href;
const CDN='https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.2.3/',MODEL='https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite';
async function loadFrom(root,wasm,model){const m=await import(root+'vision_bundle.mjs');const fs=await m.FilesetResolver.forVisionTasks(wasm);
 const mk=d=>m.FaceDetector.createFromOptions(fs,{baseOptions:{modelAssetPath:model,delegate:d},runningMode:'VIDEO',minDetectionConfidence:.5});
 try{return await mk('GPU')}catch(e){return await mk('CPU')}}
async function loadDet(){if(det)return det;
 try{det=await loadFrom(base,base+'wasm',base+'bf.tflite')}catch(e){det=await loadFrom(CDN,CDN+'wasm',MODEL)}return det}
async function openCam(id){
 if(stream)stream.getTracks().forEach(t=>t.stop());
 const v={width:{ideal:640},height:{ideal:480},frameRate:{ideal:30}};if(id)v.deviceId={exact:id};else v.facingMode='user';
 stream=await navigator.mediaDevices.getUserMedia({video:v,audio:false});
 if(!vid){vid=document.createElement('video');vid.muted=true;vid.playsInline=true;vid.setAttribute('playsinline','');vid.setAttribute('muted','')}
 vid.srcObject=stream;await vid.play();const tr=stream.getVideoTracks()[0];FT.label=tr&&tr.label||'Camera';
 try{FT.devs=(await navigator.mediaDevices.enumerateDevices()).filter(d=>d.kind=='videoinput');const s=tr.getSettings&&tr.getSettings().deviceId;FT.di=Math.max(0,FT.devs.findIndex(d=>d.deviceId==s))}catch(e){}
 bx=null;if(FT.reset)FT.reset();return vid}
function loop(){raf=requestAnimationFrame(loop);if(!vid||vid.readyState<2||!det)return;const now=performance.now();
 if(vid.currentTime===lastTs)return;lastTs=vid.currentTime;let r;try{r=det.detectForVideo(vid,now)}catch(e){return}
 const d=r&&r.detections&&r.detections[0];if(!d||!d.keypoints||d.keypoints.length<2){FT.state=now-FT.last>800?'search':FT.state;draw(null);return}
 const a=d.keypoints[0],b=d.keypoints[1];let mx=fx((a.x+b.x)/2,now),my=fy((a.y+b.y)/2,now),sp=fs(Math.hypot(a.x-b.x,(a.y-b.y)*vid.videoHeight/vid.videoWidth),now);
 if(bx===null){bx=mx;by=my;bz=sp;t0=now}
 const dt=prev?Math.min(.2,(now-prev)/1000):0;prev=now;const k=1-Math.exp(-dt/((now-t0)<1500?.3:45));
 bx+=(mx-bx)*k;by+=(my-by)*k;bz+=(sp-bz)*k;
 const tH=Math.tan(31*Math.PI/180),tV=tH*vid.videoHeight/vid.videoWidth;FT.ax=-(mx-bx)*2*tH;FT.ay=-(my-by)*2*tV;FT.x=FT.ax/.35;FT.y=FT.ay/.35;FT.z=bz/Math.max(sp,1e-3);FT.raw={x:mx,y:my,s:sp};FT.last=now;FT.state='tracking';draw({mx,my,sp})}
function draw(f){if(!cx)return;const w=cv.width,h=cv.height;cx.save();cx.translate(w,0);cx.scale(-1,1);cx.drawImage(vid,0,0,w,h);cx.restore();
 if(f){cx.fillStyle='#7fe9ff';cx.shadowColor='#7fe9ff';cx.shadowBlur=8;cx.beginPath();cx.arc((1-f.mx)*w,f.my*h,4,0,7);cx.fill();cx.shadowBlur=0}}
FT.attach=c=>{cv=c;cx=c?c.getContext('2d'):null};
FT.start=async function(id){FT.err='';
 if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia){FT.state='nocam';FT.err='NoCameraAPI';return false}
 FT.state='asking';
 try{await openCam(id)}catch(e){FT.state='denied';FT.err=e&&e.name||'Error';return false}
 FT.state='loading';
 try{await loadDet()}catch(e){FT.state='failed';FT.err='Model: '+(e&&e.message||e);FT.stop();return false}
 FT.live=true;FT.state='search';cancelAnimationFrame(raf);loop();return true};
FT.next=async function(){if(!FT.devs.length)return false;const i=(FT.di+1)%FT.devs.length;try{await openCam(FT.devs[i].deviceId);FT.di=i;return true}catch(e){return false}};
FT.stop=function(){cancelAnimationFrame(raf);if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;FT.live=false;FT.state='off';if(vid)vid.srcObject=null};
FT.recenter=()=>{bx=null};FT.reset=()=>{fx=OE(1.2,6,1);fy=OE(1.2,6,1);fs=OE(.8,2,1);bx=null};
})();

/* Fantasy world: an imagined, enchanted version of each real map.
   Twenty original collectible creatures live here, each one unique and found in one region only, each inspired by a
   real animal, plant or place of that region: seven in the Seychelles, seven around the Cape and six in Dubai.
   They are built from parts in code (toon-shaded, with big blinking eyes) and every one carries visible magic:
   a turning rune circle, an aura, orbiting sparkles and particles of its element. */
(()=>{
const F=window.FANTASY={};
let T,root,scene,U,RAD,G,ENV,V,C,FL,on=false,info=null,crs=[],region='';
const PI=Math.PI,TAU=PI*2,clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sm=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)},
 hash=n=>{const s=Math.sin(n*127.1+311.7)*43758.5453;return s-Math.floor(s)};

/* ---------- toolkit ---------- */
function mstd(o){return new T.MeshStandardMaterial(Object.assign({roughness:.55,metalness:.05,vertexColors:true,side:T.DoubleSide},o))}
function glowM(c,i=2.5){return new T.MeshStandardMaterial({color:0,emissive:c,emissiveIntensity:i,roughness:1})}
/* a tube whose rings are rebuilt every frame from a spine (tail -> head) */
function tube(ns,nr,mat,cf,ref){const nv=(ns+1)*nr,pos=new Float32Array(nv*3),nor=new Float32Array(nv*3),cl=new Float32Array(nv*3),ix=[],cs=[],sn=[];
 for(let i=0;i<ns;i++)for(let j=0;j<nr;j++){const a=i*nr+j,b=i*nr+(j+1)%nr;ix.push(a,a+nr,b,b,a+nr,b+nr)}
 for(let j=0;j<nr;j++){const a=j/nr*TAU;cs.push(Math.cos(a));sn.push(Math.sin(a))}
 for(let i=0;i<=ns;i++)for(let j=0;j<nr;j++){const c=cf(i/ns,sn[j],cs[j],j);cl[(i*nr+j)*3]=c.r;cl[(i*nr+j)*3+1]=c.g;cl[(i*nr+j)*3+2]=c.b}
 const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(pos,3));g.setAttribute('normal',new T.BufferAttribute(nor,3));g.setAttribute('color',new T.BufferAttribute(cl,3));g.setIndex(ix);
 const m=new T.Mesh(g,mat);m.frustumCulled=false;m.castShadow=true;const Fr=[];for(let i=0;i<=ns;i++)Fr.push({p:V(),t:V(),s:V(),u:V()});m.F=Fr;m.ns=ns;
 const R0=ref||V(0,1,0);
 m.upd=(P,R,SX,SY)=>{for(let i=0;i<=ns;i++){const f=Fr[i];f.p.copy(P[i]);f.t.subVectors(P[Math.min(ns,i+1)],P[Math.max(0,i-1)]);if(f.t.lengthSq()<1e-14)f.t.set(0,0,1);f.t.normalize();
   f.s.crossVectors(R0,f.t);if(f.s.lengthSq()<1e-8)f.s.copy(i?Fr[i-1].s:V(1,0,0));f.s.normalize();f.u.crossVectors(f.t,f.s).normalize();
   const r=R[i],sx=SX?SX[i]:1,sy=SY?SY[i]:1;
   for(let j=0;j<nr;j++){const o=(i*nr+j)*3,cx=cs[j]*r*sx,cy=sn[j]*r*sy;
    pos[o]=f.p.x+f.s.x*cx+f.u.x*cy;pos[o+1]=f.p.y+f.s.y*cx+f.u.y*cy;pos[o+2]=f.p.z+f.s.z*cx+f.u.z*cy;
    const nx=f.s.x*cs[j]/sx+f.u.x*sn[j]/sy,ny=f.s.y*cs[j]/sx+f.u.y*sn[j]/sy,nz=f.s.z*cs[j]/sx+f.u.z*sn[j]/sy,l=Math.hypot(nx,ny,nz)||1;nor[o]=nx/l;nor[o+1]=ny/l;nor[o+2]=nz/l}}
  g.attributes.position.needsUpdate=true;g.attributes.normal.needsUpdate=true};
 return m}
const _m=()=>new T.Matrix4();let MM;
/* put an object on a spine frame, with an offset in that frame (x side, y up, z forward) */
function fix(o,f,x=0,y=0,z=0){MM.makeBasis(f.s,f.u,f.t);o.quaternion.setFromRotationMatrix(MM);o.position.copy(f.p).addScaledVector(f.s,x).addScaledVector(f.u,y).addScaledVector(f.t,z)}
const arr=n=>Array.from({length:n+1},()=>V());
/* flat polygon (x,z) as a double-sided mesh */
function poly(pts,mat){const s=new T.Shape();pts.forEach((p,i)=>i?s.lineTo(p[0],p[1]):s.moveTo(p[0],p[1]));const g=new T.ShapeGeometry(s).rotateX(PI/2);const m=new T.Mesh(g,mat);m.castShadow=true;return m}
/* soft round particle sprite material, coloured per point */
function ptsMat(add=true){return new T.ShaderMaterial({transparent:true,depthWrite:false,blending:add?T.AdditiveBlending:T.NormalBlending,uniforms:{uPR:{value:Math.min(2,devicePixelRatio||1)}},vertexColors:true,
 vertexShader:`attribute float aSize;attribute float aA;varying float vA;varying vec3 vC;uniform float uPR;void main(){vC=color;vA=aA;vec4 mv=modelViewMatrix*vec4(position,1.);gl_PointSize=aSize*uPR*1100./-mv.z;gl_Position=projectionMatrix*mv;}`,
 fragmentShader:`varying float vA;varying vec3 vC;void main(){float d=length(gl_PointCoord-.5);float a=smoothstep(.5,0.,d);gl_FragColor=vec4(vC,a*a*vA);}`})}
function ptsGeo(n){const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(new Float32Array(n*3),3));g.setAttribute('color',new T.BufferAttribute(new Float32Array(n*3),3));
 g.setAttribute('aSize',new T.BufferAttribute(new Float32Array(n),1));g.setAttribute('aA',new T.BufferAttribute(new Float32Array(n),1));return g}
/* a pool of short-lived particles (fire, spray, sparks) */
function emitter(n,add,colFn){const g=ptsGeo(n),p=new T.Points(g,ptsMat(add));p.frustumCulled=false;const P=[];for(let i=0;i<n;i++)P.push({l:0,m:1,p:V(),v:V(),s:0});let k=0;
 return{obj:p,emit(pos,vel,life,size,spread){const q=P[k];k=(k+1)%n;q.p.copy(pos);q.v.copy(vel).add(V((Math.random()-.5)*spread,(Math.random()-.5)*spread,(Math.random()-.5)*spread));q.l=life;q.m=life;q.s=size},
  tick(dt,grav=0,drag=0){const a=g.attributes,ps=a.position.array,cc=a.color.array,ss=a.aSize.array,aa=a.aA.array;
   for(let i=0;i<n;i++){const q=P[i];if(q.l>0){q.l-=dt;q.v.y-=grav*dt;q.v.multiplyScalar(1-drag*dt);q.p.addScaledVector(q.v,dt)}const u=1-Math.max(q.l,0)/q.m;
    ps[i*3]=q.p.x;ps[i*3+1]=q.p.y;ps[i*3+2]=q.p.z;const c=colFn(u);cc[i*3]=c[0];cc[i*3+1]=c[1];cc[i*3+2]=c[2];ss[i]=q.s*(c[3]||1);aa[i]=q.l>0?c[4]:0}
   a.position.needsUpdate=a.color.needsUpdate=a.aSize.needsUpdate=a.aA.needsUpdate=true}}}

/* ---------- reading the map: where the sea and the land have room ---------- */
let D={};
function fields(){const {n,sea,S,k}=info,cell=S*k/n,N=n*n,inD=new Uint8Array(N);
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){const x=((j+.5)/n-.5)*S*k,z=((i+.5)/n-.5)*S*k;inD[i*n+j]=Math.hypot(x,z)<RAD*.9?1:0}
 const df=want=>{const d=new Float32Array(N);for(let i=0;i<N;i++)d[i]=inD[i]&&sea[i]==want?1e9:0;const r2=1.4142;
  for(let i=0;i<n;i++)for(let j=0;j<n;j++){const o=i*n+j;if(!d[o])continue;let v=d[o];if(j)v=Math.min(v,d[o-1]+1);if(i){v=Math.min(v,d[o-n]+1);if(j)v=Math.min(v,d[o-n-1]+r2);if(j<n-1)v=Math.min(v,d[o-n+1]+r2)}d[o]=v}
  for(let i=n-1;i>=0;i--)for(let j=n-1;j>=0;j--){const o=i*n+j;if(!d[o])continue;let v=d[o];if(j<n-1)v=Math.min(v,d[o+1]+1);if(i<n-1){v=Math.min(v,d[o+n]+1);if(j<n-1)v=Math.min(v,d[o+n+1]+r2);if(j)v=Math.min(v,d[o+n-1]+r2)}d[o]=v}
  for(let i=0;i<N;i++)d[i]*=cell;return d};
 D={sea:df(1),land:df(0),cell}}
/* the best open spots, far apart from each other */
function spots(d,cnt,sep,minR=0){const {n,S,k}=info,c=[];for(let i=0;i<n;i+=2)for(let j=0;j<n;j+=2){const v=d[i*n+j];if(v>minR)c.push([v,i,j])}c.sort((a,b)=>b[0]-a[0]);const out=[];
 for(const [v,i,j] of c){const x=((j+.5)/n-.5)*S*k,z=((i+.5)/n-.5)*S*k;if(out.every(o=>Math.hypot(o.x-x,o.z-z)>sep)){out.push({x,z,r:v});if(out.length>=cnt)break}}return out}
function nearest(d,x0,z0,minR){const {n,S,k}=info;let best=null,bd=1e9;for(let i=0;i<n;i+=2)for(let j=0;j<n;j+=2){const v=d[i*n+j];if(v<minR)continue;const x=((j+.5)/n-.5)*S*k,z=((i+.5)/n-.5)*S*k,q=Math.hypot(x-x0,z-z0);if(q<bd){bd=q;best={x,z,r:v}}}return best}
const gy=(x,z)=>info.gy(x,z);
const mark=(...names)=>{for(const nm of names){const m=(info.marks||[]).find(m=>m.t==nm);if(m)return m}return null};
/* a closed wandering loop around a spot */
function loopPath(c,r,v,ph,yf,sq=.82){const w=v/r;return (t,o)=>{const a=t*w+ph;return o.set(c.x+Math.cos(a)*r+Math.cos(2.3*a+1)*r*.14,0,c.z+Math.sin(a)*r*sq+Math.sin(1.7*a)*r*.12).setY(yf(t,o))}}

/* ---------- creatures ---------- */
const col=h=>new T.Color(h);
function spineFrom(path,t,P,span){const n=P.length-1;for(let i=0;i<=n;i++)path(t-(n-i)/n*span,P[i]);return P}
function sideWiggle(P,amp,fn){const n=P.length-1,up=V(0,1,0),tg=V(),sd=V();for(let i=0;i<=n;i++){tg.subVectors(P[Math.min(n,i+1)],P[Math.max(0,i-1)]).normalize();sd.crossVectors(up,tg).normalize();P[i].addScaledVector(sd,amp*fn(i/n))}}

/* ---------- creature kit: original collectible monsters, built from parts and toon-shaded ---------- */
let GRAD=null,RUNE=null,GLOWT=null;
function grad(){if(!GRAD){GRAD=new T.DataTexture(new Uint8Array([86,86,86,255,160,160,160,255,236,236,236,255]),3,1);GRAD.minFilter=GRAD.magFilter=T.NearestFilter;GRAD.needsUpdate=true}return GRAD}
/* bright, slightly glossy vinyl-toy look that takes the scene's light like everything else */
const tm=(c,o={})=>new T.MeshStandardMaterial(Object.assign({color:c,roughness:.5,metalness:0,emissive:c,emissiveIntensity:.07},o));
const gw=c=>new T.MeshBasicMaterial({color:c,toneMapped:false});
const tmd=(c,o={})=>tm(c,Object.assign({side:T.DoubleSide},o));
function ell(p,m,rx,ry,rz,x=0,y=0,z=0,seg=18){const o=new T.Mesh(new T.SphereGeometry(1,seg,Math.max(8,seg*.6|0)),m);o.scale.set(rx,ry,rz);o.position.set(x,y,z);o.castShadow=true;p.add(o);return o}
function cone(p,m,r,h,x=0,y=0,z=0,ax=0,ay=0,az=0,seg=10){const o=new T.Mesh(new T.ConeGeometry(r,h,seg).translate(0,h/2,0),m);o.position.set(x,y,z);o.rotation.set(ax,ay,az);o.castShadow=true;p.add(o);return o}
function cyl(p,m,r0,r1,h,x=0,y=0,z=0,ax=0,ay=0,az=0){const o=new T.Mesh(new T.CylinderGeometry(r1,r0,h,10).translate(0,h/2,0),m);o.position.set(x,y,z);o.rotation.set(ax,ay,az);o.castShadow=true;p.add(o);return o}
function piv(p,x=0,y=0,z=0){const g=new T.Group();g.position.set(x,y,z);p.add(g);return g}
/* a leaf, petal, feather or fin pointing along dir from (x,y,z) */
function leaf(p,m,len,wid,x,y,z,dir,th=.16){const o=new T.Mesh(new T.SphereGeometry(1,12,8).scale(wid,wid*th,len/2).translate(0,0,len/2),m);o.position.set(x,y,z);o.quaternion.setFromUnitVectors(V(0,0,1),dir.clone().normalize());o.castShadow=true;p.add(o);return o}
function flat(p,m,pts,x=0,y=0,z=0){const o=poly(pts,m);o.position.set(x,y,z);p.add(o);return o}
const mirror=pts=>pts.map(([x,z])=>[-x,z]).reverse();
/* big glossy anime eyes: white, coloured iris, pupil and two highlights; they blink */
const EB=()=>new T.MeshBasicMaterial({color:0x0b0b14}),SH=()=>new T.MeshBasicMaterial({color:0xffffff});
function eye(p,x,y,z,r,iris,c){const e=new T.Group();e.position.set(x,y,z);e.quaternion.setFromUnitVectors(V(0,0,1),V(x-c.x,y-c.y,z-c.z).normalize());p.add(e);
 ell(e,tm(0xffffff,{emissive:0x5a5a5a}),r,r*1.12,r*.55,0,0,0,16);ell(e,tm(iris,{emissive:iris,emissiveIntensity:.3}),r*.7,r*.8,r*.32,0,-r*.05,r*.34,14);
 ell(e,EB(),r*.38,r*.46,r*.2,0,-r*.05,r*.5,12);ell(e,SH(),r*.21,r*.21,r*.1,r*.25,r*.3,r*.62,8);ell(e,SH(),r*.1,r*.1,r*.05,-r*.22,-r*.32,r*.6,6);return e}
const pulse=(m,k)=>m.scale.copy(m.userData.s0||(m.userData.s0=m.scale.clone())).multiplyScalar(k);
function blink(E,t,s){const k=((t*.23+s)%1)<.028?.12:1;for(const e of E)e.scale.y=k}
const hop=(t,f)=>Math.abs(Math.sin(t*f));
function glowTex(){if(GLOWT)return GLOWT;const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,0,64,64,64);
 r.addColorStop(0,'rgba(255,255,255,1)');r.addColorStop(.3,'rgba(255,255,255,.5)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128);return GLOWT=new T.CanvasTexture(c)}
/* a summoning circle: rings, a hexagram and a band of glyphs */
function runeTex(){if(RUNE)return RUNE;const c=document.createElement('canvas');c.width=c.height=512;const g=c.getContext('2d');g.translate(256,256);g.strokeStyle=g.fillStyle='#fff';g.shadowColor='#fff';g.shadowBlur=10;
 const ring=(r,w)=>{g.lineWidth=w;g.beginPath();g.arc(0,0,r,0,TAU);g.stroke()};ring(238,7);ring(204,3);ring(118,3);ring(58,2);
 const tri=a0=>{g.beginPath();for(let i=0;i<=3;i++){const a=a0+i*TAU/3;g[i?'lineTo':'moveTo'](Math.cos(a)*204,Math.sin(a)*204)}g.lineWidth=3;g.stroke()};tri(-PI/2);tri(PI/2);
 for(let i=0;i<24;i++){g.save();g.rotate(i/24*TAU);g.translate(221,0);g.lineWidth=3;g.beginPath();const k=i%3;
  if(k==0)g.arc(0,0,6,0,TAU);else if(k==1){g.moveTo(-8,0);g.lineTo(0,-7);g.lineTo(8,0);g.lineTo(0,7);g.closePath()}else{g.moveTo(-7,-6);g.lineTo(7,6);g.moveTo(-7,6);g.lineTo(7,-6)}g.stroke();g.restore()}
 for(let i=0;i<6;i++){const a=i/6*TAU+PI/6;g.beginPath();g.arc(Math.cos(a)*150,Math.sin(a)*150,14,0,TAU);g.lineWidth=3;g.stroke()}
 return RUNE=new T.CanvasTexture(c)}
/* each element sheds its own particles: bubbles, embers, leaves, sparks, snow, sand... */
const PFX={
 tide:{c:u=>[.75,.97,1,1,(1-u)*.75],v:()=>V(0,.05,0),l:1.6,s:.26,sp:.03,g:0},
 abyss:{c:u=>[.62,.42,1,1+u,(1-u)*.8],v:()=>V(0,.03,0),l:1.8,s:.3,sp:.03},
 wild:{c:u=>[.55+.4*u,.95,.35,1,(1-u)*.85],v:()=>V(0,.035,0),l:2.2,s:.22,sp:.06,g:.012},
 flame:{c:u=>[1,.75-.45*u,.25*(1-u),1-.4*u,1-u],v:()=>V(0,.09,0),l:1.1,s:.27,sp:.04},
 storm:{c:u=>[1,1,.55+.45*(1-u),.8,1-u],v:()=>V(0,.02,0),l:.35,s:.2,sp:.35},
 spirit:{c:u=>[.65,1,.95,1.3,Math.sin(u*PI)*.7],v:()=>V(0,.04,0),l:2.4,s:.3,sp:.03},
 sky:{c:u=>[1,.96,.8,1,(1-u)*.6],v:()=>V(0,.01,0),l:1.4,s:.24,sp:.05},
 mirage:{c:u=>{const h=u*6;return[.75+.25*Math.sin(h),.55+.4*Math.sin(h+2),1,1,Math.sin(u*PI)*.9]},v:()=>V(0,.03,0),l:1.6,s:.21,sp:.06},
 star:{c:u=>[1,.93,.65,1+Math.sin(u*20)*.4,Math.sin(u*PI)],v:()=>V(0,.025,0),l:1.8,s:.24,sp:.05},
 stone:{c:u=>[1,.78,.86,.9,Math.sin(u*PI)*.85],v:()=>V(0,.02,0),l:1.6,s:.21,sp:.05},
 frost:{c:u=>[.85,.95,1,1,(1-u)*.9],v:()=>V(0,.02,0),l:2,s:.22,sp:.06,g:.025},
 sand:{c:u=>[1,.84,.55,.9,(1-u)*.8],v:()=>V(0,.05,0),l:1,s:.22,sp:.08,g:.1}};
function magic(g,el,u){const E=EL[el],ca=new T.Color(E.a),P=PFX[el]||PFX.star;
 const ring=new T.Mesh(new T.PlaneGeometry(1,1).rotateX(-PI/2),new T.MeshBasicMaterial({map:runeTex(),color:ca,transparent:true,opacity:.8,blending:T.AdditiveBlending,depthWrite:false}));ring.renderOrder=5;g.add(ring);
 const aura=new T.Sprite(new T.SpriteMaterial({map:glowTex(),color:ca,transparent:true,opacity:.3,blending:T.AdditiveBlending,depthWrite:false}));aura.scale.setScalar(u*3.2);g.add(aura);
 const N=20,sg=ptsGeo(N),spk=new T.Points(sg,ptsMat(true));spk.frustumCulled=false;g.add(spk);
 const em=emitter(56,true,P.c);g.add(em.obj);let acc=0;const vv=V(),pp=V();
 return(t,dt,c,gy0,fly)=>{ring.position.set(c.x,fly?c.y-u*.5:gy0+.003,c.z);ring.scale.setScalar(u*(fly?3.4:4.6));ring.rotation.y=t*.45;ring.material.opacity=.5+.25*Math.sin(t*2.2);
  aura.position.copy(c);aura.material.opacity=.1+.05*Math.sin(t*3);
  const A=sg.attributes;for(let i=0;i<N;i++){const s0=hash(i*1.31+3),s1=hash(i*2.17+5),s2=hash(i*3.71+7),a=s0*TAU+t*(.7+s1*.8)*(i%2?1:-1),r=u*(1.6+s2*.9);
   A.position.array[i*3]=c.x+Math.cos(a)*r;A.position.array[i*3+1]=c.y+u*(-.8+1.8*s1)+Math.sin(t*1.7+s0*9)*u*.3;A.position.array[i*3+2]=c.z+Math.sin(a)*r;
   A.color.array[i*3]=.6+.4*ca.r;A.color.array[i*3+1]=.6+.4*ca.g;A.color.array[i*3+2]=.6+.4*ca.b;A.aSize.array[i]=u*(.3+.22*s2);A.aA.array[i]=.35+.65*Math.max(0,Math.sin(t*(2+s1*3)+s0*30))}
  for(const k of ['position','color','aSize','aA'])A[k].needsUpdate=true;
  acc+=Math.min(dt,.2);while(acc>.07){acc-=.07;pp.copy(c).add(V((Math.random()-.5)*u*1.6,(Math.random()-.5)*u*1.2,(Math.random()-.5)*u*1.6));vv.copy(P.v()).multiplyScalar(u*20);em.emit(pp,vv,P.l,P.s*u,P.sp*u*20)}
  em.tick(dt,(P.g||0)*u*20,.3)}}

/* one creature: its model (built in body units, feet at y=0, facing +z), how it moves, and its magic */
function critter(nm,sp,sc=1){const D=SPEC[nm],tc=TC[nm],u=D.u*sc,g=new T.Group(),b=new T.Group();b.rotation.order='YXZ';g.add(b);b.scale.setScalar(u);
 const ctx={u,g,b,y:0,gy:0,mode:D.mode};const anim=D.build(b,ctx)||(()=>{});const mg=magic(g,tc.e,u);
 const fly=D.mode=='fly',sea=D.mode=='sea',r=fly?(sp.R||Math.min(RAD*.5,1.2)):Math.max(.02,Math.min((sp.r||.3)*(sea?.55:.5),D.rmax||.3));
 const path=loopPath(sp,r,D.v||.03,hash(tc.no*3.7)*TAU,()=>0,D.sq||.82),pa=V(),pb=V(),anc=V();let yaw=0,bank=0,first=true;ctx.path=(tt,o)=>sp.fig?o.set(sp.x,0,sp.z+(tt-ctx.t)*(D.v||.03)):path(tt,o);
 const alt=fly?Math.max(info.maxY,.12)+(D.alt||.3):D.alt||0;
 return{obj:g,anchor:()=>anc,tick(t,dt){ctx.t=t;if(sp.fig){pa.set(sp.x,0,sp.z);pb.set(sp.x,0,sp.z+1)}else{path(t,pa);path(t+.15,pb)}const g0=Math.max(gy(pa.x,pa.z),0),ty=Math.atan2(pb.x-pa.x,pb.z-pa.z);let d=ty-yaw;d=Math.atan2(Math.sin(d),Math.cos(d));
  if(first){yaw=ty;d=0;first=false}yaw+=d*Math.min(1,dt*5);bank+=(clamp(-d*3,-.6,.6)-bank)*Math.min(1,dt*3);
  const y=sea?0:fly?alt+Math.sin(t*.8+tc.no)*.04:g0+alt;ctx.y=y;ctx.gy=g0;
  b.position.set(pa.x,y,pa.z);b.rotation.set(0,yaw,fly?bank:0);b.scale.setScalar(u);anim(t,dt,ctx);
  anc.set(b.position.x,b.position.y+u*(D.ah||1),b.position.z);mg(t,dt,anc,sea?0:g0,fly)}}}

/* the twenty: seven of the Seychelles, seven of the Cape, six of Dubai */
const SPEC={
/* Seychelles */
cocobun:{u:.05,mode:'land',v:.022,ah:.9,build(b){const sh=tm(0x6e3c1e,{emissive:0x1c0b03}),dk=tm(0x2c160a),lf=tmd(0x45c459),pk=tm(0xff8fae);
 ell(b,sh,.62,.8,.66,-.47,.82,0);ell(b,sh,.62,.8,.66,.47,.82,0);ell(b,dk,.07,.72,.6,0,.86,.03);
 const E=[eye(b,-.4,1.0,.6,.2,0x2fd46b,V(-.47,.82,0)),eye(b,.4,1.0,.6,.2,0x2fd46b,V(.47,.82,0))];
 ell(b,pk,.13,.07,.05,-.66,.7,.5);ell(b,pk,.13,.07,.05,.66,.7,.5);ell(b,dk,.09,.05,.04,0,.68,.6);
 for(const s of [-1,1])ell(b,dk,.2,.09,.26,s*.36,.06,.12);
 const top=piv(b,0,1.5,-.05),fr=[];for(let i=0;i<5;i++){const p=piv(top);p.rotation.y=i/5*TAU+.3;fr.push(leaf(p,lf,1.05,.22,0,0,0,V(0,.9,.55)))}
 const orb=ell(b,gw(0x9dff7a),.1,.1,.1,0,2.25,0,10);
 return(t,dt,c)=>{const h=hop(t,4.2);c.b.position.y+=h*.7*c.u;c.b.scale.set(c.u*(1+.08*(1-h)),c.u*(1-.1*(1-h)),c.u*(1+.08*(1-h)));
  fr.forEach((f,i)=>f.parent.rotation.x=Math.sin(t*4.2+i)*.12-(1-h)*.15);orb.position.y=2.25+Math.sin(t*3)*.08;blink(E,t,.1)}}},
tortelder:{u:.06,mode:'land',v:.009,ah:1.1,rmax:.18,build(b){const sh=tm(0x7a6040),rim=tm(0x4e3c27),moss=tm(0x58a83e),sk=tm(0x8d927f),wh=tm(0xf2f2ee);
 const dome=new T.Mesh(new T.SphereGeometry(1,24,12,0,TAU,0,PI/2),sh);dome.scale.set(1.15,.85,1.3);dome.position.y=.42;dome.castShadow=true;b.add(dome);
 const tr=new T.Mesh(new T.TorusGeometry(1,.09,8,32).rotateX(PI/2),rim);tr.scale.set(1.15,1,1.3);tr.position.y=.42;b.add(tr);
 for(let i=0;i<6;i++){const a=i/6*TAU;ell(b,rim,.2,.06,.2,Math.cos(a)*.72,.98,Math.sin(a)*.8)}
 ell(b,moss,.82,.26,.9,0,1.13,-.05);const L=[];for(let i=0;i<4;i++){const a=i/4*TAU+.5;L.push(ell(b,gw(0x8ff8ff),.09,.12,.09,Math.cos(a)*.45,1.4,Math.sin(a)*.5,10))}
 cone(b,gw(0xc9a6ff),.09,.36,.15,1.3,.15,.2,0,-.2,6);
 const legs=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.72,.5,z*.68);cyl(p,sk,.22,.2,.5,0,-.5,0);ell(p,sk,.24,.1,.26,0,-.5,.05);return p});
 const hd=piv(b,0,.55,1.3);cyl(hd,sk,.2,.17,.45,0,0,-.1,PI/2-.4,0,0);ell(hd,sk,.36,.32,.4,0,.25,.32);ell(hd,wh,.16,.2,.1,0,.03,.6);
 const E=[eye(hd,-.16,.35,.62,.11,0x7a4b1a,V(0,.25,.32)),eye(hd,.16,.35,.62,.11,0x7a4b1a,V(0,.25,.32))];ell(hd,wh,.1,.03,.06,-.16,.49,.58);ell(hd,wh,.1,.03,.06,.16,.49,.58);
 cone(b,sk,.1,.3,0,.4,-1.3,-PI/2-.3,0,0);
 return(t,dt,c)=>{legs.forEach((l,i)=>l.rotation.x=Math.sin(t*3+(i%2^(i>>1))*PI)*.3);hd.rotation.x=Math.sin(t*1.5)*.08;hd.rotation.y=Math.sin(t*.7)*.25;
  L.forEach((l,i)=>pulse(l,.8+.3*Math.sin(t*2+i*1.7)));blink(E,t,.4)}}},
glimmanta:{u:.07,mode:'sea',v:.05,ah:.4,rmax:.5,build(b){const nv=tmd(0x1d3f78),wh=tm(0xeef4fb),gl=gw(0x6ff4ff);
 ell(b,nv,1.0,.22,.82,0,.2,0);ell(b,wh,.9,.15,.72,0,.12,0);
 const W=[1,-1].map(s=>{const p=piv(b,s*.6,.2,0);const pts=[[0,.55],[1.95,-.05],[1.55,-.38],[0,-.6]];flat(p,nv,s>0?pts:mirror(pts));
  for(let i=0;i<3;i++)ell(p,gl,.07,.03,.07,s*(.5+i*.42),.02,-.08-i*.06,8);return{p,s}});
 for(const s of [-1,1]){cone(b,nv,.1,.5,s*.38,.18,.75,PI/2-.3,0,s*.3)}cyl(b,nv,.04,.01,1.4,0,.18,-.7,-PI/2,0,0);
 for(let i=0;i<5;i++)ell(b,gl,.06,.03,.06,(hash(i*3)-.5)*.9,.42,(hash(i*7)-.5)*.8,8);
 const E=[eye(b,-.62,.24,.5,.13,0x2a8cff,V(0,.2,0)),eye(b,.62,.24,.5,.13,0x2a8cff,V(0,.2,0))];
 return(t,dt,c)=>{W.forEach(w=>w.p.rotation.z=w.s*Math.sin(t*2.4)*.45);const lp=(t/11+.3)%1;
  if(lp<.12){const k=lp/.12;c.b.position.y=Math.sin(k*PI)*c.u*7;c.b.rotation.x=-(.6-k*1.2)}else{c.b.position.y=c.u*.02+Math.sin(t*1.3)*c.u*.06;c.b.rotation.x=0}blink(E,t,.7)}}},
mangowing:{u:.045,mode:'fly',v:.16,alt:.28,ah:.4,build(b){const fu=tm(0xc4692c),be=tm(0xe9a65e),dk=tm(0x3a2112),mem=tmd(0x5c2c18,{transparent:true,opacity:.92});
 ell(b,fu,.55,.62,.55);ell(b,be,.4,.45,.32,0,-.05,.3);const hd=piv(b,0,.72,.22);ell(hd,fu,.5,.46,.48);cone(hd,fu,.17,.34,0,-.06,.38,PI/2,0,0);ell(hd,dk,.07,.05,.05,0,-.06,.74);
 for(const s of [-1,1]){cone(hd,dk,.13,.36,s*.3,.3,-.05,0,0,-s*.3);}const E=[eye(hd,-.2,.1,.38,.14,0x3b220c,V(0,0,0)),eye(hd,.2,.1,.38,.14,0x3b220c,V(0,0,0))];
 const W=[1,-1].map(s=>{const p=piv(b,s*.42,.25,0);const pts=[[0,.35],[1.0,.62],[1.95,.2],[1.6,-.28],[1.22,-.06],[.86,-.46],[.46,-.16],[0,-.42]];flat(p,mem,s>0?pts:mirror(pts));return{p,s}});
 const mg=ell(b,gw(0xffb21c),.22,.28,.22,0,-.78,.1,12);leaf(b,tmd(0x3fae4a),.3,.1,0,-.5,.1,V(.3,1,0));
 return(t,dt,c)=>{W.forEach(w=>w.p.rotation.z=w.s*Math.sin(t*7)*.75);c.b.position.y+=Math.sin(t*7+1)*c.u*.25;mg.rotation.z=Math.sin(t*2)*.2;blink(E,t,.2)}}},
mirabec:{u:.042,mode:'fly',v:.12,alt:.12,ah:.3,build(b){const bd=tm(0x3d3432),bk=tm(0xd9d0c6),dk=tm(0x221c1b);
 ell(b,bd,.5,.55,.75);const hd=piv(b,0,.48,.55);ell(hd,bd,.45,.42,.45);cone(hd,bk,.16,.38,0,-.05,.36,PI/2+.55,0,0);
 const E=[eye(hd,-.26,.1,.33,.13,0xffa92e,V(0,0,0)),eye(hd,.26,.1,.33,.13,0xffa92e,V(0,0,0))];
 for(let i=0;i<3;i++)leaf(hd,bd,.4,.08,(i-1)*.1,.36,-.05,V((i-1)*.3,1,-.5));
 const W=[1,-1].map(s=>{const p=piv(b,s*.4,.15,0);const pts=[[0,.4],[1.35,.1],[1.7,-.42],[1.0,-.55],[0,-.4]];flat(p,tmd(0x332b29),s>0?pts:mirror(pts));return{p,s}});
 const TL=[];for(let i=0;i<5;i++){const m=tm(0xffffff,{emissive:0xff00ff,emissiveIntensity:.9});TL.push({m,l:leaf(b,m,1.3+(2-Math.abs(i-2))*.25,.1,(i-2)*.1,-.05,-.6,V((i-2)*.18,-.35,-1))})}
 return(t,dt,c)=>{W.forEach(w=>w.p.rotation.z=w.s*Math.sin(t*6)*.6);TL.forEach((f,i)=>{f.m.emissive.setHSL((t*.15+i/5)%1,1,.5);f.m.color.setHSL((t*.15+i/5)%1,.7,.6)});blink(E,t,.5)}}},
coralette:{u:.045,mode:'sea',v:.025,ah:1.2,rmax:.25,build(b){const sk=tm(0xff8a5c),be=tm(0xffd0a0),fin=tmd(0xff6fa8,{transparent:true,opacity:.8,emissive:0xff3f8a,emissiveIntensity:.4});
 const hd=piv(b,0,1.4,.1);ell(hd,sk,.32,.3,.4);cyl(hd,sk,.12,.08,.4,0,-.05,.25,PI/2,0,0);
 const E=[eye(hd,-.2,.08,.18,.11,0x5a2bd6,V(0,0,0)),eye(hd,.2,.08,.18,.11,0x5a2bd6,V(0,0,0))];
 for(let i=0;i<3;i++){const p=piv(hd,(i-1)*.14,.25,-.05);cone(p,sk,.05,.38,0,0,0,(i-1)*.0,0,(i-1)*-.45);ell(p,gw(0xfff07a),.06,.06,.06,(i-1)*-.16,.4,0,8);cone(p,sk,.03,.18,0,.2,0,0,0,(1-i)*.8+.4)}
 ell(b,sk,.38,.42,.36,0,1.0,0);ell(b,be,.26,.34,.2,0,.98,.2);ell(b,sk,.3,.32,.3,0,.62,-.05);
 const tl=[];for(let i=0;i<8;i++){const p=piv(b,0,.38-i*.05,-.1-i*.02);tl.push(ell(p,sk,.22-i*.022,.22-i*.022,.22-i*.022))}
 const df=leaf(b,fin,.5,.25,0,.95,-.3,V(0,.3,-1),.06);
 return(t,dt,c)=>{c.b.position.y=-c.u*.12+Math.sin(t*1.6)*c.u*.1;tl.forEach((s,i)=>{const a=i*.55+Math.sin(t*2+i*.6)*.15;s.parent.position.set(0,.38-Math.sin(a)*.32,-.12-(1-Math.cos(a))*.32)});
  df.rotation.z=Math.sin(t*14)*.4;hd.rotation.x=Math.sin(t*.9)*.12;blink(E,t,.9)}}},
granibble:{u:.055,mode:'land',v:.012,ah:1.1,rmax:.2,build(b){const geo=new T.IcosahedronGeometry(1,2),p=geo.attributes.position,cl=[];
 for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),n=1+.1*(hash(Math.round(x*4)*7+Math.round(y*4)*13+Math.round(z*4)*31)-.5);p.setXYZ(i,x*n,y*n,z*n);const s=hash(i*.37),k=s<.15?.55:s<.3?1.08:.9;cl.push(.86*k,.6*k,.55*k)}
 geo.setAttribute('color',new T.Float32BufferAttribute(cl,3));geo.computeVertexNormals();const rk=new T.Mesh(geo,tm(0xffffff,{vertexColors:true}));rk.scale.set(1,.85,.95);rk.position.y=.85;rk.castShadow=true;b.add(rk);
 ell(b,tm(0x5aa63f),.68,.2,.68,0,1.55,-.08);const cr=tm(0xffb3d6,{emissive:0xff5fae,emissiveIntensity:.9,transparent:true,opacity:.92});
 for(const s of [-1,1]){const m=new T.Mesh(new T.OctahedronGeometry(.2,0).scale(.6,1.6,.6),cr);m.position.set(s*.4,1.75,.15);m.rotation.z=-s*.4;b.add(m)}
 const E=[eye(b,-.34,1.05,.74,.16,0x1fe0c8,V(0,.85,0)),eye(b,.34,1.05,.74,.16,0x1fe0c8,V(0,.85,0))];
 const A=[1,-1].map(s=>{const p=piv(b,s*.92,.75,.1);const g2=new T.Mesh(new T.IcosahedronGeometry(.26,0),tm(0xc98d82));g2.position.y=-.2;p.add(g2);return p});
 for(const s of [-1,1])ell(b,tm(0x9c6e66),.26,.14,.3,s*.38,.08,.12,6);
 return(t,dt,c)=>{const h=hop(t,2.4);c.b.position.y+=h*.45*c.u;c.b.scale.set(c.u*(1+.1*(1-h)),c.u*(1-.12*(1-h)),c.u*(1+.1*(1-h)));A.forEach((a,i)=>a.rotation.x=Math.sin(t*4.8+i*PI)*.5);blink(E,t,.3)}}},
/* Cape */
boulderbill:{u:.045,mode:'land',v:.018,ah:1.4,rmax:.18,build(b){const bl=tm(0x1c1d24),wh=tm(0xf7f7f5),pk=tm(0xff8fa3,{emissive:0xff6f8a,emissiveIntensity:.3}),ic=tm(0xaeeeff,{emissive:0x4fc8ff,emissiveIntensity:.5});
 ell(b,bl,.62,.85,.6,0,.85,0);ell(b,wh,.5,.72,.32,0,.8,.32);ell(b,bl,.5,.05,.3,0,1.08,.38);for(let i=0;i<4;i++)ell(b,bl,.035,.035,.02,(hash(i)-.5)*.5,.6+hash(i*3)*.4,.62);
 const hd=piv(b,0,1.72,.05);ell(hd,bl,.45,.42,.43);for(const s of [-1,1])ell(hd,wh,.13,.32,.28,s*.32,.05,.08);
 const E=[eye(hd,-.18,.08,.36,.1,0x2a2a33,V(0,0,0)),eye(hd,.18,.08,.36,.1,0x2a2a33,V(0,0,0))];for(const s of [-1,1])ell(hd,pk,.1,.05,.06,s*.2,.2,.33);
 cone(hd,bl,.09,.32,0,-.06,.38,PI/2,0,0);ell(b,ic,.48,.09,.46,0,1.38,.02,16);const pend=new T.Mesh(new T.OctahedronGeometry(.13,0).scale(.7,1.3,.7),gw(0x9ff2ff));pend.position.set(0,1.2,.5);b.add(pend);
 const F=[1,-1].map(s=>{const p=piv(b,s*.6,1.15,0);ell(p,bl,.08,.45,.22,0,-.38,0);return{p,s}});for(const s of [-1,1])ell(b,tm(0x2b2b30),.2,.07,.3,s*.25,.05,.22);
 return(t,dt,c)=>{c.b.rotation.z=Math.sin(t*6)*.13;c.b.position.y+=hop(t,6)*.12*c.u;F.forEach(f=>f.p.rotation.z=f.s*(.25+Math.sin(t*6+f.s)*.25));pend.rotation.y=t*2;blink(E,t,.15)}}},
protix:{u:.05,mode:'land',v:.03,ah:1.3,rmax:.25,build(b){const ru=tm(0xc8533a),cr=tm(0xfff0dc),dk=tm(0x3a1e16),pe=tm(0xf27a97,{emissive:0xff4f7a,emissiveIntensity:.25}),pt=tm(0xffe4ec);
 ell(b,ru,.45,.45,.85,0,.78,0);ell(b,cr,.3,.34,.3,0,.74,.55);
 const hd=piv(b,0,1.25,.85);ell(hd,ru,.45,.42,.45);cone(hd,cr,.17,.42,0,-.08,.35,PI/2,0,0);ell(hd,dk,.07,.06,.06,0,-.08,.78);
 for(const s of [-1,1]){cone(hd,ru,.16,.48,s*.24,.3,-.05,-.1,0,-s*.28);cone(hd,pt,.09,.3,s*.24,.33,-.0,-.1,0,-s*.28)}
 const E=[eye(hd,-.2,.08,.36,.12,0x22d68a,V(0,0,0)),eye(hd,.2,.08,.36,.12,0x22d68a,V(0,0,0))];
 for(let i=0;i<14;i++){const a=i/14*TAU,d=V(Math.cos(a),Math.sin(a)+.25,-.35);leaf(b,i%2?pe:pt,.55,.13,Math.cos(a)*.3,1.05+Math.sin(a)*.3,.62,d,.25)}
 const tl=piv(b,0,.9,-.75);tl.rotation.x=.5;ell(tl,ru,.25,.25,.55,0,0,-.5);for(let i=0;i<10;i++){const a=i/10*TAU;leaf(tl,pe,.32,.09,Math.cos(a)*.12,Math.sin(a)*.12,-1.0,V(Math.cos(a),Math.sin(a),-.8),.25)}
 const core=ell(tl,gw(0xffa040),.13,.13,.13,0,0,-1.08,10);
 const legs=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.24,.55,z*.42);cyl(p,dk,.09,.08,.55,0,-.55,0);return p});
 return(t,dt,c)=>{legs.forEach((l,i)=>l.rotation.x=Math.sin(t*7+(i%2^(i>>1))*PI)*.45);tl.rotation.y=Math.sin(t*3)*.35;pulse(core,.8+.35*Math.abs(Math.sin(t*5)));c.b.position.y+=hop(t,7)*.06*c.u;hd.rotation.z=Math.sin(t*1.3)*.1;blink(E,t,.35)}}},
tablefluff:{u:.06,mode:'fly',v:.06,alt:.05,ah:.95,build(b){const wl=tm(0xf6f8fd,{emissive:0x30344a,emissiveIntensity:.15}),fc=tm(0x4b5162),gd=tm(0xe5b452,{emissive:0x7a4a10,emissiveIntensity:.3});
 const P=[];[[0,.9,0,.62],[.5,.85,.15,.48],[-.5,.85,.15,.48],[.3,1.25,-.15,.45],[-.3,1.25,-.15,.45],[0,.75,-.5,.5],[.45,.95,-.35,.42],[-.45,.95,-.35,.42],[0,1.35,.2,.4]].forEach(([x,y,z,r])=>P.push(ell(b,wl,r,r,r,x,y,z,14)));
 const hd=piv(b,0,.95,.62);ell(hd,fc,.36,.4,.3);const E=[eye(hd,-.15,.06,.22,.1,0x7fd0ff,V(0,0,0)),eye(hd,.15,.06,.22,.1,0x7fd0ff,V(0,0,0))];
 for(const s of [-1,1]){const h=new T.Mesh(new T.TorusGeometry(.17,.055,8,16,PI*1.4),gd);h.position.set(s*.33,.28,-.05);h.rotation.set(0,s*PI/2,s*.6);hd.add(h)}
 const LG=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.3,.45,z*.3);cyl(p,fc,.06,.05,.35,0,-.35,0);return p});
 return(t,dt,c)=>{P.forEach((p,i)=>p.scale.setScalar(p.userData.r||(p.userData.r=p.scale.x)).multiplyScalar(1+.05*Math.sin(t*2+i)));LG.forEach((l,i)=>l.rotation.x=Math.sin(t*2.5+i)*.3);hd.rotation.y=Math.sin(t*.8)*.3;blink(E,t,.65)}}},
dassling:{u:.04,mode:'land',v:.014,ah:1.1,rmax:.15,build(b){const fu=tm(0x8b7258),be=tm(0xd2b892),dk=tm(0x4a3828);
 ell(b,fu,.7,.58,.85,0,.58,0);ell(b,be,.5,.4,.5,0,.48,.32);const hd=piv(b,0,.95,.62);ell(hd,fu,.48,.44,.45);ell(hd,dk,.16,.12,.12,0,-.07,.42);
 for(const s of [-1,1])ell(hd,fu,.11,.13,.05,s*.32,.34,-.08);const E=[eye(hd,-.2,.1,.36,.12,0x3a2414,V(0,0,0)),eye(hd,.2,.1,.36,.12,0x3a2414,V(0,0,0))];
 const gem=new T.Mesh(new T.OctahedronGeometry(.16,0),gw(0xffc24a));gem.position.set(0,1.17,-.2);b.add(gem);for(const s of [-1,1]){ell(b,dk,.14,.08,.2,s*.35,.06,.45);ell(b,dk,.14,.08,.2,s*.38,.06,-.4)}
 return(t,dt,c)=>{const sit=Math.sin(t*.4)>.3;c.b.position.y+=sit?0:hop(t,6)*.25*c.u;hd.rotation.x=sit?-.25:0;gem.rotation.y=t*1.5;pulse(gem,1+.2*Math.sin(t*4));blink(E,t,.85)}}},
breachfin:{u:.065,mode:'sea',v:.06,ah:.6,rmax:.5,build(b){const gr=tm(0x5d6d7c),wh=tm(0xf2f4f6),dk=tm(0x1e2630),vi=gw(0xa66bff);
 ell(b,gr,.6,.55,1.2,0,.5,0);ell(b,wh,.5,.4,1.05,0,.36,.08);ell(b,vi,.02,.06,.7,.56,.52,-.1,8);ell(b,vi,.02,.06,.7,-.56,.52,-.1,8);
 const df=cone(b,gr,.3,.7,0,.95,-.1,-.35,0,0,4);df.scale.x=.3;for(const s of [-1,1]){const f=cone(b,gr,.18,.6,s*.5,.35,.25,0,0,s*-1.95,4);f.scale.z=.35}
 const tl=piv(b,0,.5,-1.12);for(const s of [-1,1]){const f=cone(tl,gr,.16,.6,0,0,-.05,-PI/2+s*.75,0,0,4);f.scale.x=.3}
 ell(b,dk,.34,.08,.1,0,.33,1.08);for(let i=0;i<5;i++)cone(b,wh,.035,.08,(i-2)*.12,.36,1.12,PI,0,0,4);
 const E=[eye(b,-.32,.72,.92,.14,0x1a1a2a,V(0,.5,0)),eye(b,.32,.72,.92,.14,0x1a1a2a,V(0,.5,0))];
 return(t,dt,c)=>{tl.rotation.y=Math.sin(t*5)*.4;const lp=(t/9+.6)%1;if(lp<.16){const k=lp/.16;c.b.position.y=Math.sin(k*PI)*c.u*6-c.u*.3;c.b.rotation.x=-(.9-k*1.8);c.b.rotation.z=k*TAU*.5}
  else{c.b.position.y=-c.u*.22+Math.sin(t*1.4)*c.u*.05;c.b.rotation.x=0;c.b.rotation.z=0}blink(E,t,.55)}}},
stormlynx:{u:.05,mode:'land',v:.035,ah:1.4,rmax:.25,build(b){const ta=tm(0xc8894a),be=tm(0xf3e2c6),bk=tm(0x241a15),wh=tm(0xffffff);
 ell(b,ta,.42,.45,.9,0,.98,0);ell(b,be,.3,.3,.6,0,.85,.15);const hd=piv(b,0,1.42,.82);ell(hd,ta,.42,.4,.42);ell(hd,wh,.2,.15,.18,0,-.12,.32);ell(hd,bk,.06,.05,.05,0,-.03,.42);
 const tips=[];for(const s of [-1,1]){cone(hd,bk,.14,.62,s*.2,.25,-.05,-.12,0,-s*.12);cone(hd,tm(0xf4c7a8),.07,.36,s*.2,.29,.0,-.12,0,-s*.12);tips.push(ell(hd,gw(0xfff27a),.06,.1,.06,s*.28,.92,-.12,8))}
 const E=[eye(hd,-.18,.08,.34,.11,0xf2c230,V(0,0,0)),eye(hd,.18,.08,.34,.11,0xf2c230,V(0,0,0))];for(const s of [-1,1])ell(hd,bk,.02,.12,.02,s*.13,-.08,.38);
 const lg=new T.BufferGeometry();lg.setAttribute('position',new T.Float32BufferAttribute(new Float32Array(30),3));const bolt=new T.Line(lg,new T.LineBasicMaterial({color:0xfff7a0,transparent:true,blending:T.AdditiveBlending}));hd.add(bolt);
 const legs=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.22,.85,z*.5);cyl(p,ta,.09,.08,.85,0,-.85,0);ell(p,bk,.1,.05,.12,0,-.85,.04);return p});cone(b,ta,.1,.4,0,1.0,-.9,-PI/2-.5,0,0);
 return(t,dt,c)=>{legs.forEach((l,i)=>l.rotation.x=Math.sin(t*8+(i%2^(i>>1))*PI)*.5);const lp=(t/7)%1;c.b.position.y+=lp<.08?Math.sin(lp/.08*PI)*c.u*1.6:0;
  const a=lg.attributes.position.array;for(let i=0;i<10;i++){const k=i/9;a[i*3]=-.28+k*.56+(i&&i<9?(Math.random()-.5)*.12:0);a[i*3+1]=.92+Math.sin(k*PI)*.18+(Math.random()-.5)*.08;a[i*3+2]=-.12}lg.attributes.position.needsUpdate=true;
  bolt.material.opacity=Math.random()<.35?1:.15;tips.forEach(tp=>pulse(tp,.8+Math.random()*.6));blink(E,t,.25)}}},
lumiright:{u:.085,mode:'sea',v:.035,ah:.5,rmax:.6,build(b){const sl=tm(0x2d3644),wh=tm(0xeaf0f4),au=[0x7affd6,0x8fa6ff,0xff9cf0];
 ell(b,sl,1.2,.8,1.8,0,.3,0);ell(b,wh,.55,.25,.8,0,-.25,.4);for(let i=0;i<7;i++)ell(b,wh,.09+hash(i)*.07,.06,.09+hash(i*2)*.06,(hash(i*5)-.5)*.6,.95,1.1+hash(i*7)*.5,8);
 ell(b,tm(0x161b24),.55,.05,.1,0,.1,1.68);const E=[eye(b,-.78,.36,1.2,.13,0x1a1a2a,V(0,.3,.5)),eye(b,.78,.36,1.2,.13,0x1a1a2a,V(0,.3,.5))];
 const FL=[1,-1].map(s=>{const p=piv(b,s*1.0,.05,.6);leaf(p,sl,.9,.32,0,0,0,V(s,-.3,-.4),.25);return{p,s}});
 const tl=piv(b,0,.3,-1.7);for(const s of [-1,1])leaf(tl,sl,.95,.38,0,0,0,V(s,0,-.7),.18);
 const R=au.map((cc,i)=>{const m=new T.Mesh(new T.PlaneGeometry(.35,1.6,1,8),new T.MeshBasicMaterial({color:cc,transparent:true,opacity:.35,blending:T.AdditiveBlending,side:T.DoubleSide,depthWrite:false}));m.position.set((i-1)*.45,1.7,.3-i*.4);b.add(m);return m});
 return(t,dt,c)=>{c.b.position.y=-c.u*.12+Math.sin(t*.9)*c.u*.08;tl.rotation.x=Math.sin(t*1.8)*.35;FL.forEach(f=>f.p.rotation.z=f.s*Math.sin(t*1.8)*.2);
  R.forEach((r,i)=>{r.rotation.y=Math.sin(t*1.2+i)*.6;r.material.opacity=.18+.18*Math.sin(t*2+i*2);r.scale.y=1+.2*Math.sin(t*1.7+i)});blink(E,t,.05)}}},
/* Dubai */
lunoryx:{u:.05,mode:'land',v:.028,ah:1.8,rmax:.3,build(b){const wh=tm(0xf3eee5),bk=tm(0x2a2420),mo=gw(0xfff0b0);
 ell(b,wh,.45,.48,.95,0,1.12,0);const legs=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.22,1.0,z*.6);cyl(p,wh,.08,.07,.5,0,-.5,0);cyl(p,bk,.075,.06,.5,0,-1.0,0);return p});
 const hd=piv(b,0,1.62,.95);ell(hd,wh,.3,.32,.42);ell(hd,bk,.08,.25,.3,0,.05,.12);for(const s of [-1,1])ell(hd,bk,.07,.2,.22,s*.22,-.05,.05);
 for(const s of [-1,1]){cone(hd,bk,.05,1.45,s*.1,.22,-.12,-.55,0,s*-.06,6);ell(hd,wh,.08,.12,.04,s*.28,.22,-.18)}
 const E=[eye(hd,-.22,.08,.28,.1,0x3a2414,V(0,0,0)),eye(hd,.22,.08,.28,.1,0x3a2414,V(0,0,0))];
 const moon=new T.Mesh(new T.TorusGeometry(.28,.07,8,24,PI*1.35),mo);moon.position.set(0,1.45,-.95);moon.rotation.z=-.6;hd.add(moon);cyl(b,wh,.04,.03,.5,0,1.15,-.9,-PI/2-.6,0,0);
 return(t,dt,c)=>{legs.forEach((l,i)=>l.rotation.x=Math.sin(t*5+(i%2^(i>>1))*PI)*.4);hd.rotation.x=Math.sin(t*1.1)*.06;moon.position.y=1.45+Math.sin(t*1.5)*.06;moon.rotation.y=Math.sin(t*.8)*.5;blink(E,t,.45)}}},
falcora:{u:.042,mode:'fly',v:.2,alt:.45,ah:.3,build(b){const sl=tm(0x56667e),cr=tm(0xf1e6cf),dk=tm(0x2b3240),yl=tm(0xf2c43a),fl=gw(0xffa23a);
 ell(b,sl,.45,.48,.85);ell(b,cr,.35,.4,.4,0,-.05,.4);for(let i=0;i<5;i++)ell(b,dk,.04,.03,.02,(hash(i)-.5)*.4,-.1+hash(i*3)*.3,.72);
 const hd=piv(b,0,.42,.65);ell(hd,dk,.38,.36,.4);for(const s of [-1,1])ell(hd,cr,.15,.2,.2,s*.22,-.12,.15);cone(hd,yl,.1,.26,0,-.06,.36,PI/2+.6,0,0);
 const E=[eye(hd,-.2,.08,.28,.11,0x2a1a0a,V(0,0,0)),eye(hd,.2,.08,.28,.11,0x2a1a0a,V(0,0,0))];
 const W=[1,-1].map(s=>{const p=piv(b,s*.35,.1,0);const pts=[[0,.35],[1.2,.2],[2.45,-.3],[1.4,-.35],[.6,-.52],[0,-.4]],tip=[[1.7,-.05],[2.45,-.3],[1.75,-.34]];flat(p,tmd(0x4d5c73),s>0?pts:mirror(pts));flat(p,fl,s>0?tip:mirror(tip),0,.01,0);return{p,s}});
 flat(b,tmd(0x4d5c73),[[-.25,-.6],[.25,-.6],[.4,-1.3],[-.4,-1.3]]);
 return(t,dt,c)=>{const gl=.5+.5*Math.sin(t*.5);W.forEach(w=>w.p.rotation.z=w.s*Math.sin(t*9)*.6*gl+w.s*.05);blink(E,t,.75)}}},
dunedip:{u:.045,mode:'land',v:.03,ah:.6,rmax:.25,build(b,ctx){const yl=tm(0xeac35a,{emissive:0x3a2a00,emissiveIntensity:.2}),bd=tm(0x8a5a2a),be=tm(0xfff1c8);
 const hd=piv(b,0,0,0);ell(hd,yl,.42,.34,.55,0,.3,.2);cone(hd,yl,.3,.42,0,.25,.65,PI/2,0,0,8);const E=[eye(hd,-.25,.45,.42,.11,0x1a1a1a,V(0,.3,.2)),eye(hd,.25,.45,.42,.11,0x1a1a1a,V(0,.3,.2))];
 const S=[];for(let i=0;i<9;i++){const r=.38-i*.032;const m=ell(ctx.g,i%2?bd:yl,r*ctx.u,r*.85*ctx.u,r*1.4*ctx.u);S.push(m)}const q=V();
 return(t,dt,c)=>{const dip=(k)=>(Math.sin(t*1.6-k*.9)*.5+.1)*c.u;c.b.position.y=c.gy+dip(0)+.0*c.u;
  S.forEach((m,i)=>{c.path(t-(i+1)*.3*c.u/(SPEC.dunedip.v),q);const gq=Math.max(gy(q.x,q.z),0);m.position.set(q.x,gq+dip(i+1)+c.u*.25,q.z);m.lookAt(c.b.position.x,m.position.y,c.b.position.z)});blink(E,t,.6)}}},
pearlune:{u:.045,mode:'sea',v:.02,ah:.7,rmax:.25,build(b){const so=tmd(0x8d7fb2,{emissive:0x2a1d4a,emissiveIntensity:.3}),si=tmd(0xf3ecff,{emissive:0x9f8fd0,emissiveIntensity:.25}),pk=tm(0xff9fc6);
 const lo=new T.Mesh(new T.SphereGeometry(1,24,10,0,TAU,PI/2,PI/2),so);lo.scale.set(1,.45,.9);lo.position.y=.45;b.add(lo);
 const hi=piv(b,0,.45,-.82),top=new T.Mesh(new T.SphereGeometry(1,24,10,0,TAU,0,PI/2),so);top.scale.set(1,.5,.9);top.position.z=.82;hi.add(top);
 const inn=new T.Mesh(new T.SphereGeometry(.96,24,10,0,TAU,0,PI/2),si);inn.scale.set(1,.46,.88);inn.position.z=.82;hi.add(inn);
 for(let i=0;i<7;i++){const a=(i/6-.5)*2.4;const r=ell(top,tm(0xb8a8dc),.04,.4,.06,Math.sin(a)*.6,.65,Math.cos(a)*.62,8);r.rotation.z=-a*.6;r.scale.set(.04,.06,.4)}
 const pr=ell(b,tm(0xfff6fb,{emissive:0xffd2ea,emissiveIntensity:.55}),.4,.4,.4,0,.62,.05,24);const E=[eye(b,-.15,.72,.4,.09,0x7a5cff,V(0,.62,.05)),eye(b,.15,.72,.4,.09,0x7a5cff,V(0,.62,.05))];
 for(const s of [-1,1])ell(b,pk,.07,.04,.03,s*.25,.56,.38);
 return(t,dt,c)=>{c.b.position.y=c.u*.02+Math.sin(t*1.4)*c.u*.08;hi.rotation.x=-(.45+.3*Math.sin(t*1.1));pr.position.y=.62+Math.sin(t*2)*.03;blink(E,t,.12)}}},
glowmel:{u:.045,mode:'land',v:.02,ah:2.0,rmax:.3,build(b){const sd=tm(0xd8af79),dk=tm(0x6e4c2c),gd=tm(0xc8902f,{emissive:0x5a3a0a,emissiveIntensity:.4});
 ell(b,sd,.5,.48,.9,0,1.3,0);const legs=[[-1,-1],[1,-1],[-1,1],[1,1]].map(([x,z])=>{const p=piv(b,x*.24,1.15,z*.6);cyl(p,sd,.09,.07,.6,0,-.6,0);ell(p,sd,.1,.1,.1,0,-.6,0);cyl(p,sd,.07,.06,.55,0,-1.15,0);ell(p,dk,.11,.05,.14,0,-1.15,.03);return p});
 cyl(b,sd,.17,.13,.75,0,1.45,.7,.45,0,0);const hd=piv(b,0,2.12,1.12);ell(hd,sd,.24,.24,.42);ell(hd,tm(0xe8cfa6),.16,.14,.2,0,-.06,.32);for(const s of [-1,1])ell(hd,sd,.05,.1,.04,s*.18,.22,-.15);
 const E=[eye(hd,-.17,.08,.18,.09,0x3a2414,V(0,0,0)),eye(hd,.17,.08,.18,.09,0x3a2414,V(0,0,0))];
 const lamp=ell(b,gw(0xffc35a),.32,.38,.32,0,1.88,-.05,16);for(let i=0;i<3;i++){const r=new T.Mesh(new T.TorusGeometry(.33,.035,6,20).rotateX(PI/2),gd);r.position.set(0,1.72+i*.17,-.05);r.scale.setScalar(1-Math.abs(i-1)*.15);b.add(r)}
 cone(b,gd,.18,.22,0,2.22,-.05);ell(b,gd,.06,.06,.06,0,2.48,-.05,8);cyl(b,sd,.03,.02,.45,0,1.3,-.88,-PI/2-.8,0,0);
 return(t,dt,c)=>{legs.forEach((l,i)=>l.rotation.x=Math.sin(t*4+(i%2)*PI)*.35);c.b.rotation.z=Math.sin(t*4)*.04;pulse(lamp,1+.06*Math.sin(t*9)+.04*Math.sin(t*23));hd.rotation.x=Math.sin(t*2)*.08;blink(E,t,.95)}}},
djinnkit:{u:.045,mode:'land',v:.022,alt:.04,ah:1.2,rmax:.25,build(b){const fu=tm(0xe7d4a8),dk=tm(0x7a6040),pk=tm(0xffb7b0),gd=tm(0xe0b04a,{emissive:0x6a4a10,emissiveIntensity:.4}),sm=new T.MeshBasicMaterial({color:0x6fb2ff,transparent:true,opacity:.55,blending:T.AdditiveBlending,depthWrite:false});
 ell(b,gd,.5,.2,.35,0,.18,0);cone(b,gd,.08,.45,0,.22,.35,PI/2-.6,0,0);cyl(b,gd,.1,.15,.12,0,.32,-.05);
 const bd=piv(b,0,.45,0);ell(bd,fu,.5,.45,.62,0,.45,0);const hd=piv(bd,0,.95,.42);ell(hd,fu,.55,.44,.45);
 for(const s of [-1,1]){cone(hd,fu,.24,.46,s*.42,.22,-.02,0,0,-s*.75);cone(hd,pk,.13,.3,s*.42,.24,.02,0,0,-s*.75);ell(hd,dk,.03,.1,.02,s*.3,.05,.4)}
 const E=[eye(hd,-.22,.05,.36,.15,0x55e08a,V(0,0,0)),eye(hd,.22,.05,.36,.15,0x55e08a,V(0,0,0))];ell(hd,pk,.06,.04,.04,0,-.08,.44);
 for(const s of [-1,1])ell(bd,fu,.13,.1,.18,s*.28,.05,.4);
 const SM=[];for(let i=0;i<10;i++){const m=ell(b,sm,.22-i*.015,.22-i*.015,.22-i*.015,0,0,0,10);m.castShadow=false;SM.push(m)}
 return(t,dt,c)=>{bd.position.y=.45+Math.sin(t*2)*.08;SM.forEach((m,i)=>{const k=i/9,a=t*2.2-i*.55;m.position.set(Math.sin(a)*.25*k,.5+k*1.2,-.55-k*.4+Math.cos(a)*.2*k);m.material.opacity=.55*(1-k*.6)});hd.rotation.z=Math.sin(t*1.4)*.12;blink(E,t,.48)}}}};

/* ---------- who they are: shown on each creature's card ---------- */
const META={
 cocobun:{t:'Cocobun',s:'Seed sprite · the coco de mer',x:'A twin-lobed sprite that hatches from a fallen sea coconut and bounces through the palm forests, fronds flapping. The little green orb above its head is said to grant one wish to whoever catches it mid-hop.',d:'Inspired by the coco de mer palm, which grows wild only on Praslin and Curieuse. Its seed is the largest of any plant on Earth.'},
 tortelder:{t:'Tortelder',s:'Ancient spirit · giant tortoise',x:'An old tortoise sage carrying a tiny moss garden and four spirit lanterns on its shell. Each lantern holds the memory of a century it has walked, and it is still lighting new ones.',d:'Inspired by giant tortoises. Jonathan, a Seychelles giant tortoise living on St Helena, hatched around 1832 and is the oldest known living land animal.'},
 glimmanta:{t:'Glimmanta',s:'Lagoon glider · manta ray',x:'A gentle giant that glides beneath the lagoon on starlit wings, its glowing spots mapping the night sky. Every so often it bursts from the water in a shower of light.',d:'Inspired by reef manta rays, which reach about 5 m across and are known to leap right out of the sea.'},
 mangowing:{t:'Mangowing',s:'Sunset flier · fruit bat',x:'A fox-faced flier that patrols the hills carrying a glowing mango like a lantern. Where its fruit drips, new trees sprout by morning.',d:'Inspired by the Seychelles fruit bat, a flying fox often seen in daylight. Fruit bats spread the seeds of many native trees.'},
 mirabec:{t:'Mirabec',s:'Prism parrot · Vallée de Mai',x:'A shy, soot-dark parrot whose long tail bends light into every colour of the rainbow. It hides in the palm valley and flashes its prism tail only for friends.',d:'Inspired by the Seychelles black parrot, the national bird, which lives mainly in the Vallée de Mai on Praslin.'},
 coralette:{t:'Coralette',s:'Reef dancer · seahorse',x:'A seahorse wearing a crown of living coral whose tips glow like stars. It anchors its curly tail to the reef and sways to music only it can hear.',d:'Inspired by seahorses, one of the few animals where the male carries the eggs, in a pouch, until they hatch.'},
 granibble:{t:'Granibble',s:'Boulder golem · La Digue granite',x:'A pink granite golem that wakes when the tide goes out. It wears a moss cap, grows two crystal horns, and stomps the beach to warn off storms.',d:'Inspired by the pink granite boulders of La Digue. They are about 750 million years old; the Seychelles are among the few granite islands in the open ocean.'},
 boulderbill:{t:'Boulderbill',s:'Frost knight · African penguin',x:'A brave little knight in a frost scarf who guards the beach with an ice-crystal charm. When it waddles, frost sparkles trail behind like a cape.',d:'Inspired by African penguins of Boulders Beach. The pink patches above their eyes help them shed heat; the species was listed as Critically Endangered in 2024.'},
 protix:{t:'Protix',s:'Fynbos fox · king protea',x:'A fox wearing a king protea ruff and a tail that ends in a flower with a glowing ember heart. Where fire has passed, Protix runs through and the fynbos blooms again.',d:'Inspired by fynbos and the king protea, South Africa’s national flower. Many fynbos plants need fire: some release their seeds after it, and the king protea resprouts from an underground stem.'},
 tablefluff:{t:'Tablefluff',s:'Cloud sheep · Table Mountain',x:'A sheep made of cloud that grazes on top of Table Mountain. When the wind blows, it lies down on the edge and spills over the cliffs as the famous tablecloth.',d:'Inspired by the “tablecloth”: the south-easter pushes moist air up Table Mountain, it cools into cloud on top, and pours over the edge.'},
 dassling:{t:'Dassling',s:'Sunstone dassie · rock hyrax',x:'A round little rock dweller that sunbathes on warm boulders. The amber gem on its back stores sunlight all day and glows through the night.',d:'Inspired by the rock hyrax, or dassie. Despite its size, it is among the closest living relatives of elephants, and it really has a special patch of hair on its back.'},
 breachfin:{t:'Breachfin',s:'Abyss leaper · great white shark',x:'A grinning shark lined with violet abyss light that rockets out of the bay in spinning leaps, then vanishes into the deep with a splash.',d:'Inspired by the great white sharks of Seal Island in False Bay, famous for leaping clear of the water while hunting Cape fur seals.'},
 stormlynx:{t:'Stormlynx',s:'Thunder cat · caracal',x:'A quick, proud cat whose tall ear tufts crackle with lightning. It can pounce on a thunderclap and is gone before the rain arrives.',d:'Inspired by the caracal, which can leap about 3 m into the air to catch birds and still lives on the wild edges of Cape Town.'},
 lumiright:{t:'Lumiright',s:'Aurora whale · southern right whale',x:'A gentle whale calf trailing ribbons of aurora light from its back. It sings to the coast every spring, and the ribbons answer in colour.',d:'Inspired by southern right whales, which have no dorsal fin, white skin patches called callosities and a V-shaped blow. They visit Cape waters in winter and spring to calve.'},
 lunoryx:{t:'Lunoryx',s:'Moon antelope · Arabian oryx',x:'A white desert antelope that carries the crescent moon between its long horns to light the way for night travellers across the dunes.',d:'Inspired by the Arabian oryx, hunted to extinction in the wild by 1972 and brought back by captive breeding. Seen side-on, its horns can look like one, which may have fed the unicorn legend.'},
 falcora:{t:'Falcora',s:'Sun falcon · peregrine',x:'A falcon whose wingtips catch fire with the setting sun. It circles high above the towers and dives so fast it leaves a trail of golden sparks.',d:'Inspired by falcons, part of Emirati heritage. The peregrine falcon is the fastest animal on Earth, diving at over 300 km/h.'},
 dunedip:{t:'Dunedip',s:'Sand swimmer · sandfish skink',x:'A golden lizard that swims through the dunes like a fish through water, popping up with a spray of glittering sand to see who is watching.',d:'Inspired by the sandfish, a skink of Arabian deserts that really “swims” through loose sand by wriggling its body.'},
 pearlune:{t:'Pearlune',s:'Pearl keeper · Gulf oyster',x:'A shy oyster whose living pearl has a face of its own. It opens its shell at moonrise and its pearl glows to guide divers home.',d:'Inspired by the Gulf’s pearl divers. Before oil, pearling was central to life on this coast; divers held their breath for well over a minute on each dive.'},
 glowmel:{t:'Glowmel',s:'Caravan lantern · dromedary',x:'A young camel whose hump is a lantern of warm light. It leads night caravans between the stars and the sand and never loses the way.',d:'Inspired by the dromedary. Its hump stores fat, not water, and a thirsty camel can drink over 100 litres in about ten minutes.'},
 djinnkit:{t:'Djinnkit',s:'Lamp kitten · sand cat',x:'A tiny desert cat that lives in a golden lamp. Its tail is a ribbon of blue djinn smoke, and it grants small, silly wishes to anyone who makes it laugh.',d:'Inspired by the sand cat of Arabian deserts, including the UAE. Thick fur on the soles of its feet protects it from hot sand.'}};
for(const k in SPEC){META[k].zd=Math.max(.24,SPEC[k].u*(SPEC[k].mode=='fly'?5.5:6));if(SPEC[k].mode=='sea')META[k].sea=1;if(SPEC[k].mode=='fly')META[k].fly=1}

/* collectible cards: original design for this app (elements, HP, moves, rarity) */
const EL={
 tide:{n:'Tide',a:'#36d1ff',b:'#0b5ed7',p:'M12 3C9 8 6 11 6 14.5a6 6 0 0 0 12 0C18 11 15 8 12 3z'},
 abyss:{n:'Abyss',a:'#a78bfa',b:'#2a145e',p:'M15 3a9 9 0 1 0 6 13A7 7 0 0 1 15 3z'},
 wild:{n:'Wild',a:'#8ee28f',b:'#1f7a4d',p:'M5 19C5 9 11 4 20 4c0 9-5 15-15 15zm0 0l8-8'},
 flame:{n:'Flame',a:'#ffb347',b:'#c0122e',p:'M12 2c1 4 6 6 6 12a6 6 0 0 1-12 0c0-3 2-5 3-6 0 2 1 3 2 3 0-4 1-6 1-9z'},
 storm:{n:'Storm',a:'#f9e45b',b:'#3f3a8f',p:'M13 2L4 14h7l-2 8 9-12h-7z'},
 spirit:{n:'Spirit',a:'#b9f6ff',b:'#2f5f80',p:'M6 20V10a6 6 0 0 1 12 0v10l-2-2-2 2-2-2-2 2-2-2z'},
 sky:{n:'Sky',a:'#ffe8a3',b:'#d4781c',p:'M20 4C12 4 6 9 4 20c3-4 6-6 10-7-3 0-5-1-6-2 5 0 9-2 12-7z'},
 mirage:{n:'Mirage',a:'#ff9ce0',b:'#6d28b5',p:'M12 2l2.6 6.9 7.4.4-5.6 4.6 1.9 7.1L12 17l-6.3 4 1.9-7.1L2 9.3l7.4-.4z'},
 sand:{n:'Sand',a:'#ffd08a',b:'#a0522d',p:'M2 19c3-4 6-6 10-6s7 2 10 6zM6 12c2-3 4-4 7-4s5 1 7 3'},
 stone:{n:'Stone',a:'#ffc2d4',b:'#8a4a5c',p:'M7 4h10l4 7-4 9H7l-4-9z'},
 frost:{n:'Frost',a:'#d6f6ff',b:'#3b82c4',p:'M11 2h2v7.3l5.2-3 1 1.7L14 11l5.2 3-1 1.7-5.2-3V22h-2v-9.3l-5.2 3-1-1.7L10 11 4.8 8l1-1.7 5.2 3z'},
 star:{n:'Star',a:'#fff1a8',b:'#b8860b',p:'M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z'}};
const TC={
 cocobun:{no:1,reg:'Seychelles',e:'wild',hp:70,r:1,w:'flame',rs:'tide',m:[['Frond Bounce',1,20,''],['Wishing Seed',2,50,'Flip a coin. If heads, heal 30 damage.']]},
 tortelder:{no:2,reg:'Seychelles',e:'spirit',hp:180,r:3,w:'abyss',rs:'storm',m:[['Century Shell',2,40,'Prevent all damage to this creature next turn.'],['Lantern of Ages',4,140,'']]},
 glimmanta:{no:3,reg:'Seychelles',e:'tide',hp:150,r:2,w:'storm',rs:'flame',m:[['Starlit Glide',1,30,''],['Lagoon Leap',3,110,'Leaps from the sea in a burst of light.']]},
 mangowing:{no:4,reg:'Seychelles',e:'sky',hp:90,r:1,w:'frost',rs:'wild',m:[['Mango Lantern',1,30,'Heal 20 damage from one of your creatures.'],['Seed Rain',2,60,'']]},
 mirabec:{no:5,reg:'Seychelles',e:'mirage',hp:100,r:2,w:'storm',rs:'spirit',m:[['Prism Flash',1,30,'The foe is dazzled and can’t retreat.'],['Rainbow Tail',3,90,'']]},
 coralette:{no:6,reg:'Seychelles',e:'star',hp:80,r:1,w:'abyss',rs:'tide',m:[['Coral Crown',1,20,''],['Reef Waltz',2,60,'Move one energy to another creature.']]},
 granibble:{no:7,reg:'Seychelles',e:'stone',hp:160,r:2,w:'tide',rs:'storm',m:[['Moss Headbutt',2,50,''],['Granite Stomp',3,120,'Does 20 damage to itself.']]},
 boulderbill:{no:8,reg:'Cape Town',e:'frost',hp:90,r:1,w:'flame',rs:'tide',m:[['Waddle Guard',1,20,'Take 20 less damage next turn.'],['Frost Charm',2,60,'']]},
 protix:{no:9,reg:'Cape Town',e:'flame',hp:110,r:2,w:'tide',rs:'wild',m:[['Petal Ruff',1,30,''],['Fynbos Rebirth',3,100,'Heal 30 damage from each of your creatures.']]},
 tablefluff:{no:10,reg:'Cape Town',e:'sky',hp:120,r:2,w:'storm',rs:'sand',m:[['Fluff Pillow',1,20,'Heal 30 damage from this creature.'],['Tablecloth Pour',3,90,'Hides the mountain: the foe can’t see this turn.']]},
 dassling:{no:11,reg:'Cape Town',e:'stone',hp:70,r:1,w:'wild',rs:'flame',m:[['Sunbathe',1,10,'Attach an energy from your deck.'],['Sunstone Glow',2,50,'']]},
 breachfin:{no:12,reg:'Cape Town',e:'abyss',hp:170,r:3,w:'storm',rs:'tide',m:[['Deep Grin',2,60,''],['Spinning Breach',4,160,'Leaps from the bay in a full spin.']]},
 stormlynx:{no:13,reg:'Cape Town',e:'storm',hp:110,r:2,w:'stone',rs:'sky',m:[['Static Tufts',1,30,'Flip a coin. If heads, the foe is stunned.'],['Thunder Pounce',3,100,'']]},
 lumiright:{no:14,reg:'Cape Town',e:'spirit',hp:200,r:3,w:'abyss',rs:'frost',m:[['V-Spout',2,50,''],['Aurora Song',4,150,'Heal 50 damage from each of your creatures.']]},
 lunoryx:{no:15,reg:'Dubai',e:'star',hp:140,r:3,w:'abyss',rs:'mirage',m:[['Crescent Light',2,50,''],['Moonlit Charge',3,120,'Lights the way: draw two cards.']]},
 falcora:{no:16,reg:'Dubai',e:'sky',hp:120,r:2,w:'storm',rs:'sand',m:[['Sun Dive',2,70,''],['Golden Stoop',3,130,'The fastest attack in the deck: always goes first.']]},
 dunedip:{no:17,reg:'Dubai',e:'sand',hp:80,r:1,w:'tide',rs:'storm',m:[['Dune Dive',1,20,'This creature hides: no damage next turn on heads.'],['Sand Spray',2,50,'']]},
 pearlune:{no:18,reg:'Dubai',e:'tide',hp:90,r:2,w:'wild',rs:'flame',m:[['Moonrise Glow',1,20,''],['Pearl Beacon',2,70,'Return a creature from your discard pile to your hand.']]},
 glowmel:{no:19,reg:'Dubai',e:'flame',hp:130,r:2,w:'tide',rs:'sand',m:[['Lantern Hump',1,30,''],['Caravan March',3,90,'Each of your creatures heals 10 damage.']]},
 djinnkit:{no:20,reg:'Dubai',e:'mirage',hp:60,r:1,w:'spirit',rs:'sand',m:[['Puff of Smoke',1,10,'Switch this creature with one on your bench.'],['Tiny Wish',2,40,'Draw a card.']]}};
const HUNT={sey:['cocobun','tortelder','glimmanta','mangowing','mirabec','coralette','granibble'],cape:['boulderbill','protix','tablefluff','dassling','breachfin','stormlynx','lumiright'],dxb:['lunoryx','falcora','dunedip','pearlune','glowmel','djinnkit']};
F.EL=EL;F.TC=TC;F.HUNT=HUNT;

/* ---------- the world around the map ---------- */
let sky,falls,isles=[],motes,moteSeeds;
const REG={
 sey:{top:0x07173a,mid:0x15647f,hor:0xffc48a,aur:0x3dffbf,pl:0x9fe8ff,mote:[.55,1,.6],roof:0x2a9f95},
 cape:{top:0x0b0928,mid:0x3a2d78,hor:0xff9466,aur:0x8f7bff,pl:0xffd0a0,mote:[.6,.75,1],roof:0x3f7f9a},
 dxb:{top:0x170828,mid:0x6a2a6c,hor:0xffc95e,aur:0xff6fd0,pl:0xfff0c0,mote:[1,.85,.45],roof:0xe0b04a}};
function buildEnv(){ENV=new T.Group();root.add(ENV);
 const SU={uTime:U.uTime,uTop:{value:C(0)},uMid:{value:C(0)},uHor:{value:C(0)},uAur:{value:C(0)},uPl:{value:C(0)}};
 sky=new T.Mesh(new T.SphereGeometry(45,48,24),new T.ShaderMaterial({uniforms:SU,side:T.BackSide,depthWrite:false,depthTest:false,
  vertexShader:`varying vec3 vD;void main(){vD=position;vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position=p.xyww;}`,
  fragmentShader:`uniform float uTime;uniform vec3 uTop,uMid,uHor,uAur,uPl;varying vec3 vD;
float h3(vec3 p){return fract(sin(dot(p,vec3(12.9898,78.233,37.719)))*43758.5453);}
void main(){vec3 d=normalize(vD);float y=d.y;vec3 c=y>0.?mix(uHor,mix(uMid,uTop,smoothstep(.18,.75,y)),smoothstep(0.,.3,y)):mix(uHor,uTop*.35,smoothstep(0.,-.35,y));
 vec3 q=d*230.;vec3 id=floor(q);float h=h3(id);float st=step(.9962,h)*smoothstep(.55,0.,length(fract(q)-.5))*(.55+.45*sin(uTime*(1.+h*3.)+h*90.));c+=st*smoothstep(.04,.45,y)*vec3(1.,.95,.85)*2.2;
 float az=atan(d.z,d.x),band=.34+.07*sin(az*2.+uTime*.04)+.03*sin(az*5.-uTime*.07),a=exp(-pow((y-band)*7.,2.))*smoothstep(.0,.15,y);
 float cur=.45+.55*sin(az*34.+sin(az*6.+uTime*.25)*2.5+uTime*.15);cur*=.6+.4*sin(az*9.-uTime*.1);c+=uAur*a*cur*.9*(.6+.4*smoothstep(band,band+.15,y+.08));
 vec3 P=normalize(vec3(-.55,.36,-.75)),X=normalize(cross(vec3(0.,1.,0.),P)),Y=cross(P,X);float cd=dot(d,P);
 if(cd>0.){vec2 uv=vec2(dot(d,X),dot(d,Y))/cd;float r=length(uv),pr=.12;
  float ca=cos(.42),sa=sin(.42);vec2 ur=vec2(ca*uv.x-sa*uv.y,sa*uv.x+ca*uv.y);float e=length(vec2(ur.x,ur.y*4.2));
  float ring=smoothstep(.17,.175,e)*smoothstep(.27,.26,e)*(.65+.35*sin(e*160.))*(1.-smoothstep(.2,.24,e)*.35);
  c+=uPl*exp(-max(r-pr,0.)*14.)*.25;
  if(r<pr){vec2 n2=uv/pr;float z=sqrt(max(0.,1.-dot(n2,n2)));float li=clamp(dot(vec3(n2,z),normalize(vec3(.6,.3,.7))),0.,1.);
   vec3 pc=uPl*(.55+.45*sin(n2.y*14.+sin(n2.x*4.)*1.5))*(.1+1.1*li);c=mix(c,pc,smoothstep(pr,pr-.004,r));if(ur.y>0.)c+=uPl*ring*.85;}
  else c+=uPl*ring*.85;}
 vec3 M=normalize(vec3(.62,.5,-.6));float md=acos(clamp(dot(d,M),-1.,1.));c+=vec3(.95,.97,1.)*smoothstep(.035,.03,md)*1.4+vec3(.6,.7,1.)*exp(-md*18.)*.25;
 gl_FragColor=vec4(c,1.);
 #include <encodings_fragment>
}`}));sky.renderOrder=-1000;sky.frustumCulled=false;scene.add(sky);sky.userData.U=SU;
 /* waterfalls where the sea reaches the edge of the world */
 falls=new T.Mesh(new T.CylinderGeometry(3.165,3.32,2.4,360,24,true).translate(0,-1.26,0),new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,
  uniforms:{uTime:U.uTime,uMask:{value:null},uSK:{value:1},uCol:{value:C(0x8ff6ff)}},
  vertexShader:`varying vec3 vP;void main(){vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`uniform float uTime,uSK;uniform sampler2D uMask;uniform vec3 uCol;varying vec3 vP;
float h1(float x){return fract(sin(x*91.7)*43758.5);}
void main(){float th=atan(vP.z,vP.x);vec2 uv=vec2(.5+cos(th)*${(RAD*.985).toFixed(3)}/uSK,.5-sin(th)*${(RAD*.985).toFixed(3)}/uSK);
 float m=smoothstep(.45,.75,texture2D(uMask,uv).r);if(m<.01)discard;float y=-.06-vP.y,col=floor(th*190.);
 float sp=.75+.5*h1(col),st=fract(y*1.6/sp-uTime*1.1*sp+h1(col+3.)),streak=smoothstep(0.,.2,st)*smoothstep(1.,.45,st);
 float fade=smoothstep(1.3,.05,y)*smoothstep(0.,.03,y);float a=m*fade*(.08+.62*streak*streak)*(.4+.6*h1(col+7.));
 vec3 c=mix(vec3(1.),uCol,clamp(y*1.5,0.,1.));gl_FragColor=vec4(c,a*.6);
 #include <encodings_fragment>
}`}));falls.frustumCulled=false;falls.renderOrder=3;ENV.add(falls);
 /* floating sky-islands */
 for(let i=0;i<6;i++){const s=.12+.16*hash(i*3.1),geo=new T.IcosahedronGeometry(1,3),p=geo.attributes.position,c=[];
  for(let j=0;j<p.count;j++){let x=p.getX(j),y=p.getY(j),z=p.getZ(j);const nz=1+.18*(hash(Math.round(x*5)+Math.round(y*5)*7+Math.round(z*5)*13+i)-.5);
   if(y>.15){y=.15+(y-.15)*.15;c.push(.25,.55,.22)}else{y=y*(1.6+.8*hash(j*.1+i));c.push(.42,.36,.34)}p.setXYZ(j,x*nz,y,z*nz)}
  geo.setAttribute('color',new T.Float32BufferAttribute(c,3));geo.computeVertexNormals();
  const m=new T.Mesh(geo,new T.MeshStandardMaterial({vertexColors:true,roughness:.9,flatShading:true}));m.scale.setScalar(s);m.castShadow=true;
  const tg=new T.Group();tg.add(m);for(let k=0;k<4;k++){const tr=new T.Mesh(new T.ConeGeometry(.12,.45,6).translate(0,.22,0),new T.MeshStandardMaterial({color:0x1e6b3a,roughness:.9,flatShading:true}));tr.position.set((hash(k+i*5)-.5)*1.1,.17,(hash(k*3+i)-.5)*1.1);tr.scale.setScalar(.6+.6*hash(k+i));m.add(tr)}
  const cr=new T.Mesh(new T.OctahedronGeometry(.13),glowM(0x9ffcff,2.5));cr.position.set(0,.38,0);m.add(cr);
  tg.userData={a:i/6*TAU+.4,r:3.75+.7*hash(i+1),y:.25+1.1*hash(i+2),sp:.012+.01*hash(i+4)};ENV.add(tg);isles.push(tg)}
 /* drifting motes of magic over the land */
 const N=500;motes=new T.Points(ptsGeo(N),ptsMat(true));motes.frustumCulled=false;moteSeeds=Float32Array.from({length:N*4},(_,i)=>hash(i*.731));ENV.add(motes)}
function envTick(t){const g=motes.geometry.attributes,R=REG[region]||REG.sey,N=g.aA.count;
 for(let i=0;i<N;i++){const s=moteSeeds.subarray(i*4,i*4+4),a=s[0]*TAU+t*.03*(s[1]-.5),r=Math.sqrt(s[2])*RAD*.92,x=Math.cos(a)*r,z=Math.sin(a)*r,base=info?Math.max(gy(x,z),0):0;
  g.position.array[i*3]=x+Math.sin(t*.4+s[3]*20)*.03;g.position.array[i*3+1]=base+.03+((s[3]+t*.02)%1)*.5;g.position.array[i*3+2]=z+Math.cos(t*.3+s[1]*20)*.03;
  g.color.array[i*3]=R.mote[0];g.color.array[i*3+1]=R.mote[1];g.color.array[i*3+2]=R.mote[2];g.aSize.array[i]=.01+.014*s[1];g.aA.array[i]=.4+.6*Math.max(0,Math.sin(t*(1+s[2]*2)+s[0]*40))}
 for(const k of ['position','color','aSize','aA'])g[k].needsUpdate=true;
 for(const s of isles){const u=s.userData,a=u.a+t*u.sp;s.position.set(Math.cos(a)*u.r,u.y+Math.sin(t*.5+u.a)*.05,Math.sin(a)*u.r);s.rotation.y=-a*.5}}

F.META=META;F._fg=()=>FG;F.hash=hash;
F.info=()=>{const o={};for(const k in META){const m=META[k];o[m.t]={t:m.t,x:m.x,p:'photos/cre-'+k+'.jpg',own:1}}return o};
F.desc=()=>{const o={};for(const k in META)o[META[k].t]=META[k].d;return o};
let FM=[];
F.marks=()=>{FM=crs.map(c=>{const m=META[c.name]||{t:c.name};const tc=TC[c.name]||{};return{t:m.t,s:m.s,k:'pin',cre:c.name,el:tc.e,hp:tc.hp,fly:m.fly?1:0,zd:m.zd||.8,p:[1e4,1e4,1e4],g:0}});return FM};
function anchorOf(c){if(c.anchor)return c.anchor();const t=c.obj.children.find(m=>m.F);return t?t.F[Math.floor(t.ns*.6)].p:null}

/* ---------- the land itself: ancient forests and crystal outcrops instead of towns ---------- */
function flora(){const {n,sea,S,k,img}=info;if(!img)return;const N=2600,tg=new T.ConeGeometry(.5,1,7).translate(0,.5,0),tk=new T.CylinderGeometry(.08,.12,.35,5).translate(0,.17,0);
 const pines=new T.InstancedMesh(tg,new T.MeshStandardMaterial({roughness:.85,flatShading:true}),N),trunks=new T.InstancedMesh(tk,new T.MeshStandardMaterial({color:0x4a3324,roughness:.9}),N);
 const crys=new T.InstancedMesh(new T.OctahedronGeometry(.5,0).scale(.45,1.6,.45).translate(0,.6,0),new T.MeshStandardMaterial({color:0x9fe6ff,emissive:0x3f7cff,emissiveIntensity:.9,roughness:.15,metalness:.2,transparent:true,opacity:.9}),220);
 const m4=new T.Matrix4(),q=new T.Quaternion(),cc=new T.Color();let a=0,b=0;const iw=img.w;
 for(let tries=0;tries<N*6&&a<N;tries++){const x=(hash(tries*1.13)-.5)*S*k,z=(hash(tries*2.71+.3)-.5)*S*k;if(Math.hypot(x,z)>RAD*.95)continue;
  const j=Math.floor((x/(S*k)+.5)*n),i=Math.floor((z/(S*k)+.5)*n);if(i<0||j<0||i>=n||j>=n||sea[i*n+j])continue;
  const u=Math.floor((x/(S*k)+.5)*iw),v=Math.floor((z/(S*k)+.5)*iw),o=(v*iw+u)*4,R=img.d[o]/255,Gg=img.d[o+1]/255,B=img.d[o+2]/255,y=gy(x,z);
  const veg=Gg>R*.95&&Gg>B,sand=R>B+.1&&!veg&&region=='dxb',grey=!veg&&!sand;
  if(y>Math.max(.3,info.maxY*.55)&&b<70&&hash(tries*7.7)<.05){const sz=.03+.05*hash(tries);q.setFromAxisAngle(V(hash(tries)-.5,0,hash(tries*3)-.5).normalize(),.35*hash(tries*5));m4.compose(V(x,y-.004,z),q,V(sz,sz*(1+hash(tries*9)),sz));crys.setMatrixAt(b++,m4);continue}
  const keep=veg?.9:grey?.55:sand?.07:.3;if(hash(tries*3.3+1)>keep)continue;
  const h=(.025+.03*hash(tries*4.1))*(veg?1.2:1),w=h*(.32+.12*hash(tries*5.3));m4.compose(V(x,y,z),q.identity(),V(w,h,w));pines.setMatrixAt(a,m4);trunks.setMatrixAt(a,m4);
  cc.setHSL(sand?.1:.3+.1*hash(tries*6.1),sand?.35:.55,sand?.32:.16+.12*hash(tries*8.3));pines.setColorAt(a,cc);a++}
 pines.count=trunks.count=a;crys.count=b;pines.castShadow=crys.castShadow=true;pines.receiveShadow=true;if(pines.instanceColor)pines.instanceColor.needsUpdate=true;G.add(pines,trunks,crys)}

/* ---------- a live 3D figure of one creature, for its card ---------- */
let FG=null;
const MAKE={};for(const k in SPEC)MAKE[k]=()=>critter(k,{x:0,z:0,r:.3,R:.3,fig:1},1);
const STUB={n:2,S:1,k:1,ex:1,sea:new Uint8Array(4),maxY:0,marks:[],gy:()=>0};
F.figure=(nm,cv,opt={})=>{if(FG){cancelAnimationFrame(FG.raf);FG.sc.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)[].concat(o.material).forEach(m=>{if(m.map)m.map.dispose();if(m.alphaMap)m.alphaMap.dispose();m.dispose()})});FG.r.renderLists.dispose();FG.off();FG=null}if(!nm||!MAKE[nm]||!cv)return;
 /* one renderer per canvas for the page's lifetime: iOS Safari allows only a few WebGL contexts */
 const r=cv._fr||(cv._fr=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true}));r.setPixelRatio(Math.min(2,devicePixelRatio||1));r.outputEncoding=T.sRGBEncoding;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=.9;r.shadowMap.enabled=true;
 const sc=new T.Scene(),M=META[nm]||{};sc.add(new T.HemisphereLight(0xc6ccf0,0x2a2040,.5));const key=new T.DirectionalLight(0xffe6c4,1.15);key.position.set(2,3.2,1.6);key.castShadow=true;sc.add(key);const rim=new T.DirectionalLight(0x8fd0ff,.9);rim.position.set(-2.5,1.2,-2);sc.add(rim);
 const saved=info;info=STUB;let c;try{c=MAKE[nm]()}finally{info=saved}sc.add(c.obj);
 const fc=document.createElement('canvas');fc.width=fc.height=128;{const g=fc.getContext('2d'),gr=g.createRadialGradient(64,64,0,64,64,64);gr.addColorStop(0,'#fff');gr.addColorStop(.45,'#fff');gr.addColorStop(1,'#000');g.fillStyle=gr;g.fillRect(0,0,128,128)}const fade=new T.CanvasTexture(fc);
 let gnd=null;if(M.sea){gnd=new T.Mesh(new T.CircleGeometry(2.2,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:0x1e7fb0,transparent:true,opacity:.55,alphaMap:fade,roughness:.15,metalness:.2,depthWrite:false}));gnd.renderOrder=2;sc.add(gnd);const deep=new T.Mesh(new T.CircleGeometry(2.2,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:0x08263f,transparent:true,alphaMap:fade,depthWrite:false}));gnd.add(deep);deep.position.y=-.5}
 else if(!M.fly){gnd=new T.Mesh(new T.CircleGeometry(1.6,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:TC[nm]&&TC[nm].reg=='Dubai'?0x9a7a48:0x2f5a2c,roughness:.95,transparent:true,alphaMap:fade}));gnd.receiveShadow=true;sc.add(gnd)}
 const cam=new T.PerspectiveCamera(32,1,.01,60);let az=opt.az??.9,el=opt.el??.32,drag=null,last=performance.now(),t0=opt.hold??(performance.now()/1000),sz=(M.zd||.8)*(opt.zm||1.55),ctr=V(),first=true;
 const down=e=>{drag=[e.clientX,az,e.clientY,el];cv.setPointerCapture&&cv.setPointerCapture(e.pointerId)},move=e=>{if(!drag)return;az=drag[1]-(e.clientX-drag[0])*.01;el=clamp(drag[3]+(e.clientY-drag[2])*.006,.02,1.2)},up=()=>{drag=null};
 cv.addEventListener('pointerdown',down);cv.addEventListener('pointermove',move);cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);
 const loop=now=>{FG.raf=requestAnimationFrame(loop);const w=cv.clientWidth,h=cv.clientHeight;if(!w||!h)return;if(cv.width!==Math.round(w*r.getPixelRatio())){r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix()}
  const dt=Math.min(.05,(now-last)/1000);last=now;const t=opt.hold??(t0+(now/1000-t0));if(!drag&&!opt.still)az+=dt*.12;
  info=STUB;try{c.tick(t,opt.still?1e-4:dt)}finally{info=saved}const a=anchorOf(c);if(a){ctr.copy(a);first=false}
  if(gnd&&M.sea){gnd.position.x=ctr.x;gnd.position.z=ctr.z}else if(gnd){gnd.position.x=ctr.x;gnd.position.z=ctr.z}
  cam.position.set(ctr.x+Math.sin(az)*Math.cos(el)*sz,ctr.y+Math.sin(el)*sz,ctr.z+Math.cos(az)*Math.cos(el)*sz);cam.lookAt(ctr);key.position.copy(ctr).add(V(2,3.2,1.6));key.target.position.copy(ctr);key.target.updateMatrixWorld();r.render(sc,cam)};
 FG={r,c,cam,sc,raf:requestAnimationFrame(loop),off:()=>{cv.removeEventListener('pointerdown',down);cv.removeEventListener('pointermove',move);cv.removeEventListener('pointerup',up);cv.removeEventListener('pointercancel',up)}}};

/* ---------- public ---------- */
F.init=o=>{({T,root,scene,U,RAD}=o);V=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);C=h=>new T.Color(h);MM=_m();G=new T.Group();root.add(G);FL=new T.PointLight(0xbfe8ff,0,3.5,1.6);root.add(FL);buildEnv();F.show(false)};
F.setView=(grp,id,o)=>{if(U.uFanDesert)U.uFanDesert.value=grp=='dxb'?1:0;for(const c of crs)G.remove(c.obj);G.traverse(o2=>{if(o2.geometry)o2.geometry.dispose()});crs=[];FL.intensity=0;G.clear();info=o;region=grp;
 const R=REG[grp]||REG.sey,SU=sky.userData.U;SU.uTop.value.set(R.top);SU.uMid.value.set(R.mid);SU.uHor.value.set(R.hor);SU.uAur.value.set(R.aur);SU.uPl.value.set(R.pl);if(o.roofU)o.roofU.value.set(R.roof);
 falls.material.uniforms.uMask.value=o.mask;falls.material.uniforms.uSK.value=o.S*o.k;
 try{fields()}catch(e){console.warn(e);return}
 const add=(c,nm)=>{if(c){c.name=nm;crs.push(c);G.add(c.obj)}},seaS=spots(D.sea,4,.7,.12),landS=spots(D.land,6,.35,.05);const t0=performance.now();
 try{
 const L=landS.filter(s=>s.r>.03),Sx=seaS,S=(nm,sp)=>{if(sp)add(critter(nm,sp,1),nm)},fc=(c,R)=>{const d=Math.hypot(c.x,c.z),m=Math.max(.01,RAD*.88-R),q=d>m?m/d:1;return{x:c.x*q,z:c.z*q,R}},mp=m=>m?{x:m.p[0],z:m.p[2]}:null;
 if(grp=='sey'){S('glimmanta',Sx[0]);S('coralette',Sx[1]||Sx[0]);S('cocobun',L[0]);S('tortelder',L[1]||L[0]);S('granibble',L[2]||L[0]);
  S('mirabec',fc(mp(mark('Vallée de Mai','Morne Seychellois','Anse Lazio','La Digue'))||L[0]||{x:0,z:0},Math.min(.45,RAD*.25)));S('mangowing',fc({x:0,z:0},Math.min(RAD*.55,1.3)))}
 if(grp=='cape'){S('tablefluff',fc(mp(mark('Table Mountain','Devil\'s Peak','Upper Cable Station','Simonsberg','Cape Point','Groot Constantia','Huguenot Monument'))||{x:0,z:0},.32));
  const bb=mp(mark('Boulders Beach','Penguin colony','Cape Point','Cape of Good Hope','Green Point Lighthouse'));S('boulderbill',bb?nearest(D.land,bb.x,bb.z,.02):L[3]||L[0]);
  S('breachfin',Sx[0]);S('lumiright',Sx[1]||Sx[0]);S('protix',L[0]);S('stormlynx',L[1]||L[0]);S('dassling',L[2]||L[0])}
 if(grp=='dxb'){S('falcora',fc({x:0,z:0},Math.min(RAD*.55,1.4)));S('pearlune',Sx[0]);S('lunoryx',L[0]);S('glowmel',L[1]||L[0]);S('dunedip',L[2]||L[0]);
  const bk=mp(mark('Burj Khalifa','Burj Al Arab','Dubai Frame'));S('djinnkit',bk?nearest(D.land,bk.x+.12,bk.z+.12,.03):L[3]||L[0])}
 try{flora()}catch(e){console.warn('flora',e)}
 }catch(e){console.warn('fantasy',e)}
 F.built=crs.length;F.ms=performance.now()-t0};
F.debug=()=>crs.map(c=>{c.obj.traverse(o=>{if(o.geometry)o.geometry.computeBoundingBox()});const b=new T.Box3().setFromObject(c.obj);return{n:c.name,c:b.getCenter(V()).toArray().map(v=>+v.toFixed(3)),s:b.getSize(V()).toArray().map(v=>+v.toFixed(3))}});
F.show=v=>{on=v;G.visible=ENV.visible=sky.visible=v;if(!v)FL.intensity=0};
F.tick=(t,dt,live,cam)=>{if(!on)return;if(F.hold!=null){t=F.hold;dt=1e-4}sky.position.copy(cam.position);G.visible=live;if(info)envTick(t);if(!live)return;for(let i=0;i<crs.length;i++){const c=crs[i];try{c.tick(t,dt)}catch(e){console.warn(e)}const m=FM[i];if(m&&m.cre==c.name){const a=c.obj.visible!==false?anchorOf(c):null;if(a){m.p[0]=a.x;m.p[1]=a.y+.05;m.p[2]=a.z}else{m.p[0]=m.p[1]=m.p[2]=1e4}}}};
})();

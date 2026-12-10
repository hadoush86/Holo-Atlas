/* Fantasy world: an imagined, enchanted version of each real map.
   Every region gets its own creatures, chosen from the region's real prehistory and its own legends,
   and no creature appears in more than one region:
   Seychelles  - Megalodon and Aepyornis (elephant bird) | a lagoon sea serpent and the kraken of the deep
   Cape Town   - Massospondylus (a South African dinosaur) | the Devil's Peak fire dragon, Adamastor the
                 Titan of the Cape of Storms, and the Flying Dutchman
   Dubai       - Stegotetrabelodon (the four-tusked elephant of the UAE fossil trackways) | the Roc of
                 Sinbad's voyages, a djinn of smoke, and Bahamut, the colossal fish of Arabian cosmology
   All creatures are modelled and animated here in code: bodies are tubes whose spines follow the
   creature's own path, so serpents coil, dragons ripple and herds walk over the real terrain. */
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

/* Seychelles - a jade sea serpent coiling through the lagoon */
function serpent(sp,sc){const g=new T.Group(),n=72,P=arr(n),R=[],SY=[];
 const back=col(0x0c8c78),belly=col(0xf0d58a),glint=col(0x3ff5dc);
 const body=tube(n,12,mstd({roughness:.3,metalness:.35,emissive:0x03231e}),(s,sn)=>{const c=back.clone().lerp(belly,clamp((-.15-sn)*1.6));c.multiplyScalar(.8+.3*(.5+.5*Math.sin(s*140)));if(sn>.55)c.lerp(glint,.35);return c});g.add(body);
 for(let i=0;i<=n;i++){const s=i/n;let r=.024*sc*(.12+.88*sm(0,.45,s));if(s>.9){const h=(s-.9)/.1;r=.024*sc*(1+.35*Math.sin(h*2.6))*(1-.8*h*h)+.002}R.push(r);SY.push(s>.9?.75:1)}
 const spM=new T.MeshStandardMaterial({color:0x2ff0d2,emissive:0x0b8a74,emissiveIntensity:1.2,roughness:.3}),spG=new T.ConeGeometry(.0055*sc,.032*sc,5).translate(0,.016*sc,0).rotateX(-.5),sps=[];
 for(let i=6;i<n-8;i+=3){const m=new T.Mesh(spG,spM);g.add(m);sps.push([i,m])}
 const head=new T.Group();g.add(head);const hm=new T.MeshStandardMaterial({color:0xf3dc90,roughness:.4,metalness:.4});
 for(const sx of [-1,1]){const h=new T.Mesh(new T.ConeGeometry(.005*sc,.06*sc,6).translate(0,.03*sc,0).rotateX(-1.05),hm);h.position.set(sx*.012*sc,.014*sc,-.012*sc);h.rotation.z=-sx*.25;head.add(h);
  const e=new T.Mesh(new T.SphereGeometry(.0055*sc,8,6),glowM(0xffd54a,4));e.position.set(sx*.016*sc,.008*sc,.014*sc);head.add(e);
  const w=new T.Mesh(new T.ConeGeometry(.0018*sc,.08*sc,4).translate(0,-.04*sc,0).rotateX(-1.25),hm);w.position.set(sx*.01*sc,-.004*sc,.04*sc);w.rotation.z=sx*.5;head.add(w)}
 const rr=Math.min(sp.r*.62,.6),path=loopPath(sp,rr,.12,hash(sp.x)*6,(t)=>.042*Math.sin(t*2.1)-.014);
 const spray=emitter(220,true,u=>[.75,1,.95,1+u*1.5,(1-u)*.5]);g.add(spray.obj);
 return{obj:g,tick(t,dt){spineFrom(path,t,P,8.5);for(let i=0;i<=n;i++){const s=i/n;P[i].y+=.06*sm(.86,1,s);if(s>.92)P[i].y=Math.max(P[i].y,.022)}
  body.upd(P,R,null,SY);for(const [i,m] of sps)fix(m,body.F[i],0,R[i]*.92,0);fix(head,body.F[n-2]);
  for(let i=4;i<n;i+=6){const a=P[i],b=P[i-1];if((a.y>0)!=(b.y>0)&&Math.random()<dt*14)spray.emit(V(a.x,0,a.z),V(0,.05,0),.8,.014*sc,.05)}spray.tick(dt,.08,.5)}}}

/* Seychelles - the kraken rising from the deep blue */
function kraken(sp,sc){const g=new T.Group(),arms=[],na=8,ns=28;
 const outer=col(0x6b1846),inner=col(0xf0a6b8),spot=col(0x2a0820);
 const mm=mstd({roughness:.45,metalness:.1,emissive:0x12020a});
 const mantle=new T.Mesh(new T.SphereGeometry(.11*sc,28,20),mm);{const p=mantle.geometry.attributes.position,c=[];for(let i=0;i<p.count;i++){const y=p.getY(i),x=p.getX(i),z=p.getZ(i);p.setY(i,y>0?y*1.7:y*.6);const q=outer.clone();if(hash(Math.floor(x*90)+Math.floor(y*90)*7+Math.floor(z*90)*13)>.8)q.lerp(spot,.7);c.push(q.r,q.g,q.b)}mantle.geometry.setAttribute('color',new T.Float32BufferAttribute(c,3));mantle.geometry.computeVertexNormals()}
 mantle.castShadow=true;g.add(mantle);
 const eyes=[];for(const sx of [-1,1]){const e=new T.Mesh(new T.SphereGeometry(.016*sc,10,8),glowM(0xffb21e,5));g.add(e);eyes.push([sx,e])}
 for(let k=0;k<na;k++){const a0=k/na*TAU+.2,out=V(Math.cos(a0),0,Math.sin(a0)),ref=V(-out.z,0,out.x);
  const m=tube(ns,8,mm,(s,sn)=>{const c=outer.clone().lerp(inner,clamp(-sn*1.4));if(sn<-.3&&Math.sin(s*120)>.4)c.lerp(col(0xfff0f4),.5);return c},ref);g.add(m);
  const R=[];for(let i=0;i<=ns;i++)R.push((.03*(1-i/ns)+.003)*sc);arms.push({m,out,ph:hash(k)*TAU,P:arr(ns),R,len:(.6+.25*hash(k+3))*sc})}
 const c=V(sp.x,0,sp.z),swirl=new T.Mesh(new T.RingGeometry(.16*sc,.42*sc,64,1).rotateX(-PI/2),new T.MeshBasicMaterial({color:0x9ff6ff,transparent:true,opacity:.18,blending:T.AdditiveBlending,depthWrite:false}));swirl.position.set(c.x,.004,c.z);g.add(swirl);
 return{obj:g,tick(t){const cyc=(t+hash(sp.z)*40)%34,rho=cyc<6?sm(0,6,cyc):cyc<22?1:cyc<28?1-sm(22,28,cyc):0;
  mantle.position.set(c.x,-.2*sc+rho*.17*sc,c.z);mantle.rotation.y=t*.05;mantle.rotation.z=Math.sin(t*.4)*.06;
  for(const [sx,e] of eyes)e.position.set(c.x+Math.cos(t*.05)*.09*sc+sx*Math.sin(t*.05)*.06*sc,mantle.position.y+.02*sc,c.z-Math.sin(t*.05)*.09*sc+sx*Math.cos(t*.05)*.06*sc);
  swirl.rotation.y=-t*.3;swirl.material.opacity=.05+.2*rho;
  for(const A of arms){const base=V(c.x,-.02,c.z).addScaledVector(A.out,.1*sc),up=V(0,1,0),ds=A.len/ns;let ph=1.35-.25*Math.sin(t*.7+A.ph);const curl=1.8+1.2*Math.sin(t*.5+A.ph*1.7);
   const p=base.clone();p.y-=(1-rho)*.45*sc;A.P[0].copy(p);
   for(let i=1;i<=ns;i++){const s=i/ns;ph-=(.3+s*s*curl*2.2)/ns*2.2;const sway=Math.sin(t*1.1+A.ph+s*4)*.35*s;
    const d=A.out.clone().multiplyScalar(Math.cos(ph)).addScaledVector(up,Math.sin(ph)).addScaledVector(V(-A.out.z,0,A.out.x),sway).normalize();p.addScaledVector(d,ds);A.P[i].copy(p)}
   A.m.upd(A.P,A.R);A.m.visible=rho>.01}
  mantle.visible=rho>.01},anchor:()=>mantle.visible?mantle.position:null}}

/* Seychelles - megalodon patrolling the reef drop-off, breaching now and then */
function megalodon(sp,sc){const g=new T.Group(),n=26,P=arr(n),R=[],SY=[],SX=[];
 const back=col(0x4d5d6c),belly=col(0xeef1f2);
 const body=tube(n,12,mstd({roughness:.5,metalness:.1}),(s,sn)=>back.clone().lerp(belly,sm(.05,-.2,sn)));g.add(body);
 for(let i=0;i<=n;i++){const s=i/n;R.push((.05*Math.pow(Math.sin(PI*Math.pow(s,.72)),.9)+.003)*sc);SY.push(1.25);SX.push(1)}
 const fm=new T.MeshStandardMaterial({color:0x4a5968,roughness:.5,side:T.DoubleSide});
 const dors=new T.Mesh(new T.BufferGeometry().setFromPoints([V(0,0,.035*sc),V(0,.085*sc,-.025*sc),V(0,0,-.05*sc)]),fm);g.add(dors);
 const tail=new T.Mesh(new T.BufferGeometry().setFromPoints([V(0,0,.01*sc),V(0,.09*sc,-.07*sc),V(0,0,-.03*sc),V(0,0,-.03*sc),V(0,-.06*sc,-.06*sc),V(0,0,.01*sc)]),fm);g.add(tail);
 const pecs=[];for(const sx of [-1,1]){const m=new T.Mesh(new T.BufferGeometry().setFromPoints([V(0,0,.02*sc),V(sx*.08*sc,-.03*sc,-.05*sc),V(0,0,-.025*sc)]),fm);g.add(m);pecs.push(m)}
 const eye=new T.Mesh(new T.SphereGeometry(.006*sc,6,5),new T.MeshStandardMaterial({color:0x050505,roughness:.1}));const e2=eye.clone();g.add(eye,e2);
 const rr=Math.min(sp.r*.6,.5),T0=hash(sp.x+1)*20,path=loopPath(sp,rr,.17,hash(sp.z)*6,t=>{const u=((t+T0)%28)/2.6;return -.016+(u<1?Math.sin(PI*u)*.24*sc:0)});
 [dors,tail,...pecs].forEach(m=>m.geometry.computeVertexNormals());
 const spray=emitter(260,false,u=>[.92,.98,1,1+u,(1-u)*.85]);g.add(spray.obj);let wasUp=false;
 return{obj:g,tick(t,dt){spineFrom(path,t,P,3);sideWiggle(P,.02*sc,s=>Math.sin(t*7-s*7)*Math.pow(1-s,1.5));body.upd(P,R,SX,SY);
  fix(dors,body.F[Math.round(n*.55)],0,R[Math.round(n*.55)]*1.15,0);fix(tail,body.F[1]);fix(pecs[0],body.F[Math.round(n*.66)],0,-R[Math.round(n*.66)]*.6,0);fix(pecs[1],body.F[Math.round(n*.66)],0,-R[Math.round(n*.66)]*.6,0);
  fix(eye,body.F[n-3],.028*sc,.012*sc,0);fix(e2,body.F[n-3],-.028*sc,.012*sc,0);
  const up=P[Math.round(n*.5)].y>.02;if(up!=wasUp){const q=P[Math.round(n*.5)];for(let i=0;i<70;i++)spray.emit(V(q.x,0,q.z),V((Math.random()-.5)*.3,.25+Math.random()*.25,(Math.random()-.5)*.3),1.2,.02*sc,.05)}wasUp=up;spray.tick(dt,.5,.3)}}}

/* shared walking creature: spine follows the path over the real ground, legs step */
function walker(o){const g=new T.Group(),n=o.n,P=arr(n),R=[],SX=[],SY=[],DY=[];
 const body=tube(n,o.nr||12,mstd({roughness:.75}),o.cf);g.add(body);
 for(let i=0;i<=n;i++){const q=o.prof(i/n);R.push(q[0]*o.sc);SX.push(q[1]);SY.push(q[2]);DY.push(q[3]*o.sc)}
 const legs=o.legs.map(L=>{const m=tube(2,7,mstd({roughness:.8}),()=>col(L.c||o.legC));g.add(m);return{...L,m,P:arr(2),R:[L.th*o.sc,L.th*.8*o.sc,L.th*.75*o.sc]}});
 const path=loopPath(o.sp,o.rr,o.v,o.ph,(t,p)=>gy(p.x,p.z)+o.hip*o.sc);
 const extra=o.extra?o.extra(g,body,o):null,step=o.v/(o.stride*o.sc)*PI;
 return{obj:g,tick(t,dt){spineFrom(path,t,P,o.len*o.sc/o.v);const bob=Math.sin(t*step*2)*.0025*o.sc;for(let i=0;i<=n;i++)P[i].y+=DY[i]+bob;
  if(o.wig)sideWiggle(P,o.wig*o.sc,s=>Math.sin(t*step-s*5)*(o.wigf?o.wigf(s):1));body.upd(P,R,SX,SY);
  for(const L of legs){const f=body.F[Math.round(L.s*n)],hip=f.p.clone().addScaledVector(f.s,L.side*R[Math.round(L.s*n)]*SX[Math.round(L.s*n)]*.7).addScaledVector(f.u,-R[Math.round(L.s*n)]*.3);
   const ph=t*step+(L.side>0?0:PI)+(L.front?PI*.5:0),fw=f.t.clone().setY(0).normalize(),ft=hip.clone().addScaledVector(fw,Math.sin(ph)*o.stride*o.sc*.5).addScaledVector(f.s,L.side*.004*o.sc);
   ft.y=gy(ft.x,ft.z)+Math.max(0,Math.cos(ph))*o.lift*o.sc;const kn=hip.clone().lerp(ft,.5).addScaledVector(fw,(L.kn||.01)*o.sc);L.P[0].copy(hip);L.P[1].copy(kn);L.P[2].copy(ft);L.m.upd(L.P,L.R)}
  if(extra)extra(t,dt,P,body)}}}

/* Seychelles - Aepyornis, the elephant bird, the largest bird that ever lived (Indian Ocean, Madagascar) */
function aepyornis(sp,sc,k){const fe=col(0x6e4a2c),fe2=col(0xb48a58),skin=col(0x8a95a4);
 return walker({sp,sc,n:14,len:.11,v:.02,rr:Math.min(sp.r*.55,.22),ph:k*2.1,hip:.08,stride:.045,lift:.016,legC:0x7d7466,
  prof:s=>[.038*Math.pow(Math.sin(PI*clamp(s*1.05)),.7)+.004,1,1.05,0],cf:(s,sn)=>fe.clone().lerp(fe2,clamp(sn*.8+.3)).multiplyScalar(.85+.3*hash(Math.floor(s*30)+(sn>0?7:0))),
  legs:[{s:.48,side:1,th:.008,kn:-.014},{s:.48,side:-1,th:.008,kn:-.014}],
  extra:(g,body)=>{const nk=tube(12,8,mstd({roughness:.7}),(s)=>fe.clone().lerp(skin,sm(.3,.9,s))),NP=arr(12),NR=[];g.add(nk);for(let i=0;i<=12;i++)NR.push((.014*(1-i/12)+.007)*sc);
   const head=new T.Group();g.add(head);head.add(new T.Mesh(new T.SphereGeometry(.012*sc,10,8),new T.MeshStandardMaterial({color:0x7b8592,roughness:.7})));
   const bk=new T.Mesh(new T.ConeGeometry(.006*sc,.028*sc,6).rotateX(PI/2).translate(0,-.002*sc,.02*sc),new T.MeshStandardMaterial({color:0x3c3a36,roughness:.5}));head.add(bk);
   for(const sx of [-1,1]){const e=new T.Mesh(new T.SphereGeometry(.0028*sc,6,4),new T.MeshStandardMaterial({color:0x111,roughness:.1}));e.position.set(sx*.009*sc,.004*sc,.006*sc);head.add(e)}
   return(t,dt,P)=>{const f=body.F[body.ns-1];for(let i=0;i<=12;i++){const s=i/12;NP[i].copy(f.p).addScaledVector(f.t,(s*.035+Math.sin(t*1.3+k)*.006*s)*sc).addScaledVector(V(0,1,0),s*.12*sc-s*s*.02*sc)}nk.upd(NP,NR);
    head.position.copy(NP[12]);head.lookAt(NP[12].clone().addScaledVector(f.t.clone().setY(0).normalize(),1).add(V(0,-.25,0)).add(V(Math.sin(t*.7+k)*.3,0,0)))}}})}

/* Cape - the Devil's Peak fire dragon; its smoke is the Table Mountain "tablecloth" */
function dragon(c,sc){const g=new T.Group(),n=44,P=arr(n),R=[],SY=[],SX=[];
 const back=col(0x8f1212),dark=col(0x3a0606),belly=col(0xe7a83c);
 const body=tube(n,12,mstd({roughness:.35,metalness:.25,emissive:0x1a0300}),(s,sn)=>{const c=back.clone().lerp(belly,clamp((-.25-sn)*1.7));if(sn>.2&&Math.sin(s*170)>.2)c.lerp(dark,.5);return c});g.add(body);
 for(let i=0;i<=n;i++){const s=i/n;let r;if(s<.5)r=.008+.04*sm(0,.5,s);else if(s<.78)r=.05+.016*Math.sin((s-.5)/.28*PI);else if(s<.92)r=.05-.022*sm(.78,.86,s);else{const h=(s-.92)/.08;r=.022*(1+.4*Math.sin(h*2.4))*(1-.75*h*h)+.002}
  R.push(r*sc);SY.push(s>.92?.7:1);SX.push(s>.5&&s<.8?1.15:1)}
 const spM=new T.MeshStandardMaterial({color:0x2a0505,roughness:.3,metalness:.3}),spG=new T.ConeGeometry(.006*sc,.03*sc,5).translate(0,.015*sc,0).rotateX(-.6),sps=[];for(let i=3;i<n-4;i+=2){const m=new T.Mesh(spG,spM);g.add(m);sps.push([i,m])}
 /* tail spade */
 const spade=poly([[0,.01*sc],[.035*sc,-.03*sc],[0,-.06*sc],[-.035*sc,-.03*sc]],new T.MeshStandardMaterial({color:0x5a0a0a,side:T.DoubleSide,roughness:.4}));g.add(spade);
 /* wings: inner arm panel + outer hand panel with scalloped membrane between finger bones */
 const memM=new T.MeshStandardMaterial({color:0x6a0f0f,emissive:0x4a0800,emissiveIntensity:.6,side:T.DoubleSide,roughness:.5,transparent:true,opacity:.94}),boneM=new T.MeshStandardMaterial({color:0x220303,roughness:.4});
 const W=[];for(const sx of [-1,1]){const sh=new T.Group(),el=new T.Group();sh.scale.set(sx*.82,.82,.82);
  sh.add(poly([[0,.04*sc],[.3*sc,.05*sc],[.32*sc,-.02*sc],[.22*sc,-.13*sc],[.1*sc,-.17*sc],[0,-.1*sc]],memM));
  const ab=new T.Mesh(new T.CylinderGeometry(.007*sc,.01*sc,.32*sc,6).rotateZ(PI/2).translate(.16*sc,0,.045*sc),boneM);sh.add(ab);
  el.position.set(.31*sc,0,.04*sc);sh.add(el);
  el.add(poly([[0,0],[.4*sc,-.01*sc],[.33*sc,-.08*sc],[.36*sc,-.17*sc],[.22*sc,-.15*sc],[.2*sc,-.26*sc],[.07*sc,-.18*sc],[.0,-.06*sc]],memM));
  for(const [a,b] of [[.4,-.01],[.36,-.17],[.2,-.26]]){const L=Math.hypot(a,b)*sc,bn=new T.Mesh(new T.CylinderGeometry(.003*sc,.006*sc,L,5).rotateZ(PI/2).translate(L/2,0,0),boneM);bn.rotation.y=-Math.atan2(b,a);el.add(bn)}
  g.add(sh);W.push({sh,el,sx})}
 /* head: horns, glowing eyes, opening jaw */
 const head=new T.Group();g.add(head);const hornM=new T.MeshStandardMaterial({color:0xe9dcc0,roughness:.4});
 for(const sx of [-1,1]){const h=new T.Mesh(new T.ConeGeometry(.006*sc,.07*sc,6).translate(0,.035*sc,0).rotateX(-1.15),hornM);h.position.set(sx*.013*sc,.012*sc,-.01*sc);h.rotation.z=-sx*.3;head.add(h);
  const e=new T.Mesh(new T.SphereGeometry(.005*sc,8,6),glowM(0xffe14a,6));e.position.set(sx*.014*sc,.008*sc,.018*sc);head.add(e)}
 const jaw=new T.Mesh(new T.ConeGeometry(.012*sc,.05*sc,6).rotateX(PI/2).translate(0,0,.025*sc),new T.MeshStandardMaterial({color:0x5a0b0b,roughness:.4}));jaw.position.set(0,-.01*sc,0);head.add(jaw);
 const fire=emitter(700,true,u=>u<.15?[1,.95,.7,1+u*3,1]:u<.5?[1,.55,.12,1.6+u*2,.9]:[.55,.12,.04,2.4+u*2,(1-u)*1.4]);g.add(fire.obj);
 const smoke=emitter(240,false,u=>[.86,.86,.9,2+u*5,(1-u)*.35]);g.add(smoke.obj);
 const R0=Math.min(RAD*.55,1.55),cx=c.x*Math.min(1,(RAD*.9-R0)/Math.max(.01,Math.hypot(c.x,c.z))),cz=c.z*Math.min(1,(RAD*.9-R0)/Math.max(.01,Math.hypot(c.x,c.z))),alt=Math.max(info.maxY,.15)+.35;
 const path=(t,o)=>{const a=t*.25;return o.set(cx+Math.cos(a)*R0+Math.cos(2*a)*R0*.18,alt+.12*Math.sin(a*2)+.03*Math.sin(t*1.4),cz+Math.sin(a)*R0*.8)};
 return{obj:g,tick(t,dt){spineFrom(path,t,P,2.4);sideWiggle(P,.025*sc,s=>Math.sin(t*3-s*8)*(1-s)*.8);
  const fl=Math.sin(t*4.2),glide=sm(.2,.8,.5+.5*Math.sin(t*.35));for(let i=0;i<=n;i++)P[i].y+=fl*.012*sc*sm(.4,.8,i/n)*(1-glide*.7);
  body.upd(P,R,SX,SY);for(const [i,m] of sps)fix(m,body.F[i],0,R[i]*.95,0);fix(spade,body.F[0]);
  const shF=body.F[Math.round(n*.7)];for(const w of W){fix(w.sh,shF,w.sx*R[Math.round(n*.7)]*.6,R[Math.round(n*.7)]*.5,.01*sc);const fa=.15+(.62*Math.sin(t*4.2))*(1-glide*.75);w.sh.rotateZ(w.sx*fa);w.el.rotation.z=(-.35-.4*Math.sin(t*4.2-.7))*(1-glide*.6)}
  fix(head,body.F[n-2]);const br=((t+3)%10)<2.3;jaw.rotation.x=br?.55:.05*Math.sin(t);
  const mouth=head.localToWorld(V(0,-.004*sc,.06*sc));g.worldToLocal(mouth);const fw=body.F[n].t;
  if(br)for(let i=0;i<Math.ceil(dt*320);i++)fire.emit(mouth,fw.clone().multiplyScalar(.85).add(V(0,-.12,0)),.55+Math.random()*.4,.03*sc,.22);
  if(Math.random()<dt*10)smoke.emit(body.F[Math.round(n*.92)].p,V(0,.02,0),4,.04*sc,.02);fire.tick(dt,-.15,1.2);smoke.tick(dt,-.01,.2)}}}

/* Cape - Adamastor, the Titan of the Cape of Storms (Camões, Os Lusíadas), rising from the sea off Cape Point */
function adamastor(sp,sc){const g=new T.Group(),rock=col(0x46536a),moss=col(0x6f8fa0),dk=col(0x1c2230);
 const cf=(s,sn,cs)=>{const c=rock.clone().lerp(dk,hash(Math.floor(s*40)*3+Math.floor((sn+cs)*6))*.6);if(sn>.5)c.lerp(moss,.25);return c};
 const tm=mstd({roughness:.85,metalness:.1,emissive:0x0a1626}),torso=tube(14,16,tm,cf,V(0,0,1)),TP=arr(14),TR=[],TS=[];g.add(torso);
 for(let i=0;i<=14;i++){const s=i/14;TR.push((s<.5?.14+.05*s:s<.82?.165+.07*Math.sin((s-.5)/.32*PI*.5):.235*(1-sm(.82,1,s))+.07)*sc);TS.push(1.35)}
 const headG=new T.Group();g.add(headG);const hd=new T.Mesh(new T.SphereGeometry(.1*sc,20,16),mstd({vertexColors:false,color:0x4f5d75,roughness:.8,emissive:0x0a1626}));hd.scale.set(1,1.15,1.05);headG.add(hd);
 const spk=new T.MeshStandardMaterial({color:0x2a3446,roughness:.6,metalness:.2});for(let i=0;i<7;i++){const a=(i/6-.5)*2.2,m=new T.Mesh(new T.ConeGeometry(.018*sc,(.09+.05*Math.cos(a))*sc,6).translate(0,.045*sc,0),spk);m.position.set(Math.sin(a)*.075*sc,.085*sc,Math.cos(a)*.02*sc-.01*sc);m.rotation.z=-a*.45;headG.add(m)}
 const crack=new T.Mesh(new T.SphereGeometry(.03*sc,10,8),glowM(0x8fe8ff,3));crack.scale.set(1.6,.5,.4);crack.position.set(0,-.06*sc,.08*sc);headG.add(crack);
 const beard=new T.Mesh(new T.ConeGeometry(.085*sc,.26*sc,14).rotateX(PI).translate(0,-.13*sc,.04*sc),new T.MeshStandardMaterial({color:0xe3ebf3,emissive:0x4a5a70,roughness:1,transparent:true,opacity:.92}));headG.add(beard);
 for(const sx of [-1,1]){const e=new T.Mesh(new T.SphereGeometry(.014*sc,10,8),glowM(0x8fe8ff,8));e.position.set(sx*.035*sc,.02*sc,.078*sc);headG.add(e)}
 const brow=new T.Mesh(new T.BoxGeometry(.12*sc,.02*sc,.04*sc),mstd({vertexColors:false,color:0x2a303a}));brow.position.set(0,.045*sc,.07*sc);headG.add(brow);
 const arms=[-1,1].map(sx=>{const m=tube(10,10,tm,cf,V(0,0,1));g.add(m);const h=new T.Mesh(new T.DodecahedronGeometry(.065*sc,1),mstd({vertexColors:false,color:0x3d4a5e,roughness:.85,flatShading:true}));g.add(h);const pa=new T.Mesh(new T.DodecahedronGeometry(.09*sc,0),mstd({vertexColors:false,color:0x334055,roughness:.7,flatShading:true}));g.add(pa);const R=[];for(let i=0;i<=10;i++)R.push((.085-.03*i/10)*sc);return{sx,m,h,pa,R,P:arr(10)}});
 const clouds=new T.Group();g.add(clouds);for(let i=0;i<10;i++){const m=new T.Mesh(new T.SphereGeometry((.07+.05*hash(i))*sc,14,10),new T.MeshStandardMaterial({color:0xc9d1de,emissive:0x2a3550,roughness:1,transparent:true,opacity:.5,depthWrite:false}));m.scale.y=.55;m.userData={a:i/10*TAU,r:(.26+.08*hash(i+5))*sc,y:(.05*hash(i+9))*sc};clouds.add(m)}
 const bolt=new T.LineSegments(new T.BufferGeometry(),new T.LineBasicMaterial({color:0xdff6ff,transparent:true,opacity:1,blending:T.AdditiveBlending}));g.add(bolt);
 const L=FL;
 const ring=new T.Mesh(new T.RingGeometry(.2*sc,.24*sc,48).rotateX(-PI/2),new T.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.4,depthWrite:false}));g.add(ring);
 const c=V(sp.x,0,sp.z);let nf=1,fl=0;
 return{obj:g,tick(t,dt){const cyc=(t+7)%52,rho=cyc<7?sm(0,7,cyc):cyc<38?1:cyc<45?1-sm(38,45,cyc):0;g.visible=rho>.005;if(!g.visible){L.intensity=0;return}
  const base=-.62*sc+rho*.62*sc,yaw=Math.sin(t*.12)*.6;const fwd=V(Math.sin(yaw),0,Math.cos(yaw)),sd=V(fwd.z,0,-fwd.x);
  for(let i=0;i<=14;i++){const s=i/14;TP[i].set(c.x+fwd.x*Math.sin(t*.3)*.02*s*sc,base+s*.7*sc,c.z+fwd.z*Math.sin(t*.3)*.02*s*sc)}torso.upd(TP,TR,TS);
  const top=TP[14];headG.position.set(top.x,top.y+.05*sc,top.z);headG.rotation.y=yaw+Math.sin(t*.5)*.15;
  for(const A of arms){const sh=TP[12].clone().addScaledVector(sd,A.sx*.27*sc),rise=.5+.5*Math.sin(t*.45+A.sx),el=sh.clone().addScaledVector(sd,A.sx*.14*sc).add(V(0,(.05+.12*rise)*sc,0)).addScaledVector(fwd,.08*sc),hn=el.clone().addScaledVector(fwd,.15*sc).add(V(0,(.06+.18*rise)*sc,0)).addScaledVector(sd,A.sx*.05*sc);
   for(let i=0;i<=10;i++){const s=i/10;A.P[i].copy(s<.5?sh.clone().lerp(el,s*2):el.clone().lerp(hn,(s-.5)*2))}A.m.upd(A.P,A.R);A.h.position.copy(hn);A.h.rotation.set(t*.2,A.sx,0);A.pa.position.copy(sh).add(V(0,.04*sc,0));A.pa.rotation.y=yaw}
  clouds.children.forEach(m=>{const u=m.userData,a=u.a+t*.25;m.position.set(top.x+Math.cos(a)*u.r,top.y+.12*sc+u.y+Math.sin(t+u.a)*.02,top.z+Math.sin(a)*u.r)});
  ring.position.set(c.x,.003,c.z);ring.scale.setScalar(1+.15*Math.sin(t*1.3));ring.material.opacity=.35*rho;
  nf-=dt;if(nf<0){nf=1.5+Math.random()*3.5;fl=.18;const pts=[];let p=V(top.x+(Math.random()-.5)*.4*sc,top.y+.25*sc,top.z+(Math.random()-.5)*.4*sc);for(let i=0;i<9;i++){const q=p.clone().add(V((Math.random()-.5)*.08*sc,-.07*sc,(Math.random()-.5)*.08*sc));pts.push(p,q);p=q}bolt.geometry.setFromPoints(pts);L.position.copy(p).add(V(0,.1,0))}
  fl-=dt;bolt.visible=fl>0;L.intensity=fl>0?14*rho:0},anchor:()=>g.visible?TP[11]:null}}

/* Cape - the Flying Dutchman, the ghost ship of the Cape of Good Hope */
function dutchman(sp,sc){const g=new T.Group(),ship=new T.Group();g.add(ship);
 const gm=new T.MeshBasicMaterial({color:0x5dffbe,transparent:true,opacity:.42,blending:T.AdditiveBlending,depthWrite:false,side:T.DoubleSide}),hm=new T.MeshBasicMaterial({color:0x2fbf8a,transparent:true,opacity:.55,blending:T.AdditiveBlending,depthWrite:false,side:T.DoubleSide});
 const hull=new T.Mesh(new T.SphereGeometry(1,20,10,0,TAU,PI/2,PI/2),hm);hull.scale.set(.045*sc,.05*sc,.15*sc);ship.add(hull);
 const deck=new T.Mesh(new T.BoxGeometry(.07*sc,.012*sc,.22*sc),hm);deck.position.y=.004*sc;ship.add(deck);const stern=new T.Mesh(new T.BoxGeometry(.075*sc,.04*sc,.05*sc),hm);stern.position.set(0,.022*sc,-.11*sc);ship.add(stern);
 for(const [z,h] of [[.07,.2],[0,.25],[-.07,.19]]){const m=new T.Mesh(new T.CylinderGeometry(.002*sc,.003*sc,h*sc,5).translate(0,h*sc/2,0),hm);m.position.z=z*sc;ship.add(m);
  for(const [y,w] of [[.45,.11],[.75,.08]]){const s=poly([[-w*sc/2,0],[w*sc/2,0],[w*sc*.46,-.06*sc],[w*sc*.2,-.075*sc],[0,-.06*sc],[-w*sc*.25,-.08*sc],[-w*sc*.5,-.065*sc]],gm);s.rotation.x=-PI/2;s.position.set(0,h*sc*y+.06*sc,z*sc+.004*sc);ship.add(s)}}
 const lan=[];for(const z of [.13,-.13]){const l=new T.Mesh(new T.SphereGeometry(.007*sc,8,6),glowM(0x8dffd0,5));l.position.set(0,.05*sc,z*sc);ship.add(l);lan.push(l)}
 const mist=emitter(200,true,u=>[.4,1,.75,1+u*3,(1-u)*.35]);g.add(mist.obj);
 const rr=Math.min(sp.r*.6,.5),path=loopPath(sp,rr,.06,hash(sp.x+2)*6,t=>.035+.008*Math.sin(t*1.1)),p=V(),q=V();
 return{obj:g,tick(t,dt){path(t,p);path(t+.3,q);ship.position.copy(p);ship.lookAt(q.x,p.y,q.z);ship.rotation.z+=Math.sin(t*.9)*.06;ship.rotateX(Math.sin(t*1.3)*.04);
  const f=.55+.45*Math.sin(t*.6)*Math.sin(t*.23);gm.opacity=.4*f;hm.opacity=.55*f;lan.forEach(l=>l.material.emissiveIntensity=3+3*f);
  if(Math.random()<dt*30)mist.emit(p.clone().add(V((Math.random()-.5)*.06*sc,-.02,(Math.random()-.5)*.1*sc)),V(0,.01,0),2.5,.03*sc,.01);mist.tick(dt,0,.1)},anchor:()=>ship.position}}

/* Cape - Massospondylus, an Early Jurassic dinosaur first found in South Africa */
function massospondylus(sp,sc,k){const a=col(0x4f6a3a),b=col(0xc9c08a),st=col(0x24361c);
 return walker({sp,sc,n:30,len:.24,v:.018,rr:Math.min(sp.r*.55,.25),ph:k*2.4,hip:.05,stride:.05,lift:.012,legC:0x55602a,wig:.008,wigf:s=>s<.4?(.4-s)*2.5:0,
  prof:s=>{let r;if(s<.38)r=.004+.026*sm(0,.38,s);else if(s<.6)r=.03+.006*Math.sin((s-.38)/.22*PI);else if(s<.93)r=.03-.02*sm(.6,.75,s);else{const h=(s-.93)/.07;r=.013*(1+.3*Math.sin(h*2.5))*(1-.7*h*h)+.002}
   return[r,1,1.1,s>.6?.075*sm(.6,.95,s)-.01*sm(.9,1,s):-.012*sm(.38,0,s)]},
  cf:(s,sn)=>{const c=a.clone().lerp(b,clamp((-.2-sn)*1.5));if(sn>-.1&&Math.sin(s*60)>.55)c.lerp(st,.6);return c},
  legs:[{s:.4,side:1,th:.011,kn:.012},{s:.4,side:-1,th:.011,kn:.012},{s:.58,side:1,th:.007,front:1,kn:-.008},{s:.58,side:-1,th:.007,front:1,kn:-.008}],
  extra:(g,body)=>{const eyes=[-1,1].map(sx=>{const e=new T.Mesh(new T.SphereGeometry(.003*sc,6,4),new T.MeshStandardMaterial({color:0x1a1200,roughness:.1}));g.add(e);return[sx,e]});
   return()=>{const f=body.F[body.ns-2];for(const [sx,e] of eyes)fix(e,f,sx*.009*sc,.005*sc,0)}}})}

/* Dubai - the Roc of the Arabian Nights */
function roc(c,sc){const g=new T.Group(),n=18,P=arr(n),R=[],SY=[];
 const br=col(0x4a2c17),gold=col(0xd9a441),cream=col(0xeadcc0);
 const body=tube(n,12,mstd({roughness:.85}),(s,sn)=>s>.78?gold.clone().lerp(cream,clamp(-sn)):br.clone().lerp(gold,clamp(-sn*.6)).multiplyScalar(.85+.3*hash(Math.floor(s*40)+Math.floor(sn*3)*5)));g.add(body);
 for(let i=0;i<=n;i++){const s=i/n;let r=s<.75?.012+.045*Math.sin(PI*clamp(s/.75*.95+.05)):s<.86?.03:(.034*(1-sm(.9,1,s)*.7));R.push(r*sc);SY.push(1)}
 const fM=new T.MeshStandardMaterial({color:0x5a361c,roughness:.9,side:T.DoubleSide}),tipM=new T.MeshStandardMaterial({color:0x2c1a0e,roughness:.9,side:T.DoubleSide});
 const W=[];for(const sx of [-1,1]){const sh=new T.Group(),el=new T.Group();sh.scale.x=sx;
  const zz=[];for(let i=0;i<=7;i++){const x=i/7*.38*sc;zz.push([x,-(i%2?.15:.12)*sc-.02*sc*Math.sin(i/7*PI)])}
  sh.add(poly([[0,.05*sc],[.38*sc,.06*sc],...zz.reverse()],fM));el.position.set(.37*sc,0,.04*sc);sh.add(el);
  const pr=[[0,.02*sc]];for(let i=0;i<7;i++){const a=-.15-i*.22;pr.push([Math.cos(a)*.48*sc,Math.sin(a)*.48*sc-.02*sc],[Math.cos(a-.11)*.36*sc,Math.sin(a-.11)*.36*sc-.02*sc])}pr.push([0,-.17*sc]);
  el.add(poly(pr,tipM));g.add(sh);W.push({sh,el,sx})}
 const fan=poly([[0,.02*sc],[.08*sc,-.14*sc],[.03*sc,-.17*sc],[0,-.15*sc],[-.03*sc,-.17*sc],[-.08*sc,-.14*sc]],fM);g.add(fan);
 const head=new T.Group();g.add(head);const bk=new T.Mesh(new T.ConeGeometry(.012*sc,.05*sc,8).rotateX(PI/2).translate(0,0,.03*sc),new T.MeshStandardMaterial({color:0xf2c14e,roughness:.4}));bk.rotation.x=.35;head.add(bk);
 for(const sx of [-1,1]){const e=new T.Mesh(new T.SphereGeometry(.005*sc,8,6),glowM(0xffcc33,4));e.position.set(sx*.018*sc,.01*sc,.012*sc);head.add(e)}
 const talon=new T.Mesh(new T.ConeGeometry(.012*sc,.06*sc,6).rotateX(-PI/2),new T.MeshStandardMaterial({color:0x2a2a26}));g.add(talon);
 const R0=Math.min(RAD*.62,1.75),alt=Math.max(info.maxY,.1)+.62;
 const path=(t,o)=>{const a=-t*.16+1;return o.set(c.x*.3+Math.cos(a)*R0+Math.sin(2*a)*R0*.15,alt+.1*Math.sin(a*1.5),c.z*.3+Math.sin(a)*R0*.85)};
 return{obj:g,tick(t){spineFrom(path,t,P,1.4);body.upd(P,R,null,SY);const glide=sm(.1,.7,.5+.5*Math.sin(t*.28));
  const sF=body.F[Math.round(n*.62)];for(const w of W){fix(w.sh,sF,w.sx*R[Math.round(n*.62)]*.7,R[Math.round(n*.62)]*.4,0);w.sh.rotateZ(w.sx*(.08+.55*Math.sin(t*2.6)*(1-glide)));w.el.rotation.z=(-.2-.35*Math.sin(t*2.6-.8))*(1-glide)+.05*glide}
  fix(fan,body.F[0]);fan.rotateX(-.1);fix(head,body.F[n-1]);fix(talon,body.F[Math.round(n*.45)],0,-R[Math.round(n*.45)]*1.1,0)}}}

/* Dubai - a djinn of blue smoke spiralling around the tallest tower */
function djinn(c,top,sc){const g=new T.Group(),N=1600,geo=ptsGeo(N),pm=ptsMat(true),smk=new T.Points(geo,pm);smk.frustumCulled=false;g.add(smk);
 const seeds=Float32Array.from({length:N},(_,i)=>hash(i*1.37));
 const bm=new T.MeshStandardMaterial({color:0x3b6dff,emissive:0x1d3bff,emissiveIntensity:1.1,transparent:true,opacity:.82,roughness:.4,vertexColors:true,side:T.DoubleSide});
 const torso=tube(12,14,bm,(s,sn)=>col(0x4f86ff).lerp(col(0x9fd0ff),clamp(sn*.5+.3)),V(0,0,1)),TP=arr(12),TR=[];g.add(torso);for(let i=0;i<=12;i++){const s=i/12;TR.push((.012+.05*Math.pow(s,1.2)-.035*sm(.85,1,s))*sc)}
 const head=new T.Group();g.add(head);head.add(new T.Mesh(new T.SphereGeometry(.035*sc,16,12),bm.clone()));head.children[0].material.vertexColors=false;
 const gold=new T.MeshStandardMaterial({color:0xffc94a,metalness:1,roughness:.25,emissive:0x4a2a00});
 const knot=new T.Mesh(new T.ConeGeometry(.012*sc,.05*sc,10).translate(0,.06*sc,0),gold);head.add(knot);
 for(const sx of [-1,1]){const e=new T.Mesh(new T.SphereGeometry(.006*sc,8,6),glowM(0xffffff,6));e.position.set(sx*.013*sc,.006*sc,.03*sc);head.add(e);const ear=new T.Mesh(new T.TorusGeometry(.008*sc,.002*sc,6,12),gold);ear.position.set(sx*.034*sc,-.01*sc,0);head.add(ear)}
 const arms=[-1,1].map(sx=>{const m=tube(10,8,bm,()=>col(0x5a8cff),V(0,0,1));g.add(m);const b=new T.Mesh(new T.TorusGeometry(.016*sc,.004*sc,6,16),gold);g.add(b);const R=[];for(let i=0;i<=10;i++)R.push((.017-.006*i/10)*sc);return{sx,m,b,R,P:arr(10)}});
 const h0=Math.max(top,.25)*.85+.06,orb=.16*sc;
 return{obj:g,tick(t){const a=t*.22,cx=c.x+Math.cos(a)*orb,cz=c.z+Math.sin(a)*orb,y0=h0+.02*Math.sin(t*1.2),fwd=V(-Math.sin(a+PI/2),0,Math.cos(a+PI/2)).normalize().multiplyScalar(-1),sd=V(fwd.z,0,-fwd.x);
  const ps=geo.attributes.position.array,cc=geo.attributes.color.array,ss=geo.attributes.aSize.array,aa=geo.attributes.aA.array;
  for(let i=0;i<N;i++){const u=(seeds[i]+t*.07)%1,ang=u*TAU*4.5+t*1.4+seeds[i]*.6,rr=(.02+.16*(1-u)*(1-u))*sc*(1+.3*Math.sin(seeds[i]*40)),yy=c.y+u*(y0-c.y-.02);
   const px=c.x+(cx-c.x)*u+Math.cos(ang)*rr,pz=c.z+(cz-c.z)*u+Math.sin(ang)*rr;ps[i*3]=px;ps[i*3+1]=yy;ps[i*3+2]=pz;
   const m=u;cc[i*3]=.25+.4*m;cc[i*3+1]=.45+.35*m;cc[i*3+2]=1;ss[i]=(.012+.03*(1-u))*sc*(.6+seeds[i]);aa[i]=.5*sm(0,.08,u)*(.4+.6*u)}
  for(const k of ['position','color','aSize','aA'])geo.attributes[k].needsUpdate=true;
  for(let i=0;i<=12;i++){const s=i/12;TP[i].set(cx+Math.sin(t*1.5-s*3)*.01*(1-s)*sc,y0+s*.16*sc,cz)}torso.upd(TP,TR);
  head.position.set(cx,y0+.2*sc,cz);head.lookAt(cx+fwd.x,y0+.2*sc,cz+fwd.z);
  for(const A of arms){const sh=V(cx,y0+.145*sc,cz).addScaledVector(sd,A.sx*.05*sc),el=sh.clone().addScaledVector(sd,A.sx*.05*sc).add(V(0,-.04*sc,0)).addScaledVector(fwd,.02*sc),hn=V(cx,y0+.1*sc,cz).addScaledVector(fwd,.05*sc).addScaledVector(sd,-A.sx*.02*sc);
   for(let i=0;i<=10;i++){const s=i/10;A.P[i].copy(s<.5?sh.clone().lerp(el,s*2):el.clone().lerp(hn,(s-.5)*2))}A.m.upd(A.P,A.R);A.b.position.copy(A.P[8]);A.b.lookAt(hn)}}}}

/* Dubai - Bahamut, the colossal fish that carries the world in Arabian cosmology */
function bahamut(sp,sc){const g=new T.Group(),n=40,P=arr(n),R=[],SY=[],SX=[];
 const deep=col(0x0b2a6b),gold=col(0xf2c057),pale=col(0xbfe9ff);
 const body=tube(n,16,mstd({roughness:.3,metalness:.45,emissive:0x061433}),(s,sn,cs,j)=>{const c=deep.clone().lerp(pale,clamp(-sn*1.3));const sc2=Math.sin(s*110+(j%2)*PI)*Math.sin(j*1.6);if(sc2>.55)c.lerp(gold,.75);return c});g.add(body);
 for(let i=0;i<=n;i++){const s=i/n;R.push((.11*Math.pow(Math.sin(PI*Math.pow(s,.78)),.85)+.006)*sc);SY.push(1.35);SX.push(.8)}
 const fm=new T.MeshStandardMaterial({color:0x3a6fd8,emissive:0x1b3c9a,emissiveIntensity:.9,side:T.DoubleSide,transparent:true,opacity:.85,roughness:.3});
 const sail=poly([[0,.1*sc],[.0,-.18*sc],[.08*sc,-.16*sc],[.1*sc,-.07*sc],[.1*sc,.04*sc]],fm);g.add(sail);
 const fluke=poly([[0,.02*sc],[.24*sc,-.16*sc],[.12*sc,-.07*sc],[0,-.04*sc],[-.12*sc,-.07*sc],[-.24*sc,-.16*sc]],fm);g.add(fluke);
 const pec=[-1,1].map(()=>{const m=poly([[0,.03*sc],[.18*sc,-.08*sc],[.03*sc,-.08*sc]],fm);g.add(m);return m});
 const eyes=[-1,1].map(()=>{const e=new T.Mesh(new T.SphereGeometry(.016*sc,10,8),glowM(0xffe48a,5));g.add(e);return e});
 const runes=emitter(300,true,u=>[1,.85,.45,1,Math.sin(u*PI)*.9]);g.add(runes.obj);const spout=emitter(260,true,u=>[.6,.9,1,1+u*2,(1-u)*.8]);g.add(spout.obj);
 const rr=Math.min(sp.r*.6,.95),path=loopPath(sp,rr,.07,hash(sp.x)*6,t=>(-.1+.045*Math.sin(t*.33))*sc);let sp0=0;
 return{obj:g,tick(t,dt){spineFrom(path,t,P,1.4*sc/.07);sideWiggle(P,.03*sc,s=>Math.sin(t*1.6-s*5)*Math.pow(1-s,1.4));body.upd(P,R,SX,SY);
  const k=Math.round(n*.58);fix(sail,body.F[k],0,R[k]*1.3,0);sail.rotateZ(PI/2);fix(fluke,body.F[1]);fix(pec[0],body.F[Math.round(n*.72)],R[Math.round(n*.72)]*.7,-R[Math.round(n*.72)]*.4,0);fix(pec[1],body.F[Math.round(n*.72)],-R[Math.round(n*.72)]*.7,-R[Math.round(n*.72)]*.4,0);pec[1].scale.x=-1;
  fix(eyes[0],body.F[n-4],R[n-4]*.75,R[n-4]*.35,0);fix(eyes[1],body.F[n-4],-R[n-4]*.75,R[n-4]*.35,0);
  if(Math.random()<dt*60){const i=4+Math.floor(Math.random()*(n-8)),f=body.F[i],a=Math.random()*TAU;runes.emit(f.p.clone().addScaledVector(f.s,Math.cos(a)*R[i]*.85).addScaledVector(f.u,Math.sin(a)*R[i]*1.15),V(0,.004,0),2,.02*sc,0)}runes.tick(dt);
  const hy=P[n-3].y;sp0-=dt;if(hy>-.075*sc&&sp0<0){sp0=.03;const f=body.F[n-6];spout.emit(f.p.clone().addScaledVector(f.u,R[n-6]),V(0,.5,0),1.2,.03*sc,.12)}spout.tick(dt,.55,.2)}}}

/* Dubai - Stegotetrabelodon, the four-tusked elephant whose 7-million-year-old trackway is at Mleisa, Abu Dhabi */
function stego(sp,sc,k){const a=col(0x8a7762),b=col(0xb3a089);
 return walker({sp,sc,n:14,len:.2,v:.016,rr:Math.min(sp.r*.55,.3),ph:k*1.9,hip:.072,stride:.05,lift:.012,legC:0x7a6a58,
  prof:s=>{let r;if(s<.1)r=.01+.03*sm(0,.1,s);else if(s<.75)r=.05+.012*Math.sin((s-.1)/.65*PI);else{const h=(s-.75)/.25;r=.05*(1-h*.45)+.004}return[r,.95,1.1,s>.75?-.01*sm(.75,1,s):0]},
  cf:(s,sn,cs,j)=>a.clone().lerp(b,clamp(sn*.4+.2)).multiplyScalar(.85+.25*hash(Math.floor(s*30)*11+j)),
  legs:[{s:.22,side:1,th:.017,kn:-.004},{s:.22,side:-1,th:.017,kn:-.004},{s:.66,side:1,th:.018,front:1,kn:.004},{s:.66,side:-1,th:.018,front:1,kn:.004}],
  extra:(g,body)=>{const tr=tube(12,8,mstd({roughness:.8}),()=>a.clone().multiplyScalar(.9)),TP=arr(12),TRr=[];g.add(tr);for(let i=0;i<=12;i++)TRr.push((.012-.007*i/12)*sc);
   const tm=new T.MeshStandardMaterial({color:0xf1e7cf,roughness:.35}),tusks=[[1,.006,.1,-.35],[-1,.006,.1,-.35],[1,-.012,.06,.25],[-1,-.012,.06,.25]].map(([sx,y,l,tilt])=>{const m=new T.Mesh(new T.ConeGeometry(.005*sc,l*sc,6).rotateX(PI/2).translate(0,0,l*sc/2),tm);m.userData={sx,y,tilt};g.add(m);return m});
   const em=new T.MeshStandardMaterial({color:0x9a8670,roughness:.8,side:T.DoubleSide}),ears=[-1,1].map(sx=>{const m=new T.Mesh(new T.CircleGeometry(.03*sc,14),em);m.userData={sx};g.add(m);return m});
   return(t,dt,P)=>{const f=body.F[body.ns-1],hf=body.F[body.ns];
    for(let i=0;i<=12;i++){const s=i/12,sw=Math.sin(t*1.1+k*2-s*2)*.25*s;TP[i].copy(hf.p).addScaledVector(f.t,(.02+s*.02+Math.sin(sw)*.02*s)*sc).addScaledVector(f.s,Math.sin(sw)*.03*s*sc).addScaledVector(V(0,1,0),-s*.085*sc+s*s*.025*sc*Math.sin(t*.6+k))}tr.upd(TP,TRr);
    for(const m of tusks){const u=m.userData;fix(m,f,u.sx*.018*sc,u.y*sc,.02*sc);m.rotateX(-u.tilt);m.rotateY(u.sx*.12)}
    for(const m of ears){fix(m,f,m.userData.sx*.045*sc,.01*sc,-.015*sc);m.rotateY(m.userData.sx*(1.2+.35*Math.sin(t*2+k)))}}}})}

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

/* ---------- who they are: shown on each creature's card ---------- */
const META={
 serpent:{t:'Lagoon Sea Serpent',s:'Legend · sailors of the Indian Ocean',zd:.75,sea:1,
  x:'Sea serpents fill the logbooks and harbour tales of the old Indian Ocean trade routes. In this world a jade serpent with a golden belly coils through the clear Seychelles lagoons, breaking the surface in three bright arches before sliding back under the reef.',
  d:'Mythical. Sea-serpent sightings were reported for centuries by sailors worldwide; most are now explained as oarfish, whales or floating weed.'},
 kraken:{t:'Kraken',s:'Legend · the monster of the deep',zd:1.1,sea:1,
  x:'The kraken began in Norse sailors’ stories of a sea monster so large it was mistaken for an island. It rises here from the deep blue water beyond the reef, arms curling out of a whirlpool, then sinks out of sight again.',
  d:'Mythical, but inspired by real giant squid (Architeuthis), which live in the deep Indian Ocean and reach about 12 m.'},
 megalodon:{t:'Megalodon',s:'Prehistoric · 23 to 3.6 million years ago',zd:.6,sea:1,
  x:'Otodus megalodon was the largest shark that ever lived. Its fossil teeth, up to 18 cm long, are found in ocean sediments around the world. Here it patrols the reef drop-off and breaches now and then.',
  d:'Real. Estimated length 15–20 m. Extinct about 3.6 million years ago.'},
 aepyornis:{t:'Elephant Bird',s:'Prehistoric · Aepyornis maximus',zd:.45,
  x:'The elephant birds of Madagascar, the Seychelles’ great island neighbour, were the heaviest birds known. Flightless, about 3 m tall, they laid the largest eggs of any animal. Here a small flock wanders the island forest.',
  d:'Real. Lived in Madagascar until about 1,000 years ago. Eggs held about 8 litres.'},
 dragon:{t:'Devil’s Peak Dragon',s:'Fantasy · inspired by a Cape Town legend',zd:1.1,fly:1,
  x:'Cape Town folklore says the “tablecloth” cloud over Table Mountain is smoke from a contest between the pirate Jan van Hunks and the devil on Devil’s Peak. In this world the smoke comes from a crimson fire dragon that circles the mountain.',
  d:'Fantasy creature made for this map. The van Hunks smoking-contest legend is a real Cape Town tale.'},
 adamastor:{t:'Adamastor',s:'Legend · Titan of the Cape of Storms',zd:1.4,sea:1,
  x:'In Luís de Camões’ epic poem Os Lusíadas (1572), Adamastor is the giant who guards the Cape of Good Hope and threatens Vasco da Gama’s fleet with storms. Here he rises waist-deep from the sea, crowned with storm clouds and lightning.',
  d:'From Portuguese literature. The Cape was first called the Cape of Storms by Bartolomeu Dias in 1488.'},
 dutchman:{t:'The Flying Dutchman',s:'Legend · the ghost ship of the Cape',zd:.55,sea:1,
  x:'Sailors told of a ship doomed never to make port, forever trying to round the Cape of Good Hope. Its glowing outline is said to appear in storms, a warning of disaster.',
  d:'Legend from the 1700s onward. Funicular and viewpoints at Cape Point are named after it.'},
 massospondylus:{t:'Massospondylus',s:'Prehistoric · South Africa, about 200 million years ago',zd:.6,
  x:'Massospondylus was a long-necked plant-eating dinosaur of the Early Jurassic, one of the first dinosaurs ever named from Africa. Nests with embryos, among the oldest known, were found in the Golden Gate Highlands of South Africa.',
  d:'Real. About 4–6 m long. Named by Richard Owen in 1854.'},
 roc:{t:'Roc',s:'Legend · the Arabian Nights',zd:1.2,fly:1,
  x:'In the voyages of Sinbad the Sailor, the roc is a bird so vast it carries off elephants and blots out the sun. Here it soars on slow wingbeats over the Gulf, its shadow sweeping across the desert.',
  d:'Mythical. The legend may echo Madagascar’s real elephant birds, reported by medieval Arab travellers.'},
 djinn:{t:'Djinn',s:'Legend · Arabian folklore',zd:.7,
  x:'In Arabian folklore the djinn are spirits made of smokeless fire, living unseen beside humans. This one rises from a spiral of blue smoke out of the sand and drifts above the land, arms folded, gold at its wrists.',
  d:'From pre-Islamic and Islamic tradition. The word gives English “genie”.'},
 bahamut:{t:'Bahamut',s:'Legend · Arabian cosmology',zd:1.6,sea:1,
  x:'Medieval Arabic cosmology describes Bahamut, a fish of unimaginable size, swimming in the cosmic ocean and carrying a bull on whose back the earth rests. Here it glides through the Gulf, golden scales glowing, spouting light as it surfaces.',
  d:'Mythical. Described by writers such as al-Qazwini in the 13th century.'},
 stego:{t:'Stegotetrabelodon',s:'Prehistoric · Abu Dhabi, about 7 million years ago',zd:.6,
  x:'A relative of elephants with four tusks, two above and two below. At Mleisa in Abu Dhabi, a 7-million-year-old trackway records a whole herd walking together, thought to be left by Stegotetrabelodon.',
  d:'Real. Fossils come from the Baynunah Formation of the UAE.'}};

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
 sand:{n:'Sand',a:'#ffd08a',b:'#a0522d',p:'M2 19c3-4 6-6 10-6s7 2 10 6zM6 12c2-3 4-4 7-4s5 1 7 3'}};
const TC={
 serpent:{no:1,reg:'Seychelles',e:'tide',hp:120,r:2,w:'storm',rs:'flame',m:[['Coil Wave',1,40,''],['Lagoon Lash',3,90,'Three bright arches burst from the lagoon at once.']]},
 kraken:{no:2,reg:'Seychelles',e:'abyss',hp:220,r:3,w:'storm',rs:'tide',m:[['Ink Cloud',1,30,'The foe’s next attack misses on a coin flip.'],['Whirlpool Crush',4,150,'']]},
 megalodon:{no:3,reg:'Seychelles',e:'tide',hp:190,r:2,w:'wild',rs:'sand',m:[['Reef Ambush',2,60,''],['Breach Bite',3,130,'Leaps clear of the water before it strikes.']]},
 aepyornis:{no:4,reg:'Seychelles',e:'wild',hp:140,r:1,w:'flame',rs:'tide',m:[['Giant Egg Guard',1,20,'Heal 30 damage from this creature.'],['Stampede Kick',2,70,'']]},
 dragon:{no:5,reg:'Cape Town',e:'flame',hp:210,r:3,w:'tide',rs:'wild',m:[['Tablecloth Smoke',2,50,'Covers the mountain: the foe can’t see this turn.'],['Devil’s Peak Inferno',4,160,'']]},
 adamastor:{no:6,reg:'Cape Town',e:'storm',hp:250,r:3,w:'wild',rs:'tide',m:[['Cape of Storms',2,80,''],['Titan’s Wrath',4,180,'Lightning splits the sky over the point.']]},
 dutchman:{no:7,reg:'Cape Town',e:'spirit',hp:130,r:2,w:'sky',rs:'tide',m:[['Phantom Sail',1,40,'Glides through any wall of fog.'],['Cursed Voyage',3,110,'']]},
 massospondylus:{no:8,reg:'Cape Town',e:'wild',hp:150,r:1,w:'flame',rs:'sand',m:[['Long-Neck Graze',1,30,''],['Tail Sweep',2,80,'Hits every foe on the bench for 10.']]},
 roc:{no:9,reg:'Dubai',e:'sky',hp:200,r:3,w:'storm',rs:'sand',m:[['Sun Shadow',2,60,''],['Elephant Lift',4,140,'Carries the foe away over the Gulf.']]},
 djinn:{no:10,reg:'Dubai',e:'mirage',hp:170,r:2,w:'spirit',rs:'sand',m:[['Three Wishes',1,50,'Draw three cards and keep one.'],['Sandstorm Mirage',3,120,'']]},
 bahamut:{no:11,reg:'Dubai',e:'abyss',hp:240,r:3,w:'storm',rs:'flame',m:[['Deep Current',2,70,''],['World Bearer',4,170,'Carries the whole world on its back.']]},
 stego:{no:12,reg:'Dubai',e:'sand',hp:180,r:2,w:'tide',rs:'flame',m:[['Four-Tusk Charge',2,60,''],['Desert Trumpet',3,100,'Scares away every foe with less than 60 HP.']]}};
F.EL=EL;F.TC=TC;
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
const MAKE={serpent:()=>serpent({x:0,z:0,r:.9},1),kraken:()=>kraken({x:0,z:0,r:.9},1),megalodon:()=>megalodon({x:0,z:0,r:.8},1),aepyornis:()=>aepyornis({x:0,z:0,r:.6},1.4,0),
 dragon:()=>dragon({x:0,z:0},1),adamastor:()=>adamastor({x:0,z:0,r:1},1),dutchman:()=>dutchman({x:0,z:0,r:.7},1.4),massospondylus:()=>massospondylus({x:0,z:0,r:.6},1.3,0),
 roc:()=>roc({x:0,z:0},1),djinn:()=>djinn({x:0,y:0,z:0},.3,1.2),bahamut:()=>bahamut({x:0,z:0,r:1.4},1),stego:()=>stego({x:0,z:0,r:.6},1.3,0)};
const STUB={n:2,S:1,k:1,ex:1,sea:new Uint8Array(4),maxY:0,marks:[],gy:()=>0};
F.figure=(nm,cv,opt={})=>{if(FG){cancelAnimationFrame(FG.raf);FG.sc.traverse(o=>{if(o.geometry)o.geometry.dispose();if(o.material)[].concat(o.material).forEach(m=>{if(m.map)m.map.dispose();if(m.alphaMap)m.alphaMap.dispose();m.dispose()})});FG.r.renderLists.dispose();FG.off();FG=null}if(!nm||!MAKE[nm]||!cv)return;
 /* one renderer per canvas for the page's lifetime: iOS Safari allows only a few WebGL contexts */
 const r=cv._fr||(cv._fr=new T.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true}));r.setPixelRatio(Math.min(2,devicePixelRatio||1));r.outputEncoding=T.sRGBEncoding;r.toneMapping=T.ACESFilmicToneMapping;r.toneMappingExposure=.9;r.shadowMap.enabled=true;
 const sc=new T.Scene(),M=META[nm]||{};sc.add(new T.HemisphereLight(0xc6ccf0,0x2a2040,.5));const key=new T.DirectionalLight(0xffe6c4,1.15);key.position.set(2,3.2,1.6);key.castShadow=true;sc.add(key);const rim=new T.DirectionalLight(0x8fd0ff,.9);rim.position.set(-2.5,1.2,-2);sc.add(rim);
 const saved=info;info=STUB;let c;try{c=MAKE[nm]()}finally{info=saved}sc.add(c.obj);
 const fc=document.createElement('canvas');fc.width=fc.height=128;{const g=fc.getContext('2d'),gr=g.createRadialGradient(64,64,0,64,64,64);gr.addColorStop(0,'#fff');gr.addColorStop(.45,'#fff');gr.addColorStop(1,'#000');g.fillStyle=gr;g.fillRect(0,0,128,128)}const fade=new T.CanvasTexture(fc);
 let gnd=null;if(M.sea){gnd=new T.Mesh(new T.CircleGeometry(2.2,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:0x1e7fb0,transparent:true,opacity:.55,alphaMap:fade,roughness:.15,metalness:.2,depthWrite:false}));gnd.renderOrder=2;sc.add(gnd);const deep=new T.Mesh(new T.CircleGeometry(2.2,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:0x08263f,transparent:true,alphaMap:fade,depthWrite:false}));gnd.add(deep);deep.position.y=-.5}
 else if(!M.fly){gnd=new T.Mesh(new T.CircleGeometry(1.6,64).rotateX(-PI/2),new T.MeshStandardMaterial({color:nm=='stego'||nm=='djinn'?0x9a7a48:0x2f5a2c,roughness:.95,transparent:true,alphaMap:fade}));gnd.receiveShadow=true;sc.add(gnd)}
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
 if(grp=='sey'){const big=seaS[0],s2=seaS[1]||seaS[0],s3=seaS[2]||seaS[1]||seaS[0];
  if(big&&big.r>.3)add(kraken(big,Math.min(1.3,big.r*1.6)),'kraken');
  if(s2&&s2.r>.15)add(serpent(s2,Math.min(1.4,.6+s2.r)),'serpent');
  if(s3&&s3.r>.12)add(megalodon(s3,Math.min(1.3,.6+s3.r)),'megalodon');
  landS.slice(0,3).forEach((s,k)=>{if(s.r>.06)add(aepyornis(s,1.1,k),'aepyornis')})}
 if(grp=='cape'){const tm=mark('Table Mountain','Devil\'s Peak','Simonsberg','Old Lighthouse','Groot Constantia','Huguenot Monument');add(dragon(tm?{x:tm.p[0],z:tm.p[2]}:{x:0,z:0},1.25),'dragon');
  const cp=mark('Cape Point','Cape of Good Hope','Old Lighthouse','Penguin colony','Robben Island');const as=cp?nearest(D.sea,cp.p[0],cp.p[2],.3):seaS[0];if(as)add(adamastor(as,1.1),'adamastor');
  const ds=seaS.find(s=>!as||Math.hypot(s.x-as.x,s.z-as.z)>.6);if(ds&&ds.r>.12)add(dutchman(ds,1.2),'dutchman');
  landS.slice(0,3).forEach((s,k)=>{if(s.r>.07)add(massospondylus(s,1.1,k),'massospondylus')})}
 if(grp=='dxb'){add(roc({x:0,z:0},1.2),'roc');const bk=mark('Burj Khalifa','Burj Al Arab');let cx=0,cz=0;if(bk){cx=bk.p[0];cz=bk.p[2]}else if(landS[0]){cx=landS[0].x;cz=landS[0].z}const top=gy(cx,cz)+.5;
  add(djinn({x:cx,y:gy(cx,cz),z:cz},top,1.2),'djinn');if(seaS[0]&&seaS[0].r>.2)add(bahamut(seaS[0],Math.min(1.4,.5+seaS[0].r*.9)),'bahamut');
  landS.filter(s=>!bk||Math.hypot(s.x-cx,s.z-cz)>.35).slice(0,3).forEach((s,k)=>{if(s.r>.08)add(stego(s,1.15,k),'stego')})}
 try{flora()}catch(e){console.warn('flora',e)}
 }catch(e){console.warn('fantasy',e)}
 F.built=crs.length;F.ms=performance.now()-t0};
F.debug=()=>crs.map(c=>{c.obj.traverse(o=>{if(o.geometry)o.geometry.computeBoundingBox()});const b=new T.Box3().setFromObject(c.obj);return{n:c.name,c:b.getCenter(V()).toArray().map(v=>+v.toFixed(3)),s:b.getSize(V()).toArray().map(v=>+v.toFixed(3))}});
F.show=v=>{on=v;G.visible=ENV.visible=sky.visible=v;if(!v)FL.intensity=0};
F.tick=(t,dt,live,cam)=>{if(!on)return;if(F.hold!=null){t=F.hold;dt=1e-4}sky.position.copy(cam.position);G.visible=live;if(info)envTick(t);if(!live)return;for(let i=0;i<crs.length;i++){const c=crs[i];try{c.tick(t,dt)}catch(e){console.warn(e)}const m=FM[i];if(m&&m.cre==c.name){const a=c.obj.visible!==false?anchorOf(c):null;if(a){m.p[0]=a.x;m.p[1]=a.y+.05;m.p[2]=a.z}else{m.p[0]=m.p[1]=m.p[2]=1e4}}}};
})();

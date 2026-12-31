// one way of drawing for everything that hollow_gen.js grows: bark, leaf cards, small plants, mushrooms, stone, amethyst, violet veins. Each user switches on only the stuffs it holds.
import * as THREE from 'three'; import { uni, FRAG, WIND, NOISE, alphaCov, TUNNEL, SINK } from './world_glsl.js';
export const kitV = `attribute vec4 aux;attribute vec4 cen;attribute vec4 tint;attribute vec4 iA;attribute vec4 iB;attribute vec4 iC;uniform vec3 uCam;varying vec2 vU;varying vec3 vW;varying vec3 vN;varying vec4 vX;varying vec4 vC;varying vec3 vT;` + TUNNEL + SINK + WIND + `
#ifdef TILT
attribute vec4 iD; // leans: the model's up becomes iD.xyz
#endif
void main(){float d=distance(iA.xyz,uCam),k=1.;int m=int(aux.z*7.97+.4);
#ifdef GROW
k=1.-smoothstep(iB.y*.76,iB.y,d);k*=smoothstep(iB.z*.6,iB.z*1.0+.001,d+.0001);
#endif
#ifdef BUSH
k*=sinkK(iA.xyz,iA.w*BUSH,iA.w*BUSHH);
#endif
if(k<.03){gl_Position=vec4(2.,2.,2.,1.);return;}
float c=cos(iB.x),s=sin(iB.x);vec3 p=position*iA.w;
#ifdef WALL
p.y=position.y*iB.w;
#endif
p=vec3(p.x*c+p.z*s,p.y,-p.x*s+p.z*c);vec3 n=vec3(normal.x*c+normal.z*s,normal.y,-normal.x*s+normal.z*c);
#ifdef TILT
{vec3 u=normalize(iD.xyz),ax=vec3(u.z,0.,-u.x);float cs=u.y;float kk=1./(1.+max(cs,-.98));p=p*cs+cross(ax,p)+ax*dot(ax,p)*kk;n=n*cs+cross(ax,n)+ax*dot(ax,n)*kk;}
#endif
p*=mix(.35,1.,k);p.y*=k;vec3 w=p+iA.xyz;
#ifdef WINDY
float bd=aux.x;w.xz+=wind(iA.xz+p.xz*.3)*bd*WINDY*iA.w;if(m==1){float f=aux.w*37.+uTime*2.6;w+=vec3(sin(f),cos(f*.83+w.x),sin(f*1.13+w.z))*.028*uGust;}
#ifdef TREAD
{vec2 q=w.xz-uPip.xz;float pd=length(q),pu=(1.-smoothstep(.15,.62,pd))*step(.004,bd)*step(abs(w.y-uPip.y-.5),1.1);w.xz+=q/max(pd,.05)*pu*.17;w.y-=pu*.10;}
#endif
#endif
#if defined(CUT)&&!defined(SHD)
if(m==1||dot(cen.xyz,cen.xyz)>0.){vec3 o=cen.xyz*2.*iA.w;o=vec3(o.x*c+o.z*s,o.y,-o.x*s+o.z*c);float kk=tunnel(w-o,m==1?1.:.95);if(kk<.03){gl_Position=vec4(2.,2.,2.,1.);return;}w-=o*(1.-kk);}
#endif
vU=uv;vW=w;vN=n;vT=2.*tint.rgb*tint.rgb;vX=vec4(aux.y*1.25,float(m),aux.w,iC.w);
#ifdef GROW
vC=vec4(iC.rgb,0.);
#else
vC=vec4(iC.rgb,iC.w>.5?smoothstep(iB.y-iB.z,iB.y,d):smoothstep(iB.y,iB.y+max(.01,iB.z),d));
#endif
gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
// bumps from a normal picture without stored tangents
export const BUMP = `vec3 bump(vec3 N,vec3 P,vec2 u,vec3 m,float k){vec3 a=dFdx(P),b=dFdy(P);vec2 s=dFdx(u),t=dFdy(u);vec3 T=a*t.y-b*s.y,B=b*s.x-a*t.x;float l=max(dot(T,T),dot(B,B));if(l<1e-12)return N;float e=inversesqrt(l);vec2 q=(m.xy*2.-1.)*k;float sg=dot(cross(a,b),N)<0.?-1.:1.;return normalize(N+(T*q.x+B*q.y)*e*sg);}
`;
export const ROCKF = `uniform sampler2D tRK;uniform sampler2D tRN;
// stone laid on from three sides, the two that count
vec3 rockAt(vec3 q,vec3 N,float s,out vec3 nb){vec3 a=abs(N);a=pow(a,vec3(5.));a/=a.x+a.y+a.z;vec3 c=vec3(0.);nb=vec3(0.);
if(a.x>.08){vec2 u=q.zy*s;c+=texture2D(tRK,u).rgb*a.x;vec2 m=texture2D(tRN,u).xy*2.-1.;nb+=vec3(0.,m.y,m.x)*a.x;}
if(a.y>.08){vec2 u=q.xz*s;c+=texture2D(tRK,u).rgb*a.y;vec2 m=texture2D(tRN,u).xy*2.-1.;nb+=vec3(m.x,0.,m.y)*a.y;}
if(a.z>.08){vec2 u=q.xy*s;c+=texture2D(tRK,u).rgb*a.z;vec2 m=texture2D(tRN,u).xy*2.-1.;nb+=vec3(m.x,m.y,0.)*a.z;}
return c/max(step(.08,a.x)*a.x+step(.08,a.y)*a.y+step(.08,a.z)*a.z,.01);}
`;
export const GEMF = `vec3 gem(vec3 W,vec3 N,vec2 f,vec3 al,float sh){vec3 V=normalize(cameraPosition-W),R=reflect(-V,N);float tip=pow(1.-abs(dot(V,N)),3.);vec2 G=W.xz+W.y*vec2(.41,.58);
vec3 sky=texture2D(tRK,G*.10+R.xy*.33).rgb;float w1=texture2D(tRK,G*vec2(.45,.33)).r,w2=texture2D(tRK,G*vec2(.22,.19)+R.xz*.19).g,inn=texture2D(tRK,G*vec2(.9,.18)-R.yx*.13).r;
float zone=sin(W.y*9.5+W.z*3.4+w2*3.+w1*1.27)*.5+.5,crack=smoothstep(.90,1.,zone)*(.12+w2);vec3 tr=vec3(.72,.31,.96)*(.33*w1+.52*inn+.91*sky.r+.27*crack);vec3 deep=mix(vec3(.079,.026,.16),vec3(.51,.196,.54),smoothstep(.18,.54,w2+sky.g));
float S=sin(dot(W,vec3(39.,47.,-18.))*.07+sin(dot(R,vec3(17.,12.,19.)))),bands=1.-smoothstep(0.,.22,abs(S-.73)),edge=smoothstep(.93,.995,abs(f.x-.5)*2.)*.35;
vec3 e=deep*.24+tr*.48*(.31+.74*max(0.,R.y)+.36*bands)+vec3(.91,.63,1.)*(tip*.21+.49*pow(.5+.5*R.y,14.))+.58*crack+vec3(.95,.86,1.)*edge*.5;
e+=pow(max(dot(uSun,R),0.),52.)*vec3(.93,.78,.71)*1.4*(.3+sh);return e*(.55+.45*sh)*dot(uAmb+uSunC*.12,vec3(.9))+al*vec3(.65,.51,.69)*(.43+1.72*w1)*.0;}
`;
export const kitF = sh => (sh ? NOISE : FRAG + alphaCov + TUNNEL + BUMP + ROCKF + GEMF) + `uniform sampler2D tLA;uniform sampler2D tLC;uniform sampler2D tBK;uniform sampler2D tBN;varying vec2 vU;varying vec3 vW;varying vec3 vN;varying vec4 vX;varying vec4 vC;varying vec3 vT;
void main(){` + (sh ? `if(vX.y>.5&&vX.y<1.5&&texture2D(tLA,vU).g<.5)discard;gl_FragColor=vec4(1.);}` : `
float q=ign(gl_FragCoord.xy),fk=1.;int m=int(vX.y+.5);
#ifndef GROW
fk=vX.w>.5?vC.a:1.-vC.a;
#ifdef A2C
if(fk<.05)discard;fk=clamp(fk+(q-.5)*.24*step(fk,.99),0.,1.);
#else
if(q>=fk)discard;fk=1.;
#endif
#endif
vec3 N=normalize(vN),o=vec3(0.),V=normalize(cameraPosition-vW);if(!(dot(N,N)>.01))N=vec3(0.,1.,0.);float a=1.,D=distance(vW,cameraPosition);vec3 tc=vT*vC.rgb*2.;
#ifdef CUT
if(m!=1){float mk=smoothstep(.30,.62,tunnel(vW,.6));
#ifdef A2C
if(mk<.06)discard;a=clamp(mk+(q-.5)*.24*step(mk,.99),0.,1.);
#else
if(q*.98+.01>mk)discard;
#endif
}
#endif
#ifdef HAS_CARD
if(m==1){a=acov(texture2D(tLA,vU).g*1.12);
#ifndef A2C
if(a<.5)discard;
#endif
if(a<.06)discard;vec3 c=texture2D(tLC,vU).rgb;if(dot(N,V)<-.15)N=normalize(N-V*(dot(N,V)+.15)*1.6);float sh=sunAt(vW+N*.22,N,.5);o=lit(c*tc*mix(.75,1.,vX.x),N,vW,sh*mix(.5,1.,smoothstep(.45,.95,vX.x)),mix(.55,1.15,vX.x*vX.x),.42);}
#endif
#ifdef HAS_WOOD
if(m==0){vec3 c=texture2D(tBK,vU).rgb;if(D<22.)N=bump(N,vW,vU,texture2D(tBN,vU).rgb,1.5*(1.-smoothstep(12.,22.,D)));float sh=sunAt(vW,N,1.5);o=lit(c*tc*vX.x,N,vW,sh,vX.x*.92,0.);}
#endif
#ifdef HAS_PLANT
if(m==2){if(dot(N,V)<0.)N=normalize(N-1.4*V*dot(N,V));float sh=sunAt(vW+N*.03,N,3.);vec3 c=tc;if(D<9.){float r=abs(vU.x-.5);c*=1.+(.20*(1.-smoothstep(.02,.07,r))-.07*cos((vU.y*9.-r*5.)*6.283)*smoothstep(.04,.2,r))*(1.-smoothstep(5.,9.,D));}o=lit(c,N,vW,sh*mix(.6,1.,vX.x),mix(.62,1.05,vX.x),.55);{vec3 H=normalize(V+uSun);o+=uSunC*sh*.05*pow(max(dot(N,H),0.),24.);}}
#endif
#ifdef HAS_FLESH
if(m==3){if(!gl_FrontFacing)N=-N;vec3 c=tc;float nr=1.-smoothstep(4.,16.,D);if(nr>0.){float g1=vns(vW.xz*21.+vW.y*17.),g2=vns(vW.xz*5.3+vW.y*7.);c*=1.+nr*(.34*(g1-.5)+.26*(g2-.5));if(vX.z>.5){float rr=length(vU),ph=atan(vU.x,vU.y);c*=1.-nr*.26*smoothstep(.6,.98,rr)*pow(.5+.5*cos(ph*90.+2.*g2),3.);}else c*=1.+nr*.10*sin(vU.x*260.+3.*g2);}
float sh=sunAt(vW+N*.03,N,3.);o=lit(c,N,vW,sh*mix(.6,1.,vX.x),vX.x,.30);vec3 H=normalize(V+uSun);float gl=vX.z>.5?1.:.35;o+=gl*(uSunC*sh*(.16*pow(max(dot(N,H),0.),36.)+.05*pow(max(dot(N,H),0.),8.))+uAmb*.16*pow(1.001-clamp(dot(N,V),0.,1.),3.));o+=c*vec3(.12,.055,.03)*(1.-vX.x);}
#endif
#ifdef HAS_ROCK
if(m==4){vec3 nb,c=rockAt(vW,N,ROCKS,nb);float n0=.5*(vns(vW.xy*1.7)+vns(vW.zy*1.7+7.)),n1=.5*(vns(vW.xy*.6+3.)+vns(vW.zy*.6+11.));float mo=smoothstep(.40,.78,N.y*.8+(n0-.5)*.8+(n1-.5)*.35);N=normalize(N+nb*1.25);float l=dot(c,vec3(.33));
c=mix(vec3(l),c,.75)*tc*2.3*mix(vec3(.86,.90,1.04),vec3(1.12,1.,.84),n1);c=mix(c,vec3(.33,.40,.10)*(.30+l*3.4)*mix(.75,1.2,n0),mo*.88);float sh=sunAt(vW,N,3.);o=lit(c,N,vW,sh,vX.x*mix(.72,1.,N.y*.5+.5),0.);o+=c*vX.x*uFogC*.10;
#ifdef WETLINE
#endif
}
#endif
#ifdef HAS_GEM
if(m==5){vec3 G=normalize(cross(dFdx(vW),dFdy(vW)));if(dot(G,V)<0.)G=-G;float sh=sunAt(vW+G*.05,G,3.);o=lit(tc*vec3(.42,.33,.46),G,vW,sh,1.,.2)+gem(vW,G,vU,tc,sh);}
#endif
#ifdef HAS_GLOW
if(m==6)o=tc*vec3(.75,.34,.95)*(1.15+.35*sin(uTime*1.6+vW.y*2.));
#endif
gl_FragColor=outc(haze(blotC(o,vW.xz),vW),a*fk);}`);
export function kitMaterial(T, has, def = {}, sh = false) { const m = new THREE.ShaderMaterial({ uniforms: uni({ tLA: { value: T.leafA }, tLC: { value: T.leafC }, tBK: { value: T.wood }, tBN: { value: T.woodN }, tRK: { value: T.rock }, tRN: { value: T.rockN } }), vertexShader: kitV, fragmentShader: kitF(sh), side: THREE.DoubleSide }); m.defines = { ROCKS: '.42', BUSHH: '1.' }; for (const k of has.split(' ')) if (k) m.defines['HAS_' + k] = 1; Object.assign(m.defines, def); if (sh) m.defines.SHD = 1; else { m.alphaToCoverage = T.msaa; if (T.msaa) m.defines.A2C = 1; } return m; }
// instanced holder with moving contents. tilt: also carries the way up
export function inst(geo, mat, cap, cast, depthMat, tilt) { const S = tilt ? 16 : 12, g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]); const buf = new Float32Array(cap * S), ib = new THREE.InstancedInterleavedBuffer(buf, S, 1); ib.setUsage(THREE.DynamicDrawUsage); ['iA', 'iB', 'iC', 'iD'].slice(0, S / 4).forEach((k, i) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(ib, 4, i * 4))); g.instanceCount = 0; const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.castShadow = !!cast; m.matrixAutoUpdate = false; if (depthMat) m.customDepthMaterial = depthMat; m.visible = false; return { m, g, buf, n: 0, cap, S, tris: geo.index.count / 3, put(x, y, z, s, rot, d0, w, seed, r, gg, b, mode, ux = 0, uy = 1, uz = 0) { if (this.n >= cap) return; const i = this.n++ * S, a = buf; a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = s; a[i + 4] = rot; a[i + 5] = d0; a[i + 6] = w; a[i + 7] = seed; a[i + 8] = r; a[i + 9] = gg; a[i + 10] = b; a[i + 11] = mode; if (tilt) { a[i + 12] = ux; a[i + 13] = uy; a[i + 14] = uz; a[i + 15] = 0; } }, begin() { this.n = 0; }, end() { g.instanceCount = this.n; m.visible = this.n > 0; if (this.n) { ib.clearUpdateRanges(); ib.addUpdateRange(0, this.n * S); ib.needsUpdate = true; } } }; }

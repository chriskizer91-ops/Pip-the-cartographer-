// shared light, haze, shade and wind for everything the wood draws. One place, so all of it agrees.
import * as THREE from 'three'; import { TJ } from './layout.js';
export const U = {
  uTime: { value: 0 }, uDirect: { value: 0 }, uExp: { value: 1 }, uSun: { value: new THREE.Vector3(.5, .5, .5).normalize() }, uSunC: { value: new THREE.Vector3(1, 1, 1) }, uAmb: { value: new THREE.Vector3(.4, .5, .6) }, uKick: { value: new THREE.Vector3(.057, .058, .1) }, uGnd: { value: new THREE.Vector3(.2, .25, .1) },
  uFogC: { value: new THREE.Vector3(.7, .8, .9) }, uFogS: { value: new THREE.Vector3(1, .9, .7) }, uFogP: { value: new THREE.Vector4(.0019, .03, 14, .93) }, uFogY: { value: 20 }, uMist: { value: 0 }, uClear: { value: 0 },
  uShM: { value: new THREE.Matrix4() }, tSh: { value: null }, uShT: { value: 1 / 2048 }, uShOn: { value: 0 }, tB: { value: null }, tS: { value: null }, tT: { value: null }, tH: { value: null }, uPip: { value: new THREE.Vector3(0, -99, 0) }, uFoe: { value: [0, 1, 2, 3].map(() => new THREE.Vector4()) }, /* foes tread the grass down: x z y r */ uTun: { value: 1 }, uTrl: { value: new THREE.Vector3(0, -99, 0) }, /* where he was a moment ago */ uCam: { value: new THREE.Vector3() }, uGust: { value: 1 },
  uB0: { value: new THREE.Vector4() }, uB1: { value: new THREE.Vector4() }, uB2: { value: new THREE.Vector4() }, uB3: { value: new THREE.Vector4() }, uB4: { value: new THREE.Vector4() }, uB5: { value: new THREE.Vector4() }, uBN: { value: 0 }, uZen: { value: new THREE.Vector3() }, uHor: { value: new THREE.Vector3() }
};
export const uni = (o = {}) => Object.assign({}, U, o);
export const NOISE = `
float ign(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
float h21(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
float vns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1.,0.)),f.x),mix(h21(i+vec2(0.,1.)),h21(i+vec2(1.,1.)),f.x),f.y);}
`;
export const BLOT = `
uniform vec4 uB0;uniform vec4 uB1;uniform vec4 uB2;uniform vec4 uB3;uniform vec4 uB4;uniform vec4 uB5;uniform float uBN;
float bl1(vec4 b,vec2 p,float n){return b.w*(1.-smoothstep(b.z*.72,b.z,distance(p,b.xy)+n*b.z*.22));}
float blotAt(vec2 p){float n=vns(p*.55)-.5+.5*(vns(p*1.9)-.5);return max(max(max(bl1(uB0,p,n),bl1(uB1,p,n)),max(bl1(uB2,p,n),bl1(uB3,p,n))),max(bl1(uB4,p,n),bl1(uB5,p,n)));}
vec3 blotC(vec3 c,vec2 p){if(uBN<.5)return c;float b=blotAt(p);if(b<.004)return c;float l=dot(c,vec3(.3,.56,.14));vec3 q=vec3(.93,.83,.64)*(.16+pow(l,.75)*1.05);float v=abs(vns(p*1.3+7.)-.5),v2=abs(vns(p*3.7)-.5);q*=1.-.72*(1.-smoothstep(.0,.035,v))*smoothstep(0.,.5,b)-.4*(1.-smoothstep(0.,.03,v2));return mix(c,q,b);}
`;
export const HAZE = `
uniform vec3 uFogC;uniform vec3 uFogS;uniform vec4 uFogP;uniform float uFogY;uniform float uMist;
float hazeAt(vec3 W,out vec3 fc){vec3 vd=W-cameraPosition;float dist=length(vd);vd/=max(dist,1e-3);float b=uFogP.y,y0=clamp(cameraPosition.y-uFogY,-20.,200.),dy=vd.y*dist;
float ig=abs(dy)>.02?(exp(-b*y0)-exp(-b*(y0+dy)))/(b*dy):exp(-b*y0);float q=max(dist-uFogP.z,0.)*uFogP.x;q=q<1.?q*q:2.*q-1.;float fo=min(1.-exp(-q*clamp(ig,0.,1.6)),uFogP.w);
float s=max(dot(vd,uSun),0.);float s4=s*s*s*s;fc=uFogC+uFogS*(.075+.10*s4+.30*s4*s4*s4); // the Hollow's mist: its lilac grey, warmed by the light that stands in it
float mi=uMist*(1.-exp(-max(dist-2.5,0.)*.034))*exp(-max(W.y-uFogY-9.,0.)*.07);return 1.-(1.-fo)*(1.-min(mi,.5));}
vec3 haze(vec3 c,vec3 W){vec3 fc;float f=hazeAt(W,fc);return mix(c,fc,f);}
`;
export const TONE = `
uniform float uDirect;uniform float uExp;
vec3 aces(vec3 c){c=max(c,0.)*uExp;return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
vec3 l2s(vec3 c){return mix(c*12.92,1.055*pow(max(c,1e-5),vec3(1./2.4))-.055,step(.0031308,c));}
vec4 outc(vec3 c,float a){c=min(max(c,vec3(0.)),vec3(30.));if(!(c.r+c.g+c.b<100.))c=vec3(.2,.25,.2);c*=1.+(ign(gl_FragCoord.xy+17.)-.5)*.018;return uDirect>.5?vec4(l2s(aces(c)),a):vec4(c,a);}
`;
export const LIGHT = `
uniform vec3 uSun;uniform vec3 uSunC;uniform vec3 uKick;uniform vec3 uAmb;uniform vec3 uGnd;uniform mat4 uShM;uniform highp sampler2DShadow tSh;uniform float uShT;uniform float uShOn;uniform sampler2D tB;
const float SIZE=${1609.344};
vec2 mapUV(vec2 p){return p/SIZE+.5;}
// crowns far away shade the ground through the canopy picture, for any hour of the day
float farShade(vec3 W,float hy){vec2 o=uSun.xz/max(uSun.y,.22)*hy;float c=texture2D(tB,mapUV(W.xz+o)).r;return 1.-.86*smoothstep(.22,.8,c);}
float nearShade(vec3 W,vec3 N,float fr,out float e){if(uShOn<.5){e=0.;return 1.;}vec4 s=uShM*vec4(W+N*.05,1.);vec3 q=s.xyz/s.w;vec2 m=min(q.xy,1.-q.xy);e=smoothstep(0.,.1,min(m.x,m.y))*step(q.z,1.);if(e<=0.)return 1.;
q.z-=.0009;float a=ign(gl_FragCoord.xy)*6.283;vec2 r=vec2(cos(a),sin(a))*uShT*fr;vec2 t=vec2(-r.y,r.x);
return (texture(tSh,vec3(q.xy+r*.45,q.z))+texture(tSh,vec3(q.xy-r*.8,q.z))+texture(tSh,vec3(q.xy+t,q.z))+texture(tSh,vec3(q.xy-t*.65,q.z)))*.25;}
float sunAt(vec3 W,vec3 N,float hy){float e;float s=nearShade(W,N,1.5,e);s=s*.93+.07;if(e>=1.)return s;return mix(farShade(W,hy),s,e);}
vec3 lit(vec3 alb,vec3 N,vec3 W,float sh,float ao,float tr){if(!(dot(N,N)>.01))N=vec3(0.,1.,0.);alb=max(alb,vec3(0.));vec3 V=cameraPosition-W;V/=max(length(V),.001);float nl=dot(N,uSun);
vec3 sun=uSunC*sh*(max(nl,0.)*(1.-tr*.35)+tr*(.22+.1*max(-nl,0.)));vec3 amb=mix(uGnd,uAmb,N.y*.5+.5)*ao;
sun+=uKick*max(dot(N,vec3(-.408,.408,.816)),0.)*ao;vec3 c=alb*(sun+amb);if(tr>0.){float g=max(dot(-V,uSun),0.);c+=pow(alb+vec3(1e-4),vec3(.84))*uSunC*sh*tr*(g*g*g*.62);c+=alb*uSunC*tr*ao*(.05+.12*g*g)*(1.-.5*sh);}return c;}
`;
export const WIND = `
uniform float uTime;uniform float uGust;
vec2 wind(vec2 p){float g=sin(dot(p,vec2(.17,.11))-uTime*1.15)*.6+sin(dot(p,vec2(-.31,.43))+uTime*1.7)*.3;return vec2(.85,.45)*(g*.6+.32)*uGust+vec2(sin(p.x*1.7+uTime*2.6),cos(p.y*1.9+uTime*2.2))*.09*uGust;}
`;
// ground height inside a vertex shader: four exact reads of the height picture and our own blend (no float filtering needed)
export const HGT = `
uniform highp sampler2D tH;
vec3 hg(ivec2 i){return texelFetch(tH,clamp(i,ivec2(0),ivec2(1024)),0).rgb;}
vec3 land3(vec2 p){vec2 u=(p+${1609.344 / 2})/${1609.344 / 1024};vec2 f=floor(u);ivec2 i=ivec2(f);u-=f;return mix(mix(hg(i),hg(i+ivec2(1,0)),u.x),mix(hg(i+ivec2(0,1)),hg(i+ivec2(1,1)),u.x),u.y);}
float ground(vec2 p){vec3 v=land3(p);return v.x-v.z*${TJ.toFixed(4)}*(fract(v.y)-.5);}
// also how near the edge of a shelf is, in shelves (0 at the edge, .5 in the middle), times how sharp the edge is
float groundE(vec2 p,out float e){vec3 v=land3(p);float f=fract(v.y);e=mix(1.,min(f,1.-f)*2.,smoothstep(.05,.25,v.z));return v.x-v.z*${TJ.toFixed(4)}*(f-.5);}
`;
export const FRAG = NOISE + BLOT + `uniform float uTime;` + LIGHT + HAZE + TONE;
export const TUNNEL = `
uniform vec3 uPip;uniform float uTun;
// 1 = keep, 0 = in the way. w: how wide the opening is (leaves 1, wood .55)
float tunnel(vec3 W,float w){vec3 rl=W-cameraPosition;float nd=length(rl);float k=smoothstep(.75,1.55,nd);vec3 cp=uPip+vec3(0.,.85,0.)-cameraPosition;float L=length(cp);if(uTun<.5||L>13.||L<1.)return k;vec3 ax=cp/L;float t=dot(rl,ax);if(t<=0.||t>L+7.)return k;vec3 o=rl-ax*t;float dn=smoothstep(0.,.55,-o.y);o.y*=1.+.6*dn;float R=(t<L-.25?1.95:1.95*(1.-(t-L+.25)/7.25))*w;float cut=smoothstep(R*.74,R,length(o)*(1.+.5*dn));cut=max(cut,dn*smoothstep(L-.1,L+.45,t));if(w<.9)cut=max(cut,smoothstep(L-.9,L-.3,t));return k*cut;}
`;
// a whole bush that stands in the way sinks into the ground: 1 = full size, 0 = gone. c: its foot, R: how wide, h: how tall
export const SINK = `
float sinkK(vec3 c,float R,float h){vec2 ab=uPip.xz-uCam.xz,q=c.xz-uCam.xz;float t=clamp(dot(q,ab)/max(dot(ab,ab),.01),0.,1.),e=length(q-ab*t)-R,top=c.y+h;float k=mix(1.,smoothstep(-.30,.50,e),smoothstep(-.35,.25,top-mix(uCam.y,uPip.y+.15,t)));return k*smoothstep(.7,1.7,length(vec2(max(length(q)-R,0.),max(uCam.y-top,0.))));}
`;
export const alphaCov = 'float acov(float a){return clamp((a-.5)/max(fwidth(a),.0001)+.5,0.,1.);}\n';

// ---- the same haze, blot and far shade for ordinary three.js materials (characters, landmarks)
export function patchMaterial(m) {
  if (!m || m.userData.hw || m.isShaderMaterial) return m; m.userData.hw = 1; const old = m.onBeforeCompile, okey = m.customProgramCacheKey?.bind(m); m.fog = false;
  m.onBeforeCompile = (sh, r) => {
    old?.call(m, sh, r); if (m.userData.tunnel) { sh.uniforms.uPip = U.uPip; sh.uniforms.uTun = U.uTun; } for (const k of ['uSun', 'uFogC', 'uFogS', 'uFogP', 'uFogY', 'uMist', 'tB', 'uB0', 'uB1', 'uB2', 'uB3', 'uB4', 'uB5', 'uBN', 'uAmb', 'uSunC', 'uGnd', 'uZen', 'uHor']) sh.uniforms[k] = U[k];
    sh.vertexShader = 'varying vec3 vHW;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n{vec4 hw=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nhw=instanceMatrix*hw;\n#endif\nvHW=(modelMatrix*hw).xyz;}');
    sh.fragmentShader = 'varying vec3 vHW;uniform vec3 uSun;uniform vec3 uSunC;uniform vec3 uAmb;uniform vec3 uGnd;uniform vec3 uZen;uniform vec3 uHor;uniform sampler2D tB;\n' + NOISE + BLOT + HAZE + (m.userData.tunnel ? TUNNEL : '') + (m.userData.tunnel ? sh.fragmentShader.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif(ign(gl_FragCoord.xy)*.98+.01>tunnel(vHW,' + m.userData.tunnel.toFixed(2) + '))discard;') : sh.fragmentShader)
      .replace('#include <opaque_fragment>', `{float s=max(dot(-normalize(cameraPosition-vHW),uSun),0.);
#ifdef STANDARD
vec3 vN=inverseTransformDirection(normal,viewMatrix);float rim=1.-clamp(dot(normalize(cameraPosition-vHW),vN),0.,1.);rim=rim*rim*rim;outgoingLight+=diffuseColor.rgb*(uSunC*.35*s+uAmb*.35)*rim;
{vec3 V=normalize(cameraPosition-vHW),R=reflect(-V,vN);vec3 e=mix(uGnd*.6,mix(uHor,uZen,smoothstep(0.,.6,R.y)),smoothstep(-.25,.2,R.y));float g=1.-roughnessFactor;e=mix((uAmb+uGnd)*.5,e,g);vec3 f0=mix(vec3(.04),diffuseColor.rgb,metalnessFactor);outgoingLight+=e*(f0+(max(vec3(g),f0)-f0)*pow(1.001-clamp(dot(V,vN),0.,1.),5.))*mix(.35,1.,g);}
#endif
outgoingLight=haze(blotC(outgoingLight,vHW.xz),vHW);}
#include <opaque_fragment>`).replace('directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap', 'directLight.color *= ( directLight.visible && receiveShadow ) ? getShadow( directionalShadowMap');
  };
  m.customProgramCacheKey = () => 'hw' + (m.userData.tunnel || '') + (okey ? okey() : ''); m.needsUpdate = true; return m;
}
export const mulberry = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };

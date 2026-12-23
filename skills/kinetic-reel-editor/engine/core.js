'use strict';
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,p)=>a+(b-a)*p,prog=(t,a,d)=>clamp((t-a)/d);
const E={out:p=>1-(1-p)**3,expo:p=>p>=1?1:1-2**(-10*p),in:p=>p**3,io:p=>p<.5?4*p**3:1-(-2*p+2)**3/2,
  back:(p,s=1.7)=>1+(s+1)*(p-1)**3+s*(p-1)**2,
  // object pop, measured from the reference: overshoots to ~1.12, dips to ~.97, settles
  pop:p=>p>=1?1:1-Math.exp(-6.2*p)*Math.cos(p*9.2)};
const rnd=s=>{let a=s*1597334677>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}};
let W,H,U,PLAN,FPS;const SFX=[],WARN=[],UPD=[],PEND=[];
const sfx=(t,name,gain=1)=>{if(name&&name!=='none')SFX.push({t:+t.toFixed(3),name,gain})};
const el=(parent,cls='',css={},html='',tag='div')=>{const e=document.createElement(tag);if(cls)e.className=cls;st(e,css);if(html)e.innerHTML=html;parent.append(e);return e};
const PXK=new Set(['opacity','zIndex','fontWeight','flex','scale','lineHeight']);
function st(e,css){for(const k in css){const v=css[k];e.style[k]=typeof v==='number'&&!PXK.has(k)?v+'px':v}}
const u=x=>x*U;
const img=(parent,src,css={},cls='')=>{const i=el(parent,cls,css,'','img');i.src=src;PEND.push(i.decode().catch(()=>WARN.push('image failed to load: '+src)));return i};
// asset lookup: "prop:hourglass" -> bundled, anything else was resolved to a file URL by render.py
const A=src=>(PLAN._assets&&PLAN._assets[src])||src;
// colours arrive ready-made from scripts/palette.py as PLAN._theme

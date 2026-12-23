'use strict';
/* Captions. One caption = lead (small) + hero (big, gradient) + tail (small).
   Every word has its own time, so the text lands on the voice. */
const SEG=typeof Intl!=='undefined'&&Intl.Segmenter?new Intl.Segmenter(undefined,{granularity:'grapheme'}):null;
function graphemes(s){const a=SEG?[...SEG.segment(s)].map(x=>x.segment):[...s],o=[];
  for(const g of a){const p=o[o.length-1];if(p&&/[\u09cd\u094d\u0a4d\u0acd\u0b4d\u0bcd\u0c4d\u0ccd\u0d4d]\u200d?$/.test(p))o[o.length-1]+=g;else o.push(g)}return o}
const joined=s=>/[\u0600-\u06ff\u0750-\u077f\ufb50-\ufeff]/.test(s); // Arabic-script letters must stay connected
function normWords(part,def,gap){ // -> [[word,time],...]
  if(part.words)return part.words.map((w,i)=>Array.isArray(w)?w:[w,(part.at??def)+i*gap]);
  return String(part.text).split(/\s+/).filter(Boolean).map((w,i)=>[w,(part.at??def)+i*gap])}
const P_=x=>typeof x==='string'?{text:x}:x;

// head box of the speaker in this shot, measured from the cut-out, at the tightest zoom used
function headOf(sc){const h=sc._head;if(!h)return null;const z=sc.zoom||[1,1.1],k=Math.max(...z),fy=sc.focus?.[1]??.38,fx=sc.focus?.[0]??.5;return{top:fy+(h.top-fy)*k,cx:fx+(h.cx-fx)*k,w:h.w*k}}
// number that counts up in its own script and keeps its final width, so nothing jumps
function counter(txt,ink,word){const base=[0x30,0x966,0x9e6].find(b=>[...txt].some(ch=>ch.charCodeAt(0)>=b&&ch.charCodeAt(0)<b+10)),dg=ch=>{const k=ch.charCodeAt(0)-base;return k>=0&&k<10},raw=[...txt],pre=raw.findIndex(dg),lst=raw.length-1-[...raw].reverse().findIndex(dg),core=raw.slice(pre,lst+1),num=parseFloat(core.map(ch=>dg(ch)?String(ch.charCodeAt(0)-base):ch==='.'?'.':'').join('')),dec=(core.join('').split('.')[1]||'').length,sep=core.includes(',')?',':'';
  const fmt=v=>{let x=v.toFixed(dec);if(sep)x=x.replace(/\B(?=(\d{3})+(?!\d))/g,',');return raw.slice(0,pre).join('')+[...x].map(ch=>/\d/.test(ch)?String.fromCharCode(base+ +ch):ch).join('')+raw.slice(lst+1).join('')};
  UPD.push({layout(){word.style.width=word.offsetWidth+'px';word.style.textAlign='center'}});return p=>{const x=p>=1?txt:fmt(num*p);if(ink._x!==x){ink._x=x;ink.textContent=x}}}
function caption(sc,c,dark,layer){
  const t0=c.at??sc.start,out=c.out??sc.end+1; const box=el(layer,'cap '+(c.tone==='alert'?'alert '+(PLAN._theme.alertPill==='#c4092e'?'':'inkalert '):'')+(dark?'dark':'light'));
  const S={xl:430,l:152,m:120,s:92}[c.size||'l']||+c.size||152,small=c.small??(c.size==='xl'?96:c.size==='s'?66:85);
  const inner=el(box,'',{display:'flex',flexDirection:'column'}),rows=[];let rtl=false;
  const row=(kind,part,def)=>{part=P_(part);const isH=kind==='hero',fs=isH?S:small,line=el(inner,kind,{fontSize:u(fs)});if(joined(part.text||part.words?.flat().join(' ')||'')){line.dir='rtl';rtl=true}
    const ws=normWords(part,def,isH?.13:.10),anim=part.anim||(isH?(c.anim||'rise'):kind==='lead'?'drift':ws.length>2?'rise':'drift');
    if(kind==='lead')st(line,{marginBottom:u((c.gap??0)-Math.min(S,170)*.07),position:'relative',zIndex:2});
    if(kind==='tail')st(line,{marginTop:u(-Math.min(S,170)*.06),alignSelf:part.align==='left'?'flex-start':part.align==='center'?'center':'flex-end'});
    if(kind==='lead'&&part.align)st(line,{alignSelf:{left:'flex-start',center:'center',right:'flex-end'}[part.align]});
    if(isH)st(line,{alignSelf:{center:'center',right:'flex-end'}[part.align||c.align]||'flex-start'});
    ws.forEach(([w,at],i)=>{const word=el(line,'w',i?{marginInlineStart:isH?'.27em':'.25em'}:{});
      if(isH&&anim==='letters'&&!joined(w)){graphemes(w).forEach((g,k)=>{const s=el(word,'g');el(s,'ink',{},g,'span');rows.push({e:s,at:at+k*(part.step??.095),anim:'letter',isH})});sfx(at,part.sfx||'tap',.95)}
      else{const ik=isH?el(word,'ink',{},w,'span'):(word.textContent=w,word);if(isH&&anim==='count'&&/[0-9\u0966-\u096f\u09e6-\u09ef]/.test(w)){word._dur=part.dur??.8;word._count=counter(w,ik,word)}rows.push({e:word,at,anim:isH&&anim==='letters'?'rise':anim,isH,first:ws[0][1]});if(isH){if(anim==='slam'){sfx(at+.1,part.sfx||c.sfx||'impact',i?.6:.8);(sc._shake??=[]).push(at+.13)}else if(anim==='count'){for(let k=0;k<6;k++)sfx(at+k*.11,'tick',.35);sfx(at+(part.dur??.8)*.92,part.sfx||c.sfx||'tap',1.1)}else sfx(at+.03,part.sfx||c.sfx||'tap',i?.85:1)}}});
    return line};
  let lead,hero,tail,at=t0;
  if(c.lead){lead=row('lead',c.lead,at);at+=.18}
  if(c.hero){hero=row('hero',c.hero,at);at=Math.max(...rows.map(r=>r.at))+.22}
  if(c.tail)tail=row('tail',c.tail,at);
  if(rtl)inner.dir='rtl'; // right-to-left scripts mirror the whole stack
  const last=Math.max(...rows.map(r=>r.at)); if(last>out)WARN.push(`caption at ${t0}s: a word appears (${last.toFixed(2)}s) after the caption leaves (${out}s)`);
  UPD.push({layout(){ // fit to frame, then place
    const max=W*(c.maxWidth??.86);let w;
    // short headlines grow, long ones shrink: the hero always fills the frame with confidence
    if(hero&&(c.size||'l')==='l'){const hw=hero.offsetWidth,k=clamp(Math.min(U*1080*.77,W*.8)/hw,1,1.32);if(k>1.02)st(hero,{fontSize:u(S*k)})}
    w=inner.offsetWidth;if(w>max){const k=max/w;for(const l of[lead,hero,tail])if(l)st(l,{fontSize:parseFloat(l.style.fontSize)*(l===hero?k:Math.max(k,.82))});w=inner.offsetWidth;if(w>max)st(inner,{zoom:max/w})}
    const bw=box.offsetWidth,bh=box.offsetHeight,x=c.x??'center',m=W*.07;
    const L=x==='left'?m:x==='right'?W-m-bw:x==='center'?(W-bw)/2:x*W-bw/2,hd=headOf(sc);
    if(c.y==='head'){ // sit just above the speaker: tucked a little behind them with depth, clear of them without
      c._auto=1;const hh=hero?hero.offsetHeight:bh; c.y=hd?clamp((hd.top*H+(c.depth&&!c.tail?hh*(c.size==='xl'?.5:.22):-u(26))-bh/2)/H,(bh/2+u(92))/H,.5):.16}
    st(box,{left:L,top:(c.y??.18)*H-bh/2});
    if(hd&&(c.y??.18)<.5){const b=(c.y??.18)*H+bh/2-(tail?tail.offsetHeight:0),over=(b-hd.top*H)/(hero?hero.offsetHeight:bh),lim=c.depth?(c.size==='xl'?.85:.42):.05,near=Math.abs((L+bw/2)/W-hd.cx)<bw/W/2+hd.w/2;
      if(near&&over>lim)WARN.push(c._auto?`caption at ${t0}s: this shot has no room above the head (top at y=${hd.top.toFixed(2)}). Put the caption below at y 0.74`:c.depth?`caption at ${t0}s: the head hides too much of the big word (head top is at y=${hd.top.toFixed(2)}). Use y:"head", or put it below at y 0.74`:`caption at ${t0}s covers the speaker's head (head top is at y=${hd.top.toFixed(2)}). Use y:"head", or depth:true, or y 0.74`)}
    c._box=[L/W,(c.y??.18)-bh/H/2,bw/W,bh/H]; if(L<W*.02||L+bw>W*.98)WARN.push(`caption at ${t0}s runs off the frame: use fewer words or size "m"`);
    if(c.y!=null&&!c._auto&&(c.y-bh/H/2<.03||c.y+bh/H/2>.96))WARN.push(`caption at ${t0}s is too close to the top/bottom edge`)}});
  return t=>{const vis=t>=t0-.02&&t<out+.3;box.style.display=vis?'flex':'none';if(!vis)return;
    for(const r of rows){const e=r.e;let p;
      if(r.anim==='letter'){p=prog(t,r.at,.34);const s=p<=0?0:E.back(p,1.1);st(e,{opacity:p>0?1:0,transform:`translate(${u(34)*(1-E.out(p))}px,${u(10)*(1-p)}px) scale(${Math.max(.001,lerp(.12,1,s))})`,filter:'none'})}
      else if(r.anim==='drift'){p=prog(t,r.first??r.at,.62);const q=prog(t,r.first??r.at,.16);st(e,{opacity:q,transform:`translateX(${(rtl?-1:1)*u(125)*(1-E.expo(p))}px)`,filter:q<1?`blur(${u(12)*(1-q)}px)`:'none'})}
      else if(r.anim==='slide'){p=prog(t,r.at,.5);const q=prog(t,r.at,.2);st(e,{opacity:q,transform:`translateX(${u(190)*(1-E.back(p,.9))}px)`,filter:q<1?`blur(${u(14)*(1-q)}px)`:'none'})}
      else if(r.anim==='slam'){p=prog(t,r.at,.24);const q=prog(t,r.at,.1);st(e,{opacity:q,transform:`scale(${lerp(2.5,1,E.expo(p))})`,filter:p<.55?`blur(${u(18)*(1-p/.55)}px)`:'none'})}
      else if(r.anim==='wipe'){p=E.io(prog(t,r.at,.46));st(e,{opacity:p>0?1:0,clipPath:p<1?`polygon(-5% -60%,${lerp(-12,118,p)}% -60%,${lerp(-24,106,p)}% 160%,-5% 160%)`:'none',transform:`translateX(${u(-26)*(1-p)}px)`})}
      else if(r.anim==='count'){p=prog(t,r.at,.3);const q=prog(t,r.at,.12),d=e._dur??.8;if(e._count)e._count(E.out(prog(t,r.at,d)));const k=prog(t,r.at+d*.92,.3);st(e,{opacity:q,transform:`translateY(${u(70)*(1-E.back(p,1.2))}px) scale(${1+.07*Math.sin(Math.PI*k)})`,filter:q<1?`blur(${u(14)*(1-q)}px)`:'none'})}
      else if(r.anim==='none'){st(e,{opacity:t>=r.at?1:0})}
      else{p=prog(t,r.at,.42);const q=prog(t,r.at,.2),d=r.isH?Math.min(150,S*.75):70;st(e,{opacity:E.out(q),transform:`translateY(${u(d)*(1-E.back(p,1.35))}px)`,filter:q<1?`blur(${u(r.isH?16:10)*(1-q)}px)`:'none'})}}
    let y=0,o=1,b=0;const q=prog(t,out,.24);if(q>0){o=1-q;b=u(20)*q;y=u(18)*q}
    if(c.moveTo){const m=E.expo(prog(t,c.moveTo.at,.7));y+=(c.moveTo.y-(c.y??.18))*H*m;if(c.moveTo.dropLead&&lead)lead.style.opacity=1-prog(t,c.moveTo.at,.12)}
    st(box,{opacity:o,transform:`translateY(${y}px)`,filter:b?`blur(${b}px)`:'none'})}}

/* pill badge: a dot stretches into a capsule, then each word rises inside it */
function pill(sc,c,layer){const t0=c.at,out=c.out??sc.end+1,fs=c.fontSize??58,e=el(layer,'pill '+(c.tone||'red'),{height:u(fs*1.72),fontSize:u(fs)}),inn=el(e,'',{});let w=0;if(joined(c.text||''))inn.dir='rtl';
  const ws=normWords(c,t0+.16,.11).map(([x,at],i)=>{return{e:el(inn,'w',i?{marginInlineStart:'.25em'}:{},x),at:Math.max(at,t0+.14)}});sfx(t0,c.sfx||'tick',.9);
  UPD.push({layout(){w=inn.offsetWidth+u(fs*1.15);const x=c.x??.5;st(e,{top:(c.y??.2)*H-u(fs*.86)});e._cx=(x==='left'?W*.07+w/2:x==='right'?W*.93-w/2:x*W);if(e._cx-w/2<0||e._cx+w/2>W)WARN.push(`pill at ${t0}s runs off the frame`)}});
  return t=>{const v=t>=t0&&t<out+.25;e.style.display=v?'flex':'none';if(!v)return;const p=E.back(prog(t,t0,.30),1.5),h=u(fs*1.72),cw=Math.max(h*.5,lerp(h*.5,w,p)),q=prog(t,out,.2);
    st(e,{width:cw,left:e._cx-cw/2,opacity:prog(t,t0,.1)*(1-q),filter:q>0?`blur(${u(14)*q}px)`:'none'});for(const r of ws){const k=prog(t,r.at,.28);st(r.e,{opacity:prog(t,r.at,.12),transform:`translateY(${u(fs)*(1-E.back(k,1.2))}px)`})}}}

/* swinging price tag: drops in on a string and swings to rest */
function tag(sc,c,layer){const t0=c.at,out=c.out??sc.end+1,w=600,h=545,x=(c.x??.5)*W;
  const e=el(layer,'abs',{left:x-u(w/2),top:0,width:u(w),height:u(h+330),transformOrigin:'50% 0'});el(e,'abs',{left:'50%',top:0,width:u(5),height:u(330),background:'#fff',opacity:.9});
  el(e,'abs',{left:0,top:u(290)},`<svg width="${u(w)}" height="${u(h)}" viewBox="0 0 ${w} ${h}" style="filter:drop-shadow(0 ${u(18)}px ${u(22)}px rgba(0,0,0,.38))"><defs><linearGradient id="tg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${PLAN._theme.pillhi}"/><stop offset=".5" stop-color="${PLAN._theme.hi}"/><stop offset="1" stop-color="${PLAN._theme.lo}"/></linearGradient></defs><path d="M188 10H412Q424 10 434 17L578 128Q590 138 590 154V508Q590 535 563 535H37Q10 535 10 508V154Q10 138 22 128L166 17Q176 10 188 10Z" fill="url(#tg)" stroke="#fff" stroke-width="9"/><circle cx="300" cy="72" r="28" fill="#6f8a86" stroke="${PLAN._theme.lo}" stroke-width="7"/></svg>`);
  const tx=el(e,'abs',{left:0,right:0,top:u(290+128),height:u(h-160),display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',color:'#0b1509',fontWeight:700,lineHeight:.98,whiteSpace:'nowrap',letterSpacing:'-.02em'});const ws=[];
  (c.lines||[c.text]).forEach((l,i)=>{const p=Array.isArray(l)?{text:l[0],at:l[1]}:P_(l),r=el(tx,'',{fontSize:u(c.fontSize??((c.lines||[]).length>1?124:170))});if(joined(p.text||''))r.dir='rtl';normWords(p,p.at??t0+.12+i*.25,.14).forEach(([x,at],k)=>{ws.push({e:el(r,'w',k?{marginInlineStart:'.24em'}:{},x),at});sfx(at,'tap',.75)});ws.push({fit:r})});
  let K=c.scale??1;sfx(t0,'drop',.9);UPD.push({layout(){const hd=headOf(sc);if(c.scale==null&&hd&&!c.depth){const room=hd.top*H-u(16);K=clamp(room/u(575),.5,1);if(room<u(575)*.5)WARN.push(`tag at ${t0}s: no room above the head (top at y=${hd.top.toFixed(2)}). Set depth:true or x to one side`)}for(const r of ws)if(r.fit&&r.fit.scrollWidth>u(w*.86))st(r.fit,{fontSize:parseFloat(r.fit.style.fontSize)*u(w*.86)/r.fit.scrollWidth})}});
  return t=>{const v=t>=t0&&t<out+.4;e.style.display=v?'block':'none';if(!v)return;const a=t-t0,p=E.back(prog(t,t0,.42),1.1),rot=15*Math.exp(-1.35*a)*Math.cos(a*6.3+.35),q=E.in(prog(t,out,.35));
    st(e,{transform:`translateY(${-u(260)*K-u(900)*(1-p)-u(1000)*q}px) scale(${K}) rotate(${rot}deg)`});for(const r of ws)if(r.e){const k=prog(t,r.at,.3),b=prog(t,r.at,.16);st(r.e,{opacity:b,transform:`translateY(${u(46)*(1-E.back(k,1.3))}px)`,filter:b<1?`blur(${u(9)*(1-b)}px)`:'none'})}}}

/* free image / logo / sticker overlay */
function picture(sc,c,layer){const t0=c.at,out=c.out??sc.end+1,w=(c.w??.4)*W,wrap=el(layer,'abs',{left:(c.x??.5)*W-w/2,width:w});const i=img(wrap,A(c.src),{width:'100%',display:'block',borderRadius:u(c.radius??0),filter:c.shadow===false?'none':`drop-shadow(0 ${u(18)}px ${u(26)}px rgba(0,0,0,.28))`});sfx(t0,c.sfx||'glint',.8);
  UPD.push({layout(){st(wrap,{top:(c.y??.5)*H-wrap.offsetHeight/2})}});
  return t=>{const v=t>=t0&&t<out+.25;wrap.style.display=v?'block':'none';if(!v)return;const p=E.pop(prog(t,t0,.75)),q=prog(t,out,.22);st(wrap,{opacity:prog(t,t0,.1)*(1-q),transform:`translateY(${Math.sin((t-t0)*1.6)*u(5)}px) scale(${lerp(.35,1,p)*(1-.1*q)}) rotate(${(c.rotate||0)+lerp(-14,0,E.out(prog(t,t0,.5)))}deg)`,filter:q?`blur(${u(16)*q}px)`:'none'})}}
const ELS={pill,tag,image:picture};

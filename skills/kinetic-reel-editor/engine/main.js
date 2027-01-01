'use strict';
let SC=[],TR,COLS=[];
/* transitions sit on the cut: the outgoing scene keeps playing until `end` */
const TRANS={
 orb:{pre:.30,post:.30,sfx:['whoosh',-.36,1],draw(o,d,sc){const[a,b]=sc.orbAt||[.55,.47];if(d<0){const p=1+d/.30,r=lerp(.10,1.15,p**1.7)*W*.62*(p<1?1:1);o.style.background=`radial-gradient(circle at ${a*100}% ${b*100}%,#fff 0,#fff ${r*.8}px,rgba(220,244,255,.96) ${r*.93}px,rgba(150,215,255,.38) ${r*1.06}px,rgba(255,255,255,0) ${r*1.42}px),rgba(255,255,255,${.34*E.out(p)})`;o.style.opacity=1}else{o.style.background='#fff';o.style.opacity=1-E.out(clamp(d/.30))*1}}},
 flash:{pre:.03,post:.24,sfx:['impact',-.02,.8],draw(o,d){o.style.background='#fff';o.style.opacity=d<.04?1:1-E.out(clamp((d-.04)/.2))}},
 leak:{pre:.14,post:.24,sfx:['air',-.45,1],draw(o,d,sc){const L=PLAN._theme[sc.tint==='alt'?'leak2':'leak'],c=L[0],w=L[1],h=(x,a)=>x+Math.round(clamp(a)*255).toString(16).padStart(2,'0');
   if(d<-.02){const p=(d+.14)/.12,r=lerp(.45,.95,p)*W;o.style.background=`radial-gradient(circle at 40% 58%,transparent ${r*.93}px,${h(w,.75*p)} ${r*.97}px,${h(c,.5*p)} ${r}px,transparent ${r*1.05}px),radial-gradient(circle at 92% 62%,${h(c,.55*p)},transparent ${W*.6*p+1}px),radial-gradient(circle at 60% 40%,${h(w,.5*p)},transparent ${W*.9}px)`;o.style.opacity=1}
   else{const q=clamp((d+.02)/.26),m=1-q,e=m*m,k=Math.min(1,m*1.9);o.style.background=`radial-gradient(circle at ${66+30*q}% ${26+30*q}%,${h(w,k)} 0,${h(w,.8*k)} ${W*.42*k}px,transparent ${W*(.35+.55*k)}px),radial-gradient(circle at ${40+20*q}% 52%,${h(w,.95*e)} 0,transparent ${W*.8}px),radial-gradient(ellipse at ${58+40*q}% ${72+20*q}%,${h(c,Math.min(1,1.6*m))} 0,${h(c,m)} ${W*.5*m+1}px,transparent ${W*(1.3*m+.12)}px),linear-gradient(110deg,${h(c,1.05*e)},${h(c,Math.min(1,1.25*e))})`;o.style.opacity=1}}},
 zoom:{pre:.20,post:.26,sfx:['whoosh',-.26,.9],draw(o,d){o.style.background=`radial-gradient(circle at 50% 46%,#fff,${PLAN._theme.leak[1]} 80%)`;o.style.opacity=d<0?.85*(1+d/.2)**2:.85*(1-E.out(clamp(d/.24)))}},
 slide:{pre:0,post:.75,sfx:['whoosh',-.22,.95],draw(o){o.style.opacity=0}},
 cut:{pre:0,post:0,draw(o){o.style.opacity=0}}};

window.init=async(plan)=>{PLAN=plan;[W,H]=plan.size;FPS=plan.fps;U=Math.min(W,H*.75)/1080;const r=document.documentElement.style,T=PLAN._theme=plan._theme;
  for(const k of['hi','lo','fhi','flo','pill','pillhi','band','bg1','bg2','bg3','shadow','alertPill','alertText'])r.setProperty('--'+k,T[k]);r.setProperty('--alert1',T.alert[0]);r.setProperty('--alert2',T.alert[1]);r.setProperty('--u',U+'px');r.setProperty('--font',plan._font.css);r.setProperty('--herow',plan._font.heroWeight||720);r.setProperty('--leadw',plan._font.leadWeight||430);
  for(const f of plan._font.faces){const F=new FontFace(f.family,`url("${f.url}")`,{weight:f.weight||'100 900',stretch:f.stretch||'normal',style:f.style||'normal'});await F.load();document.fonts.add(F)}
  const S=document.getElementById('stage');st(S,{width:W,height:H});
  PLAN._frames=(sc,t)=>{const i=Math.max(0,Math.min(plan._nframes-1,Math.round((sc.sourceAt!=null?sc.sourceAt+(Math.min(t,sc.freezeAt??1e9)-sc.start):Math.min(t,sc.freezeAt??1e9))*FPS))),n=String(i+1).padStart(6,'0');return{rgb:`${plan._work}/frames/${n}.jpg`,matte:sc._matte?`${plan._work}/matte/${n}.jpg`:null}};
  PLAN._brollFrame=(sc,t)=>{const b=plan._broll[sc.src],i=Math.max(1,Math.min(b.n,Math.round((sc.from??0)*FPS+(t-sc.start)*FPS)+1));return`${b.dir}/${String(i).padStart(6,'0')}.jpg`};
  STYLE=plan.style&&plan.style!=='kinetic'?STYLES[plan.style]:null;if(plan.style&&plan.style!=='kinetic'&&!STYLE)return{errors:['unknown style '+plan.style+': use '+['kinetic',...Object.keys(STYLES)].join(', ')]};
  const errs=[];
  plan.scenes.forEach((sc,i)=>{try{const root=el(S,'scene'),f=SCENES[sc.type];if(!f)throw Error('unknown scene type '+sc.type);const o=f(sc,root),D=[];
    for(const c of sc.captions||[])D.push((STYLE?STYLE.caption:caption)(sc,c,c.onDark??o.dark,c.depth?o.behind:o.front));for(const e of sc.elements||[]){if(!ELS[e.type])throw Error('unknown element '+e.type);D.push(ELS[e.type](sc,e,e.depth?o.behind:o.front))}
    const tr=TRANS[sc.transition||(i<plan.scenes.length-1?(STYLE?STYLE.transition:'orb'):'cut')];if(!tr)throw Error('unknown transition '+sc.transition);sc._tr=tr;if(tr.sfx&&i<plan.scenes.length-1)sfx(Math.max(0,sc.end+tr.sfx[1]),tr.sfx[0],tr.sfx[2]);SC.push({sc,root,o,D})}catch(e){errs.push(`scene ${i} (${sc.type}): ${e.message}`)}});
  if(errs.length)return{errors:errs};
  if(plan.open!=='none'){STYLE?(sfx(0,'whoosh',.6),sfx(.16,'impact',.45)):sfx(0,'impact',.8)}
  for(const x of plan.sfx||[])sfx(x.t,x.name,x.gain??1);
  TR=el(S,'fill',{zIndex:50});if(plan.watermark){const wm=plan.watermark,w=el(S,'abs ui',{zIndex:60,left:0,right:0,top:(wm.y??.955)*H,textAlign:'center',fontSize:u(wm.size??30),fontWeight:520,color:'#fff',opacity:wm.opacity??.75,textShadow:'0 1px 6px rgba(0,0,0,.5)'},wm.text)}
  await Promise.all(PEND);await document.fonts.ready;for(const x of UPD)x.layout&&x.layout();
  return{sfx:SFX.filter(s=>s.t>=0&&s.t<plan.duration).sort((a,b)=>a.t-b.t),warnings:WARN,boxes:plan.scenes.map((s,i)=>(s.captions||[]).map(c=>({scene:i,at:c.at??s.start,box:c._box})))}};

window.renderAt=async t=>{const n=SC.length,jobs=[];for(let i=0;i<n;i++){const{sc,root,o,D}=SC[i],next=SC[i+1],prev=SC[i-1];const hold=sc.transition==='slide'?.75:sc._tr.both&&next?sc._tr.post:0,early=prev?.sc._tr.both?prev.sc._tr.pre:0;const on=t>=sc.start-early-1e-6&&(t<sc.end+hold-1e-6||i===n-1);root.style.display=on?'block':'none';if(!on)continue;
    if(root._clip&&t>=sc.start+(prev?.sc._tr.post||0)){root._clip=0;root.style.maskImage='none'}let y=0;if(prev&&prev.sc.transition==='slide'){y=(1-E.expo(prog(t,sc.start,.75)))*H}root.style.zIndex=i;let z=1,sx=0,sy=0;if(sc.transition==='zoom'&&i<n-1&&t>sc.end-.22)z=1+.55*((t-sc.end+.22)/.22)**2;if(prev&&prev.sc.transition==='zoom'&&t<sc.start+.45)z*=lerp(1.35,1,E.expo(prog(t,sc.start,.45)));for(const k of sc._shake||[]){const d=t-k;if(d>=0&&d<.4){const a=u(16)*Math.exp(-d*11);sx+=a*Math.sin(d*92);sy+=a*Math.cos(d*77);z*=1+.022*Math.exp(-d*11)}}root.style.transform=y>.5?`translateY(${y}px)`:z!==1||sx?`translate(${sx}px,${sy}px) scale(${z})`:'none';const mv=next&&sc._tr.move&&t>=sc.end-sc._tr.pre&&t<sc.end+(sc._tr.both?sc._tr.post:0)?sc._tr.move(0,t-sc.end):prev?.sc._tr.move&&t<sc.start+prev.sc._tr.post&&t>=sc.start-early?prev.sc._tr.move(1,t-sc.start):i===0&&STYLE&&PLAN.open!=='none'&&t<OPEN[STYLE.open].d?OPEN[STYLE.open].f(E.expo(t/OPEN[STYLE.open].d)):null;if(mv)root.style.transform=mv[0]+(root.style.transform==='none'?'':' '+root.style.transform);root.style.filter=mv?mv[1]:'none';root.style.boxShadow=y>.5?'0 -20px 60px rgba(0,0,0,.25)':'none';if(o.load)jobs.push(o.load(t));o.draw(t);for(const f of D)f(t)}
  let shown=false;for(let i=0;i<n-1;i++){const{sc}=SC[i],d=t-sc.end,k=sc._tr;if(d>=-k.pre&&d<k.post){for(const c of TR.children)c.style.display='none';k.draw(TR,d,sc);shown=true;break}}
  if(!shown){TR.style.opacity=0;if(PLAN.open!=='none'&&!STYLE&&t<.26){TRANS.flash.draw(TR,t);}}
  await Promise.all(jobs);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))};

// The next first screen (2 Jan 2027, the owner: "amazing", "stunning"): Chiang Rai from space, one answer, and the hours to drag along. Only the page /next/ loads this file,
// after everything of the live page. It draws nothing new about the air: the hours (AQ), the frame "When to go out" (PLAN), the advice and every card are the live page's own, so the two can never disagree.
{const S=window.SPACE||{m:[],photo:null,base:"",night:"",prov:""},esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])),Q=s=>document.querySelector(s),QA=s=>[...document.querySelectorAll(s)],own1=s=>{const e=Q(s);return e?e.textContent.trim():""};
const N={en:{
  any:"Go out when you like. The air stays about the same.",anySmk:"Smoky all day. Wear an N95 outside.",before:t=>`Go out before ${t}.`,shut:"Then shut the windows.",bestB:t=>`The best time to go out is before ${t}.`,
  after:t=>`Less smoke from ${t}.`,wait:t=>`Keep the windows shut until ${t}.`,tonight:"Keep the windows shut tonight.",tmw:"The better hours are tomorrow.",tmB:t=>`Tomorrow, go out before ${t}.`,tmA:t=>`Tomorrow, go out from ${t}.`,
  less:t=>`Less smoke before ${t}. Wear an N95 outside.`,stay:"Stay in today. There is no good hour.",stayT:"Stay in tomorrow. There is no good hour.",stayN:"Stay in for now.",sub4:"Windows shut, purifier on. If you must go out, wear an N95.",none:"No forecast right now.",
  now:"Now",past:"Earlier today",fc:"Forecast",hour:"Hour of the day",
  v:["Exercise","Windows","Mask"],ex:["Go ahead","Most people can","Easy only","Indoors","Indoors"],wi:["Open","Shut"],ma:["Not needed","Not needed","If sensitive","N95","N95"],
  cM:t=>`Chiang Rai from space, ${t}. White: mist and cloud (brightened).`,cP:d=>`Chiang Rai from space, ${d}. Gray: smoke. White: cloud.`,cF:(t,y)=>`Orange: fires seen in the 24 hours to ${t}${y?" yesterday":""}.`,cG:"The ground from space, on clear days.",cN:"City lights from space, 2016. Haze: drawn from our numbers.",
  sea:"This season",ok:s=>`Right level on ${s}`,all:"Everything else",allS:"Rivers, earthquakes, sun and past smoke seasons",line:"Free alerts on LINE",lineS:"No sign-up",share:"Share",yr:"This page follows the seasons: cool, smoke and rain. It changes with the air, not on a fixed date.",
  MM:"MYANMAR",LA:"LAOS",city:"Chiang Rai",map:"Map of Chiang Rai from space"},
th:{
  any:"ออกจากบ้านช่วงไหนก็ได้ ฝุ่นใกล้เคียงกันทั้งวัน",anySmk:"ฝุ่นมากทั้งวัน ออกนอกบ้านให้ใส่หน้ากาก N95",before:t=>`ออกนอกบ้านก่อน ${t}\u00a0น.`,shut:"หลังจากนั้นให้ปิดหน้าต่าง",bestB:t=>`ช่วงที่เหมาะกับการออกนอกบ้านคือก่อน ${t}\u00a0น.`,
  after:t=>`ฝุ่นจะน้อยลงตั้งแต่ ${t}\u00a0น.`,wait:t=>`ปิดหน้าต่างไว้จนถึง ${t}\u00a0น.`,tonight:"คืนนี้ปิดหน้าต่างไว้",tmw:"พรุ่งนี้ฝุ่นจะน้อยกว่า",tmB:t=>`พรุ่งนี้ ออกนอกบ้านก่อน ${t}\u00a0น.`,tmA:t=>`พรุ่งนี้ ออกนอกบ้านตั้งแต่ ${t}\u00a0น.`,
  less:t=>`ก่อน ${t}\u00a0น. ฝุ่นน้อยกว่า ออกนอกบ้านให้ใส่หน้ากาก N95`,stay:"วันนี้ควรอยู่ในบ้าน ฝุ่นมากทุกช่วงเวลา",stayT:"พรุ่งนี้ควรอยู่ในบ้าน ฝุ่นมากทุกช่วงเวลา",stayN:"ตอนนี้ควรอยู่ในบ้านก่อน",sub4:"ปิดหน้าต่าง เปิดเครื่องฟอกอากาศ ถ้าจำเป็นต้องออกไป ให้ใส่หน้ากาก N95",none:"ตอนนี้ยังไม่มีข้อมูลพยากรณ์",
  now:"ตอนนี้",past:"ช่วงที่ผ่านมาของวันนี้",fc:"พยากรณ์",hour:"ชั่วโมงของวัน",
  v:["ออกกำลังกาย","หน้าต่าง","หน้ากาก"],ex:["ทำได้","คนทั่วไปทำได้","เบา ๆ เท่านั้น","ในบ้าน","ในบ้าน"],wi:["เปิดได้","ปิด"],ma:["ไม่จำเป็น","ไม่จำเป็น","กลุ่มเสี่ยงควรใส่","N95","N95"],
  cM:t=>`เชียงรายจากอวกาศ ${t}\u00a0น. สีขาว: หมอกและเมฆ (ปรับให้สว่างขึ้น)`,cP:d=>`เชียงรายจากอวกาศ ${d} สีเทา: ควัน สีขาว: เมฆ`,cF:(t,y)=>`สีส้ม: จุดที่ตรวจพบไฟในช่วง 24 ชั่วโมงก่อน ${t}\u00a0น.${y?" เมื่อวานนี้":""}`,cG:"ภาพพื้นดินจากอวกาศ ในวันที่ฟ้าเปิด",cN:"แสงไฟในเมืองจากอวกาศ ปี 2559 โดยจำลองหมอกควันจากข้อมูลของเรา",
  sea:"ฤดูนี้",ok:s=>`ระดับฝุ่นตรงกับค่าจริง ${s}`,all:"หัวข้ออื่น ๆ",allS:"แม่น้ำ แผ่นดินไหว แสงแดด และข้อมูลฝุ่นในปีก่อน ๆ",line:"แจ้งเตือนฟรีทาง LINE",lineS:"ไม่ต้องสมัคร",share:"แชร์",yr:"หน้านี้ปรับตามสภาพอากาศจริงในแต่ละช่วง ทั้งหน้าหนาว ช่วงหมอกควัน และหน้าฝน ไม่ได้กำหนดวันเปลี่ยนไว้ตายตัว",
  MM:"เมียนมา",LA:"ลาว",city:"เชียงราย",map:"แผนที่เชียงรายจากอวกาศ"}};
// Which season the page is in: smoke from the day the measured 3-day average passes 37.5 until it is back under 25 (tried on 2024 to 2026: two to four clean changes a season). Days without a measurement are skipped.
const season=(()=>{const f=/[?&]season=(cool|smoke)/.exec(location.search);if(f)return f[1];const p=(D.year&&D.year.pm||[]).slice(-120),a=[];let on=false;p.forEach(v=>{if(v==null)return;a.push(v);if(a.length<3)return;const m=(a[a.length-1]+a[a.length-2]+a[a.length-3])/3;if(m>37.5)on=true;else if(m<25)on=false});return on?"smoke":"cool"})();
// the crop of the pictures: Web Mercator, the same box as in space_fetch.py
const mer=la=>Math.log(Math.tan(Math.PI/4+la*Math.PI/360)),hi=mer(21.328039415477452),lo=mer(18.991839736004355),pos=(lon,la)=>[(lon-99.35)/1.4*100,((hi-mer(la))/(hi-lo)*3840-1080)/2580*100];
// how high the sun stands over Chiang Rai at an hour of a day, in degrees
const sunEl=(d,h)=>{const t=Date.parse(d+"T00:00:00Z")+(h-7)*36e5,x=new Date(t),n=(t-Date.UTC(x.getUTCFullYear(),0,0))/864e5,de=-23.44*Math.cos(2*Math.PI*(n+10)/365.25)*Math.PI/180,la=19.91*Math.PI/180,B=2*Math.PI*(n-81)/364,eq=9.87*Math.sin(2*B)-7.53*Math.cos(B)-1.5*Math.sin(B),ha=(h+eq/60+(99.83-105)/15-12)*15*Math.PI/180;return Math.asin(Math.sin(la)*Math.sin(de)+Math.cos(la)*Math.cos(de)*Math.cos(ha))*180/Math.PI};
const frames=S.m.map(f=>{const m=/m\d\d(\d\d)(\d\d)\./.exec(f.n||f);return{h:+m[1]+m[2]/60,t:m[1]+":"+m[2],u:f.u||"/space/"+f}});
let day=0,hr=null,anim=0,played=0,PIN=[];
const spx=document.createElement("section");spx.id="spx";Q("#home").prepend(spx);spx.className=season;
spx.innerHTML=`<div class="sp-in"><div class="sp-hd"></div><div id="spBars"></div><div class="sp-hl" aria-live="polite"><h2></h2><p></p></div>
<div class="sp-map" role="group"><div class="sp-im"><img class="b on" alt=""><img class="ni" alt=""><img class="ph" alt="">${frames.map((f,i)=>`<img class="mi" data-i="${i}" alt="">`).join("")}<div class="sp-hz"></div>
<svg viewBox="0 0 864 1032" preserveAspectRatio="none" aria-hidden="true"><path d="M-9 -9H873V1041H-9Z${S.prov}" fill="#0B1B26" fill-opacity=".58" fill-rule="evenodd"/><path d="${S.prov}" fill="none" stroke="#06151e" stroke-opacity=".55" stroke-width="8"/><path d="${S.prov}" fill="none" stroke="#FFF6D8" stroke-width="3" stroke-linejoin="round"/></svg>
<div class="sp-f"></div><span class="nb" style="left:16%;top:13.5%"></span><span class="nb" style="left:92%;top:25%"></span><div class="sp-p"></div></div><p class="sp-c"></p></div>
<div class="sp-dk"><div class="sp-dy" role="group"></div><div class="sp-h"><b class="num"></b><span></span><button type="button" data-go="airSec" aria-haspopup="dialog"></button></div><div class="sp-sc" role="slider" tabindex="0" aria-valuemin="6" aria-valuemax="23"></div><div class="sp-ax num">${["06","09","12","15","18","21","24"].map(x=>`<span>${x}</span>`).join("")}</div><div class="sp-v"></div><p class="sp-ad"></p></div></div>`;
{const e=Q("#end"),f=document.createElement("div");f.className="sp-nt";f.setAttribute("aria-hidden","true");f.innerHTML=`<img alt="" loading="lazy" src="${S.night}"><svg viewBox="0 0 864 1032" preserveAspectRatio="none"><path d="${S.prov}" fill="none" stroke="#FFF6D8" stroke-opacity=".75" stroke-width="2.500" stroke-linejoin="round"/></svg>`;e.prepend(f)}   // the foot: the same valley at night, in place of the drawn hills (2 Jan 2027, the owner: the old foot felt out of place)
const X=s=>spx.querySelector(s),lowEl=document.createElement("section");lowEl.id="spl";spx.after(lowEl);
lowEl.innerHTML=`<div class="sp-ac"><button type="button" class="ln"></button><button type="button" class="sh"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg></button></div><h3></h3><div class="sp-r"></div><details class="sp-all"><summary></summary><div class="sp-r sp-m"></div></details><p class="sp-yr"></p><p class="sp-yr" lang="en">Himawari-9 (JMA) · NASA GIBS, HLS, VIIRS · geoBoundaries</p>`;
lowEl.querySelector(".sp-all").append(Q("#tiles2"));X("#spBars").append(Q("#barsHere"));
lowEl.addEventListener("click",e=>{if(e.target.closest(".ln"))$("alBtn")&&$("alBtn").click();else if(e.target.closest(".sh"))$("shareBtn")&&$("shareBtn").click()});
// pictures load in the order they are needed: the ground first, then the hour on screen, then the rest
const src=(e,u)=>{if(e&&!e.getAttribute("src")&&u)e.src=u};src(X(".b"),S.base);
// Fires (2 Jan 2027, the owner): the ones satellites had seen by the hour on screen, counted back 24 hours from the newest pass before it, so yesterday's fires stay until today's pass is in. Hours still to come keep the current ones.
const FR=S.fires||{p:[],f:[],t:[]},nowT=()=>new Date(Date.now()+252e5).toISOString().slice(0,16),back24=t=>new Date(Date.parse(t+":00Z")-864e5).toISOString().slice(0,16);
X(".sp-f").innerHTML=FR.f.map((p,i)=>`<i data-i="${i}"${p[2]?` class="b${p[2]+1}"`:""} style="left:${p[0]}%;top:${p[1]}%"></i>`).join("");
const firesAt=h=>{const n=nowT(),lim=day||h==null||h>=hour?n:today+"T"+pad(h)+":59",T=FR.p.filter(t=>t<=lim).pop();return T&&Date.parse(n+":00Z")-Date.parse(T+":00Z")<30*36e5?{T,a:back24(T)}:null};
const pop=document.createElement("div");pop.className="sp-pop";pop.hidden=true;pop.setAttribute("role","status");X(".sp-map").append(pop);let popK=null;
const closePop=()=>{pop.hidden=true;popK=null;spx.querySelectorAll(".sel").forEach(e=>e.classList.remove("sel"))};
function openPop(el){   // what is known about the thing tapped, beside it; the full card is one more tap
  const T=L[lang],n=N[lang],k=el.dataset.i!=null?"f"+el.dataset.i:"p"+el.dataset.p;if(popK===k&&!pop.hidden){closePop();return}closePop();popK=k;el.classList.add("sel");let b="",x=[],go="fireSec";
  if(k[0]==="f"){const p=FR.f[+el.dataset.i],w=FR.t[p[3]]||[],nm=lang==="th"&&w[1]?w[1]:w[0]||"",pl=nm?(p[4]<3?T.fNear(nm):T.fFrom(p[4],T.dirs[p[5]],nm)):"",ct=p[6]&&T.cn[p[6]]?T.fIn(T.cn[p[6]]):"",d=p[7].slice(0,10);
    b=ct?ct+" "+pl:pl.charAt(0).toUpperCase()+pl.slice(1);x=[T.fSeen(d===today?T.today:d===addDays(today,-1)?T.yday:wd(d,{day:"numeric",month:"short"}),p[7].slice(11))+" · "+T.fSize[p[2]]]}
  else{const P=PIN[+el.dataset.p];b=P.t;go=P.k;if(P.h){const s=P.h;x=[`${wd(D.hills.day,{weekday:"long"})} · ${T.hlLead("",s.rise).replace(/^[\s·]+/,"")}`,`${dual(s.t)} ${T.hlDawn} · ${T.hlK[1]} ${s.cc}% · ${T.hlK[0]} ${s.pp}%`,[s.pm!=null?`${uL()} ~${r5(s.pm)}`:"",s.fires==null?"":s.fires?T.hlFt(s.fires):T.hlFt0].filter(Boolean).join(" · ")]}
    else{const a=P.a;x=a?[`${uL()} ~${r5(a.now)} · ${T.band[lvl(a.now)]}`]:(v=>[v.pm==null?"":`${uL()} ${v.s||r5(v.pm)} · ${T.band[lvl(v.pm)]}`,(Q('#tiles2 [data-go="nbSec"] strong')||{}).textContent||""])(nowV());const e=own1("#nbLead small");if(e&&x.length)x[x.length-1]+=" · "+e}}
  const ti=(Q(`#tiles2 [data-go="${go}"] h3`)||{}).textContent||"";
  pop.innerHTML=`<b>${esc(b)}</b>${x.filter(Boolean).map(t=>`<p>${esc(t)}</p>`).join("")}<button type="button" class="mo" data-go="${go}" aria-haspopup="dialog">${esc(ti)} <i aria-hidden="true">›</i></button><button type="button" class="cx" aria-label="${esc((Q("#cl")||{}).ariaLabel||"Close")}">×</button>`;pop.hidden=false;
  const m=X(".sp-map").getBoundingClientRect(),e=(el.querySelector("i")||el).getBoundingClientRect(),cx=e.left+e.width/2-m.left,cy=e.top+e.height/2-m.top,W=pop.offsetWidth,H=pop.offsetHeight;
  pop.style.left=Math.max(8,Math.min(m.width-W-8,cx-W/2))+"px";pop.style.top=Math.max(4,cy-H-16>=4?cy-H-16:Math.min(m.height-H-4,cy+16))+"px";
  if(typeof gc==="function")gc(k[0]==="f"?"next-fire":"next-place")}
const dOf=()=>addDays(today,day),pmAt=h=>{const v=AQ[dOf()+"T"+pad(h)+":00"];return Number.isFinite(v)?v:null};
// the number for this hour is the one the live page shows in its circle: the station's newest full hour, or the forecast when that is too old
const nowV=()=>{const s=own1("#hero .disc .v"),m=own1("#hero .rn")===L[lang].rightNow;return{s:/^\d/.test(s)?s:null,pm:(m?AQ[OBS]:AQ[nowKey])??AQ[OBS]??null,m}};
const r5=v=>{const n=pmV(v),c=5*Math.round(n/5),E=scale==="us"?[50,100,150,200,300]:[15,25,37.5,75],b=x=>E.filter(e=>x>e).length;return b(c)===b(n)?c:n};   // the live page's rounding: to the nearest 5, never across a color line
function head(){
  const n=N[lang],T=L[lang],v=nowV();if(!PLAN)return v.pm==null?[n.none,""]:[T.verdict[lvl(v.pm)]||T.band[lvl(v.pm)],n.none];   // no hours to choose from: how the air is now, and that there is no forecast
  const al=!$("alerts").hidden&&!!Q("#alerts .adv"),g=PLAN.rows.find(r=>r.k!=="b"),b=PLAN.rows.find(r=>r.k==="b"),t=h=>pad(h)+":00",tm=g.d!==today,sb=b?`${T.plB} ${b.t}, ${b.n}`:"",sg=`${g.t}, ${g.n}`;
  if(g.a>=4)return[PLAN.td&&!tm?n.stay:PLAN.td?n.tonight+" "+n.stayT:n.stayT,al?sg:n.sub4];
  if(PLAN.must)return[n.stayN+(!tm&&g.s>hour?" "+n.after(t(g.s)):""),al?sg:n.sub4];
  if(g.k==="f")return[g.a>=3?n.anySmk:n.any,sg];
  const shut=b&&b.sub;   // the live frame says "shut windows" only from the level the advice does
  if(PLAN.td&&tm)return[(shut?n.tonight+" ":"")+n.tmw,sg];
  if(g.a>=3)return[b.s>g.s?n.less(t(b.s)):n.after(t(g.s)),sb];
  if(b.s>g.s)return[PLAN.td?(shut||g.s>hour?n.before(t(b.s)):n.bestB(t(b.s)))+(shut?" "+n.shut:""):n.tmB(t(b.s))+(shut?" "+n.shut:""),sb];
  return[PLAN.td?(shut?n.wait(t(g.s)):n.after(t(g.s))):n.tmA(t(g.s)),sg]}
function show(h){hr=h;const n=N[lang],T=L[lang],d=dOf(),isNow=!day&&h===Math.max(6,hour)&&hour>=6,nv=nowV(),fc=day>0||h>hour||hour<6,v=isNow&&nv.pm!=null?nv.pm:pmAt(h),l=v==null?0:lvl(v),a=v==null?null:advI(v),el=sunEl(d,h+.5),nt=el<0;
  let c="",k="b",fi=-1;
  if(nt){k="ni";c=n.cN}
  else if(season==="smoke"&&S.photo){k="ph";c=n.cP(wd(S.photo.day,{day:"numeric",month:"long"}))}
  else if(!day&&!fc&&frames.length&&S.day===today){fi=frames.reduce((b,f,i)=>Math.abs(f.h-h)<Math.abs(frames[b].h-h)?i:b,0);/* NASA has a picture one to two hours later: until then the newest one stays, up to three hours old, with its time under it */if(Math.abs(frames[fi].h-h)<=(h>frames[frames.length-1].h?3.01:1.01)){k="mi";c=n.cM(frames[fi].t)}else fi=-1}
  if(!c)c=n.cG;{const F=firesAt(h);let c0=0;X(".sp-f").querySelectorAll("i").forEach((e,i)=>{const t=FR.f[i][7],o=!!F&&t>F.a&&t<=F.T;e.classList.toggle("on",o);c0+=o});if(c0)c+=" "+n.cF(F.T.slice(11),F.T.slice(0,10)<today);if(popK&&popK[0]==="f"&&!spx.querySelector(".sp-f i.sel.on"))closePop()}
  
  src(X(".ni"),nt&&S.night);src(X(".ph"),k==="ph"&&(S.photo.u||"/space/"+S.photo.f));if(fi>=0)src(X(`.mi[data-i="${fi}"]`),frames[fi].u);
  X(".b").classList.toggle("dim",k==="mi"&&el<25);X(".ni").classList.toggle("on",k==="ni");X(".ph").classList.toggle("on",k==="ph");spx.querySelectorAll(".mi").forEach((e,i)=>e.classList.toggle("on",i===fi));
  X(".sp-hz").style.opacity=nt&&v!=null?Math.min(.85,Math.max(0,(v-18)/(v>80?170:48))).toFixed(2):0;X(".sp-c").textContent=c;
  X(".sp-h b").textContent=pad(h)+":00";X(".sp-h span").textContent=isNow?n.now:fc?n.fc:n.past;
  const bt=X(".sp-h button");bt.hidden=v==null;if(v!=null){bt.textContent=`${isNow&&nv.s?nv.s:(fc?"~"+r5(v):pmV(v))} ${(T.bandS&&T.bandS[T.band[l]])||T.band[l]}`;bt.style.background=`var(--q${l})`;bt.style.color=DK(l)?"#fff":"#10202F";bt.setAttribute("aria-label",uL()+" "+bt.textContent)}
  X(".sp-v").innerHTML=a==null?"":[n.ex[a],n.wi[v>35.4?1:0],n.ma[a]].map((x,i)=>`<div>${esc(n.v[i])}<b>${esc(x)}</b></div>`).join("");X(".sp-ad").textContent=a==null?"":(a===1&&T.advFor&&!/^(Children|เด็ก)/.test(T.adv[1])?T.advFor+": ":"")+T.adv[a];
  const s=X(".sp-sc"),th=X(".sp-th");if(th)th.style.left=(h-5.5)/18*100+"%";s.setAttribute("aria-valuenow",h);s.setAttribute("aria-valuetext",`${pad(h)}:00, ${X(".sp-h span").textContent}${v==null?"":", "+bt.textContent}`)}
function bars(){const nw=!day&&hour>=6?nowV().pm:null,V=Array.from({length:18},(_,i)=>nw!=null&&i+6===hour?nw:pmAt(i+6)),   /* this hour: the same number as the pill, which is the measured one (the owner saw a yellow pill over a green bar, 2 Jan) */
  mx=Math.max(40,...V.map(v=>v||0));X(".sp-sc").innerHTML=V.map((v,i)=>`<i class="${!day&&i+6<hour?"p":""}" style="height:${v==null?4:Math.max(10,v/mx*100).toFixed(0)}%;background:${v==null?"#47606b":`var(--q${lvl(v)})`}"></i>`).join("")+'<u class="sp-th"><s></s></u>'}
const tile1=(k,dot)=>{const e=Q(`#tiles2 [data-go="${k}"]`);if(!e||$(k).hidden)return"";const t=(e.querySelector("h3")||{}).textContent||"";let s=(e.querySelector("strong")||{}).textContent||"";
  if(k==="weekSec")s=QA("#week .wd").slice(1,4).map(w=>`${(w.querySelector(".dn")||{}).textContent||""} ${(w.querySelector(".hi")||{}).textContent||""}`).join(" · ");
  if(k==="scoreSec"&&/^\d/.test(s))s=N[lang].ok(s);const c=dot&&e.querySelector("h3>i");if(!s)s=(e.querySelector("small:not(.ta)")||{}).textContent||"";
  return`<button type="button" data-go="${k}" aria-haspopup="dialog">${dot?`<em style="${c?esc(c.getAttribute("style")):"--c:transparent"}"></em>`:""}<span><b>${esc(t)}</b>${esc(s)}</span><i aria-hidden="true">›</i></button>`};
function draw(){
  const n=N[lang],T=L[lang],H1=head(),inside=document.activeElement&&spx.contains(document.activeElement)?document.activeElement.className:"";
  spx.classList.toggle("th",lang==="th");spx.classList.toggle("sp-al",!$("alerts").hidden||!$("stale").hidden);X(".sp-hd").innerHTML=`<h1>${esc(own1(".brand h1"))}</h1><div class="lang" role="group" aria-label="Language"><button type="button" data-sl="th" aria-pressed="${lang==="th"}">ไทย</button><button type="button" data-sl="en" aria-pressed="${lang==="en"}">EN</button></div>`;
  if(X(".sp-hl h2").textContent!==H1[0])X(".sp-hl h2").textContent=H1[0];if(X(".sp-hl p").textContent!==H1[1])X(".sp-hl p").textContent=H1[1];
  const nb=spx.querySelectorAll(".nb");nb[0].textContent=n.MM;nb[1].textContent=n.LA;X(".sp-map").setAttribute("aria-label",n.map);X(".sp-sc").setAttribute("aria-label",n.hour);
  const hp=x=>(D.hills&&D.hills.spots||[]).find(s=>s.en===x),P=[[99.83,19.91,n.city,"",$("nbSec").hidden?"airSec":"nbSec"]],add=(x,l)=>{const s=hp(x);if(s&&!$("hillSec").hidden)P.push([s.lon,s.lat,s[lang],l,"hillSec",s])};
  if(season==="cool"){add("Phu Chi Fa","l");add("Doi Tung","");add("Doi Mae Salong","")}else for(const[a,b,en,th,l]of[[99.88,20.43,"Mae Sai","แม่สาย",""],[100.40,20.26,"Chiang Khong","เชียงของ","l"]])P.push([a,b,lang==="th"?th:en,l,"nbSec",null,(D.nb&&D.nb.am||[]).find(x=>x.en===en)||null]);
  PIN=P.map(([a,b,t,l,k,h,am])=>({t,k,h,a:am}));closePop();X(".sp-p").innerHTML=P.map(([a,b,t,l,k],i)=>{const p=pos(a,b);return`<button type="button" class="pin ${l}" data-p="${i}" style="left:${p[0].toFixed(1)}%;top:${p[1].toFixed(1)}%"><i></i>${esc(t)}</button>`}).join("");
  X(".sp-dy").innerHTML=[T.today,T.tomorrow].map((t,i)=>`<button type="button" data-d="${i}" aria-pressed="${day===i}">${esc(t)}</button>`).join("")+`<span class="sseg" role="group" aria-label="${esc(T.scA||"")}"><button type="button" data-s="th" aria-pressed="${scale!=="us"}">PM2.5</button><button type="button" data-s="us" aria-pressed="${scale==="us"}">US AQI</button></span>`;
  bars();const q=s=>lowEl.querySelector(s);q(".ln").innerHTML=`${esc(n.line)}<small>${esc(n.lineS)}</small>`;q(".ln").hidden=!$("alBtn");q(".sh").setAttribute("aria-label",n.share);q("h3").textContent=n.sea;
  const top3=season==="smoke"?["outSec","fireSec","nbSec"]:["hillSec","weekSec","nbSec"];q(".sp-r").innerHTML=top3.map(k=>tile1(k)).join("");q(".sp-m").innerHTML=["airSec","outSec","weekSec","uvSec","fireSec","nbSec","raceSec","hillSec","rvSec","wlSec","eqSec","scoreSec"].filter(k=>!top3.includes(k)).map(k=>tile1(k,1)).join("");   // the rest as plain rows: nothing twice, each with its answer of today and the color of its state (2 Jan 2027, the owner: do we still need the big tiles?)
  q("summary").innerHTML=`<span><b>${esc(n.all)}</b>${esc(n.allS)}</span>`;q(".sp-yr").textContent=n.yr;
  if(hr==null||!anim)show(hr==null||!day&&hr<hour&&!spx.dataset.touch?Math.max(6,hour):hr);
  if(inside==="sp-sc")X(".sp-sc").focus()}
spx.addEventListener("click",e=>{let hit=e.target.closest(".sp-f i,.pin");if(e.detail&&e.target.closest(".sp-im")){const ds=x=>{const b=x.getBoundingClientRect();return Math.hypot(b.left+b.width/2-e.clientX,b.top+b.height/2-e.clientY)},near=[...spx.querySelectorAll(".sp-f i.on,.pin>i")].map(x=>[ds(x),x]).sort((a,b)=>a[0]-b[0])[0];if(near&&near[0]<20)hit=near[1].closest(".pin")||near[1]}   // the dot nearest to the finger wins, so a fire beside a name can be picked
  if(hit){openPop(hit);return}if(e.target.closest(".cx")||!e.target.closest(".sp-pop"))closePop();const l=e.target.closest("[data-sl]");if(l){setLang(l.dataset.sl);const b=X(`[data-sl="${lang}"]`);if(b)b.focus();return}const d=e.target.closest("[data-d]");if(d){day=+d.dataset.d;clearInterval(anim);anim=0;spx.dataset.touch="";hr=day?12:Math.max(6,hour);draw();const b=X(`[data-d="${day}"]`);if(b)b.focus()}});
{const s=X(".sp-sc"),at=e=>{const b=s.getBoundingClientRect();clearInterval(anim);anim=0;spx.dataset.touch=1;const h=Math.max(6,Math.min(23,6+Math.floor((e.clientX-b.left)/b.width*18)));if(h!==hr)show(h)};let dn=0;
 s.addEventListener("pointerdown",e=>{dn=1;try{s.setPointerCapture(e.pointerId)}catch(x){}at(e);if(typeof gc==="function")gc("next-hours")});s.addEventListener("pointermove",e=>{if(dn)at(e)});for(const t of["pointerup","pointercancel"])s.addEventListener(t,()=>dn=0);
 s.addEventListener("keydown",e=>{const d={ArrowRight:1,ArrowUp:1,ArrowLeft:-1,ArrowDown:-1}[e.key];if(!d&&e.key!=="Home"&&e.key!=="End")return;e.preventDefault();clearInterval(anim);anim=0;spx.dataset.touch=1;show(e.key==="Home"?6:e.key==="End"?23:Math.max(6,Math.min(23,hr+d)))})}
addEventListener("keydown",e=>{if(e.key==="Escape"&&!pop.hidden&&!document.body.classList.contains("v-card")){const b=spx.querySelector(".pin.sel");closePop();if(b)b.focus()}});
const r1=render;render=function(){r1();draw()};draw();
// once, on arrival: the morning runs by, from the first picture to now. Not for people who asked for less motion, and only when there are pictures to run.
if(season==="cool"&&hour>=9&&hour<18&&frames.length>3&&S.day===today&&!matchMedia("(prefers-reduced-motion:reduce)").matches&&!location.hash){const go1=()=>{if(played||spx.dataset.touch)return;played=1;let h=7;show(h);anim=setInterval(()=>{if(++h>hour){clearInterval(anim);anim=0;show(Math.max(6,hour));return}show(h)},420)};
  const im=frames.map((f,i)=>{const e=X(`.mi[data-i="${i}"]`);src(e,f.u);return e.decode?e.decode().catch(()=>{}):0});Promise.race([Promise.all(im),new Promise(r=>setTimeout(r,4000))]).then(go1)}
setInterval(()=>{if(!document.hidden&&!document.body.classList.contains("v-card")&&!anim)draw()},6e4)}

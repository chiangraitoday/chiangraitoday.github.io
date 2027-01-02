const CRmix=(a,b,t)=>"#"+[1,3,5].map(i=>Math.round(parseInt(a.slice(i,i+2),16)*(1-t)+parseInt(b.slice(i,i+2),16)*t).toString(16).padStart(2,"0")).join("");
// Chiang Rai's own skyline, simplified: White Temple, clock tower (it shows the real time), Blue Temple
function CRtown(f,night,lay){   // lay: 1 = the footer's row, 0 = the front screen's; left out, it follows night as before
  const now=new Date(Date.now()+7*36e5),mi=now.getUTCMinutes(),hr=now.getUTCHours()%12+mi/60,hand=(a,l)=>`L${(Math.sin(a)*l).toFixed(1)} ${(-57-Math.cos(a)*l).toFixed(1)}`;
  const p=(d,c,x="")=>`<path d="${d}" fill="${f(c)}"${x}/>`,both=(d,c,c2)=>p(d,c)+`<g transform="scale(-1 1)">${p(d,c2||c)}</g>`,at=(x,y,k,s)=>`<g transform="translate(${x} ${y}) scale(${k})">${s}</g>`;
  const N=night,W=N?"#C9D6E6":"#FFFFFF",W2=N?"#93A7C0":"#D5E1EA",W3=N?"#6F86A3":"#AFC2D0",G=N?"#F0BE4E":"#E9B23A",G2=N?"#B98427":"#BF8420",B=N?"#2F66D8":"#2360CF",B2=N?"#1B429C":"#17469F",T0=N?"#0C252C":"#123E3F";
  // Lanna gables: steep, slightly hollow slopes in steps, each step lower and further out, with a small flame at its foot
  const slope=(xi,yi,xo,yo)=>`${-xi} ${yi}Q${-(xi+(xo-xi)*.42)} ${yi+(yo-yi)*.68} ${-xo} ${yo}`;
  const step=(xi,yi,xo,yo,c,c2)=>both(`M0 ${yi}L${slope(xi,yi,xo,yo)}L${-xo+1.5} ${yo+5}H0z`,c,c2),flame=(x,y,s,c,c2)=>both(`M${-x+2*s} ${y+4*s}C${-x-4*s} ${y+3*s} ${-x-6*s} ${y-3*s} ${-x-4*s} ${y-11*s}C${-x-2.5*s} ${y-5*s} ${-x-.5*s} ${y-3*s} ${-x+3.500*s} ${y-2*s}z`,c,c2);
  const tip=(y,l,c)=>p(`M-1.8 ${y+4}C-3.500 ${y-l*.3} 2.500 ${y-l*.5} -.5 ${y-l}C5.500 ${y-l*.55} .5 ${y-l*.3} 1.8 ${y+4}z`,c);
  const face=(w,y0,y1,c,c2)=>both(`M0 ${y1}L${slope(0,y1,w,y0)}H0z`,c,c2);
  const white=both("M-50 0V-4H-45V-8H-39V-12H0V0z",W,W2)+both("M-37 -12V-30H0V-12z",W2,W3)+both("M-35 -12v-15h3.500v15zM-28 -12v-20h3.500v20z",W,W2)
    +step(20,-50,44,-24,W,W2)+flame(44,-24,1,W,W2)+step(12,-72,32,-38,W2,W3)+step(11,-74,31,-40,W,W2)+flame(31,-40,1,W,W2)+step(0,-108,21,-56,W2,W3)+step(0,-111,20,-58,W,W2)+flame(20,-58,.9,W,W2)+tip(-110,24,W)
    +both("M-17 -12V-42H0V-12z",W,W2)+face(20,-34,-76,W3,W3)+face(17,-36,-70,W,W2)+flame(20,-34,.8,W,W2)+tip(-76,11,W)+p("M-6.500 -12V-26C-6.500 -31 -2 -33 0 -38C2 -33 6.500 -31 6.500 -26V-12z",N?"#FFE2A0":"#7F9BB0")+both("M-13.500 -12v-20h3.500v20z",W2,W3)
    +both("M-48 -8C-50 -18 -46 -24 -47 -38C-43 -26 -40 -18 -43 -8z",W,W2);
  const clock=both("M-19 0V-4H-15V-8H0V0z",G,G2)+both("M-13 -8C-13 -20 -10 -26 -11 -34H0V-8z",G,G2)+p("M-5 -8V-20C-5 -25 -2 -26 0 -30C2 -26 5 -25 5 -20V-8z",T0)+both("M-15 -34C-13 -37 -13 -39 -15 -41H0V-34z",G,G2)
    +both("M-13 -41V-72H0V-41z",G,G2)+both("M-13 -44C-24 -46 -25 -56 -20 -64C-21 -57 -18 -55 -13 -54zM-13 -56C-19 -59 -20 -66 -16 -73C-16 -67 -15 -65 -12 -64z",G,G2)
    +`<circle cy="-57" r="10.500" fill="${f(G2)}"/><circle cy="-57" r="8.600" fill="${f(N?"#FFF3CF":"#FFFDF5")}"/><path d="M0 -57${hand(hr*Math.PI/6,4.6)}M0 -57${hand(mi*Math.PI/30,7)}" stroke="${f("#10202F")}" stroke-width="1.5" stroke-linecap="round" fill="none"/>`
    +both("M-17 -72C-14 -75 -13 -77 -12 -81H0V-72z",G,G2)+both("M-12 -81C-9 -84 -9 -87 -8 -90H0V-81z",G,G2)+both("M-8 -90C-4 -96 -3 -104 0 -124V-90z",G,G2)+flame(16,-74,.7,G,G2)+flame(11,-83,.6,G,G2);
  const gold=(xi,yi,xo,yo)=>[1,-1].map(k=>`<path transform="scale(${k} 1)" d="M${slope(xi,yi,xo,yo)}" fill="none" stroke="${f(G)}" stroke-width="2.600" stroke-linecap="round"/>`).join("");
  const blue=both("M-46 0V-4H-41V-8H0V0z",W2,W3)+both("M-35 -8V-28H0V-8z",B2,B2)+both("M-33 -8v-15h3.500v15zM-25 -8v-20h3.500v20z",G,G2)
    +step(19,-44,42,-20,B,B2)+gold(19,-44,42,-20)+flame(42,-20,1,G,G2)+step(11,-64,30,-34,B,B2)+gold(11,-64,30,-34)+flame(30,-34,1,G,G2)+step(0,-94,19,-50,B,B2)+gold(0,-94,19,-50)+flame(19,-50,.9,G,G2)+tip(-94,18,G)
    +both("M-17 -8V-36H0V-8z",B,B2)+face(19,-30,-66,B,B2)+gold(0,-66,19,-30)+flame(19,-30,.8,G,G2)+face(11,-33,-52,G,G2)+p("M-6.500 -8V-21C-6.500 -26 -2 -27 0 -31C2 -27 6.500 -26 6.500 -21V-8z",N?"#FFE2A0":"#F7EBC6")+both("M-14 -8v-20h3.500v20z",G,G2)
    +both("M-47 0C-52 -5 -51 -11 -46 -13C-51 -17 -47 -24 -41 -21C-45 -18 -42 -15 -40 -12C-38 -8 -42 -4 -37 0z",B,B2);
  const tree=(x,s)=>p(`M${x-9*s} 0c-3 -${15*s} 2 -${25*s} ${9*s} -${31*s}c${8*s} ${6*s} ${12*s} ${16*s} ${9*s} ${31*s}z`,T0);
  return (lay===undefined?N:lay)?at(0,257,1,tree(388,.8)+tree(545,.7)+tree(688,.75)+tree(812,1)+tree(838,.7))+at(474,257,.82,white)+at(606,258,.86,clock)+at(732,258,.82,blue)
    :at(0,566,1,tree(398,.8)+tree(414,1)+tree(541,.75)+tree(556,.55)+tree(784,.6)+tree(812,1)+tree(838,.75))+at(484,567,.96,white)+at(602,567,1.05,clock)+at(720,562,.92,blue);
}
const CRL=[["0",34,"M0 640V418l70-34 62 20 88-58 70 40 84-66 60 38 74-52 76 46 60-30 96 54 70-44 92 38 78-50 88 52 72-30 60 34v314z"],["1",44,"M0 640V470l96-26 84 18 110-52 86 24 70-34c44-14 82-46 128-92 12-12 26-20 42-22 6 22 2 50 10 78 8 30 30 46 66 60l92 28 96-30 104 34 90-26 126 30v180z"],["1b",44,"M616 286c6 22 2 50 10 78 8 30 30 46 66 60-40-4-66-18-82-44-14-24-10-58 6-94z"],["2",0,"M0 640V512c90-26 170-34 262-14 84 18 150 14 232-10 90-26 176-22 262 4 88 26 162 22 244-2 78-22 140-18 200 0v150z"],["3",0,"M0 640V560c130-24 236-26 350-10 100 14 176 14 270 0 122-18 236-14 330 4 90 16 170 14 250 0v86z"]];
// The same hills behind the daily and weekly pictures (26 Dec 2026): <div id="ccS" data-pm data-vb>, drawn once; the smokier the forecast, the more the ranges fade, as on the front screen.
{const c=document.getElementById("ccS");if(c){const pm=+c.dataset.pm||12,t=pm<=15?pm/15*.1:pm<=35?.1+(pm-15)/20*.2:pm<=55?.3+(pm-35)/20*.25:pm<=125?.55+(pm-55)/70*.3:Math.min(1,.85+(pm-125)/100*.15),low=CRmix("#E9F5F6","#D8BE98",t),f=(c,k)=>CRmix(c,low,Math.min(1,t*k));
 c.style.background=`linear-gradient(${CRmix("#62B4E4","#B99B78",Math.min(1,t*1.15))},${low} 58%)`;
 const B={0:["#7FAEC6",1.35],1:["#3F7C8C",1.05],"1b":["#2F6675",1.05],2:["#27605F",.72],3:["#17434A",.34]};
 c.innerHTML=`<svg viewBox="${c.dataset.vb}" preserveAspectRatio="xMidYMax slice" aria-hidden="true">${CRL.map(([l,y,d])=>`<path transform="translate(0 ${y})" fill="${f(B[l][0],B[l][1])}" d="${d}"/>`).join("")}<path d="M642 547C656 552 654 558 643 564C626 573 622 580 636 588C654 599 640 618 590 640H748C756 620 738 603 706 594C680 587 662 581 666 573C670 565 670 553 652 547Z" fill="${CRmix("#9FD2E6","#CDB791",Math.min(1,t*1.1))}"/><g>${CRtown(x=>CRmix(x,low,t*.62),0)}</g></svg>`}}
{const H=document.documentElement,render0=render;if(H.classList.contains("tiles"))try{
const W={en:{sun:"Sun protection needed",kok:"Arsenic over the limit",made:"Independent, made in Chiang Rai for neighbors and visitors.",free:"Free. No ads. No sign-up.",how:"How this page works",pv:"Previous card",nx:"Next card",cl:"Close",det:["More detail","Less detail"],hill:(a,b)=>`${a} to ${b} at dawn`,cold:n=>`Coldest: ${n}`,sq:"One square per day. Filled = right.",tap:"Tap a tile to open it",pts:(a,b,w)=>`${a} of ${b} test points, ${w}`,top:n=>`Highest: ${n}`,full:"full",bank:"top of the bank",tr:"Can you trust this forecast?"},
 th:{sun:"ควรป้องกันตัวจากแสงแดด",kok:"สารหนูเกินค่ามาตรฐาน",made:"จัดทำโดยอิสระในเชียงราย เพื่อเพื่อนบ้านและผู้มาเยือน",free:"ใช้ฟรี ไม่มีโฆษณา ไม่ต้องสมัครสมาชิก",how:"เกี่ยวกับหน้านี้",pv:"ก่อนหน้า",nx:"ถัดไป",cl:"ปิด",det:["ดูเพิ่มเติม","ย่อ"],hill:(a,b)=>`${a} ถึง ${b} ยามเช้า`,cold:n=>`หนาวที่สุด: ${n}`,sq:"1 ช่องคือ 1 วัน ช่องทึบ = พยากรณ์ถูก",tap:"แตะที่ช่องเพื่อเปิดดู",pts:(a,b,w)=>`${a} จาก ${b} จุดตรวจ ${w}`,top:n=>`สูงสุด: ${n}`,full:"เต็ม",bank:"ขอบตลิ่ง",tr:""}};
// The order of the tiles, and of the arrows inside a card (1 Jan 2027, the owner). In smoke season, 1 Jan to 15 May as everywhere on the page, what the smoke is doing comes right after the
// week: fires, the map by area, the season so far. It changes twice a year and never by the day's weather, so a regular reader finds a card where it was.
const SECS=today.slice(5)<="05-15"?["airSec","outSec","weekSec","fireSec","nbSec","raceSec","uvSec","hillSec","rvSec","wlSec","eqSec","scoreSec"]
  :["airSec","outSec","uvSec","weekSec","rvSec","fireSec","nbSec","wlSec","hillSec","eqSec","raceSec","scoreSec"],HELP=["scaleBox","frSec","aboutBox"];
$("frSec").nextElementSibling.id="aboutBox";
const q=(s,r=document)=>r.querySelector(s),qa=(s,r=document)=>[...r.querySelectorAll(s)];
const tx=(s,r)=>{const e=q(s,r);return e?e.textContent.trim():""},h=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const own=e=>e?[...e.childNodes].filter(n=>n.nodeType===3).map(n=>n.data).join("").trim():"";
const mix=CRmix,town=CRtown;
// The picture, live since 28 Dec 2026. Three things drive it, and nothing else:
// 1. Smoke (as before): the smokier the air, the more each range fades into the haze, farthest first.
// 2. The reader's clock: how high the sun is over Chiang Rai and which side of noon, dusk, night, stars, and the moon's phase.
// 3. The airport's own report, when it is under 3 hours old (D.ap.cov, D.ap.pic): how much cloud, and fog, mist, rain or thunder
//    that it observed at the airfield. Never its trend lines and never a forecast: the picture cannot show rain nobody measured.
//    With no fresh report it shows sky and smoke only.
// The sun and moon keep to a small space low on the right, between the words and the hills: their place is a sketch.
// The moon's shape is its real phase; whether it is up is only roughly worked out.
const sunAt=ms=>{const d=new Date(ms),doy=(Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate())-Date.UTC(d.getUTCFullYear(),0,0))/864e5,la=19.91*Math.PI/180,
  b=2*Math.PI*(doy-81)/364,eot=9.87*Math.sin(2*b)-7.53*Math.cos(b)-1.5*Math.sin(b),dec=-23.44*Math.PI/180*Math.cos(2*Math.PI*(doy+10)/365),
  ha=((((d.getUTCHours()+d.getUTCMinutes()/60+99.83/15+eot/60-12)*15)%360+540)%360)-180;   // degrees from solar noon, minus before it
  return{el:Math.asin(Math.sin(la)*Math.sin(dec)+Math.cos(la)*Math.cos(dec)*Math.cos(ha*Math.PI/180))*180/Math.PI,ha}};
// how well two colours read against each other (the usual contrast ratio; 4.5 is the common floor for small text)
const relL=c=>{const f=i=>{const v=parseInt(c.slice(i,i+2),16)/255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(1)+.7152*f(3)+.0722*f(5)},ctr=(a,b)=>{const x=relL(a),y=relL(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const SKYC=[[560,392,1],[700,378,1.1],[470,404,.8],[640,372,1],[760,398,.9],[330,380,1.1],[900,330,1.3],[180,392,1],[1040,360,1.1],[60,372,.9],[1150,318,1],[250,402,.8],[840,300,.9],[980,318,.9]];   // left of x 790 the clouds stay low, under the words
function sceneOnce(){   // stars, rain streaks: placed once, from a fixed seed, so the picture does not jump from minute to minute
  let sd=11;const r=()=>(sd=sd*16807%2147483647)/2147483647;
  $("sStars").innerHTML=Array.from({length:300},()=>[r()*1200,r()*410,[.8,1,1.3,1.7][Math.floor(r()*4)],.4+r()*.6]).filter(([x,y])=>!(x<790&&(y<345||!FILM))).map(([x,y,k,o])=>`<circle cx="${x.toFixed(0)}" cy="${y.toFixed(0)}" r="${k}" fill="#fff" opacity="${o.toFixed(2)}"/>`).join("");
  // rain: each streak is drawn four times along its own path, 138 apart, and the sheet slides 138 and starts again, so the loop has no seam
  $("sRain").innerHTML=Array.from({length:110},()=>{const x=r()*1290,y=350+r()*138,o=(.3+r()*.5).toFixed(2);return [-1,0,1,2].map(k=>`<line x1="${(x-42*k).toFixed(0)}" y1="${(y+138*k).toFixed(0)}" x2="${(x-42*k-7).toFixed(0)}" y2="${(y+138*k+23).toFixed(0)}" stroke="#DDEBF5" stroke-width="1.600" stroke-linecap="round" opacity="${o}"/>`).join("")}).join("");
  // smoke: soft bands, each drawn four times 1200 apart so the layer wraps round without a gap or a jump as it drifts, on wide screens too (no blur filter: a gradient is cheap on a phone).
  // Each band also rises and falls a little and swells on its own slow beat, so the smoke looks alive instead of sliding on rails.
  const band=(n,y0,y1,rx0,rx1,ry0,ry1)=>Array.from({length:n},(_,i)=>{const x=(i+.2+r()*.6)*1200/n,y=y0+r()*(y1-y0),rx=rx0+r()*(rx1-rx0),ry=ry0+r()*(ry1-ry0),o=(.55+r()*.4).toFixed(2);return `<g style="--bd:${(7+r()*6).toFixed(1)}s;--bl:-${(r()*12).toFixed(1)}s;--by:${(5+r()*6).toFixed(1)}px">`+[-2400,-1200,0,1200].map(dx=>`<ellipse cx="${(x+dx).toFixed(0)}" cy="${y.toFixed(0)}" rx="${rx.toFixed(0)}" ry="${ry.toFixed(0)}" fill="url(#sSmokeG)" opacity="${o}"/>`).join("")+"</g>"}).join("");
  $("sSmokeA").innerHTML=band(7,452,566,170,300,15,28)+band(8,462,558,55,120,6,11);   // wide bands, and small wisps whose passing across the spires is what the eye catches
  $("sSmokeB").innerHTML=band(6,486,600,250,400,26,44);
}
function scene(pm,when){
  const now=when||Date.now(),cl=x=>Math.max(0,Math.min(1,x)),at=(id,k,v)=>$(id).setAttribute(k,v);if(!$("sStars").firstChild)sceneOnce();
  const t=pm<=15?pm/15*.1:pm<=35?.1+(pm-15)/20*.2:pm<=55?.3+(pm-35)/20*.25:pm<=125?.55+(pm-55)/70*.3:Math.min(1,.85+(pm-125)/100*.15);
  const age=D.ap&&D.ap.at?(now-Date.parse(D.ap.at))/36e5:99,ap=age<3&&age>-1?D.ap:null,pic=ap&&ap.pic||null,wet=pic==="rain"||pic==="storm",thun=pic==="storm"||pic==="thunder",cov=thun?4:ap&&ap.cov!=null?ap.cov:0;
  const sun=sunAt(now),g=pic==="storm"?.9:pic==="rain"?.75:pic==="thunder"?.7:cov>=4?.6:cov===3?.35:0,fg=pic==="fog"?1:pic==="mist"?.45:0,dk=cl((2-sun.el)/12),tw=cl(1-Math.abs(sun.el+2)/9)*(1-g)*(1-fg*.6);
  // Bad air made visible (29 Dec 2026). Nothing changes below the red level (55.5). s1 runs through red, s2 through purple (from 125.5), s3 into hazardous (from 225.5);
  // sm is the smoke coming in over the first twenty micrograms. The picture follows the PM2.5 value, not a scale's name, so both scales show the same smoke.
  const s1=cl((pm-55.4)/70),s2=cl((pm-125.4)/100),s3=cl((pm-225.4)/75),sm=cl((pm-55.4)/20);
  const low0=mix(mix(mix("#E9F5F6","#D8BE98",t),"#CDB592",s2*.6),"#C4AB8A",s3*.6);let top=mix("#62B4E4","#B99B78",Math.min(1,t*1.15)),low=low0;   // the sky stays light enough by day to carry dark words; the weight comes from the smoke below
  top=mix(top,FILM?(thun?"#4E5B67":"#8794A0"):thun?"#94A1AC":"#A6B4BF",g);/* lighter since 2 Jan 2027: with the darker grey the words turned white and a rainy morning looked like night */low=mix(low,"#C3CCD2",g);top=mix(top,"#B9C3C9",fg*.55);low=mix(low,"#DCE3E6",fg*.5);
  top=mix(top,"#5B6FA3",tw*.5);low=mix(low,"#F5A76C",tw*.9);top=mix(top,"#0A1730",dk);low=mix(low,t>.5?"#3B3440":"#22395C",dk);
  const s=$("top2").style,fin=c=>mix(mix(c,"#6B7780",g*.3),"#0D1B2E",dk*.72),night=dk>.6;s.setProperty("--s1",top);s.setProperty("--s2",low);
  // the words: dark on a sky that carries them; otherwise light, with just enough shade behind them to read well
  const lite=Math.min(ctr("#10202F",top),ctr("#10202F",low))<6;let scr=0;if(lite)while(scr<.85&&Math.min(ctr("#F2F6F8",mix(top,"#081226",scr)),ctr("#F2F6F8",mix(low,"#081226",scr)))<7)scr+=.05;
  $("top2").classList.toggle("nite",lite);s.setProperty("--scr",scr.toFixed(2));
  const B={0:["#7FAEC6",1.35],1:["#3F7C8C",1.05],"1b":["#2F6675",1.05],2:["#27605F",.72],3:["#17434A",.34]};
  // when the airport cannot see far (rain, mist, haze), the ranges fade into the sky too, farthest first, so the picture agrees with "Mountains hazy" and "hidden"
  const vz=ap&&ap.vis!=null&&ap.vis<10000?(ap.vis<5000?.7:.4):0,VZ={0:1,1:.7,"1b":.7,2:.4,3:.15},HZ={0:1,1:.9,"1b":.9,2:.7,3:.35};   // HZ: the same for thick smoke, so the ranges go at night too, where the sky behind them is not the haze's colour
  qa("#scene [data-l]").forEach(e=>{const[b,k]=B[e.dataset.l];e.setAttribute("fill",mix(fin(mix(b,low0,Math.min(1,t*k*(1+s2*.5+s3*1.2)))),low,Math.max(vz*VZ[e.dataset.l],Math.min(1,(s2*.7+s3*.9)*HZ[e.dataset.l]))))});   // purple leaves only the nearest ridge, hazardous none
  $("sTown").innerHTML=town(c=>mix(mix(mix(mix(c,low0,Math.min(.92,t*.62+s1*.08+s2*.14)),mix(low0,"#5E5145",.3),s2*.3+s3*.5),"#6B7780",g*.25),"#0D1B2E",dk*(night?.28:.6)),night?1:0,0);   /* the temples dim through red and purple and are outlines in hazardous */at("sRiv","fill",fin(mix("#9FD2E6","#CDB791",Math.min(1,t*1.1))));
  // The windsock (28 Dec 2026), drawn only with a fresh airport report. It fills out with the wind (a gust counts) and is straight out from
  // about 28 km/h, as a real one is. It points downwind as if the picture looks north: wind from the west blows it to the right.
  // With no direction (calm, or changing) it hangs on the right. In any wind it flutters, faster as the wind rises, and its tail flicks; in a calm it is still.
  const wsp=ap&&ap.wind!=null?Math.max(ap.wind,ap.gust||0):null,wl=wsp==null?-1:wsp<2?0:wsp<12?1:wsp<28?2:wsp<45?3:4,wsd=ap&&ap.wdir!=null&&Math.sin(ap.wdir*Math.PI/180)>0?-1:1,sf=c=>mix(mix(mix(c,low0,t*.62),"#6B7780",g*.25),"#0D1B2E",dk*.6);
  const sk=wl<0?"":`<path d="M556 566V449h2.500V566z" fill="${sf("#56666E")}"/><g class="w"><g transform="translate(557 452) scale(${wsd} 1) rotate(${[82,52,28,12,4][wl]})">${[0,1,2,3,4].map(i=>`${i===3?'<g class="t">':""}<path d="M${i*7} ${-6.5+i*.75}L${i*7+7.300} ${-6.5+(i+1)*.75}V${6.5-(i+1)*.75}L${i*7} ${6.5-i*.75}z" fill="${sf(i%2?"#FFFFFF":"#F26B2A")}"/>`).join("")}</g></g></g>`;if($("sSock").dataset.k!==sk){$("sSock").innerHTML=sk;$("sSock").dataset.k=sk}$("sSock").classList.toggle("on",wl>0);   // redrawn only when it changes, so the flutter does not start again every minute
  if(wl>0){$("sSock").style.setProperty("--wd",[0,3.2,2,1.1,.55][wl]+"s");$("sSock").style.setProperty("--wa",[0,3,4,4.5,3][wl]+"deg")}   // the stronger the wind, the faster it flutters; the tail flicks more than the mouth
  // the sun: left of its small arc before noon, right after, higher at midday; it dims behind cloud, fog and smoke and sets behind the hills
  const sx=702+Math.max(-1,Math.min(1,sun.ha/90))*43,sy=Math.max(352,410-sun.el/50*70),so=cl((sun.el+3)/6)*(1-g*.9)*(1-fg*.85),sc=mix(mix(mix(mix("#FFF6D8","#F0A24E",t),"#F6A45C",tw*.6),"#E0702E",s2*.8),"#C23B28",s3*.8);   // a dull orange disc in smoke, deep orange in purple, dim red in hazardous
  for(const id of ["sSun","sGlow"]){at(id,"cx",sx.toFixed(0));at(id,"cy",sy.toFixed(0));at(id,"fill",sc)}at("sSun","opacity",(so*(1-.45*cl((t-.74)/.1))*(1-s3*.25)).toFixed(2));at("sGlow","opacity",(so*.25*(1-s1*.5)*(1-s2*.7)).toFixed(2));
  // the moon: 0 new, .5 full; lit on the right while it grows. It trails the sun by its phase, which says roughly whether it is up.
  const ph=(((now/1000-947182440)/86400)%29.530588+29.530588)%29.530588/29.530588,k=Math.cos(2*Math.PI*ph),wax=ph<.5,mr=19,mx=738,my=368,up=sunAt(now-ph*24.84*36e5).el>-2;
  at("sMoon","d",`M${mx} ${my-mr}A${mr} ${mr} 0 0 ${wax?1:0} ${mx} ${my+mr}A${(Math.abs(k)*mr).toFixed(1)} ${mr} 0 0 ${(k>0)!==wax?1:0} ${mx} ${my-mr}z`);
  at("sMoon","opacity",(up?cl((dk-.5)*2)*cl(1-g*1.4)*(1-fg*.9)*(1-t*.6)*(1-s2*.6)*(1-s3):0).toFixed(2));
  at("sStars","opacity",(cl((dk-.4)*1.7)*(1-g)*(1-fg)*(1-cov/5)*(1-t)*(1-s1)).toFixed(2));
  const n=[0,3,6,10,14][cov]+(wet?3:0),cld=j0=>[-1200,0,1200].map(dx=>SKYC.map(([x,y,z],j)=>j%2===j0&&j<n?`<g transform="translate(${x+dx} ${y}) scale(${z})"><ellipse rx="46" ry="15"/><ellipse cx="-20" cy="-9" rx="22" ry="14"/><ellipse cx="12" cy="-14" rx="26" ry="17"/><ellipse cx="38" cy="-4" rx="18" ry="11"/></g>`:"").join("")).join("");
  // The clouds drift the way the windsock points, faster as the wind rises, and are still in a calm. Each is drawn three times, 1200 apart,
  // so the sky wraps round without a gap. A sketch: real clouds ride the wind high up, which is not the airport's wind at the ground.
  for(const[id,j0]of [["sCloudHi",0],["sCloudLo",1]]){const e=$(id),k=n+"|"+j0;if(e.dataset.k!==k){e.innerHTML=cld(j0);e.dataset.k=k}at(id,"fill",fin(mix(wet||thun?"#6E7B86":"#FFFFFF",mix(low0,"#7F6E5A",.3),Math.min(.9,s1*.45+s2*.3+s3*.15))));at(id,"opacity",(night?.55:.92)*(1-.25*s2-.25*s3));   // in smoke a cloud takes the haze's tint and thins, so no clean white cloud sits in brown air
    e.classList.toggle("dr",wl>0);if(wl>0){e.style.setProperty("--cd",[0,780,520,330,200][wl]+"s");e.style.setProperty("--cx",wsd*1200+"px")}}
  // fog and mist as the airport names them; with no weather word at all, a short view in clean air is drawn as thin mist
  const fog=pic==="fog"?.92:pic==="mist"?.5:ap&&ap.vis!=null&&ap.vis<3000&&!ap.wx&&t<.3?.4:0;at("sFog1","opacity",fog);at("sFog2","opacity",(fog*.55).toFixed(2));qa("#sFogG stop").forEach(e=>e.setAttribute("stop-color",mix("#FFFFFF","#32445C",dk*.8)));
  // the smoke itself: bands from red, a second layer from purple, a veil towards hazardous; thinner in rain, which is washing it out
  {const wk=wet?.5:1,nt=(c,k)=>mix(c,"#0D1B2E",dk*k),smb=nt(mix(low0,"#7F6E5A",.44+.1*s2),.36),smv=nt(low0,.55);   // by day the bands are a shade darker than the haze behind them, by night a shade lighter than the dark, so their drift can be seen; the veil is the haze's own colour
   qa("#sSmokeG stop").forEach(e=>e.setAttribute("stop-color",smb));qa("#sSmokeVG stop").forEach(e=>e.setAttribute("stop-color",smv));
   at("sSmokeA","opacity",(sm*(.72+.14*s1+.1*s2)*wk).toFixed(2));at("sSmokeB","opacity",((s2*.75+s3*.15)*wk).toFixed(2));at("sSmokeV","opacity",((s2*.3+s3*.55)*wk).toFixed(2));
   $("sSmokeA").classList.toggle("on",sm>0);$("sSmokeB").classList.toggle("on",s2>0)}
  scene.x={dk,t,low};   // for the weather picture (wpic)
  at("sRain","opacity",pic==="storm"?.95:pic==="rain"?.7:0);$("sRain").classList.toggle("on",wet);$("sRain").classList.toggle("st",pic==="storm");
}
const pic=(id,vb,keep,all)=>{let s=$(id);if(s&&s.tagName.toLowerCase()!=="svg")s=q("svg",s);if(!s)return"";const c=s.cloneNode(true);c.removeAttribute("id");qa("text,title,.fsel",c).forEach(e=>{if(!(keep&&e.tagName==="text"&&keep.test(e.textContent.trim())))e.remove()});qa("[tabindex]",c).forEach(e=>e.removeAttribute("tabindex"));if(vb)c.setAttribute("viewBox",vb);c.setAttribute("preserveAspectRatio",all?"xMidYMid meet":"xMidYMid slice");qa(".p.o1,.p.o2",c).forEach(e=>e.setAttribute("r","22"));c.setAttribute("aria-hidden","true");return `<span class="m${all?" all":""}">${c.outerHTML}</span>`};
// what waits behind "More detail" in each card
const XTRA={rvSec:"#kgRead,#kgHead,#kgSub,#kgRounds,#kgNote,#kgTab,.in,.panel>svg",fireSec:"#sFire,#satCap,.windline~details,#fMore",nbSec:"#sNb,#nbWhy,#nbMore,#nbSt,#capNb",wlSec:"#sWl,#wlMore,#wlCap,#cSec,#wmHead,#wmRead",eqSec:"#sEq,#eqSat,#capEq,#eqList~details",raceSec:"#sRace,#rcDay,#rcMore,#capRace,#yNotes,#capYear,#fyMore,#capFy",scoreSec:"#sScore,.scw,details,.cap",hillSec:"#sHill",uvSec:"#sUv,#uvline,#uvb,#capUv",outSec:"#outLead .ost,#outLg,#capOut,#outNote",frSec:"#freshNote,#fresh small:not(.lt)",aboutBox:"#about .mo",scaleBox:"#scaleNote li:nth-child(2),#scaleNote li:nth-child(n+4)"};   // the three help cards since 27 Dec 2026: they open without a scroll, so a swipe closes them
function tighten(k){qa(".wrap .xtra").forEach(e=>e.classList.remove("xtra"));if(k&&XTRA[k])qa(XTRA[k],$(k)).forEach(e=>e.classList.add("xtra"));
  // second tabs that carry a longer list keep only its first line in view
  const two=s=>{const b=q(s+" button:nth-of-type(2)");return b&&b.getAttribute("aria-pressed")==="true"};
  if(k==="eqSec"&&two("#eqSeg"))qa("#eqList li:nth-child(n+2)").forEach(e=>e.classList.add("xtra"));
  if(k==="rvSec"&&two("#rvS"))qa("#rAdv li:nth-child(n+2),#tapCap,#tapViz .tt").forEach(e=>e.classList.add("xtra"));
  // the "Data:" line waits under More detail, unless something is late
  if(k&&$(k)&&k!=="airSec"){const a=$("age-"+k);if(a&&!a.classList.contains("is-late"))a.classList.add("xtra")}
  document.body.classList.toggle("tight",!more);
  const n=$("nextCard");n.hidden=!(k&&XTRA[k]);n.textContent=W[lang].det[more?1:0];fit(k);
  // Best time outside has two tabs (1 Jan 2027, the owner): when (today, tomorrow, the colour key) and where (the map and its places). On a phone too short for all of it without a
  // scroll, tomorrow's training lines wait behind "More detail" first, then tomorrow's second row, the line under the title, the line under the key, tomorrow's first row, the key, and last tomorrow itself.
  // The key goes late: three rows without it were guesswork to all three outside readers. Under "where" the list of places gives way to a line of names.
  // Sun and your skin on a short phone: the note waits behind "More detail" first, then the motorbike row, then the colour key, then the minutes' explanation, then the row for putting it on again
  if(k==="uvSec"&&!more&&innerWidth<760){const ok=()=>document.body.classList.contains("fits");for(const s of ["#uvNote","#uvRows>div:last-child","#uvDay .uk","#uvMin span","#uvRows>div:nth-child(2)"]){if(ok())break;qa(s,$(k)).forEach(e=>e.classList.add("xtra"));fit(k)}}
  if(k==="outSec"){if(!more&&innerWidth>=760){const w=q(".wrap");if(w.scrollHeight-w.clientHeight>1)qa("#outD2 .o1+.o2",$(k)).forEach(x=>x.classList.add("xtra"))}   // a low desktop window: tomorrow's training lines wait, so the button under the card is not cut off
    if(!more&&innerWidth<760){const ok=()=>document.body.classList.contains("fits"),off=s=>qa(s,$(k)).forEach(e=>e.classList.add("xtra"));if(!$("outW").hidden){if(!ok()){off("#outList");$("outLg").classList.remove("xtra");fit(k)}}else for(const e of ["#outD2 .o1+.o2","#outD2 .orow~.orow","#sOut","#outKey small","#outD2 .orow","#outKey","#outD2"]){if(ok())break;off(e);fit(k)}}
    if(OUT&&OUT.tip)OUT.tip(null)}}
// The spot on the first screen (31 Dec 2026, the owner): one place for news from the cards below, and a tap opens that card. Nothing most days. At most two marks, almost no words.
// Fires: in smoke season (1 Jan to 15 May), every fire on the map: 150 one flame, 500 two, 1,500 three (the steps of the record check of 30 Dec 2026); under 150 nothing.
// Sun: only hours of UV 8 and up, from two hours before them until they end. Alone a mark carries its words; two together keep one word each (the readers of 31 Dec took bare hours for an air window).
function spot(T,full){if(typeof SUN==="undefined")return "";const md=today.slice(5),seas=md>="01-01"&&md<="05-15"||/[?&]fires=1/.test(location.search),n=seas&&FIREALL!=null&&!$("fireSec").hidden?FIREALL:0,fn=n<150?0:n<500?1:n<1500?2:3;
  const r=SUN&&SUN.td&&SUN.red&&!$("uvSec").hidden&&hour>=SUN.red[0]-2&&hour<SUN.red[1]?[pad(SUN.red[0])+":00",pad(SUN.red[1])+":00"]:null;if(!fn&&!r)return "";
  const two=fn&&r&&!full,FL='<path d="M12.4 2.2c.6 3.6 4.9 5.6 4.9 10.6a5.3 5.3 0 0 1-10.6 0c0-2 .9-3.3 2.1-4.4.1 1.9.9 3 2 3.2-.3-3.7-.7-6.2 1.6-9.4z"/>',col=["","#F6CE2E","#F0731C","#E5484D"][fn],ns=n.toLocaleString("en-US"),ch='<i class="ch" aria-hidden="true">›</i>';
  const st=r?(two?(hour<SUN.red[0]?T.uvStrF(r[0]):T.uvStrU(r[1])):T.uvStr(r[0],r[1])):"";   // beside the fires the sun says only what comes next: from when, or until when
  const f=fn?`<button type="button" class="sp" data-go="fireSec" aria-haspopup="dialog" aria-label="${h(T.fRegN(ns))}"><span class="fls" aria-hidden="true">${[0,1,2].map(i=>`<svg viewBox="0 0 24 24" fill="${i<fn?col:"none"}" stroke="${i<fn?"#10202F":"rgba(16,32,47,.28)"}" stroke-width="1.5" stroke-linejoin="round">${FL}</svg>`).join("")}</span><span class="num">${h(two?T.fN(ns):T.fRegN(ns))}</span>${two?"":ch}</button>`:"";
  const s=r?`<button type="button" class="sp" data-go="uvSec" aria-haspopup="dialog" aria-label="${h(T.uvStr(r[0],r[1]))}"><svg class="sn" viewBox="0 0 24 24" aria-hidden="true" stroke="#10202F" stroke-width="1.5" stroke-linecap="round"><circle cx="12" cy="12" r="4.6" fill="#E5484D"/><path d="M12 2.6v2.6M12 18.8v2.6M2.6 12h2.6M18.8 12h2.6M5.4 5.4l1.8 1.8M16.8 16.8l1.8 1.8M5.4 18.6l1.8-1.8M16.8 7.2l1.8-1.8" fill="none"/></svg><span class="num">${h(st)}</span>${ch}</button>`:"";
  return `<span class="opill spot${two?" two":""}">${f}${s}</span>`}
// phones: shrink the card a little until nothing scrolls. When it fits, a swipe in any direction closes it
function fit(k){
  const s=q(".wrap"),b=document.body,p=k&&q(".panel,#fresh,#about",$(k));/* never the heading: shrunk, it slipped under the bar */qa(".wrap .panel,.wrap>details,#fresh,#about").forEach(e=>{e.style.transform=e.style.width=e.style.marginBottom=e.style.transformOrigin=""});b.classList.remove("fits");
  if(!k)return;mapText(k);if(innerWidth>=760)return;const over=()=>s.scrollHeight-s.clientHeight;
  if(p&&!more&&innerHeight>=480)for(let z=1;over()>0&&z>.8;){z-=.02;p.style.transformOrigin="0 0";p.style.width=100/z+"%";p.style.transform=`scale(${z})`;p.style.marginBottom="0px";const H=p.offsetHeight;p.style.marginBottom=-(H*(1-z))+"px"}
  b.classList.toggle("fits",over()<=1)}
// names and numbers on the maps are never drawn smaller than 11 px; a landmark that would cover something steps aside
function mapText(k){
  const s=k==="nbSec"?q("#nbMap svg"):k==="rvSec"?q("#kin svg")||($("kin").tagName==="svg"?$("kin"):null):null;if(!s)return;const m=s.getScreenCTM(),z=m&&m.a;if(!z)return;
  const T1=qa("text",s);T1.forEach(e=>{e.style.display="";const f=parseFloat(getComputedStyle(e).fontSize)*z;if(f<11)e.style.setProperty("font-size",11/z+"px","important")});
  // a name made bigger by the line above can stick out of the map's side: it is moved back in (30 Dec 2026; 'Ruammit elephant village' lost 2 px of its R at 360 px)
  const sr=s.getBoundingClientRect();T1.forEach(e=>{if(e.dataset.nx){e.removeAttribute("transform");delete e.dataset.nx}if(e.hasAttribute("transform"))return;
    const t=e.getBoundingClientRect(),d=!t.width?0:t.left<sr.left+2?sr.left+2-t.left:t.right>sr.right-2?sr.right-2-t.right:0;if(Math.abs(d)>.5){e.setAttribute("transform",`translate(${d/z} 0)`);e.dataset.nx=1}});
  if(k==="nbSec"){const box=[],hit=(a,b)=>a.x<b.x+b.width&&b.x<a.x+a.width&&a.y<b.y+b.height&&b.y<a.y+a.height;
    T1.sort((a,b)=>!!a.closest(".nblm")-!!b.closest(".nblm")).forEach(e=>{const b=e.getBBox();if(box.some(o=>hit(o,b)))e.style.display="none";else box.push(b)})}}
// five hill spots, each peak drawn to its real height; Phu Chi Fa keeps its cliff
function hills(big,X0){
  const s=big?D.hills.spots:(()=>{const a=D.hills.spots,c=a.slice().sort((x,y)=>x.t-y.t)[0],p=a.filter(z=>/Phu Chi Fa|Doi Tung/.test(z.en)&&z!==c);return a.filter(z=>z===c||p.includes(z)).slice(0,3)})(),X=big?(innerWidth>=760?1040:330):X0||220,H=big?(innerWidth>=760?(innerHeight<820?130:155):92):112,b=H,n=s.length,st=X/n,deg=c=>Math.round(unit==="f"?c*9/5+32:c)+"°";
  const pk=s.map((q0,i)=>{const x=st*(i+.5),y=b-(q0.elev/1550)*(b-(big?24:38)),w=st*.86;
    const d=/Phu Chi/.test(q0.en)?`M${x-w} ${b}C${x-w*.5} ${b-8} ${x-w*.25} ${y+16} ${x+4} ${y}c3 9 1 18 6 27 5 10 14 ${(b-y-27)*.7} ${w-10} ${b-y-27}z`:`M${x-w} ${b}L${x-w*.42} ${y+(b-y)*.46}L${x-w*.2} ${y+(b-y)*.36}L${x} ${y}L${x+w*.22} ${y+(b-y)*.34}L${x+w*.46} ${y+(b-y)*.5}L${x+w} ${b}z`;
    return{d,x,y,s:q0}});
  const C=["#3F7C8C","#5C93A3","#2F6675","#4B8796","#27605F"];
  return `<svg class="hv" viewBox="0 0 ${X} ${H}" ${big?"":`data-x="${X}" preserveAspectRatio="xMidYMax slice"`} role="img" aria-label="${h(s.map(z=>z[lang]+" "+deg(z.t)).join(", "))}"><defs><linearGradient id="dw${big?1:0}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8FBBD6"/><stop offset="1" stop-color="#F6D2A2"/></linearGradient></defs><rect width="${X}" height="${b}" fill="url(#dw${big?1:0})"/><circle cx="${X*.8}" cy="${b-34}" r="13" fill="#FFF0C2"/>${pk.map((p,i)=>`<path d="${p.d}" fill="${C[i%5]}"/>`).reverse().join("")}<g text-anchor="middle" font-weight="600" fill="#10202F" font-size="${big?15:14}">${pk.map(p=>`<text x="${p.x+(/Phu Chi/.test(p.s.en)?2:0)}" y="${p.y-6}">${deg(p.s.t)}</text>`).join("")}</g>${big?"":`<g text-anchor="middle" fill="#fff">${pk.map(p=>{const w=p.s[lang].split(" "),two=w.length>2?[w.slice(0,2).join(" "),w.slice(2).join(" ")]:[p.s[lang]];return two.map((x,i)=>`<text class="nm" x="${p.x}" y="${H-(two.length-i)*15+8}">${h(x)}</text>`).join("")}).join("")}</g>`}</svg>`}
// one update time for the whole page above the tiles (27 Dec 2026). A tile names its own time only when a source behind it is past its limit;
// Fires always names the newest fire seen, since the satellites pass only a few times a day. Same words as the How fresh list.
function tileAges(){const T=L[lang],F=D.fresh||{},now=Date.now(),up=s=>s.charAt(0).toUpperCase()+s.slice(1),bk=ms=>new Date(ms+252e5).toISOString(),
  tm=ms=>(bk(ms).slice(0,10)===bk(now).slice(0,10)?"":new Date(ms).toLocaleDateString(lang==="th"?"th-TH":"en-GB",{day:"numeric",month:"short",timeZone:"Asia/Bangkok"})+" ")+bk(ms).slice(11,16)+(lang==="th"?" น.":"");
  $("hint").textContent=T.updPg+" "+tm(Date.parse(D.gen))+" · "+W[lang].tap;   // "Updated 07:08" under a reading of 05:00 to 06:00 made the number look newer (morning walk-through, 31 Dec 2026)
  qa("#tiles2 .ta").forEach(e=>e.remove());
  const put=(k,x)=>{const b=q(`#tiles2 [data-go="${k}"]`);if(!b)return;const e=document.createElement("small");e.className="ta";e.textContent=x;(q("small",b)||q("strong",b)||q("h3",b)).after(e)};
  Object.entries({airSec:["obs","fc"],weekSec:["fc"],nbSec:["nb"],wlSec:["wl"],hillSec:["hills"]}).forEach(([k,a])=>{const o=a.filter(x=>F[x]&&F[x][0]&&F[x][1]&&(now-Date.parse(F[x][0]))/6e4>F[x][1]).map(x=>Date.parse(F[x][0])+(x==="obs"?36e5:0));if(o.length)put(k,up(T.frLate)+": "+tm(Math.min(...o)))});
  if(D.fire.stale)put("fireSec",up(T.ageFireQ)+" "+tm(Date.parse(D.fire.stale)));else if(F.fire&&F.fire[0])put("fireSec",up(T.frFireAt(tm(Date.parse(F.fire[0])))))   /* no fire list for over 12 hours: the tile says when NASA last answered, not when the last fire in an old list was seen */}
setInterval(()=>{try{tileAges()}catch(e){}},6e4);
// Play the forecast (28 Dec 2026): a button at the top of the front screen's lines runs the front picture through the hours ahead, like the time-lapse of a weather app,
// then glides back to now. It is only a picture of the forecast the page already gives: the hourly air forecast for the number and the haze,
// Open-Meteo's hourly temperature, cloud, weather code and chance of rain for the sky. Rain is drawn from 50%, where the page says "Rain likely".
// It always runs the next 24 hours, one step an hour. The windsock is a measurement, so it is not drawn. A second tap stops it.
let FCP=null;
const bandS=(T,l)=>(T.bandS&&T.bandS[T.band[l]])||T.band[l];   // the short name of a level, for the badge beside the big number
// The air clock's face: twelve marks and one hand. The hand's angle (--ha) is set on the circle itself, outside the written block, so a new minute does not rewrite the front screen.
const DIAL=`<svg viewBox="0 0 120 120" aria-hidden="true"><circle class="fa" cx="60" cy="60" r="54"/><g class="tk">${Array.from({length:12},(_,i)=>{const a=i*Math.PI/6,s=Math.sin(a),c=-Math.cos(a),r=i%3?46.5:45;return `<line x1="${(60+r*s).toFixed(1)}" y1="${(60+r*c).toFixed(1)}" x2="${(60+49.5*s).toFixed(1)}" y2="${(60+49.5*c).toFixed(1)}" stroke-width="${i%3?1.3:2.2}"/>`}).join("")}</g><g class="hd"><line x1="60" y1="15" x2="60" y2="7"/><circle cx="60" cy="6" r="5"/></g></svg>`,
  dialK=s=>[.46,.46,.46,.36,.27,.23,.2,.17][Math.min(7,String(s).length)],   // the number's size in the circle, by how many characters it has
  dialD=t=>((t+252e5)/36e5*30)%360,
  dialA=(t,to,g)=>{const e=$("dial");if(!e)return;let a=dialD(t);if(to!=null)a+=(((dialD(to)-a+540)%360)-180)*g;e.style.setProperty("--ha",a.toFixed(2)+"deg")};   // with to and g: part of the way from t to another time, by the shorter way round   // the hand, on a 12-hour face, Chiang Rai time
const FCI=['<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 0l9 5-9 5z"/></svg>','<svg viewBox="0 0 10 10" aria-hidden="true"><path d="M1 1h8v8H1z"/></svg>'],
  fcDay=t=>{const d=new Date(t+252e5).toISOString().slice(0,10);return d===today?"":wd(d,{weekday:"short"})+" "},   // past midnight the time carries its day: 'Tue 08:38'
  fcKey=t=>new Date(Math.floor((t+252e5)/36e5)*36e5).toISOString().slice(0,13)+":00",
  // Always the next 24 hours, from the hour we are in, one step for each hour (28 Dec 2026): the forecast is hourly, so the time and the numbers
  // step by the hour and are the forecast's own values, while the picture glides between the hours. It stops at the first hour the forecast lacks.
  fcSpan=()=>{if(/[?&](og|card)=/.test(location.search)||matchMedia("(prefers-reduced-motion: reduce)").matches)return null;
    const t0=Math.floor(Date.now()/36e5)*36e5;let n=0;
    while(n<24&&AQ[fcKey(t0+(n+1)*36e5)]!=null&&WX[fcKey(t0+(n+1)*36e5)])n++;
    return n>=2&&AQ[fcKey(t0)]!=null&&WX[fcKey(t0)]?[t0,t0+n*36e5]:null};
// The highlights of the next 24 hours (29 Dec 2026): at most three hours where the playback slows down and a caption says why. All from the page's own
// hourly numbers and its own rules, and a caption is left out rather than stretched:
//  rain   - the first hour the picture draws rain after a dry one (chance 50% or more with a rain code). A thunderstorm anywhere later in the window is named.
//           "Dry again" only when no later hour is wet and the next hour's chance is known and under 30%. Rain already falling at the start has no caption.
//  air    - when it is orange or worse already, the first hour it is a level worse; otherwise, on a day that reaches the red level of the scale in use, the first red
//           hour after a cleaner one; otherwise the first orange hour after a cleaner one. Red and worse go on a card in the level's colour. With its peak.
//  clean  - the cleanest three hours that start after this hour and between 06:00 and 17:00 (the limits of the idle line "Cleanest air"), and only if that very window is dry,
//           is not beside another highlight, and some hour of the 24 is a level worse. Nor if it holds sun or heat to stay out of (HARD): the outdoors card would name other hours. If the cleanest window fails a test there is no such caption.
// Times past midnight carry their day, as the top line does. A calm day has none and plays as before. The last hour is never one: the playback ends there.
function fcHL(t0,n){
  const T=L[lang],A=[],W=[],dt=i=>fcDay(t0+i*36e5)+fcKey(t0+i*36e5).slice(11,16)+(lang==="th"?" น.":""),hr=i=>+fcKey(t0+i*36e5).slice(11,13),wet=w=>(w.p||0)>=50&&w.c>=51,bad=scale==="us"?2:3,red=bad+1,num=v=>uL()+" ~"+pmV(v),cap=s=>s.charAt(0).toUpperCase()+s.slice(1),o=[];
  for(let i=0;i<=n;i++){A.push(AQ[fcKey(t0+i*36e5)]);W.push(WX[fcKey(t0+i*36e5)])}
  const r=W.findIndex((w,i)=>i>0&&i<n&&wet(w)&&!wet(W[i-1]));let rain=null;
  if(r>0){let e=r;while(e<n&&wet(W[e+1]))e++;const st=W.findIndex((w,i)=>i>=r&&wet(w)&&w.c>=95),top=Math.round(Math.max(...W.slice(r,e+1).map(w=>w.p||0))),dry=e<n&&!W.slice(e+1).some(wet)&&W[e+1].p!=null&&W[e+1].p<30;
    rain={h:r,c:"#5AA9E6",b:dt(r)+" · "+T.hlRain,s:[st>r?T.sky.storm+" ~"+dt(st):st===r?T.sky.storm:cap(T.fcRain(top)),dry?T.hlDry(dt(e+1)):""].filter(Boolean).join(" · ")};o.push(rain)}
  let s=lvl(A[0])>=bad?A.findIndex((v,i)=>i>0&&i<n&&lvl(v)>lvl(A[0])):-1;   // already bad now: the first hour it is a level worse comes first, so a later dip and return cannot hide the worst hours
  if(s<0)s=A.findIndex((v,i)=>i>0&&i<n&&lvl(v)>=red&&lvl(A[i-1])<red);   // a day that reaches red: the first red hour, on a card in that colour
  if(s<0)s=A.findIndex((v,i)=>i>0&&i<n&&lvl(v)>=bad&&lvl(A[i-1])<bad);
  if(s>0){let pk=s;for(let i=s;i<=n;i++)if(A[i]>A[pk])pk=i;
    const air={h:s,c:`var(--q${lvl(A[s])})`,bad:lvl(A[s])>=red,ct:DK(lvl(A[s]))?"#fff":"#10202F",b:dt(s)+" · "+bandS(T,lvl(A[s])),s:pk>s?T.hlPeak(dt(pk))+": "+(lvl(A[pk])>lvl(A[s])?T.band[lvl(A[pk])]+", ":"")+num(A[pk]):num(A[s])};
    if(rain&&rain.h===s){rain.c=air.c;rain.bad=air.bad;rain.ct=air.ct;rain.s=[rain.s.split(" · ")[0],bandS(T,lvl(A[s]))+", "+num(A[pk])].join(" · ")}else o.push(air)}   // both in one hour: one caption says both
  let best=-1,bm=1e9;for(let i=1;i+3<=n;i++){if(hr(i)<6||hr(i)>17)continue;const m=(A[i]+A[i+1]+A[i+2])/3;if(m<bm){bm=m;best=i}}
  if(best>0&&best+1<n&&![0,1,2].some(i=>HARD(fcKey(t0+(best+i)*36e5)))&&![W[best],W[best+1],W[best+2]].some(wet)&&!o.some(x=>Math.abs(best+1-x.h)<2)&&lvl(bm)<Math.max(...A.map(lvl)))
    o.push({h:best+1,c:`var(--q${lvl(bm)})`,b:fcDay(t0+best*36e5)+fcKey(t0+best*36e5).slice(11,16)+"–"+fcKey(t0+(best+3)*36e5).slice(11,16)+(lang==="th"?" น.":"")+" · "+T.hlClean,s:T.band[lvl(bm)]+", "+num(bm)});
  const hs={};o.sort((a,b)=>a.h-b.h).slice(0,3).forEach(x=>{if(!hs[x.h])hs[x.h]=x});return hs}
function fcDraw(t,words){
  const k=fcKey(t),k2=fcKey(t+36e5),f=((t+252e5)%36e5)/36e5,a=AQ[k]??20,pm=a+((AQ[k2]??a)-a)*f,w=WX[k]||{t:null,p:0,c:0},
    j=D.wx.time.indexOf(k),cc=D.wx.cc&&j>=0&&D.wx.cc[j]!=null?D.wx.cc[j]:[0,20,50,90][Math.min(3,w.c)]??90,wet=(w.p||0)>=50&&w.c>=51,k0=kind(w.c),kd=(k0==="rain"||k0==="storm")&&!wet?"cloud":k0,pc=Math.round(w.p||0);   // the word never says rain while the picture is dry
  D.ap={at:new Date(t-6e5).toISOString(),vis:10000,temp:w.t,wx:null,pic:wet?(w.c>=95?"storm":"rain"):kd==="fog"?"fog":null,cov:wet?Math.max(3,cc<85?3:4):cc<12?0:cc<35?1:cc<60?2:cc<85?3:4,wind:null,wdir:null,gust:null};
  scene(pm,t);dialA(t);if(!words)return;   // the picture glides: the haze follows the air between two hours, the sun and moon follow the minute
  const F=FCP,dc=$("dial");
  if(F&&F.hk===k+lang)return;if(F)F.hk=k+lang;   // the words change once an hour, and say the forecast's own value for that hour
  const T=L[lang],S=$("say"),th=Math.floor(t/36e5)*36e5,hh=k.slice(11,16),v=AQ[k]??20,l=lvl(v),n=q(".n",S),b=$("fcB");
  if(b)b.lastChild.textContent=hh;
  q(".k",S).textContent=T.fcP+" · "+fcDay(th)+hh+(lang==="th"?" น.":"");
  const hx=F?F.hs[Math.round((th-F.t0)/36e5)]:null,hc=$("fcH");
  if(hc){if(hx){hc.style.setProperty("--c",hx.c);hc.firstChild.textContent=hx.b;hc.lastChild.textContent=hx.s;hc.lastChild.hidden=!hx.s;hc.classList.toggle("bad",!!hx.bad);hc.style.setProperty("--ct",hx.ct||"#fff")}hc.classList.toggle("on",!!hx)}   // the caption of a highlight hour; it fades when the hour has passed
  if(dc&&F){dc.setAttribute("aria-valuenow",Math.round((th-F.t0)/36e5));dc.setAttribute("aria-valuetext",fcDay(th)+hh+", "+pmV(v)+" "+uL()+", "+T.band[l]+(hx?". "+hx.b+(hx.s?", "+hx.s:""):""))}
  if(n&&/\d/.test(q("b",n).textContent)){const nb=q("b",n);nb.textContent=pmV(v);   /* no ~ in the circle while it plays (29 Dec 2026): the line above says Forecast, and the number can be larger */nb.style.setProperty("--k",dialK(nb.textContent));const i=q("i",n);if(i)i.textContent=bandS(T,l);n.style.setProperty("--qc",`var(--q${l})`);n.style.setProperty("--qt",DK(l)?"#fff":"#10202F")}
  const s=q(":scope>.s",S);if(s)s.innerHTML=`<span class="w1">${h([w.t==null?"":dual(w.t),wet?T.sky[kd]+" "+pc+"%":kd==="sun"&&v>55.4?"":T.sky[kd],/* no "Clear" beside a smoky number: it read as clean air */!wet&&F?T.fcRain(pc):!wet&&pc>=20?T.fcRain(pc):""].filter(Boolean).join(" · "))}</span>${F?`<span class="w2"${hx?' style="visibility:hidden"':""}>${h(T.fcHint)}</span>`:""}`;   // while it plays: the chance of rain every hour, and how to hold an hour (30 Dec 2026, usability walk-through)
  if(F&&F.h0){const d=F.h0-S.getBoundingClientRect().height;F.h0=0;if(s&&d>0)s.style.paddingBottom=d+"px";if(hc&&s){const w1=q(".w1",s);hc.style.top=(s.offsetTop+(w1?w1.offsetHeight:20)+10)+"px"}}}   // once, at the first hour: the room the advice and the second line took stays, below the weather line
function fcStop(){if(!FCP)return;clearTimeout(FCP.w);cancelAnimationFrame(FCP.r);D.ap=FCP.ap;FCP=null;$("say").classList.remove("fc");const ff=document.activeElement&&document.activeElement.closest&&document.activeElement.closest("#dial");home();if(ff&&$("fcB"))$("fcB").focus();$("say").setAttribute("aria-live","polite")}
// The playback's clock (29 Dec 2026; a slider bar stood here for a day): the air clock's hand goes round with the forecast hours and its circle takes
// each hour's colour and number. Hold a finger anywhere on the front screen and it waits at that hour; slide to choose another; let go and it plays on
// to the end, then glides back to now. The play button stops it at any moment. With the keyboard the circle is the slider: arrows step an hour.
const fcT=p=>FCP.t0+(FCP.t1-FCP.t0)*p;
function fcStep(ts){const F=FCP;if(!F||F.paused)return;if(ts-F.l<30){F.r=requestAnimationFrame(fcStep);return}const dt=F.l?Math.min(100,ts-F.l):0;F.l=ts;
  try{if(F.back!=null){F.back+=dt/700;if(F.back>=1){fcStop();return}const x=F.back,g=x*x*(3-2*x);fcDraw(F.from+(Date.now()-F.from)*g,false);dialA(F.from,Date.now(),g)}   // the sky runs back through the hours; the hand goes home the short way, not twice round backwards
    else if(F.pos>=1){F.hold+=dt;if(F.hold>=700){gc("play-24h-end");F.from=F.t1;F.back=0}}   /* counted: it ran to its last hour */
    else{F.pos=Math.min(1,F.pos+dt/F.dur*(F.hs[Math.floor(F.pos*F.n+1e-6)]?.2:1));fcDraw(fcT(F.pos),true)}}catch(x){fcStop();return}   // a highlight hour takes five times as long (2.25 s): two lines need reading
  F.r=requestAnimationFrame(fcStep)}
function fcRun(){const F=FCP;if(!F)return;clearTimeout(F.w);F.paused=false;F.l=0;cancelAnimationFrame(F.r);F.r=requestAnimationFrame(fcStep)}
function fcSeek(p){const F=FCP;if(!F||F.back!=null)return;clearTimeout(F.w);cancelAnimationFrame(F.r);F.paused=true;F.hold=0;F.pos=Math.round(Math.max(0,Math.min(1,p))*F.n)/F.n;try{fcDraw(fcT(F.pos),true)}catch(x){fcStop()}}
function fcLater(ms){const F=FCP;if(!F||F.back!=null)return;clearTimeout(F.w);F.w=setTimeout(()=>{if(FCP===F)fcRun()},ms)}   // plays on a moment after the finger lifts, so the hour can still be read
function fcBack(){const F=FCP;if(!F||F.back!=null)return;{const c=$("fcH");if(c)c.classList.remove("on")}F.from=fcT(F.pos);F.back=0;fcRun()}
function fcPlay(){
  if(FCP){fcBack();return}
  gc("play-24h");   // counted once a visit, like every tap count: how many readers try the forecast play
  const sp=fcSpan();if(!sp)return;const [t0,t1]=sp,T=L[lang],S=$("say"),b=$("fcB");
  FCP={ap:D.ap,r:0,l:0,w:0,t0,t1,n:Math.round((t1-t0)/36e5),dur:Math.max(3000,(t1-t0)/36e5*450),pos:0,hold:0,back:null,paused:false,from:t1,hk:"",h0:S.getBoundingClientRect().height,hs:{}};
  try{FCP.hs=fcHL(t0,FCP.n)}catch(x){}   // no highlights is always safe: it then plays as it did
  if(Object.keys(FCP.hs).length){const c=document.createElement("div");c.id="fcH";c.className="fch";c.setAttribute("aria-hidden","true");c.innerHTML='<div class="fb"></div><div class="fs"></div>';S.appendChild(c)}
  {const k=q(".k",S);if(k)k.style.minHeight=k.offsetHeight+"px"}   // the top line gets shorter while it plays: the number below must not jump
  S._h=null;S.classList.add("fc");S.setAttribute("aria-live","off");   // the words change many times a second: a screen reader is told once, by the button
  if(b){b.classList.add("on");b.innerHTML=FCI[1]+"<em></em>";b.setAttribute("aria-label",T.fcBS)}
  const tr=$("dial");if(tr){tr.setAttribute("role","slider");tr.tabIndex=0;tr.setAttribute("aria-label",T.fcSL);tr.setAttribute("aria-valuemin",0);tr.setAttribute("aria-valuemax",FCP.n);tr.setAttribute("aria-valuenow",0);
  tr.addEventListener("keydown",e=>{const k=e.key,F=FCP;if(!F)return;const d=k==="ArrowRight"||k==="ArrowUp"?1:k==="ArrowLeft"||k==="ArrowDown"?-1:0;
    if(d){e.preventDefault();fcSeek((Math.floor(F.pos*F.n+1e-6)+d)/F.n);fcLater(1500)}   /* from the hour on screen, so a press part-way through an hour still moves */else if(k==="Home"){e.preventDefault();fcSeek(0);fcLater(1500)}else if(k==="End"){e.preventDefault();fcSeek(1);fcLater(1500)}else if(k==="Escape")fcBack()})}
  fcRun()}
// put(): write a block only if it differs from what we last wrote there (29 Dec 2026, review: the front screen was rebuilt every minute, which dropped
// keyboard focus and made the live region speak again). Anything that changes the block by hand must clear ._h (the forecast playback does).
const put=(e,s)=>{if(e._h===s)return false;e.innerHTML=s;e._h=s;return true};
// ?film=1 (2 Jan 2027): the first screen as it was before the frame "When to go out", with the temples and the Next 24h button. Only the reel (build/reel/reel.py) films it; no link leads there.
const FILM=/[?&]film=1/.test(location.search)||window.__film===1;if(FILM)document.documentElement.classList.add("film");
// The frame "When to go out" (2 Jan 2027, the owner): PLAN is worked out in tpl.html. Every row is a button to the card behind it: the better hours to Best time outside, the smokiest to the air by hour,
// news (fires, strong sun) to its own card.
function plan(T,sp){
  const b=r=>{const go=r.k==="b"||$("outSec").hidden?"airSec":"outSec",lb=r.k==="b"?T.plB:r.k==="f"?T.plF:PLAN.must||r.a>=3?T.plL:T.plG;
    return `<button type="button" data-go="${go}" aria-haspopup="dialog"><span class="pt"><small><span class="tw">${h(lb)}${r.sub?" · "+h(r.sub):""}</span>${go==="outSec"?oic()+(r.a>=3?omask(T.outMask):""):""}</small><strong class="num">${h(r.t)}</strong></span><b class="pn num" style="background:var(--q${r.l});color:${DK(r.l)?"#fff":"#10202F"}">${h(r.n)}</b><i class="ch" aria-hidden="true">›</i></button>`};
  return `<div class="plan"><h2>${h(PLAN.ttl)}</h2>${PLAN.rows.map(b).join("")}${sp?`<div class="pspot">${sp}</div>`:""}</div>`}
// The calm background (2 Jan 2027, the owner): plain sky behind the words, low soft hills at the foot, and the weather as a small picture beside the circle (wpic). The film view keeps the old hills.
if(!FILM){const H={0:"M0 640V528C140 500 250 512 380 500S560 474 680 492S900 512 1200 496V640Z",1:"M0 640V552C160 540 300 560 440 536S700 524 800 546S1000 560 1200 540V640Z",2:"M0 640V582C180 566 340 586 520 570S760 566 900 584S1100 580 1200 570V640Z",3:"M0 640V612C200 600 380 618 600 604S900 606 1200 612V640Z"};
  qa("#scene [data-l]").forEach(e=>{const d=H[e.dataset.l];if(!d)return e.remove();e.setAttribute("d",d);e.removeAttribute("transform");e.style.opacity={0:.55,1:.8}[e.dataset.l]||1});
  const c=q("#sRainC rect");c.setAttribute("y",505);c.setAttribute("height",135)}
// The weather picture: the sky and the mountain view. Only what the airport reported in the last 3 hours, as in scene(): cloud, rain, thunder, fog, and how far one can see (10 km and more: a clear
// mountain; 5 to 10: pale, with haze; under 5: an outline). With no fresh report there is the sun or the moon and no mountain. Smoke from the red level up dulls the sun and browns the haze.
function wpic(pm){
  const now=Date.now(),{dk,t,low}=scene.x,age=D.ap&&D.ap.at?(now-Date.parse(D.ap.at))/36e5:99,ap=age<3&&age>-1?D.ap:null,p=ap&&ap.pic||"",cov=ap&&ap.cov!=null?ap.cov:0,smk=pm>55.4,nt=dk>.6,
    m=!ap||ap.vis==null?-1:ap.vis>=10000?0:ap.vis>=5000?1:2,wet=p==="rain"||p==="storm",thun=p==="storm"||p==="thunder",full=wet||thun||cov>=4,dim=m===2||p==="fog"||smk,N=(a,b)=>mix(a,b,dk*.85),o=[];
  if(!full){
    if(nt){const ph=(((now/1000-947182440)/86400)%29.530588+29.530588)%29.530588/29.530588,k=Math.cos(2*Math.PI*ph),wax=ph<.5,up=sunAt(now-ph*24.84*36e5).el>-2,R=17,x=36,y=32;
      o.push([[12,12],[62,10],[92,20],[58,46],[14,56]].map(([a,b],i)=>`<circle cx="${a}" cy="${b}" r="${1.2+i%2*.5}" fill="#fff" opacity="${dim?.3:.85}"/>`).join(""));
      if(up)o.push(`<path d="M${x} ${y-R}A${R} ${R} 0 0 ${wax?1:0} ${x} ${y+R}A${(Math.abs(k)*R).toFixed(1)} ${R} 0 0 ${(k>0)!==wax?1:0} ${x} ${y-R}z" fill="#F4EFC8" opacity="${dim?.5:1}"/>`)}
    else{const c=smk?mix("#F0A24E","#D2502C",Math.min(1,(pm-55)/120)):sunAt(now).el<8?"#F9A94B":"#FFC02E";
      if(!dim&&cov<3)o.push(`<g stroke="${c}" stroke-width="3.2" stroke-linecap="round">${[...Array(8)].map((_,i)=>{const a=i*Math.PI/4,X=Math.cos(a),Y=Math.sin(a);return `<path d="M${(36+X*21).toFixed(1)} ${(31+Y*21).toFixed(1)}L${(36+X*27).toFixed(1)} ${(31+Y*27).toFixed(1)}"/>`}).join("")}</g>`);
      o.push(`<circle cx="36" cy="31" r="15" fill="${c}" opacity="${dim&&!smk?.7:1}"/>`)}}
  if(m>=0){const F=[0,.5,.8][m],b=smk?["#A58F6C","#8E7957"]:nt?["#54709A","#3C5780"]:["#4F7F86","#33616B"],f=c=>mix(c,low,F);
    o.push(`<path d="M2 100L34 62l12 13 24-35 40 60z" fill="${f(b[0])}"/><path d="M70 40l40 60H74l6-26-14-10z" fill="${f(b[1])}"/>`)}
  const cl=(x,y,z,c)=>`<path transform="translate(${x} ${y}) scale(${z})" fill="${c}" d="M14 44a14 14 0 0 1 1-28 20 20 0 0 1 38-4 16 16 0 0 1 9 32z"/>`,wc=N(smk?"#E9DDC8":"#FFFFFF","#9FB0C8");
  if(full)o.push(cl(8,1,1.22,thun?N("#5E6E7E","#7C8CA3"):wet||cov>=4?N("#F1F4F6","#A9B7CB"):wc));else if(cov>=1)o.push(cl(...[[0,0,0],[2,34,.5],[8,26,.72],[6,18,.95]][Math.min(3,cov)],wc));
  if(thun)o.push('<path d="M58 50L45 72h11l-5 19 21-27H60l8-14z" fill="#FFC02E"/>');
  if(wet)o.push(`<g stroke="${N("#2F78B7","#8FC1EA")}" stroke-width="3.6" stroke-linecap="round">${(thun?[0,1,4]:[0,1,2,3]).map(i=>`<path d="M${26+i*14} ${63+i%2*5}l-5 13"/>`).join("")}</g>`);
  if(m>0&&!wet||p==="fog"||p==="mist"){const hz=smk?N("#8B7355","#C9B592"):N("#FFFFFF","#A9B9D2");o.push(`<g stroke="${hz}" stroke-width="5" stroke-linecap="round" opacity="${smk?.5:.85}"><path d="M6 76h62M30 88h76M12 100h70"/>${m===2||p==="fog"?'<path d="M22 64h72"/>':""}</g>`)}
  return `<div class="wp" aria-hidden="true"><svg viewBox="0 0 112 106">${o.join("")}</svg></div>`}
function home(){
  if(FCP)return;   // the forecast is playing: the minute tick must not redraw under it
  const T=L[lang],w=W[lang],shown=tx("#hero .disc .v"),measured=tx("#hero .rn")===T.rightNow,known=/^\d/.test(shown),pm=(measured?AQ[OBS]:AQ[nowKey])??AQ[OBS]??20,l=lvl(pm),dot=k=>SIGS[k]?`<i style="--c:var(${SIGS[k][0]})"></i>`:"",sg=k=>SIGS[k]?SIGS[k][1]:"";
  const up=s=>s.charAt(0).toUpperCase()+s.slice(1);
  qa(".brand [data-lg]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.lg===lang));
  scene(pm);
  let ap=qa("#hero .nowline .ap").map(e=>e.textContent.trim());if(!ap.length&&q("#hero .nowline .apm"))ap=[tx("#hero .nowline .apm")];   // no airport report in the last 3 hours: the model's temperature and sky (29 Dec 2026, review: the line was blank)
  const facts=qa("#hero .facts li").slice(0,2).map(e=>e.textContent.trim());
  // a level inside a line stands out as a small pill in its colour, the same one the outdoors button has (1 Jan 2027, the owner: "may reach about 155" is a warning and read like the rest)
  const chip=(t,l)=>`<b class="pn lv num" style="background:var(--q${l});color:${DK(l)?"#fff":"#10202F"}">${h(t)}</b>`,rich=s=>WMK.reduce((o,[t,l])=>{const k=h(t),i=o.indexOf(k);return i<0?o:o.slice(0,i)+chip(up(t.replace(/^\(|\)$/g,"")),l)+o.slice(i+k.length)},h(s));
  // from "unhealthy" up the advice sits in its own card: outlined first, solid color from 125.5, so a worse day looks worse on both scales
  const alarm=pm>125.4?2:lvl(pm)>=(scale==="us"?3:4)?1:0,forS=advI(pm)===1?tx("#hero .advfor")||T.advFor||"":"";
  // in the evening the page turns to tomorrow: the strip names its day, and tomorrow's cleanest hours don't sit beside tonight's number
  const eye=tx("#hero .eyebrow").split(" · ").slice(0,2),isToday=!eye[1]||new RegExp("(^|\\D)"+(+today.slice(8))+"(\\D|$)").test(/\d:\d/.test(eye[1])?eye[0]:eye[1]),best=isToday?facts[0]||"":"";
  $("say").className="say smk"+(known?alarm:0);
  {const lw=q(".brand .lang");if(lw)$("say").style.setProperty("--lw",lw.offsetWidth+"px")}   // the play button is as wide as the language switch above it
  const adIn=`${forS?`<small>${h(forS)}</small>`:""}${known&&!qa("#alerts .adv").some(e=>!$("alerts").hidden&&e.textContent.trim()===T.adv[advI(pm)].trim())?`<p class="a">${h(T.adv[advI(pm)])}</p>`:""}${alarm&&best&&(FILM||!PLAN)?`<p class="s">${rich(best)}</p>`:""}`;   // nothing at all when there is nothing to say: an empty coloured box looked broken on the worst days (29 Dec 2026, review)
  // the way in for people who run, ride or walk (30 Dec 2026): their three pictures are always there; beside them today's cleanest hours with the color of that air,
  // or the card's name when there is no such line (evening, or the advice card already carries it); whatever else that line said (worst part of the day, the evening
  // peak) stays as text above it. The color is a chip with the number of those hours (31 Dec 2026): a dot of the same color as the circle hid that 91 against 97 is no reason to wait seven hours. On the worst days the name is "Cleanest air", not "Best time outside". A mask badge from PM2.5 35.5 up. A tap opens the card.
  const pill0=(()=>{if(!OUT||$("outSec").hidden)return"";const x=OUT.days[0],r=x.rows[0],eve=false,hrs=eve||(r.st<3&&!x.none&&!!best&&!alarm&&x.td&&r.k==="clean"&&best.indexOf(nmC(T,r))===0),lb=eve?T.outRow.eve:nmC(T,r),mk=hrs?r.st>=3:!(x.td&&x.none)&&((x.td&&r.st>=3)||(known&&advI(pm)>=3)),sh=!alarm&&x.td&&!x.none&&r.st===3&&T.outShort[r.k],nm=x.td&&x.none?T.outNoneS:sh||(known&&advI(pm)>=4?T.hlClean:T.hOut),tail=hrs&&!eve?best.split(" · ").slice(1).join(" · "):!alarm?best:"";   // eve: from 16:00 the evening hours left, under their own name (30 Dec 2026)
    return (tail?rich(up(tail))+"<br>":"")+`<button type="button" class="opill${hrs?" h":""}" data-go="outSec" aria-haspopup="dialog" aria-label="${h((hrs?lb+" "+OUT.hm(r.s)+", "+uL()+" "+pmV(r.pm)+", "+T.band[lvl(r.pm)]:nm)+(mk?". "+T.outMask:""))}">${oic()}<span>${h(hrs?lb+" "+OUT.hm(r.s):nm)}</span>${hrs?`<b class="pn num" style="background:var(--q${lvl(r.pm)});color:${DK(lvl(r.pm))?"#fff":"#10202F"}">${h(pmV(r.pm))}</b>`:""}${mk&&!sh?omask(T.outMask):""}<i class="ch" aria-hidden="true">›</i></button>`})(),sp=spot(T,!FILM&&PLAN),fr=!FILM&&PLAN?plan(T,sp):"",pill=fr?"":pill0+(sp?(pill0?"<br>":"")+sp:"");   // the mark does not depend on the outdoors card (31 Dec 2026, review)
  const sseg=`<span class="sseg" role="group" aria-label="Air quality scale"><button type="button" data-s="th" aria-pressed="${scale!=="us"}">PM2.5</button><button type="button" data-s="us" aria-pressed="${scale==="us"}">US AQI</button></span>`;   // beside the circle, next to the number it changes (2 Jan 2027)
  const fcF=document.activeElement&&document.activeElement.id==="fcB";   // the lines are rebuilt: the keyboard stays on the Play button
  put($("say"),`${fr}${FILM&&fcSpan()?`<button type="button" class="pl" id="fcB" aria-label="${h(T.fcBA)}">${FCI[0]}<em>${h(T.fcB)}</em></button>`:""}<p class="k">${h([measured?tx("#hero .nl1"):tx("#hero .rn"),tx("#hero .nl0").split(" · ")[0]].filter(Boolean).join(measured?", ":". "))}</p>
<div class="n" style="--qc:${known?`var(--q${l})`:"rgba(255,255,255,.78)"};--qt:${known&&DK(l)?"#fff":"#10202F"}"><div class="dc" id="dial">${DIAL}<b style="--k:${dialK(shown||"–")}">${h(shown||"–")}</b><small>${h(uL())}</small></div><span>${known?`<i>${h(bandS(T,l))}</i>`:""}${FILM?"":sseg}</span>${FILM?"":wpic(pm)}</div>
<div class="ad${adIn?"":" e"}" style="--qc:var(--q${l});--qt:${DK(l)?"#fff":"#10202F"}">${adIn}</div>
<p class="s"><span class="w1">${h([ap.find(x=>/\d°/.test(x)),ap[0]&&!/\d°/.test(ap[0])?ap[0]:""].filter(Boolean).join(" · "))}</span><span class="useg" role="group" aria-label="${h(T.unitA)}">${["c","f"].map(u=>`<button type="button" data-u="${u}" aria-pressed="${unit===u}">°${u.toUpperCase()}</button>`).join("")}</span>${fr?"":pill?"<br>"+pill:alarm&&known?"":"<br>"+rich(best)}</p>
<div class="acts">${$("alBtn")?`<button type="button" class="go" id="go">${FILM?h(T.alB):`${h(T.plGo)}<em>${h(T.plGs)}</em>`}</button>`:""}${FILM?sseg:""}${$("shareBtn")?`<button type="button" class="sh" id="sh2" aria-label="${h($("shareBtn").textContent)}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg></button>`:""}</div>`);
  dialA(Date.now());
  // the weather picture takes the room the words beside the circle leave: full height when the level's name is short, else beside the switch only; under 44 px it is left out (the line below says it in words)
  {const w=q("#say .wp");if(w){w.style.display="none";const n=w.parentElement,i=q("#say .n i"),g=q("#say .n .sseg"),room=Math.min(n.clientWidth,420)-$("dial").offsetWidth-28,a=room-Math.max(i?i.offsetWidth:0,g.offsetWidth),b=Math.min(62,room-g.offsetWidth),big=a>=66,z=Math.min(92,big?a:b);w.style.display=z<44?"none":"";w.style.width=z+"px";w.classList.toggle("lo",!big);if(!big&&i){const H=w.parentElement.getBoundingClientRect().bottom-i.getBoundingClientRect().bottom-3,y=Math.min(z,H*112/106);w.style.width=y+"px";if(y<44)w.style.display="none"}}}
  // one row for the weather line on any phone: if it cannot fit, the mountains item goes (the picture shows them), and only then may it wrap
  {const w=$("say").querySelector(".w1"),u=w&&w.nextElementSibling,room=()=>w.parentElement.clientWidth-(u&&u.classList.contains("useg")?u.offsetWidth+12:0);   // the °C/°F switch sits at the end of this line (31 Dec 2026, the owner: on the first screen, as before)
   if(w&&w.offsetWidth>room()){const t=w.textContent.split(" · ");if(t.length>2){t.pop();w.textContent=t.join(" · ")}if(w.offsetWidth>room())w.style.whiteSpace="normal"}}
  if(!home.f&&document.fonts&&document.fonts.ready){home.f=1;document.fonts.ready.then(()=>{$("say")._h=null;home()})}   // measured again once the web fonts are in, so a wide stand-in font does not cost the mountains item
  put($("day3"),`<span class="dy">${eye.map(h).map(x=>`<span>${x}</span>`).join("<i> · </i>")}</span><div>`+qa("#parts .pn").map((e,i)=>{const c=e.parentElement,m=c.outerHTML.match(/var\((--q\d)\)/);return `<p>${h(own(e)||e.textContent)} ${h(tx(".num",e))}<b style="--c:var(${m?m[1]:"--q1"})">${h((c.querySelector(".pd").textContent.match(/~|ราว/)?"~":"")+tx(".pd .num",c))}</b></p>`}).join("")+"</div>");if(fcF&&$("fcB")&&document.activeElement!==$("fcB"))$("fcB").focus();
  // tiles
  const ks=Object.keys(AQ).sort().filter(k=>k>=today+"T00:00"&&k<addDays(today,3)),mx=Math.max(60,...ks.map(k=>AQ[k]));
  const pkL=k=>{const H=+k.slice(11,13),nm=(T.parts||[])[H<11?0:H<17?1:2]||"",d=new Date(k.slice(0,10)+"T00:00:00Z").toLocaleDateString(lang==="th"?"th-TH":"en-US",{weekday:"short",timeZone:"UTC"});return `${d} ${lang==="en"?nm.toLowerCase():nm} ${pmV(AQ[k])}`};const pkK=ks.filter(k=>k>OBS).sort((a,b)=>AQ[b]-AQ[a])[0];const hrs=ks.map(k=>`<i ${k===pkK?`data-v="${h(pkL(k))}" `:""}class="${k<nowKey?"p":""}${ks.indexOf(k)>ks.length*.75?" rt":ks.indexOf(k)<ks.length*.2?" lf":""}" style="height:${Math.max(6,AQ[k]/mx*100)}%;--c:var(--q${lvl(AQ[k])})"></i>`).join("");
  const wd=qa("#week .wd"),hill=D.hills&&D.hills.spots.length?D.hills.spots.slice().sort((a,b)=>a.t-b.t).slice(0,3):null,wl=D.wl&&D.wl.st&&D.wl.st[0],yr=D.year&&D.year.pm;
  const deg=c=>Math.round(unit==="f"?c*9/5+32:c)+"°";
  const t=(id,ttl,main,sub,g,wide)=>$(id.replace("!","")).hidden?"":`<button type="button" aria-haspopup="dialog" class="ti${wide?" w":""}" data-go="${id.replace("!","")}"><h3>${dot(id)}${h(ttl)}</h3>${main?`<strong>${h(main)}</strong>`:""}${sub?`<small>${h(sub)}</small>`:""}${g||""}</button>`;
  const mine=(()=>{if(!q("#nbMap path.on"))return null;const a=own($("nbLead")).split(" · ");return [a[0],[a[1],T.nbMineA,tx("#nbLead small")].filter(Boolean).join(" · ")]})();const uvN=qa("#uvb .ub .n").map(e=>+e.textContent),uvP=uvN.indexOf(Math.max(...uvN));const kokN=[qa("#kin .p.o1,#kin .p.o2").length,qa("#kin .p:not(.nl)").length],city=/^(Chiang Rai|เชียงราย)$/;const nbL=own($("nbLead"))||$("nbLead").textContent,overB=wl&&wl.below<0;
  const tl=(
   t("airSec",tx("#hStrip"),tx("#trLead .trv"),tx("#trLead .trd"),`<span class="g"><span class="hrs">${hrs}</span><span class="dl3">${wd.slice(0,3).map(e=>`<span>${h(tx(".dn",e))}</span>`).join("")}</span></span>`,1)+
   // when the first row is not a recommendation (this evening's peak, or the smokiest hours), the tile leads with the advice and names the hours below it (30 Dec 2026, usability walk-through: "This evening" under "Best time outside" read as a recommendation to five of six readers)
   (OUT?(()=>{const x=OUT.days[0],r=x.rows[0];const cl=r.k==="clean",dy=(x.td?"":T.tomorrow+" ")+OUT.lab(r);return t("outSec",T.hOut,x.none?T.outRun[3].replace(/\.$/,""):cl?dy:T.outRun[Math.max(0,r.st-1)].replace(/\.$/,""),x.none?"":[cl?nmC(T,r):T.outRow[r.k],cl?"":dy,"\u0001"+OUT.val(r)+"\u0001",r.t==null?"":deg(r.t)].filter(Boolean).join(" · "),`<span class="g">${q("#outD1 .lanes").outerHTML}</span>`,1).replace(/<h3>(<i[^>]*><\/i>)?/,m=>m+oic()).replace(/\u0001(.*?)\u0001/,(m,v)=>chip(v,lvl(r.pm)))})():"")+
   t("uvSec",tx("#hUv").split(" · ")[0],SUN?(SUN.over?T.uvOver.replace(/\.$/,""):(SUN.td?"":T.tomorrow+": ")+(SUN.red?T.uvOut(pad(SUN.red[0])+":00",pad(SUN.red[1])+":00"):SUN.now?SUN.nowT.replace(/\.$/,""):SUN.on?T.uvOn(SUN.on).replace(/([^น])\.$/,"$1"):T.uvNone)):"",SUN&&SUN.e&&!SUN.over?T.uvCov(SUN.e).replace(/([^น])\.$/,"$1"):"",`<span class="g"><span class="ust">${qa("#uvDay .us i").map(e=>e.outerHTML).join("")}</span><span class="usx"><span>06</span><span>09</span><span>12</span><span>15</span><span>18</span></span></span>`).replace("ti\"","ti hf sunw\"")+
   t("weekSec!",tx("#hWeek"),"","",`<span class="g"><span class="wk">${wd.map(e=>`<span>${h(tx(".dn",e))}${q("svg",e).outerHTML}<b>${h(tx(".hi",e))}</b><span>${h(tx(".lo",e))}</span>${q(".wa",e)?q(".wa",e).outerHTML:""}</span>`).join("")}</span></span>`,1)+
   t("rvSec",tx("#hRiver"),sg("rvSec")===T.jKok[1]?w.kok:tx("#rLead"),kokN[1]?w.pts(kokN[0],kokN[1],D.river.round[lang==="th"?"when_th":"when_en"].replace(/^.*\d\s+(?=\D)/,"")):"",pic("kin","0 20 705 375"))+
   t("fireSec",tx("#hFire"),up(sg("fireSec")),"",pic("fmap","190 90 340 300",city))+
   (mine?t("nbSec",tx("#hNb"),mine[0],mine[1],pic("nbMap","",/./)).replace("<h3>",`<h3><i style="--c:${h(q("#nbMap path.on").getAttribute("fill"))}"></i>`):t("nbSec",tx("#hNb"),nbL,tx("#nbRest .sn")?[w.top(tx("#nbRest .sn")),tx("#nbLead small")].filter(Boolean).join(" · "):tx("#nbLead small"),pic("nbMap","",null,1)))+
   (wl?t("wlSec",tx("#hWl")||tx("#wlSec h2"),up(sg("wlSec")),`${wl[lang][0]}: ${lang==="th"?`${overB?"สูงกว่า":"ต่ำกว่า"}ขอบตลิ่ง ${Math.abs(wl.below).toFixed(1)} ม.`:`${Math.abs(wl.below).toFixed(1)} m ${overB?"over":"below"} the bank`}`,`<span class="g"><span class="fill"><i style="display:block;width:${Math.max(0,Math.min(100,wl.pct))}%"></i></span><em><span>${Math.round(wl.pct)}% ${w.full}</span><span>${w.bank}</span></em></span>`):"")+
   (hill?t("hillSec",tx("#hillSec h2"),w.hill(deg(Math.min(...D.hills.spots.map(s=>s.t))).replace("°",""),deg(Math.max(...D.hills.spots.map(s=>s.t)))),w.cold(hill[0][lang]),`<span class="m">${hills(0)}</span>`):"")+
   t("eqSec",tx("#eqSec h2"),up(sg("eqSec")),"",pic("eqMap","150 150 400 330",city))+
   // until the season is over: a typical season above this year's days, with today marked. From 1 Jan the old strip was one grey box for weeks (1 Jan 2027).
   (RT?(()=>{const lo=lang==="th"?"th-TH":"en-US",mn=m=>new Date(2026,m,1).toLocaleDateString(lo,{month:"long"}),m=+today.slice(5,7)-1,x=RT.mm[m],row=(n,a)=>`<span class="rl">${h(n)}</span><span class="str">${Array.from({length:135},(_,i)=>`<i style="--c:${a[i]==null?"var(--soft)":`var(--q${lvl(a[i])})`}"></i>`).join("")}</span>`,pc=(RT.now+.5)/1.35;
    return t("raceSec",tx("#raceSec h2"),T.rtTop(mn(RT.top)),tx("#raceSec .rlead").split(/(?<=[.]) | (?=ฤดูก่อน)/)[0]+(m<4&&x!=null?" "+T.rtTyp(mn(m),x%1?Math.floor(x)+T.rtTo+Math.ceil(x):x):""),`<span class="g rt2">${row(T.rcTyp,RT.typ)}${row(RT.y,RT.cp)}<span class="mon">${[31,28,31,30,15].map((n,i)=>`<span style="flex:${n}">${new Date(2026,i,1).toLocaleDateString(lo,{month:"short"})}</span>`).join("")}</span><span class="rnw"><b style="left:${pc.toFixed(2)}%"></b><em style="${pc<50?`left:${pc.toFixed(2)}%`:`right:${(100-pc).toFixed(2)}%`}">${h(T.rtNow)}</em></span></span>`,1)})():
    yr?t("raceSec",tx("#raceSec h2"),tx("#raceSec .rlead").split(/[.] | (?=ฤดูก่อน)/)[0],"",`<span class="g"><span class="str">${(a=>Array.from({length:135},(_,i)=>a[i]))(yr.slice(Math.max(0,Math.round((Date.parse(today.slice(0,4)+"-01-01")-Date.parse(D.year.d0))/864e5)))).map(v=>`<i style="--c:${v==null?"var(--soft)":`var(--q${lvl(v)})`}"></i>`).join("")}</span><span class="mon">${[31,28,31,30,15].map((n,m)=>`<span style="flex:${n}">${new Date(2026,m,1).toLocaleDateString(lang==="th"?"th-TH":"en-US",{month:"short"})}</span>`).join("")}</span></span>`,1):"")+
   t("scoreSec",tx("#scoreSec h2"),qa("#scoreSec *").map(e=>own(e)).find(s=>/^\d+ (of|ใน|จาก) \d+/.test(s))||"",(s=>/[?] Last /.test(s)?s:s.split(/[?] | (?=ผลจริง)/)[0]+(lang==="en"?"?":""))(tx("#sScore")),`<span class="g"><span class="dots">${live14().map(y=>`<i class="${y?"":"n"}"></i>`).join("")}</span></span>`).replace("ti\"","ti hf\""));
  const at=x=>SECS.indexOf((x.match(/data-go="(\w+)"/)||[])[1]),newT=put($("tiles2"),(tl.match(/<button type="button" aria-haspopup="dialog" class="ti[^]*?<\/button>/g)||[]).sort((a,b)=>at(a)-at(b)).join(""));
  if(mine&&newT)zoomMine();
  tileAges();
  labels();
  view();
  fitAd();
}
// On a phone the advice never takes more than three rows (30 Dec 2026, the owner: the English line ran to four and read as long). The words are the approved
// ones and are not touched: the letters step down from 18 px, to 14 at the least (reached at 360 px for the two longest English lines). A screen narrower than that keeps a fourth row at 14.
function fitAd(){const a=q("#say .ad .a");if(!a)return;a.style.fontSize="";if(innerWidth>=760||!a.offsetHeight)return;
  let f=parseFloat(getComputedStyle(a).fontSize);const rows=()=>Math.round(a.getBoundingClientRect().height/parseFloat(getComputedStyle(a).lineHeight));
  while(rows()>3&&f>14){f-=.5;a.style.fontSize=f+"px"}}
if(document.fonts&&document.fonts.ready)document.fonts.ready.then(()=>fitAd());
let openK=location.hash.slice(1)||history.state&&history.state.card||null;const cur=()=>{const k=openK;return k&&(SECS.includes(k)||HELP.includes(k))&&!$(k).hidden?k:null},live=()=>SECS.filter(x=>!$(x).hidden);
// every name and number inside a tile picture is drawn at the same size, however much the picture is scaled
// The hills tile is drawn as wide as its box (30 Dec 2026): a 220-wide drawing in a narrow tile lost its sides, and with them the first and last
// hill names (seen at 320, 360 and 768 px). The drawing is made again at the box's own shape whenever that changes.
function labels(){const hv=q("#tiles2 .m svg.hv");if(hv&&D.hills){const b=hv.parentElement,X=b.clientWidth&&b.clientHeight?Math.max(150,Math.min(220,Math.round(b.clientWidth*112/b.clientHeight))):0;if(X&&+hv.dataset.x!==X)b.innerHTML=hills(0,X)}
  qa("#tiles2 .m svg").forEach(s=>{const m=s.getScreenCTM(),k=m&&m.a?1/m.a:0;if(k)qa("text",s).forEach(e=>{e.style.setProperty("font",`600 ${(e.classList.contains("nm")?11.5:13)*k}px var(--f-d)`,"important");if(!s.classList.contains("hv"))e.style.setProperty("stroke-width",3.5*k+"px","important")})})}
new ResizeObserver(()=>{labels();fitAd()}).observe($("tiles2"));
// a pinned area fills its tile: the rest of the map fades, and up to two landmarks help to recognise it
function zoomMine(){
  const s=q("#tiles2 [data-go=nbSec] .m svg"),on=s&&q("path.on",s);if(!on)return;const b=on.getBBox(),W=s.clientWidth||180,H=s.clientHeight||96;if(!b.width)return;
  const vh=Math.max(b.height*1.3,b.width*1.25*H/W),vw=vh*W/H,k=vw/W,pt=s.createSVGPoint();
  s.setAttribute("viewBox",[b.x+b.width/2-vw/2,b.y+b.height/2-vh/2,vw,vh].join(" "));s.classList.add("mine");
  let n=0;qa("text",s).forEach(e=>{const g=e.closest(".nblm"),c=g&&q("circle",g);
    if(c){pt.x=+c.getAttribute("cx");pt.y=+c.getAttribute("cy")}
    if(!c||n>1||!on.isPointInFill(pt)){e.remove();return}n++;c.dataset.k=1;
    e.setAttribute("x",pt.x);e.setAttribute("y",pt.y-7*k);e.setAttribute("style",`text-anchor:middle;font:600 ${12.5*k}px var(--f-d)!important;stroke-width:${3.5*k}px`)});
  qa("circle",s).forEach(c=>{if(!c.dataset.k){c.remove();return}c.setAttribute("r",3.4*k);c.style.strokeWidth=1.6*k});on.style.strokeWidth=2.2*k;
}
$("nTown").innerHTML=town(c=>c,1);
let opened=history.state&&history.state.card&&!location.hash?1:0,tile=null,more=false;
// one entry per live day: was the forecast colour right?
const live14=()=>{return ((D.score||{}).liveDays||[]).slice(-30).map(d=>lvl(d[0])===lvl(d[2]))};
// closing a card puts every card back on its first tab, so the tiles always show the main picture
const TABS="#aqS,#rvS,#fSeg,#nbV,#wlS,#eqSeg,#syS,#outSg";
// remember which of the two maps holds the latest pin; the tile and the card open on that one
let nbHome=0;try{nbHome=+localStorage.getItem("cr-nbv")||0}catch(e){}
const nbTab=()=>nbPick[nbHome]!=null?nbHome:nbPick[0]!=null?0:nbPick[1]!=null?1:0;
document.addEventListener("click",e=>{if(e.target.closest("#nbMapW,.nbr"))setTimeout(()=>{if(nbPick[nbView]!=null){nbHome=nbView;try{localStorage.setItem("cr-nbv",nbHome)}catch(x){}}},0)},true);
let mute=0;const gc0=gc;gc=function(n){if(!mute)gc0(n)};
function reset(){let n=0;mute=1;TABS.split(",").forEach(s=>{const b=qa(s+" button")[s==="#nbV"?nbTab():0];if(b&&b.getAttribute("aria-pressed")!=="true"){b.click();n=1}});if(kgR!=null){kgR=null;n=1}base();home();mute=0}
document.addEventListener("click",e=>{if(cur()&&e.target.closest(TABS+",.kgr"))setTimeout(()=>tighten(cur()),0)});
function foot(){
  const w=W[lang],gl=qa(`.guides ul.${lang==="th"?"gTh":"gEn"} a`),fb=$("fbLink");
  {const y=$("yrA"),t=lang==="th";if(y){y.href=t?"/th/year/":"/year/";q("strong",y).textContent=t?"หนึ่งปีกับอากาศเชียงราย":"A year of air in Chiang Rai";q("small",y).textContent=t?"ทะเลหมอก หมอกควัน ฝน และฟ้าใส เล่าจบในหน้าเดียว":"Mist, smoke, rain and clear skies, told in one scroll"}}
  $("ein").innerHTML=`<div><h2>${h(w.made)}</h2><p>${h(w.free)}</p>${fb?`<a class="tell" href="${h(fb.href)}" target="_blank" rel="noopener">${h(fb.textContent)}</a>`:""}</div>
<nav aria-label="Guides"><h3>${h(tx(`.guides .${lang==="th"?"gTh":"gEn"}`))}</h3><ul>${gl.slice(0,-1).map(a=>`<li><a href="${h(a.getAttribute("href"))}">${h(a.textContent)}</a></li>`).join("")}</ul></nav>
<div class="one"><h3>${h(w.how)}</h3><ul>${HELP.map(k=>`<li><button type="button" data-go="${k}">${h(tx("#"+k+">summary"))}</button></li>`).join("")}${gl.slice(-1).map(a=>`<li><a href="${h(a.getAttribute("href"))}">${h(a.textContent)}</a></li>`).join("")}</ul></div>
<small>${h(tx("#foot"))}</small>`;
}
function view(){
  const k=cur(),b=document.body,w=W[lang];
  b.classList.toggle("v-card",!!k);b.classList.toggle("v-home",!k);b.classList.toggle("help",HELP.includes(k));
  for(const id of ["home","end"])$(id).inert=!!k;
  qa(".wrap>.cur").forEach(e=>e.classList.remove("cur"));
  $("pv").ariaLabel=w.pv;$("nx").ariaLabel=w.nx;$("cl").ariaLabel=w.cl;
  const W0=q(".wrap");if(k){W0.setAttribute("role","dialog");W0.setAttribute("aria-label",tx("#"+k+" h2")||tx("#"+k+">summary"));W0.ariaModal="true";$(k).classList.add("cur");if($(k).tagName==="DETAILS")$(k).open=true;
    const s=live(),i=s.indexOf(k),at=d=>s[(i+d+s.length)%s.length],n=at(1);$("nx").dataset.go=n;$("pv").dataset.go=at(-1)}
  else{W0.removeAttribute("role");W0.ariaModal=null}
  tighten(k)
}
const base0=render,base=()=>{if(FCP)fcStop();base0()};   // a redraw mid-play (language, scale, a card, late data) first ends the forecast playback: it must not read the stand-in report
render=function(){base();home();foot();$("hillViz").innerHTML=D.hills?hills(1):""};
// opening adds one step to the phone's back button; hopping between cards does not, so back always closes the overlay
const swap=()=>{if(!H.classList.contains("tiles"))return;const k=cur();more=false;view();
  if(k){base();if(window.shareLabels)shareLabels();if(window.ageLines)ageLines();view();q(".wrap").scrollTop=0;$("cl").focus({preventScroll:true})}
  else{opened=0;reset();const t=tile&&q(`[data-go="${tile}"]`,$("home"));if(t)t.focus({preventScroll:true});tile=null}};
const go=k=>{const was=cur();if(!H.classList.contains("tiles")||!SECS.includes(k)&&!HELP.includes(k)||$(k).hidden)return;if(was)history.replaceState({card:k},"");else{opened=1;tile=k;history.pushState({card:k},"")}openK=k;gc("open-"+({airSec:"air",weekSec:"week",rvSec:"kok-water",fireSec:"fires",nbSec:"neighbourhood",wlSec:"rivers",hillSec:"hills",eqSec:"quakes",raceSec:"season",scoreSec:"score",uvSec:"uv",outSec:"outside"}[k]||k.toLowerCase()));swap()};
const close=()=>{if(opened){opened=0;history.back()}else{openK=null;if(location.hash)history.replaceState(null,"",location.pathname+location.search);swap()}};
document.addEventListener("click",e=>{const x=e.target.closest("[data-go]");if(x)return go(x.dataset.go);
  const g=e.target.closest(".brand [data-lg]");if(g){setLang(g.dataset.lg);return}
  if(e.target.closest("#sh2")){$("shareBtn").click();return}
  if(e.target.closest("#go")){$("alBtn")&&$("alBtn").click();return}
  if(e.target.closest("#nextCard")){more=!more;tighten(cur());return}
  if(e.target.closest("#cl,#veil"))close()});
// "why?" and "how we forecast" links open their own card
document.addEventListener("click",e=>{const a=e.target.closest("a[data-how]");if(!a)return;if(!H.classList.contains("tiles"))return;e.preventDefault();e.stopPropagation();const t0=a.dataset.how;go(t0||"scoreSec");if(!t0)setTimeout(()=>{more=true;tighten("scoreSec");const d=$("how");if(d){d.open=true;d.scrollIntoView({block:"nearest"})}},60)},true);
addEventListener("keydown",e=>{if(!cur()||$("alSheet")&&!$("alSheet").hidden)return;if(e.key==="Escape")close();else if(e.target.closest&&e.target.closest("input,svg,[tabindex]"))return;else if(e.key==="ArrowRight")go($("nx").dataset.go);else if(e.key==="ArrowLeft")go($("pv").dataset.go)});
addEventListener("popstate",e=>{openK=e.state&&e.state.card||null;swap()});
addEventListener("hashchange",()=>{const k=location.hash.slice(1);if(SECS.includes(k)||HELP.includes(k)){openK=k;swap()}});
// a warning bar at the top opens its card
document.addEventListener("click",e=>{const a=e.target.closest('#alerts a[href^="#"]');if(a&&H.classList.contains("tiles")&&$(a.getAttribute("href").slice(1))){e.preventDefault();e.stopPropagation();go(a.getAttribute("href").slice(1))}},true);
// swipe to close. A card that fits follows the finger any way; one that scrolls only from its top edge. Charts keep sideways drags for reading hours and days
{const s=q(".wrap"),CH="#strip,#trend,#rchart,#ychart,#fychart,#uvb";let a=null;
 s.addEventListener("pointerdown",e=>{if(e.pointerType==="mouse"&&innerWidth>=760||!cur()||e.isPrimary===false)return;const fits=document.body.classList.contains("fits"),top=e.target.closest("#bar,.sechd");if(!fits&&!top)return;a={x:e.clientX,y:e.clientY,t:Date.now(),id:e.pointerId,ch:!!e.target.closest(CH),only:!fits,on:0}});
 s.addEventListener("pointermove",e=>{if(!a||e.pointerId!==a.id)return;const dx=e.clientX-a.x,dy=e.clientY-a.y;
  if(!a.on){if(Math.hypot(dx,dy)<12)return;const side=Math.abs(dx)>Math.abs(dy);if(side&&(a.ch||a.only)||a.only&&dy<0){a=null;return}a.on=side?1:2;try{s.setPointerCapture(e.pointerId)}catch(x){}s.style.transition="none";s.style.animation="none"}
  const d=a.on===1?dx:dy;s.style.transform=a.on===1?`translateX(${d}px)`:`translateY(${d}px)`;$("veil").style.opacity=Math.max(.25,1-Math.abs(d)/420);a.d=d});
 const end=e=>{if(!a||e.pointerId!==a.id)return;const g=a;a=null;if(!g.on)return;const v=Math.abs(g.d)/Math.max(1,Date.now()-g.t),go1=e.type==="pointerup"&&(Math.abs(g.d)>90||v>.5&&Math.abs(g.d)>30);s.style.transition="transform .2s ease-out";
  const clear=()=>{s.style.transition=s.style.transform=s.style.animation="";$("veil").style.opacity=""};
  {const no=x=>{x.stopPropagation();x.preventDefault()};addEventListener("click",no,true);setTimeout(()=>removeEventListener("click",no,true),60)}
  if(!go1){s.style.transform="";$("veil").style.opacity="";setTimeout(()=>{s.style.transition=""},220);return}
  s.style.transform=g.on===1?`translateX(${g.d>0?110:-110}%)`:`translateY(${g.d>0?110:-110}%)`;setTimeout(()=>{close();setTimeout(clear,80)},170)};
 s.addEventListener("pointerup",end);s.addEventListener("pointercancel",end)}
q(".wrap").prepend($("bar"));q(".wrap").append($("nextWrap"));q(".wrap").after($("end"));
$("barsHere").append($("alerts"),$("stale"));$("hint").after($("homeTip"));
{const v=document.createElement("div");v.id="hillViz";$("hlList").before(v)}
if(nbTab()!==nbView){nbView=nbTab();base()}
$("home").hidden=false;H.classList.remove("boot");   // shown first, drawn once (29 Dec 2026): it used to be drawn while hidden, where a picture cannot be measured, and then drawn again
home();foot();$("hillViz").innerHTML=D.hills?hills(1):"";
$("nTown").innerHTML=town(c=>c,1);
if(cur()){swap();home()}
setInterval(()=>{if(!document.hidden&&!cur())home()},6e4);   // the clock tower keeps the time
// 29 Dec 2026 (review): a tab that stays in view never came back to ask for a newer build, so a desktop window left open showed last night's number as now.
// Each minute it asks (the asker keeps itself to once in 90 seconds), but never under a playing forecast or an open card. And if no newer build ever comes,
// the page reloads once when its own data is over 6 and a half hours old, so the bar that says the data is old appears.
// (6.6 hours, because the bar shows from a rounded 7; only once the site answers, so a laptop waking before its wifi does not swap the page for an error; never under the alerts sheet.)
setInterval(()=>{if(document.hidden||FCP||cur()||$("alSheet")||location.protocol==="file:")return;if(window.CRfresh)CRfresh();
  if(Date.now()-Date.parse(D.gen)>6.6*36e5){try{if((sessionStorage.getItem("cr-old")||"")===D.gen)return}catch(e){return}
    fetch("/health.json?o="+Date.now(),{cache:"no-store"}).then(r=>{if(!r.ok||FCP||cur()||$("alSheet"))return;try{sessionStorage.setItem("cr-old",D.gen)}catch(e){return}location.reload()}).catch(()=>{})}},6e4);
$("say").addEventListener("click",e=>{if(e.target.closest(".pl"))fcPlay()});
// What looks like a button on the first screen is one (30 Dec 2026, usability walk-through: all three readers, in both languages, were unsure about the circle,
// the level label and the three forecast boxes). The circle and the boxes open the air card, the level label opens "What the colors mean". Not while the forecast plays: the circle is its slider then.
$("say").addEventListener("click",e=>{if(FCP||e.target.closest("button,a"))return;const n=e.target.closest(".n");if(n)go(e.target.closest(".n i")?"scaleBox":"airSec")});
{const d=$("day3");if(d)d.dataset.go="airSec"}
// A finger held anywhere on the front screen while the forecast plays waits at that hour. Slide sideways and the hour follows the finger;
// let go and it plays on. Buttons keep their own taps, and an up-and-down scroll takes the finger away from us (pointercancel), which lets it play on.
{let H=null;const T2=$("top2"),end=e=>{if(!H||(e&&e.pointerId!==H.id))return;const m=H.m;H=null;fcLater(m?600:200)};
 T2.addEventListener("pointerdown",e=>{const F=FCP;if(!F||F.back!=null||e.button||e.isPrimary===false||e.target.closest("button,a"))return;
   H={id:e.pointerId,x:e.clientX,p:F.pos,m:0};gc("play-24h-hold");clearTimeout(F.w);cancelAnimationFrame(F.r);F.paused=true;try{T2.setPointerCapture(e.pointerId)}catch(x){}});
 T2.addEventListener("pointermove",e=>{const F=FCP;if(!H||e.pointerId!==H.id)return;if(!F||(e.pointerType==="mouse"&&!e.buttons)){H=null;if(F)fcLater(200);return}const dx=e.clientX-H.x;
   if(H.m||Math.abs(dx)>10){H.m=1;fcSeek(H.p+dx/Math.min(300,T2.clientWidth-60))}});   // a slide of most of a phone's width is the whole 24 hours
 addEventListener("pointerup",end);addEventListener("pointercancel",end)}   // on the window: a hold that ends off the picture still ends
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&!FCP)dialA(Date.now())});   // back to a tab that slept: the hand must not show the old time for up to a minute
if("IntersectionObserver" in window)new IntersectionObserver(e=>$("scene").classList.toggle("off",!e[0].isIntersecting)).observe($("top2"));   // rain, clouds and windsock rest while the picture is off the screen
addEventListener("resize",()=>{if(cur())fit(cur())});
}catch(e){console.error(e);render=render0;H.classList.remove("tiles","boot");document.body.classList.remove("v-home","v-card","tight","fits");for(const id of ["alerts","stale","homeTip"]){const x=document.getElementById(id);if(x)document.getElementById("jump").before(x)}}}

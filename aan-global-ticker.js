(()=>{'use strict';
const bar=document.getElementById('aan-global-ticker');
if(!bar)return;
const track=bar.querySelector('.aan-track'),label=bar.querySelector('.aan-label');
const root=new URL('.',document.currentScript.src);
// index.html owns its ticker through edition-feed-view.js; avoid a competing writer.
const inlineOwnsTicker=/(?:^|\/)index\.html$/.test(location.pathname)||location.pathname.endsWith('/');
let signature=null;
const allowed=new Set(['official','attributed','verified','single_source_attributed','attributed_primary_interview_with_secondary_context','official_report_with_followup_attribution','multi_source_with_local_attribution','attributed_official_military_statement','official_un_humanitarian_update','official_statement_cross_published','attributed_local_and_military_sources','official_report_preliminary','official_statement_with_attributed_statistics','attributed_discrepancy','satellite_imagery_analysis_attributed']);
const safeUrl=value=>{try{const u=new URL(value,root);return ['https:','http:'].includes(u.protocol)?u.href:null;}catch{return null;}};
function speed(){const w=track.firstElementChild?.getBoundingClientRect().width||900;track.style.setProperty('--aan-duration',Math.max(8,w/100)+'s');}
function draw(items){
 const clean=items.filter(x=>x&&x.title&&safeUrl(x.url));
 if(!clean.length)return;
 const key=JSON.stringify(clean.map(x=>[x.title,x.url]));
 if(key===signature)return;
 signature=key;
 track.replaceChildren();
 for(let i=0;i<2;i++){
  const span=document.createElement('span');span.className='aan-copy';
  if(i)span.setAttribute('aria-hidden','true');
  for(const item of clean){
   const a=document.createElement('a');a.textContent=item.title;a.href=safeUrl(item.url);
   a.target='_blank';a.rel='noopener noreferrer';if(i)a.tabIndex=-1;
   span.append(a,document.createTextNode(' ◆ '));
  }
  track.append(span);
 }
 label.textContent='مستجدات اليمن';speed();
}
let breakingItems=[];
async function refresh(){
 try{
  const response=await fetch(new URL('news.json',root),{cache:'no-store'});
  if(!response.ok)throw Error('news.json HTTP '+response.status);
  const data=await response.json(),now=Date.now(),seen=new Set();
  let expired=[];
  try{
   const urgentResponse=await fetch(new URL('breaking.json',root),{cache:'no-store'});
   if(urgentResponse.ok){
    const urgentData=await urgentResponse.json();
    breakingItems=Array.isArray(urgentData.items)?urgentData.items:[];
   }
  }catch{}
  const active=breakingItems.filter(x=>x&&x.status==='published'&&x.title&&allowed.has(x.verification)&&x.date_precision!=='day'&&Number.isFinite(Date.parse(x.published_at))&&now>=Date.parse(x.published_at)&&now-Date.parse(x.published_at)<3600000);
  expired=breakingItems.filter(x=>x&&x.status==='published'&&x.date_precision!=='day'&&Number.isFinite(Date.parse(x.published_at))&&now-Date.parse(x.published_at)>=3600000&&now-Date.parse(x.published_at)<172800000).map(x=>({...x,url:safeUrl(x.url)||safeUrl(x.source_url)}));
  const items=[...(Array.isArray(data.items)?data.items:[]),...expired]
   .filter(x=>{
    const stamp=Date.parse(x.published_at),url=safeUrl(x.url);
    if(!x.title||!url||x.status!=='published'||!allowed.has(x.verification)||!Number.isFinite(stamp)||stamp>now||now-stamp>=172800000)return false;
    if(active.some(y=>y.title===x.title||[y.url,y.source_url].includes(x.url)))return false;
    const key=x.title.trim().normalize('NFKC')+'|'+url;
    if(seen.has(key))return false;seen.add(key);return true;
   })
   .sort((a,b)=>Date.parse(b.published_at)-Date.parse(a.published_at))
   .slice(0,20);
  if(items.length&&!inlineOwnsTicker)draw(items);
  else if(!track.children.length)label.textContent='لا توجد أخبار حديثة معتمدة';
 }catch(error){
  // Keep the last server-rendered or successfully fetched headlines visible during a feed outage.
  if(!track.children.length)label.textContent='تعذر تحديث الأخبار؛ ستظهر العناوين عند عودة الاتصال';
 }
}
const urgentBox=document.getElementById('aan-urgent');
function drawUrgent(){
 if(!urgentBox)return;
 const now=Date.now();
 const active=breakingItems.filter(x=>x&&x.status==='published'&&x.title&&allowed.has(x.verification)&&x.date_precision!=='day'&&Number.isFinite(Date.parse(x.published_at))&&now>=Date.parse(x.published_at)&&now-Date.parse(x.published_at)<3600000);
 urgentBox.hidden=!active.length;urgentBox.replaceChildren();
 if(active.length){
  urgentBox.append(document.createTextNode('عاجل | '));
  active.forEach((item,i)=>{
   if(i)urgentBox.append(document.createTextNode(' ◆ '));
   const url=safeUrl(item.url)||safeUrl(item.source_url);
   if(url){const a=document.createElement('a');a.href=url;a.textContent=item.title;a.target='_blank';a.rel='noopener noreferrer';a.style.color='inherit';urgentBox.append(a);}
   else urgentBox.append(document.createTextNode(item.title));
  });
 }
}
track.addEventListener('animationiteration',speed);
window.addEventListener('resize',speed);
speed();refresh();drawUrgent();
window.setInterval(refresh,90000);
window.setInterval(drawUrgent,1000);
})();
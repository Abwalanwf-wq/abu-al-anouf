(function(w){
'use strict';
const ROOT='https://abwalanwf-wq.github.io/abu-al-anouf/';
function url(value){try{const u=new URL(value,ROOT);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password?u:null;}catch{return null;}}
function hashText(value){let a=2166136261,b=0;for(const char of String(value)){const n=char.codePointAt(0);a=Math.imul(a^n,16777619);b=Math.imul(b,31)+n|0;}return (a>>>0).toString(36)+'-'+(b>>>0).toString(36);}
function key(value){const u=url(value);if(!u)return '';for(const name of [...u.searchParams.keys()])if(/^utm_|^fbclid$|^gclid$/i.test(name))u.searchParams.delete(name);return hashText(u.href);}
function itemKey(item,items){
 const base=key(item&&item.url);if(!base)return '';
 if(!Array.isArray(items))return base;
 const matches=items.filter(x=>x&&key(x.url)===base&&(!item.status||!x.status||x.status===item.status));
 if(matches.length<2)return base;
 const stamp=item.published_at||item.source_published_at||item.event_date||'';
 return hashText([base,item.title||'',stamp,item.source||''].join('\\n'));
}
function permalink(item,opts={}){
 if(opts.static){const u=url(item.url);return u?.href??'';}
 const id=itemKey(item,opts.items);if(!id)return '';
 const u=new URL('story.html',ROOT);u.searchParams.set('id',id);
 if(/^\d{4}-\d{2}-\d{2}$/.test(opts.date??''))u.searchParams.set('date',opts.date);
 return u.href;
}
function message(item,opts={}){const link=permalink(item,opts);if(!link)return '';return [item.title,opts.summary===false?'':item.summary,link].filter(Boolean).join('\n\n');}
function whatsapp(item,opts){const m=message(item,opts);return m?'https://wa.me/?text='+encodeURIComponent(m):'';}
function button(item,opts){const href=whatsapp(item,opts);if(!href)return null;const a=document.createElement('a');a.className='aan-whatsapp-story';a.href=href;a.target='_blank';a.rel='noopener noreferrer';a.textContent='مشاركة الخبر على واتساب';a.setAttribute('aria-label',a.textContent+': '+item.title);return a;}
function decorate(selector){
 for(const [i,article] of [...document.querySelectorAll(selector)].entries()){
  if(article.querySelector('.aan-whatsapp-story'))continue;
  const title=(article.dataset.newsTitle||article.querySelector('h2,h3,h4')?.textContent||'').trim();
  if(!title)continue;
  if(!article.id)article.id='article-'+key(location.href+'#'+title+'-'+i);
  const direct=new URL(location.pathname,ROOT);direct.hash=article.id;
  const a=button({title,url:direct.href},{static:true});if(a)article.append(a);
 }
}
const style=document.createElement('style');style.textContent='.aan-whatsapp-story{background:#086b50!important;color:#fff!important;display:inline-flex!important;align-items:center;min-height:44px;padding:.4rem .8rem;margin:.6rem .15rem .2rem;border-radius:7px;font-weight:700;text-decoration:none!important}.aan-whatsapp-story:focus-visible{outline:3px solid #d9ac53;outline-offset:3px}';document.head.append(style);
w.AANShare={key,itemKey,permalink,message,whatsapp,button,decorate};
})(window);
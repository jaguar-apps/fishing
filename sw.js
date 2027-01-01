// بيخلي الأب يفتح من غير نت. أرقام التوقعات بيحفظها الأب نفسه.
const C='dalil-21',CORE=['./','privacy.html','manifest.webmanifest','icon-192.png','icon-512.png','fonts/alexandria-arabic.woff2','fonts/alexandria-latin.woff2'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(CORE)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('dalil-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const r=e.request,u=new URL(r.url);if(r.method!=='GET')return;if(u.origin===location.origin&&u.pathname.endsWith('/remind.ics')){const d=u.searchParams.get('d')||'';if(d.startsWith('BEGIN:VCALENDAR'))e.respondWith(new Response(d,{headers:{'Content-Type':'text/calendar; charset=utf-8','Content-Disposition':'inline; filename="bisaria.ics"'}}));return}if(u.pathname.endsWith('/version.json'))return;
 const own=u.origin===location.origin,lib=['cdnjs.cloudflare.com','fonts.googleapis.com','fonts.gstatic.com','upload.wikimedia.org'].includes(u.hostname);
 if(!own&&!lib)return;
 const net=()=>(own?fetch(r,{cache:'no-cache'}):fetch(r)).then(x=>{if(x.ok||(x.type==='opaque'&&u.hostname!=='upload.wikimedia.org')){const y=x.clone();e.waitUntil(caches.open(C).then(c=>c.put(r,y)))}return x});
 if(lib){e.respondWith(caches.match(r).then(x=>x||net()));return}
 // الصفحة نفسها: الجديد أولًا، ولو النت ضعيف المحفوظ
 e.respondWith(caches.match(r,{ignoreSearch:true}).then(hit=>{const n=net();if(!hit)return n;return Promise.race([n,new Promise(y=>setTimeout(()=>y(hit),4000))]).catch(()=>hit)}));
});
// لما يدوس على التنبيه نفتح الأب
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(self.clients.matchAll({type:'window',includeUncontrolled:true}).then(c=>c.length?c[0].focus():self.clients.openWindow('./')))});

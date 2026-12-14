const key='sumak-v10';
self.addEventListener('install',e=>e.waitUntil(caches.open(key).then(c=>c.addAll(['/','/style.css','/app.js','/quantities.js','/tools.js','/koken.js','/profiles.js','/icon.png']))))
self.addEventListener('fetch',e=>{
 if(e.request.method!='GET'||new URL(e.request.url).pathname.startsWith('/api/'))return;
 e.respondWith(fetch(e.request).catch(()=>caches.match(e.request)))
})

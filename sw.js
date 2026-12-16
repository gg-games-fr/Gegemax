const root=new URL('./',self.location.href).href
const cacheName='gegemax-shell-v1'
self.addEventListener('install',event=>event.waitUntil(
 caches.open(cacheName).then(cache=>cache.addAll([root,'manifest.webmanifest','icon-192.png','icon-512.png']))
))
self.addEventListener('fetch',event=>{
 const req=event.request
 if(req.method!=='GET'||!req.url.startsWith(root))return
 const url=new URL(req.url)
 if(![root,root+'index.html',root+'manifest.webmanifest',root+'icon-192.png',root+'icon-512.png'].includes(url.origin+url.pathname))return
 const key=req.mode==='navigate'?root:req.url
 event.respondWith((async()=>{
  const cache=await caches.open(cacheName)
  try{
   const response=await fetch(req)
   if(response.ok)await cache.put(key,response.clone()).catch(()=>{})
   return response
  }catch{return (await cache.match(key))||Response.error()}
 })())
})

// Only the lifecycle proof loads this file. Keep an actual transaction alive until its owning page closes.
import {OverlayStore} from '/engine/web/overlays.mjs';
self.onmessage=async({data})=>{
  const hooks={};hooks[data.stage]=a=>new Promise(()=>{
    self.postMessage({stage:data.stage});
    const keep=()=>{try{const q=a.store.get('__proof_keep_alive');q.onsuccess=keep;q.onerror=()=>{};}catch{}};keep();
  });
  try{const store=new OverlayStore(data.path,data.name,{hooks});await store.dispatch(data.packet);self.postMessage({error:'cut transaction completed before the page closed'});}
  catch(error){self.postMessage({error:error.message});}
};

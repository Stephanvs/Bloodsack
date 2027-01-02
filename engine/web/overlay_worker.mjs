import {OverlayStore,storageMessage} from './overlays.mjs';
let store;
self.onmessage=({data})=>{
  if(data.open){store=new OverlayStore(data.path,data.name,{onStatus:status=>self.postMessage({status})});
    void self.navigator?.storage?.persisted?.().then(kept=>{if(!kept)self.postMessage({status:'Saved ground uses this browser’s storage without a permanent-storage grant. Private windows discard it on close; clearing site data also removes it.'});}).catch(()=>{});return;}
  if(data.close){void store?.close().finally(()=>self.close());return;}
  if(!store){self.postMessage({id:data.id,why:'The browser saved-ground store has not opened.'});return;}
  void store.dispatch(data.packet,data.maxReply).then(bytes=>self.postMessage({id:data.id,bytes},[bytes.buffer]),error=>self.postMessage({id:data.id,why:storageMessage(error)}));
};

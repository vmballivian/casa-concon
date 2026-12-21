// Estado compartido entre la lista y el plano, y entre navegadores (Victor y Fiorenza).
// Se guarda en localStorage y se sincroniza con una fila de Supabase. Si la nube no responde,
// todo sigue funcionando en este navegador y se sube cuando vuelva.
(function(){
  const CFG={url:'https://oktywrxmljuucubcowdm.supabase.co',key:'sb_publishable_FODQcehrp5wfFf0FzFQyfA_BSpJGkBD',table:'fitlog',row:'casa-concon'};
  const LS='casa-concon-shared-v1';
  // tipo de mueble -> [ancho típico cm, fondo típico cm, es alfombra]
  const KINDS={'Cama / colchón':[180,200,0],'Cama niña':[105,190,0],'Cuna':[70,130,0],'Refrigerador':[70,70,0],'Lavadora / secadora':[60,60,0],
    'Cocina a gas':[55,60,0],'Lavavajillas':[60,60,0],'Sofá':[210,90,0],'Sofá seccional':[270,170,0],'Mesa de comedor':[160,90,0],'Silla de comedor':[45,50,0],
    'Escritorio':[120,60,0],'Escritorio regulable':[140,70,0],'Silla de escritorio':[65,65,0],'Velador':[45,40,0],'Cómoda':[100,45,0],'Librero / repisa':[80,30,0],
    'Rack TV':[150,40,0],'Mesa de centro':[100,60,0],'Poltrona / sillón':[80,85,0],'Alfombra':[200,290,1],'Mesa de terraza':[180,90,0],'Silla de comer':[60,75,0],
    'Mudador':[80,55,0],'Cama de perro':[110,80,0],'Mueble infantil':[80,40,0],'Otro mueble':[100,50,0]};
  const now=()=>Date.now();
  function blank(){return {picks:{},added:{},plan:{ts:0,r:null,p:[]}}}
  function loadLocal(){
    let s=null;try{s=JSON.parse(localStorage.getItem(LS))}catch(e){}
    if(!s||!s.picks){s=blank();
      try{(JSON.parse(localStorage.getItem('casa-concon-picks'))||[]).forEach(i=>{s.picks[i]=[1,1]})}catch(e){}
      try{const old=JSON.parse(localStorage.getItem('casa-concon-plano-v2'));if(old&&old.r)s.plan={ts:1,r:old.r,p:old.p||[]}}catch(e){}
    }
    if(!s.added)s.added={};if(!s.plan)s.plan={ts:0,r:null,p:[]};
    return s;
  }
  let st=loadLocal(),listeners=[],statusCb=null,pushTimer=null,dirty=false,busy=false,lastOk=0,online=null,paused=()=>false;
  function saveLocal(){try{localStorage.setItem(LS,JSON.stringify(st))}catch(e){}}
  // une dos estados: por cada casilla y cada producto gana el cambio más reciente; el plano entero, el más reciente
  function merge(a,b){
    const out=blank();
    [a,b].forEach(s=>{if(!s)return;
      Object.keys(s.picks||{}).forEach(i=>{const v=s.picks[i];if(!out.picks[i]||v[1]>out.picks[i][1])out.picks[i]=v});
      Object.keys(s.added||{}).forEach(i=>{const v=s.added[i];if(!out.added[i]||(v.ts||0)>(out.added[i].ts||0))out.added[i]=v});
      if(s.plan&&(s.plan.ts||0)>(out.plan.ts||0))out.plan=s.plan;});
    return out;
  }
  const hdr=()=>({'apikey':CFG.key,'Authorization':'Bearer '+CFG.key,'Content-Type':'application/json'});
  async function pull(){
    const r=await fetch(CFG.url+'/rest/v1/'+CFG.table+'?user_id=eq.'+CFG.row+'&select=data',{headers:hdr(),cache:'no-store'});
    if(!r.ok)throw new Error('pull '+r.status);
    const j=await r.json();return j.length?j[0].data:null;
  }
  async function push(data){
    const r=await fetch(CFG.url+'/rest/v1/'+CFG.table+'?on_conflict=user_id',{method:'POST',headers:Object.assign(hdr(),{'Prefer':'resolution=merge-duplicates,return=minimal'}),
      body:JSON.stringify({user_id:CFG.row,data:data,updated_at:new Date().toISOString()})});
    if(!r.ok)throw new Error('push '+r.status);
  }
  function setStatus(ok){online=ok;if(ok)lastOk=now();if(statusCb)statusCb(ok,lastOk)}
  async function syncNow(){
    if(busy)return;busy=true;
    try{
      const remote=await pull();
      const before=JSON.stringify(st);
      const wasDirty=dirty;dirty=false;
      if(!paused()){st=merge(st,remote);saveLocal();}
      if(wasDirty||!remote||JSON.stringify(merge(remote,null))!==JSON.stringify(merge(st,null)))await push(st);
      setStatus(true);
      if(JSON.stringify(st)!==before)listeners.forEach(f=>{try{f(st)}catch(e){console.error(e)}});
    }catch(e){setStatus(false)}
    busy=false;
  }
  function changed(){saveLocal();dirty=true;clearTimeout(pushTimer);pushTimer=setTimeout(syncNow,700)}
  function norm(p){ // producto agregado a mano o pegado desde Claude -> forma interna
    const g=(...k)=>{for(const x of k){if(p[x]!==undefined&&p[x]!==null&&p[x]!=='')return p[x]}return ''};
    const num=v=>{const n=parseFloat(String(v).replace(/[^\d.,]/g,'').replace(/\.(?=\d{3})/g,'').replace(',','.'));return isFinite(n)?n:0};
    const url=String(g('url','link','enlace')).trim(),name=String(g('nombre','name','producto','titulo','título')).trim();
    if(!name&&!url)return null;
    let kind=String(g('tipo','kind','categoria','categoría')).trim();
    if(kind&&!KINDS[kind]){const f=Object.keys(KINDS).find(k=>k.toLowerCase().includes(kind.toLowerCase())||kind.toLowerCase().includes(k.toLowerCase().split(' ')[0]));kind=f||''}
    let id='a';const src=url||name;let h=5381;for(let i=0;i<src.length;i++)h=((h*33)^src.charCodeAt(i))>>>0;id+=h.toString(16);
    return {i:id,n:name||url,s:String(g('tienda','store','retailer')).trim(),u:url,p:Math.round(num(g('precio','price','precio_clp'))),k:kind,
      w:num(g('ancho_cm','ancho','width','w')),d:num(g('fondo_cm','fondo','profundidad','depth','d')),m:String(g('imagen','image','foto','img')).trim(),
      note:String(g('nota','note','notas')).trim(),by:String(g('by','quien')||localStorage.getItem('casa-concon-who')||'').trim(),ts:now(),del:0};
  }
  window.CasaSync={
    KINDS:KINDS,
    get state(){return st},
    picks(){return new Set(Object.keys(st.picks).filter(i=>st.picks[i][0]))},
    setPick(id,on){st.picks[id]=[on?1:0,now()];changed()},
    clearPicks(){Object.keys(st.picks).forEach(i=>{if(st.picks[i][0])st.picks[i]=[0,now()]});changed()},
    added(){return Object.values(st.added).filter(a=>!a.del).sort((a,b)=>b.ts-a.ts)},
    addProducts(list){const ok=[];list.forEach(p=>{const n=norm(p);if(n){st.added[n.i]=n;st.picks[n.i]=[1,now()];ok.push(n)}});if(ok.length)changed();return ok},
    removeAdded(id){if(st.added[id]){st.added[id]=Object.assign({},st.added[id],{del:1,ts:now()});st.picks[id]=[0,now()];changed()}},
    plan(){return st.plan},
    setPlan(r,p){const s=JSON.stringify([r,p]);if(s===JSON.stringify([st.plan.r,st.plan.p]))return;st.plan={ts:now(),r:JSON.parse(JSON.stringify(r)),p:JSON.parse(JSON.stringify(p))};changed()},
    onChange(f){listeners.push(f)},onStatus(f){statusCb=f;if(online!==null)f(online,lastOk)},
    pauseWhile(f){paused=f},
    syncNow:syncNow,
    start(){syncNow();setInterval(()=>{if(!document.hidden)syncNow()},6000);document.addEventListener('visibilitychange',()=>{if(!document.hidden)syncNow()});
      window.addEventListener('storage',ev=>{if(ev.key===LS){st=loadLocal();listeners.forEach(f=>f(st))}})}
  };
})();

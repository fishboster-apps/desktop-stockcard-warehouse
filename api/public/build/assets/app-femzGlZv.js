var e=null;function t(){return e||(e=new Promise((e,t)=>{let n=indexedDB.open(`stockcard_pwa_db`,2);n.onupgradeneeded=e=>{let t=e.target.result;if(!t.objectStoreNames.contains(`items`)){let e=t.createObjectStore(`items`,{keyPath:`uuid`});e.createIndex(`type`,`type`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1})}if(t.objectStoreNames.contains(`transactions`)){let t=e.target.transaction.objectStore(`transactions`);t.indexNames.contains(`bulk_group_uuid`)||t.createIndex(`bulk_group_uuid`,`bulk_group_uuid`,{unique:!1})}else{let e=t.createObjectStore(`transactions`,{keyPath:`uuid`});e.createIndex(`item_uuid`,`item_uuid`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1}),e.createIndex(`bulk_group_uuid`,`bulk_group_uuid`,{unique:!1})}t.objectStoreNames.contains(`meta`)||t.createObjectStore(`meta`,{keyPath:`key`})},n.onsuccess=()=>e(n.result),n.onerror=()=>t(n.error)}),e)}async function n(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(e,`readonly`).objectStore(e).getAll();i.onsuccess=()=>t(i.result||[]),i.onerror=()=>r(i.error)})}async function r(e,n,r){let i=await t();return new Promise((t,a)=>{let o=i.transaction(e,`readonly`).objectStore(e).index(n).getAll(IDBKeyRange.only(r));o.onsuccess=()=>t(o.result||[]),o.onerror=()=>a(o.error)})}async function i({items:e=[],transactions:n=[],meta:r=[]}={}){let i=[[`items`,e],[`transactions`,n],[`meta`,r]].filter(([,e])=>Array.isArray(e)&&e.length>0);if(i.length===0)return;let a=i.map(([e])=>e),o=await t();return new Promise((e,t)=>{let n=o.transaction(a,`readwrite`),r=!1,s=e=>{r||(r=!0,t(e||n.error||Error(`Transaksi IndexedDB dibatalkan.`)))};n.oncomplete=()=>{r||(r=!0,e())},n.onerror=()=>s(n.error),n.onabort=()=>s(n.error);try{for(let[e,t]of i){let r=n.objectStore(e);for(let e of t)r.put(e)}}catch(e){try{n.abort()}catch{}s(e)}})}async function a(e){return(await n(e)).filter(e=>e.is_dirty===1||e.is_dirty===!0)}async function o(){let[e,t]=await Promise.all([a(`items`),a(`transactions`)]);return e.length+t.length}async function s(e,n){if(!n||n.length===0)return;let r=await t();return new Promise((t,i)=>{let a=r.transaction(e,`readwrite`),o=a.objectStore(e);for(let e of n){let t=o.get(e);t.onsuccess=()=>{let e=t.result;e&&(e.is_dirty=0,o.put(e))}}a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function c(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(`meta`,`readonly`).objectStore(`meta`).get(e);i.onsuccess=()=>t(i.result?i.result.value:null),i.onerror=()=>r(i.error)})}async function l(e,n){let r=await t();return new Promise((t,i)=>{let a=r.transaction(`meta`,`readwrite`);a.objectStore(`meta`).put({key:e,value:n}),a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function u(){let e=await t();return new Promise((t,n)=>{let r=e.transaction([`items`,`transactions`,`meta`],`readwrite`);r.objectStore(`items`).clear(),r.objectStore(`transactions`).clear(),r.objectStore(`meta`).clear(),r.oncomplete=()=>t(),r.onerror=()=>n(r.error)})}var d=`sync_logs`,f=15e3;function p(e){return new Promise(t=>setTimeout(t,e))}var m=!1,h=!1;function g(e){window.__pwaIsSyncing&&(e.preventDefault(),e.returnValue=``)}function _(e){typeof window<`u`&&window.addEventListener&&(e&&!h?(window.addEventListener(`beforeunload`,g),h=!0):!e&&h&&(window.removeEventListener(`beforeunload`,g),h=!1))}function v(e,t=2){if(!e)return null;let n=Date.parse(e);return Number.isNaN(n)?e:new Date(n-t*1e3).toISOString()}async function y(){try{let e=await c(d);return Array.isArray(e)?e:[]}catch{return[]}}async function b(e){try{let t=await y();await l(d,[{at:new Date().toISOString(),...e},...t].slice(0,10))}catch{}}function x(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}async function S(e,t={},n=f){let r=new AbortController,i=setTimeout(()=>r.abort(),n);try{return await fetch(e,{...t,signal:r.signal})}catch(e){if(e&&e.name===`AbortError`){let e=Error(`Koneksi timeout (${Math.round(n/1e3)} detik).`);throw e.code=`timeout`,e.retryable=!0,e.status=null,e}let t=Error(`Koneksi jaringan gagal. Periksa internet Anda.`);throw t.code=`network`,t.retryable=!0,t.status=null,t}finally{clearTimeout(i)}}function C(e,t){if(e&&e.errors&&typeof e.errors==`object`){let t=Object.keys(e.errors)[0],n=t?e.errors[t]:null;if(Array.isArray(n)&&n[0])return`${t}: ${n[0]}`}return e&&typeof e.message==`string`&&e.message.trim()!==``?e.message.trim():t}async function w(e,t){let n=null;try{n=await e.json()}catch{n=null}let r=e.status;if(r===401||r===403){let e=Error(`Sesi tidak aktif (${r}). Silakan scan ulang QR.`);return e.code=`auth`,e.status=r,e.retryable=!1,e}if(r===422){let e=C(n,`Data ditolak server (${t} 422).`),i=Error(e);return i.code=`validation`,i.status=r,i.retryable=!1,i}if(r===429){let e=Error(`Server sedang sibuk (429). Data lokal tetap aman.`);return e.code=`rate_limit`,e.status=r,e.retryable=!0,e}let i=Error(r>=500?`Server bermasalah (${r}). Data lokal tetap aman.`:`${t} gagal (${r}).`);return i.code=r>=500?`server`:`http`,i.status=r,i.retryable=r>=500,i}function T(e){let t=document.getElementById(`pwa-toast`);t&&(t.textContent=e,t.hidden=!1,clearTimeout(window.__pwaToastTimer),window.__pwaToastTimer=setTimeout(()=>{t.hidden=!0},2e3))}var E=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m2 2 20 20"></path>
    <path d="M5 5a1 1 0 0 0-1 1v7c0 5 3.5 7.5 7.67 8.94a1 1 0 0 0 .67.01c2.35-.82 4.48-1.97 5.9-3.71"></path>
    <path d="M9.309 3.652A12.252 12.252 0 0 0 11.24 2.28a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1v7a9.784 9.784 0 0 1-.08 1.264"></path>
  </svg>
`;async function D(){let e=await o(),t=e>0;t||await u();let n=document.getElementById(`view-container`),r=document.querySelector(`.pwa-bottom-nav`),i=document.getElementById(`sync-banner`),a=document.querySelector(`.pwa-topbar-actions`),s=document.getElementById(`topbar-warehouse`),c=document.getElementById(`pwa-main`);i&&(i.hidden=!0),r&&(r.style.display=`none`),a&&(a.style.display=`none`),s&&(s.textContent=`Kartu Stok`),c&&c.classList.add(`is-unauth`);let l=t?`Ada <strong>${e} data lokal aman</strong> belum terkirim; scan ulang QR untuk melanjutkan.`:`Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.`;n&&(n.innerHTML=`
      <div class="pwa-unauth-wrap">
        <section class="pwa-card pwa-unauth-card" aria-labelledby="session-expired-title">
          <div class="pwa-unauth-icon">${E}</div>
          <h1 class="pwa-unauth-title" id="session-expired-title">Sesi Tidak Aktif</h1>
          <p class="pwa-unauth-text">
            ${l}
          </p>
          <div class="pwa-unauth-note">
            Untuk keamanan, akses hanya dapat dibuka melalui QR Code baru dari Desktop.
          </div>
        </section>
      </div>
    `)}async function O(){let e=navigator.onLine,t=await o(),n=document.getElementById(`status-chip`),r=document.getElementById(`status-text`),i=document.getElementById(`sync-banner`),a=document.getElementById(`sync-banner-text`),s=document.getElementById(`btn-topbar-sync`),l=!!window.__pwaIsSyncing;s&&(s.classList.toggle(`has-dirty`,t>0),s.classList.toggle(`is-syncing`,l),s.disabled=!e||l,s.title=e?l?`Sedang menyinkronkan...`:t>0?`Sinkronkan (${t} perubahan belum dikirim)`:`Sinkronkan data`:`Offline — tidak dapat sinkron`),n&&r&&(e?l?(n.classList.remove(`is-warn`),r.textContent=`Sinkron...`):t>0?(n.classList.add(`is-warn`),r.textContent=`Belum sync: ${t}`):(n.classList.remove(`is-warn`),r.textContent=`Online`):(n.classList.add(`is-warn`),r.textContent=t>0?`Offline • Belum sync: ${t}`:`Offline`));let u=await c(`last_sync_at`),d=e&&t>0&&!l,f=e&&!u&&t===0&&!l;return window.__pwaSyncLocked=d,i&&a&&(i.hidden=!(d||f),d?a.textContent=`Koneksi internet tersedia dan ada ${t} perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.`:f&&(a.textContent=`Perangkat baru — tekan Sync Sekarang untuk memuat data gudang.`)),document.querySelectorAll(`[data-requires-sync-unlocked]`).forEach(e=>{e.disabled=d||l}),{isOnline:e,dirtyCount:t,mustSync:d,needsInitialSync:f,isSyncing:l}}async function ee({mode:e=`manual`,onStatus:t=null}={}){let n=e===`auto`?1e4:f,r=0,o=0;try{let l=await a(`items`),u=await a(`transactions`);for(let i=0;i<l.length;i+=100){let a=l.slice(i,i+100).map(({is_dirty:e,...t})=>t);if(a.length===0)break;t?.(`Menyinkronkan barang...`);let o=await S(`/web-api/sync/push`,{method:`POST`,credentials:`same-origin`,headers:{"Content-Type":`application/json`,Accept:`application/json`,"X-CSRF-TOKEN":x()},body:JSON.stringify({items:a,transactions:[]})},n);if(o.status===401||o.status===403){let t=await w(o,`Push`);return await b({mode:e,pushed:r,pulled:0,status:`error`,code:o.status,message:t.message}),await D(),{ok:!1,abortFollowup:!0,error:t}}if(!o.ok)throw await w(o,`Push`);let c=await o.json(),u=Array.isArray(c.synced_item_uuids)?c.synced_item_uuids:[];await s(`items`,u),r+=u.length,i+100<l.length&&await p(180)}for(let i=0;i<u.length;i+=100){let a=u.slice(i,i+100).map(({is_dirty:e,...t})=>t);if(a.length===0)break;t?.(`Menyinkronkan transaksi...`);let o=await S(`/web-api/sync/push`,{method:`POST`,credentials:`same-origin`,headers:{"Content-Type":`application/json`,Accept:`application/json`,"X-CSRF-TOKEN":x()},body:JSON.stringify({items:[],transactions:a})},n);if(o.status===401||o.status===403){let t=await w(o,`Push`);return await b({mode:e,pushed:r,pulled:0,status:`error`,code:o.status,message:t.message}),await D(),{ok:!1,abortFollowup:!0,error:t}}if(!o.ok)throw await w(o,`Push`);let c=await o.json(),l=Array.isArray(c.synced_transaction_uuids)?c.synced_transaction_uuids:[];await s(`transactions`,l),r+=l.length,i+100<u.length&&await p(180)}let d=await c(`last_sync_at`),f=!d,m=v(d,2),h=1,g=1,_=null,y=!0,C=[],T=[],E=document.getElementById(`status-text`);for(;y;){let a=`Memuat data... hal. ${h}`;t?.(a),E&&(h>1||f)&&(E.textContent=a);let s=new URLSearchParams({items_page:String(h),transactions_page:String(g),per_page:`100`});m&&s.set(`since`,m);let c=await S(`/web-api/sync/pull?${s.toString()}`,{method:`GET`,credentials:`same-origin`,headers:{Accept:`application/json`}},n);if(c.status===401||c.status===403){let t=await w(c,`Pull`);return await b({mode:e,pushed:r,pulled:o,status:`error`,code:c.status,message:t.message}),await D(),{ok:!1,abortFollowup:!0,error:t}}if(!c.ok)throw await w(c,`Pull`);let l=await c.json();!_&&l.server_time&&(_=l.server_time);let u=(l.items||[]).map(e=>({...e,is_dirty:0})),d=(l.transactions||[]).map(e=>({...e,bulk_group_uuid:e.bulk_group_uuid||null,created_by_username:e.username||e.created_by_username||null,is_dirty:0}));f?(await i({items:u,transactions:d}),o+=u.length+d.length):(C.push(...u),T.push(...d)),y=!!l.has_more,y&&(h+=1,g+=1)}let O=_?[{key:`last_sync_at`,value:_}]:[];return f?O.length>0&&await i({meta:O}):(o=C.length+T.length,await i({items:C,transactions:T,meta:O})),await b({mode:e,pushed:r,pulled:o,status:`ok`,code:200,message:`OK`}),{ok:!0,abortFollowup:!1,pushed:r,pulled:o}}catch(t){let n=t?.code||t?.status||`error`,i=t?.message||`Gagal melakukan sinkronisasi`;return await b({mode:e,pushed:r,pulled:o,status:`error`,code:n,message:i}),{ok:!1,abortFollowup:n===`auth`||n===`rate_limit`||n===`validation`,error:t}}}async function k({mode:e=`manual`,onStatus:t=null,silentToast:n=!1}={}){if(window.__pwaIsSyncing)return m=!0,{ok:!1,queued:!0};if(!navigator.onLine)return await b({mode:e,pushed:0,pulled:0,status:`offline`,code:`offline`,message:`Offline`}),n||T(`Sedang offline. Hubungkan internet untuk sync.`),{ok:!1,offline:!0};window.__pwaIsSyncing=!0,m=!1,_(!0);let r=document.getElementById(`btn-banner-sync`),i=document.getElementById(`btn-topbar-sync`);r&&(r.disabled=!0),i&&(i.disabled=!0,i.classList.add(`is-syncing`)),await O();let a={ok:!1,abortFollowup:!1};try{let r=e,i=!0;for(;i;)a=await ee({mode:r,onStatus:t}),m&&!a.abortFollowup&&navigator.onLine?(m=!1,r=`auto`,i=!0):(m=!1,i=!1);return n||(a.ok?T(`Sinkronisasi selesai`):a.error?.code!==`auth`&&T(a.error?.message||`Gagal melakukan sinkronisasi`)),a}finally{window.__pwaIsSyncing=!1,m=!1,_(!1),r&&(r.disabled=!1),i&&(i.classList.remove(`is-syncing`),i.disabled=!navigator.onLine),await O()}}async function te(e={}){return!!(await k(e)).ok}async function A(e,{onSyncStart:t=null,onSyncEnd:n=null,onStatus:r=null}={}){let i=await e();if(!navigator.onLine)return await O(),T(`Tersimpan lokal (offline)`),{saved:!0,synced:!1,offline:!0,result:i};t?.();let a;try{a=await k({mode:`auto`,onStatus:r,silentToast:!0})}finally{n?.()}return a.ok?(T(`Tersimpan & tersinkron`),{saved:!0,synced:!0,offline:!1,result:i}):a.queued?{saved:!0,synced:!1,queued:!0,offline:!1,result:i}:(a.error?.code===`auth`||(a.error?.code===`validation`?T(`Tersimpan lokal. ${a.error.message}`):T(`Tersimpan lokal. Gagal kirim ke server`)),{saved:!0,synced:!1,offline:!1,error:a.error,result:i})}function j(){return typeof crypto<`u`&&typeof crypto.randomUUID==`function`?crypto.randomUUID():`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`.replace(/[xy]/g,e=>{let t=Math.random()*16|0;return(e===`x`?t:t&3|8).toString(16)})}function M(){return new Date().toISOString()}function N(e){let t=Number(e)||0;return new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:2}).format(t)}function P(e){let t=Number(e)||0;return`Rp `+new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:0}).format(t)}async function ne({type:e=null,search:t=``,category:r=``}={}){let[i,a]=await Promise.all([n(`items`),n(`transactions`)]),o=new Map;for(let e of a){if(e.deleted_at)continue;let t=o.get(e.item_uuid)||0;o.set(e.item_uuid,t+(Number(e.in_qty)||0)-(Number(e.out_qty)||0))}let s=t.trim().toLowerCase(),c=r.trim().toLowerCase();return i.filter(t=>{if(t.deleted_at||e&&t.type!==e||c&&(t.category||``).toLowerCase()!==c)return!1;if(s){let e=(t.name||``).toLowerCase().includes(s),n=(t.code||``).toLowerCase().includes(s);if(!e&&!n)return!1}return!0}).map(e=>({...e,balance:o.get(e.uuid)||0})).sort((e,t)=>(e.name||``).localeCompare(t.name||``,`id`))}async function re(e=null){let t=await n(`items`),r=new Set;for(let n of t)n.deleted_at||e&&n.type!==e||n.category&&n.category.trim()!==``&&r.add(n.category.trim());return Array.from(r).sort((e,t)=>e.localeCompare(t,`id`))}async function ie(e){let t=(await n(`items`)).find(t=>t.uuid===e&&!t.deleted_at);if(!t)return null;let i=await r(`transactions`,`item_uuid`,e),a=0;for(let e of i)e.deleted_at||(a+=(Number(e.in_qty)||0)-(Number(e.out_qty)||0));return{...t,balance:a}}async function ae(e,t=null){let r=await n(`items`),i=M(),a=t?r.find(e=>e.uuid===t):null,o={uuid:a?a.uuid:j(),type:e.type||a?.type||`FINISHED_GOODS`,code:(e.code||``).trim()||null,name:(e.name||``).trim(),unit:(e.unit||``).trim()||null,category:(e.category||``).trim()||null,notes:(e.notes||``).trim()||null,latest_price:Number(e.latest_price??a?.latest_price??0)||0,updated_at:i,deleted_at:null,is_dirty:1};return await putMany(`items`,[o]),o}async function oe(e){let[t,r]=await Promise.all([n(`items`),n(`transactions`)]),a=t.find(t=>t.uuid===e);if(!a)return;let o=M();await i({items:[{...a,deleted_at:o,updated_at:o,is_dirty:1}],transactions:r.filter(t=>t.item_uuid===e&&!t.deleted_at).map(e=>({...e,deleted_at:o,updated_at:o,is_dirty:1}))})}async function se(e){let t=(await r(`transactions`,`item_uuid`,e)).filter(e=>!e.deleted_at).sort((e,t)=>{let n=(e.date||``).localeCompare(t.date||``);return n===0?(e.updated_at||``).localeCompare(t.updated_at||``):n}),n=0;return t.map(e=>(n+=(Number(e.in_qty)||0)-(Number(e.out_qty)||0),{...e,running_balance:n}))}async function ce(e,t=null){let[r,a]=await Promise.all([n(`items`),n(`transactions`)]),o=r.find(t=>t.uuid===e.item_uuid);if(!o)throw Error(`Barang tidak ditemukan.`);let s=M(),l=t?a.find(e=>e.uuid===t):null,u=Number(e.in_qty)||0,d=Number(e.out_qty)||0,f=u>0?u:d,p=Number(e.unit_price??o.latest_price??0)||0,m=f*p,h={uuid:l?l.uuid:j(),item_uuid:o.uuid,bulk_group_uuid:l?l.bulk_group_uuid??null:null,created_by_username:l?l.created_by_username??null:(await c(`session_info`))?.username||null,date:e.date,description:(e.description||``).trim(),distribution:(e.distribution||``).trim()||null,exp:(e.exp||``).trim()||null,batch_no:(e.batch_no||``).trim()||null,notes:(e.notes||``).trim()||null,in_qty:u,out_qty:d,unit_price:p,total_price:m,updated_at:s,deleted_at:null,is_dirty:1},g=[];return!l&&u>0&&o.type===`RAW_MATERIAL`&&p>0&&p!==Number(o.latest_price||0)&&g.push({...o,latest_price:p,updated_at:s,is_dirty:1}),await i({transactions:[h],items:g}),h}async function le(e){let[t,r]=await Promise.all([n(`items`),c(`session_info`)]),a=new Map(t.map(e=>[e.uuid,e])),o=M(),s=j(),l=r?.username||null,u=[],d=new Map;for(let t of e){let e=a.get(t.item_uuid);if(!e)continue;let n=Number(t.in_qty)||0,r=Number(t.out_qty)||0,i=n>0?n:r;if(i<=0)continue;let c=Number(t.unit_price??e.latest_price??0)||0;u.push({uuid:j(),item_uuid:e.uuid,bulk_group_uuid:t.bulk_group_uuid||s,created_by_username:t.created_by_username||l,date:t.date,description:(t.description||``).trim(),distribution:(t.distribution||``).trim()||null,exp:(t.exp||``).trim()||null,batch_no:(t.batch_no||``).trim()||null,notes:(t.notes||``).trim()||null,in_qty:n,out_qty:r,unit_price:c,total_price:i*c,updated_at:o,deleted_at:null,is_dirty:1}),n>0&&e.type===`RAW_MATERIAL`&&c>0&&c!==Number(e.latest_price||0)&&d.set(e.uuid,{...e,latest_price:c,updated_at:o,is_dirty:1})}return await i({transactions:u,items:Array.from(d.values())}),u.length}async function ue(e){if(!e||e.length===0)return;let t=await n(`transactions`),r=new Set(e),i=M(),a=t.filter(e=>r.has(e.uuid)&&!e.deleted_at).map(e=>({...e,deleted_at:i,updated_at:i,is_dirty:1}));await putMany(`transactions`,a)}async function de({direction:e=`ALL`,type:t=`ALL`}={}){let[r,i]=await Promise.all([n(`items`),n(`transactions`)]),a=new Map(r.map(e=>[e.uuid,e])),o=new Map;for(let n of i){if(n.deleted_at||!n.bulk_group_uuid)continue;let r=a.get(n.item_uuid)?.type||`FINISHED_GOODS`,i=Number(n.in_qty)>0?`IN`:`OUT`;if(e!==`ALL`&&i!==e||t!==`ALL`&&r!==t)continue;let s=o.get(n.bulk_group_uuid);s||(s={bulk_group_uuid:n.bulk_group_uuid,date:n.date||``,direction:i,item_type:r,description:n.description||``,distribution:n.distribution||``,item_count:0,total_value:0,created_by_username:n.created_by_username||null,updated_at:n.updated_at||``},o.set(n.bulk_group_uuid,s)),s.item_count+=1,r===`RAW_MATERIAL`&&(s.total_value+=Number(n.total_price)||0),(n.updated_at||``)>s.updated_at&&(s.updated_at=n.updated_at||``),!s.created_by_username&&n.created_by_username&&(s.created_by_username=n.created_by_username)}return Array.from(o.values()).sort((e,t)=>{let n=(t.date||``).localeCompare(e.date||``);return n===0?(t.updated_at||``).localeCompare(e.updated_at||``):n})}async function fe(e){if(!e)return[];let[t,i]=await Promise.all([n(`items`),r(`transactions`,`bulk_group_uuid`,e)]),a=new Map(t.map(e=>[e.uuid,e]));return i.filter(e=>!e.deleted_at).map(e=>{let t=a.get(e.item_uuid);return{...e,item_name:t?.name||`(Barang tidak ditemukan)`,item_code:t?.code||null,item_unit:t?.unit||null,item_type:t?.type||`FINISHED_GOODS`}}).sort((e,t)=>(e.item_name||``).localeCompare(t.item_name||``,`id`))}async function pe(e){if(!e)return 0;let t=await r(`transactions`,`bulk_group_uuid`,e),n=M(),a=t.filter(e=>!e.deleted_at).map(e=>({...e,deleted_at:n,updated_at:n,is_dirty:1}));return a.length>0&&await i({transactions:a}),a.length}async function me(e){let[t,r]=await Promise.all([n(`items`),n(`transactions`)]),i=t.filter(e=>!e.deleted_at),a=new Map(i.map(e=>[e.uuid,e])),o=new Map,s=0,c=0;for(let t of r){if(t.deleted_at)continue;let n=o.get(t.item_uuid)||0;if(o.set(t.item_uuid,n+(Number(t.in_qty)||0)-(Number(t.out_qty)||0)),(t.date||``).startsWith(e)){s++;let e=a.get(t.item_uuid);e&&e.type===`RAW_MATERIAL`&&(Number(t.out_qty)||0)>0&&(c+=Number(t.total_price)||0)}}let l=i.map(e=>({...e,balance:o.get(e.uuid)||0})).filter(e=>e.balance<=0).sort((e,t)=>e.balance-t.balance);return{totalFinished:i.filter(e=>e.type===`FINISHED_GOODS`).length,totalRaw:i.filter(e=>e.type===`RAW_MATERIAL`).length,lowStockItems:l,monthTransCount:s,monthRawExpense:c}}function he(e){let t=String(e||``).match(/^(\d{4})-(\d{2})-(\d{2})$/);return t?`${t[3]}/${t[2]}/${t[1]}`:String(e||``)}var ge=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;async function _e({bulkGroupUuid:e,onChanged:t=null,onBackToHistory:n=null}={}){let r=document.getElementById(`pwa-sheet-overlay`);r&&r.remove();let i=await fe(e),a=i[0]||null,o=a?.item_type===`RAW_MATERIAL`,s=!a||Number(a.in_qty)>0,c=o?i.reduce((e,t)=>e+(Number(t.total_price)||0),0):0,l=document.createElement(`div`);l.id=`pwa-sheet-overlay`,l.className=`pwa-sheet-overlay`,l.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-detail-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="bulk-detail-title">Detail Rombongan</h2>
            ${a?`<span class="pwa-pill ${s?`is-in`:`is-out`}">${s?`Masuk`:`Keluar`}</span>`:``}
          </div>
          ${a?`<div class="pwa-row-sub pwa-tabular">${F(he(a.date))} · ${F(a.description)}${a.created_by_username?` · Oleh: ${F(a.created_by_username)}`:``}</div>`:``}
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ge}
        </button>
      </header>
      <div class="pwa-sheet-body">
        ${i.length===0?`<div class="pwa-empty">Rombongan ini sudah tidak memiliki baris aktif.</div>`:`
          ${o&&c>0?`<div class="pwa-submeta pwa-tabular" style="margin-bottom: 8px;">Total nilai: <strong>${P(c)}</strong></div>`:``}
          <div class="pwa-list">
            ${i.map(e=>{let t=Number(e.in_qty)>0?e.in_qty:e.out_qty,n=e.item_unit?` ${e.item_unit}`:``,r=[e.batch_no?`Batch: ${e.batch_no}`:``,o&&e.exp?`Exp: ${e.exp}`:!o&&e.distribution?`Distribusi: ${e.distribution}`:``].filter(Boolean).join(` · `);return`
                  <div class="pwa-row pwa-item-card" style="cursor: default;">
                    <div class="pwa-item-info">
                      <div class="pwa-item-name">${F(e.item_name)}</div>
                      ${r?`<div class="pwa-row-sub">${F(r)}</div>`:``}
                    </div>
                    <div class="pwa-item-bal pwa-tabular">
                      ${N(t)}<span class="pwa-unit">${F(n)}</span>
                    </div>
                  </div>
                `}).join(``)}
          </div>
        `}
      </div>
      <footer class="pwa-sheet-footer" style="display: flex; gap: 8px;">
        ${n?`<button type="button" class="btn btn-secondary" id="btn-bulk-back">Kembali</button>`:``}
        ${i.length>0?`<button type="button" class="btn btn-danger pwa-btn-block" id="btn-del-bulk-group" data-requires-sync-unlocked>Hapus Rombongan (${i.length})</button>`:`<button type="button" class="btn btn-secondary pwa-btn-block" id="btn-bulk-close-empty">Tutup</button>`}
      </footer>
    </section>
  `,document.body.appendChild(l);let u=()=>l.remove();l.querySelector(`#sheet-close`).addEventListener(`click`,u),l.querySelector(`#btn-bulk-close-empty`)?.addEventListener(`click`,u),l.addEventListener(`click`,e=>{e.target===l&&!window.__pwaIsSyncing&&u()}),l.querySelector(`#btn-bulk-back`)?.addEventListener(`click`,()=>{u(),n()});let d=l.querySelector(`#btn-del-bulk-group`);d&&(d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing),d.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing||window.__pwaSyncLocked||!confirm(`Hapus ${i.length} transaksi dari rombongan ini?`))return;d.disabled=!0,d.textContent=`Menyimpan...`;let n=null;try{n=await A(()=>pe(e),{onSyncStart:()=>{d.disabled=!0,d.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{d.textContent=`Hapus Rombongan (${i.length})`,d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){T(e?.message||`Gagal menghapus rombongan`),d.textContent=`Hapus Rombongan (${i.length})`,d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}u(),n?.error?.code!==`auth`&&t&&await t()}))}async function ve({onChanged:e=null}={}){let t=document.getElementById(`pwa-sheet-overlay`);t&&t.remove();let n=`ALL`,r=`ALL`,i=document.createElement(`div`);i.id=`pwa-sheet-overlay`,i.className=`pwa-sheet-overlay`,i.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-hist-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="bulk-hist-title">Riwayat Input Massal</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ge}
        </button>
      </header>
      <div class="pwa-sheet-body">
        <div class="pwa-toolbar-row" style="margin-bottom: 10px;">
          <select id="bh-dir" aria-label="Filter arah">
            <option value="ALL">Semua Arah</option>
            <option value="IN">Masuk</option>
            <option value="OUT">Keluar</option>
          </select>
          <select id="bh-type" aria-label="Filter tipe">
            <option value="ALL">Semua Tipe</option>
            <option value="FINISHED_GOODS">Produk Jadi</option>
            <option value="RAW_MATERIAL">Bahan Baku</option>
          </select>
        </div>
        <div id="bh-list" class="pwa-list"></div>
      </div>
    </section>
  `,document.body.appendChild(i);let a=()=>i.remove();i.querySelector(`#sheet-close`).addEventListener(`click`,a),i.addEventListener(`click`,e=>{e.target===i&&a()});let o=i.querySelector(`#bh-list`),s=async()=>{let t=await de({direction:n,type:r});t.length===0?o.innerHTML=`<div class="pwa-empty">Belum ada riwayat input massal.</div>`:(o.innerHTML=t.map(e=>{let t=e.direction===`IN`,n=e.item_type===`RAW_MATERIAL`,r=[he(e.date),n?`Bahan Baku`:`Produk Jadi`,`${e.item_count} item`,e.created_by_username?`Oleh: ${e.created_by_username}`:``].filter(Boolean);return`
          <button type="button" class="pwa-row pwa-item-card" data-group-uuid="${F(e.bulk_group_uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${F(e.description||`Input Massal`)}</div>
              <div class="pwa-row-sub pwa-tabular">${F(r.join(` · `))}</div>
              ${n&&e.total_value>0?`<div class="pwa-row-sub pwa-tabular">${P(e.total_value)}</div>`:``}
            </div>
            <span class="pwa-pill ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`}</span>
          </button>
        `}).join(``),o.querySelectorAll(`[data-group-uuid]`).forEach(t=>{t.addEventListener(`click`,()=>{_e({bulkGroupUuid:t.dataset.groupUuid,onChanged:e,onBackToHistory:()=>ve({onChanged:e})})})}))};i.querySelector(`#bh-dir`).addEventListener(`change`,e=>{n=e.target.value,s()}),i.querySelector(`#bh-type`).addEventListener(`change`,e=>{r=e.target.value,s()}),await s()}function F(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function ye(){return new Date().toISOString().slice(0,10)}function I(){return{item_uuid:``,batch_no:``,exp:``,qty:``,notes:``,unit_price:``,priceTouched:!1}}var be=`
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,xe=`
  <svg class="pwa-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function Se(e){return!!(e.item_uuid||String(e.batch_no||``).trim()||String(e.exp||``).trim()||String(e.qty||``).trim()||String(e.notes||``).trim()||e.priceTouched)}function L(e,t){return e.some(e=>String(e.notes||``).trim()!==``||t&&e.priceTouched)}async function R(e,{state:t}){let n=t.bulkMode||`IN`,r=t.bulkItemType||t.itemType||`FINISHED_GOODS`;t.bulkItemType=r;let i=r===`RAW_MATERIAL`,a=t.bulkDate||ye(),o=t.bulkDesc||``,s=t.bulkDist||``,c=!!t.bulkShowAdv;t.bulkRows&&t.bulkRows.length!==0||(t.bulkRows=[I()]);let l=await ne({type:r}),u=new Map(l.map(e=>[e.uuid,e])),d=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,f=!c&&L(t.bulkRows,i),p=()=>{let r=e.querySelector(`#btn-save-bulk`);if(!r)return;let i=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,a=n===`IN`?`Masuk`:`Keluar`;r.textContent=i>0?`Simpan Semua · ${a} (${i})`:`Simpan Semua (${a})`},m=()=>{let n=e.querySelector(`#btn-bulk-adv`),r=e.querySelector(`#bulk-adv-text`);if(!n||!r)return;let a=!c&&L(t.bulkRows,i);n.classList.toggle(`has-draft`,a),r.textContent=a?`Opsi Lanjutan (ada draft)`:`Opsi Lanjutan`};e.innerHTML=`
    <div class="pwa-bulk-wrap">
      <div class="pwa-bulk-top-bar">
        <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal" style="flex: 1;">
          <button type="button" role="tab" aria-selected="${String(n===`IN`)}" class="pwa-seg-btn ${n===`IN`?`is-active is-in`:``}" data-mode="IN">Masuk</button>
          <button type="button" role="tab" aria-selected="${String(n===`OUT`)}" class="pwa-seg-btn ${n===`OUT`?`is-active is-out`:``}" data-mode="OUT">Keluar</button>
        </div>
        <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-bulk-history">Riwayat</button>
      </div>

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        <div class="pwa-field">
          <label>Tipe Barang</label>
          <div class="pwa-segmented pwa-bulk-type-seg" role="tablist" aria-label="Tipe barang">
            <button type="button" role="tab" aria-selected="${String(!i)}" class="pwa-seg-btn ${i?``:`is-active`}" data-item-type="FINISHED_GOODS">Produk Jadi</button>
            <button type="button" role="tab" aria-selected="${String(i)}" class="pwa-seg-btn ${i?`is-active`:``}" data-item-type="RAW_MATERIAL">Bahan Baku</button>
          </div>
        </div>
        <div class="pwa-field">
          <label for="m-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="m-date" value="${F(a)}" class="pwa-tabular">
        </div>
        <div class="pwa-field" ${i?`style="margin-bottom: 0;"`:``}>
          <label for="m-desc">Keterangan Umum <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="m-desc" value="${F(o)}" placeholder="Misal: Penerimaan Supplier / Produksi">
        </div>
        ${i?``:`
          <div class="pwa-field" style="margin-bottom: 0;">
            <label for="m-dist-header">Distribusi</label>
            <input type="text" id="m-dist-header" value="${F(s)}" placeholder="Opsional (berlaku semua baris)">
          </div>
        `}
      </section>

      <div class="pwa-bulk-adv-bar">
        <button type="button" class="pwa-bulk-adv-btn ${c?`is-open`:``} ${f?`has-draft`:``}" id="btn-bulk-adv" aria-expanded="${String(c)}">
          <span id="bulk-adv-text">${f?`Opsi Lanjutan (ada draft)`:`Opsi Lanjutan`}</span>
          ${xe}
        </button>
        <span class="pwa-row-sub">${i?`Catatan & Harga`:`Catatan`}</span>
      </div>

      <div id="bulk-rows">
        ${t.bulkRows.map((e,n)=>{let r=u.get(e.item_uuid),a=r?.unit?`Jumlah (${F(r.unit)})`:`Jumlah`,o=e.priceTouched?e.unit_price:r?r.latest_price??0:``;return`
              <article class="pwa-card pwa-bulk-card" data-idx="${n}">
                <header class="pwa-bulk-head">
                  <strong>Barang #${n+1}</strong>
                  ${t.bulkRows.length>1?`<button type="button" class="pwa-bulk-remove btn-remove-row" data-idx="${n}" aria-label="Hapus Barang #${n+1}">${be}</button>`:``}
                </header>

                <div class="pwa-field">
                  <label for="m-item-${n}">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
                  <select id="m-item-${n}" class="m-item" data-idx="${n}">
                    <option value="">-- Pilih ${i?`Bahan Baku`:`Produk Jadi`} --</option>
                    ${l.map(t=>`<option value="${F(t.uuid)}" ${t.uuid===e.item_uuid?`selected`:``}>${F(t.name)} (${F(t.unit||`-`)})</option>`).join(``)}
                  </select>
                </div>

                ${i?`
                  <div class="pwa-field-row">
                    <div class="pwa-field">
                      <label for="m-batch-${n}">No. Batch</label>
                      <input type="text" id="m-batch-${n}" class="m-batch" data-idx="${n}" value="${F(e.batch_no)}" placeholder="Opsional">
                    </div>
                    <div class="pwa-field">
                      <label for="m-exp-${n}">Expired (Exp)</label>
                      <input type="text" id="m-exp-${n}" class="m-exp" data-idx="${n}" value="${F(e.exp)}" placeholder="Opsional">
                    </div>
                  </div>
                `:`
                  <div class="pwa-field">
                    <label for="m-batch-${n}">No. Batch</label>
                    <input type="text" id="m-batch-${n}" class="m-batch" data-idx="${n}" value="${F(e.batch_no)}" placeholder="Opsional">
                  </div>
                `}

                <div class="pwa-field" ${c?``:`style="margin-bottom: 0;"`}>
                  <label for="m-qty-${n}">${a} <span class="pwa-req" aria-hidden="true">*</span></label>
                  <input type="number" id="m-qty-${n}" class="num-right m-qty" data-idx="${n}" min="0.01" step="any" value="${F(e.qty)}" placeholder="0" inputmode="decimal">
                </div>

                ${c?`
                  <div class="pwa-bulk-adv-fields">
                    ${i?`
                      <div class="pwa-field">
                        <label for="m-price-${n}">Harga Satuan (Rp)</label>
                        <input type="number" id="m-price-${n}" class="num-right m-price" data-idx="${n}" min="0" step="1" value="${F(o)}" placeholder="0" inputmode="numeric">
                      </div>
                    `:``}
                    <div class="pwa-field" style="margin-bottom: 0;">
                      <label for="m-notes-${n}">Catatan</label>
                      <input type="text" id="m-notes-${n}" class="m-notes" data-idx="${n}" value="${F(e.notes)}" placeholder="Opsional">
                    </div>
                  </div>
                `:``}
              </article>
            `}).join(``)}
      </div>

      <button type="button" class="btn pwa-btn-dashed pwa-btn-block" id="btn-add-row" data-requires-sync-unlocked>
        + Tambah Barang
      </button>
    </div>

    <div class="pwa-bulk-footer">
      <button type="button" class="btn ${n===`IN`?`btn-in`:`btn-out`} pwa-btn-block pwa-btn-lg" id="btn-save-bulk" data-requires-sync-unlocked>
        ${d>0?`Simpan Semua · ${n===`IN`?`Masuk`:`Keluar`} (${d})`:`Simpan Semua (${n===`IN`?`Masuk`:`Keluar`})`}
      </button>
    </div>
  `,e.querySelectorAll(`[data-mode]`).forEach(n=>{n.addEventListener(`click`,()=>{t.bulkMode=n.dataset.mode,R(e,{state:t})})}),e.querySelectorAll(`[data-item-type]`).forEach(n=>{n.addEventListener(`click`,()=>{let i=n.dataset.itemType;i!==r&&(!t.bulkRows.some(Se)||confirm(`Ganti tipe barang akan mengosongkan baris saat ini. Lanjutkan?`))&&(t.bulkItemType=i,t.bulkRows=[I()],t.bulkDist=``,R(e,{state:t}))})}),e.querySelector(`#m-date`).addEventListener(`change`,e=>{t.bulkDate=e.target.value}),e.querySelector(`#m-desc`).addEventListener(`input`,e=>{t.bulkDesc=e.target.value});let h=e.querySelector(`#m-dist-header`);h&&h.addEventListener(`input`,e=>{t.bulkDist=e.target.value}),e.querySelector(`#btn-bulk-adv`).addEventListener(`click`,()=>{t.bulkShowAdv=!c,R(e,{state:t})}),e.querySelectorAll(`.m-item`).forEach(n=>{n.addEventListener(`change`,()=>{let r=Number(n.dataset.idx);t.bulkRows[r].item_uuid=n.value;let a=u.get(n.value);t.bulkRows[r].unit_price=a&&i?String(a.latest_price??0):``,t.bulkRows[r].priceTouched=!1,R(e,{state:t})})}),e.querySelectorAll(`.m-batch`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].batch_no=e.value})}),e.querySelectorAll(`.m-exp`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].exp=e.value})}),e.querySelectorAll(`.m-qty`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].qty=e.value,p()})}),e.querySelectorAll(`.m-price`).forEach(e=>{e.addEventListener(`input`,()=>{let n=Number(e.dataset.idx);t.bulkRows[n].unit_price=e.value,t.bulkRows[n].priceTouched=!0,m()})}),e.querySelectorAll(`.m-notes`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].notes=e.value,m()})}),e.querySelectorAll(`.btn-remove-row`).forEach(n=>{n.addEventListener(`click`,()=>{t.bulkRows.splice(Number(n.dataset.idx),1),R(e,{state:t})})});let g=e.querySelector(`#btn-bulk-history`);g&&g.addEventListener(`click`,()=>{ve({onChanged:()=>R(e,{state:t})})});let _=e.querySelector(`#btn-add-row`),v=e.querySelector(`#btn-save-bulk`),y=!1;_.addEventListener(`click`,()=>{y||window.__pwaIsSyncing||(t.bulkRows.push(I()),R(e,{state:t}))}),v.addEventListener(`click`,async()=>{if(y||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){T(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let r=(t.bulkDesc||``).trim();if(!r){T(`Keterangan umum wajib diisi`);return}let a=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0);if(a.length===0){T(`Pilih minimal 1 barang dengan jumlah > 0`);return}let o=!!t.bulkShowAdv;if(!o&&L(a,i)&&!confirm(`Opsi Lanjutan mati. Catatan/Harga tidak akan ikut disimpan. Tetap simpan?`))return;let s=a.map(e=>({item_uuid:e.item_uuid,date:t.bulkDate||ye(),description:r,batch_no:e.batch_no,distribution:i?``:t.bulkDist||``,exp:i?e.exp:``,notes:o?e.notes:``,in_qty:n===`IN`?Number(e.qty):0,out_qty:n===`OUT`?Number(e.qty):0,unit_price:i?o&&e.priceTouched&&e.unit_price!==``?Number(e.unit_price):void 0:0}));y=!0,v.disabled=!0,_.disabled=!0,v.textContent=`Menyimpan...`;let c=0,l=null;try{l=await A(async()=>(c=await le(s),t.bulkRows=[I()],t.bulkDesc=``,t.bulkDist=``,t.bulkShowAdv=!1,c),{onSyncStart:()=>{v.disabled=!0,_.disabled=!0,v.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{p();let e=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);v.disabled=e,_.disabled=e}})}catch(e){T(e?.message||`Gagal menyimpan transaksi massal`),p();let t=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);v.disabled=t,_.disabled=t;return}finally{y=!1}l?.offline?T(`${c} transaksi tersimpan lokal (offline)`):l&&!l.synced&&!l.queued&&l.error?.code!==`auth`&&(l.error?.code===`validation`?T(`${c} transaksi tersimpan lokal. ${l.error.message}`):T(`${c} transaksi tersimpan lokal. Gagal kirim ke server`)),l?.error?.code!==`auth`&&R(e,{state:t})}),await O()}function z(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}var Ce=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,we=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
`,Te=`
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function Ee({existingItem:e=null,defaultType:t=`FINISHED_GOODS`,onSaved:n=null}={}){let r=document.getElementById(`pwa-sheet-overlay`);r&&r.remove();let i=!!e,a=e?.type||t,o=i&&!!(e.category&&String(e.category).trim()||a===`RAW_MATERIAL`&&Number(e.latest_price||0)>0||e.notes&&String(e.notes).trim()),s=document.createElement(`div`);s.id=`pwa-sheet-overlay`,s.className=`pwa-sheet-overlay`,s.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="sheet-title">${i?`Ubah Barang`:`Tambah Barang`}</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form">
          ${Ce}
        </button>
      </header>
      <form id="item-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="f-type">Tipe Barang</label>
          <select id="f-type" ${i?`disabled`:``}>
            <option value="FINISHED_GOODS" ${a===`FINISHED_GOODS`?`selected`:``}>Produk Jadi</option>
            <option value="RAW_MATERIAL" ${a===`RAW_MATERIAL`?`selected`:``}>Bahan Baku</option>
          </select>
        </div>
        <div class="pwa-field">
          <label for="f-code">Kode Barang</label>
          <input type="text" id="f-code" value="${z(e?.code)}" placeholder="Opsional">
        </div>
        <div class="pwa-field">
          <label for="f-name">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="f-name" required value="${z(e?.name)}" placeholder="Nama barang">
        </div>
        <div class="pwa-field">
          <label for="f-unit">Satuan</label>
          <input type="text" id="f-unit" value="${z(e?.unit)}" placeholder="pcs, kg, dus, dll">
        </div>

        <div class="pwa-accordion">
          <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(o)}">
            <span>Opsi Lanjutan</span>
            ${Te}
          </button>
          <div class="pwa-accordion-body" id="adv-section" ${o?``:`hidden`}>
            <div class="pwa-field">
              <label for="f-category">Kategori</label>
              <input type="text" id="f-category" value="${z(e?.category)}" placeholder="Opsional">
            </div>
            <div class="pwa-field" id="wrap-latest-price" ${a===`RAW_MATERIAL`?``:`hidden`}>
              <label for="f-latest-price">Harga Acuan Terakhir (Rp)</label>
              <input type="number" id="f-latest-price" class="num-right" min="0" step="1" value="${z(e?.latest_price??0)}" inputmode="numeric">
            </div>
            <div class="pwa-field" style="margin-bottom: 0;">
              <label for="f-notes">Catatan</label>
              <textarea id="f-notes" rows="2" placeholder="Catatan tambahan">${z(e?.notes)}</textarea>
            </div>
          </div>
        </div>
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="item-form" class="btn btn-primary pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>Simpan</button>
      </footer>
    </section>
  `,document.body.appendChild(s);let c=s.querySelector(`[data-requires-sync-unlocked]`);c&&(c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));let l=!1,u=()=>s.remove();s.querySelector(`#sheet-close`).addEventListener(`click`,u),s.addEventListener(`click`,e=>{e.target===s&&!l&&u()});let d=s.querySelector(`#f-type`),f=s.querySelector(`#wrap-latest-price`);d.addEventListener(`change`,()=>{f.hidden=d.value!==`RAW_MATERIAL`});let p=s.querySelector(`#btn-toggle-adv`),m=s.querySelector(`#adv-section`);p.addEventListener(`click`,()=>{let e=m.hidden;m.hidden=!e,p.setAttribute(`aria-expanded`,String(e))}),s.querySelector(`#item-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),l||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){T(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let r=s.querySelector(`#f-name`).value.trim();if(!r)return;let i=d.value,a={type:i,code:s.querySelector(`#f-code`).value,name:r,unit:s.querySelector(`#f-unit`).value,category:s.querySelector(`#f-category`).value,latest_price:i===`RAW_MATERIAL`?s.querySelector(`#f-latest-price`).value:0,notes:s.querySelector(`#f-notes`).value};l=!0,c&&(c.disabled=!0,c.textContent=`Menyimpan...`);let o=null;try{o=await A(()=>ae(a,e?.uuid||null),{onSyncStart:()=>{c&&(c.disabled=!0,c.textContent=`Menyimpan & sinkron...`)},onSyncEnd:()=>{c&&(c.textContent=`Simpan`,c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing))}})}catch(e){T(e?.message||`Gagal menyimpan barang`),c&&(c.textContent=`Simpan`,c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)),l=!1;return}finally{l=!1}u(),o?.error?.code!==`auth`&&n&&await n()})}var B=null;async function V(e,{state:t,onOpenDetail:n}){let r=t.itemType||`FINISHED_GOODS`,i=t.itemSearch||``,a=t.itemCategory||``,[o,s]=await Promise.all([ne({type:r}),re(r)]);e.innerHTML=`
    <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
      <button type="button" role="tab" aria-selected="${String(r===`FINISHED_GOODS`)}" class="pwa-seg-btn ${r===`FINISHED_GOODS`?`is-active`:``}" data-type="FINISHED_GOODS">Produk Jadi</button>
      <button type="button" role="tab" aria-selected="${String(r===`RAW_MATERIAL`)}" class="pwa-seg-btn ${r===`RAW_MATERIAL`?`is-active`:``}" data-type="RAW_MATERIAL">Bahan Baku</button>
    </div>

    <div class="pwa-toolbar">
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">${we}</span>
        <input type="search" id="item-search" aria-label="Cari kode atau nama barang" value="${z(i)}" placeholder="Cari kode atau nama barang...">
        <button type="button" class="pwa-search-clear" id="btn-clear-search" aria-label="Bersihkan pencarian" ${i?``:`hidden`}>
          ${Ce}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="item-category" aria-label="Filter Kategori">
          <option value="">Semua Kategori</option>
          ${s.map(e=>`<option value="${z(e)}" ${e===a?`selected`:``}>${z(e)}</option>`).join(``)}
        </select>
        <button type="button" class="btn btn-primary pwa-btn-nowrap" id="btn-add-item" data-requires-sync-unlocked>+ Tambah</button>
      </div>
      <div class="pwa-submeta" id="item-count-meta"></div>
    </div>

    <div class="pwa-list" id="item-list"></div>
  `;let c=e.querySelector(`#item-list`),l=e.querySelector(`#item-count-meta`),u=e.querySelector(`#item-search`),d=e.querySelector(`#btn-clear-search`),f=e.querySelector(`#item-category`),p=()=>{let e=(t.itemSearch||``).trim().toLowerCase(),r=t.itemCategory||``,i=!!(e||r),a=o.filter(t=>!(r&&(t.category||``)!==r||e&&!`${t.code||``} ${t.name||``}`.toLowerCase().includes(e)));l&&(l.textContent=i?`${a.length} dari ${o.length} item`:`Total: ${o.length} item`),d&&(d.hidden=!u.value),a.length===0?(c.innerHTML=i?`
          <div class="pwa-empty">
            <div>Tidak ada barang yang cocok dengan filter ini.</div>
            <button type="button" class="btn btn-secondary btn-sm" id="btn-reset-filter" style="margin-top: 10px;">Reset Filter</button>
          </div>
        `:`<div class="pwa-empty">Belum ada barang pada daftar ini.</div>`,c.querySelector(`#btn-reset-filter`)?.addEventListener(`click`,()=>{t.itemSearch=``,t.itemCategory=``,u.value=``,f.value=``,p(),u.focus()})):(c.innerHTML=a.map(e=>{let t=e.balance<0?`is-negative`:e.balance===0?`is-zero`:``,n=[e.code||`-`,e.category].filter(Boolean).join(` · `),r=e.unit?` <span class="pwa-unit">${z(e.unit)}</span>`:``;return`
          <button type="button" class="pwa-row pwa-item-card" data-uuid="${z(e.uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${z(e.name)}</div>
              <div class="pwa-row-sub pwa-truncate">${z(n)}</div>
            </div>
            <div class="pwa-item-bal ${t}">
              ${N(e.balance)}${r}
            </div>
          </button>
        `}).join(``),c.querySelectorAll(`.pwa-row`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))}))};p(),e.querySelectorAll(`.pwa-seg-btn`).forEach(r=>{r.addEventListener(`click`,()=>{t.itemType=r.dataset.type,t.itemCategory=``,V(e,{state:t,onOpenDetail:n})})}),u.addEventListener(`input`,()=>{t.itemSearch=u.value,d&&(d.hidden=!u.value),clearTimeout(B),B=setTimeout(p,120)}),d.addEventListener(`click`,()=>{t.itemSearch=``,u.value=``,d.hidden=!0,clearTimeout(B),p(),u.focus()}),f.addEventListener(`change`,()=>{t.itemCategory=f.value,p()}),e.querySelector(`#btn-add-item`).addEventListener(`click`,()=>{Ee({defaultType:r,onSaved:()=>V(e,{state:t,onOpenDetail:n})})}),await O()}function H(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function De(){return new Date().toISOString().slice(0,10)}function Oe(e){let t=String(e||``).match(/^(\d{4})-(\d{2})-(\d{2})$/);return t?`${t[3]}/${t[2]}/${t[1]}`:String(e||``)}var ke=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,Ae=`
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function U({item:e,mode:t=`IN`,existingTrans:n=null,onSaved:r=null}){let i=document.getElementById(`pwa-sheet-overlay`);i&&i.remove();let a=!!n,o=e.type===`RAW_MATERIAL`,s=a?Number(n.in_qty)>0:t===`IN`,c=a?s?n.in_qty:n.out_qty:``,l=a?n.unit_price:e.latest_price??0,u=o?`Expired (Exp)`:`Distribusi`,d=o?n?.exp||n?.distribution||``:n?.distribution||n?.exp||``,f=a&&o&&Number(n?.unit_price||0)>0,p=document.createElement(`div`);p.id=`pwa-sheet-overlay`,p.className=`pwa-sheet-overlay`,p.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="trans-sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="trans-sheet-title">${a?`Ubah Transaksi`:s?`Transaksi Masuk`:`Transaksi Keluar`}</h2>
            ${a?`<span class="pwa-pill ${s?`is-in`:`is-out`}">${s?`+ Masuk`:`- Keluar`}</span>`:``}
          </div>
          <div class="pwa-row-sub pwa-truncate pwa-tabular">${H(e.name)} · Sisa saat ini: ${N(e.balance)} ${H(e.unit||``)}</div>
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form transaksi">
          ${ke}
        </button>
      </header>
      <form id="trans-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="t-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="t-date" required value="${H(n?.date||De())}" class="pwa-tabular">
        </div>
        <div class="pwa-field">
          <label for="t-desc">Keterangan <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="t-desc" required value="${H(n?.description)}" placeholder="Misal: Pembelian / Produksi / Opname">
        </div>
        <div class="pwa-field-row">
          <div class="pwa-field">
            <label for="t-dist">${u}</label>
            <input type="text" id="t-dist" value="${H(d)}" placeholder="Opsional">
          </div>
          <div class="pwa-field">
            <label for="t-batch">No. Batch</label>
            <input type="text" id="t-batch" value="${H(n?.batch_no)}" placeholder="Opsional">
          </div>
        </div>
        <div class="pwa-field">
          <label for="t-qty">Jumlah (${H(e.unit||`unit`)}) <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="number" id="t-qty" class="num-right pwa-qty-input ${s?`is-in`:`is-out`}" required min="0.01" step="any" value="${H(c)}" placeholder="0" inputmode="decimal">
        </div>
        <div class="pwa-field">
          <label for="t-notes">Catatan</label>
          <input type="text" id="t-notes" value="${H(n?.notes)}" placeholder="Opsional">
        </div>

        ${o?`
          <div class="pwa-accordion">
            <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(f)}">
              <span>Opsi Lanjutan (Harga Satuan)</span>
              ${Ae}
            </button>
            <div class="pwa-accordion-body" id="adv-section" ${f?``:`hidden`}>
              <div class="pwa-field" style="margin-bottom: 0;">
                <label for="t-price">Harga Satuan (Rp)</label>
                <input type="number" id="t-price" class="num-right" min="0" step="1" value="${H(l)}" inputmode="numeric">
              </div>
            </div>
          </div>
        `:``}
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="trans-form" class="btn ${s?`btn-in`:`btn-out`} pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>
          Simpan
        </button>
      </footer>
    </section>
  `,document.body.appendChild(p);let m=p.querySelector(`[data-requires-sync-unlocked]`);m&&(m.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));let h=!1,g=()=>p.remove();p.querySelector(`#sheet-close`).addEventListener(`click`,g),p.addEventListener(`click`,e=>{e.target===p&&!h&&g()});let _=p.querySelector(`#btn-toggle-adv`),v=p.querySelector(`#adv-section`);_&&v&&_.addEventListener(`click`,()=>{let e=v.hidden;v.hidden=!e,_.setAttribute(`aria-expanded`,String(e))}),p.querySelector(`#trans-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),h||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){T(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let i=Number(p.querySelector(`#t-qty`).value)||0;if(i<=0)return;let a=p.querySelector(`#t-price`),c=o?a?Number(a.value)||0:Number(l)||0:0,u=p.querySelector(`#t-dist`).value,d={item_uuid:e.uuid,date:p.querySelector(`#t-date`).value,description:p.querySelector(`#t-desc`).value,distribution:o?``:u,exp:o?u:``,batch_no:p.querySelector(`#t-batch`).value,notes:p.querySelector(`#t-notes`).value,in_qty:s?i:0,out_qty:s?0:i,unit_price:c};h=!0,m&&(m.disabled=!0,m.textContent=`Menyimpan...`);let f=null;try{f=await A(()=>ce(d,n?.uuid||null),{onSyncStart:()=>{m&&(m.disabled=!0,m.textContent=`Menyimpan & sinkron...`)},onSyncEnd:()=>{m&&(m.textContent=`Simpan`,m.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing))}})}catch(e){T(e?.message||`Gagal menyimpan transaksi`),m&&(m.textContent=`Simpan`,m.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));return}finally{h=!1}g(),f?.error?.code!==`auth`&&r&&await r()})}var je=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`,W=`
  <svg class="pwa-chip-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M20 6 9 17l-5-5"></path>
  </svg>
`,G=50;async function K(e,{itemUuid:t,state:n,onBack:r}){let i=await ie(t);if(!i){r();return}n.detailLastItemUuid!==t&&(n.detailLastItemUuid=t,n.detailSelectMode=!1,n.detailSelectedUuids=new Set,n.detailVisibleLimit=G),(!Number.isFinite(n.detailVisibleLimit)||n.detailVisibleLimit<G)&&(n.detailVisibleLimit=G);let a=i.type===`RAW_MATERIAL`,o=n.detailFilterIn!==!1,s=n.detailFilterOut!==!1,c=o&&s,l=!!n.detailShowPrice&&a,u=!!n.detailSelectMode,d=n.detailSelectedUuids||new Set,f=(await se(t)).filter(e=>{let t=Number(e.in_qty)>0;return t&&o||!t&&s}).reverse(),p=f.length,m=Math.min(n.detailVisibleLimit,p),h=f.slice(0,m),g=Math.max(0,p-h.length),_=Math.min(G,g),v=s?o?``:` (Keluar saja)`:` (Masuk saja)`,y=p===0?``:g>0?`Menampilkan ${h.length} dari ${p} transaksi${v}`:`Menampilkan ${p} transaksi${v}`,b=i.balance<0?`is-negative`:i.balance===0?`is-zero`:``,x=[a?`Bahan Baku`:`Produk Jadi`,i.code,i.category].filter(Boolean),S=i.unit?` <span class="pwa-unit">${H(i.unit)}</span>`:``;e.innerHTML=`
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-back">
        ${je}
        <span>Kembali</span>
      </button>
      <div class="pwa-detail-actions-sm">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-edit-item" data-requires-sync-unlocked>Ubah</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-item" data-requires-sync-unlocked>Hapus</button>
      </div>
    </div>

    <section class="pwa-detail-header" aria-label="Ringkasan barang">
      <h1 class="pwa-detail-title">${H(i.name)}</h1>
      <div class="pwa-row-sub">${H(x.join(` · `))}</div>

      <div class="pwa-detail-balance-box">
        <span class="pwa-detail-bal-label">Sisa Stok</span>
        <strong class="pwa-detail-bal-val ${b}">${N(i.balance)}${S}</strong>
      </div>

      <div class="pwa-detail-cta-grid">
        <button type="button" class="btn btn-in pwa-detail-cta" id="btn-rec-in" data-requires-sync-unlocked>+ Masuk</button>
        <button type="button" class="btn btn-out pwa-detail-cta" id="btn-rec-out" data-requires-sync-unlocked>- Keluar</button>
      </div>
    </section>

    <section class="pwa-filter-bar" aria-label="Filter riwayat transaksi">
      <div class="pwa-filter-chips">
        <button type="button" class="pwa-filter-chip ${o?`is-active`:``}" id="chk-in" aria-pressed="${String(o)}">
          ${o?W:``}
          <span>Masuk</span>
        </button>
        <button type="button" class="pwa-filter-chip ${s?`is-active`:``}" id="chk-out" aria-pressed="${String(s)}">
          ${s?W:``}
          <span>Keluar</span>
        </button>
        ${a?`
          <button type="button" class="pwa-filter-chip ${l?`is-active`:``}" id="chk-price" aria-pressed="${String(l)}">
            ${l?W:``}
            <span>Harga</span>
          </button>
        `:``}
      </div>
      <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-toggle-select" data-requires-sync-unlocked>
        ${u?`Batal Pilih`:`Pilih`}
      </button>
    </section>

    ${y?`<div class="pwa-submeta pwa-tabular" style="margin-top: -4px; margin-bottom: 10px;">${H(y)}</div>`:``}

    ${u?`
      <div class="pwa-select-bar">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-select-all">Pilih Semua (${h.length})</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-selected" ${d.size===0?`disabled`:``}>
          Hapus Terpilih (${d.size})
        </button>
      </div>
    `:``}

    <section class="pwa-list" aria-label="Riwayat transaksi">
      ${h.length===0?`<div class="pwa-empty">Belum ada transaksi untuk barang ini.</div>`:h.map(e=>{let t=Number(e.in_qty)>0,n=t?e.in_qty:e.out_qty,r=[];e.batch_no&&r.push(`Batch: ${e.batch_no}`),a&&e.exp?r.push(`Exp: ${e.exp}`):!a&&e.distribution?r.push(`Distribusi: ${e.distribution}`):a&&e.distribution?r.push(`Exp: ${e.distribution}`):!a&&e.exp&&r.push(`Distribusi: ${e.exp}`);let i=r.join(` · `),o=e.running_balance<0?`is-negative`:e.running_balance===0?`is-zero`:``,s=d.has(e.uuid)?`checked`:``;return`
                  <article class="pwa-trans-card">
                    <div class="pwa-trans-top">
                      <div class="pwa-trans-left">
                        ${u?`<input type="checkbox" class="chk-trans" data-uuid="${H(e.uuid)}" aria-label="Pilih transaksi" ${s}>`:``}
                        <span class="pwa-badge ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`} ${N(n)}</span>
                        ${e.bulk_group_uuid?`<button type="button" class="pwa-badge pwa-badge-bulk btn-open-bulk-group" data-group-uuid="${H(e.bulk_group_uuid)}">Massal</button>`:``}
                        <span class="pwa-row-sub pwa-tabular">${H(Oe(e.date))}</span>
                      </div>
                      ${c?`<span class="pwa-row-value ${o}">Sisa: ${N(e.running_balance)}</span>`:``}
                    </div>
                    <div class="pwa-trans-body">
                      <div class="pwa-trans-info">
                        <div class="pwa-trans-desc">${H(e.description)}</div>
                        ${i?`<div class="pwa-row-sub">${H(i)}</div>`:``}
                        ${e.created_by_username?`<div class="pwa-row-sub">Oleh: ${H(e.created_by_username)}</div>`:``}
                        ${e.notes?`<div class="pwa-trans-notes">${H(e.notes)}</div>`:``}
                        ${l?`<div class="pwa-row-sub pwa-tabular">Harga: ${P(e.unit_price)} · Total: ${P(e.total_price)}</div>`:``}
                      </div>
                      ${u?``:`<button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap btn-edit-trans" data-uuid="${H(e.uuid)}" data-requires-sync-unlocked>Ubah</button>`}
                    </div>
                  </article>
                `}).join(``)}
    </section>

    ${g>0?`
      <div style="margin-top: 10px;">
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-load-more-trans">
          Muat ${_} lagi (sisa ${g})
        </button>
      </div>
    `:p>G?`<div class="pwa-submeta pwa-tabular" style="text-align: center; margin-top: 10px;">Semua ${p} transaksi ditampilkan</div>`:``}
  `,e.querySelector(`#btn-back`).addEventListener(`click`,r),e.querySelector(`#btn-edit-item`).addEventListener(`click`,()=>{Ee({existingItem:i,onSaved:()=>K(e,{itemUuid:t,state:n,onBack:r})})});let C=e.querySelector(`#btn-del-item`);C.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing||window.__pwaSyncLocked||!confirm(`Hapus barang "${i.name}"?`))return;C.disabled=!0,C.textContent=`Menyimpan...`;let e=null;try{e=await A(()=>oe(i.uuid),{onSyncStart:()=>{C.disabled=!0,C.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{C.textContent=`Hapus`,C.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){T(e?.message||`Gagal menghapus barang`),C.textContent=`Hapus`,C.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}e?.error?.code!==`auth`&&r()}),e.querySelector(`#btn-rec-in`).addEventListener(`click`,()=>{U({item:i,mode:`IN`,onSaved:()=>K(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#btn-rec-out`).addEventListener(`click`,()=>{U({item:i,mode:`OUT`,onSaved:()=>K(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#chk-in`).addEventListener(`click`,()=>{let i=!o;(i||s)&&(n.detailFilterIn=i,n.detailVisibleLimit=G,K(e,{itemUuid:t,state:n,onBack:r}))}),e.querySelector(`#chk-out`).addEventListener(`click`,()=>{let i=!s;(o||i)&&(n.detailFilterOut=i,n.detailVisibleLimit=G,K(e,{itemUuid:t,state:n,onBack:r}))});let w=e.querySelector(`#chk-price`);w&&w.addEventListener(`click`,()=>{n.detailShowPrice=!l,K(e,{itemUuid:t,state:n,onBack:r})}),e.querySelector(`#btn-toggle-select`).addEventListener(`click`,()=>{n.detailSelectMode=!u,n.detailSelectedUuids=new Set,K(e,{itemUuid:t,state:n,onBack:r})});let E=e.querySelector(`#btn-load-more-trans`);if(E&&E.addEventListener(`click`,()=>{n.detailVisibleLimit=(n.detailVisibleLimit||G)+G,K(e,{itemUuid:t,state:n,onBack:r})}),e.querySelectorAll(`.btn-open-bulk-group`).forEach(i=>{i.addEventListener(`click`,()=>{_e({bulkGroupUuid:i.dataset.groupUuid,onChanged:()=>K(e,{itemUuid:t,state:n,onBack:r})})})}),u){let i=e.querySelector(`#btn-del-selected`),a=()=>{let e=d.size;i&&(i.textContent=`Hapus Terpilih (${e})`,i.disabled=e===0||!!(window.__pwaSyncLocked||window.__pwaIsSyncing))};e.querySelectorAll(`.chk-trans`).forEach(e=>{e.addEventListener(`change`,()=>{e.checked?d.add(e.dataset.uuid):d.delete(e.dataset.uuid),n.detailSelectedUuids=d,a()})}),e.querySelector(`#btn-select-all`).addEventListener(`click`,()=>{let t=new Set(h.map(e=>e.uuid));n.detailSelectedUuids=t,d.clear(),t.forEach(e=>d.add(e)),e.querySelectorAll(`.chk-trans`).forEach(e=>{e.checked=d.has(e.dataset.uuid)}),a()}),i.addEventListener(`click`,async()=>{if(d.size===0||window.__pwaIsSyncing||window.__pwaSyncLocked)return;let a=d.size;if(!confirm(`Hapus ${a} transaksi terpilih?`))return;i.disabled=!0,i.textContent=`Menyimpan...`;let o=Array.from(d),s=null;try{s=await A(()=>ue(o),{onSyncStart:()=>{i.disabled=!0,i.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{i.textContent=`Hapus Terpilih (${a})`,i.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){T(e?.message||`Gagal menghapus transaksi`),i.textContent=`Hapus Terpilih (${a})`,i.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}n.detailSelectMode=!1,n.detailSelectedUuids=new Set,s?.error?.code!==`auth`&&K(e,{itemUuid:t,state:n,onBack:r})})}else{let a=new Map(h.map(e=>[e.uuid,e]));e.querySelectorAll(`.btn-edit-trans`).forEach(o=>{o.addEventListener(`click`,()=>{U({item:i,existingTrans:a.get(o.dataset.uuid),onSaved:()=>K(e,{itemUuid:t,state:n,onBack:r})})})})}await O()}function q(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function Me(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}function Ne(){return document.querySelector(`meta[name="app-version"]`)?.getAttribute(`content`)||`5.0.0`}function J(e){return e?String(e).slice(0,16).replace(`T`,` `):`Belum pernah`}var Pe=`
  <svg class="pwa-install-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect width="14" height="20" x="5" y="2" rx="2" ry="2"></rect>
    <path d="M12 18h.01"></path>
  </svg>
`,Fe=`
  <svg class="pwa-btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path>
    <path d="M16 16h5v5"></path>
  </svg>
`;async function Y(e,{onSynced:t=null}={}){let[n,r,i,a,s]=await Promise.all([o(),c(`last_sync_at`),c(`warehouse_info`),c(`session_info`),y()]),l=navigator.onLine,d=window.matchMedia(`(display-mode: standalone)`).matches||window.navigator.standalone===!0,f=localStorage.getItem(`pwa_install_dismissed`)===`1`,p=/iPad|iPhone|iPod/.test(navigator.userAgent)&&!window.MSStream,m=!!window.__pwaInstallPrompt;e.innerHTML=`
    <div class="pwa-more-stack">
      ${!d&&!f&&(m||p)?`
        <section class="pwa-card pwa-install-card" id="install-pwa-card" aria-label="Pintasan aplikasi">
          <div class="pwa-install-head">
            ${Pe}
            <div>
              <h2 class="pwa-card-title">Pintasan Aplikasi</h2>
              <p class="pwa-card-desc">
                ${m?`Pasang Kartu Stok ke layar utama agar lebih cepat dibuka.`:`Untuk iPhone/iPad: ketuk ikon <strong>Bagikan (Share)</strong> lalu pilih <strong>Tambah ke Layar Utama</strong>.`}
              </p>
            </div>
          </div>
          <div class="pwa-toolbar-row">
            ${m?`<button type="button" class="btn btn-primary" style="flex: 1;" id="btn-install-pwa">Pasang Pintasan</button>`:``}
            <button type="button" class="btn btn-secondary ${m?``:`btn-sm`}" id="btn-dismiss-install">Abaikan</button>
          </div>
        </section>
      `:``}

      <section class="pwa-card pwa-more-card" aria-label="Sinkronisasi">
        <h2 class="pwa-card-title">Sinkronisasi</h2>
        <p class="pwa-card-desc">Auto-sync aktif saat simpan ketika online. Gunakan tombol ini untuk menarik update tanpa input atau mengirim antrean offline.</p>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Status</dt>
            <dd>
              <span class="pwa-pill ${l?`is-in`:`is-warn`}">${l?`Online`:`Offline`}</span>
            </dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Belum sync</dt>
            <dd class="pwa-kv-strong pwa-tabular">${n}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sync terakhir</dt>
            <dd class="pwa-tabular">${q(J(r))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-primary pwa-btn-block" id="btn-manual-sync" ${!l||window.__pwaIsSyncing?`disabled`:``}>
          ${Fe}
          <span>${window.__pwaIsSyncing?`Menyinkronkan...`:`Sync Sekarang`}</span>
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Riwayat sync lokal">
        <h2 class="pwa-card-title">Riwayat Sync Lokal</h2>
        ${s.length===0?`<div class="pwa-row-sub">Belum ada riwayat sync di perangkat ini.</div>`:`
          <ul class="pwa-logs-list">
            ${s.map(e=>{let t=e.status===`ok`?`is-in`:e.status===`offline`?`is-warn`:`is-out`,n=e.status===`ok`?`OK`:e.status===`offline`?`Offline`:`Gagal (${e.code??`-`})`,r=e.mode===`auto`?`Auto`:`Manual`,i=e.status===`ok`?`Push: ${e.pushed??0} · Pull: ${e.pulled??0}`:e.message||`-`;return`
                  <li>
                    <div class="pwa-card-head">
                      <span class="pwa-pill ${t}">${q(n)}</span>
                      <span class="pwa-row-sub pwa-tabular">${q(r)} · ${q(J(e.at))}</span>
                    </div>
                    <div class="pwa-row-sub pwa-tabular" style="margin-top: 4px;">${q(i)}</div>
                  </li>
                `}).join(``)}
          </ul>
        `}
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Info gudang dan sesi">
        <h2 class="pwa-card-title">Info Gudang &amp; Sesi</h2>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Gudang</dt>
            <dd class="pwa-kv-strong">${q(i?.name||i?.code||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Pengguna</dt>
            <dd class="pwa-kv-strong">${q(a?.username||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sesi berlaku s/d</dt>
            <dd class="pwa-tabular">${q(J(a?.expires_at))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-danger pwa-btn-block" id="btn-logout-web">
          Putuskan Sesi Perangkat Ini
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Riwayat aktivitas">
        <div class="pwa-card-head">
          <h2 class="pwa-card-title">Riwayat Aktivitas</h2>
          <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-open-logs" ${l?``:`disabled`}>
            Muat Riwayat
          </button>
        </div>
        <div id="server-logs-output" class="pwa-logs-output">
          <div class="pwa-row-sub">${l?`Tekan Muat Riwayat untuk melihat aktivitas gudang terbaru.`:`Hubungkan internet untuk melihat riwayat aktivitas server.`}</div>
        </div>
      </section>

      <div class="pwa-version-foot">Kartu Stok &middot; v${q(Ne())}</div>
    </div>
  `;let h=e.querySelector(`#btn-install-pwa`);h&&window.__pwaInstallPrompt&&h.addEventListener(`click`,async()=>{window.__pwaInstallPrompt.prompt(),(await window.__pwaInstallPrompt.userChoice)?.outcome===`accepted`&&(window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`)),await Y(e,{onSynced:t})});let g=e.querySelector(`#btn-dismiss-install`);g&&g.addEventListener(`click`,()=>{localStorage.setItem(`pwa_install_dismissed`,`1`),e.querySelector(`#install-pwa-card`)?.remove()});let _=e.querySelector(`#btn-manual-sync`);_.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing)return;_.disabled=!0;let n=_.querySelector(`span`);n&&(n.textContent=`Menyinkronkan...`);let r=await k({mode:`manual`});r?.error?.code!==`auth`&&(await Y(e,{onSynced:t}),r?.ok&&t&&await t())}),e.querySelector(`#btn-logout-web`).addEventListener(`click`,async()=>{let e=await o(),t=e>0?`Ada ${e} perubahan lokal belum terkirim yang akan terhapus jika Anda keluar. Tetap putuskan sesi perangkat ini?`:`Putuskan sesi web perangkat ini? Anda perlu scan ulang QR dari Desktop untuk masuk kembali.`;if(confirm(t)){try{await fetch(`/web-api/logout`,{method:`POST`,credentials:`same-origin`,headers:{Accept:`application/json`,"X-CSRF-TOKEN":Me()}})}catch{}await u(),await D()}});let v=e.querySelector(`#server-logs-output`);e.querySelector(`#btn-open-logs`).addEventListener(`click`,async()=>{v.innerHTML=`<div class="pwa-row-sub">Memuat riwayat...</div>`;try{let e=await fetch(`/web-api/warehouse/logs?limit=30`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(e.status===401)return D();let t=(await e.json()).logs||[];if(t.length===0){v.innerHTML=`<div class="pwa-row-sub">Belum ada riwayat aktivitas.</div>`;return}v.innerHTML=`
        <ul class="pwa-logs-list">
          ${t.map(e=>`
              <li>
                <div class="pwa-log-summary">${q(e.summary)}</div>
                <div class="pwa-row-sub pwa-tabular">${q(J(e.created_at))} · ${q(e.username||`-`)}</div>
              </li>`).join(``)}
        </ul>
      `}catch{v.innerHTML=`<div class="pwa-row-sub">Gagal memuat riwayat.</div>`}})}function X(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function Ie(){return new Date().toISOString().slice(0,7)}var Le=`
  <svg class="pwa-chevron-right" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m9 18 6-6-6-6"></path>
  </svg>
`;async function Z(e,{state:t,onOpenDetail:n}){let r=t.summaryMonth||Ie(),i=t.summaryLowFilter||`ALL`,a=await me(r),o=a.lowStockItems,s=o.filter(e=>e.type===`FINISHED_GOODS`).length,c=o.filter(e=>e.type===`RAW_MATERIAL`).length,l=i===`ALL`?o:o.filter(e=>e.type===i);e.innerHTML=`
    <section class="pwa-card pwa-period-card" aria-label="Pilih periode">
      <label for="r-month" class="pwa-period-label">Periode Bulan</label>
      <input type="month" id="r-month" value="${X(r)}" class="pwa-period-input pwa-tabular">
    </section>

    <section class="pwa-metrics-grid" aria-label="Metrik ringkasan stok">
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Produk Jadi</span>
        <strong class="pwa-metric-value">${N(a.totalFinished)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Bahan Baku</span>
        <strong class="pwa-metric-value">${N(a.totalRaw)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Mutasi Bulan Ini</span>
        <strong class="pwa-metric-value">${N(a.monthTransCount)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Stok &le; 0</span>
        <strong class="pwa-metric-value ${o.length>0?`is-negative`:``}">
          ${N(o.length)}
        </strong>
      </article>
    </section>

    <section class="pwa-card pwa-expense-card" aria-label="Pengeluaran bahan baku">
      <div class="pwa-expense-label">Pengeluaran Bahan Baku (${X(r)})</div>
      <div class="pwa-expense-value">${P(a.monthRawExpense)}</div>
      <div class="pwa-row-sub">Hanya dihitung dari transaksi masuk Bahan Baku.</div>
    </section>

    <div class="pwa-section-head">
      <h2 class="pwa-section-title" style="margin: 0;">Barang Stok Kosong / Minus</h2>
      <span class="pwa-count-pill ${o.length>0?`is-danger`:`is-ok`}">${N(o.length)}</span>
    </div>

    <div class="pwa-filter-chips pwa-summary-chips" role="tablist" aria-label="Filter tipe stok kosong">
      <button type="button" class="pwa-filter-chip ${i===`ALL`?`is-active`:``}" data-low-filter="ALL" aria-pressed="${String(i===`ALL`)}">
        Semua (${N(o.length)})
      </button>
      <button type="button" class="pwa-filter-chip ${i===`FINISHED_GOODS`?`is-active`:``}" data-low-filter="FINISHED_GOODS" aria-pressed="${String(i===`FINISHED_GOODS`)}">
        Produk Jadi (${N(s)})
      </button>
      <button type="button" class="pwa-filter-chip ${i===`RAW_MATERIAL`?`is-active`:``}" data-low-filter="RAW_MATERIAL" aria-pressed="${String(i===`RAW_MATERIAL`)}">
        Bahan Baku (${N(c)})
      </button>
    </div>

    <section class="pwa-list" aria-label="Daftar barang stok kosong atau minus">
      ${o.length===0?`<div class="pwa-empty">Semua barang memiliki stok positif.</div>`:l.length===0?`<div class="pwa-empty">Tidak ada stok kosong/minus pada kategori ini.</div>`:l.map(e=>{let t=e.balance<0?`is-negative`:`is-zero`,n=e.unit?` <span class="pwa-unit">${X(e.unit)}</span>`:``;return`
                    <button type="button" class="pwa-row pwa-item-card" data-uuid="${X(e.uuid)}">
                      <div class="pwa-item-info">
                        <div class="pwa-item-name">${X(e.name)}</div>
                        ${i===`ALL`?`<div class="pwa-row-sub">${X(e.type===`RAW_MATERIAL`?`Bahan Baku`:`Produk Jadi`)}</div>`:``}
                      </div>
                      <div class="pwa-summary-right">
                        <span class="pwa-item-bal ${t}">${N(e.balance)}${n}</span>
                        ${Le}
                      </div>
                    </button>
                  `}).join(``)}
    </section>
  `,e.querySelector(`#r-month`).addEventListener(`change`,r=>{t.summaryMonth=r.target.value||Ie(),Z(e,{state:t,onOpenDetail:n})}),e.querySelectorAll(`[data-low-filter]`).forEach(r=>{r.addEventListener(`click`,()=>{t.summaryLowFilter=r.dataset.lowFilter,Z(e,{state:t,onOpenDetail:n})})}),e.querySelectorAll(`.pwa-row[data-uuid]`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))})}var Q={activeTab:`items`,activeItemUuid:null,itemType:`FINISHED_GOODS`,itemSearch:``,itemCategory:``};async function Re(){let e=document.getElementById(`topbar-warehouse`),t=await c(`warehouse_info`);if(t&&e&&(e.textContent=t.name||t.code||`Kartu Stok`),navigator.onLine)try{let t=await fetch(`/web-api/session`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(t.status===401){await D();return}if(t.ok){let n=await t.json();n.warehouse&&(await l(`warehouse_info`,n.warehouse),e&&(e.textContent=n.warehouse.name||n.warehouse.code||`Kartu Stok`)),await l(`session_info`,{username:n.user?.username||`-`,expires_at:n.expires_at||null})}}catch{}}async function $(){let e=document.getElementById(`view-container`);if(!e)return;if(Q.activeItemUuid){await K(e,{itemUuid:Q.activeItemUuid,state:Q,onBack:async()=>{Q.activeItemUuid=null,await $()}});return}let t=async e=>{Q.activeItemUuid=e,await $()};switch(Q.activeTab){case`items`:await V(e,{state:Q,onOpenDetail:t});break;case`bulk`:await R(e,{state:Q});break;case`summary`:await Z(e,{state:Q,onOpenDetail:t});break;case`more`:await Y(e,{onSynced:$})}}document.addEventListener(`DOMContentLoaded`,async()=>{window.addEventListener(`beforeinstallprompt`,e=>{e.preventDefault(),window.__pwaInstallPrompt=e,Q.activeTab===`more`&&!Q.activeItemUuid&&$()}),window.addEventListener(`appinstalled`,()=>{window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`),Q.activeTab===`more`&&!Q.activeItemUuid&&$()}),await t(),await Re(),await O(),await $(),window.addEventListener(`online`,()=>O()),window.addEventListener(`offline`,()=>O());let e=document.getElementById(`btn-banner-sync`);e&&e.addEventListener(`click`,async()=>{await te({mode:`manual`})&&await $()});let n=document.getElementById(`btn-topbar-sync`);n&&n.addEventListener(`click`,async()=>{await te({mode:`manual`})&&await $()});let r=document.querySelectorAll(`.pwa-nav-item`);r.forEach(e=>{e.addEventListener(`click`,async()=>{r.forEach(e=>e.classList.remove(`is-active`)),e.classList.add(`is-active`),Q.activeTab=e.dataset.tab,Q.activeItemUuid=null,await $()})})});
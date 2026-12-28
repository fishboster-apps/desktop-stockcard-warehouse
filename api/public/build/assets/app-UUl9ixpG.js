var e=null;function t(){return e||(e=new Promise((e,t)=>{let n=indexedDB.open(`stockcard_pwa_db`,2);n.onupgradeneeded=e=>{let t=e.target.result;if(!t.objectStoreNames.contains(`items`)){let e=t.createObjectStore(`items`,{keyPath:`uuid`});e.createIndex(`type`,`type`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1})}if(t.objectStoreNames.contains(`transactions`)){let t=e.target.transaction.objectStore(`transactions`);t.indexNames.contains(`bulk_group_uuid`)||t.createIndex(`bulk_group_uuid`,`bulk_group_uuid`,{unique:!1})}else{let e=t.createObjectStore(`transactions`,{keyPath:`uuid`});e.createIndex(`item_uuid`,`item_uuid`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1}),e.createIndex(`bulk_group_uuid`,`bulk_group_uuid`,{unique:!1})}t.objectStoreNames.contains(`meta`)||t.createObjectStore(`meta`,{keyPath:`key`})},n.onsuccess=()=>e(n.result),n.onerror=()=>t(n.error)}),e)}async function n(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(e,`readonly`).objectStore(e).getAll();i.onsuccess=()=>t(i.result||[]),i.onerror=()=>r(i.error)})}async function r(e,n,r){let i=await t();return new Promise((t,a)=>{let o=i.transaction(e,`readonly`).objectStore(e).index(n).getAll(IDBKeyRange.only(r));o.onsuccess=()=>t(o.result||[]),o.onerror=()=>a(o.error)})}async function i({items:e=[],transactions:n=[],meta:r=[]}={}){let i=[[`items`,e],[`transactions`,n],[`meta`,r]].filter(([,e])=>Array.isArray(e)&&e.length>0);if(i.length===0)return;let a=i.map(([e])=>e),o=await t();return new Promise((e,t)=>{let n=o.transaction(a,`readwrite`),r=!1,s=e=>{r||(r=!0,t(e||n.error||Error(`Transaksi IndexedDB dibatalkan.`)))};n.oncomplete=()=>{r||(r=!0,e())},n.onerror=()=>s(n.error),n.onabort=()=>s(n.error);try{for(let[e,t]of i){let r=n.objectStore(e);for(let e of t)r.put(e)}}catch(e){try{n.abort()}catch{}s(e)}})}async function a(e){return(await n(e)).filter(e=>e.is_dirty===1||e.is_dirty===!0)}async function o(){let[e,t]=await Promise.all([a(`items`),a(`transactions`)]);return e.length+t.length}async function s(e,n){if(!n||n.length===0)return;let r=await t();return new Promise((t,i)=>{let a=r.transaction(e,`readwrite`),o=a.objectStore(e);for(let e of n){let t=o.get(e);t.onsuccess=()=>{let e=t.result;e&&(e.is_dirty=0,o.put(e))}}a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function c(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(`meta`,`readonly`).objectStore(`meta`).get(e);i.onsuccess=()=>t(i.result?i.result.value:null),i.onerror=()=>r(i.error)})}async function l(e,n){let r=await t();return new Promise((t,i)=>{let a=r.transaction(`meta`,`readwrite`);a.objectStore(`meta`).put({key:e,value:n}),a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function u(){let e=await t();return new Promise((t,n)=>{let r=e.transaction([`items`,`transactions`,`meta`],`readwrite`);r.objectStore(`items`).clear(),r.objectStore(`transactions`).clear(),r.objectStore(`meta`).clear(),r.oncomplete=()=>t(),r.onerror=()=>n(r.error)})}function d(){return typeof crypto<`u`&&typeof crypto.randomUUID==`function`?crypto.randomUUID():`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`.replace(/[xy]/g,e=>{let t=Math.random()*16|0;return(e===`x`?t:t&3|8).toString(16)})}function f(){return new Date().toISOString()}function p(e){let t=Number(e)||0;return new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:2}).format(t)}function m(e){let t=Number(e)||0;return`Rp `+new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:0}).format(t)}async function h({type:e=null,search:t=``,category:r=``}={}){let[i,a]=await Promise.all([n(`items`),n(`transactions`)]),o=new Map;for(let e of a){if(e.deleted_at)continue;let t=o.get(e.item_uuid)||0;o.set(e.item_uuid,t+(Number(e.in_qty)||0)-(Number(e.out_qty)||0))}let s=t.trim().toLowerCase(),c=r.trim().toLowerCase();return i.filter(t=>{if(t.deleted_at||e&&t.type!==e||c&&(t.category||``).toLowerCase()!==c)return!1;if(s){let e=(t.name||``).toLowerCase().includes(s),n=(t.code||``).toLowerCase().includes(s);if(!e&&!n)return!1}return!0}).map(e=>({...e,balance:o.get(e.uuid)||0})).sort((e,t)=>(e.name||``).localeCompare(t.name||``,`id`))}async function g(e=null){let t=await n(`items`),r=new Set;for(let n of t)n.deleted_at||e&&n.type!==e||n.category&&n.category.trim()!==``&&r.add(n.category.trim());return Array.from(r).sort((e,t)=>e.localeCompare(t,`id`))}async function _(e){let t=(await n(`items`)).find(t=>t.uuid===e&&!t.deleted_at);if(!t)return null;let i=await r(`transactions`,`item_uuid`,e),a=0;for(let e of i)e.deleted_at||(a+=(Number(e.in_qty)||0)-(Number(e.out_qty)||0));return{...t,balance:a}}async function v(e,t=null){let r=await n(`items`),i=f(),a=t?r.find(e=>e.uuid===t):null,o={uuid:a?a.uuid:d(),type:e.type||a?.type||`FINISHED_GOODS`,code:(e.code||``).trim()||null,name:(e.name||``).trim(),unit:(e.unit||``).trim()||null,category:(e.category||``).trim()||null,notes:(e.notes||``).trim()||null,latest_price:Number(e.latest_price??a?.latest_price??0)||0,updated_at:i,deleted_at:null,is_dirty:1};return await putMany(`items`,[o]),o}async function y(e){let[t,r]=await Promise.all([n(`items`),n(`transactions`)]),a=t.find(t=>t.uuid===e);if(!a)return;let o=f();await i({items:[{...a,deleted_at:o,updated_at:o,is_dirty:1}],transactions:r.filter(t=>t.item_uuid===e&&!t.deleted_at).map(e=>({...e,deleted_at:o,updated_at:o,is_dirty:1}))})}async function b(e){let t=(await r(`transactions`,`item_uuid`,e)).filter(e=>!e.deleted_at).sort((e,t)=>{let n=(e.date||``).localeCompare(t.date||``);return n===0?(e.updated_at||``).localeCompare(t.updated_at||``):n}),n=0;return t.map(e=>(n+=(Number(e.in_qty)||0)-(Number(e.out_qty)||0),{...e,running_balance:n}))}async function x(e,t=null){let[r,a]=await Promise.all([n(`items`),n(`transactions`)]),o=r.find(t=>t.uuid===e.item_uuid);if(!o)throw Error(`Barang tidak ditemukan.`);let s=f(),l=t?a.find(e=>e.uuid===t):null,u=Number(e.in_qty)||0,p=Number(e.out_qty)||0,m=u>0?u:p,h=Number(e.unit_price??o.latest_price??0)||0,g=m*h,_={uuid:l?l.uuid:d(),item_uuid:o.uuid,bulk_group_uuid:l?l.bulk_group_uuid??null:null,created_by_username:l?l.created_by_username??null:(await c(`session_info`))?.username||null,date:e.date,description:(e.description||``).trim(),distribution:(e.distribution||``).trim()||null,exp:(e.exp||``).trim()||null,batch_no:(e.batch_no||``).trim()||null,notes:(e.notes||``).trim()||null,in_qty:u,out_qty:p,unit_price:h,total_price:g,updated_at:s,deleted_at:null,is_dirty:1},v=[];return!l&&u>0&&o.type===`RAW_MATERIAL`&&h>0&&h!==Number(o.latest_price||0)&&v.push({...o,latest_price:h,updated_at:s,is_dirty:1}),await i({transactions:[_],items:v}),_}async function S(e){let[t,r]=await Promise.all([n(`items`),c(`session_info`)]),a=new Map(t.map(e=>[e.uuid,e])),o=f(),s=d(),l=r?.username||null,u=[],p=new Map;for(let t of e){let e=a.get(t.item_uuid);if(!e)continue;let n=Number(t.in_qty)||0,r=Number(t.out_qty)||0,i=n>0?n:r;if(i<=0)continue;let c=Number(t.unit_price??e.latest_price??0)||0;u.push({uuid:d(),item_uuid:e.uuid,bulk_group_uuid:t.bulk_group_uuid||s,created_by_username:t.created_by_username||l,date:t.date,description:(t.description||``).trim(),distribution:(t.distribution||``).trim()||null,exp:(t.exp||``).trim()||null,batch_no:(t.batch_no||``).trim()||null,notes:(t.notes||``).trim()||null,in_qty:n,out_qty:r,unit_price:c,total_price:i*c,updated_at:o,deleted_at:null,is_dirty:1}),n>0&&e.type===`RAW_MATERIAL`&&c>0&&c!==Number(e.latest_price||0)&&p.set(e.uuid,{...e,latest_price:c,updated_at:o,is_dirty:1})}return await i({transactions:u,items:Array.from(p.values())}),u.length}async function C(e){if(!e||e.length===0)return;let t=await n(`transactions`),r=new Set(e),i=f(),a=t.filter(e=>r.has(e.uuid)&&!e.deleted_at).map(e=>({...e,deleted_at:i,updated_at:i,is_dirty:1}));await putMany(`transactions`,a)}async function w({direction:e=`ALL`,type:t=`ALL`}={}){let[r,i]=await Promise.all([n(`items`),n(`transactions`)]),a=new Map(r.map(e=>[e.uuid,e])),o=new Map;for(let n of i){if(n.deleted_at||!n.bulk_group_uuid)continue;let r=a.get(n.item_uuid)?.type||`FINISHED_GOODS`,i=Number(n.in_qty)>0?`IN`:`OUT`;if(e!==`ALL`&&i!==e||t!==`ALL`&&r!==t)continue;let s=o.get(n.bulk_group_uuid);s||(s={bulk_group_uuid:n.bulk_group_uuid,date:n.date||``,direction:i,item_type:r,description:n.description||``,distribution:n.distribution||``,item_count:0,total_value:0,created_by_username:n.created_by_username||null,updated_at:n.updated_at||``},o.set(n.bulk_group_uuid,s)),s.item_count+=1,r===`RAW_MATERIAL`&&(s.total_value+=Number(n.total_price)||0),(n.updated_at||``)>s.updated_at&&(s.updated_at=n.updated_at||``),!s.created_by_username&&n.created_by_username&&(s.created_by_username=n.created_by_username)}return Array.from(o.values()).sort((e,t)=>{let n=(t.date||``).localeCompare(e.date||``);return n===0?(t.updated_at||``).localeCompare(e.updated_at||``):n})}async function T(e){if(!e)return[];let[t,i]=await Promise.all([n(`items`),r(`transactions`,`bulk_group_uuid`,e)]),a=new Map(t.map(e=>[e.uuid,e]));return i.filter(e=>!e.deleted_at).map(e=>{let t=a.get(e.item_uuid);return{...e,item_name:t?.name||`(Barang tidak ditemukan)`,item_code:t?.code||null,item_unit:t?.unit||null,item_type:t?.type||`FINISHED_GOODS`}}).sort((e,t)=>(e.item_name||``).localeCompare(t.item_name||``,`id`))}async function E(e){if(!e)return 0;let t=await r(`transactions`,`bulk_group_uuid`,e),n=f(),a=t.filter(e=>!e.deleted_at).map(e=>({...e,deleted_at:n,updated_at:n,is_dirty:1}));return a.length>0&&await i({transactions:a}),a.length}async function ee(e,{date:t,description:a,distribution:o=``,rows:s=[],removedUuids:l=[]}={}){if(!e)throw Error(`Rombongan tidak valid.`);let u=s.filter(e=>e.item_uuid&&Number(e.qty)>0);if(u.length===0)throw Error(`Minimal 1 barang wajib diisi. Gunakan Hapus Rombongan jika ingin membatalkan seluruh nota.`);let[p,m,h]=await Promise.all([n(`items`),r(`transactions`,`bulk_group_uuid`,e),c(`session_info`)]),g=new Map(p.map(e=>[e.uuid,e])),_=new Map(m.map(e=>[e.uuid,e])),v=f(),y=h?.username||null,b=(a||``).trim(),x=(o||``).trim()||null,S=[],C=new Set(l||[]);for(let e of C){let t=_.get(e);t&&!t.deleted_at&&S.push({...t,deleted_at:v,updated_at:v,is_dirty:1})}for(let n of u){let r=g.get(n.item_uuid);if(!r)continue;let i=r.type===`RAW_MATERIAL`,a=n.uuid?_.get(n.uuid):null,o=Number(n.qty)||0,s=n.direction?n.direction===`IN`:!a||Number(a.in_qty)>0,c=i&&Number(n.unit_price??a?.unit_price??r.latest_price??0)||0;S.push({uuid:a?a.uuid:d(),item_uuid:r.uuid,bulk_group_uuid:e,created_by_username:a?a.created_by_username??null:y,date:t,description:b,distribution:i?null:x,exp:i&&(n.exp||``).trim()||null,batch_no:(n.batch_no||``).trim()||null,notes:(n.notes||``).trim()||null,in_qty:s?o:0,out_qty:s?0:o,unit_price:c,total_price:o*c,updated_at:v,deleted_at:null,is_dirty:1})}return S.length>0&&await i({transactions:S}),u.length}async function te(e){let[t,r]=await Promise.all([n(`items`),n(`transactions`)]),i=t.filter(e=>!e.deleted_at),a=new Map(i.map(e=>[e.uuid,e])),o=new Map,s=0,c=0;for(let t of r){if(t.deleted_at)continue;let n=o.get(t.item_uuid)||0;if(o.set(t.item_uuid,n+(Number(t.in_qty)||0)-(Number(t.out_qty)||0)),(t.date||``).startsWith(e)){s++;let e=a.get(t.item_uuid);e&&e.type===`RAW_MATERIAL`&&(Number(t.out_qty)||0)>0&&(c+=Number(t.total_price)||0)}}let l=i.map(e=>({...e,balance:o.get(e.uuid)||0})).filter(e=>e.balance<=0).sort((e,t)=>e.balance-t.balance);return{totalFinished:i.filter(e=>e.type===`FINISHED_GOODS`).length,totalRaw:i.filter(e=>e.type===`RAW_MATERIAL`).length,lowStockItems:l,monthTransCount:s,monthRawExpense:c}}var ne=`sync_logs`,D=15e3;function O(e){return new Promise(t=>setTimeout(t,e))}var k=!1,A=!1;function re(e){window.__pwaIsSyncing&&(e.preventDefault(),e.returnValue=``)}function ie(e){typeof window<`u`&&window.addEventListener&&(e&&!A?(window.addEventListener(`beforeunload`,re),A=!0):!e&&A&&(window.removeEventListener(`beforeunload`,re),A=!1))}function ae(e,t=2){if(!e)return null;let n=Date.parse(e);return Number.isNaN(n)?e:new Date(n-t*1e3).toISOString()}async function oe(){try{let e=await c(ne);return Array.isArray(e)?e:[]}catch{return[]}}async function j(e){try{let t=await oe();await l(ne,[{at:new Date().toISOString(),...e},...t].slice(0,10))}catch{}}function se(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}async function ce(e,t={},n=D){let r=new AbortController,i=setTimeout(()=>r.abort(),n);try{return await fetch(e,{...t,signal:r.signal})}catch(e){if(e&&e.name===`AbortError`){let e=Error(`Koneksi timeout (${Math.round(n/1e3)} detik).`);throw e.code=`timeout`,e.retryable=!0,e.status=null,e}let t=Error(`Koneksi jaringan gagal. Periksa internet Anda.`);throw t.code=`network`,t.retryable=!0,t.status=null,t}finally{clearTimeout(i)}}function le(e,t){if(e&&e.errors&&typeof e.errors==`object`){let t=Object.keys(e.errors)[0],n=t?e.errors[t]:null;if(Array.isArray(n)&&n[0])return`${t}: ${n[0]}`}return e&&typeof e.message==`string`&&e.message.trim()!==``?e.message.trim():t}async function M(e,t){let n=null;try{n=await e.json()}catch{n=null}let r=e.status;if(r===401||r===403){let e=Error(`Sesi tidak aktif (${r}). Silakan scan ulang QR.`);return e.code=`auth`,e.status=r,e.retryable=!1,e}if(r===422){let e=le(n,`Data ditolak server (${t} 422).`),i=Error(e);return i.code=`validation`,i.status=r,i.retryable=!1,i}if(r===429){let e=Error(`Server sedang sibuk (429). Data lokal tetap aman.`);return e.code=`rate_limit`,e.status=r,e.retryable=!0,e}let i=Error(r>=500?`Server bermasalah (${r}). Data lokal tetap aman.`:`${t} gagal (${r}).`);return i.code=r>=500?`server`:`http`,i.status=r,i.retryable=r>=500,i}function N(e){let t=document.getElementById(`pwa-toast`);t&&(t.textContent=e,t.hidden=!1,clearTimeout(window.__pwaToastTimer),window.__pwaToastTimer=setTimeout(()=>{t.hidden=!0},2e3))}var ue=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m2 2 20 20"></path>
    <path d="M5 5a1 1 0 0 0-1 1v7c0 5 3.5 7.5 7.67 8.94a1 1 0 0 0 .67.01c2.35-.82 4.48-1.97 5.9-3.71"></path>
    <path d="M9.309 3.652A12.252 12.252 0 0 0 11.24 2.28a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1v7a9.784 9.784 0 0 1-.08 1.264"></path>
  </svg>
`;async function P(){let e=await o(),t=e>0;t||await u();let n=document.getElementById(`view-container`),r=document.querySelector(`.pwa-bottom-nav`),i=document.getElementById(`sync-banner`),a=document.querySelector(`.pwa-topbar-actions`),s=document.getElementById(`topbar-warehouse`),c=document.getElementById(`pwa-main`);i&&(i.hidden=!0),r&&(r.style.display=`none`),a&&(a.style.display=`none`),s&&(s.textContent=`Kartu Stok`),c&&c.classList.add(`is-unauth`);let l=t?`Ada <strong>${e} data lokal aman</strong> belum terkirim; scan ulang QR untuk melanjutkan.`:`Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.`;n&&(n.innerHTML=`
      <div class="pwa-unauth-wrap">
        <section class="pwa-card pwa-unauth-card" aria-labelledby="session-expired-title">
          <div class="pwa-unauth-icon">${ue}</div>
          <h1 class="pwa-unauth-title" id="session-expired-title">Sesi Tidak Aktif</h1>
          <p class="pwa-unauth-text">
            ${l}
          </p>
          <div class="pwa-unauth-note">
            Untuk keamanan, akses hanya dapat dibuka melalui QR Code baru dari Desktop.
          </div>
        </section>
      </div>
    `)}async function F(){let e=navigator.onLine,t=await o(),n=document.getElementById(`status-chip`),r=document.getElementById(`status-text`),i=document.getElementById(`sync-banner`),a=document.getElementById(`sync-banner-text`),s=document.getElementById(`btn-topbar-sync`),l=!!window.__pwaIsSyncing;s&&(s.classList.toggle(`has-dirty`,t>0),s.classList.toggle(`is-syncing`,l),s.disabled=!e||l,s.title=e?l?`Sedang menyinkronkan...`:t>0?`Sinkronkan (${t} perubahan belum dikirim)`:`Sinkronkan data`:`Offline — tidak dapat sinkron`),n&&r&&(e?l?(n.classList.remove(`is-warn`),r.textContent=`Sinkron...`):t>0?(n.classList.add(`is-warn`),r.textContent=`Belum sync: ${t}`):(n.classList.remove(`is-warn`),r.textContent=`Online`):(n.classList.add(`is-warn`),r.textContent=t>0?`Offline • Belum sync: ${t}`:`Offline`));let u=await c(`last_sync_at`),d=e&&t>0&&!l,f=e&&!u&&t===0&&!l;return window.__pwaSyncLocked=d,i&&a&&(i.hidden=!(d||f),d?a.textContent=`Koneksi internet tersedia dan ada ${t} perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.`:f&&(a.textContent=`Perangkat baru — tekan Sync Sekarang untuk memuat data gudang.`)),document.querySelectorAll(`[data-requires-sync-unlocked]`).forEach(e=>{e.disabled=d||l}),{isOnline:e,dirtyCount:t,mustSync:d,needsInitialSync:f,isSyncing:l}}async function de({mode:e=`manual`,onStatus:t=null}={}){let n=e===`auto`?1e4:D,r=0,o=0;try{let l=await a(`items`),u=await a(`transactions`);for(let i=0;i<l.length;i+=100){let a=l.slice(i,i+100).map(({is_dirty:e,...t})=>t);if(a.length===0)break;t?.(`Menyinkronkan barang...`);let o=await ce(`/web-api/sync/push`,{method:`POST`,credentials:`same-origin`,headers:{"Content-Type":`application/json`,Accept:`application/json`,"X-CSRF-TOKEN":se()},body:JSON.stringify({items:a,transactions:[]})},n);if(o.status===401||o.status===403){let t=await M(o,`Push`);return await j({mode:e,pushed:r,pulled:0,status:`error`,code:o.status,message:t.message}),await P(),{ok:!1,abortFollowup:!0,error:t}}if(!o.ok)throw await M(o,`Push`);let c=await o.json(),u=Array.isArray(c.synced_item_uuids)?c.synced_item_uuids:[];await s(`items`,u),r+=u.length,i+100<l.length&&await O(180)}for(let i=0;i<u.length;i+=100){let a=u.slice(i,i+100).map(({is_dirty:e,...t})=>t);if(a.length===0)break;t?.(`Menyinkronkan transaksi...`);let o=await ce(`/web-api/sync/push`,{method:`POST`,credentials:`same-origin`,headers:{"Content-Type":`application/json`,Accept:`application/json`,"X-CSRF-TOKEN":se()},body:JSON.stringify({items:[],transactions:a})},n);if(o.status===401||o.status===403){let t=await M(o,`Push`);return await j({mode:e,pushed:r,pulled:0,status:`error`,code:o.status,message:t.message}),await P(),{ok:!1,abortFollowup:!0,error:t}}if(!o.ok)throw await M(o,`Push`);let c=await o.json(),l=Array.isArray(c.synced_transaction_uuids)?c.synced_transaction_uuids:[];await s(`transactions`,l),r+=l.length,i+100<u.length&&await O(180)}let d=await c(`last_sync_at`),f=!d,p=ae(d,2),m=1,h=1,g=null,_=!0,v=[],y=[],b=document.getElementById(`status-text`);for(;_;){let a=`Memuat data... hal. ${m}`;t?.(a),b&&(m>1||f)&&(b.textContent=a);let s=new URLSearchParams({items_page:String(m),transactions_page:String(h),per_page:`100`});p&&s.set(`since`,p);let c=await ce(`/web-api/sync/pull?${s.toString()}`,{method:`GET`,credentials:`same-origin`,headers:{Accept:`application/json`}},n);if(c.status===401||c.status===403){let t=await M(c,`Pull`);return await j({mode:e,pushed:r,pulled:o,status:`error`,code:c.status,message:t.message}),await P(),{ok:!1,abortFollowup:!0,error:t}}if(!c.ok)throw await M(c,`Pull`);let l=await c.json();!g&&l.server_time&&(g=l.server_time);let u=(l.items||[]).map(e=>({...e,is_dirty:0})),d=(l.transactions||[]).map(e=>({...e,bulk_group_uuid:e.bulk_group_uuid||null,created_by_username:e.username||e.created_by_username||null,is_dirty:0}));f?(await i({items:u,transactions:d}),o+=u.length+d.length):(v.push(...u),y.push(...d)),_=!!l.has_more,_&&(m+=1,h+=1)}let x=g?[{key:`last_sync_at`,value:g}]:[];return f?x.length>0&&await i({meta:x}):(o=v.length+y.length,await i({items:v,transactions:y,meta:x})),await j({mode:e,pushed:r,pulled:o,status:`ok`,code:200,message:`OK`}),{ok:!0,abortFollowup:!1,pushed:r,pulled:o}}catch(t){let n=t?.code||t?.status||`error`,i=t?.message||`Gagal melakukan sinkronisasi`;return await j({mode:e,pushed:r,pulled:o,status:`error`,code:n,message:i}),{ok:!1,abortFollowup:n===`auth`||n===`rate_limit`||n===`validation`,error:t}}}async function fe({mode:e=`manual`,onStatus:t=null,silentToast:n=!1}={}){if(window.__pwaIsSyncing)return k=!0,{ok:!1,queued:!0};if(!navigator.onLine)return await j({mode:e,pushed:0,pulled:0,status:`offline`,code:`offline`,message:`Offline`}),n||N(`Sedang offline. Hubungkan internet untuk sync.`),{ok:!1,offline:!0};window.__pwaIsSyncing=!0,k=!1,ie(!0);let r=document.getElementById(`btn-banner-sync`),i=document.getElementById(`btn-topbar-sync`);r&&(r.disabled=!0),i&&(i.disabled=!0,i.classList.add(`is-syncing`)),await F();let a={ok:!1,abortFollowup:!1};try{let r=e,i=!0;for(;i;)a=await de({mode:r,onStatus:t}),k&&!a.abortFollowup&&navigator.onLine?(k=!1,r=`auto`,i=!0):(k=!1,i=!1);return n||(a.ok?N(`Sinkronisasi selesai`):a.error?.code!==`auth`&&N(a.error?.message||`Gagal melakukan sinkronisasi`)),a}finally{window.__pwaIsSyncing=!1,k=!1,ie(!1),r&&(r.disabled=!1),i&&(i.classList.remove(`is-syncing`),i.disabled=!navigator.onLine),await F()}}async function pe(e={}){return!!(await fe(e)).ok}async function I(e,{onSyncStart:t=null,onSyncEnd:n=null,onStatus:r=null}={}){let i=await e();if(!navigator.onLine)return await F(),N(`Tersimpan lokal (offline)`),{saved:!0,synced:!1,offline:!0,result:i};t?.();let a;try{a=await fe({mode:`auto`,onStatus:r,silentToast:!0})}finally{n?.()}return a.ok?(N(`Tersimpan & tersinkron`),{saved:!0,synced:!0,offline:!1,result:i}):a.queued?{saved:!0,synced:!1,queued:!0,offline:!1,result:i}:(a.error?.code===`auth`||(a.error?.code===`validation`?N(`Tersimpan lokal. ${a.error.message}`):N(`Tersimpan lokal. Gagal kirim ke server`)),{saved:!0,synced:!1,offline:!1,error:a.error,result:i})}function me(e){let t=String(e||``).match(/^(\d{4})-(\d{2})-(\d{2})$/);return t?`${t[3]}/${t[2]}/${t[1]}`:String(e||``)}var L=30,he=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M3 12a9 9 0 1 0 3-6.7L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M12 7v5l3 2"></path>
  </svg>
`,ge=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;async function _e({bulkGroupUuid:e,onChanged:t=null,onBackToHistory:n=null}={}){let r=document.getElementById(`pwa-sheet-overlay`);r&&r.remove();let i=await T(e),a=i[0]||null,o=a?.item_type===`RAW_MATERIAL`,s=!a||Number(a.in_qty)>0,c=o?i.reduce((e,t)=>e+(Number(t.total_price)||0),0):0,l=document.createElement(`div`);l.id=`pwa-sheet-overlay`,l.className=`pwa-sheet-overlay`,l.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-detail-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="bulk-detail-title">Detail Rombongan</h2>
            ${a?`<span class="pwa-pill ${s?`is-in`:`is-out`}">${s?`Masuk`:`Keluar`}</span>`:``}
          </div>
          ${a?`<div class="pwa-row-sub pwa-tabular">${R(me(a.date))} · ${R(a.description)}${a.created_by_username?` · Oleh: ${R(a.created_by_username)}`:``}</div>`:``}
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ge}
        </button>
      </header>
      <div class="pwa-sheet-body">
        ${i.length===0?`<div class="pwa-empty">Rombongan ini sudah tidak memiliki baris aktif.</div>`:`
          ${o&&c>0?`<div class="pwa-submeta pwa-tabular" style="margin-bottom: 8px;">Total nilai: <strong>${m(c)}</strong></div>`:``}
          <div class="pwa-list">
            ${i.map(e=>{let t=Number(e.in_qty)>0?e.in_qty:e.out_qty,n=e.item_unit?` ${e.item_unit}`:``,r=[e.batch_no?`Batch: ${e.batch_no}`:``,o&&e.exp?`Exp: ${e.exp}`:!o&&e.distribution?`Distribusi: ${e.distribution}`:``].filter(Boolean).join(` · `);return`
                  <div class="pwa-row pwa-item-card" style="cursor: default;">
                    <div class="pwa-item-info">
                      <div class="pwa-item-name">${R(e.item_name)}</div>
                      ${r?`<div class="pwa-row-sub">${R(r)}</div>`:``}
                    </div>
                    <div class="pwa-item-bal pwa-tabular">
                      ${p(t)}<span class="pwa-unit">${R(n)}</span>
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
  `,document.body.appendChild(l);let u=()=>l.remove();l.querySelector(`#sheet-close`).addEventListener(`click`,u),l.querySelector(`#btn-bulk-close-empty`)?.addEventListener(`click`,u),l.addEventListener(`click`,e=>{e.target===l&&!window.__pwaIsSyncing&&u()}),l.querySelector(`#btn-bulk-back`)?.addEventListener(`click`,()=>{u(),n()});let d=l.querySelector(`#btn-del-bulk-group`);d&&(d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing),d.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing||window.__pwaSyncLocked||!confirm(`Hapus ${i.length} transaksi dari rombongan ini?`))return;d.disabled=!0,d.textContent=`Menyimpan...`;let n=null;try{n=await I(()=>E(e),{onSyncStart:()=>{d.disabled=!0,d.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{d.textContent=`Hapus Rombongan (${i.length})`,d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){N(e?.message||`Gagal menghapus rombongan`),d.textContent=`Hapus Rombongan (${i.length})`,d.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}u(),n?.error?.code!==`auth`&&t&&await t()}))}async function ve({onChanged:e=null}={}){let t=document.getElementById(`pwa-sheet-overlay`);t&&t.remove();let n=`ALL`,r=`ALL`,i=L,a=document.createElement(`div`);a.id=`pwa-sheet-overlay`,a.className=`pwa-sheet-overlay`,a.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="bulk-hist-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="bulk-hist-title">Riwayat Input Massal</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup">
          ${ge}
        </button>
      </header>
      <div class="pwa-sheet-body">
        <div class="pwa-toolbar-row" style="margin-bottom: 8px;">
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
        <div id="bh-meta" class="pwa-submeta pwa-tabular" style="margin-bottom: 8px;"></div>
        <div id="bh-list" class="pwa-list"></div>
        <div id="bh-more-wrap" style="margin-top: 10px;"></div>
      </div>
    </section>
  `,document.body.appendChild(a);let o=()=>a.remove();a.querySelector(`#sheet-close`).addEventListener(`click`,o),a.addEventListener(`click`,e=>{e.target===a&&o()});let s=a.querySelector(`#bh-meta`),c=a.querySelector(`#bh-list`),l=a.querySelector(`#bh-more-wrap`),u=async()=>{let t=await w({direction:n,type:r});if(t.length===0){s.textContent=``,c.innerHTML=`<div class="pwa-empty">Belum ada riwayat input massal.</div>`,l.innerHTML=``;return}let a=t.length,o=t.slice(0,Math.min(i,a)),d=Math.max(0,a-o.length),f=Math.min(L,d);s.textContent=d>0?`Menampilkan ${o.length} dari ${a} rombongan`:`Menampilkan ${a} rombongan`,c.innerHTML=o.map(e=>{let t=e.direction===`IN`,n=e.item_type===`RAW_MATERIAL`,r=[me(e.date),n?`Bahan Baku`:`Produk Jadi`,`${e.item_count} item`,e.created_by_username?`Oleh: ${e.created_by_username}`:``].filter(Boolean);return`
          <button type="button" class="pwa-row pwa-item-card" data-group-uuid="${R(e.bulk_group_uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${R(e.description||`Input Massal`)}</div>
              <div class="pwa-row-sub pwa-tabular">${R(r.join(` · `))}</div>
              ${n&&e.total_value>0?`<div class="pwa-row-sub pwa-tabular">${m(e.total_value)}</div>`:``}
            </div>
            <span class="pwa-pill ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`}</span>
          </button>
        `}).join(``),d>0?(l.innerHTML=`
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-bh-load-more">
          Muat ${f} lagi (sisa ${d})
        </button>
      `,l.querySelector(`#btn-bh-load-more`).addEventListener(`click`,()=>{i+=L,u()})):a>L?l.innerHTML=`<div class="pwa-submeta pwa-tabular" style="text-align: center;">Semua ${a} rombongan ditampilkan</div>`:l.innerHTML=``,c.querySelectorAll(`[data-group-uuid]`).forEach(t=>{t.addEventListener(`click`,()=>{_e({bulkGroupUuid:t.dataset.groupUuid,onChanged:e,onBackToHistory:()=>ve({onChanged:e})})})})};a.querySelector(`#bh-dir`).addEventListener(`change`,e=>{n=e.target.value,i=L,u()}),a.querySelector(`#bh-type`).addEventListener(`change`,e=>{r=e.target.value,i=L,u()}),await u()}function R(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function z(){return new Date().toISOString().slice(0,10)}function B(){return{item_uuid:``,batch_no:``,exp:``,qty:``,notes:``,unit_price:``,priceTouched:!1}}var ye=`
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,be=`
  <svg class="pwa-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function xe(e){return!!(e.item_uuid||String(e.batch_no||``).trim()||String(e.exp||``).trim()||String(e.qty||``).trim()||String(e.notes||``).trim()||e.priceTouched)}function Se(e,t){return e.some(e=>String(e.notes||``).trim()!==``||t&&e.priceTouched)}var Ce=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`;async function V(e,{state:t,onOpenHistory:n=null,onEditDone:r=null,onEditCancel:i=null}={}){let a=!!t.editBulkGroupUuid,o=t.bulkMode||`IN`,s=t.bulkItemType||t.itemType||`FINISHED_GOODS`;t.bulkItemType=s;let c=s===`RAW_MATERIAL`,l=t.bulkDate||z(),u=t.bulkDesc||``,d=t.bulkDist||``,f=!!t.bulkShowAdv;t.bulkRows&&t.bulkRows.length!==0||(t.bulkRows=[B()]);let p=await h({type:s}),m=new Map(p.map(e=>[e.uuid,e])),g=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,_=!f&&Se(t.bulkRows,c),v=()=>{let n=e.querySelector(`#btn-save-bulk`);if(!n)return;let r=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,i=o===`IN`?`Masuk`:`Keluar`;n.textContent=a?r>0?`Simpan Perubahan (${r})`:`Simpan Perubahan`:r>0?`Simpan Semua · ${i} (${r})`:`Simpan Semua (${i})`},y=()=>{let n=e.querySelector(`#btn-bulk-adv`),r=e.querySelector(`#bulk-adv-text`);if(!n||!r)return;let i=!f&&Se(t.bulkRows,c);n.classList.toggle(`has-draft`,i),r.textContent=i?`Opsi Lanjutan (ada draft)`:`Opsi Lanjutan`};e.innerHTML=`
    <div class="pwa-bulk-wrap">
      ${a?`
        <div class="pwa-detail-nav">
          <button type="button" class="pwa-back-btn" id="btn-edit-bulk-cancel">
            ${Ce}
            <span>Kembali</span>
          </button>
          <span class="pwa-pill ${o===`IN`?`is-in`:`is-out`}">${o===`IN`?`Masuk`:`Keluar`} · ${c?`Bahan Baku`:`Produk Jadi`}</span>
        </div>
        <h1 class="pwa-detail-title" style="margin-bottom: 4px;">Edit Rombongan</h1>
      `:`
        <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
          <button type="button" role="tab" aria-selected="${String(!c)}" class="pwa-seg-btn ${c?``:`is-active`}" data-item-type="FINISHED_GOODS">Produk Jadi</button>
          <button type="button" role="tab" aria-selected="${String(c)}" class="pwa-seg-btn ${c?`is-active`:``}" data-item-type="RAW_MATERIAL">Bahan Baku</button>
        </div>
      `}

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        ${a?``:`
          <div class="pwa-field">
            <label>Arah Transaksi</label>
            <div class="pwa-bulk-top-bar" style="margin-bottom: 0;">
              <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal" style="flex: 1;">
                <button type="button" role="tab" aria-selected="${String(o===`IN`)}" class="pwa-seg-btn ${o===`IN`?`is-active is-in`:``}" data-mode="IN">Masuk</button>
                <button type="button" role="tab" aria-selected="${String(o===`OUT`)}" class="pwa-seg-btn ${o===`OUT`?`is-active is-out`:``}" data-mode="OUT">Keluar</button>
              </div>
              <button type="button" class="pwa-icon-btn pwa-bulk-history-btn" id="btn-bulk-history" title="Riwayat Input Massal" aria-label="Riwayat Input Massal">
                ${he}
              </button>
            </div>
          </div>
        `}
        <div class="pwa-field">
          <label for="m-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="m-date" value="${R(l)}" class="pwa-tabular">
        </div>
        <div class="pwa-field" ${c?`style="margin-bottom: 0;"`:``}>
          <label for="m-desc">Keterangan Umum <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="m-desc" value="${R(u)}" placeholder="Misal: Penerimaan Supplier / Produksi">
        </div>
        ${c?``:`
          <div class="pwa-field" style="margin-bottom: 0;">
            <label for="m-dist-header">Distribusi</label>
            <input type="text" id="m-dist-header" value="${R(d)}" placeholder="Opsional (berlaku semua baris)">
          </div>
        `}
      </section>

      <div class="pwa-bulk-adv-bar">
        <button type="button" class="pwa-bulk-adv-btn ${f?`is-open`:``} ${_?`has-draft`:``}" id="btn-bulk-adv" aria-expanded="${String(f)}">
          <span id="bulk-adv-text">${_?`Opsi Lanjutan (ada draft)`:`Opsi Lanjutan`}</span>
          ${be}
        </button>
        <span class="pwa-row-sub">${c?`Catatan & Harga`:`Catatan`}</span>
      </div>

      <div id="bulk-rows">
        ${t.bulkRows.map((e,n)=>{let r=m.get(e.item_uuid),i=r?.unit?`Jumlah (${R(r.unit)})`:`Jumlah`,a=e.priceTouched?e.unit_price:r?r.latest_price??0:``;return`
              <article class="pwa-card pwa-bulk-card" data-idx="${n}">
                <header class="pwa-bulk-head">
                  <strong>Barang #${n+1}</strong>
                  ${t.bulkRows.length>1?`<button type="button" class="pwa-bulk-remove btn-remove-row" data-idx="${n}" aria-label="Hapus Barang #${n+1}">${ye}</button>`:``}
                </header>

                <div class="pwa-field">
                  <label for="m-item-${n}">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
                  <select id="m-item-${n}" class="m-item" data-idx="${n}">
                    <option value="">-- Pilih ${c?`Bahan Baku`:`Produk Jadi`} --</option>
                    ${p.map(t=>`<option value="${R(t.uuid)}" ${t.uuid===e.item_uuid?`selected`:``}>${R(t.name)} (${R(t.unit||`-`)})</option>`).join(``)}
                  </select>
                </div>

                ${c?`
                  <div class="pwa-field-row">
                    <div class="pwa-field">
                      <label for="m-batch-${n}">No. Batch</label>
                      <input type="text" id="m-batch-${n}" class="m-batch" data-idx="${n}" value="${R(e.batch_no)}" placeholder="Opsional">
                    </div>
                    <div class="pwa-field">
                      <label for="m-exp-${n}">Expired (Exp)</label>
                      <input type="text" id="m-exp-${n}" class="m-exp" data-idx="${n}" value="${R(e.exp)}" placeholder="Opsional">
                    </div>
                  </div>
                `:`
                  <div class="pwa-field">
                    <label for="m-batch-${n}">No. Batch</label>
                    <input type="text" id="m-batch-${n}" class="m-batch" data-idx="${n}" value="${R(e.batch_no)}" placeholder="Opsional">
                  </div>
                `}

                <div class="pwa-field" ${f?``:`style="margin-bottom: 0;"`}>
                  <label for="m-qty-${n}">${i} <span class="pwa-req" aria-hidden="true">*</span></label>
                  <input type="number" id="m-qty-${n}" class="num-right m-qty" data-idx="${n}" min="0.01" step="any" value="${R(e.qty)}" placeholder="0" inputmode="decimal">
                </div>

                ${f?`
                  <div class="pwa-bulk-adv-fields">
                    ${c?`
                      <div class="pwa-field">
                        <label for="m-price-${n}">Harga Satuan (Rp)</label>
                        <input type="number" id="m-price-${n}" class="num-right m-price" data-idx="${n}" min="0" step="1" value="${R(a)}" placeholder="0" inputmode="numeric">
                      </div>
                    `:``}
                    <div class="pwa-field" style="margin-bottom: 0;">
                      <label for="m-notes-${n}">Catatan</label>
                      <input type="text" id="m-notes-${n}" class="m-notes" data-idx="${n}" value="${R(e.notes)}" placeholder="Opsional">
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
      <button type="button" class="btn ${o===`IN`?`btn-in`:`btn-out`} pwa-btn-block pwa-btn-lg" id="btn-save-bulk" data-requires-sync-unlocked>
        ${g>0?`Simpan Semua · ${o===`IN`?`Masuk`:`Keluar`} (${g})`:`Simpan Semua (${o===`IN`?`Masuk`:`Keluar`})`}
      </button>
    </div>
  `,e.querySelectorAll(`[data-mode]`).forEach(n=>{n.addEventListener(`click`,()=>{t.bulkMode=n.dataset.mode,V(e,{state:t})})}),e.querySelectorAll(`[data-item-type]`).forEach(n=>{n.addEventListener(`click`,()=>{let r=n.dataset.itemType;r!==s&&(!t.bulkRows.some(xe)||confirm(`Ganti tipe barang akan mengosongkan baris saat ini. Lanjutkan?`))&&(t.bulkItemType=r,t.bulkRows=[B()],t.bulkDist=``,V(e,{state:t}))})}),e.querySelector(`#m-date`).addEventListener(`change`,e=>{t.bulkDate=e.target.value}),e.querySelector(`#m-desc`).addEventListener(`input`,e=>{t.bulkDesc=e.target.value});let b=e.querySelector(`#m-dist-header`);b&&b.addEventListener(`input`,e=>{t.bulkDist=e.target.value}),e.querySelector(`#btn-bulk-adv`).addEventListener(`click`,()=>{t.bulkShowAdv=!f,V(e,{state:t})}),e.querySelectorAll(`.m-item`).forEach(n=>{n.addEventListener(`change`,()=>{let r=Number(n.dataset.idx);t.bulkRows[r].item_uuid=n.value;let i=m.get(n.value);t.bulkRows[r].unit_price=i&&c?String(i.latest_price??0):``,t.bulkRows[r].priceTouched=!1,V(e,{state:t})})}),e.querySelectorAll(`.m-batch`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].batch_no=e.value})}),e.querySelectorAll(`.m-exp`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].exp=e.value})}),e.querySelectorAll(`.m-qty`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].qty=e.value,v()})}),e.querySelectorAll(`.m-price`).forEach(e=>{e.addEventListener(`input`,()=>{let n=Number(e.dataset.idx);t.bulkRows[n].unit_price=e.value,t.bulkRows[n].priceTouched=!0,y()})}),e.querySelectorAll(`.m-notes`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].notes=e.value,y()})}),e.querySelectorAll(`.btn-remove-row`).forEach(o=>{o.addEventListener(`click`,()=>{let s=Number(o.dataset.idx),c=t.bulkRows[s];a&&c&&c.uuid&&(Array.isArray(t.editBulkRemovedUuids)||(t.editBulkRemovedUuids=[]),t.editBulkRemovedUuids.push(c.uuid)),t.bulkRows.splice(s,1),V(e,{state:t,onOpenHistory:n,onEditDone:r,onEditCancel:i})})});let x=e.querySelector(`#btn-edit-bulk-cancel`);x&&x.addEventListener(`click`,()=>{t.editBulkGroupUuid=null,t.editBulkRemovedUuids=[],t.bulkRows=[B()],t.bulkDesc=``,t.bulkDist=``,t.bulkShowAdv=!1,i?.()});let C=e.querySelector(`#btn-bulk-history`);C&&C.addEventListener(`click`,()=>{n?n():ve({onChanged:()=>V(e,{state:t,onOpenHistory:n})})});let w=e.querySelector(`#btn-add-row`),T=e.querySelector(`#btn-save-bulk`),E=!1;w.addEventListener(`click`,()=>{E||window.__pwaIsSyncing||(t.bulkRows.push(B()),V(e,{state:t}))}),T.addEventListener(`click`,async()=>{if(E||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){N(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let i=(t.bulkDesc||``).trim();if(!i){N(`Keterangan umum wajib diisi`);return}let s=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0);if(s.length===0){N(`Pilih minimal 1 barang dengan jumlah > 0`);return}let l=!!t.bulkShowAdv;if(!l&&Se(s,c)&&!confirm(`Opsi Lanjutan mati. Catatan/Harga tidak akan ikut disimpan. Tetap simpan?`))return;let u=s.map(e=>({uuid:e.uuid||null,direction:o,item_uuid:e.item_uuid,date:t.bulkDate||z(),description:i,batch_no:e.batch_no,distribution:c?``:t.bulkDist||``,exp:c?e.exp:``,notes:l||a?e.notes:``,in_qty:o===`IN`?Number(e.qty):0,out_qty:o===`OUT`?Number(e.qty):0,unit_price:c?l&&e.priceTouched&&e.unit_price!==``||a&&e.unit_price!==``?Number(e.unit_price):void 0:0})),d=t.editBulkGroupUuid,f=Array.isArray(t.editBulkRemovedUuids)?[...t.editBulkRemovedUuids]:[];E=!0,T.disabled=!0,w.disabled=!0,T.textContent=`Menyimpan...`;let p=0,m=null;try{m=await I(async()=>(p=d?await ee(d,{date:t.bulkDate||z(),description:i,distribution:c?``:t.bulkDist||``,rows:u,removedUuids:f}):await S(u),t.editBulkGroupUuid=null,t.editBulkRemovedUuids=[],t.bulkRows=[B()],t.bulkDesc=``,t.bulkDist=``,t.bulkShowAdv=!1,p),{onSyncStart:()=>{T.disabled=!0,w.disabled=!0,T.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{v();let e=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);T.disabled=e,w.disabled=e}})}catch(e){N(e?.message||`Gagal menyimpan transaksi massal`),v();let t=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);T.disabled=t,w.disabled=t;return}finally{E=!1}m?.offline?N(`${p} transaksi tersimpan lokal (offline)`):m&&!m.synced&&!m.queued&&m.error?.code!==`auth`&&(m.error?.code===`validation`?N(`${p} transaksi tersimpan lokal. ${m.error.message}`):N(`${p} transaksi tersimpan lokal. Gagal kirim ke server`)),m?.error?.code!==`auth`&&(d&&r?await r(d):V(e,{state:t,onOpenHistory:n}))}),await F()}var H=30;function U(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function we(e){let t=String(e||``).match(/^(\d{4})-(\d{2})-(\d{2})$/);return t?`${t[3]}/${t[2]}/${t[1]}`:String(e||``)}var Te=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`,Ee=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
`,De=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,Oe=null;async function ke(e,{state:t,onBack:n,onOpenGroup:r}={}){let i=t.bulkHistDir||`ALL`,a=t.bulkHistType||`ALL`,o=t.bulkHistSearch||``;(!Number.isFinite(t.bulkHistVisibleLimit)||t.bulkHistVisibleLimit<H)&&(t.bulkHistVisibleLimit=H);let s=await w({direction:i,type:a});e.innerHTML=`
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-bh-back">
        ${Te}
        <span>Kembali</span>
      </button>
    </div>

    <section class="pwa-toolbar" aria-label="Filter riwayat input massal">
      <h1 class="pwa-detail-title" style="margin-bottom: 6px;">Riwayat Input Massal</h1>
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">${Ee}</span>
        <input type="search" id="bh-search" aria-label="Cari keterangan atau penginput" value="${U(o)}" placeholder="Cari keterangan, distribusi, atau penginput...">
        <button type="button" class="pwa-search-clear" id="btn-bh-clear-search" aria-label="Bersihkan pencarian" ${o?``:`hidden`}>
          ${De}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="bh-dir-filter" aria-label="Filter arah">
          <option value="ALL" ${i===`ALL`?`selected`:``}>Semua Arah</option>
          <option value="IN" ${i===`IN`?`selected`:``}>Masuk</option>
          <option value="OUT" ${i===`OUT`?`selected`:``}>Keluar</option>
        </select>
        <select id="bh-type-filter" aria-label="Filter tipe">
          <option value="ALL" ${a===`ALL`?`selected`:``}>Semua Tipe</option>
          <option value="FINISHED_GOODS" ${a===`FINISHED_GOODS`?`selected`:``}>Produk Jadi</option>
          <option value="RAW_MATERIAL" ${a===`RAW_MATERIAL`?`selected`:``}>Bahan Baku</option>
        </select>
      </div>
      <div class="pwa-submeta pwa-tabular" id="bh-count-meta"></div>
    </section>

    <section class="pwa-list" id="bh-group-list" aria-label="Daftar rombongan massal"></section>
    <div id="bh-load-more-wrap" style="margin-top: 10px;"></div>
  `;let c=e.querySelector(`#bh-search`),l=e.querySelector(`#btn-bh-clear-search`),u=e.querySelector(`#bh-count-meta`),d=e.querySelector(`#bh-group-list`),f=e.querySelector(`#bh-load-more-wrap`),p=()=>{let e=(t.bulkHistSearch||``).trim().toLowerCase(),n=e?s.filter(t=>`${t.description||``} ${t.distribution||``} ${t.created_by_username||``}`.toLowerCase().includes(e)):s;if(l&&(l.hidden=!c.value),n.length===0){u.textContent=``,d.innerHTML=`<div class="pwa-empty">${e?`Tidak ada rombongan yang cocok dengan pencarian.`:`Belum ada riwayat input massal.`}</div>`,f.innerHTML=``;return}let i=n.length,a=Math.min(t.bulkHistVisibleLimit||H,i),o=n.slice(0,a),h=Math.max(0,i-o.length),g=Math.min(H,h);u.textContent=h>0?`Menampilkan ${o.length} dari ${i} rombongan`:`Menampilkan ${i} rombongan`,d.innerHTML=o.map(e=>{let t=e.direction===`IN`,n=e.item_type===`RAW_MATERIAL`,r=[we(e.date),n?`Bahan Baku`:`Produk Jadi`,`${e.item_count} item`,e.created_by_username?`Oleh: ${e.created_by_username}`:``].filter(Boolean);return`
          <button type="button" class="pwa-row pwa-item-card" data-group-uuid="${U(e.bulk_group_uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${U(e.description||`Input Massal`)}</div>
              <div class="pwa-row-sub pwa-tabular">${U(r.join(` · `))}</div>
              ${n&&e.total_value>0?`<div class="pwa-row-sub pwa-tabular">${m(e.total_value)}</div>`:``}
            </div>
            <span class="pwa-pill ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`}</span>
          </button>
        `}).join(``),d.querySelectorAll(`[data-group-uuid]`).forEach(e=>{e.addEventListener(`click`,()=>r?.(e.dataset.groupUuid))}),h>0?(f.innerHTML=`
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-bh-more">
          Muat ${g} lagi (sisa ${h})
        </button>
      `,f.querySelector(`#btn-bh-more`).addEventListener(`click`,()=>{t.bulkHistVisibleLimit=(t.bulkHistVisibleLimit||H)+H,p()})):i>H?f.innerHTML=`<div class="pwa-submeta pwa-tabular" style="text-align: center;">Semua ${i} rombongan ditampilkan</div>`:f.innerHTML=``};p(),e.querySelector(`#btn-bh-back`).addEventListener(`click`,()=>n?.()),e.querySelector(`#bh-dir-filter`).addEventListener(`change`,i=>{t.bulkHistDir=i.target.value,t.bulkHistVisibleLimit=H,ke(e,{state:t,onBack:n,onOpenGroup:r})}),e.querySelector(`#bh-type-filter`).addEventListener(`change`,i=>{t.bulkHistType=i.target.value,t.bulkHistVisibleLimit=H,ke(e,{state:t,onBack:n,onOpenGroup:r})}),c.addEventListener(`input`,()=>{t.bulkHistSearch=c.value,t.bulkHistVisibleLimit=H,clearTimeout(Oe),Oe=setTimeout(p,120)}),l.addEventListener(`click`,()=>{t.bulkHistSearch=``,t.bulkHistVisibleLimit=H,c.value=``,p(),c.focus()}),await F()}async function Ae(e,{bulkGroupUuid:t,onBack:n,onEdit:r,onDeleted:i}={}){let a=await T(t),o=a[0]||null,s=o?.item_type===`RAW_MATERIAL`,c=!o||Number(o.in_qty)>0,l=s?a.reduce((e,t)=>e+(Number(t.total_price)||0),0):0;e.innerHTML=`
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-bg-back">
        ${Te}
        <span>Kembali</span>
      </button>
      ${a.length>0?`
        <div class="pwa-detail-actions-sm">
          <button type="button" class="btn btn-secondary btn-sm" id="btn-bg-edit" data-requires-sync-unlocked>Ubah</button>
          <button type="button" class="btn btn-danger btn-sm" id="btn-bg-del" data-requires-sync-unlocked>Hapus</button>
        </div>
      `:``}
    </div>

    ${o?`
      <section class="pwa-detail-header" aria-label="Ringkasan rombongan">
        <div class="pwa-sheet-title-row" style="margin-bottom: 4px;">
          <h1 class="pwa-detail-title">${U(o.description||`Input Massal`)}</h1>
          <span class="pwa-pill ${c?`is-in`:`is-out`}">${c?`Masuk`:`Keluar`}</span>
        </div>
        <div class="pwa-row-sub pwa-tabular">
          ${U([we(o.date),s?`Bahan Baku`:`Produk Jadi`,`${a.length} barang`,!s&&o.distribution?`Distribusi: ${o.distribution}`:``,o.created_by_username?`Oleh: ${o.created_by_username}`:``].filter(Boolean).join(` · `))}
        </div>
        ${s&&l>0?`
          <div class="pwa-detail-balance-box" style="margin-top: 10px;">
            <span class="pwa-detail-bal-label">Total Nilai</span>
            <strong class="pwa-detail-bal-val pwa-tabular">${m(l)}</strong>
          </div>
        `:``}
      </section>

      <section class="pwa-list" aria-label="Daftar barang dalam rombongan" style="margin-top: 10px;">
        ${a.map(e=>{let t=Number(e.in_qty)>0?e.in_qty:e.out_qty,n=e.item_unit?` ${e.item_unit}`:``,r=[e.batch_no?`Batch: ${e.batch_no}`:``,s&&e.exp?`Exp: ${e.exp}`:!s&&e.distribution?`Distribusi: ${e.distribution}`:``].filter(Boolean).join(` · `);return`
              <div class="pwa-row pwa-item-card" style="cursor: default;">
                <div class="pwa-item-info">
                  <div class="pwa-item-name">${U(e.item_name)}</div>
                  ${r?`<div class="pwa-row-sub">${U(r)}</div>`:``}
                  ${e.notes?`<div class="pwa-trans-notes">${U(e.notes)}</div>`:``}
                  ${s&&Number(e.unit_price||0)>0?`<div class="pwa-row-sub pwa-tabular">Harga: ${m(e.unit_price)} · Total: ${m(e.total_price)}</div>`:``}
                </div>
                <div class="pwa-item-bal pwa-tabular">
                  ${p(t)}<span class="pwa-unit">${U(n)}</span>
                </div>
              </div>
            `}).join(``)}
      </section>

      <div style="margin-top: 12px;">
        <button type="button" class="btn btn-danger pwa-btn-block" id="btn-bg-del-footer" data-requires-sync-unlocked>
          Hapus Rombongan (${a.length})
        </button>
      </div>
    `:`<div class="pwa-empty">Rombongan ini sudah tidak memiliki baris aktif.</div>`}
  `,e.querySelector(`#btn-bg-back`).addEventListener(`click`,()=>n?.());let u=e.querySelector(`#btn-bg-edit`);u&&u.addEventListener(`click`,()=>r?.(t));let d=async e=>{if(window.__pwaIsSyncing||window.__pwaSyncLocked||!confirm(`Hapus ${a.length} transaksi dalam rombongan ini?`))return;e.disabled=!0,e.textContent=`Menyimpan...`;let n=null;try{n=await I(()=>E(t),{onSyncStart:()=>{e.disabled=!0,e.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{e.textContent=`Hapus Rombongan (${a.length})`,e.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(t){N(t?.message||`Gagal menghapus rombongan`),e.textContent=`Hapus Rombongan (${a.length})`,e.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}n?.error?.code!==`auth`&&i?.()};e.querySelector(`#btn-bg-del`)?.addEventListener(`click`,e=>d(e.currentTarget)),e.querySelector(`#btn-bg-del-footer`)?.addEventListener(`click`,e=>d(e.currentTarget)),await F()}function W(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}var je=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,Me=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
`,Ne=`
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function Pe({existingItem:e=null,defaultType:t=`FINISHED_GOODS`,onSaved:n=null}={}){let r=document.getElementById(`pwa-sheet-overlay`);r&&r.remove();let i=!!e,a=e?.type||t,o=i&&!!(e.category&&String(e.category).trim()||a===`RAW_MATERIAL`&&Number(e.latest_price||0)>0||e.notes&&String(e.notes).trim()),s=document.createElement(`div`);s.id=`pwa-sheet-overlay`,s.className=`pwa-sheet-overlay`,s.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="sheet-title">${i?`Ubah Barang`:`Tambah Barang`}</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form">
          ${je}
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
          <input type="text" id="f-code" value="${W(e?.code)}" placeholder="Opsional">
        </div>
        <div class="pwa-field">
          <label for="f-name">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="f-name" required value="${W(e?.name)}" placeholder="Nama barang">
        </div>
        <div class="pwa-field">
          <label for="f-unit">Satuan</label>
          <input type="text" id="f-unit" value="${W(e?.unit)}" placeholder="pcs, kg, dus, dll">
        </div>

        <div class="pwa-accordion">
          <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(o)}">
            <span>Opsi Lanjutan</span>
            ${Ne}
          </button>
          <div class="pwa-accordion-body" id="adv-section" ${o?``:`hidden`}>
            <div class="pwa-field">
              <label for="f-category">Kategori</label>
              <input type="text" id="f-category" value="${W(e?.category)}" placeholder="Opsional">
            </div>
            <div class="pwa-field" id="wrap-latest-price" ${a===`RAW_MATERIAL`?``:`hidden`}>
              <label for="f-latest-price">Harga Acuan Terakhir (Rp)</label>
              <input type="number" id="f-latest-price" class="num-right" min="0" step="1" value="${W(e?.latest_price??0)}" inputmode="numeric">
            </div>
            <div class="pwa-field" style="margin-bottom: 0;">
              <label for="f-notes">Catatan</label>
              <textarea id="f-notes" rows="2" placeholder="Catatan tambahan">${W(e?.notes)}</textarea>
            </div>
          </div>
        </div>
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="item-form" class="btn btn-primary pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>Simpan</button>
      </footer>
    </section>
  `,document.body.appendChild(s);let c=s.querySelector(`[data-requires-sync-unlocked]`);c&&(c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));let l=!1,u=()=>s.remove();s.querySelector(`#sheet-close`).addEventListener(`click`,u),s.addEventListener(`click`,e=>{e.target===s&&!l&&u()});let d=s.querySelector(`#f-type`),f=s.querySelector(`#wrap-latest-price`);d.addEventListener(`change`,()=>{f.hidden=d.value!==`RAW_MATERIAL`});let p=s.querySelector(`#btn-toggle-adv`),m=s.querySelector(`#adv-section`);p.addEventListener(`click`,()=>{let e=m.hidden;m.hidden=!e,p.setAttribute(`aria-expanded`,String(e))}),s.querySelector(`#item-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),l||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){N(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let r=s.querySelector(`#f-name`).value.trim();if(!r)return;let i=d.value,a={type:i,code:s.querySelector(`#f-code`).value,name:r,unit:s.querySelector(`#f-unit`).value,category:s.querySelector(`#f-category`).value,latest_price:i===`RAW_MATERIAL`?s.querySelector(`#f-latest-price`).value:0,notes:s.querySelector(`#f-notes`).value};l=!0,c&&(c.disabled=!0,c.textContent=`Menyimpan...`);let o=null;try{o=await I(()=>v(a,e?.uuid||null),{onSyncStart:()=>{c&&(c.disabled=!0,c.textContent=`Menyimpan & sinkron...`)},onSyncEnd:()=>{c&&(c.textContent=`Simpan`,c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing))}})}catch(e){N(e?.message||`Gagal menyimpan barang`),c&&(c.textContent=`Simpan`,c.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)),l=!1;return}finally{l=!1}u(),o?.error?.code!==`auth`&&n&&await n()})}var Fe=null;async function Ie(e,{state:t,onOpenDetail:n}){let r=t.itemType||`FINISHED_GOODS`,i=t.itemSearch||``,a=t.itemCategory||``,[o,s]=await Promise.all([h({type:r}),g(r)]);e.innerHTML=`
    <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
      <button type="button" role="tab" aria-selected="${String(r===`FINISHED_GOODS`)}" class="pwa-seg-btn ${r===`FINISHED_GOODS`?`is-active`:``}" data-type="FINISHED_GOODS">Produk Jadi</button>
      <button type="button" role="tab" aria-selected="${String(r===`RAW_MATERIAL`)}" class="pwa-seg-btn ${r===`RAW_MATERIAL`?`is-active`:``}" data-type="RAW_MATERIAL">Bahan Baku</button>
    </div>

    <div class="pwa-toolbar">
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">${Me}</span>
        <input type="search" id="item-search" aria-label="Cari kode atau nama barang" value="${W(i)}" placeholder="Cari kode atau nama barang...">
        <button type="button" class="pwa-search-clear" id="btn-clear-search" aria-label="Bersihkan pencarian" ${i?``:`hidden`}>
          ${je}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="item-category" aria-label="Filter Kategori">
          <option value="">Semua Kategori</option>
          ${s.map(e=>`<option value="${W(e)}" ${e===a?`selected`:``}>${W(e)}</option>`).join(``)}
        </select>
        <button type="button" class="btn btn-primary pwa-btn-nowrap" id="btn-add-item" data-requires-sync-unlocked>+ Tambah</button>
      </div>
      <div class="pwa-submeta" id="item-count-meta"></div>
    </div>

    <div class="pwa-list" id="item-list"></div>
  `;let c=e.querySelector(`#item-list`),l=e.querySelector(`#item-count-meta`),u=e.querySelector(`#item-search`),d=e.querySelector(`#btn-clear-search`),f=e.querySelector(`#item-category`),m=()=>{let e=(t.itemSearch||``).trim().toLowerCase(),r=t.itemCategory||``,i=!!(e||r),a=o.filter(t=>!(r&&(t.category||``)!==r||e&&!`${t.code||``} ${t.name||``}`.toLowerCase().includes(e)));l&&(l.textContent=i?`${a.length} dari ${o.length} item`:`Total: ${o.length} item`),d&&(d.hidden=!u.value),a.length===0?(c.innerHTML=i?`
          <div class="pwa-empty">
            <div>Tidak ada barang yang cocok dengan filter ini.</div>
            <button type="button" class="btn btn-secondary btn-sm" id="btn-reset-filter" style="margin-top: 10px;">Reset Filter</button>
          </div>
        `:`<div class="pwa-empty">Belum ada barang pada daftar ini.</div>`,c.querySelector(`#btn-reset-filter`)?.addEventListener(`click`,()=>{t.itemSearch=``,t.itemCategory=``,u.value=``,f.value=``,m(),u.focus()})):(c.innerHTML=a.map(e=>{let t=e.balance<0?`is-negative`:e.balance===0?`is-zero`:``,n=[e.code||`-`,e.category].filter(Boolean).join(` · `),r=e.unit?` <span class="pwa-unit">${W(e.unit)}</span>`:``;return`
          <button type="button" class="pwa-row pwa-item-card" data-uuid="${W(e.uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${W(e.name)}</div>
              <div class="pwa-row-sub pwa-truncate">${W(n)}</div>
            </div>
            <div class="pwa-item-bal ${t}">
              ${p(e.balance)}${r}
            </div>
          </button>
        `}).join(``),c.querySelectorAll(`.pwa-row`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))}))};m(),e.querySelectorAll(`.pwa-seg-btn`).forEach(r=>{r.addEventListener(`click`,()=>{t.itemType=r.dataset.type,t.itemCategory=``,Ie(e,{state:t,onOpenDetail:n})})}),u.addEventListener(`input`,()=>{t.itemSearch=u.value,d&&(d.hidden=!u.value),clearTimeout(Fe),Fe=setTimeout(m,120)}),d.addEventListener(`click`,()=>{t.itemSearch=``,u.value=``,d.hidden=!0,clearTimeout(Fe),m(),u.focus()}),f.addEventListener(`change`,()=>{t.itemCategory=f.value,m()}),e.querySelector(`#btn-add-item`).addEventListener(`click`,()=>{Pe({defaultType:r,onSaved:()=>Ie(e,{state:t,onOpenDetail:n})})}),await F()}function G(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function Le(){return new Date().toISOString().slice(0,10)}function Re(e){let t=String(e||``).match(/^(\d{4})-(\d{2})-(\d{2})$/);return t?`${t[3]}/${t[2]}/${t[1]}`:String(e||``)}var ze=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`,Be=`
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>
`;function Ve({item:e,mode:t=`IN`,existingTrans:n=null,onSaved:r=null}){let i=document.getElementById(`pwa-sheet-overlay`);i&&i.remove();let a=!!n,o=e.type===`RAW_MATERIAL`,s=a?Number(n.in_qty)>0:t===`IN`,c=a?s?n.in_qty:n.out_qty:``,l=a?n.unit_price:e.latest_price??0,u=o?`Expired (Exp)`:`Distribusi`,d=o?n?.exp||n?.distribution||``:n?.distribution||n?.exp||``,f=a&&o&&Number(n?.unit_price||0)>0,m=document.createElement(`div`);m.id=`pwa-sheet-overlay`,m.className=`pwa-sheet-overlay`,m.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="trans-sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="trans-sheet-title">${a?`Ubah Transaksi`:s?`Transaksi Masuk`:`Transaksi Keluar`}</h2>
            ${a?`<span class="pwa-pill ${s?`is-in`:`is-out`}">${s?`+ Masuk`:`- Keluar`}</span>`:``}
          </div>
          <div class="pwa-row-sub pwa-truncate pwa-tabular">${G(e.name)} · Sisa saat ini: ${p(e.balance)} ${G(e.unit||``)}</div>
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form transaksi">
          ${ze}
        </button>
      </header>
      <form id="trans-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="t-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="t-date" required value="${G(n?.date||Le())}" class="pwa-tabular">
        </div>
        <div class="pwa-field">
          <label for="t-desc">Keterangan <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="t-desc" required value="${G(n?.description)}" placeholder="Misal: Pembelian / Produksi / Opname">
        </div>
        <div class="pwa-field-row">
          <div class="pwa-field">
            <label for="t-dist">${u}</label>
            <input type="text" id="t-dist" value="${G(d)}" placeholder="Opsional">
          </div>
          <div class="pwa-field">
            <label for="t-batch">No. Batch</label>
            <input type="text" id="t-batch" value="${G(n?.batch_no)}" placeholder="Opsional">
          </div>
        </div>
        <div class="pwa-field">
          <label for="t-qty">Jumlah (${G(e.unit||`unit`)}) <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="number" id="t-qty" class="num-right pwa-qty-input ${s?`is-in`:`is-out`}" required min="0.01" step="any" value="${G(c)}" placeholder="0" inputmode="decimal">
        </div>
        <div class="pwa-field">
          <label for="t-notes">Catatan</label>
          <input type="text" id="t-notes" value="${G(n?.notes)}" placeholder="Opsional">
        </div>

        ${o?`
          <div class="pwa-accordion">
            <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(f)}">
              <span>Opsi Lanjutan (Harga Satuan)</span>
              ${Be}
            </button>
            <div class="pwa-accordion-body" id="adv-section" ${f?``:`hidden`}>
              <div class="pwa-field" style="margin-bottom: 0;">
                <label for="t-price">Harga Satuan (Rp)</label>
                <input type="number" id="t-price" class="num-right" min="0" step="1" value="${G(l)}" inputmode="numeric">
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
  `,document.body.appendChild(m);let h=m.querySelector(`[data-requires-sync-unlocked]`);h&&(h.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));let g=!1,_=()=>m.remove();m.querySelector(`#sheet-close`).addEventListener(`click`,_),m.addEventListener(`click`,e=>{e.target===m&&!g&&_()});let v=m.querySelector(`#btn-toggle-adv`),y=m.querySelector(`#adv-section`);v&&y&&v.addEventListener(`click`,()=>{let e=y.hidden;y.hidden=!e,v.setAttribute(`aria-expanded`,String(e))}),m.querySelector(`#trans-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),g||window.__pwaIsSyncing)return;if(window.__pwaSyncLocked){N(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let i=Number(m.querySelector(`#t-qty`).value)||0;if(i<=0)return;let a=m.querySelector(`#t-price`),c=o?a?Number(a.value)||0:Number(l)||0:0,u=m.querySelector(`#t-dist`).value,d={item_uuid:e.uuid,date:m.querySelector(`#t-date`).value,description:m.querySelector(`#t-desc`).value,distribution:o?``:u,exp:o?u:``,batch_no:m.querySelector(`#t-batch`).value,notes:m.querySelector(`#t-notes`).value,in_qty:s?i:0,out_qty:s?0:i,unit_price:c};g=!0,h&&(h.disabled=!0,h.textContent=`Menyimpan...`);let f=null;try{f=await I(()=>x(d,n?.uuid||null),{onSyncStart:()=>{h&&(h.disabled=!0,h.textContent=`Menyimpan & sinkron...`)},onSyncEnd:()=>{h&&(h.textContent=`Simpan`,h.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing))}})}catch(e){N(e?.message||`Gagal menyimpan transaksi`),h&&(h.textContent=`Simpan`,h.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing));return}finally{g=!1}_(),f?.error?.code!==`auth`&&r&&await r()})}var He=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>
`,Ue=`
  <svg class="pwa-chip-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M20 6 9 17l-5-5"></path>
  </svg>
`,K=50;async function q(e,{itemUuid:t,state:n,onBack:r,onOpenBulkGroup:i=null}){let a=await _(t);if(!a){r();return}n.detailLastItemUuid!==t&&(n.detailLastItemUuid=t,n.detailSelectMode=!1,n.detailSelectedUuids=new Set,n.detailVisibleLimit=K),(!Number.isFinite(n.detailVisibleLimit)||n.detailVisibleLimit<K)&&(n.detailVisibleLimit=K);let o=a.type===`RAW_MATERIAL`,s=n.detailFilterIn!==!1,c=n.detailFilterOut!==!1,l=s&&c,u=!!n.detailShowPrice&&o,d=!!n.detailSelectMode,f=n.detailSelectedUuids||new Set,h=(await b(t)).filter(e=>{let t=Number(e.in_qty)>0;return t&&s||!t&&c}).reverse(),g=h.length,v=Math.min(n.detailVisibleLimit,g),x=h.slice(0,v),S=Math.max(0,g-x.length),w=Math.min(K,S),T=c?s?``:` (Keluar saja)`:` (Masuk saja)`,E=g===0?``:S>0?`Menampilkan ${x.length} dari ${g} transaksi${T}`:`Menampilkan ${g} transaksi${T}`,ee=a.balance<0?`is-negative`:a.balance===0?`is-zero`:``,te=[o?`Bahan Baku`:`Produk Jadi`,a.code,a.category].filter(Boolean),ne=a.unit?` <span class="pwa-unit">${G(a.unit)}</span>`:``;e.innerHTML=`
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-back">
        ${He}
        <span>Kembali</span>
      </button>
      <div class="pwa-detail-actions-sm">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-edit-item" data-requires-sync-unlocked>Ubah</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-item" data-requires-sync-unlocked>Hapus</button>
      </div>
    </div>

    <section class="pwa-detail-header" aria-label="Ringkasan barang">
      <h1 class="pwa-detail-title">${G(a.name)}</h1>
      <div class="pwa-row-sub">${G(te.join(` · `))}</div>

      <div class="pwa-detail-balance-box">
        <span class="pwa-detail-bal-label">Sisa Stok</span>
        <strong class="pwa-detail-bal-val ${ee}">${p(a.balance)}${ne}</strong>
      </div>

      <div class="pwa-detail-cta-grid">
        <button type="button" class="btn btn-in pwa-detail-cta" id="btn-rec-in" data-requires-sync-unlocked>+ Masuk</button>
        <button type="button" class="btn btn-out pwa-detail-cta" id="btn-rec-out" data-requires-sync-unlocked>- Keluar</button>
      </div>
    </section>

    <section class="pwa-filter-bar" aria-label="Filter riwayat transaksi">
      <div class="pwa-filter-chips">
        <button type="button" class="pwa-filter-chip ${s?`is-active`:``}" id="chk-in" aria-pressed="${String(s)}">
          ${s?Ue:``}
          <span>Masuk</span>
        </button>
        <button type="button" class="pwa-filter-chip ${c?`is-active`:``}" id="chk-out" aria-pressed="${String(c)}">
          ${c?Ue:``}
          <span>Keluar</span>
        </button>
        ${o?`
          <button type="button" class="pwa-filter-chip ${u?`is-active`:``}" id="chk-price" aria-pressed="${String(u)}">
            ${u?Ue:``}
            <span>Harga</span>
          </button>
        `:``}
      </div>
      <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-toggle-select" data-requires-sync-unlocked>
        ${d?`Batal Pilih`:`Pilih`}
      </button>
    </section>

    ${E?`<div class="pwa-submeta pwa-tabular" style="margin-top: -4px; margin-bottom: 10px;">${G(E)}</div>`:``}

    ${d?`
      <div class="pwa-select-bar">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-select-all">Pilih Semua (${x.length})</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-selected" ${f.size===0?`disabled`:``}>
          Hapus Terpilih (${f.size})
        </button>
      </div>
    `:``}

    <section class="pwa-list" aria-label="Riwayat transaksi">
      ${x.length===0?`<div class="pwa-empty">Belum ada transaksi untuk barang ini.</div>`:x.map(e=>{let t=Number(e.in_qty)>0,n=t?e.in_qty:e.out_qty,r=[];e.batch_no&&r.push(`Batch: ${e.batch_no}`),o&&e.exp?r.push(`Exp: ${e.exp}`):!o&&e.distribution?r.push(`Distribusi: ${e.distribution}`):o&&e.distribution?r.push(`Exp: ${e.distribution}`):!o&&e.exp&&r.push(`Distribusi: ${e.exp}`);let i=r.join(` · `),a=e.running_balance<0?`is-negative`:e.running_balance===0?`is-zero`:``,s=f.has(e.uuid)?`checked`:``;return`
                  <article class="pwa-trans-card">
                    <div class="pwa-trans-top">
                      <div class="pwa-trans-left">
                        ${d?`<input type="checkbox" class="chk-trans" data-uuid="${G(e.uuid)}" aria-label="Pilih transaksi" ${s}>`:``}
                        <span class="pwa-badge ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`} ${p(n)}</span>
                        ${e.bulk_group_uuid?`<button type="button" class="pwa-badge pwa-badge-bulk btn-open-bulk-group" data-group-uuid="${G(e.bulk_group_uuid)}">Massal</button>`:``}
                        <span class="pwa-row-sub pwa-tabular">${G(Re(e.date))}</span>
                      </div>
                      ${l?`<span class="pwa-row-value ${a}">Sisa: ${p(e.running_balance)}</span>`:``}
                    </div>
                    <div class="pwa-trans-body">
                      <div class="pwa-trans-info">
                        <div class="pwa-trans-desc">${G(e.description)}</div>
                        ${i?`<div class="pwa-row-sub">${G(i)}</div>`:``}
                        ${e.created_by_username?`<div class="pwa-row-sub">Oleh: ${G(e.created_by_username)}</div>`:``}
                        ${e.notes?`<div class="pwa-trans-notes">${G(e.notes)}</div>`:``}
                        ${u?`<div class="pwa-row-sub pwa-tabular">Harga: ${m(e.unit_price)} · Total: ${m(e.total_price)}</div>`:``}
                      </div>
                      ${d?``:`<button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap btn-edit-trans" data-uuid="${G(e.uuid)}" data-requires-sync-unlocked>Ubah</button>`}
                    </div>
                  </article>
                `}).join(``)}
    </section>

    ${S>0?`
      <div style="margin-top: 10px;">
        <button type="button" class="btn btn-secondary pwa-btn-block pwa-tabular" id="btn-load-more-trans">
          Muat ${w} lagi (sisa ${S})
        </button>
      </div>
    `:g>K?`<div class="pwa-submeta pwa-tabular" style="text-align: center; margin-top: 10px;">Semua ${g} transaksi ditampilkan</div>`:``}
  `,e.querySelector(`#btn-back`).addEventListener(`click`,r),e.querySelector(`#btn-edit-item`).addEventListener(`click`,()=>{Pe({existingItem:a,onSaved:()=>q(e,{itemUuid:t,state:n,onBack:r})})});let D=e.querySelector(`#btn-del-item`);D.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing||window.__pwaSyncLocked||!confirm(`Hapus barang "${a.name}"?`))return;D.disabled=!0,D.textContent=`Menyimpan...`;let e=null;try{e=await I(()=>y(a.uuid),{onSyncStart:()=>{D.disabled=!0,D.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{D.textContent=`Hapus`,D.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){N(e?.message||`Gagal menghapus barang`),D.textContent=`Hapus`,D.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}e?.error?.code!==`auth`&&r()}),e.querySelector(`#btn-rec-in`).addEventListener(`click`,()=>{Ve({item:a,mode:`IN`,onSaved:()=>q(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#btn-rec-out`).addEventListener(`click`,()=>{Ve({item:a,mode:`OUT`,onSaved:()=>q(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#chk-in`).addEventListener(`click`,()=>{let i=!s;(i||c)&&(n.detailFilterIn=i,n.detailVisibleLimit=K,q(e,{itemUuid:t,state:n,onBack:r}))}),e.querySelector(`#chk-out`).addEventListener(`click`,()=>{let i=!c;(s||i)&&(n.detailFilterOut=i,n.detailVisibleLimit=K,q(e,{itemUuid:t,state:n,onBack:r}))});let O=e.querySelector(`#chk-price`);O&&O.addEventListener(`click`,()=>{n.detailShowPrice=!u,q(e,{itemUuid:t,state:n,onBack:r})}),e.querySelector(`#btn-toggle-select`).addEventListener(`click`,()=>{n.detailSelectMode=!d,n.detailSelectedUuids=new Set,q(e,{itemUuid:t,state:n,onBack:r})});let k=e.querySelector(`#btn-load-more-trans`);if(k&&k.addEventListener(`click`,()=>{n.detailVisibleLimit=(n.detailVisibleLimit||K)+K,q(e,{itemUuid:t,state:n,onBack:r})}),e.querySelectorAll(`.btn-open-bulk-group`).forEach(a=>{a.addEventListener(`click`,()=>{i?i(a.dataset.groupUuid):_e({bulkGroupUuid:a.dataset.groupUuid,onChanged:()=>q(e,{itemUuid:t,state:n,onBack:r,onOpenBulkGroup:i})})})}),d){let i=e.querySelector(`#btn-del-selected`),a=()=>{let e=f.size;i&&(i.textContent=`Hapus Terpilih (${e})`,i.disabled=e===0||!!(window.__pwaSyncLocked||window.__pwaIsSyncing))};e.querySelectorAll(`.chk-trans`).forEach(e=>{e.addEventListener(`change`,()=>{e.checked?f.add(e.dataset.uuid):f.delete(e.dataset.uuid),n.detailSelectedUuids=f,a()})}),e.querySelector(`#btn-select-all`).addEventListener(`click`,()=>{let t=new Set(x.map(e=>e.uuid));n.detailSelectedUuids=t,f.clear(),t.forEach(e=>f.add(e)),e.querySelectorAll(`.chk-trans`).forEach(e=>{e.checked=f.has(e.dataset.uuid)}),a()}),i.addEventListener(`click`,async()=>{if(f.size===0||window.__pwaIsSyncing||window.__pwaSyncLocked)return;let a=f.size;if(!confirm(`Hapus ${a} transaksi terpilih?`))return;i.disabled=!0,i.textContent=`Menyimpan...`;let o=Array.from(f),s=null;try{s=await I(()=>C(o),{onSyncStart:()=>{i.disabled=!0,i.textContent=`Menyimpan & sinkron...`},onSyncEnd:()=>{i.textContent=`Hapus Terpilih (${a})`,i.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing)}})}catch(e){N(e?.message||`Gagal menghapus transaksi`),i.textContent=`Hapus Terpilih (${a})`,i.disabled=!!(window.__pwaSyncLocked||window.__pwaIsSyncing);return}n.detailSelectMode=!1,n.detailSelectedUuids=new Set,s?.error?.code!==`auth`&&q(e,{itemUuid:t,state:n,onBack:r})})}else{let i=new Map(x.map(e=>[e.uuid,e]));e.querySelectorAll(`.btn-edit-trans`).forEach(o=>{o.addEventListener(`click`,()=>{Ve({item:a,existingTrans:i.get(o.dataset.uuid),onSaved:()=>q(e,{itemUuid:t,state:n,onBack:r})})})})}await F()}function J(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function We(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}function Ge(){return document.querySelector(`meta[name="app-version"]`)?.getAttribute(`content`)||`5.0.0`}function Y(e){return e?String(e).slice(0,16).replace(`T`,` `):`Belum pernah`}var Ke=`
  <svg class="pwa-install-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect width="14" height="20" x="5" y="2" rx="2" ry="2"></rect>
    <path d="M12 18h.01"></path>
  </svg>
`,qe=`
  <svg class="pwa-btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path>
    <path d="M16 16h5v5"></path>
  </svg>
`;async function Je(e,{onSynced:t=null}={}){let[n,r,i,a,s]=await Promise.all([o(),c(`last_sync_at`),c(`warehouse_info`),c(`session_info`),oe()]),l=navigator.onLine,d=window.matchMedia(`(display-mode: standalone)`).matches||window.navigator.standalone===!0,f=localStorage.getItem(`pwa_install_dismissed`)===`1`,p=/iPad|iPhone|iPod/.test(navigator.userAgent)&&!window.MSStream,m=!!window.__pwaInstallPrompt;e.innerHTML=`
    <div class="pwa-more-stack">
      ${!d&&!f&&(m||p)?`
        <section class="pwa-card pwa-install-card" id="install-pwa-card" aria-label="Pintasan aplikasi">
          <div class="pwa-install-head">
            ${Ke}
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
            <dd class="pwa-tabular">${J(Y(r))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-primary pwa-btn-block" id="btn-manual-sync" ${!l||window.__pwaIsSyncing?`disabled`:``}>
          ${qe}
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
                      <span class="pwa-pill ${t}">${J(n)}</span>
                      <span class="pwa-row-sub pwa-tabular">${J(r)} · ${J(Y(e.at))}</span>
                    </div>
                    <div class="pwa-row-sub pwa-tabular" style="margin-top: 4px;">${J(i)}</div>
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
            <dd class="pwa-kv-strong">${J(i?.name||i?.code||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Pengguna</dt>
            <dd class="pwa-kv-strong">${J(a?.username||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sesi berlaku s/d</dt>
            <dd class="pwa-tabular">${J(Y(a?.expires_at))}</dd>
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

      <div class="pwa-version-foot">Kartu Stok &middot; v${J(Ge())}</div>
    </div>
  `;let h=e.querySelector(`#btn-install-pwa`);h&&window.__pwaInstallPrompt&&h.addEventListener(`click`,async()=>{window.__pwaInstallPrompt.prompt(),(await window.__pwaInstallPrompt.userChoice)?.outcome===`accepted`&&(window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`)),await Je(e,{onSynced:t})});let g=e.querySelector(`#btn-dismiss-install`);g&&g.addEventListener(`click`,()=>{localStorage.setItem(`pwa_install_dismissed`,`1`),e.querySelector(`#install-pwa-card`)?.remove()});let _=e.querySelector(`#btn-manual-sync`);_.addEventListener(`click`,async()=>{if(window.__pwaIsSyncing)return;_.disabled=!0;let n=_.querySelector(`span`);n&&(n.textContent=`Menyinkronkan...`);let r=await fe({mode:`manual`});r?.error?.code!==`auth`&&(await Je(e,{onSynced:t}),r?.ok&&t&&await t())}),e.querySelector(`#btn-logout-web`).addEventListener(`click`,async()=>{let e=await o(),t=e>0?`Ada ${e} perubahan lokal belum terkirim yang akan terhapus jika Anda keluar. Tetap putuskan sesi perangkat ini?`:`Putuskan sesi web perangkat ini? Anda perlu scan ulang QR dari Desktop untuk masuk kembali.`;if(confirm(t)){try{await fetch(`/web-api/logout`,{method:`POST`,credentials:`same-origin`,headers:{Accept:`application/json`,"X-CSRF-TOKEN":We()}})}catch{}await u(),await P()}});let v=e.querySelector(`#server-logs-output`);e.querySelector(`#btn-open-logs`).addEventListener(`click`,async()=>{v.innerHTML=`<div class="pwa-row-sub">Memuat riwayat...</div>`;try{let e=await fetch(`/web-api/warehouse/logs?limit=30`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(e.status===401)return P();let t=(await e.json()).logs||[];if(t.length===0){v.innerHTML=`<div class="pwa-row-sub">Belum ada riwayat aktivitas.</div>`;return}v.innerHTML=`
        <ul class="pwa-logs-list">
          ${t.map(e=>`
              <li>
                <div class="pwa-log-summary">${J(e.summary)}</div>
                <div class="pwa-row-sub pwa-tabular">${J(Y(e.created_at))} · ${J(e.username||`-`)}</div>
              </li>`).join(``)}
        </ul>
      `}catch{v.innerHTML=`<div class="pwa-row-sub">Gagal memuat riwayat.</div>`}})}function X(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function Ye(){return new Date().toISOString().slice(0,7)}var Xe=`
  <svg class="pwa-chevron-right" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m9 18 6-6-6-6"></path>
  </svg>
`;async function Z(e,{state:t,onOpenDetail:n}){let r=t.summaryMonth||Ye(),i=t.summaryLowFilter||`ALL`,a=await te(r),o=a.lowStockItems,s=o.filter(e=>e.type===`FINISHED_GOODS`).length,c=o.filter(e=>e.type===`RAW_MATERIAL`).length,l=i===`ALL`?o:o.filter(e=>e.type===i);e.innerHTML=`
    <section class="pwa-card pwa-period-card" aria-label="Pilih periode">
      <label for="r-month" class="pwa-period-label">Periode Bulan</label>
      <input type="month" id="r-month" value="${X(r)}" class="pwa-period-input pwa-tabular">
    </section>

    <section class="pwa-metrics-grid" aria-label="Metrik ringkasan stok">
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Produk Jadi</span>
        <strong class="pwa-metric-value">${p(a.totalFinished)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Bahan Baku</span>
        <strong class="pwa-metric-value">${p(a.totalRaw)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Mutasi Bulan Ini</span>
        <strong class="pwa-metric-value">${p(a.monthTransCount)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Stok &le; 0</span>
        <strong class="pwa-metric-value ${o.length>0?`is-negative`:``}">
          ${p(o.length)}
        </strong>
      </article>
    </section>

    <section class="pwa-card pwa-expense-card" aria-label="Pengeluaran bahan baku">
      <div class="pwa-expense-label">Pengeluaran Bahan Baku (${X(r)})</div>
      <div class="pwa-expense-value">${m(a.monthRawExpense)}</div>
      <div class="pwa-row-sub">Hanya dihitung dari transaksi masuk Bahan Baku.</div>
    </section>

    <div class="pwa-section-head">
      <h2 class="pwa-section-title" style="margin: 0;">Barang Stok Kosong / Minus</h2>
      <span class="pwa-count-pill ${o.length>0?`is-danger`:`is-ok`}">${p(o.length)}</span>
    </div>

    <div class="pwa-filter-chips pwa-summary-chips" role="tablist" aria-label="Filter tipe stok kosong">
      <button type="button" class="pwa-filter-chip ${i===`ALL`?`is-active`:``}" data-low-filter="ALL" aria-pressed="${String(i===`ALL`)}">
        Semua (${p(o.length)})
      </button>
      <button type="button" class="pwa-filter-chip ${i===`FINISHED_GOODS`?`is-active`:``}" data-low-filter="FINISHED_GOODS" aria-pressed="${String(i===`FINISHED_GOODS`)}">
        Produk Jadi (${p(s)})
      </button>
      <button type="button" class="pwa-filter-chip ${i===`RAW_MATERIAL`?`is-active`:``}" data-low-filter="RAW_MATERIAL" aria-pressed="${String(i===`RAW_MATERIAL`)}">
        Bahan Baku (${p(c)})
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
                        <span class="pwa-item-bal ${t}">${p(e.balance)}${n}</span>
                        ${Xe}
                      </div>
                    </button>
                  `}).join(``)}
    </section>
  `,e.querySelector(`#r-month`).addEventListener(`change`,r=>{t.summaryMonth=r.target.value||Ye(),Z(e,{state:t,onOpenDetail:n})}),e.querySelectorAll(`[data-low-filter]`).forEach(r=>{r.addEventListener(`click`,()=>{t.summaryLowFilter=r.dataset.lowFilter,Z(e,{state:t,onOpenDetail:n})})}),e.querySelectorAll(`.pwa-row[data-uuid]`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))})}var Q={activeTab:`items`,activeItemUuid:null,showBulkHistory:!1,activeBulkGroupUuid:null,bulkGroupFrom:`history`,editBulkGroupUuid:null,editBulkRemovedUuids:[],itemType:`FINISHED_GOODS`,itemSearch:``,itemCategory:``};async function Ze(){let e=document.getElementById(`topbar-warehouse`),t=await c(`warehouse_info`);if(t&&e&&(e.textContent=t.name||t.code||`Kartu Stok`),navigator.onLine)try{let t=await fetch(`/web-api/session`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(t.status===401){await P();return}if(t.ok){let n=await t.json();n.warehouse&&(await l(`warehouse_info`,n.warehouse),e&&(e.textContent=n.warehouse.name||n.warehouse.code||`Kartu Stok`)),await l(`session_info`,{username:n.user?.username||`-`,expires_at:n.expires_at||null})}}catch{}}async function Qe(e){let t=await T(e);if(!t.length)return;let n=t[0],r=n.item_type===`RAW_MATERIAL`,i=Number(n.in_qty)>0;Q.editBulkGroupUuid=e,Q.editBulkRemovedUuids=[],Q.bulkMode=i?`IN`:`OUT`,Q.bulkItemType=n.item_type||`FINISHED_GOODS`,Q.bulkDate=n.date||new Date().toISOString().slice(0,10),Q.bulkDesc=n.description||``,Q.bulkDist=r?``:n.distribution||``,Q.bulkShowAdv=t.some(e=>e.notes&&String(e.notes).trim()||r&&Number(e.unit_price||0)>0),Q.bulkRows=t.map(e=>({uuid:e.uuid,item_uuid:e.item_uuid,batch_no:e.batch_no||``,exp:r&&e.exp||``,qty:String(i?e.in_qty:e.out_qty),notes:e.notes||``,unit_price:r?String(e.unit_price??0):``,priceTouched:r&&Number(e.unit_price||0)>0})),Q.activeBulkGroupUuid=null,Q.showBulkHistory=!1,await $()}async function $(){let e=document.getElementById(`view-container`);if(!e)return;if(Q.editBulkGroupUuid){await V(e,{state:Q,onEditCancel:async()=>{Q.activeBulkGroupUuid=Q.activeBulkGroupUuid||null,Q.showBulkHistory=!0,await $()},onEditDone:async e=>{Q.activeBulkGroupUuid=e,Q.showBulkHistory=!1,await $()}});return}if(Q.activeBulkGroupUuid){await Ae(e,{bulkGroupUuid:Q.activeBulkGroupUuid,state:Q,onBack:async()=>{Q.activeBulkGroupUuid=null,Q.showBulkHistory=!(Q.bulkGroupFrom===`item`&&Q.activeItemUuid),await $()},onEdit:async e=>{await Qe(e)},onDeleted:async()=>{Q.activeBulkGroupUuid=null,Q.showBulkHistory=!(Q.bulkGroupFrom===`item`&&Q.activeItemUuid),await $()}});return}if(Q.showBulkHistory){await ke(e,{state:Q,onBack:async()=>{Q.showBulkHistory=!1,await $()},onOpenGroup:async e=>{Q.bulkGroupFrom=`history`,Q.activeBulkGroupUuid=e,await $()}});return}if(Q.activeItemUuid){await q(e,{itemUuid:Q.activeItemUuid,state:Q,onBack:async()=>{Q.activeItemUuid=null,await $()},onOpenBulkGroup:async e=>{Q.bulkGroupFrom=`item`,Q.activeBulkGroupUuid=e,await $()}});return}let t=async e=>{Q.activeItemUuid=e,await $()};switch(Q.activeTab){case`items`:await Ie(e,{state:Q,onOpenDetail:t});break;case`bulk`:await V(e,{state:Q,onOpenHistory:async()=>{Q.showBulkHistory=!0,await $()}});break;case`summary`:await Z(e,{state:Q,onOpenDetail:t});break;case`more`:await Je(e,{onSynced:$})}}document.addEventListener(`DOMContentLoaded`,async()=>{window.addEventListener(`beforeinstallprompt`,e=>{e.preventDefault(),window.__pwaInstallPrompt=e,Q.activeTab===`more`&&!Q.activeItemUuid&&$()}),window.addEventListener(`appinstalled`,()=>{window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`),Q.activeTab===`more`&&!Q.activeItemUuid&&$()}),await t(),await Ze(),await F(),await $(),window.addEventListener(`online`,()=>F()),window.addEventListener(`offline`,()=>F());let e=document.getElementById(`btn-banner-sync`);e&&e.addEventListener(`click`,async()=>{await pe({mode:`manual`})&&await $()});let n=document.getElementById(`btn-topbar-sync`);n&&n.addEventListener(`click`,async()=>{await pe({mode:`manual`})&&await $()});let r=document.querySelectorAll(`.pwa-nav-item`);r.forEach(e=>{e.addEventListener(`click`,async()=>{r.forEach(e=>e.classList.remove(`is-active`)),e.classList.add(`is-active`),Q.activeTab=e.dataset.tab,Q.activeItemUuid=null,Q.showBulkHistory=!1,Q.activeBulkGroupUuid=null,Q.editBulkGroupUuid=null,Q.editBulkRemovedUuids=[],await $()})})});
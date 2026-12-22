var e=null;function t(){return e||(e=new Promise((e,t)=>{let n=indexedDB.open(`stockcard_pwa_db`,1);n.onupgradeneeded=e=>{let t=e.target.result;if(!t.objectStoreNames.contains(`items`)){let e=t.createObjectStore(`items`,{keyPath:`uuid`});e.createIndex(`type`,`type`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1})}if(!t.objectStoreNames.contains(`transactions`)){let e=t.createObjectStore(`transactions`,{keyPath:`uuid`});e.createIndex(`item_uuid`,`item_uuid`,{unique:!1}),e.createIndex(`is_dirty`,`is_dirty`,{unique:!1})}t.objectStoreNames.contains(`meta`)||t.createObjectStore(`meta`,{keyPath:`key`})},n.onsuccess=()=>e(n.result),n.onerror=()=>t(n.error)}),e)}async function n(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(e,`readonly`).objectStore(e).getAll();i.onsuccess=()=>t(i.result||[]),i.onerror=()=>r(i.error)})}async function r(e,n){if(!n||n.length===0)return;let r=await t();return new Promise((t,i)=>{let a=r.transaction(e,`readwrite`),o=a.objectStore(e);for(let e of n)o.put(e);a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function i(e){return(await n(e)).filter(e=>e.is_dirty===1||e.is_dirty===!0)}async function a(){let[e,t]=await Promise.all([i(`items`),i(`transactions`)]);return e.length+t.length}async function o(e,n){if(!n||n.length===0)return;let r=await t();return new Promise((t,i)=>{let a=r.transaction(e,`readwrite`),o=a.objectStore(e);for(let e of n){let t=o.get(e);t.onsuccess=()=>{let e=t.result;e&&(e.is_dirty=0,o.put(e))}}a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function s(e){let n=await t();return new Promise((t,r)=>{let i=n.transaction(`meta`,`readonly`).objectStore(`meta`).get(e);i.onsuccess=()=>t(i.result?i.result.value:null),i.onerror=()=>r(i.error)})}async function c(e,n){let r=await t();return new Promise((t,i)=>{let a=r.transaction(`meta`,`readwrite`);a.objectStore(`meta`).put({key:e,value:n}),a.oncomplete=()=>t(),a.onerror=()=>i(a.error)})}async function l(){let e=await t();return new Promise((t,n)=>{let r=e.transaction([`items`,`transactions`,`meta`],`readwrite`);r.objectStore(`items`).clear(),r.objectStore(`transactions`).clear(),r.objectStore(`meta`).clear(),r.oncomplete=()=>t(),r.onerror=()=>n(r.error)})}function u(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}function d(e){let t=document.getElementById(`pwa-toast`);t&&(t.textContent=e,t.hidden=!1,clearTimeout(window.__pwaToastTimer),window.__pwaToastTimer=setTimeout(()=>{t.hidden=!0},2e3))}async function f(){await l();let e=document.getElementById(`view-container`),t=document.querySelector(`.pwa-bottom-nav`),n=document.getElementById(`sync-banner`),r=document.querySelector(`.pwa-topbar-actions`),i=document.getElementById(`topbar-warehouse`),a=document.getElementById(`pwa-main`);n&&(n.hidden=!0),t&&(t.style.display=`none`),r&&(r.style.display=`none`),i&&(i.textContent=`Kartu Stok`),a&&a.classList.add(`is-unauth`),e&&(e.innerHTML=`
      <div class="pwa-unauth-wrap">
        <section class="pwa-card pwa-unauth-card" aria-labelledby="session-expired-title">
          <div class="pwa-unauth-icon">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m2 2 20 20"></path>
    <path d="M5 5a1 1 0 0 0-1 1v7c0 5 3.5 7.5 7.67 8.94a1 1 0 0 0 .67.01c2.35-.82 4.48-1.97 5.9-3.71"></path>
    <path d="M9.309 3.652A12.252 12.252 0 0 0 11.24 2.28a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1v7a9.784 9.784 0 0 1-.08 1.264"></path>
  </svg>
</div>
          <h1 class="pwa-unauth-title" id="session-expired-title">Sesi Tidak Aktif</h1>
          <p class="pwa-unauth-text">
            Sesi perangkat ini telah berakhir atau diputus dari server. Silakan pindai ulang QR Code dari Pengaturan Server di aplikasi Desktop.
          </p>
          <div class="pwa-unauth-note">
            Untuk keamanan, akses hanya dapat dibuka melalui QR Code baru dari Desktop.
          </div>
        </section>
      </div>
    `)}async function p(){let e=navigator.onLine,t=await a(),n=document.getElementById(`status-chip`),r=document.getElementById(`status-text`),i=document.getElementById(`sync-banner`),o=document.getElementById(`sync-banner-text`),s=document.getElementById(`btn-topbar-sync`),c=!!window.__pwaIsSyncing;s&&(s.classList.toggle(`has-dirty`,t>0),s.classList.toggle(`is-syncing`,c),s.disabled=!e||c,s.title=e?c?`Sedang menyinkronkan...`:t>0?`Sinkronkan (${t} perubahan belum dikirim)`:`Sinkronkan data`:`Offline — tidak dapat sinkron`),n&&r&&(e?t>0?(n.classList.add(`is-warn`),r.textContent=`Belum sync: ${t}`):(n.classList.remove(`is-warn`),r.textContent=`Online`):(n.classList.add(`is-warn`),r.textContent=t>0?`Offline • Belum sync: ${t}`:`Offline`));let l=e&&t>0;return window.__pwaSyncLocked=l,i&&o&&(i.hidden=!l,l&&(o.textContent=`Koneksi internet tersedia dan ada ${t} perubahan lokal belum dikirim. Tekan Sync Sekarang untuk melanjutkan.`)),document.querySelectorAll(`[data-requires-sync-unlocked]`).forEach(e=>{e.disabled=l}),{isOnline:e,dirtyCount:t,mustSync:l}}async function m(){if(window.__pwaIsSyncing)return!1;if(!navigator.onLine)return d(`Sedang offline. Hubungkan internet untuk sync.`),!1;window.__pwaIsSyncing=!0;let e=document.getElementById(`btn-banner-sync`),t=document.getElementById(`btn-topbar-sync`);e&&(e.disabled=!0),t&&(t.disabled=!0,t.classList.add(`is-syncing`));try{let e=await i(`items`),t=await i(`transactions`);for(let n=0;n<Math.max(e.length,t.length);n+=100){let r=e.slice(n,n+100).map(({is_dirty:e,...t})=>t),i=t.slice(n,n+100).map(({is_dirty:e,...t})=>t);if(r.length===0&&i.length===0)break;let a=await fetch(`/web-api/sync/push`,{method:`POST`,credentials:`same-origin`,headers:{"Content-Type":`application/json`,Accept:`application/json`,"X-CSRF-TOKEN":u()},body:JSON.stringify({items:r,transactions:i})});if(a.status===401)return await f(),!1;if(!a.ok)throw Error(`Push gagal (${a.status})`);let s=await a.json(),c=Array.isArray(s.synced_item_uuids)?s.synced_item_uuids:[],l=Array.isArray(s.synced_transaction_uuids)?s.synced_transaction_uuids:[];await o(`items`,c),await o(`transactions`,l)}let n=await s(`last_sync_at`),a=1,l=1,m=null,h=!0;for(;h;){let e=new URLSearchParams({items_page:String(a),transactions_page:String(l),per_page:`100`});n&&e.set(`since`,n);let t=await fetch(`/web-api/sync/pull?${e.toString()}`,{method:`GET`,credentials:`same-origin`,headers:{Accept:`application/json`}});if(t.status===401)return await f(),!1;if(!t.ok)throw Error(`Pull gagal (${t.status})`);let i=await t.json();!m&&i.server_time&&(m=i.server_time);let o=(i.items||[]).map(e=>({...e,is_dirty:0})),s=(i.transactions||[]).map(e=>({...e,is_dirty:0}));await r(`items`,o),await r(`transactions`,s),h=!!i.has_more,h&&(a+=1,l+=1)}return m&&await c(`last_sync_at`,m),await p(),d(`Sinkronisasi selesai`),!0}catch(e){return d(e.message||`Gagal melakukan sinkronisasi`),!1}finally{window.__pwaIsSyncing=!1,e&&(e.disabled=!1),t&&(t.classList.remove(`is-syncing`),t.disabled=!navigator.onLine),await p()}}function h(){return typeof crypto<`u`&&typeof crypto.randomUUID==`function`?crypto.randomUUID():`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`.replace(/[xy]/g,e=>{let t=Math.random()*16|0;return(e===`x`?t:t&3|8).toString(16)})}function g(){return new Date().toISOString()}function _(e){let t=Number(e)||0;return new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:2}).format(t)}function v(e){let t=Number(e)||0;return`Rp `+new Intl.NumberFormat(`id-ID`,{maximumFractionDigits:0}).format(t)}async function y({type:e=null,search:t=``,category:r=``}={}){let[i,a]=await Promise.all([n(`items`),n(`transactions`)]),o=new Map;for(let e of a){if(e.deleted_at)continue;let t=o.get(e.item_uuid)||0;o.set(e.item_uuid,t+(Number(e.in_qty)||0)-(Number(e.out_qty)||0))}let s=t.trim().toLowerCase(),c=r.trim().toLowerCase();return i.filter(t=>{if(t.deleted_at||e&&t.type!==e||c&&(t.category||``).toLowerCase()!==c)return!1;if(s){let e=(t.name||``).toLowerCase().includes(s),n=(t.code||``).toLowerCase().includes(s);if(!e&&!n)return!1}return!0}).map(e=>({...e,balance:o.get(e.uuid)||0})).sort((e,t)=>(e.name||``).localeCompare(t.name||``,`id`))}async function b(e=null){let t=await n(`items`),r=new Set;for(let n of t)n.deleted_at||e&&n.type!==e||n.category&&n.category.trim()!==``&&r.add(n.category.trim());return Array.from(r).sort((e,t)=>e.localeCompare(t,`id`))}async function x(e){let t=(await n(`items`)).find(t=>t.uuid===e&&!t.deleted_at);if(!t)return null;let r=await n(`transactions`),i=0;for(let t of r)!t.deleted_at&&t.item_uuid===e&&(i+=(Number(t.in_qty)||0)-(Number(t.out_qty)||0));return{...t,balance:i}}async function S(e,t=null){let i=await n(`items`),a=g(),o=t?i.find(e=>e.uuid===t):null,s={uuid:o?o.uuid:h(),type:e.type||o?.type||`FINISHED_GOODS`,code:(e.code||``).trim()||null,name:(e.name||``).trim(),unit:(e.unit||``).trim()||null,category:(e.category||``).trim()||null,notes:(e.notes||``).trim()||null,latest_price:Number(e.latest_price??o?.latest_price??0)||0,updated_at:a,deleted_at:null,is_dirty:1};return await r(`items`,[s]),s}async function C(e){let[t,i]=await Promise.all([n(`items`),n(`transactions`)]),a=t.find(t=>t.uuid===e);if(!a)return;let o=g(),s=[{...a,deleted_at:o,updated_at:o,is_dirty:1}],c=i.filter(t=>t.item_uuid===e&&!t.deleted_at).map(e=>({...e,deleted_at:o,updated_at:o,is_dirty:1}));await r(`items`,s),await r(`transactions`,c)}async function w(e){let t=(await n(`transactions`)).filter(t=>!t.deleted_at&&t.item_uuid===e).sort((e,t)=>{let n=(e.date||``).localeCompare(t.date||``);return n===0?(e.updated_at||``).localeCompare(t.updated_at||``):n}),r=0;return t.map(e=>(r+=(Number(e.in_qty)||0)-(Number(e.out_qty)||0),{...e,running_balance:r}))}async function T(e,t=null){let[i,a]=await Promise.all([n(`items`),n(`transactions`)]),o=i.find(t=>t.uuid===e.item_uuid);if(!o)throw Error(`Barang tidak ditemukan.`);let s=g(),c=t?a.find(e=>e.uuid===t):null,l=Number(e.in_qty)||0,u=Number(e.out_qty)||0,d=l>0?l:u,f=Number(e.unit_price??o.latest_price??0)||0,p=d*f,m={uuid:c?c.uuid:h(),item_uuid:o.uuid,date:e.date,description:(e.description||``).trim(),distribution:(e.distribution||``).trim()||null,exp:(e.exp||``).trim()||null,batch_no:(e.batch_no||``).trim()||null,notes:(e.notes||``).trim()||null,in_qty:l,out_qty:u,unit_price:f,total_price:p,updated_at:s,deleted_at:null,is_dirty:1};return await r(`transactions`,[m]),!c&&l>0&&o.type===`RAW_MATERIAL`&&f>0&&f!==Number(o.latest_price||0)&&await r(`items`,[{...o,latest_price:f,updated_at:s,is_dirty:1}]),m}async function E(e){let t=await n(`items`),i=new Map(t.map(e=>[e.uuid,e])),a=g(),o=[],s=new Map;for(let t of e){let e=i.get(t.item_uuid);if(!e)continue;let n=Number(t.in_qty)||0,r=Number(t.out_qty)||0,c=n>0?n:r;if(c<=0)continue;let l=Number(t.unit_price??e.latest_price??0)||0;o.push({uuid:h(),item_uuid:e.uuid,date:t.date,description:(t.description||``).trim(),distribution:(t.distribution||``).trim()||null,exp:(t.exp||``).trim()||null,batch_no:(t.batch_no||``).trim()||null,notes:(t.notes||``).trim()||null,in_qty:n,out_qty:r,unit_price:l,total_price:c*l,updated_at:a,deleted_at:null,is_dirty:1}),n>0&&e.type===`RAW_MATERIAL`&&l>0&&l!==Number(e.latest_price||0)&&s.set(e.uuid,{...e,latest_price:l,updated_at:a,is_dirty:1})}return o.length>0&&await r(`transactions`,o),s.size>0&&await r(`items`,Array.from(s.values())),o.length}async function D(e){if(!e||e.length===0)return;let t=await n(`transactions`),i=new Set(e),a=g();await r(`transactions`,t.filter(e=>i.has(e.uuid)&&!e.deleted_at).map(e=>({...e,deleted_at:a,updated_at:a,is_dirty:1})))}async function O(e){let[t,r]=await Promise.all([n(`items`),n(`transactions`)]),i=t.filter(e=>!e.deleted_at),a=new Map(i.map(e=>[e.uuid,e])),o=new Map,s=0,c=0;for(let t of r){if(t.deleted_at)continue;let n=o.get(t.item_uuid)||0;if(o.set(t.item_uuid,n+(Number(t.in_qty)||0)-(Number(t.out_qty)||0)),(t.date||``).startsWith(e)){s++;let e=a.get(t.item_uuid);e&&e.type===`RAW_MATERIAL`&&(Number(t.out_qty)||0)>0&&(c+=Number(t.total_price)||0)}}let l=i.map(e=>({...e,balance:o.get(e.uuid)||0})).filter(e=>e.balance<=0).sort((e,t)=>e.balance-t.balance);return{totalFinished:i.filter(e=>e.type===`FINISHED_GOODS`).length,totalRaw:i.filter(e=>e.type===`RAW_MATERIAL`).length,lowStockItems:l,monthTransCount:s,monthRawExpense:c}}function k(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function A(){return new Date().toISOString().slice(0,10)}function j(){return{item_uuid:``,batch_no:``,distribution:``,qty:``,unit_price:``,showAdv:!1}}async function M(e,{state:t}){let n=t.bulkMode||`IN`,r=t.bulkDate||A(),i=t.bulkDesc||``;t.bulkRows&&t.bulkRows.length!==0||(t.bulkRows=[j()]);let a=await y(),o=new Map(a.map(e=>[e.uuid,e])),s=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,c=()=>{let r=e.querySelector(`#btn-save-bulk`);if(!r)return;let i=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).length,a=n===`IN`?`Masuk`:`Keluar`;r.textContent=i>0?`Simpan Semua · ${a} (${i})`:`Simpan Semua (${a})`};e.innerHTML=`
    <div class="pwa-bulk-wrap">
      <div class="pwa-segmented" role="tablist" aria-label="Jenis transaksi massal">
        <button type="button" role="tab" aria-selected="${String(n===`IN`)}" class="pwa-seg-btn ${n===`IN`?`is-active is-in`:``}" data-mode="IN">Massal: Masuk</button>
        <button type="button" role="tab" aria-selected="${String(n===`OUT`)}" class="pwa-seg-btn ${n===`OUT`?`is-active is-out`:``}" data-mode="OUT">Massal: Keluar</button>
      </div>

      <section class="pwa-card pwa-bulk-header-card" aria-label="Informasi umum transaksi massal">
        <div class="pwa-field">
          <label for="m-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="m-date" value="${k(r)}" class="pwa-tabular">
        </div>
        <div class="pwa-field" style="margin-bottom: 0;">
          <label for="m-desc">Keterangan Umum <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="m-desc" value="${k(i)}" placeholder="Misal: Penerimaan Supplier / Produksi">
        </div>
      </section>

      <div id="bulk-rows">
        ${t.bulkRows.map((e,n)=>{let r=o.get(e.item_uuid),i=r?.type===`RAW_MATERIAL`,s=i?`Expired (Exp)`:`Distribusi`,c=r?.unit?`Jumlah (${k(r.unit)})`:`Jumlah`,l=e.unit_price===``?r?.latest_price??0:e.unit_price;return`
              <article class="pwa-card pwa-bulk-card" data-idx="${n}">
                <header class="pwa-bulk-head">
                  <strong>Barang #${n+1}</strong>
                  ${t.bulkRows.length>1?`<button type="button" class="pwa-bulk-remove btn-remove-row" data-idx="${n}" aria-label="Hapus Barang #${n+1}">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
</button>`:``}
                </header>

                <div class="pwa-field">
                  <label for="m-item-${n}">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
                  <select id="m-item-${n}" class="m-item" data-idx="${n}">
                    <option value="">-- Pilih Barang --</option>
                    ${a.map(t=>`<option value="${k(t.uuid)}" ${t.uuid===e.item_uuid?`selected`:``}>${k(t.name)} (${k(t.unit||`-`)})</option>`).join(``)}
                  </select>
                </div>

                <div class="pwa-field-row">
                  <div class="pwa-field">
                    <label for="m-batch-${n}">No. Batch</label>
                    <input type="text" id="m-batch-${n}" class="m-batch" data-idx="${n}" value="${k(e.batch_no)}" placeholder="Opsional">
                  </div>
                  <div class="pwa-field">
                    <label for="m-dist-${n}">${s}</label>
                    <input type="text" id="m-dist-${n}" class="m-dist" data-idx="${n}" value="${k(e.distribution)}" placeholder="Opsional">
                  </div>
                </div>

                <div class="pwa-field" style="margin-bottom: 0;">
                  <label for="m-qty-${n}">${c} <span class="pwa-req" aria-hidden="true">*</span></label>
                  <input type="number" id="m-qty-${n}" class="num-right m-qty" data-idx="${n}" min="0.01" step="any" value="${k(e.qty)}" placeholder="0" inputmode="decimal">
                </div>

                ${i?`
                  <div class="pwa-accordion" style="margin-top: 10px;">
                    <button type="button" class="pwa-accordion-toggle m-toggle-adv" data-idx="${n}" aria-expanded="${String(!!e.showAdv)}">
                      <span>Opsi Lanjutan (Harga Satuan)</span>
                      
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>

                    </button>
                    <div class="pwa-accordion-body m-adv-box" ${e.showAdv?``:`hidden`}>
                      <div class="pwa-field" style="margin-bottom: 0;">
                        <label for="m-price-${n}">Harga Satuan (Rp)</label>
                        <input type="number" id="m-price-${n}" class="num-right m-price" data-idx="${n}" min="0" step="1" value="${k(l)}" inputmode="numeric">
                      </div>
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
        ${s>0?`Simpan Semua · ${n===`IN`?`Masuk`:`Keluar`} (${s})`:`Simpan Semua (${n===`IN`?`Masuk`:`Keluar`})`}
      </button>
    </div>
  `,e.querySelectorAll(`.pwa-seg-btn`).forEach(n=>{n.addEventListener(`click`,()=>{t.bulkMode=n.dataset.mode,M(e,{state:t})})}),e.querySelector(`#m-date`).addEventListener(`change`,e=>{t.bulkDate=e.target.value}),e.querySelector(`#m-desc`).addEventListener(`input`,e=>{t.bulkDesc=e.target.value}),e.querySelectorAll(`.m-item`).forEach(n=>{n.addEventListener(`change`,()=>{let r=Number(n.dataset.idx);t.bulkRows[r].item_uuid=n.value;let i=o.get(n.value);t.bulkRows[r].unit_price=i&&i.type===`RAW_MATERIAL`?String(i.latest_price??0):``,M(e,{state:t})})}),e.querySelectorAll(`.m-batch`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].batch_no=e.value})}),e.querySelectorAll(`.m-dist`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].distribution=e.value})}),e.querySelectorAll(`.m-qty`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].qty=e.value,c()})}),e.querySelectorAll(`.m-price`).forEach(e=>{e.addEventListener(`input`,()=>{t.bulkRows[Number(e.dataset.idx)].unit_price=e.value})}),e.querySelectorAll(`.m-toggle-adv`).forEach(n=>{n.addEventListener(`click`,()=>{let r=Number(n.dataset.idx);t.bulkRows[r].showAdv=!t.bulkRows[r].showAdv,M(e,{state:t})})}),e.querySelectorAll(`.btn-remove-row`).forEach(n=>{n.addEventListener(`click`,()=>{t.bulkRows.splice(Number(n.dataset.idx),1),M(e,{state:t})})}),e.querySelector(`#btn-add-row`).addEventListener(`click`,()=>{t.bulkRows.push(j()),M(e,{state:t})}),e.querySelector(`#btn-save-bulk`).addEventListener(`click`,async()=>{if(window.__pwaSyncLocked){d(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let r=(t.bulkDesc||``).trim();if(!r){d(`Keterangan umum wajib diisi`);return}let i=t.bulkRows.filter(e=>e.item_uuid&&Number(e.qty)>0).map(e=>{let i=o.get(e.item_uuid)?.type===`RAW_MATERIAL`;return{item_uuid:e.item_uuid,date:t.bulkDate||A(),description:r,batch_no:e.batch_no,distribution:i?``:e.distribution,exp:i?e.distribution:``,in_qty:n===`IN`?Number(e.qty):0,out_qty:n===`OUT`?Number(e.qty):0,unit_price:i&&e.unit_price!==``?Number(e.unit_price):i?void 0:0}});if(i.length===0){d(`Pilih minimal 1 barang dengan jumlah > 0`);return}let a=await E(i);t.bulkRows=[j()],t.bulkDesc=``,await p(),d(`${a} transaksi disimpan`),M(e,{state:t})}),await p()}function N(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}var P=`
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>
`;function F({existingItem:e=null,defaultType:t=`FINISHED_GOODS`,onSaved:n=null}={}){let r=document.getElementById(`pwa-sheet-overlay`);r&&r.remove();let i=!!e,a=e?.type||t,o=i&&!!(e.category&&String(e.category).trim()||a===`RAW_MATERIAL`&&Number(e.latest_price||0)>0||e.notes&&String(e.notes).trim()),s=document.createElement(`div`);s.id=`pwa-sheet-overlay`,s.className=`pwa-sheet-overlay`,s.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header">
        <h2 class="pwa-sheet-title" id="sheet-title">${i?`Ubah Barang`:`Tambah Barang`}</h2>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form">
          ${P}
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
          <input type="text" id="f-code" value="${N(e?.code)}" placeholder="Opsional">
        </div>
        <div class="pwa-field">
          <label for="f-name">Nama Barang <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="f-name" required value="${N(e?.name)}" placeholder="Nama barang">
        </div>
        <div class="pwa-field">
          <label for="f-unit">Satuan</label>
          <input type="text" id="f-unit" value="${N(e?.unit)}" placeholder="pcs, kg, dus, dll">
        </div>

        <div class="pwa-accordion">
          <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(o)}">
            <span>Opsi Lanjutan</span>
            
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>

          </button>
          <div class="pwa-accordion-body" id="adv-section" ${o?``:`hidden`}>
            <div class="pwa-field">
              <label for="f-category">Kategori</label>
              <input type="text" id="f-category" value="${N(e?.category)}" placeholder="Opsional">
            </div>
            <div class="pwa-field" id="wrap-latest-price" ${a===`RAW_MATERIAL`?``:`hidden`}>
              <label for="f-latest-price">Harga Acuan Terakhir (Rp)</label>
              <input type="number" id="f-latest-price" class="num-right" min="0" step="1" value="${N(e?.latest_price??0)}" inputmode="numeric">
            </div>
            <div class="pwa-field" style="margin-bottom: 0;">
              <label for="f-notes">Catatan</label>
              <textarea id="f-notes" rows="2" placeholder="Catatan tambahan">${N(e?.notes)}</textarea>
            </div>
          </div>
        </div>
      </form>
      <footer class="pwa-sheet-footer">
        <button type="submit" form="item-form" class="btn btn-primary pwa-btn-block pwa-btn-lg" data-requires-sync-unlocked>Simpan</button>
      </footer>
    </section>
  `,document.body.appendChild(s);let c=s.querySelector(`[data-requires-sync-unlocked]`);c&&(c.disabled=!!window.__pwaSyncLocked);let l=()=>s.remove();s.querySelector(`#sheet-close`).addEventListener(`click`,l),s.addEventListener(`click`,e=>{e.target===s&&l()});let u=s.querySelector(`#f-type`),f=s.querySelector(`#wrap-latest-price`);u.addEventListener(`change`,()=>{f.hidden=u.value!==`RAW_MATERIAL`});let m=s.querySelector(`#btn-toggle-adv`),h=s.querySelector(`#adv-section`);m.addEventListener(`click`,()=>{let e=h.hidden;h.hidden=!e,m.setAttribute(`aria-expanded`,String(e))}),s.querySelector(`#item-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),window.__pwaSyncLocked){d(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let r=s.querySelector(`#f-name`).value.trim();if(!r)return;let a=u.value;await S({type:a,code:s.querySelector(`#f-code`).value,name:r,unit:s.querySelector(`#f-unit`).value,category:s.querySelector(`#f-category`).value,latest_price:a===`RAW_MATERIAL`?s.querySelector(`#f-latest-price`).value:0,notes:s.querySelector(`#f-notes`).value},e?.uuid||null),await p(),d(i?`Barang diperbarui`:`Barang disimpan`),l(),n&&await n()})}var I=null;async function L(e,{state:t,onOpenDetail:n}){let r=t.itemType||`FINISHED_GOODS`,i=t.itemSearch||``,a=t.itemCategory||``,[o,s]=await Promise.all([y({type:r}),b(r)]);e.innerHTML=`
    <div class="pwa-segmented" role="tablist" aria-label="Tipe barang">
      <button type="button" role="tab" aria-selected="${String(r===`FINISHED_GOODS`)}" class="pwa-seg-btn ${r===`FINISHED_GOODS`?`is-active`:``}" data-type="FINISHED_GOODS">Produk Jadi</button>
      <button type="button" role="tab" aria-selected="${String(r===`RAW_MATERIAL`)}" class="pwa-seg-btn ${r===`RAW_MATERIAL`?`is-active`:``}" data-type="RAW_MATERIAL">Bahan Baku</button>
    </div>

    <div class="pwa-toolbar">
      <div class="pwa-search-wrap">
        <span class="pwa-search-icon">
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="11" cy="11" r="8"></circle>
    <path d="m21 21-4.3-4.3"></path>
  </svg>
</span>
        <input type="search" id="item-search" aria-label="Cari kode atau nama barang" value="${N(i)}" placeholder="Cari kode atau nama barang...">
        <button type="button" class="pwa-search-clear" id="btn-clear-search" aria-label="Bersihkan pencarian" ${i?``:`hidden`}>
          ${P}
        </button>
      </div>
      <div class="pwa-toolbar-row">
        <select id="item-category" aria-label="Filter Kategori">
          <option value="">Semua Kategori</option>
          ${s.map(e=>`<option value="${N(e)}" ${e===a?`selected`:``}>${N(e)}</option>`).join(``)}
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
        `:`<div class="pwa-empty">Belum ada barang pada daftar ini.</div>`,c.querySelector(`#btn-reset-filter`)?.addEventListener(`click`,()=>{t.itemSearch=``,t.itemCategory=``,u.value=``,f.value=``,m(),u.focus()})):(c.innerHTML=a.map(e=>{let t=e.balance<0?`is-negative`:e.balance===0?`is-zero`:``,n=[e.code||`-`,e.category].filter(Boolean).join(` · `),r=e.unit?` <span class="pwa-unit">${N(e.unit)}</span>`:``;return`
          <button type="button" class="pwa-row pwa-item-card" data-uuid="${N(e.uuid)}">
            <div class="pwa-item-info">
              <div class="pwa-item-name">${N(e.name)}</div>
              <div class="pwa-row-sub pwa-truncate">${N(n)}</div>
            </div>
            <div class="pwa-item-bal ${t}">
              ${_(e.balance)}${r}
            </div>
          </button>
        `}).join(``),c.querySelectorAll(`.pwa-row`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))}))};m(),e.querySelectorAll(`.pwa-seg-btn`).forEach(r=>{r.addEventListener(`click`,()=>{t.itemType=r.dataset.type,t.itemCategory=``,L(e,{state:t,onOpenDetail:n})})}),u.addEventListener(`input`,()=>{t.itemSearch=u.value,d&&(d.hidden=!u.value),clearTimeout(I),I=setTimeout(m,120)}),d.addEventListener(`click`,()=>{t.itemSearch=``,u.value=``,d.hidden=!0,clearTimeout(I),m(),u.focus()}),f.addEventListener(`change`,()=>{t.itemCategory=f.value,m()}),e.querySelector(`#btn-add-item`).addEventListener(`click`,()=>{F({defaultType:r,onSaved:()=>L(e,{state:t,onOpenDetail:n})})}),await p()}function R(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function z(){return new Date().toISOString().slice(0,10)}function B({item:e,mode:t=`IN`,existingTrans:n=null,onSaved:r=null}){let i=document.getElementById(`pwa-sheet-overlay`);i&&i.remove();let a=!!n,o=e.type===`RAW_MATERIAL`,s=a?Number(n.in_qty)>0:t===`IN`,c=a?s?n.in_qty:n.out_qty:``,l=a?n.unit_price:e.latest_price??0,u=o?`Expired (Exp)`:`Distribusi`,f=o?n?.exp||n?.distribution||``:n?.distribution||n?.exp||``,m=a&&o&&Number(n?.unit_price||0)>0,h=document.createElement(`div`);h.id=`pwa-sheet-overlay`,h.className=`pwa-sheet-overlay`,h.innerHTML=`
    <section class="pwa-sheet" role="dialog" aria-modal="true" aria-labelledby="trans-sheet-title">
      <div class="pwa-sheet-handle" aria-hidden="true"><span></span></div>
      <header class="pwa-sheet-header pwa-sheet-header-top">
        <div class="pwa-sheet-head-meta">
          <div class="pwa-sheet-title-row">
            <h2 class="pwa-sheet-title" id="trans-sheet-title">${a?`Ubah Transaksi`:s?`Transaksi Masuk`:`Transaksi Keluar`}</h2>
            <span class="pwa-pill ${s?`is-in`:`is-out`}">${s?`+ Masuk`:`- Keluar`}</span>
          </div>
          <div class="pwa-row-sub pwa-truncate pwa-tabular">${R(e.name)} · Sisa saat ini: ${_(e.balance)} ${R(e.unit||``)}</div>
        </div>
        <button type="button" class="pwa-icon-btn pwa-sheet-close" id="sheet-close" aria-label="Tutup form transaksi">
          
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M18 6 6 18"></path>
    <path d="m6 6 12 12"></path>
  </svg>

        </button>
      </header>
      <form id="trans-form" class="pwa-sheet-body">
        <div class="pwa-field">
          <label for="t-date">Tanggal <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="date" id="t-date" required value="${R(n?.date||z())}" class="pwa-tabular">
        </div>
        <div class="pwa-field">
          <label for="t-desc">Keterangan <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="text" id="t-desc" required value="${R(n?.description)}" placeholder="Misal: Pembelian / Produksi / Opname">
        </div>
        <div class="pwa-field-row">
          <div class="pwa-field">
            <label for="t-dist">${u}</label>
            <input type="text" id="t-dist" value="${R(f)}" placeholder="Opsional">
          </div>
          <div class="pwa-field">
            <label for="t-batch">No. Batch</label>
            <input type="text" id="t-batch" value="${R(n?.batch_no)}" placeholder="Opsional">
          </div>
        </div>
        <div class="pwa-field">
          <label for="t-qty">Jumlah (${R(e.unit||`unit`)}) <span class="pwa-req" aria-hidden="true">*</span></label>
          <input type="number" id="t-qty" class="num-right pwa-qty-input ${s?`is-in`:`is-out`}" required min="0.01" step="any" value="${R(c)}" placeholder="0" inputmode="decimal">
        </div>
        <div class="pwa-field">
          <label for="t-notes">Catatan</label>
          <input type="text" id="t-notes" value="${R(n?.notes)}" placeholder="Opsional">
        </div>

        ${o?`
          <div class="pwa-accordion">
            <button type="button" class="pwa-accordion-toggle" id="btn-toggle-adv" aria-expanded="${String(m)}">
              <span>Opsi Lanjutan (Harga Satuan)</span>
              
  <svg class="pwa-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m6 9 6 6 6-6"></path>
  </svg>

            </button>
            <div class="pwa-accordion-body" id="adv-section" ${m?``:`hidden`}>
              <div class="pwa-field" style="margin-bottom: 0;">
                <label for="t-price">Harga Satuan (Rp)</label>
                <input type="number" id="t-price" class="num-right" min="0" step="1" value="${R(l)}" inputmode="numeric">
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
  `,document.body.appendChild(h);let g=h.querySelector(`[data-requires-sync-unlocked]`);g&&(g.disabled=!!window.__pwaSyncLocked);let v=()=>h.remove();h.querySelector(`#sheet-close`).addEventListener(`click`,v),h.addEventListener(`click`,e=>{e.target===h&&v()});let y=h.querySelector(`#btn-toggle-adv`),b=h.querySelector(`#adv-section`);y&&b&&y.addEventListener(`click`,()=>{let e=b.hidden;b.hidden=!e,y.setAttribute(`aria-expanded`,String(e))}),h.querySelector(`#trans-form`).addEventListener(`submit`,async t=>{if(t.preventDefault(),window.__pwaSyncLocked){d(`Wajib sync terlebih dahulu sebelum menyimpan perubahan.`);return}let i=Number(h.querySelector(`#t-qty`).value)||0;if(i<=0)return;let a=h.querySelector(`#t-price`),c=o?a?Number(a.value)||0:Number(l)||0:0,u=h.querySelector(`#t-dist`).value;await T({item_uuid:e.uuid,date:h.querySelector(`#t-date`).value,description:h.querySelector(`#t-desc`).value,distribution:o?``:u,exp:o?u:``,batch_no:h.querySelector(`#t-batch`).value,notes:h.querySelector(`#t-notes`).value,in_qty:s?i:0,out_qty:s?0:i,unit_price:c},n?.uuid||null),await p(),d(`Transaksi disimpan`),v(),r&&await r()})}var V=`
  <svg class="pwa-chip-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M20 6 9 17l-5-5"></path>
  </svg>
`;async function H(e,{itemUuid:t,state:n,onBack:r}){let i=await x(t);if(!i){r();return}n.detailLastItemUuid!==t&&(n.detailLastItemUuid=t,n.detailSelectMode=!1,n.detailSelectedUuids=new Set);let a=i.type===`RAW_MATERIAL`,o=n.detailFilterIn!==!1,s=n.detailFilterOut!==!1,c=o&&s,l=!!n.detailShowPrice&&a,u=!!n.detailSelectMode,f=n.detailSelectedUuids||new Set,m=(await w(t)).filter(e=>{let t=Number(e.in_qty)>0;return t&&o||!t&&s}).reverse(),h=i.balance<0?`is-negative`:i.balance===0?`is-zero`:``,g=[a?`Bahan Baku`:`Produk Jadi`,i.code,i.category].filter(Boolean),y=i.unit?` <span class="pwa-unit">${R(i.unit)}</span>`:``;e.innerHTML=`
    <div class="pwa-detail-nav">
      <button type="button" class="pwa-back-btn" id="btn-back">
        
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m12 19-7-7 7-7"></path>
    <path d="M19 12H5"></path>
  </svg>

        <span>Kembali</span>
      </button>
      <div class="pwa-detail-actions-sm">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-edit-item" data-requires-sync-unlocked>Ubah</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-item" data-requires-sync-unlocked>Hapus</button>
      </div>
    </div>

    <section class="pwa-detail-header" aria-label="Ringkasan barang">
      <h1 class="pwa-detail-title">${R(i.name)}</h1>
      <div class="pwa-row-sub">${R(g.join(` · `))}</div>

      <div class="pwa-detail-balance-box">
        <span class="pwa-detail-bal-label">Sisa Stok</span>
        <strong class="pwa-detail-bal-val ${h}">${_(i.balance)}${y}</strong>
      </div>

      <div class="pwa-detail-cta-grid">
        <button type="button" class="btn btn-in pwa-detail-cta" id="btn-rec-in" data-requires-sync-unlocked>+ Masuk</button>
        <button type="button" class="btn btn-out pwa-detail-cta" id="btn-rec-out" data-requires-sync-unlocked>- Keluar</button>
      </div>
    </section>

    <section class="pwa-filter-bar" aria-label="Filter riwayat transaksi">
      <div class="pwa-filter-chips">
        <button type="button" class="pwa-filter-chip ${o?`is-active`:``}" id="chk-in" aria-pressed="${String(o)}">
          ${o?V:``}
          <span>Masuk</span>
        </button>
        <button type="button" class="pwa-filter-chip ${s?`is-active`:``}" id="chk-out" aria-pressed="${String(s)}">
          ${s?V:``}
          <span>Keluar</span>
        </button>
        ${a?`
          <button type="button" class="pwa-filter-chip ${l?`is-active`:``}" id="chk-price" aria-pressed="${String(l)}">
            ${l?V:``}
            <span>Harga</span>
          </button>
        `:``}
      </div>
      <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-toggle-select" data-requires-sync-unlocked>
        ${u?`Batal Pilih`:`Pilih`}
      </button>
    </section>

    ${u?`
      <div class="pwa-select-bar">
        <button type="button" class="btn btn-secondary btn-sm" id="btn-select-all">Pilih Semua</button>
        <button type="button" class="btn btn-danger btn-sm" id="btn-del-selected" ${f.size===0?`disabled`:``}>
          Hapus Terpilih (${f.size})
        </button>
      </div>
    `:``}

    <section class="pwa-list" aria-label="Riwayat transaksi">
      ${m.length===0?`<div class="pwa-empty">Belum ada transaksi untuk barang ini.</div>`:m.map(e=>{let t=Number(e.in_qty)>0,n=t?e.in_qty:e.out_qty,r=[];e.batch_no&&r.push(`Batch: ${e.batch_no}`),a&&e.exp?r.push(`Exp: ${e.exp}`):!a&&e.distribution?r.push(`Distribusi: ${e.distribution}`):a&&e.distribution?r.push(`Exp: ${e.distribution}`):!a&&e.exp&&r.push(`Distribusi: ${e.exp}`);let i=r.join(` · `),o=e.running_balance<0?`is-negative`:e.running_balance===0?`is-zero`:``,s=f.has(e.uuid)?`checked`:``;return`
                  <article class="pwa-trans-card">
                    <div class="pwa-trans-top">
                      <div class="pwa-trans-left">
                        ${u?`<input type="checkbox" class="chk-trans" data-uuid="${R(e.uuid)}" aria-label="Pilih transaksi" ${s}>`:``}
                        <span class="pwa-badge ${t?`is-in`:`is-out`}">${t?`Masuk`:`Keluar`} ${_(n)}</span>
                        <span class="pwa-row-sub pwa-tabular">${R(e.date)}</span>
                      </div>
                      ${c?`<span class="pwa-row-value ${o}">Sisa: ${_(e.running_balance)}</span>`:``}
                    </div>
                    <div class="pwa-trans-desc">${R(e.description)}</div>
                    ${i?`<div class="pwa-row-sub">${R(i)}</div>`:``}
                    ${e.notes?`<div class="pwa-trans-notes">${R(e.notes)}</div>`:``}
                    ${l?`<div class="pwa-row-sub pwa-tabular">Harga: ${v(e.unit_price)} · Total: ${v(e.total_price)}</div>`:``}
                    ${u?``:`<div class="pwa-trans-foot"><button type="button" class="btn btn-secondary btn-sm btn-edit-trans" data-uuid="${R(e.uuid)}" data-requires-sync-unlocked>Ubah</button></div>`}
                  </article>
                `}).join(``)}
    </section>
  `,e.querySelector(`#btn-back`).addEventListener(`click`,r),e.querySelector(`#btn-edit-item`).addEventListener(`click`,()=>{F({existingItem:i,onSaved:()=>H(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#btn-del-item`).addEventListener(`click`,async()=>{confirm(`Hapus barang "${i.name}"?`)&&(await C(i.uuid),await p(),d(`Barang dihapus`),r())}),e.querySelector(`#btn-rec-in`).addEventListener(`click`,()=>{B({item:i,mode:`IN`,onSaved:()=>H(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#btn-rec-out`).addEventListener(`click`,()=>{B({item:i,mode:`OUT`,onSaved:()=>H(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#chk-in`).addEventListener(`click`,()=>{let i=!o;(i||s)&&(n.detailFilterIn=i,H(e,{itemUuid:t,state:n,onBack:r}))}),e.querySelector(`#chk-out`).addEventListener(`click`,()=>{let i=!s;(o||i)&&(n.detailFilterOut=i,H(e,{itemUuid:t,state:n,onBack:r}))});let b=e.querySelector(`#chk-price`);if(b&&b.addEventListener(`click`,()=>{n.detailShowPrice=!l,H(e,{itemUuid:t,state:n,onBack:r})}),e.querySelector(`#btn-toggle-select`).addEventListener(`click`,()=>{n.detailSelectMode=!u,n.detailSelectedUuids=new Set,H(e,{itemUuid:t,state:n,onBack:r})}),u)e.querySelectorAll(`.chk-trans`).forEach(i=>{i.addEventListener(`change`,()=>{i.checked?f.add(i.dataset.uuid):f.delete(i.dataset.uuid),n.detailSelectedUuids=f,H(e,{itemUuid:t,state:n,onBack:r})})}),e.querySelector(`#btn-select-all`).addEventListener(`click`,()=>{n.detailSelectedUuids=new Set(m.map(e=>e.uuid)),H(e,{itemUuid:t,state:n,onBack:r})}),e.querySelector(`#btn-del-selected`).addEventListener(`click`,async()=>{f.size!==0&&confirm(`Hapus ${f.size} transaksi terpilih?`)&&(await D(Array.from(f)),n.detailSelectMode=!1,n.detailSelectedUuids=new Set,await p(),d(`Transaksi dihapus`),H(e,{itemUuid:t,state:n,onBack:r}))});else{let a=new Map(m.map(e=>[e.uuid,e]));e.querySelectorAll(`.btn-edit-trans`).forEach(o=>{o.addEventListener(`click`,()=>{B({item:i,existingTrans:a.get(o.dataset.uuid),onSaved:()=>H(e,{itemUuid:t,state:n,onBack:r})})})})}await p()}function U(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function W(){return document.querySelector(`meta[name="csrf-token"]`)?.getAttribute(`content`)||``}function G(e){return e?String(e).slice(0,16).replace(`T`,` `):`Belum pernah`}async function K(e,{onSynced:t=null}={}){let[n,r,i,o]=await Promise.all([a(),s(`last_sync_at`),s(`warehouse_info`),s(`session_info`)]),c=navigator.onLine,u=window.matchMedia(`(display-mode: standalone)`).matches||window.navigator.standalone===!0,d=localStorage.getItem(`pwa_install_dismissed`)===`1`,p=/iPad|iPhone|iPod/.test(navigator.userAgent)&&!window.MSStream,h=!!window.__pwaInstallPrompt;e.innerHTML=`
    <div class="pwa-more-stack">
      ${!u&&!d&&(h||p)?`
        <section class="pwa-card pwa-install-card" id="install-pwa-card" aria-label="Pintasan aplikasi">
          <div class="pwa-install-head">
            
  <svg class="pwa-install-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect width="14" height="20" x="5" y="2" rx="2" ry="2"></rect>
    <path d="M12 18h.01"></path>
  </svg>

            <div>
              <h2 class="pwa-card-title">Pintasan Aplikasi</h2>
              <p class="pwa-card-desc">
                ${h?`Pasang Kartu Stok ke layar utama agar lebih cepat dibuka.`:`Untuk iPhone/iPad: ketuk ikon <strong>Bagikan (Share)</strong> lalu pilih <strong>Tambah ke Layar Utama</strong>.`}
              </p>
            </div>
          </div>
          <div class="pwa-toolbar-row">
            ${h?`<button type="button" class="btn btn-primary" style="flex: 1;" id="btn-install-pwa">Pasang Pintasan</button>`:``}
            <button type="button" class="btn btn-secondary ${h?``:`btn-sm`}" id="btn-dismiss-install">Abaikan</button>
          </div>
        </section>
      `:``}

      <section class="pwa-card pwa-more-card" aria-label="Sinkronisasi manual">
        <h2 class="pwa-card-title">Sinkronisasi Manual</h2>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Status</dt>
            <dd>
              <span class="pwa-pill ${c?`is-in`:`is-warn`}">${c?`Online`:`Offline`}</span>
            </dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Belum sync</dt>
            <dd class="pwa-kv-strong pwa-tabular">${n}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sync terakhir</dt>
            <dd class="pwa-tabular">${U(G(r))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-primary pwa-btn-block" id="btn-manual-sync" ${c?``:`disabled`}>
          
  <svg class="pwa-btn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path>
    <path d="M3 3v5h5"></path>
    <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"></path>
    <path d="M16 16h5v5"></path>
  </svg>

          <span>Sync Sekarang</span>
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Info gudang dan sesi">
        <h2 class="pwa-card-title">Info Gudang &amp; Sesi</h2>
        <dl class="pwa-kv-list">
          <div class="pwa-kv-row">
            <dt>Gudang</dt>
            <dd class="pwa-kv-strong">${U(i?.name||i?.code||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Pengguna</dt>
            <dd class="pwa-kv-strong">${U(o?.username||`-`)}</dd>
          </div>
          <div class="pwa-kv-row">
            <dt>Sesi berlaku s/d</dt>
            <dd class="pwa-tabular">${U(G(o?.expires_at))}</dd>
          </div>
        </dl>
        <button type="button" class="btn btn-danger pwa-btn-block" id="btn-logout-web">
          Putuskan Sesi Perangkat Ini
        </button>
      </section>

      <section class="pwa-card pwa-more-card" aria-label="Riwayat aktivitas">
        <div class="pwa-card-head">
          <h2 class="pwa-card-title">Riwayat Aktivitas</h2>
          <button type="button" class="btn btn-secondary btn-sm pwa-btn-nowrap" id="btn-open-logs" ${c?``:`disabled`}>
            Muat Riwayat
          </button>
        </div>
        <div id="server-logs-output" class="pwa-logs-output">
          <div class="pwa-row-sub">${c?`Tekan Muat Riwayat untuk melihat aktivitas gudang terbaru.`:`Hubungkan internet untuk melihat riwayat aktivitas server.`}</div>
        </div>
      </section>
    </div>
  `;let g=e.querySelector(`#btn-install-pwa`);g&&window.__pwaInstallPrompt&&g.addEventListener(`click`,async()=>{window.__pwaInstallPrompt.prompt(),(await window.__pwaInstallPrompt.userChoice)?.outcome===`accepted`&&(window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`)),await K(e,{onSynced:t})});let _=e.querySelector(`#btn-dismiss-install`);_&&_.addEventListener(`click`,()=>{localStorage.setItem(`pwa_install_dismissed`,`1`),e.querySelector(`#install-pwa-card`)?.remove()});let v=e.querySelector(`#btn-manual-sync`);v.addEventListener(`click`,async()=>{v.disabled=!0;let n=v.querySelector(`span`);n&&(n.textContent=`Menyinkronkan...`),await m()?(await K(e,{onSynced:t}),t&&await t()):(v.disabled=!navigator.onLine,n&&(n.textContent=`Sync Sekarang`))}),e.querySelector(`#btn-logout-web`).addEventListener(`click`,async()=>{if(confirm(`Putuskan sesi web perangkat ini? Anda perlu scan ulang QR dari Desktop untuk masuk kembali.`)){try{await fetch(`/web-api/logout`,{method:`POST`,credentials:`same-origin`,headers:{Accept:`application/json`,"X-CSRF-TOKEN":W()}})}catch{}await l(),await f()}});let y=e.querySelector(`#server-logs-output`);e.querySelector(`#btn-open-logs`).addEventListener(`click`,async()=>{y.innerHTML=`<div class="pwa-row-sub">Memuat riwayat...</div>`;try{let e=await fetch(`/web-api/warehouse/logs?limit=30`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(e.status===401)return f();let t=(await e.json()).logs||[];if(t.length===0){y.innerHTML=`<div class="pwa-row-sub">Belum ada riwayat aktivitas.</div>`;return}y.innerHTML=`
        <ul class="pwa-logs-list">
          ${t.map(e=>`
              <li>
                <div class="pwa-log-summary">${U(e.summary)}</div>
                <div class="pwa-row-sub pwa-tabular">${U(G(e.created_at))} · ${U(e.username||`-`)}</div>
              </li>`).join(``)}
        </ul>
      `}catch{y.innerHTML=`<div class="pwa-row-sub">Gagal memuat riwayat.</div>`}})}function q(e){return String(e??``).replace(/&/g,`&amp;`).replace(/</g,`&lt;`).replace(/>/g,`&gt;`).replace(/"/g,`&quot;`)}function J(){return new Date().toISOString().slice(0,7)}async function Y(e,{state:t,onOpenDetail:n}){let r=t.summaryMonth||J(),i=await O(r),a=i.lowStockItems.length;e.innerHTML=`
    <section class="pwa-card pwa-period-card" aria-label="Pilih periode">
      <label for="r-month" class="pwa-period-label">Periode Bulan</label>
      <input type="month" id="r-month" value="${q(r)}" class="pwa-period-input pwa-tabular">
    </section>

    <section class="pwa-metrics-grid" aria-label="Metrik ringkasan stok">
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Produk Jadi</span>
        <strong class="pwa-metric-value">${_(i.totalFinished)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Bahan Baku</span>
        <strong class="pwa-metric-value">${_(i.totalRaw)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Mutasi Bulan Ini</span>
        <strong class="pwa-metric-value">${_(i.monthTransCount)}</strong>
      </article>
      <article class="pwa-metric-card">
        <span class="pwa-metric-label">Stok &le; 0</span>
        <strong class="pwa-metric-value ${a>0?`is-negative`:``}">
          ${_(a)}
        </strong>
      </article>
    </section>

    <section class="pwa-card pwa-expense-card" aria-label="Pengeluaran bahan baku">
      <div class="pwa-expense-label">Pengeluaran Bahan Baku (${q(r)})</div>
      <div class="pwa-expense-value">${v(i.monthRawExpense)}</div>
      <div class="pwa-row-sub">Hanya dihitung dari transaksi masuk Bahan Baku.</div>
    </section>

    <div class="pwa-section-head">
      <h2 class="pwa-section-title" style="margin: 0;">Barang Stok Kosong / Minus</h2>
      <span class="pwa-count-pill ${a>0?`is-danger`:`is-ok`}">${_(a)}</span>
    </div>

    <section class="pwa-list" aria-label="Daftar barang stok kosong atau minus">
      ${a===0?`<div class="pwa-empty">Semua barang memiliki stok positif.</div>`:i.lowStockItems.map(e=>{let t=e.balance<0?`is-negative`:`is-zero`,n=e.unit?` <span class="pwa-unit">${q(e.unit)}</span>`:``;return`
                  <button type="button" class="pwa-row pwa-item-card" data-uuid="${q(e.uuid)}">
                    <div class="pwa-item-info">
                      <div class="pwa-item-name">${q(e.name)}</div>
                      <div class="pwa-row-sub">${q(e.type===`RAW_MATERIAL`?`Bahan Baku`:`Produk Jadi`)}</div>
                    </div>
                    <div class="pwa-summary-right">
                      <span class="pwa-item-bal ${t}">${_(e.balance)}${n}</span>
                      
  <svg class="pwa-chevron-right" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="m9 18 6-6-6-6"></path>
  </svg>

                    </div>
                  </button>
                `}).join(``)}
    </section>
  `,e.querySelector(`#r-month`).addEventListener(`change`,r=>{t.summaryMonth=r.target.value||J(),Y(e,{state:t,onOpenDetail:n})}),e.querySelectorAll(`.pwa-row[data-uuid]`).forEach(e=>{e.addEventListener(`click`,()=>n(e.dataset.uuid))})}var X={activeTab:`items`,activeItemUuid:null,itemType:`FINISHED_GOODS`,itemSearch:``,itemCategory:``};async function Z(){let e=document.getElementById(`topbar-warehouse`),t=await s(`warehouse_info`);if(t&&e&&(e.textContent=t.name||t.code||`Kartu Stok`),navigator.onLine)try{let t=await fetch(`/web-api/session`,{credentials:`same-origin`,headers:{Accept:`application/json`}});if(t.status===401){await f();return}if(t.ok){let n=await t.json();n.warehouse&&(await c(`warehouse_info`,n.warehouse),e&&(e.textContent=n.warehouse.name||n.warehouse.code||`Kartu Stok`)),await c(`session_info`,{username:n.user?.username||`-`,expires_at:n.expires_at||null})}}catch{}}async function Q(){let e=document.getElementById(`view-container`);if(!e)return;if(X.activeItemUuid){await H(e,{itemUuid:X.activeItemUuid,state:X,onBack:async()=>{X.activeItemUuid=null,await Q()}});return}let t=async e=>{X.activeItemUuid=e,await Q()};switch(X.activeTab){case`items`:await L(e,{state:X,onOpenDetail:t});break;case`bulk`:await M(e,{state:X});break;case`summary`:await Y(e,{state:X,onOpenDetail:t});break;case`more`:await K(e,{onSynced:Q})}}document.addEventListener(`DOMContentLoaded`,async()=>{window.addEventListener(`beforeinstallprompt`,e=>{e.preventDefault(),window.__pwaInstallPrompt=e,X.activeTab===`more`&&!X.activeItemUuid&&Q()}),window.addEventListener(`appinstalled`,()=>{window.__pwaInstallPrompt=null,localStorage.setItem(`pwa_install_dismissed`,`1`),X.activeTab===`more`&&!X.activeItemUuid&&Q()}),await t(),await Z(),await p(),await Q(),window.addEventListener(`online`,()=>p()),window.addEventListener(`offline`,()=>p());let e=document.getElementById(`btn-banner-sync`);e&&e.addEventListener(`click`,async()=>{await m()&&await Q()});let n=document.getElementById(`btn-topbar-sync`);n&&n.addEventListener(`click`,async()=>{await m()&&await Q()});let r=document.querySelectorAll(`.pwa-nav-item`);r.forEach(e=>{e.addEventListener(`click`,async()=>{r.forEach(e=>e.classList.remove(`is-active`)),e.classList.add(`is-active`),X.activeTab=e.dataset.tab,X.activeItemUuid=null,await Q()})})});
const DB_NAME = 'stockcard_pwa_db';
const DB_VERSION = 2;

let dbPromise = null;

export function openDb() {
  if (dbPromise) return dbPromise;

  dbPromise = new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);

    req.onupgradeneeded = (event) => {
      const db = event.target.result;

      if (!db.objectStoreNames.contains('items')) {
        const itemsStore = db.createObjectStore('items', { keyPath: 'uuid' });
        itemsStore.createIndex('type', 'type', { unique: false });
        itemsStore.createIndex('is_dirty', 'is_dirty', { unique: false });
      }

      if (!db.objectStoreNames.contains('transactions')) {
        const transStore = db.createObjectStore('transactions', { keyPath: 'uuid' });
        transStore.createIndex('item_uuid', 'item_uuid', { unique: false });
        transStore.createIndex('is_dirty', 'is_dirty', { unique: false });
        transStore.createIndex('bulk_group_uuid', 'bulk_group_uuid', { unique: false });
      } else {
        const transStore = event.target.transaction.objectStore('transactions');
        if (!transStore.indexNames.contains('bulk_group_uuid')) {
          transStore.createIndex('bulk_group_uuid', 'bulk_group_uuid', { unique: false });
        }
      }

      if (!db.objectStoreNames.contains('meta')) {
        db.createObjectStore('meta', { keyPath: 'key' });
      }
    };

    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });

  return dbPromise;
}

export async function getAll(storeName) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readonly');
    const req = tx.objectStore(storeName).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function getByIndex(storeName, indexName, value) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readonly');
    const index = tx.objectStore(storeName).index(indexName);
    const req = index.getAll(IDBKeyRange.only(value));
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function putMany(storeName, records) {
  if (!records || records.length === 0) return;
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    for (const rec of records) {
      store.put(rec);
    }
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function commitAtomic({ items = [], transactions = [], meta = [] } = {}) {
  const entries = [
    ['items', items],
    ['transactions', transactions],
    ['meta', meta],
  ].filter(([, records]) => Array.isArray(records) && records.length > 0);

  if (entries.length === 0) return;

  const storeNames = entries.map(([name]) => name);
  const db = await openDb();

  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeNames, 'readwrite');
    let settled = false;
    const fail = (err) => {
      if (settled) return;
      settled = true;
      reject(err || tx.error || new Error('Transaksi IndexedDB dibatalkan.'));
    };

    tx.oncomplete = () => {
      if (settled) return;
      settled = true;
      resolve();
    };
    tx.onerror = () => fail(tx.error);
    tx.onabort = () => fail(tx.error);

    try {
      for (const [name, records] of entries) {
        const store = tx.objectStore(name);
        for (const rec of records) {
          store.put(rec);
        }
      }
    } catch (err) {
      try {
        tx.abort();
      } catch {
        // Abaikan jika transaksi sudah selesai/dibatalkan
      }
      fail(err);
    }
  });
}

export async function getDirtyRecords(storeName) {
  const all = await getAll(storeName);
  return all.filter((rec) => rec.is_dirty === 1 || rec.is_dirty === true);
}

export async function getDirtyCount() {
  const [dirtyItems, dirtyTrans] = await Promise.all([
    getDirtyRecords('items'),
    getDirtyRecords('transactions'),
  ]);
  return dirtyItems.length + dirtyTrans.length;
}

export async function clearDirtyFlags(storeName, uuids) {
  if (!uuids || uuids.length === 0) return;
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    for (const uuid of uuids) {
      const req = store.get(uuid);
      req.onsuccess = () => {
        const rec = req.result;
        if (rec) {
          rec.is_dirty = 0;
          store.put(rec);
        }
      };
    }
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function getMeta(key) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('meta', 'readonly');
    const req = tx.objectStore('meta').get(key);
    req.onsuccess = () => resolve(req.result ? req.result.value : null);
    req.onerror = () => reject(req.error);
  });
}

export async function setMeta(key, value) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction('meta', 'readwrite');
    tx.objectStore('meta').put({ key, value });
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function clearAllData() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(['items', 'transactions', 'meta'], 'readwrite');
    tx.objectStore('items').clear();
    tx.objectStore('transactions').clear();
    tx.objectStore('meta').clear();
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

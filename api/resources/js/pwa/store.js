import { commitAtomic, getAll, getByIndex, getMeta } from './db.js';

export function newUuid() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    const v = c === 'x' ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

export function nowIso() {
  return new Date().toISOString();
}

export function formatNumberId(val) {
  const num = Number(val) || 0;
  return new Intl.NumberFormat('id-ID', { maximumFractionDigits: 2 }).format(num);
}

export function formatCurrencyId(val) {
  const num = Number(val) || 0;
  return 'Rp ' + new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 }).format(num);
}

export async function getActiveItemsWithBalance({ type = null, search = '', category = '' } = {}) {
  const [items, transactions] = await Promise.all([getAll('items'), getAll('transactions')]);

  const balanceMap = new Map();
  for (const tr of transactions) {
    if (tr.deleted_at) continue;
    const prev = balanceMap.get(tr.item_uuid) || 0;
    balanceMap.set(tr.item_uuid, prev + (Number(tr.in_qty) || 0) - (Number(tr.out_qty) || 0));
  }

  const q = search.trim().toLowerCase();
  const cat = category.trim().toLowerCase();

  return items
    .filter((it) => {
      if (it.deleted_at) return false;
      if (type && it.type !== type) return false;
      if (cat && (it.category || '').toLowerCase() !== cat) return false;
      if (q) {
        const nameMatch = (it.name || '').toLowerCase().includes(q);
        const codeMatch = (it.code || '').toLowerCase().includes(q);
        if (!nameMatch && !codeMatch) return false;
      }
      return true;
    })
    .map((it) => ({
      ...it,
      balance: balanceMap.get(it.uuid) || 0,
    }))
    .sort((a, b) => (a.name || '').localeCompare(b.name || '', 'id'));
}

export async function getCategories(type = null) {
  const items = await getAll('items');
  const set = new Set();
  for (const it of items) {
    if (it.deleted_at) continue;
    if (type && it.type !== type) continue;
    if (it.category && it.category.trim() !== '') {
      set.add(it.category.trim());
    }
  }
  return Array.from(set).sort((a, b) => a.localeCompare(b, 'id'));
}

export async function getItemByUuid(uuid) {
  const items = await getAll('items');
  const item = items.find((it) => it.uuid === uuid && !it.deleted_at);
  if (!item) return null;

  const transactions = await getByIndex('transactions', 'item_uuid', uuid);
  let balance = 0;
  for (const tr of transactions) {
    if (!tr.deleted_at) {
      balance += (Number(tr.in_qty) || 0) - (Number(tr.out_qty) || 0);
    }
  }
  return { ...item, balance };
}

export async function saveItem(payload, existingUuid = null) {
  const items = await getAll('items');
  const now = nowIso();
  const existing = existingUuid ? items.find((it) => it.uuid === existingUuid) : null;

  const record = {
    uuid: existing ? existing.uuid : newUuid(),
    type: payload.type || existing?.type || 'FINISHED_GOODS',
    code: (payload.code || '').trim() || null,
    name: (payload.name || '').trim(),
    unit: (payload.unit || '').trim() || null,
    category: (payload.category || '').trim() || null,
    notes: (payload.notes || '').trim() || null,
    latest_price: Number(payload.latest_price ?? existing?.latest_price ?? 0) || 0,
    updated_at: now,
    deleted_at: null,
    is_dirty: 1,
  };

  await putMany('items', [record]);
  return record;
}

export async function softDeleteItem(uuid) {
  const [items, transactions] = await Promise.all([getAll('items'), getAll('transactions')]);
  const item = items.find((it) => it.uuid === uuid);
  if (!item) return;

  const now = nowIso();
  const dirtyItems = [{ ...item, deleted_at: now, updated_at: now, is_dirty: 1 }];
  const dirtyTrans = transactions
    .filter((tr) => tr.item_uuid === uuid && !tr.deleted_at)
    .map((tr) => ({ ...tr, deleted_at: now, updated_at: now, is_dirty: 1 }));

  await commitAtomic({ items: dirtyItems, transactions: dirtyTrans });
}

export async function getItemTransactionsWithBalance(itemUuid) {
  const transactions = await getByIndex('transactions', 'item_uuid', itemUuid);
  const active = transactions
    .filter((tr) => !tr.deleted_at)
    .sort((a, b) => {
      const dateCmp = (a.date || '').localeCompare(b.date || '');
      if (dateCmp !== 0) return dateCmp;
      return (a.updated_at || '').localeCompare(b.updated_at || '');
    });

  let running = 0;
  return active.map((tr) => {
    running += (Number(tr.in_qty) || 0) - (Number(tr.out_qty) || 0);
    return { ...tr, running_balance: running };
  });
}

export async function saveTransaction(payload, existingUuid = null) {
  const [items, transactions] = await Promise.all([getAll('items'), getAll('transactions')]);
  const item = items.find((it) => it.uuid === payload.item_uuid);
  if (!item) throw new Error('Barang tidak ditemukan.');

  const now = nowIso();
  const existing = existingUuid ? transactions.find((tr) => tr.uuid === existingUuid) : null;

  const inQty = Number(payload.in_qty) || 0;
  const outQty = Number(payload.out_qty) || 0;
  const qty = inQty > 0 ? inQty : outQty;
  const unitPrice = Number(payload.unit_price ?? item.latest_price ?? 0) || 0;
  const totalPrice = qty * unitPrice;

  const record = {
    uuid: existing ? existing.uuid : newUuid(),
    item_uuid: item.uuid,
    bulk_group_uuid: existing ? existing.bulk_group_uuid ?? null : null,
    created_by_username: existing ? existing.created_by_username ?? null : (await getMeta('session_info'))?.username || null,
    date: payload.date,
    description: (payload.description || '').trim(),
    distribution: (payload.distribution || '').trim() || null,
    exp: (payload.exp || '').trim() || null,
    batch_no: (payload.batch_no || '').trim() || null,
    notes: (payload.notes || '').trim() || null,
    in_qty: inQty,
    out_qty: outQty,
    unit_price: unitPrice,
    total_price: totalPrice,
    updated_at: now,
    deleted_at: null,
    is_dirty: 1,
  };

  const itemsToUpdate = [];
  // Aturan v3: hanya transaksi Masuk baru yang memperbarui items.latest_price
  if (!existing && inQty > 0 && item.type === 'RAW_MATERIAL' && unitPrice > 0 && unitPrice !== Number(item.latest_price || 0)) {
    itemsToUpdate.push({ ...item, latest_price: unitPrice, updated_at: now, is_dirty: 1 });
  }

  await commitAtomic({ transactions: [record], items: itemsToUpdate });

  return record;
}

export async function saveBulkTransactions(rows) {
  const [items, sessionInfo] = await Promise.all([getAll('items'), getMeta('session_info')]);
  const itemMap = new Map(items.map((it) => [it.uuid, it]));
  const now = nowIso();
  const bulkGroupUuid = newUuid();
  const createdByUsername = sessionInfo?.username || null;

  const transToSave = [];
  const itemsToUpdate = new Map();

  for (const row of rows) {
    const item = itemMap.get(row.item_uuid);
    if (!item) continue;

    const inQty = Number(row.in_qty) || 0;
    const outQty = Number(row.out_qty) || 0;
    const qty = inQty > 0 ? inQty : outQty;
    if (qty <= 0) continue;

    const unitPrice = Number(row.unit_price ?? item.latest_price ?? 0) || 0;
    transToSave.push({
      uuid: newUuid(),
      item_uuid: item.uuid,
      bulk_group_uuid: row.bulk_group_uuid || bulkGroupUuid,
      created_by_username: row.created_by_username || createdByUsername,
      date: row.date,
      description: (row.description || '').trim(),
      distribution: (row.distribution || '').trim() || null,
      exp: (row.exp || '').trim() || null,
      batch_no: (row.batch_no || '').trim() || null,
      notes: (row.notes || '').trim() || null,
      in_qty: inQty,
      out_qty: outQty,
      unit_price: unitPrice,
      total_price: qty * unitPrice,
      updated_at: now,
      deleted_at: null,
      is_dirty: 1,
    });

    if (inQty > 0 && item.type === 'RAW_MATERIAL' && unitPrice > 0 && unitPrice !== Number(item.latest_price || 0)) {
      itemsToUpdate.set(item.uuid, { ...item, latest_price: unitPrice, updated_at: now, is_dirty: 1 });
    }
  }

  await commitAtomic({
    transactions: transToSave,
    items: Array.from(itemsToUpdate.values()),
  });

  return transToSave.length;
}

export async function softDeleteTransactions(uuids) {
  if (!uuids || uuids.length === 0) return;
  const transactions = await getAll('transactions');
  const targetSet = new Set(uuids);
  const now = nowIso();

  const updated = transactions
    .filter((tr) => targetSet.has(tr.uuid) && !tr.deleted_at)
    .map((tr) => ({ ...tr, deleted_at: now, updated_at: now, is_dirty: 1 }));

  await putMany('transactions', updated);
}

export async function getBulkGroups({ direction = 'ALL', type = 'ALL' } = {}) {
  const [items, transactions] = await Promise.all([getAll('items'), getAll('transactions')]);
  const itemMap = new Map(items.map((it) => [it.uuid, it]));
  const groupsMap = new Map();

  for (const tr of transactions) {
    if (tr.deleted_at || !tr.bulk_group_uuid) continue;
    const item = itemMap.get(tr.item_uuid);
    const itemType = item?.type || 'FINISHED_GOODS';
    const isIn = Number(tr.in_qty) > 0;
    const dir = isIn ? 'IN' : 'OUT';

    if (direction !== 'ALL' && dir !== direction) continue;
    if (type !== 'ALL' && itemType !== type) continue;

    let grp = groupsMap.get(tr.bulk_group_uuid);
    if (!grp) {
      grp = {
        bulk_group_uuid: tr.bulk_group_uuid,
        date: tr.date || '',
        direction: dir,
        item_type: itemType,
        description: tr.description || '',
        distribution: tr.distribution || '',
        item_count: 0,
        total_value: 0,
        created_by_username: tr.created_by_username || null,
        updated_at: tr.updated_at || '',
      };
      groupsMap.set(tr.bulk_group_uuid, grp);
    }

    grp.item_count += 1;
    if (itemType === 'RAW_MATERIAL') {
      grp.total_value += Number(tr.total_price) || 0;
    }
    if ((tr.updated_at || '') > grp.updated_at) {
      grp.updated_at = tr.updated_at || '';
    }
    if (!grp.created_by_username && tr.created_by_username) {
      grp.created_by_username = tr.created_by_username;
    }
  }

  return Array.from(groupsMap.values()).sort((a, b) => {
    const dateCmp = (b.date || '').localeCompare(a.date || '');
    if (dateCmp !== 0) return dateCmp;
    return (b.updated_at || '').localeCompare(a.updated_at || '');
  });
}

export async function getBulkGroupTransactions(bulkGroupUuid) {
  if (!bulkGroupUuid) return [];
  const [items, transactions] = await Promise.all([
    getAll('items'),
    getByIndex('transactions', 'bulk_group_uuid', bulkGroupUuid),
  ]);
  const itemMap = new Map(items.map((it) => [it.uuid, it]));

  return transactions
    .filter((tr) => !tr.deleted_at)
    .map((tr) => {
      const item = itemMap.get(tr.item_uuid);
      return {
        ...tr,
        item_name: item?.name || '(Barang tidak ditemukan)',
        item_code: item?.code || null,
        item_unit: item?.unit || null,
        item_type: item?.type || 'FINISHED_GOODS',
      };
    })
    .sort((a, b) => (a.item_name || '').localeCompare(b.item_name || '', 'id'));
}

export async function softDeleteBulkGroup(bulkGroupUuid) {
  if (!bulkGroupUuid) return 0;
  const transactions = await getByIndex('transactions', 'bulk_group_uuid', bulkGroupUuid);
  const now = nowIso();
  const updated = transactions
    .filter((tr) => !tr.deleted_at)
    .map((tr) => ({ ...tr, deleted_at: now, updated_at: now, is_dirty: 1 }));

  if (updated.length > 0) {
    await commitAtomic({ transactions: updated });
  }
  return updated.length;
}

export async function updateBulkGroup(
  bulkGroupUuid,
  { date, description, distribution = '', rows = [], removedUuids = [] } = {}
) {
  if (!bulkGroupUuid) throw new Error('Rombongan tidak valid.');
  const validRows = rows.filter((r) => r.item_uuid && Number(r.qty) > 0);
  if (validRows.length === 0) {
    throw new Error('Minimal 1 barang wajib diisi. Gunakan Hapus Rombongan jika ingin membatalkan seluruh nota.');
  }

  const [items, groupTrans, sessionInfo] = await Promise.all([
    getAll('items'),
    getByIndex('transactions', 'bulk_group_uuid', bulkGroupUuid),
    getMeta('session_info'),
  ]);
  const itemMap = new Map(items.map((it) => [it.uuid, it]));
  const existingMap = new Map(groupTrans.map((tr) => [tr.uuid, tr]));
  const now = nowIso();
  const defaultUsername = sessionInfo?.username || null;
  const cleanDesc = (description || '').trim();
  const cleanDist = (distribution || '').trim() || null;

  const toWrite = [];
  const removedSet = new Set(removedUuids || []);

  // 1. Soft-delete baris yang dihapus dari rombongan
  for (const uuid of removedSet) {
    const existing = existingMap.get(uuid);
    if (existing && !existing.deleted_at) {
      toWrite.push({
        ...existing,
        deleted_at: now,
        updated_at: now,
        is_dirty: 1,
      });
    }
  }

  // 2. Update baris existing & tambah baris baru dalam 1 transaksi atomik
  //    Aturan harga v3: edit tidak mengubah items.latest_price secara retroaktif
  for (const r of validRows) {
    const item = itemMap.get(r.item_uuid);
    if (!item) continue;
    const isRaw = item.type === 'RAW_MATERIAL';
    const existing = r.uuid ? existingMap.get(r.uuid) : null;
    const qty = Number(r.qty) || 0;
    const isIn = r.direction ? r.direction === 'IN' : existing ? Number(existing.in_qty) > 0 : true;
    const unitPrice = isRaw
      ? Number(r.unit_price ?? existing?.unit_price ?? item.latest_price ?? 0) || 0
      : 0;

    toWrite.push({
      uuid: existing ? existing.uuid : newUuid(),
      item_uuid: item.uuid,
      bulk_group_uuid: bulkGroupUuid,
      created_by_username: existing ? existing.created_by_username ?? null : defaultUsername,
      date,
      description: cleanDesc,
      distribution: isRaw ? null : cleanDist,
      exp: isRaw ? (r.exp || '').trim() || null : null,
      batch_no: (r.batch_no || '').trim() || null,
      notes: (r.notes || '').trim() || null,
      in_qty: isIn ? qty : 0,
      out_qty: isIn ? 0 : qty,
      unit_price: unitPrice,
      total_price: qty * unitPrice,
      updated_at: now,
      deleted_at: null,
      is_dirty: 1,
    });
  }

  if (toWrite.length > 0) {
    await commitAtomic({ transactions: toWrite });
  }
  return validRows.length;
}

export async function getSummaryMetrics(yearMonth) {
  const [items, transactions] = await Promise.all([getAll('items'), getAll('transactions')]);
  const activeItems = items.filter((it) => !it.deleted_at);
  const itemMap = new Map(activeItems.map((it) => [it.uuid, it]));
  const balanceMap = new Map();

  let monthTransCount = 0;
  let monthRawExpense = 0;

  for (const tr of transactions) {
    if (tr.deleted_at) continue;
    const prev = balanceMap.get(tr.item_uuid) || 0;
    balanceMap.set(tr.item_uuid, prev + (Number(tr.in_qty) || 0) - (Number(tr.out_qty) || 0));

    if ((tr.date || '').startsWith(yearMonth)) {
      monthTransCount++;
      const item = itemMap.get(tr.item_uuid);
      if (item && item.type === 'RAW_MATERIAL' && (Number(tr.out_qty) || 0) > 0) {
        monthRawExpense += Number(tr.total_price) || 0;
      }
    }
  }

  const lowStockItems = activeItems
    .map((it) => ({ ...it, balance: balanceMap.get(it.uuid) || 0 }))
    .filter((it) => it.balance <= 0)
    .sort((a, b) => a.balance - b.balance);

  return {
    totalFinished: activeItems.filter((it) => it.type === 'FINISHED_GOODS').length,
    totalRaw: activeItems.filter((it) => it.type === 'RAW_MATERIAL').length,
    lowStockItems,
    monthTransCount,
    monthRawExpense,
  };
}

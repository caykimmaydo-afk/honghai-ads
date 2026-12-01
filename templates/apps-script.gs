/**
 * Hồng Hải – cổng ghi/đọc Google Sheet khách hàng cho web Ads Studio.
 * Cài đặt (làm 1 lần, chủ trang):
 * 1. Mở Google Sheet khách hàng → Tiện ích mở rộng → Apps Script → xoá hết, dán file này.
 * 2. Đổi KEY bên dưới thành một chuỗi dài bất kỳ (vd 30 ký tự lộn xộn). Lưu.
 * 3. Triển khai → Tùy chọn triển khai mới → Loại: Ứng dụng web → Thực thi với tư cách: Tôi
 *    → Ai có quyền truy cập: Bất kỳ ai → Triển khai → cho phép quyền → copy URL ứng dụng web.
 * 4. Dán URL vào GitHub Secret SHEET_API_URL, chuỗi KEY vào SHEET_API_KEY.
 * Ngân sách: để các khối "TUẦN : 30/11 - 6/12" (mẫu trong templates/ngan-sach-mau.csv) ở BẤT KỲ trang tính nào khác trang 'Khách hàng'.
 *   Web tự đọc, so với số chi thật trên Meta, và tự điền dòng "THỰC TẾ CHẠY" của từng tuần.
 * Không ai đọc/ghi được nếu không có KEY. KEY chỉ nằm trong bản đã mã hoá của người được cấp quyền.
 */
const KEY = 'DOI-CHUOI-NAY-THANH-MA-BI-MAT-DAI';
const SHEET = 'Khách hàng';
const H = ['ID', 'Ngày nhận', 'Tên khách', 'SĐT', 'Mã video', 'Loại khách', 'Khu vực', 'Vấn đề khách',
  'Trạng thái', 'Doanh thu', 'Lý do rớt', 'Ghi chú', 'Người nhập', 'Cập nhật lúc'];
const FIELD = { id: 'ID', date: 'Ngày nhận', name: 'Tên khách', phone: 'SĐT', vid: 'Mã video', type: 'Loại khách',
  region: 'Khu vực', pain: 'Vấn đề khách', status: 'Trạng thái', revenue: 'Doanh thu', reason: 'Lý do rớt',
  note: 'Ghi chú', by: 'Người nhập', at: 'Cập nhật lúc' };
const TZ = 'Asia/Ho_Chi_Minh';
const BUDGET_SHEET = 'ĐO LƯỜNG BUDGET'; // trang ngân sách tuần; không có thì dò mọi trang

function sheet_() {
  const ss = SpreadsheetApp.getActive();
  let s = ss.getSheetByName(SHEET);
  if (!s) s = ss.insertSheet(SHEET); // tạo trang mới, không đụng trang ngân sách
  if (s.getLastRow() === 0) s.appendRow(H);
  const head = s.getRange(1, 1, 1, s.getLastColumn()).getValues()[0].map(String);
  H.forEach(h => { if (head.indexOf(h) < 0) { s.getRange(1, head.length + 1).setValue(h); head.push(h); } });
  s.getRange('A:A').setNumberFormat('@'); 
  return { s, head };
}
const out_ = o => ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
const fmt_ = v => v instanceof Date ? Utilities.formatDate(v, TZ, 'dd/MM/yyyy') : String(v === null ? '' : v);

function read_() {
  const { s, head } = sheet_();
  const n = s.getLastRow();
  if (n < 2) return [];
  const vals = s.getRange(2, 1, n - 1, head.length).getValues();
  const idc = head.indexOf('ID');
  const rows = [];
  vals.forEach((r, i) => {
    if (!r.some(x => x !== '')) return;
    if (!r[idc]) { r[idc] = Utilities.getUuid().slice(0, 8); s.getRange(i + 2, idc + 1).setValue(r[idc]); }
    const o = {}; head.forEach((h, j) => o[h] = fmt_(r[j])); rows.push(o);
  });
  return rows;
}

// ---------- Ngân sách theo tuần (đúng mẫu bảng của chủ xưởng) ----------
const num_ = s => { const t = String(s).trim(); if (!/^[\d.,\s]+(đ|vnđ|vnd|k)?$/i.test(t)) return 0; return (Number(t.replace(/[^\d]/g, '')) || 0) * (/k$/i.test(t) ? 1000 : 1); };
const first_ = row => String(row.find(x => String(x).trim()) || '').trim();

function readBudget_() {
  const out = [];
  const ss = SpreadsheetApp.getActive(), only = ss.getSheetByName(BUDGET_SHEET);
  (only ? [only] : ss.getSheets()).forEach(sh => {
    if (sh.getName() === SHEET) return;
    const v = sh.getDataRange().getDisplayValues();
    for (let i = 0; i < v.length; i++) {
      const title = first_(v[i]);
      if (!/^TU[ẦA]N\b/i.test(title)) continue;
      let h = i + 1; while (h < v.length && !v[h].some(x => /t[êe]n camp/i.test(x))) h++;
      if (h >= v.length) continue;
      const hdr = v[h].map(x => String(x).trim()), sub = (v[h + 1] || []).map(x => String(x).trim());
      const col = re => { let k = hdr.findIndex(x => re.test(x)); if (k < 0) k = sub.findIndex(x => re.test(x)); return k; };
      const days = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'CN'].map(d => col(new RegExp('^' + d + '$', 'i')));
      const cDang = col(/^d[ạa]ng$/i), cHT = col(/h[ìi]nh th[ứu]c/i), cTot = col(/t[ổo]ng chi ph[íi]/i);
      const cSt = cHT >= 0 && cHT + 1 < cTot ? cHT + 1 : -1;
      let r = sub.some(x => /h[ìi]nh th[ứu]c|t[ổo]ng chi/i.test(x)) ? h + 2 : h + 1;
      const rows = []; let act = 0;
      for (; r < v.length; r++) {
        const a0 = String(v[r][0]).trim(), f = first_(v[r]);
        if (/^TU[ẦA]N\b/i.test(f)) { r--; break; }
        if (/th[ựu]c t[ếe] ch[ạa]y/i.test(f)) { act = r + 1; break; }
        if (!a0 || /^t[ổo]ng\b/i.test(a0)) continue;
        const lines = a0.split(/\n/).map(x => x.trim()).filter(Boolean);
        rows.push({ name: lines[0] || a0, id: lines.find(x => /^\d{12,}$/.test(x)) || '',
          code: (lines.slice(1).find(x => /^[A-Za-z]{1,3}\d{1,3}$/.test(x)) || '').toUpperCase(),
          link: v[r].find(x => /facebook\.com|fb\.watch/.test(x)) || '',
          dang: cDang >= 0 ? v[r][cDang] : '', hinhthuc: cHT >= 0 ? v[r][cHT] : '', status: cSt >= 0 ? v[r][cSt] : '',
          days: days.map(k => k >= 0 ? num_(v[r][k]) : 0), notes: days.map(k => k >= 0 && !num_(v[r][k]) ? String(v[r][k]).trim() : '') });
      }
      out.push({ sheet: sh.getName(), title, actRow: act, actCol: days[0] >= 0 ? days[0] + 1 : 0, dayCols: days.map(k => k + 1), rows });
      i = r;
    }
  });
  return out;
}

// Ghi số chi thật vào dòng "THỰC TẾ CHẠY": ô gộp thì ghi tổng tuần, không gộp thì ghi từng ngày
function writeActual_(w) {
  const sh = SpreadsheetApp.getActive().getSheetByName(w.sheet);
  if (!sh || !w.actRow || !w.actCol) return 'bỏ qua';
  const c = sh.getRange(w.actRow, w.actCol);
  if (c.isPartOfMerge()) { c.getMergedRanges()[0].getCell(1, 1).setValue(w.total).setNumberFormat('#,##0 "đ"'); return 'tổng'; }
  (w.dayCols || []).forEach((col, i) => { if (col > 0) sh.getRange(w.actRow, col).setValue(w.days[i]).setNumberFormat('#,##0 "đ"'); });
  return 'từng ngày';
}

function doGet(e) {
  if ((e.parameter.key || '') !== KEY) return out_({ error: 'Sai mã' });
  if (e.parameter.type === 'budget') return out_({ weeks: readBudget_() });
  return out_({ rows: read_() });
}

function doPost(e) {
  let b; try { b = JSON.parse(e.postData.contents); } catch (x) { return out_({ error: 'Dữ liệu lỗi' }); }
  if (b.key !== KEY) return out_({ error: 'Sai mã' });
  const lock = LockService.getScriptLock(); lock.waitLock(15000);
  try {
    const { s, head } = sheet_();
    const now = Utilities.formatDate(new Date(), TZ, 'dd/MM/yyyy HH:mm');
    const r = b.row || {};
    r.at = now; r.by = String(b.by || '').slice(0, 60);
    const cell = (k, v) => k === 'phone' ? "'" + String(v).replace(/[^\d+]/g, '') : k === 'revenue' ? (Number(String(v).replace(/[^\d]/g, '')) || '') : String(v).slice(0, 500);
    if (b.action === 'actual') return out_({ ok: true, done: (b.weeks || []).map(writeActual_) });
    if (b.action === 'add') {
      r.id = Utilities.getUuid().slice(0, 8);
      s.appendRow(head.map(h => { const k = Object.keys(FIELD).find(f => FIELD[f] === h); return k && r[k] !== undefined ? cell(k, r[k]) : ''; }));
      return out_({ ok: true, id: r.id });
    }
    if (b.action === 'update') {
      const idc = head.indexOf('ID'), n = s.getLastRow();
      const ids = n > 1 ? s.getRange(2, idc + 1, n - 1, 1).getValues().map(x => String(x[0])) : [];
      const i = ids.indexOf(String(r.id));
      if (i < 0) return out_({ error: 'Không tìm thấy khách' });
      Object.keys(r).forEach(k => { if (k === 'id' || !FIELD[k]) return; const c = head.indexOf(FIELD[k]); if (c >= 0) s.getRange(i + 2, c + 1).setValue(cell(k, r[k])); });
      return out_({ ok: true });
    }
    return out_({ error: 'Lệnh không hợp lệ' });
  } finally { lock.releaseLock(); }
}

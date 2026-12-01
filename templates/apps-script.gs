/**
 * Hồng Hải – cổng ghi/đọc Google Sheet khách hàng cho web Ads Studio.
 * Cài đặt (làm 1 lần, chủ trang):
 * 1. Mở Google Sheet khách hàng → Tiện ích mở rộng → Apps Script → xoá hết, dán file này.
 * 2. Đổi KEY bên dưới thành một chuỗi dài bất kỳ (vd 30 ký tự lộn xộn). Lưu.
 * 3. Triển khai → Tùy chọn triển khai mới → Loại: Ứng dụng web → Thực thi với tư cách: Tôi
 *    → Ai có quyền truy cập: Bất kỳ ai → Triển khai → cho phép quyền → copy URL ứng dụng web.
 * 4. Dán URL vào GitHub Secret SHEET_API_URL, chuỗi KEY vào SHEET_API_KEY.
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

function sheet_() {
  const ss = SpreadsheetApp.getActive();
  let s = ss.getSheetByName(SHEET);
  if (!s) { s = ss.getSheets()[0]; s.setName(SHEET); }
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

function doGet(e) {
  if ((e.parameter.key || '') !== KEY) return out_({ error: 'Sai mã' });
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

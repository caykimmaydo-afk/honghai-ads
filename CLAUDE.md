# Hồng Hải PE – Web đo lường quảng cáo Meta

## Mục đích
Một web có mật khẩu cho chủ xưởng Hồng Hải PE (túi bầu ươm cây) xem:
1. Số liệu Meta Ads theo từng video/quảng cáo, từng ngày (chi, hiển thị, hook, giữ chân, CTR, tin nhắn, lead).
2. Khách hàng sau khi để lại SĐT: sale gọi chưa, báo giá, chốt, doanh thu, lý do rớt — lấy từ Google Sheet sale ghi.
3. Ngân sách tháng theo video (kế hoạch vs thực chi).
4. Chấm điểm từng video (5 chặng) + đề xuất nội dung video tiếp theo từ vấn đề khách đã nói (kaizen).

Người dùng không rành code: giải thích tiếng Việt đơn giản, mỗi lần chỉ nhờ một việc, cho xem trước rồi mới đưa lên.

## Cấu trúc
- **Repo công khai** (GitHub Pages miễn phí). `config/plan.json` và `config/videos.json` KHÔNG commit (gitignore): nội dung nằm trong Secrets `PLAN_JSON`, `VIDEOS_JSON`; `build_data.cfg()` đọc env trước, file local sau. Sửa xong thì mã hoá bằng public key của repo và cài lại Secret.
- `config/videos.json` – danh mục video: mã (V01…), tên, pha (Bán/Tìm hiểu), góc, vấn đề khách, ưu đãi, link.
- `config/plan.json` – mục tiêu (giá/SĐT, tỷ lệ chốt, ngưỡng) + các đợt ngân sách (`dot`: tuần test 2–5/12 1,2tr; tháng 1/2027 6tr), mỗi đợt có dòng theo video với từ/đến ngày.
- `config/videos.json` – V01–V05 là bài đăng Facebook; V06–V10 là video chạy ads, có nhận xét nội dung (hook, cta, mạnh/yếu/sửa).
- `config/viewers.json` – danh sách người xem/người điền đã duyệt (chủ trang dán từ tab Người xem).
- `scripts/build_data.py` – gọi Meta API (BM/tài khoản/camp/adset→fanpage, insights level=ad theo ngày, 120 ngày), đọc khách từ Apps Script (hoặc CSV), mã hoá → `site/data/`.
- `scripts/crypto_util.py` – mỗi phần dữ liệu (index, từng tài khoản QC, crm) có khoá riêng = HKDF(DATA_KEY, tên). Mỗi người có chùm khoá trong `keyring.json`, bọc bằng PBKDF2(mật khẩu) 250k vòng. Chủ trang: build từ WEB_PASSWORD. Người xem/điền: `config/viewers.json`, do web tạo khi chủ trang duyệt (có bản `adm` để sửa quyền sau).
- `templates/apps-script.gs` – cổng đọc/ghi Google Sheet khách (doGet list, doPost add/update), khoá bằng KEY. URL+KEY nằm trong chùm khoá (`fill`) của chủ trang và người điền.
- Ngân sách tuần: chủ xưởng tự lên trong Google Sheet theo khối “TUẦN : d/m - d/m” (mẫu `templates/ngan-sach-mau.csv`). Apps Script `doGet?type=budget` đọc mọi trang trừ `Khách hàng`; `build_data.sync_budget` khớp dòng ↔ camp (ID camp > mã V06/CD10 > tên), lưu vào `crm.budget`, và POST `action=actual` để ghi dòng THỰC TẾ CHẠY (ô gộp → tổng tuần, không gộp → từng ngày). Web tab Ngân sách: có `crm.budget` thì hiện lưới tuần, không thì hiện đợt trong PLAN_JSON.
- `scripts/make_demo.py` – số liệu MẪU (chỉ V01–V05 + ngân sách mẫu, không dùng kế hoạch thật). Chủ trang: tên trống / `honghai-demo`. Người điền: `sale` / `sale12345`. Workflow tự dùng bản mẫu khi thiếu META_TOKEN/WEB_PASSWORD/DATA_KEY.
- `site/index.html` – toàn bộ web, bố cục theo Evelyn Ads Studio. Tab (hash): #bao-cao, #dashboard, #video, #khach-hang, #nhap, #ngan-sach, #camp, #users.
- `.github/workflows/update.yml` – chạy mỗi 2 giờ và khi sửa config, build và deploy Pages. `site/data/` không commit.

## Quy ước
- Tên camp trên Meta theo chuẩn chủ xưởng: `HH_V1_MESS_...` → mã video V1 (lấy từ tên QC hoặc tên camp). Kiểu cũ `V06 | ...` vẫn nhận. Không có mã → "KHAC". Sheet thật: Google Sheet “[HỒNG HẢI PE_NgocNH] Quản lý Nội dung Social” (id 1SJIcdDkoaeGe7qP-UV0Fh-MMiRnhTTloRQEZbtaNW4I), trang `ĐO LƯỜNG BUDGET`.
- Sheet khách: cột theo `templates/khach-hang-mau.csv`. Trạng thái chỉ dùng: Mới, Đã gọi, Gửi mẫu, Báo giá, Chốt, Rớt.
- Secrets: META_TOKEN, WEB_PASSWORD, DATA_KEY, PLAN_JSON, VIDEOS_JSON, SHEET_API_URL, SHEET_API_KEY (LEADS_CSV_URL tuỳ chọn). Variables tuỳ chọn: META_ACCOUNT_IDS, DAYS.
- Repo: caykimmaydo-afk/honghai-ads. Web: https://caykimmaydo-afk.github.io/honghai-ads/
- Vai: chủ trang (mọi thứ), người xem (tài khoản QC được tick, có/không khách hàng), người điền (+ nhập/cập nhật khách), quyền ra lệnh camp riêng.
- Không bao giờ ghi token, mật khẩu, SĐT khách vào code hay commit.
- Logic chấm điểm nằm ở hàm `verdict()` trong index.html; ngưỡng lấy từ `plan.json > muc_tieu`.
- Hook gợi ý theo vấn đề nằm ở hằng `HOOK`, xử lý lý do rớt ở `OBJ` – sửa khi có video/insight mới.

## Việc để sau (khi bản cơ bản chạy ổn)
Cảnh báo Zalo/Telegram khi khách "Mới" quá 1 ngày, báo cáo sếp hằng tuần, đọc lead form trực tiếp từ Meta (quyền leads_retrieval).

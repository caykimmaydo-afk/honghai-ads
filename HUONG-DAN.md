# Đưa web lên mạng – 7 việc chủ trang cần làm

Làm lần lượt. Kẹt bước nào thì mở Claude Code trong thư mục này và gõ: "Đọc CLAUDE.md, tôi đang kẹt ở bước X".

1. ~~Tạo repo GitHub~~ – **đã xong**: github.com/caykimmaydo-afk/honghai-ads
2. ~~Bật GitHub Pages~~ – **đã xong**: https://caykimmaydo-afk.github.io/honghai-ads/
3. **Lấy mã Meta (token)**: developers.facebook.com → tạo app loại Business → Graph API Explorer → chọn quyền `ads_read` (thêm `ads_management` nếu muốn bật/tắt camp từ web) → Generate → (i) → "Open in Access Token Tool" → **Extend** (60 ngày).
4. **Google Sheet khách hàng + cổng ghi** (để người điền nhập khách trên web):
   - Tạo Google Sheet mới, đặt tên trang tính là `Khách hàng` (hoặc nhập file `templates/khach-hang-mau.csv`).
   - Tiện ích mở rộng → Apps Script → dán toàn bộ `templates/apps-script.gs` → đổi dòng `KEY` thành chuỗi bí mật dài → Lưu.
   - Triển khai → Tùy chọn triển khai mới → Ứng dụng web → Thực thi: **Tôi** → Ai có quyền: **Bất kỳ ai** → Triển khai → cho phép → copy **URL ứng dụng web**.
   - Sheet KHÔNG cần công bố lên web, không cần chia sẻ cho ai.
   - **Ngân sách tuần**: dùng luôn Google Sheet ngân sách chị đang có (mỗi tuần một khối “TUẦN : 30/11 - 6/12” … “THỰC TẾ CHẠY”), dán Apps Script vào CHÍNH sheet đó. Script tự tạo thêm trang `Khách hàng`, không đụng trang ngân sách. Chưa có sheet thì nhập `templates/ngan-sach-mau.csv`.
   - Web đọc trang **ĐO LƯỜNG BUDGET** (đổi tên trang thì sửa dòng `BUDGET_SHEET` trong Apps Script). Tên camp trong sheet phải giống tên camp trên Meta; muốn chắc hơn thì xuống dòng trong ô Tên camp dán ID camp. Web tự điền dòng THỰC TẾ CHẠY mỗi 2 giờ.
5. **Dán bí mật vào GitHub** (không dán vào chat): repo → Settings → Secrets and variables → Actions → New repository secret:
   - `META_TOKEN` = mã ở bước 3
   - `WEB_PASSWORD` = mật khẩu chủ trang (đăng nhập: để trống tên hoặc gõ `admin`)
   - `DATA_KEY` – **đã cài sẵn**, không cần làm. Đừng xoá (xoá/đổi thì mọi người xem/người điền phải duyệt lại)
   - `PLAN_JSON`, `VIDEOS_JSON` – **đã cài sẵn** (ngân sách và nhận xét video, để trong Secrets cho người ngoài không đọc được)
   - `SHEET_API_URL` = URL ứng dụng web ở bước 4
   - `SHEET_API_KEY` = chuỗi KEY ở bước 4
6. **Chạy thử**: tab Actions → "Cap nhat so lieu ads" → Run workflow. Xong mở `https://<tên-github>.github.io/honghai-ads/`, đăng nhập chủ trang, đối chiếu chi tiêu 1 ngày với Ads Manager.
7. **Thêm người xem / người điền**:
   - Người đó mở web → **Đăng ký** → gửi bạn mã `HH1-…` qua Zalo.
   - Bạn đăng nhập → tab **Người xem** → dán mã → tick quyền (tài khoản QC nào, có xem khách hàng không, **Người điền** = được nhập & cập nhật khách, có được ra lệnh camp không) → **Duyệt**.
   - Bấm **Copy danh sách** → **Mở GitHub** → xoá nội dung cũ của `config/viewers.json`, dán vào → **Commit changes**. Khoảng 2 phút sau họ đăng nhập được.

## Đặt tên camp (bắt buộc)
Đặt tên camp trên Meta **giống hệt** tên trong trang ĐO LƯỜNG BUDGET, ví dụ `HH_V1_MESS_GIA-MOI-CAI-TUI`. Web lấy mã video từ phần `_V1_` (V1 = giá mỗi cái túi, V2 = 3 lỗi túi bầu, V3 = 50 mẫu thử, V4 = xưởng Củ Chi, V5 = cao su bầu ươm) và khớp ngân sách theo tên camp. Sale ghi cùng mã (V1…V5) vào cột “Mã video” khi nhập khách.

## Sửa ngân sách hoặc thêm video mới
**Ngân sách hằng tuần: sửa thẳng trong Google Sheet** (bước 4) – web tự đọc lại. Mục tiêu (giá/SĐT, tỷ lệ chốt) và danh mục + nhận xét video nằm trong Secrets `PLAN_JSON`, `VIDEOS_JSON`. Muốn sửa 2 cái này: mở Claude, gửi file `config/plan.json` / `config/videos.json` trong bản zip, nói cần đổi gì – Claude sửa và cài lại Secret. Hoặc tự dán nội dung mới vào Secret đó (Settings → Secrets and variables → Actions → bấm vào tên → Update).

## Lưu ý bảo mật
- Số liệu quảng cáo, khách hàng, ngân sách đều đã mã hoá; người ngoài xem repo chỉ thấy code.
- Xoá quyền một người trên web chỉ chặn được dữ liệu mới nếu đổi `DATA_KEY`; người đó có thể còn giữ bản đã tải. Với người nghỉ việc: đổi `DATA_KEY` rồi duyệt lại những người còn lại.
- Token Meta hết hạn sau ~60 ngày: làm lại bước 3, dán đè vào `META_TOKEN`.

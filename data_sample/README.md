# Dữ liệu NEO thật đã lưu — ảnh chụp ngày 23/11/2026

liquidity_sample.db.gz chứa bản sao nguyên vẹn SQLite do người thực hiện cung cấp,
không dựng số liệu. Chứa 20.669 bản WebSocket, 7 ảnh chụp REST, schema và nhật ký.
Đây là dữ liệu lịch sử để người chấm tái hiện sản phẩm, đã chốt phạm vi dữ liệu
của đồ án, không thu thêm sau ngày 23/11. Không chứa token/mật khẩu đăng nhập trong cấu trúc lưu.

| Ngày UTC+7 | Bản WebSocket | Phút có quan sát mỗi mã trong [11:05,11:25) |
| --- | ---: | --- |
| 17/11/2026 | 5.256 | 20/20 cho cả 5 mã |
| 18/11/2026 | 2.995 | 20/20 cho cả 5 mã |
| 19/11/2026 | 4.184 | 20/20 cho cả 5 mã |
| 20/11/2026 | 4.998 | 20/20 cho cả 5 mã |
| 23/11/2026 | 3.236 | ACB/VPB/STB 15/20; MBB/TCB 16/20 |

Ngày 23/11 không có bản tin lưu giữa 11:08:01.534734 và 11:13:42.516399,
khoảng 340,982 giây. Không điền tiếp hoặc tải bù. ACB/VPB/STB thiếu các phút
11:08–11:12; MBB/TCB thiếu 11:09–11:12 trong khung so sánh.
Ngày 18/11 kết thúc với lỗi ngắt kết nối gần cuối nhưng khung 11:05–11:25 vẫn
có quan sát mỗi phút cho từng mã. Ngày 17/11 có thêm lần thu ngoài khung, nên
phải dùng cùng khung khi so sánh giữa ngày, không so trực tiếp tổng cả ngày.

qualite_1105_1125.csv là bảng 25 hàng ngày/mã tính từ ảnh chụp này bằng
analytics.daily_summary. Tỷ lệ mẫu phút đủ chỉ số không thay tỷ lệ phút có
dữ liệu trong cả khung. metadata.json ghi số lượng và SHA-256 file SQLite.

## Mở dữ liệu

Từ thư mục gốc chạy Python prepare_sample.py rồi mở upgrade_v2/app.py bằng
Streamlit. Chọn Dữ liệu NEO trên máy, nguồn WebSocket. Chỉ dùng source REST
khi muốn xem ảnh chụp HTTP; ngày thu được lọc riêng theo nguồn.

Không sửa trực tiếp ảnh chụp trong data_sample. Bộ thu ghi vào data/liquidity.db
mặc định, là bản làm việc riêng sau bước chuẩn bị. Giữ nguyên nguồn gốc và
khoảng thiếu khi cập nhật dữ liệu hoặc trình bày kết quả.

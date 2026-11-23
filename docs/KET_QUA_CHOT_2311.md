# Phạm vi dữ liệu chốt và cách dùng kết quả

Ngày chốt: **23/11/2026**. Không thu thêm ngày 24/11; không xóa ngày thiếu và
không điền bù. Đây là quyết định phạm vi đồ án, không phải bằng chứng rằng dữ
liệu đủ cho mọi kết luận tài chính. Chỉ mô tả các khoảng đã quan sát.

## 1. Số lượng và chất lượng

| Ngày | Bản WebSocket cả ngày | Phút có quan sát trong [11:05,11:25) |
| --- | ---: | --- |
| 17/11 | 5.256 | Mỗi mã 20/20 |
| 18/11 | 2.995 | Mỗi mã 20/20 |
| 19/11 | 4.184 | Mỗi mã 20/20 |
| 20/11 | 4.998 | Mỗi mã 20/20 |
| 23/11 | 3.236 | ACB/VPB/STB 15/20; MBB/TCB 16/20 |
| Tổng | 20.669 | 477 mẫu phút/mã thực có trên 500 ô phút/mã của khung |

Có thêm 7 ảnh chụp REST. Tổng trong khung so sánh là 12.840 bản WebSocket,
chuẩn hóa thành 477 bản cuối phút/mã. 95,4% ô phút/mã có quan sát không đồng
nghĩa nhận đủ 95,4% sự kiện thị trường. Mẫu là 5 ngày, không phải 5 phiên
đầy đủ từ mở cửa đến đóng cửa.

Ngày 23/11 không có bản tin lưu giữa 11:08:01.534734 và 11:13:42.516399,
khoảng 5 phút 41 giây. MBB/TCB còn có bản lúc 11:08 nên thiếu bốn phút hoàn
toàn; các mã còn lại thiếu năm phút. Ngày 18/11 có lỗi cuối lần chạy nhưng
không mất phút quan sát trong khung chung. Ngày 17/11 có lần chạy ngoài khung;
không dùng tổng bản tin cả ngày để so sánh cường độ giao dịch giữa các ngày.

## 2. Kiểm chứng tự động trên dữ liệu thật đã lưu

Chạy từ thư mục gốc:

```powershell
.\.venv\Scripts\python.exe verify_data.py
```

Mặc định kiểm tra snapshot nén đi kèm, không gọi API và không dùng dữ liệu
mô phỏng. Giải nén vào thư mục tạm, SQLite chỉ đọc, kiểm tra hash trước/sau.
Giải mã lại raw packet bằng schema đã lưu và so sánh JSON. Đối chiếu các chỉ
số và mô phỏng hai chiều, khối lượng 100.000 CP, bằng phép tính Decimal riêng
từ trường giá/lượng gốc. Kiểm tra này dành cho snapshot có trường số hợp lệ;
không thay bộ test riêng cho dữ liệu ATO/ATC, thiếu hoặc sai kiểu.

Kết quả lần kiểm tra nằm trong results/kiem_chung_du_lieu.json. Có 41.338 phép
mô phỏng được đối chiếu (hai chiều trên 20.669 bản), không phải 41.338 lệnh
thật. Kiểm tra nhất quán nội bộ không xác nhận đầy đủ mọi sự kiện ở nguồn.

## 3. Các bảng dùng để viết báo cáo

| Tệp trong docs/results | Nội dung | Cách đọc |
| --- | --- | --- |
| tong_hop_ngay.csv | Số bản, thời gian nhận và khoảng không nhận dài nhất cả ngày | Khoảng giữa lần thu hoặc giờ nghỉ cũng tính là khoảng không nhận; không tự quy tất cả thành lỗi mạng |
| thong_ke_25_ngay_ma.csv | 25 hàng ngày/mã; số bản, phút, spread trung vị/P90, độ sâu, lặp nội dung | Chỉ cùng khung [11:05,11:25), không trộn REST |
| do_phu_thoi_gian.csv | Phút có/không có quan sát, tỷ lệ và danh sách phút thiếu | Tách rõ với tỷ lệ mẫu phút đủ trường tính chỉ số |
| mo_phong_100k_theo_phut.csv | 50 hàng ngày/mã/chiều; số phút đủ lượng, một phần hoặc chưa tính được | Mẫu số là phút có quan sát, không tự coi phút thiếu là đủ hoặc không đủ lượng |
| kiem_chung_du_lieu.json | Hash ảnh chụp, số bản và kiểm chứng, nhật ký bộ thu | Giữ làm bằng chứng tái hiện |

Khi viết nhận xét giữa ngày, trình bày bốn ngày có đủ khung trước; ngày 23/11
trình bày như mẫu bị gián đoạn và ghi mẫu số riêng. Không chọn cửa sổ khác
chỉ để che mất kết nối, không nội suy và không xem năm lần thu cùng ngày là
năm phiên. Không dùng số bản tin để kết luận thanh khoản tốt hơn.

## 4. Phần còn lại của hồ sơ

Mã nguồn và dữ liệu đã chốt. Báo cáo và video vẫn cần hoàn thiện: dùng số liệu
ở đây, ảnh từ app hiện hành và log Windows của chính người thực hiện. Bộ
34 kiểm thử và lần kiểm tra dữ liệu trong môi trường Linux không được gọi
là đã chạy trên Windows. Khi bảo vệ cần giải thích công thức, dữ liệu thiếu,
khối lượng bao phủ một phần, lệch thời điểm và giới hạn sổ lệnh tĩnh.

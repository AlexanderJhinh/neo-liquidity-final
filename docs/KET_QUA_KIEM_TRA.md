# Kết quả đối chiếu SQLite NEO ngày 17/11/2026

Nguồn kiểm tra: bản liquidity.db do người thực hiện gửi sau hai lần thu WebSocket. Kiểm tra bằng kết nối chỉ đọc; hash tệp trước và sau kiểm tra không đổi.

## Kết quả dữ liệu

- SQLite integrity_check: ok.
- REST: 7 bản ghi (ACB 3; MBB, TCB, VPB, STB mỗi mã 1). ACB gồm bản cũ ngày 04/11; không gộp thành dữ liệu mới.
- WebSocket: 3.742 bản ghi = 168 + 3.574, khớp hai nhật ký lần chạy.
- Tổng thời gian có bản ghi WebSocket: 11:03:11–11:35:20 UTC+7 ngày 17/11/2026; hai khoảng thu rời nhau, không phải thu liên tục toàn khoảng.
- ACB 308; MBB 1.254; TCB 815; VPB 505; STB 860.
- 3.742 raw packet được giải mã lại bằng bộ đọc nhị phân độc lập theo schema đã lưu: khớp JSON đã lưu, đúng schema ID, không có byte thừa.
- Không thấy JSON hỏng, sai mã, timestamp thiếu múi giờ, thiếu/sai 12 trường giá và lượng ba mức, thứ tự giá sai hoặc giá mua tốt nhất vượt giá bán tốt nhất trong mẫu WebSocket này.
- Timestamp nhận tăng không giảm theo thứ tự lưu. Chưa xác định thứ tự tại nguồn vì bản tin stockInfo không có timestamp sự kiện.
- 570 nội dung giống bản trước của cùng mã, khớp 22 + 548 trong hai lần thu. Đây là trùng nội dung liên tiếp; không đủ cơ sở gọi là lỗi truyền lại. Dữ liệu gốc được giữ.
- Không thấy cờ synthetic trong WebSocket.

## Đối chiếu tài chính

Tính độc lập bằng Decimal cho toàn bộ 3.742 bản ghi: spread, độ sâu, giá trị chào và mất cân bằng khớp hàm finance.py trong sai số số thực. Mô phỏng mua và bán 100.000 cổ phiếu được đối chiếu lại bằng phép quét ba mức: lượng phân bổ, lượng thiếu, giá trị, VWAP và tác động giá đều khớp. Tổng cộng 7.484 kịch bản trên dữ liệu thật được kiểm tra.

### Bản ghi cuối của từng mã

| Mã | Spread (%) | Độ sâu mua (CP) | Độ sâu bán (CP) | Mất cân bằng |
| --- | ---: | ---: | ---: | ---: |
| ACB | 0.245399 | 677,400 | 399,900 | 0.257588 |
| MBB | 0.265604 | 1,142,200 | 313,100 | 0.569711 |
| TCB | 0.236686 | 2,670,600 | 254,200 | 0.826176 |
| VPB | 0.230681 | 520,900 | 171,400 | 0.504839 |
| STB | 0.139567 | 15,600 | 3,200 | 0.659574 |

### Ví dụ MBB khớp ảnh web

- Giá mua tốt nhất: 18.800; giá bán tốt nhất: 18.850 đồng.
- Spread = 50 / 18.825 × 100 = 0,265604%, app làm tròn 0,266%.
- Tổng lượng mua: 1.142.200; tổng lượng bán: 313.100 cổ phiếu.
- Mất cân bằng = (1.142.200 − 313.100) / (1.142.200 + 313.100) = 0,569711, app hiển thị 0,570.
- Giá trị chào mua ba mức: 21.384.160.000 đồng; chào bán: 5.919.315.000 đồng; khớp 21.384,2 và 5.919,3 triệu đồng trên ảnh.
- Bán 100.000 cổ phiếu: phân bổ 3.300 tại 18.800 và 96.700 tại 18.750.
- Giá trị phần được bao phủ: 1.875.165.000 đồng; giá bình quân: 18.751,65 đồng; tác động bất lợi so với 18.800 là 0,257181%.

### Điểm hiển thị đã sửa

STB tại 11:30:20 chỉ có 15.600 cổ phiếu chào mua trong ba mức. Bán 100.000 chỉ bao phủ 15.600 và còn thiếu 84.400; giá bình quân 71.480,7692 đồng chỉ dành cho phần 15.600 này. Mua 100.000 chỉ bao phủ 3.200, còn thiếu 96.800.

Trạng thái cũ ghi đè “Chỉ bao phủ một phần” bằng “Lệch thời điểm so sánh”. Bản analytics.py trong gói giữ cả hai lý do. Điều kiện xếp hạng và các phép tính không đổi: STB vẫn không được xếp hạng khi thiếu lượng hoặc lệch giờ.

## Thống kê mẫu theo phút

Một phút giữ nguyên bản ghi cuối của từng mã; không điền tiếp phút trống. Tất cả mẫu phút có quan sát đều đủ các chỉ số đang kiểm tra. Điều này không có nghĩa đủ dữ liệu cho toàn phiên hay không có bản tin bị mất.

| Mã | Phút có quan sát | Spread trung vị (%) | Spread P90 (%) |
| --- | ---: | ---: | ---: |
| ACB | 31 | 0.245399 | 0.245399 |
| MBB | 33 | 0.265604 | 0.265604 |
| TCB | 33 | 0.236686 | 0.236686 |
| VPB | 28 | 0.230150 | 0.230681 |
| STB | 28 | 0.278940 | 0.418702 |

## Áp dụng bản sửa

1. Giải nén gói này vào thư mục dự án C:\Users\Admin\neo-liquidity; thay tệp upgrade_v2\analytics.py bằng tệp cùng tên trong gói. Có thể sao lưu tệp cũ trước.
2. Nếu Streamlit chưa tự tải lại, dừng bằng Ctrl+C và chạy lại:

```powershell
.\.venv\Scripts\python.exe -m streamlit run upgrade_v2\app.py
```

3. Chọn nguồn WebSocket, ngày 2026-11-17, Bán 100.000, giới hạn lệch 60 giây. STB phải thể hiện cả “Chỉ bao phủ một phần” và “Lệch thời điểm so sánh”.

Kiểm tra bản sửa: 22 kiểm thử tài chính/lưu trữ hiện có đều OK; đối chiếu riêng trên SQLite thật xác nhận hai lý do của STB hiển thị đồng thời, khối lượng, VWAP và hạng còn lại được giữ nguyên. Không chạy lại kiểm thử giao diện đầy đủ cho thay đổi nhãn này.

## Giới hạn kết luận và bước tiếp theo

Đã kiểm chứng tính nhất quán nội bộ từ raw packet đến JSON và các phép tính trên bản dữ liệu gửi lên. Chưa đối chiếu từng thời điểm với bảng giá độc lập, chưa chứng minh đầy đủ tất cả sự kiện thị trường, chưa đo độ trễ nguồn và chưa đánh giá ổn định qua nhiều phiên.

Chỉ có một ngày dữ liệu WebSocket; các thống kê là mô tả mẫu ngắn. Thu thêm các khoảng thời gian tương đương qua nhiều phiên trước khi kết luận về thanh khoản điển hình. Chọn khung quan sát nhất quán và ghi rõ giờ nhận, nguồn, số mẫu cùng các lần ngắt thu. Không cần thêm SSI hay chức năng mới ở bước này.

Nguồn của số liệu: liquidity.db do người thực hiện cung cấp. Các giá trị là quan sát lịch sử, mô phỏng dùng sổ lệnh tĩnh, chưa gồm phí, thuế và quy tắc khớp lệnh thực tế.

SHA-256 bản SQLite được kiểm tra: `600d03d532b38e1c1614cece1edc809dabf0bd80c80544227f6021c28b2e20af`.

# Kiểm tra gói chạy ngày 23/11/2026

## Bản nguồn và thay đổi

- Đầu vào: ZIP tải từ repo AlexanderJhinh/neo-liquidity, commit trong ZIP
  e2f33e809a5d52b4f28377d30d4cf32fef89d9ff.
- Loại __pycache__/.pyc khỏi gói. Bổ sung .gitignore, requirements.txt ở gốc,
  upgrade_v2/.env.example và phụ thuộc tzdata cho cơ sở dữ liệu múi giờ.
- Bổ sung README độc lập, dữ liệu thật đã lưu trong data_sample, metadata,
  bảng chất lượng cùng khung và script prepare_sample.py không ghi đè.
- Thêm giải thích bộ dữ liệu/nguồn ngay trong giao diện; làm rõ màu chữ
  thông báo, định dạng trục spread và kiểu hiển thị bảng giá có chuỗi/số.
- Không thay finance.py, analytics.py, storage.py, collector.py,
  market_wire.py hoặc collect_rest.py so với ZIP đầu vào.
- Tài liệu cũ trong docs giữ làm lịch sử; báo cáo/video cuối chưa chốt.

## Môi trường và kiểm thử

Đã tạo môi trường ảo Python 3.12 trên Linux riêng cho lần kiểm tra này;
cài đầy đủ requirements của ZIP và phụ thuộc tzdata. pip check không báo
phụ thuộc hỏng. Không dùng tài khoản hoặc gọi NEO để kiểm thử gói.

Bộ 34 kiểm thử tự động đạt. Log: test_package_2311_linux.txt.
Đây là kiểm tra Linux, không được trình bày như log đã chạy trên Windows.
Người thực hiện cần chạy lại cùng lệnh trên Windows trước khi chốt nộp:

```powershell
.\.venv\Scripts\python.exe upgrade_v2\run_tests.py 2>&1 | Tee-Object docs\test_windows_final.txt
```

Đã chép gói sang thư mục tạm mới và kiểm tra:

1. prepare_sample.py giải nén data/liquidity.db khớp SHA-256 DB trong metadata.json.
2. Chạy lần hai không ghi đè DB đang có.
3. Streamlit AppTest mở được REST, WebSocket ngày 23/11 và bảng nhiều ngày:
   25 hàng ngày/mã, 12.840 bản trong khung [11:05,11:25) UTC+7.
4. Bộ mô phỏng tạo riêng 225 bản; mở được khi chuyển bộ và nguồn REST.
5. Đọc app/đổi bộ lọc không thay SHA-256 DB thật.

AppTest kiểm tra hành vi và lỗi khi thực thi; không thay kiểm tra trực quan
trên trình duyệt và máy Windows của người thực hiện. Chưa kiểm tra live NEO
trong môi trường này và không đánh giá lại whitelist tài khoản.

## Kiểm chứng ảnh chụp dữ liệu kèm gói

- SQLite integrity_check đạt; ảnh chụp từ file do người thực hiện gửi ngày 23/11.
- Giải mã lại 20.669 gói stockInfo theo schema đã lưu, khớp market_json và mã;
  không còn byte thừa; các bản đọc được đủ trường cho chỉ số đang triển khai.
- Dữ liệu có 5 ngày nhưng 23/11 có khoảng không nhận; công bố riêng trong
  data_sample/README.md và CSV. Không gọi là 5 phiên thu đủ liên tục.
- Không có bằng chứng đối chiếu với mọi sự kiện tại nguồn hoặc đo độ trễ
  sở giao dịch; kiểm tra này xác nhận tính nhất quán nội bộ của mẫu.
- Rà soát mẫu token thông dụng, thông tin đăng nhập đã xuất hiện trong phiên,
  cấu hình và danh sách file: không thấy thông tin xác thực thật trong gói.
  Kiểm tra tĩnh không phải chứng nhận bảo mật tuyệt đối.

## Cập nhật GitHub và bản nộp

Upload nội dung thư mục gốc đã giải nén, không chỉ upload ZIP nếu muốn người
chấm xem code trực tiếp. Ghi đè README.md, upgrade_v2 và docs bằng bản này;
bổ sung requirements.txt, .gitignore, prepare_sample.py, data_sample, report.
Upload không tự xóa file đã tồn tại trên GitHub: xóa __pycache__ cũ trên repo
nếu còn. Đảm bảo .env.example và .gitignore thực sự xuất hiện trên GitHub.

Không chép venv vào repo. Không ghi đè data/liquidity.db đang thu trên máy.
Dữ liệu đã chốt đến 23/11, không thu thêm. Dùng bảng trong docs/results và
KET_QUA_CHOT_2311.md để viết báo cáo, giữ nguyên khoảng thiếu đã công bố.

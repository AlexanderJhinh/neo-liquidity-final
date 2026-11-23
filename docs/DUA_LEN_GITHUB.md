# Đưa bản chốt lên GitHub

Repo: https://github.com/AlexanderJhinh/neo-liquidity

1. Giải nén gói bản chốt. Mở thư mục neo-liquidity bên trong; chọn các file
   và thư mục NỘI DUNG của nó, không đưa cả thư mục neo-liquidity bọc thêm
   một lớp lên repo. README.md và requirements.txt phải nằm ở ngoài cùng.
2. Trong repo dùng Add file → Upload files. Đưa README.md, requirements.txt,
   prepare_sample.py, verify_data.py, VERSION.txt, .gitignore và các thư mục
   upgrade_v2, data_sample, docs, report lên; thay các đường dẫn cũ tương ứng.
   Không đưa thư mục .venv, data làm việc, .env hay __pycache__ lên.
3. Kiểm tra upgrade_v2/.env.example được upload. Nếu file bắt đầu bằng dấu
   chấm không được kéo thả cùng thư mục, chọn riêng file đó để upload.
4. Commit với mô tả: Chot code va du lieu NEO den 23-11-2026.
5. Upload không tự xóa các file cũ: xóa thư mục __pycache__ trên repo nếu còn.
   .gitignore không có tác dụng xóa những file đã được theo dõi/upload trước đó.
6. Tải lại ZIP từ GitHub vào thư mục mới, làm theo README để xác nhận repo đã
   chứa đúng bản. Mẫu nén nằm trong data_sample; prepare_sample.py giải nén
   và không ghi đè SQLite đang có. Chọn NEO trên máy → WebSocket để xem 5 ngày.

Đây là hướng dẫn upload, không phải xác nhận repo đã được cập nhật từ phía
trợ lý. Cần người thực hiện upload và xác nhận tại repo. Nếu repo Private,
phải đảm bảo người chấm có quyền xem hoặc nộp ZIP theo quy định của thầy.

Báo cáo/video sẽ bổ sung vào report khi hoàn thành. Trước khi nộp đổi tên
ZIP theo MSSV_HoTen_NEOAPI_FinTech.zip, không để MSSV/HoTen là chữ mẫu.

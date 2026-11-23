# Đối chiếu rubric — bản chốt code và dữ liệu 23/11/2026

Trọng số lấy từ đề giảng viên do người thực hiện cung cấp. Đây không phải dự
đoán điểm. Cấu trúc src/tests trong đề là tham khảo; gói hiện tách theo mô-đun.

| Tiêu chí | Điểm tối đa | Bằng chứng trong gói | Việc còn lại của báo cáo/bảo vệ |
| --- | ---: | --- | --- |
| Vấn đề và giá trị FinTech | 15 | Người dùng và nhu cầu đánh giá bao phủ quy mô; phân biệt lượng và spread | Trình bày tình huống sử dụng và ví dụ cụ thể |
| NEO API và dữ liệu | 20 | REST/stockInfo cốt lõi, 20.669 bản stream, schema/raw/JSON, nhật ký, phút thiếu rõ | Giải thích giới hạn snapshot và sự cố 23/11 |
| Phương pháp tài chính | 20 | finance.py, analytics.py; spread, độ sâu, giá trị, mất cân bằng; mô phỏng/xếp hạng có điều kiện | Dùng bảng 25 ngày/mã, nêu giả định và giới hạn, không suy diễn toàn phiên |
| Triển khai kỹ thuật | 20 | Mô-đun riêng, .env.example, .gitignore, dependencies, prepare_sample không ghi đè, README | Người thực hiện xác nhận lại trên Windows và tải repo tái chạy |
| Sản phẩm và UX | 10 | Bộ lọc, bảng, biểu đồ, trạng thái và giờ nhận; giải thích nguồn/bộ dữ liệu | Ảnh giao diện bản cuối và demo thao tác |
| Kiểm thử/kiểm chứng | 10 | 34 test; verify_data.py đối chiếu Avro/JSON, chỉ số và 41.338 mô phỏng; CSV độ phủ | Lưu log Windows và trình bày hạn chế trung thực |
| Tài liệu/báo cáo/trình bày | 5 | README, từ điển cấu trúc, nguồn SDK/NEO, ghi nhận AI, bảng kết quả | Báo cáo 10 mục, video, trả lời bảo vệ |

Đã có dữ liệu ở 5 ngày giao dịch nhưng không gọi là 5 phiên thu đầy đủ. Ngày
23/11 giữ trạng thái thiếu, không nội suy. Không thu thêm theo quyết định chốt
phạm vi. Không cần mô hình phức tạp để tăng điểm; ưu tiên đúng và giải thích được.

Toàn bộ bài nộp chưa hoàn tất khi thiếu báo cáo hoặc bằng chứng trình diễn.
Không gửi lệnh thật, không nộp thông tin xác thực thật; bộ mô phỏng được gắn
nhãn và lưu riêng. Người thực hiện phải hiểu mã/công thức; AI không thay trách nhiệm.

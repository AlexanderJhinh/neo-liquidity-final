**Bản chốt:** đọc KET_QUA_CHOT_2311.md, DOI_CHIEU_RUBRIC.md và results/ trước.
Log test bản chốt: test_final_2311_linux.txt.

# Cách đọc hồ sơ kiểm chứng

Đọc KIEM_TRA_GOI_CHAY_2311.md trước: đây là kiểm tra gói hiện tại.
test_package_2311_linux.txt là log tự động mới; data_sample chứa số liệu
thật và chất lượng đến 23/11. Dữ liệu SQLite được nén gzip để repo gọn,
prepare_sample.py giải nén bằng thư viện chuẩn Python và không ghi đè DB.
metadata.json ghi hash của DB sau giải nén và của file gzip.

Các file BAO_CAO_NEN_TANG.md, KET_QUA_KIEM_TRA.md, DOI_CHIEU_RUBRIC.md,
test_results.txt, test_v2.txt và KET_QUA_KIEM_THU_CAP_NHAT.txt được giữ làm
hồ sơ phát triển trước ngày 23/11. Các số 3.742 bản hoặc log cũ trong đó
không thay thế số liệu mới, không phải bản báo cáo cuối đã cập nhật.

Cần lưu thêm log Windows của bản cuối, ảnh giao diện, báo cáo và video demo
trước khi nộp. Kiểm thử tự động mô phỏng và dữ liệu thị trường thật là hai
loại bằng chứng khác nhau, không được gọi kiểm thử giả lập là phiên thu thật.

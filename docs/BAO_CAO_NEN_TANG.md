# Bank Liquidity Lab: đo thanh khoản và mô phỏng phân bổ khối lượng qua ba mức giá

**BẢN NHÁP NỀN TẢNG — chưa phải báo cáo hoàn chỉnh để nộp.**

Sinh viên: [bổ sung họ tên, MSSV, lớp]. Học phần: Gói phần mềm ứng dụng cho tài chính 1. Chưa có kết quả đủ năm phiên tại thời điểm viết; mọi kết quả dưới đây thuộc mẫu thật ngày 17/11/2026 đã được đối chiếu.

## 1. Tóm tắt điều hành

Bank Liquidity Lab hỗ trợ nhà đầu tư cá nhân và người học đánh giá lượng chào trên sổ lệnh có thể bao phủ quy mô giao dịch dự kiến đến đâu. Sản phẩm khai thác NEO API cho năm cổ phiếu ngân hàng ACB, MBB, TCB, VPB và STB. Giá và khối lượng mua/bán ba mức được lưu vào SQLite, dùng để tính spread, độ sâu, giá trị chào và mất cân bằng; sau đó mô phỏng phân bổ khối lượng mua hoặc bán qua tối đa ba mức giá.

Giá trị chính là chuyển bảng giá thành đánh giá có điều kiện về quy mô: giá bình quân phần được bao phủ, khối lượng còn thiếu và mức giá bất lợi thêm so với giá chào tốt nhất. Sản phẩm giữ rõ dữ liệu lịch sử, ngăn xếp hạng khi thiếu lượng hoặc lệch thời điểm, đồng thời cung cấp bảng thống kê các khoảng thu nhiều ngày. Đây là công cụ học thuật, không gửi lệnh thật và không đưa khuyến nghị đầu tư.

## 2. Vấn đề và người dùng

Chênh lệch mua–bán nhỏ chưa bảo đảm lượng chào đủ cho khối lượng người dùng muốn giao dịch. Chỉ nhìn giá tốt nhất có thể bỏ qua việc phải phân bổ qua mức giá kém thuận lợi hơn hoặc vượt quá lượng quan sát được. Người dùng cần đồng thời biết khoảng cách giá, độ sâu và khả năng bao phủ quy mô dự kiến.

Quy trình sử dụng: chọn nguồn và ngày dữ liệu; nhập chiều giao dịch cùng khối lượng; xem bảng so sánh có kiểm soát độ lệch giờ; kiểm tra phân bổ từng mức; đọc thống kê lịch sử cùng giới hạn. Sản phẩm không xếp hạng sức khỏe ngân hàng hoặc triển vọng cổ phiếu. Nó chỉ so sánh kết quả mô phỏng trên các ảnh chụp sổ lệnh.

## 3. Thiết kế và luồng dữ liệu

```mermaid
flowchart TD
  A[NEO REST và Market Stream] --> B[Thu thập và giải mã]
  B --> C[SQLite: bản tin gốc và schema]
  C --> D[Công thức thanh khoản và mô phỏng]
  C --> E[Mẫu theo phút và thống kê theo ngày]
  D --> F[Dashboard Streamlit]
  E --> F
```

`collect_rest.py` nhận token và lấy một lượt dữ liệu năm mã. `market_wire.py` thực hiện SYNC schema và đọc khung có thời hạn; `collector.py` đăng ký stockInfo, giải mã, ghi bản tin và trạng thái. `storage.py` quản lý đọc/ghi SQLite. `finance.py` chứa các công thức không phụ thuộc giao diện. `analytics.py` tạo mẫu phút, thống kê và xếp hạng có điều kiện. `app.py` trình bày kết quả và cho xuất bảng tổng hợp.

SQLite phù hợp với nguyên mẫu một người sử dụng, dễ lưu lại và kiểm tra trên máy. App đọc dữ liệu đã lưu; thao tác đổi bộ lọc hoặc đọc lại không đồng nghĩa gọi NEO. Bộ thu và giao diện chạy ở các tiến trình riêng.

## 4. Dữ liệu và kiểm soát chất lượng

Nguồn chính là API chi tiết cổ phiếu và Market Stream stockInfo của NEO. Dữ liệu cần cho phương pháp gồm symbol, bidPrice1–3, askPrice1–3, bidVol1–3 và askVol1–3. Ngày giao dịch do nguồn cung cấp được trình bày khi có; ngày phân tích được xác định theo thời điểm nhận ở UTC+7.

Mỗi bản tin WebSocket lưu thời điểm nhận, mã, schema ID, hash schema, JSON giải mã và raw packet để truy vết. Thời điểm nhận không phải thời điểm sự kiện tại nguồn; stockInfo trong mẫu này không có timestamp sự kiện nên chưa đo được độ trễ nguồn.

Giá trị thiếu không được thay bằng 0. Khối lượng âm, không nguyên hoặc không hữu hạn không được dùng để tính. Giá ATO/ATC trên mức có lượng chào không được coi là giá số để mô phỏng. Phút trống không được điền bằng bản tin cũ. Bản tin có nội dung giống bản trước của cùng mã được đếm nhưng giữ nguyên; chưa có mã sự kiện để chứng minh đó là truyền lại cùng sự kiện.

Ngày được chọn trước khi đọc các bản ghi của ngày đó, tránh việc giới hạn 10.000 bản gần nhất loại ngày cũ khỏi giao diện. Tổng hợp nhiều ngày dùng cùng khung [bắt đầu, kết thúc) UTC+7. Mã không có dữ liệu trong khung vẫn có hàng với 0 bản ghi và chỉ số trống. Tỷ lệ mẫu đủ chỉ số có mẫu số là số phút có quan sát, không phải toàn phiên.

## 5. Phương pháp tài chính

Spread tương đối (%) bằng (ask1 − bid1) / ((ask1 + bid1)/2) × 100. Độ sâu mỗi phía là tổng khối lượng ba mức. Giá trị chào bằng tổng giá × khối lượng ba mức. Mất cân bằng bằng (độ sâu mua − độ sâu bán) / (độ sâu mua + độ sâu bán), không xác định khi mẫu số bằng 0.

Mô phỏng mua phân bổ vào các mức chào bán từ thấp tới cao; mô phỏng bán phân bổ vào các mức chào mua từ cao tới thấp. Mỗi mức chỉ phân bổ tối đa lượng quan sát được. Giá bình quân bằng tổng giá trị phân bổ / tổng khối lượng phân bổ. Phần vượt ba mức được báo thiếu, không ngoại suy giá hoặc coi là chắc chắn khớp được.

Tác động giá mua (%) bằng (giá bình quân − giá bán tốt nhất có lượng chào) / giá bán tốt nhất × 100. Tác động giá bán (%) bằng (giá mua tốt nhất có lượng chào − giá bình quân) / giá mua tốt nhất × 100. Đây là cách đo mức bất lợi khi quét sổ lệnh tĩnh, chưa phải tác động nhân quả lên thị trường thực tế.

Chỉ xếp hạng những mã có đủ chỉ số, bao phủ đủ lượng và lệch thời điểm nhận trong giới hạn người dùng chọn. Mặc định 60 giây là tham số kỹ thuật để hạn chế so sánh các ảnh chụp quá lệch nhau; không phải ngưỡng rủi ro hiệu chỉnh từ dữ liệu. Các mã cùng giá trị tác động được đồng hạng.

## 6. Bằng chứng ban đầu đã kiểm chứng

Hai lần thu ngày 17/11/2026 lưu 168 và 3.574 bản tin, tổng 3.742 bản: ACB 308, MBB 1.254, TCB 815, VPB 505 và STB 860. Lần chạy ghi nhận 0 lỗi giải mã và 0 lần tái kết nối. Có 570 lần nội dung giống bản trước của cùng mã. Đây là kết quả quan sát của hai lần chạy, không chứng minh ổn định dài hạn.

SQLite đã được kiểm tra chỉ đọc: integrity_check đạt, giải mã lại raw packet khớp JSON đã lưu. Các chỉ số được đối chiếu phép tính độc lập trên 3.742 bản; mô phỏng hai chiều 100.000 cổ phiếu tạo 7.484 tình huống đã đối chiếu lượng, giá trị, giá bình quân và tác động giá. Các kiểm thử tự động dùng dữ liệu dựng được báo cáo riêng, không trình bày như kết quả thị trường.

Ví dụ MBB tại bản nhận 11:35:13: bid1 18.800 và ask1 18.850 đồng, spread 0,265604%. Độ sâu mua 1.142.200, bán 313.100 cổ phiếu, mất cân bằng 0,569711. Bán 100.000 cổ phiếu được phân bổ 3.300 tại 18.800 và 96.700 tại 18.750; giá bình quân 18.751,65 đồng, mức bất lợi so với bid tốt nhất 0,257181%.

Ví dụ STB tại bản nhận 11:30:20: spread 0,139567% nhưng tổng lượng chào mua ba mức chỉ 15.600 cổ phiếu. Bán dự kiến 100.000 chỉ bao phủ 15.600, còn thiếu 84.400. Giá bình quân 71.480,7692 đồng chỉ áp dụng cho phần được bao phủ. STB còn lệch thời điểm so với mốc so sánh, nên không được xếp hạng. Tình huống cho thấy cần xét quy mô cùng spread, không chọn mã chỉ vì spread nhỏ.

**Chưa hoàn tất:** chèn bảng CSV nhiều ngày theo cùng khung giờ, ảnh giao diện cuối, log kiểm thử bản nộp và mô tả phạm vi thu từng phiên. Không điền số liệu chưa thu hoặc kết quả giả lập vào phần thị trường thật.

## 7. Hạn chế và hướng hoàn thiện

Mẫu ban đầu chỉ có một ngày và thời gian ngắn; năm mã ngân hàng không đại diện toàn thị trường. Sổ lệnh được giả định tĩnh, chưa mô hình hóa lệnh ẩn, ưu tiên thời gian, thời gian khớp, phí, thuế hoặc quy tắc lô. Không có đủ dữ liệu nguồn để kiểm tra mất sự kiện và độ trễ mạng. Kết nối lại chỉ giới hạn thời gian thử, không khôi phục được bản tin đã mất.

Hoàn thiện hiện tại tập trung vào dữ liệu nhiều phiên, kiểm chứng và khả năng tái hiện thay vì thêm dự báo hoặc giao dịch thật. Khi có đủ dữ liệu, chỉ so sánh các khung quan sát tương đương, công bố thiếu mẫu và giới hạn kết luận theo mẫu. Kế hoạch thu không tự đồng nghĩa đã thực hiện đủ phiên.

## 8. Nguồn và công việc còn lại

- Đề đồ án cá nhân cập nhật do giảng viên cung cấp; rubric 100 điểm và khung báo cáo đề xuất.
- Tài liệu NEO: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/getting-started/introduction
- API chi tiết cổ phiếu: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/market/stock-detail
- Giao thức đối chiếu từ NeoInvestSDK 0.2.5, stock_stream/client.py và phần schema: https://pypi.org/project/NeoInvestSDK/0.2.5/
- Dữ liệu và bằng chứng: liquidity.db do người thực hiện thu và gửi ngày 17/11/2026; log thử trên máy; bản kiểm tra đối chiếu.

Code và bản nháp có hỗ trợ AI. Người thực hiện chịu trách nhiệm kiểm chứng, trích nguồn, bổ sung thông tin và giải thích phương pháp. Cần hoàn thiện báo cáo theo đủ các phần đề yêu cầu, phụ lục từ điển biến và kiểm thử, video hoặc bằng chứng trình diễn, hướng dẫn chạy bản nộp và luyện bảo vệ.

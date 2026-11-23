> Mã nguồn và dữ liệu đã chốt 23/11/2026. Hướng dẫn sử dụng gói: xem [README ở gốc](../README.md).
> Nội dung dưới là tài liệu chi tiết phát triển ban đầu; các con số ngày 17/11 là mốc kiểm chứng cũ.

# Bank Liquidity Lab phiên bản nâng cấp

So sánh thanh khoản và mô phỏng phân bổ khối lượng mua/bán qua ba mức giá của ACB, MBB, TCB, VPB và STB. Người dùng mục tiêu là nhà đầu tư cá nhân muốn hiểu ảnh hưởng của quy mô giao dịch đối với lượng chào và giá thực hiện ước tính. Công cụ dùng cho đồ án học thuật.

## Cài bản nâng cấp

Giải nén thư mục `upgrade_v2` vào `C:\Users\Admin\neo-liquidity`. Phiên bản này đọc mặc định cơ sở dữ liệu `data/liquidity.db` trong thư mục cha. Các bảng cũ được đọc theo cấu trúc đã dùng. Trước khi chạy bộ thu mới, nên dừng các bộ thu cũ để tránh ghi trùng do nhiều tiến trình cùng thu một kênh.

Trong PowerShell đang đứng tại thư mục dự án cũ:

```powershell
cd C:\Users\Admin\neo-liquidity
.\.venv\Scripts\python.exe -m pip install -r upgrade_v2\requirements.txt
.\.venv\Scripts\python.exe upgrade_v2\run_tests.py
.\.venv\Scripts\python.exe -m streamlit run upgrade_v2\app.py
```

Để dùng đường dẫn cơ sở dữ liệu khác, sao chép `.env.example` thành `.env` trong `upgrade_v2` và sửa `NEO_DB_PATH`. Đường dẫn tương đối được tính từ thư mục `upgrade_v2`. Mật khẩu và token REST được nhập tại Terminal, không ghi vào cấu hình.

## Lấy dữ liệu thật

Lấy một lượt dữ liệu REST cho cả năm mã, kể cả khi cần xem bản ghi cuối phiên ngoài giờ:

```powershell
.\.venv\Scripts\python.exe upgrade_v2\collect_rest.py
```

Nhập tài khoản và mật khẩu trên máy. Script gọi đăng nhập một lần và gọi API cổ phiếu một lần với danh sách năm mã. Nó hiển thị những mã đã nhận, những mã còn thiếu và đường dẫn SQLite. Nếu bị từ chối, cần kiểm tra quyền sử dụng và IP đăng ký theo tài liệu NEO.

Thu WebSocket trong 5 phút:

```powershell
.\.venv\Scripts\python.exe upgrade_v2\collector.py --seconds 300
```

Thời gian này tính từ lúc bắt đầu lần chạy, gồm cả thời gian kết nối và đồng bộ schema. Giới hạn tham số là 1–28.800 giây. Mặc định đăng ký cả năm mã. Có thể chọn ít mã hơn:

```powershell
.\.venv\Scripts\python.exe upgrade_v2\collector.py --seconds 300 --symbols ACB MBB
```

Giao thức Market Stream theo mã nguồn `NeoInvestSDK 0.2.5` là SYNC schema, xác nhận hash, đăng ký `stockInfo` rồi giải mã Avro. Mỗi lần kết nối lại đồng bộ schema trước khi đăng ký lại. Script thử kết nối lại tối đa ba lần với khoảng chờ 1, 2, 4 giây khi còn thời gian của lần chạy. PING tự được thư viện đáp PONG.

`SYNC THANH CONG` xác nhận đồng bộ cấu trúc. `DA LUU` xác nhận bản tin hợp lệ đã được lưu. Khi chạy ngoài phiên có thể chưa có bản tin cổ phiếu. Dữ liệu thật của cả năm mã cần được kiểm chứng trong phiên, không suy ra từ việc SYNC thành công.

## Thử giao diện với dữ liệu mô phỏng

```powershell
.\.venv\Scripts\python.exe upgrade_v2\make_demo.py
```

Trong app, chọn **Dữ liệu mô phỏng để học cách dùng**, nguồn REST. Tệp mô phỏng riêng nằm tại `upgrade_v2/data/demo_liquidity.db`, gồm 225 bản ghi dựng có chủ đích cho năm mã và 45 phút. App luôn hiển thị cảnh báo dữ liệu mô phỏng. Không đưa các giá, thống kê hoặc hạng của bộ này vào báo cáo như phát hiện từ thị trường thật. Các bản có cờ `synthetic` bị loại khi đọc ở chế độ NEO thật.

## Chức năng sản phẩm

1. **So sánh năm mã** theo spread, giá trị chào ba mức và tác động giá trong cùng giả định khối lượng.
2. **Mô phỏng mua/bán** với bảng phân bổ từng mức, khối lượng được bao phủ, phần còn thiếu, giá bình quân và giá trị ước tính.
3. **Kịch bản quy mô** so sánh các khối lượng 1.000, 10.000, 100.000 và khối lượng người dùng nhập trên cùng một sổ lệnh.
4. **Lịch sử theo phút** giữ nguyên bản ghi cuối mỗi phút, tính trung vị spread, phân vị 90% và tỷ lệ mẫu phút đủ chỉ số. Chọn ngày trước khi đọc SQLite, không cắt ngày cũ theo 10.000 bản gần nhất.
5. **Tổng hợp nhiều ngày** theo cùng khung [giờ bắt đầu, giờ kết thúc) UTC+7; giữ hàng cho mã không có dữ liệu, tính số mẫu, số phút, trung vị, P90 và nội dung lặp; tải CSV để tái hiện bảng báo cáo.
6. **Chất lượng dữ liệu** báo bản ghi lỗi, bản tin lặp liên tiếp, lỗi giải mã, số lần kết nối lại và trạng thái ghi nhận gần nhất.

Nút đọc lại tải lại SQLite. App không tự lấy dữ liệu NEO khi người dùng bấm nút hoặc đổi bộ lọc. Trạng thái bộ thu được đọc từ nhật ký SQLite, có thời điểm cập nhật. Nếu tiến trình bị tắt đột ngột, nhật ký có thể giữ trạng thái cũ nên app nhắc kiểm tra Terminal khi quá lâu chưa cập nhật.

## Phương pháp tài chính

- Spread (%) = `(ask1 − bid1) / ((ask1 + bid1) / 2) × 100`.
- Độ sâu mỗi bên = tổng khối lượng tại ba mức.
- Giá trị chào mỗi bên = tổng `giá × khối lượng` tại ba mức, đơn vị đồng.
- Mất cân bằng = `(độ sâu mua − độ sâu bán) / tổng độ sâu hai bên`.
- Độ bao phủ lượng chào = `độ sâu đối ứng / khối lượng yêu cầu`. Tỷ lệ có thể lớn hơn 100%.
- Tỷ lệ được phân bổ = `khối lượng phân bổ / khối lượng yêu cầu`, tối đa 100%.
- Giá bình quân = `tổng giá trị phân bổ / khối lượng được phân bổ`.
- Tác động mua (%) = `(giá bình quân − giá bán tốt nhất có lượng chào) / giá bán tốt nhất × 100`.
- Tác động bán (%) = `(giá mua tốt nhất có lượng chào − giá bình quân) / giá mua tốt nhất × 100`.

Mô phỏng mua sử dụng lượng chào bán và quét lần lượt từ giá thấp đến cao. Mô phỏng bán sử dụng lượng chào mua và quét từ giá cao đến thấp. Nếu ba mức không đủ, chỉ báo giá và giá trị của phần đã bao phủ, không ngoại suy giá cho phần còn thiếu. Nếu thiếu một mức khối lượng, giá ATO/ATC trên mức có lượng chào hoặc thứ tự giá không hợp lệ, phép mô phỏng báo chưa tính được.

Giả định ảnh chụp sổ lệnh giữ nguyên. Chưa mô hình hóa lệnh ẩn, thời gian khớp, thứ tự ưu tiên, phí, thuế và quy tắc lô giao dịch. Phân bổ chỉ là phép tính trên lượng chào quan sát được, không phải cam kết khớp lệnh và không phát sinh lệnh thật.

## Đồng bộ thời điểm và thống kê

Bảng so sánh dùng bản ghi cuối của từng mã trong ngày thu thập đã chọn. Mốc tham chiếu là thời điểm nhận mới nhất trong nhóm. Chỉ xếp hạng tác động giá đối với bản ghi đủ chỉ số, đủ lượng và có độ lệch thời điểm nằm trong giới hạn người dùng chọn. Mặc định 60 giây là tham số kỹ thuật để hạn chế so sánh lệch thời điểm, không phải ngưỡng rủi ro hay ngưỡng được hiệu chỉnh từ dữ liệu. Có thể thay đổi trên giao diện. Các số liệu vẫn mang thời điểm lịch sử được ghi rõ.

Mỗi phút lấy nguyên bản ghi cuối của từng mã. Không lấy giá trị cuối riêng cho từng cột vì có thể ghép nhiều bản tin thành một sổ lệnh chưa từng tồn tại. Không điền tiếp vào phút trống. Tỷ lệ mẫu đầy đủ có mẫu số là số phút có quan sát, không phải toàn bộ thời gian giao dịch. P90 và trung vị là mô tả mẫu thu thập, chưa phải kết quả kiểm định hay bằng chứng dự báo.

## Kiến trúc và mã nguồn

| Tệp | Nhiệm vụ |
| --- | --- |
| `settings.py` | Đường dẫn, danh sách mã và đọc cấu hình môi trường |
| `market_wire.py` | SYNC schema, đọc khung WebSocket, thời hạn chờ |
| `collector.py` | Điều phối thu năm mã, tái kết nối, giải mã và trạng thái |
| `collect_rest.py` | Lấy một lượt dữ liệu REST bằng tài khoản trên máy |
| `storage.py` | Đọc, ghi SQLite và nhật ký lần chạy |
| `finance.py` | Công thức thanh khoản và mô phỏng ba mức |
| `analytics.py` | Chuẩn hóa mẫu theo phút, thống kê và so sánh có điều kiện |
| `app.py` | Giao diện sản phẩm |
| `make_demo.py` | Tạo bộ dữ liệu mô phỏng riêng |
| `test_*.py` | Kiểm thử công thức, lưu trữ, thống kê và giao diện |

Luồng xử lý là NEO → bộ thu → SQLite → công thức và thống kê → dashboard → người dùng. Các bảng cũ `rest_snapshots`, `stream_schemas`, `stream_snapshots` được giữ nguyên cột. Bản nâng cấp thêm bảng `collector_runs` và các chỉ mục. Mỗi bản tin được lưu riêng cùng raw packet và bộ schema để truy vết. Dấu thời gian nhận dùng UTC+7.

Bản tin có nội dung giống bản trước của cùng mã được đếm là lặp liên tiếp nhưng vẫn giữ bản tin gốc, vì chưa có mã sự kiện nguồn để xác định đó có phải trùng do truyền lại. Việc chuẩn hóa một mẫu/phút giảm sự chi phối do tần suất bản tin. Không có dấu thời gian nguồn trong stockInfo thì chưa xác định được trễ mạng hay thứ tự sự kiện tại nguồn. Giá trị thiếu giữ nguyên, không thay bằng 0.

## Kiểm chứng và trạng thái thực tế

Ngày 17/11/2026, người thực hiện đã lấy REST thành công đủ ACB, MBB, TCB, VPB và STB sau khi VPX cập nhật IP. Hai lần thu WebSocket lưu được 168 và 3.574 bản tin, tổng 3.742 bản; đủ năm mã, không ghi nhận lỗi giải mã hoặc tái kết nối trong hai lần đó. SQLite đã được đối chiếu chỉ đọc: raw packet khớp JSON, các chỉ số và 7.484 mô phỏng mua/bán 100.000 cổ phiếu khớp phép tính độc lập. 570 lần nội dung giống bản trước được giữ lại, không tự coi là sự kiện truyền trùng.

Đây là kết quả mẫu ngắn trong một ngày; chưa kiểm chứng độ ổn định qua nhiều phiên. Dữ liệu cần tiếp tục thu và cập nhật bằng chứng thực tế trước khi nộp. Các kiểm thử tự động dùng dữ liệu dựng được tách khỏi những kiểm chứng này. Bản sửa lịch sử có thêm kiểm thử ngày cũ sau hơn 10.000 bản mới và thao tác tổng hợp nhiều ngày trên giao diện.

Chạy kiểm thử tự động và lưu log:

```powershell
New-Item -ItemType Directory -Force docs
.\.venv\Scripts\python.exe upgrade_v2\run_tests.py | Tee-Object -FilePath docs\test_v2.txt
```

Kiểm thử dùng dữ liệu dựng và cơ sở dữ liệu tạm. Không thay kết quả thử bằng kết quả thị trường. Trong kiểm chứng thực tế cần lưu log bộ thu, thời gian, số mã có dữ liệu, các trường thiếu và một số đối chiếu với NEO ở thời điểm tương ứng. Đề khuyến nghị từ năm phiên, ưu tiên mười phiên để phân tích thời gian. Cần giới hạn kết luận theo dữ liệu thật đã có.

## Nộp bài và giới hạn còn lại

Kho mã cần có các tệp Python, cấu hình mẫu, requirements, README và kiểm thử. Loại `.env`, `.venv`, token, thông tin đăng nhập và dữ liệu tài khoản khỏi Git. Chỉ chia sẻ dữ liệu NEO mẫu khi được phép và ghi rõ nguồn/thời gian. Báo cáo giải thích mục tiêu, người dùng, kiến trúc, dữ liệu, công thức, giả định, kiểm thử và hạn chế.

Danh sách năm mã không đại diện toàn thị trường. Chưa có đánh giá ngoài mẫu về dự báo, và sản phẩm không có chức năng dự báo. Mọi xếp hạng đều phụ thuộc ảnh chụp dữ liệu và khối lượng đang chọn. Tái kết nối có giới hạn không khôi phục được bản tin đã mất trong thời gian ngắt. Chưa có kiểm chứng độ ổn định qua nhiều phiên cho bản nâng cấp.

## Nguồn

- Đề đồ án cập nhật do giảng viên cung cấp.
- NEO API Docs https://neoinvest.vpbanks.com.vn/neo-openapi/docs/getting-started/introduction
- Chi tiết cổ phiếu https://neoinvest.vpbanks.com.vn/neo-openapi/docs/market/stock-detail
- NeoInvestSDK 0.2.5 https://pypi.org/project/NeoInvestSDK/0.2.5/ — đối chiếu `stock_stream/client.py`, `models/ws_message.py` và `common/schema_mapping.py`.
- Streamlit https://docs.streamlit.io/

Code được hỗ trợ xây dựng bằng AI. Người thực hiện cần hiểu các hàm tính, giả định, kiểm tra nguồn và tự kiểm chứng trước khi nộp.


## Tổng hợp dữ liệu nhiều ngày

Vào Lịch sử & thống kê, bật Hiện bảng tổng hợp nhiều ngày, chọn ngày và cùng khung giờ. Mặc định 11:05–11:25 là khung ví dụ để dùng được dữ liệu ngày 17/11 đã thu, không phải ngưỡng tài chính hay yêu cầu của giảng viên. Có thể đổi theo kế hoạch thu thực tế; chỉ so sánh những khoảng đã quan sát.

Mỗi ngày/mã có một hàng. Dữ liệu ngày được truy vấn trước và đọc đủ, không áp dụng giới hạn 10.000 bản cho giao diện mới. Đọc đủ ngày dùng bộ nhớ tỷ lệ với số bản trong ngày; nên chọn số ngày cần phân tích, bảng tổng hợp chỉ được tính khi bật. Ngày không có mẫu trong khung có 0 bản ghi và chỉ số trống, không điền giá cũ. Thời điểm cuối khung bị loại để tránh đếm hai lần ở hai khung liền nhau. Dấu thời gian được quy đổi UTC+7, bao gồm bản lưu theo UTC.

Tỷ lệ đủ chỉ số tính trên số phút có quan sát, không khẳng định dữ liệu đầy đủ trong khung. Đếm bản lỗi cấu trúc cho cả ngày truy vấn được; timestamp không xác định được ngày không nằm trong thống kê ngày. Bộ đếm lặp của bảng là nội dung giống liên tiếp trong khung cho từng mã, không nhất thiết bằng bộ đếm của toàn lần thu.

Chỉ dùng lệnh thu như README; chưa cấu hình tự động hẹn giờ. Giữ cùng khung quan sát qua nhiều ngày và ghi nhận gián đoạn. Đề khuyến nghị tối thiểu năm phiên, không diễn giải 5 lần chạy một ngày thành 5 phiên.

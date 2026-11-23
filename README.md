# Bank Liquidity Lab

Phân tích thanh khoản và mô phỏng mua/bán qua ba mức giá của **ACB, MBB, TCB,
VPB, STB** từ NEO API. Dành cho nhà đầu tư cá nhân và người học muốn biết
lượng chào có thể bao phủ khối lượng dự kiến đến đâu, ở giá bình quân nào.
**Công cụ học thuật, không gửi lệnh thật và không phải khuyến nghị đầu tư.**

**Bản chốt mã nguồn và dữ liệu: 23/11/2026.** Dùng 5 ngày đã thu: 17, 18,
19, 20 và 23/11; giữ nguyên và công bố khoảng thiếu của ngày 23/11.
Không thu bổ sung và không điền bù. Báo cáo và video là bước hoàn thiện tiếp theo.

### Mở Terminal đúng thư mục sau khi giải nén

Sau khi giải nén ZIP tải từ GitHub, mở các thư mục bên trong
đến khi thấy đồng thời:

- README.md
- requirements.txt
- prepare_sample.py
- upgrade_v2

Tại thư mục này, bấm thanh địa chỉ của File Explorer,
gõ powershell rồi nhấn Enter để mở PowerShell đúng vị trí.

Sau đó mới chạy các lệnh cài đặt bên dưới.
Nếu báo không tìm thấy requirements.txt, kiểm tra lại thư mục
Terminal đang đứng; không cần cài lại Python.

## Cài đặt và mở sản phẩm trên Windows

Cần Python **3.12**. Giải nén ZIP, mở PowerShell tại thư mục chứa README này,
requirements.txt và upgrade_v2. Không chạy trực tiếp trong ZIP.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe prepare_sample.py
.\.venv\Scripts\python.exe -m streamlit run upgrade_v2\app.py
```

Mở http://localhost:8501, giữ Terminal chạy. Ctrl+C để dừng.
Không cần Activate.ps1 vì các lệnh gọi trực tiếp Python của venv.
Linux/macOS: tạo venv bằng `python3.12 -m venv .venv`, thay đường dẫn Python
trong các lệnh bằng `.venv/bin/python`.

**prepare_sample.py không ghi đè data/liquidity.db nếu đã có.** Nó giải nén ảnh
chụp NEO đã lưu từ data_sample sang đường dẫn mặc định để mở offline.
Không cần tài khoản NEO khi chỉ xem dữ liệu đã lưu. Không phải kết nối trực tiếp.

## Phân biệt bộ dữ liệu và nguồn bản ghi

| Lựa chọn | Ý nghĩa |
| --- | --- |
| Dữ liệu NEO trên máy | Dữ liệu thật đã thu và lưu trong SQLite |
| Dữ liệu mô phỏng để học cách dùng | Dữ liệu dựng có nhãn synthetic; tách riêng, không dùng làm kết quả thị trường |
| REST | Ảnh chụp từ yêu cầu HTTP; không tự cập nhật khi mở web |
| WebSocket | Các bản tin stockInfo nhận và lưu trong thời gian chạy bộ thu |

Để xem mẫu: **Dữ liệu NEO trên máy → WebSocket → ngày cần xem**.
Ngày phụ thuộc nguồn: WebSocket có 17, 18, 19, 20, 23/11/2026;
REST có 04 và 17/11/2026. Đọc lại dữ liệu chỉ đọc SQLite, không gọi API.

Luồng sử dụng: chọn nguồn/ngày/mã → chiều Mua/Bán và khối lượng → bảng so sánh
và lý do không xếp hạng → tab mô phỏng xem phân bổ từng mức → tab lịch sử.
Bật bảng nhiều ngày, chọn khung **[11:05, 11:25) UTC+7**, tải CSV để đối chiếu.

## Cấu hình

Mặc định không cần .env. Khi muốn đổi đường dẫn:

```powershell
Copy-Item upgrade_v2\.env.example upgrade_v2\.env
```

Biến **NEO_DB_PATH** mặc định `../data/liquidity.db`, đường dẫn tương đối tính
từ upgrade_v2, không từ Terminal. Có thể dùng đường dẫn tuyệt đối. Biến môi
trường đã đặt ở hệ điều hành được ưu tiên hơn .env. prepare_sample.py chỉ
chuẩn bị đường dẫn mặc định; khi đổi NEO_DB_PATH cần tự đặt DB vào chỗ mới.

Đây là biến môi trường duy nhất mã hiện đọc. Các endpoint và danh sách mã
được định nghĩa trong settings.py. REST hỏi tài khoản/mật khẩu tại Terminal,
mật khẩu ẩn ký tự và token chỉ giữ trong bộ nhớ. **Không đưa .env, mật khẩu,
token hoặc thông tin đăng nhập thật lên GitHub.** .env.example chỉ là mẫu.

## Thu dữ liệu mới từ NEO

Cần quyền truy cập và IP đăng ký phù hợp với NEO. Không cần thu lại để xem mẫu.

```powershell
.\.venv\Scripts\python.exe upgrade_v2\collect_rest.py
.\.venv\Scripts\python.exe upgrade_v2\collector.py --seconds 1800
```

Lệnh đầu lấy REST một lượt cho năm mã, không polling liên tục. Nếu HTTP 401,
có tối đa một lần đối chiếu cURL cùng yêu cầu. Không đổi endpoint hoặc tắt TLS.
Lệnh thứ hai thu Market Stream tối đa 30 phút, gồm thời gian kết nối/SYNC.

Luồng stream: SYNC schema → xác nhận hash → đăng ký stockInfo → giải mã Avro
→ SQLite. Tối đa 3 lần tái kết nối với chờ 1, 2, 4 giây khi còn hạn; mỗi lần
đồng bộ schema và đăng ký lại. PING được thư viện đáp PONG. SYNC thành công
chưa chứng minh có giá; DA LUU mới xác nhận bản tin được ghi.

Giữ máy thức/có mạng, tránh chạy nhiều bộ thu cùng lúc vào một DB. Khi Sleep
hoặc mất mạng, dữ liệu đã ghi còn nguyên, khoảng không nhận **không được tải bù**.
completed không cam kết thu liên tục; last_error có thể giữ lỗi từng xảy ra
dù sau đó đã kết nối lại thành công. Nhật ký trong app không kiểm tra trực tiếp
tiến trình: nếu lâu không cập nhật, kiểm tra Terminal.

## Dữ liệu và từ điển cấu trúc

data_sample/liquidity_sample.db.gz là bản sao **NEO thật đã lưu đến 23/11/2026**:
20.669 bản WebSocket, 7 bản REST. Đây là ảnh chụp lịch sử phục vụ tái hiện,
đã chốt phạm vi dữ liệu của đồ án. Xem data_sample/README.md và bảng
chất lượng để biết phạm vi/khoảng thiếu. Phút có quan sát không chứng minh
nhận đủ mọi sự kiện thị trường.

| Bảng SQLite | Cột và vai trò |
| --- | --- |
| rest_snapshots | id, received_at, symbol, market_json: ảnh chụp REST |
| stream_schemas | schema_hash, schema_json: cấu trúc giải mã |
| stream_snapshots | id, received_at, symbol, schema_hash, schema_id, market_json, raw_packet: dữ liệu và gói gốc |
| collector_runs | run_id, updated_at, state_json: trạng thái từng lần thu |

Đầu vào tài chính: bidPrice1–3/askPrice1–3 (đồng), bidVol1–3/askVol1–3
(cổ phiếu). Giá trị chào là đồng, giao diện quy đổi triệu đồng.
received_at có múi giờ và được quy về ngày UTC+7; đó là giờ máy nhận,
không phải dấu thời gian sự kiện tại sở. tradingDate hiển thị khi nguồn có.

## Phương pháp và giới hạn

- Spread (%) = (ask1 − bid1) / ((ask1 + bid1) / 2) × 100.
- Độ sâu = tổng lượng ba mức; giá trị chào = tổng giá × lượng từng phía.
- Mất cân bằng = (độ sâu mua − độ sâu bán) / tổng độ sâu hai phía.
- Mua quét chào bán từ thấp lên cao; bán quét chào mua từ cao xuống thấp.
- Giá bình quân = tổng giá trị phân bổ / lượng được phân bổ. Thiếu lượng thì
  chỉ tính cho phần bao phủ, không ngoại suy giá phần còn thiếu.
- Tác động mua/bán là mức giá bất lợi so với giá tốt nhất có lượng chào trong
  cùng ảnh chụp, không phải ước lượng nhân quả về giá sau giao dịch.

Giá trị thiếu không thay bằng 0; kiểm tra lượng âm/sai kiểu/không hữu hạn,
ATO/ATC trên mức có lượng, thứ tự giá và sổ lệnh chéo. Nội dung lặp liên tiếp
được đếm nhưng giữ gói gốc vì chưa có ID sự kiện để kết luận truyền trùng.
Lịch sử giữ nguyên bản cuối mỗi phút, không ghép cột và không điền phút trống.

Chỉ xếp hạng khi đủ chỉ số, đủ lượng và lệch giờ trong giới hạn. Mặc định
60 giây là tham số kỹ thuật, không phải ngưỡng rủi ro tài chính. Tỷ lệ mẫu
phút đủ chỉ số tính trên phút có quan sát, không phải cả khung hay cả phiên.
P90/trung vị chỉ mô tả mẫu; chưa đại diện toàn thị trường hoặc dự báo giá.
Mô phỏng sổ lệnh tĩnh chưa gồm phí, thuế, lệnh ẩn, ưu tiên và lô giao dịch;
không cam kết khớp lệnh hoặc xếp hạng chất lượng doanh nghiệp.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe upgrade_v2\run_tests.py
.\.venv\Scripts\python.exe upgrade_v2\run_tests.py 2>&1 | Tee-Object docs\test_windows_final.txt
```

Kiểm thử dùng dữ liệu dựng, SQLite tạm và kết nối giả lập; không gọi NEO hoặc
ghi dữ liệu thử vào DB thị trường. Gồm công thức, mô phỏng, dữ liệu thiếu,
UTC+7, truy vấn ngày cũ sau 10.000 bản mới, SYNC/tái kết nối và giao diện.
Kết quả môi trường sạch xem docs/KIEM_TRA_GOI_CHAY_2311.md; log bản chốt
là docs/test_final_2311_linux.txt. Log cũ trong docs
là các lần kiểm tra trước, không thay log Windows của bản nộp cuối.

Thử riêng bộ dựng, không thay dữ liệu thật:

```powershell
.\.venv\Scripts\python.exe upgrade_v2\make_demo.py
```

Tạo 225 bản tại upgrade_v2/data/demo_liquidity.db. Trong app chọn bộ mô phỏng,
nguồn REST. Không trình bày số liệu này như phát hiện từ thị trường.

## Tái hiện các bảng dùng cho báo cáo

```powershell
.\.venv\Scripts\python.exe verify_data.py
```

Lệnh không gọi NEO, không ghi DB đang dùng. Nó giải nén ảnh chụp vào thư mục
tạm, giải mã lại raw packet, đối chiếu chỉ số và mô phỏng bằng Decimal, rồi
xuất bảng vào docs/results. Đọc docs/KET_QUA_CHOT_2311.md để hiểu phạm vi.
Bảng độ phủ thời gian báo riêng số phút thiếu, không nhầm với tỷ lệ đủ trường.
Tính toán cần dữ liệu đã lưu có schema, nên dùng snapshot đi kèm theo mặc định.

## Cấu trúc mã nguồn

| Thành phần | Vai trò |
| --- | --- |
| upgrade_v2/settings.py | Cấu hình và endpoint |
| upgrade_v2/market_wire.py, collector.py, collect_rest.py | Kết nối, giải mã, điều phối thu |
| upgrade_v2/storage.py | SQLite, nhật ký, lịch sử theo ngày |
| upgrade_v2/finance.py | Công thức và mô phỏng |
| upgrade_v2/analytics.py | Mẫu phút, thống kê và xếp hạng có điều kiện |
| upgrade_v2/app.py | Giao diện |
| upgrade_v2/test_*.py, run_tests.py | Kiểm thử tự động |
| data_sample/ | Bản sao dữ liệu thật và mô tả phạm vi |
| docs/ | Kiểm chứng và tài liệu nền |
| report/ | Báo cáo/video cuối sẽ bổ sung |
| verify_data.py | Đối chiếu dữ liệu và xuất bảng đầu vào báo cáo |
| prepare_sample.py | Chuẩn bị dữ liệu offline, không ghi đè DB đang có |

Giữ đường dẫn upgrade_v2 để tương thích bản đang chạy; các lớp tách theo
mô-đun. Cấu trúc src/tests trong đề là tham khảo, không bắt buộc chuyển tên.

## Xử lý lỗi

| Hiện tượng | Cách kiểm tra |
| --- | --- |
| Chưa có DB | Chạy prepare_sample.py hoặc kiểm tra NEO_DB_PATH |
| Không thấy ngày mới | Chọn đúng nguồn WebSocket/REST, Đọc lại dữ liệu |
| Đăng nhập 200, thị trường 401 | Kiểm tra quyền/IP; nhận token chưa chứng minh có quyền dữ liệu |
| Chỉ PING | Chưa có bản tin lưu, kiểm tra thời gian thu/kênh/kết nối |
| completed sau kết nối lại | Xem khoảng thiếu, không suy ra đã tải bù |
| Port 8501 đang dùng | Dừng phiên cũ hoặc thêm --server.port 8502 |
| Chỉ thấy ACB bản đầu | Chạy upgrade_v2/app.py, không chạy app.py cũ ở gốc |

## Nguồn và ghi nhận hỗ trợ

- NEO API: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/getting-started/introduction
- stockDetail: https://neoinvest.vpbanks.com.vn/neo-openapi/docs/market/stock-detail
- Giao thức SYNC/Avro đối chiếu NeoInvestSDK 0.2.5:
  https://pypi.org/project/NeoInvestSDK/0.2.5/ (stock_stream/client.py,
  models/ws_message.py, common/schema_mapping.py). Ghi nhận ảnh hưởng SDK,
  không tuyên bố giao thức/thư viện là mã tự sáng tạo.
- Gói không kèm thư viện bên thứ ba hay venv; phụ thuộc được cài từ requirements.
- Có sử dụng AI hỗ trợ lập trình, biên tập và kiểm tra. Người thực hiện chịu
  trách nhiệm hiểu mã, kiểm chứng số liệu/nguồn và giải thích trong bảo vệ.

Mã nguồn và dữ liệu đã chốt đến 23/11/2026. Báo cáo và video sẽ hoàn thiện
từ chính bộ này, không thay số liệu để làm đẹp kết quả. Chưa gọi toàn bộ hồ sơ
là hoàn tất khi chưa có báo cáo và bằng chứng trình diễn.

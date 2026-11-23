"""Giao diện so sánh thanh khoản và mô phỏng sổ lệnh của 5 cổ phiếu ngân hàng."""
import sqlite3
from datetime import datetime, time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from analytics import compare_latest, daily_summary, minute_samples, summarize
from finance import indicators, simulate
from settings import DB_PATH, DEMO_PATH, SYMBOLS
from storage import VN_TIME, history_dates, read_health, read_history


def show_number(value, digits=0, suffix=""):
    return "Chưa xác định" if value is None or pd.isna(value) else f"{value:,.{digits}f}{suffix}"


def apply_visual_style():
    """Chỉ thay cách trình bày; không thay dữ liệu hay công thức."""
    st.markdown("""
    <style>
    :root {--neo-ink:#163047; --neo-teal:#087f8c; --neo-line:#e0e8ed;}
    .stApp {background:#f5f8fa; color:#163047;}
    .block-container {max-width:1480px; padding-top:2.2rem; padding-bottom:3rem;}
    [data-testid="stHeader"] {background:rgba(245,248,250,.95);}
    [data-testid="stSidebar"] {background:#edf3f6; border-right:1px solid #dce6ec;}
    [data-testid="stSidebar"] h2 {font-size:1.15rem; color:#163047;}
    [data-testid="stSidebar"] label {color:#243f52;}
    h1,h2,h3 {color:#163047; letter-spacing:-.025em;}
    h2 {font-size:1.55rem !important;}
    h3 {font-size:1.18rem !important;}
    [data-testid="stMetric"] {background:white; border:1px solid #e0e8ed;
      border-radius:16px; padding:18px 20px; min-height:118px;
      box-shadow:0 3px 12px rgba(22,48,71,.035);}
    [data-testid="stMetricLabel"] {color:#526b7a; font-size:.85rem;}
    [data-testid="stMetricValue"] {color:#163047; font-size:clamp(1.4rem,2.2vw,2.15rem); font-weight:650;}
    [data-baseweb="tab-list"] {gap:8px; padding:6px; background:#eaf0f4;
      border-radius:12px; margin:22px 0 14px; flex-wrap:wrap;}
    [data-baseweb="tab"] {border-radius:8px; padding:10px 18px; height:auto; color:#526b7a;}
    [data-baseweb="tab"][aria-selected="true"] {background:white; color:#087f8c;
      box-shadow:0 2px 7px rgba(22,48,71,.07);}
    [data-baseweb="tab-highlight"], [data-baseweb="tab-border"] {display:none;}
    [data-testid="stDataFrame"] {border-radius:12px; border:1px solid #e0e8ed; overflow:hidden;}
    [data-testid="stPlotlyChart"] {background:white; border:1px solid #e0e8ed;
      border-radius:16px; padding:8px; margin-top:12px;}
    [data-testid="stExpander"] {background:white; border-radius:12px;}
    [data-testid="stAlert"] {border-radius:12px;}
    [data-testid="stAlert"] p {color:#243f52;}
    .stButton>button, .stDownloadButton>button {border-radius:10px; border-color:#c6d9df;}
    .stButton>button:hover, .stDownloadButton>button:hover {border-color:#087f8c; color:#087f8c;}
    .neo-hero {background:linear-gradient(115deg,#102d42,#164d5b); border-radius:22px;
      padding:28px 32px; margin-bottom:18px; color:#fff; position:relative; overflow:hidden;}
    .neo-eyebrow {color:#94d9d4; font-size:.73rem; letter-spacing:.16em; font-weight:700;}
    .neo-hero h1 {color:white; margin:8px 0 6px; font-size:clamp(1.9rem,3vw,2.8rem); line-height:1.15;}
    .neo-hero p {color:#d4e5eb; max-width:850px; font-size:1rem; margin:0 0 18px;}
    .neo-chip {display:inline-block; border:1px solid #47717d; background:#214e5c;
      padding:5px 12px; border-radius:20px; margin:0 6px 4px 0; color:#edf9fa; font-size:.78rem;}
    .neo-side-label {font-weight:750; color:#087f8c; font-size:.77rem; letter-spacing:.12em;
      margin-bottom:6px;}
    .neo-footer {border-top:1px solid #dce6ec; margin-top:28px; padding-top:15px;
      color:#647b88; font-size:.8rem; line-height:1.6;}
    @media(max-width:700px) {.neo-hero {padding:22px;} .block-container {padding-top:1rem;}
      [data-baseweb="tab"] {padding:8px 10px;} [data-testid="stMetric"] {padding:14px;}}
    </style>
    """, unsafe_allow_html=True)


def style_chart(chart):
    chart.update_layout(
        template="plotly_white", paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        font=dict(family="Arial, sans-serif", size=13, color="#526b7a"),
        title_font=dict(size=18, color="#163047"),
        margin=dict(l=24, r=24, t=72, b=30), height=390,
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="right", x=1),
        hoverlabel=dict(bgcolor="#163047", font_color="white"),
    )
    chart.update_xaxes(showgrid=False, zeroline=False, linecolor="#e0e8ed")
    chart.update_yaxes(gridcolor="#edf2f5", zeroline=False,
                       tickformat=".3f" if chart.layout.yaxis.title.text == "Spread (%)" else ",~s")
    return chart


def show_table(frame, **kwargs):
    """Định dạng số và nhãn trống, giữ nguyên DataFrame đầu vào."""
    # Giá gốc có thể trộn chuỗi (ATO/ATC) và số. Chỉ chuẩn hóa
    # kiểu hiển thị của bảng để Arrow đọc được, không sửa stock hay phép tính.
    frame = frame.copy()
    for price_column in ("Giá mua", "Giá bán"):
        if price_column in frame:
            frame[price_column] = frame[price_column].astype("string")
    config = {}
    for name in frame.columns:
        if name in ("Spread (%)", "Spread trung vị (%)", "Spread P90 (%)", "Tác động giá (%)", "Tác động (%)"):
            config[name] = st.column_config.NumberColumn(name, format="%.4f")
        elif name in ("Giá bình quân (đồng)", "Giá bình quân"):
            config[name] = st.column_config.NumberColumn(name, format="%.2f")
        elif name in ("Hạng tác động giá", "Mức", "KL dự kiến", "KL bao phủ", "KL còn thiếu", "Phút có quan sát", "Bản ghi trong khung"):
            config[name] = st.column_config.NumberColumn(name, format="%d")
        elif "triệu đồng" in name or "Lệch mốc" in name:
            config[name] = st.column_config.NumberColumn(name, format="%.1f")
    st.dataframe(frame, column_config=config, **kwargs)


def main(db_path=DB_PATH, demo_path=DEMO_PATH):
    st.set_page_config(page_title="Bank Liquidity Lab", page_icon="📊", layout="wide")
    apply_visual_style()
    st.markdown("""
    <section class="neo-hero">
      <div class="neo-eyebrow">NEO API / PHÂN TÍCH THANH KHOẢN</div>
      <h1>Bank Liquidity Lab</h1>
      <p>Đọc độ sâu thị trường. So sánh quy mô giao dịch.
      Hiểu phần khối lượng được bao phủ qua ba mức giá.</p>
      <span class="neo-chip">ACB</span><span class="neo-chip">MBB</span>
      <span class="neo-chip">TCB</span><span class="neo-chip">VPB</span>
      <span class="neo-chip">STB</span>
    </section>
    """, unsafe_allow_html=True)
    st.caption("Dành cho nhà đầu tư cá nhân và người học • Công cụ học thuật, không phải khuyến nghị đầu tư • Không gửi lệnh thật")
    st.sidebar.markdown('<div class="neo-side-label">BANK LIQUIDITY LAB</div>', unsafe_allow_html=True)
    st.sidebar.header("Thiết lập phân tích")
    mode = st.sidebar.selectbox("Bộ dữ liệu", ["Dữ liệu NEO trên máy", "Dữ liệu mô phỏng để học cách dùng"],
        help="NEO trên máy là dữ liệu thật đã lưu. Bộ mô phỏng dùng dữ liệu dựng có nhãn, chỉ để học và kiểm thử.")
    demo = mode.startswith("Dữ liệu mô phỏng")
    path = demo_path if demo else db_path
    if demo:
        st.warning("DỮ LIỆU MÔ PHỎNG — các số liệu được dựng để kiểm thử và học cách dùng, không phải kết quả thị trường.")
    else:
        st.info("Đang phân tích dữ liệu NEO đã lưu. Thời điểm nhận bản ghi được hiển thị để đánh giá độ mới.")
    source = st.sidebar.selectbox("Nguồn bản ghi", ["REST", "WebSocket"],
        help="REST là ảnh chụp từ yêu cầu HTTP; WebSocket là bản tin đã nhận khi chạy bộ thu. Danh sách ngày phụ thuộc nguồn. Đổi nguồn không thu thêm dữ liệu.")
    st.sidebar.caption("Muốn xem các lần thu 30 phút: chọn WebSocket. Ngày được lọc theo nguồn đang chọn.")
    st.sidebar.button("Đọc lại dữ liệu")
    if not path.is_file():
        st.warning("Chưa có cơ sở dữ liệu của bộ dữ liệu đang chọn.")
        st.code("python make_demo.py" if demo else "python collect_rest.py")
        st.stop()
    try:
        dates = history_dates(path, source, SYMBOLS)
    except sqlite3.Error:
        st.error("Chưa đọc được SQLite. Kiểm tra đường dẫn hoặc thử đọc lại sau.")
        st.stop()
    if not dates:
        st.warning(f"Nguồn {source} chưa có bản ghi đọc được cho năm mã. Chọn nguồn khác hoặc chạy bộ thu.")
        st.stop()
    date = st.sidebar.selectbox("Ngày thu thập (UTC+7)", dates)
    try:
        day_records = {}
        invalid = 0
        for bank in SYMBOLS:
            rows, count = read_history(path, source, bank, limit=None, allow_demo=demo, day=date)
            day_records[bank] = rows
            invalid += count
    except (sqlite3.Error, ValueError):
        st.error("Chưa đọc được dữ liệu của ngày đã chọn. Kiểm tra SQLite hoặc thử đọc lại.")
        st.stop()
    available_symbols = [symbol for symbol, rows in day_records.items() if rows]
    if not available_symbols:
        st.warning("Ngày này chưa có bản ghi hợp lệ cho bộ dữ liệu đang chọn. Thử ngày khác; dữ liệu lỗi hoặc mô phỏng có thể đã bị loại.")
        st.stop()
    symbol = st.sidebar.selectbox("Mã phân tích chi tiết", available_symbols)
    direction = st.sidebar.radio("Chiều mô phỏng", ["Mua", "Bán"], horizontal=True)
    quantity = st.sidebar.number_input("Khối lượng dự kiến (cổ phiếu)", min_value=1, max_value=1000000000, value=100000, step=100)
    max_skew = st.sidebar.number_input("Độ lệch giờ nhận tối đa để xếp hạng (giây)", min_value=0, max_value=3600, value=60, step=10)
    st.sidebar.caption("Đây là tham số đồng bộ thời điểm so sánh, không phải ngưỡng rủi ro tài chính.")
    records = day_records[symbol]
    latest = records[-1]
    stock = latest["stock"]
    values = indicators(stock)
    simulation = simulate(stock, direction, quantity)
    comparison, anchor = compare_latest(day_records, direction, quantity, max_skew)
    st.subheader(f"{symbol} · Tổng quan thanh khoản")
    st.caption(f"Bản ghi cuối trong ngày đã chọn • Nguồn {source} | Nhận lúc {latest['received']:%d/%m/%Y %H:%M:%S} UTC+7 | {len(records):,} bản ghi của mã trong ngày")
    if stock.get("tradingDate"):
        st.caption(f"Ngày giao dịch do NEO cung cấp: {stock['tradingDate']}")
    cards = st.columns(4)
    cards[0].metric("Spread", show_number(values["spread"], 3, "%"))
    cards[1].metric("Chào mua ba mức", show_number(None if values["bid_value"] is None else values["bid_value"] / 1e6, 1, " tr.đ"))
    cards[2].metric("Chào bán ba mức", show_number(None if values["ask_value"] is None else values["ask_value"] / 1e6, 1, " tr.đ"))
    cards[3].metric("Mất cân bằng", show_number(values["imbalance"], 3))
    overview, execution, history, quality = st.tabs(["So sánh 5 mã", "Mô phỏng ba mức giá", "Lịch sử & thống kê", "Chất lượng & phương pháp"])

    with overview:
        st.write(f"Cùng giả định **{direction.lower()} {quantity:,} cổ phiếu** cho mỗi mã. Mốc nhận mới nhất là **{anchor:%H:%M:%S} UTC+7**.")
        st.caption("Hạng tác động giá chỉ dành cho bản ghi đủ dữ liệu, đủ khối lượng và trong giới hạn lệch giờ nhận. Hạng thấp hơn nghĩa là tác động giá ước tính nhỏ hơn trong phép mô phỏng.")
        ordered = comparison.sort_values("Hạng tác động giá", na_position="last") if "Hạng tác động giá" in comparison else comparison
        visible = [name for name in ("Mã", "Trạng thái", "Spread (%)", "Giá bình quân (đồng)",
                   "Tác động giá (%)", "Hạng tác động giá", "Giờ nhận (UTC+7)",
                   "Lệch mốc mới nhất (s)") if name in ordered]
        show_table(ordered[visible], hide_index=True, width="stretch")
        with st.expander("Chi tiết độ sâu và khối lượng bao phủ từng mã"):
            show_table(ordered, hide_index=True, width="stretch")
        if not comparison["Đủ điều kiện"].any():
            st.info("Chưa có mã đủ điều kiện xếp hạng với thiết lập hiện tại.")
        chart = go.Figure()
        for column, label, color in (("Chào mua (triệu đồng)", "Chào mua", "#087f8c"), ("Chào bán (triệu đồng)", "Chào bán", "#e39764")):
            if column in comparison:
                chart.add_bar(name=label, x=comparison["Mã"], y=comparison[column], marker_color=color)
        chart.update_layout(barmode="group", yaxis_title="Triệu đồng", title="Giá trị chào ba mức của các bản ghi đang so sánh")
        st.plotly_chart(style_chart(chart), width="stretch", config={"displaylogo": False})
        st.caption("Đọc cột giờ nhận và trạng thái cùng biểu đồ. Các cột có thể thuộc thời điểm khác nhau trong ngày đã chọn.")

    with execution:
        st.write("Giả định ảnh chụp sổ lệnh giữ nguyên trong toàn bộ phép tính. Giá trị ước tính chưa gồm phí và thuế.")
        book = pd.DataFrame({
            "Mức": [1, 2, 3],
            "Giá mua": [stock.get(f"bidPrice{i}") for i in (1, 2, 3)],
            "KL mua": [stock.get(f"bidVol{i}") for i in (1, 2, 3)],
            "Giá bán": [stock.get(f"askPrice{i}") for i in (1, 2, 3)],
            "KL bán": [stock.get(f"askVol{i}") for i in (1, 2, 3)],
        })
        show_table(book, hide_index=True, width="stretch")
        if simulation["status"] == "unavailable":
            st.warning(simulation["reason"])
        else:
            if simulation["status"] == "full":
                st.success(f"Ba mức quan sát bao phủ đủ {quantity:,} cổ phiếu trong phép mô phỏng.")
            else:
                st.warning(f"Chỉ bao phủ {simulation['filled']:,}/{quantity:,} cổ phiếu. Còn {simulation['unfilled']:,} cổ phiếu chưa thể ước tính.")
            result_cards = st.columns(3)
            result_cards[0].metric("Giá bình quân phần bao phủ", show_number(simulation["average_price"], 2, " đ"))
            result_cards[1].metric("Giá trị phần bao phủ", show_number(simulation["notional"], 0, " đ"))
            result_cards[2].metric("Tác động so với giá tốt nhất", show_number(simulation["impact_pct"], 4, "%"))
            st.write(f"Độ bao phủ lượng chào = **{simulation['coverage']:.1%}**. Tỷ lệ khối lượng được phân bổ = **{simulation['fill_ratio']:.1%}**.")
            if simulation["status"] == "partial":
                st.info(f"Ba mức đối ứng chỉ bao phủ {simulation['fill_ratio']:.1%} lượng {direction.lower()} dự kiến. Giá bình quân bên trên chỉ tính cho {simulation['filled']:,} cổ phiếu đó; phần còn thiếu chưa có giá ước tính.")
            else:
                used = len(simulation["fills"])
                st.info(f"Phép mô phỏng sử dụng {used} mức giá để bao phủ {quantity:,} cổ phiếu. Giá bình quân phản ánh lượng phân bổ tại từng mức, chưa gồm phí và thuế.")
            show_table(pd.DataFrame(simulation["fills"]), hide_index=True, width="stretch")
            st.caption("Tác động giá dương là mức giá bất lợi thêm so với giá chào tốt nhất cùng phía. Khi chỉ bao phủ một phần, chỉ số chỉ áp dụng cho phần đó.")
        scenarios = []
        for q in sorted({1000, 10000, 100000, int(quantity)}):
            estimate = simulate(stock, direction, q)
            scenarios.append({"KL dự kiến": q, "KL bao phủ": estimate["filled"], "KL còn thiếu": estimate["unfilled"],
                              "Giá bình quân": estimate["average_price"], "Tác động (%)": estimate["impact_pct"],
                              "Kết quả": {"full": "Đủ", "partial": "Một phần", "unavailable": "Chưa tính được"}[estimate["status"]]})
        st.subheader("So sánh quy mô giao dịch trên cùng sổ lệnh")
        show_table(pd.DataFrame(scenarios), hide_index=True, width="stretch")

    with history:
        samples = minute_samples(records)
        stats = summarize(samples)
        columns = st.columns(4)
        columns[0].metric("Phút có quan sát", stats["minutes"])
        columns[1].metric("Mẫu phút đủ chỉ số", show_number(stats["valid_pct"], 1, "%"))
        columns[2].metric("Spread trung vị", show_number(stats["median_spread"], 3, "%"))
        columns[3].metric("Spread phân vị 90%", show_number(stats["p90_spread"], 3, "%"))
        st.caption("Mỗi phút giữ nguyên bản ghi cuối cùng của mã. Tỷ lệ đủ chỉ số tính trên các phút có quan sát. Thống kê mô tả mẫu đã thu thập.")
        depth_stats = st.columns(2)
        depth_stats[0].metric("Trung vị độ sâu mua (CP)", show_number(stats["median_bid"]))
        depth_stats[1].metric("Trung vị độ sâu bán (CP)", show_number(stats["median_ask"]))
        minute_index = pd.date_range(samples["minute"].min(), samples["minute"].max(), freq="1min")
        plotted = samples.set_index("minute").reindex(minute_index)
        graph = go.Figure(go.Scatter(x=plotted.index.tz_localize(None), y=plotted["spread"], mode="lines+markers", connectgaps=False, name="Spread", line=dict(color="#087f8c", width=2.5), marker=dict(size=5)))
        graph.update_layout(title="Spread theo phút", xaxis_title="Giờ Việt Nam (UTC+7)", yaxis_title="Spread (%)")
        st.plotly_chart(style_chart(graph), width="stretch", config={"displaylogo": False})
        if len(samples) < 2:
            st.info("Mới có một phút quan sát. Cần thu thêm để phân tích diễn biến.")
        st.caption("Các khoảng trống không được điền tiếp từ bản ghi cũ. Khoảng nghỉ thị trường cũng có thể tạo khoảng trống.")
        show_table(samples.rename(columns={"minute": "Phút UTC+7", "spread": "Spread (%)", "bid": "Độ sâu mua", "ask": "Độ sâu bán"}), hide_index=True, width="stretch")
        st.subheader("Thống kê cùng ngày của năm mã")
        daily_rows = []
        for bank, items in day_records.items():
            daily = summarize(minute_samples(items))
            daily_rows.append({"Mã": bank, "Phút có quan sát": daily["minutes"],
                               "Mẫu đủ chỉ số (%)": daily["valid_pct"],
                               "Spread trung vị (%)": daily["median_spread"],
                               "Spread P90 (%)": daily["p90_spread"],
                               "Trung vị KL mua": daily["median_bid"],
                               "Trung vị KL bán": daily["median_ask"]})
        show_table(pd.DataFrame(daily_rows), hide_index=True, width="stretch")
        st.caption("Các mã có thể được quan sát trong những khoảng khác nhau của ngày. Đọc kèm số phút có dữ liệu, chưa diễn giải như so sánh toàn phiên.")

        st.subheader("Tổng hợp nhiều ngày trong cùng khung giờ")
        st.caption("Dữ liệu không tự tăng thành nhiều phiên: mỗi ngày cần có bản tin thật đã thu. Chọn cùng khung giờ để so sánh các khoảng quan sát tương đương.")
        if st.checkbox("Hiện bảng tổng hợp nhiều ngày"):
            chosen = st.multiselect("Ngày cần tổng hợp", dates, default=dates[:5])
            left, right = st.columns(2)
            start = left.time_input("Từ giờ (UTC+7)", value=time(11, 5), step=60)
            end = right.time_input("Đến trước giờ (UTC+7)", value=time(11, 25), step=60)
            if start >= end:
                st.warning("Giờ bắt đầu phải trước giờ kết thúc trong cùng ngày.")
            elif not chosen:
                st.info("Chọn ít nhất một ngày để tổng hợp.")
            else:
                frames = []
                try:
                    for selected_day in sorted(chosen):
                        rows_by_bank, errors_by_bank = {}, {}
                        for bank in SYMBOLS:
                            rows, errors = read_history(path, source, bank, limit=None,
                                                        allow_demo=demo, day=selected_day)
                            rows_by_bank[bank], errors_by_bank[bank] = rows, errors
                        frames.append(daily_summary(selected_day, rows_by_bank, start, end, errors_by_bank))
                    summary = pd.concat(frames, ignore_index=True)
                    show_table(summary, hide_index=True, width="stretch")
                    st.download_button("Tải bảng tổng hợp CSV", summary.to_csv(index=False).encode("utf-8-sig"),
                                       file_name=f"tong_hop_{source}_{start:%H%M}_{end:%H%M}.csv", mime="text/csv")
                    st.caption(f"Khung yêu cầu: [{start:%H:%M}, {end:%H:%M}) UTC+7. Phút đủ chỉ số tính trên phút có quan sát, không phải toàn khung hay toàn phiên. Ngày/mã không có dữ liệu vẫn có hàng với 0 bản ghi; chỉ số để trống. Lặp nội dung được đếm trong khung riêng từng mã; bản lỗi cấu trúc được đếm cho cả ngày vì không phải lỗi nào cũng định vị được giờ hợp lệ.")
                except (sqlite3.Error, ValueError):
                    st.error("Chưa tổng hợp được các ngày đã chọn. Thử đọc lại dữ liệu.")

    with quality:
        st.write(f"Nguồn đang xem có **{invalid}** bản ghi lỗi cấu trúc/thời gian bị bỏ qua trong các hàng truy vấn được cho ngày đã chọn. Ngày được lọc trong SQLite trước khi đọc, không cắt ở 10.000 bản gần nhất. Timestamp không xác định được ngày không nằm trong thống kê ngày này.")
        st.write("Một bản tin thiếu trường được giữ trạng thái chưa xác định, không ghép giá trị từ các bản tin khác để làm đầy sổ lệnh.")
        if not demo:
            try:
                health = read_health(path)
            except (sqlite3.Error, ValueError):
                health = None
            if health:
                st.subheader("Lần chạy bộ thu WebSocket gần nhất")
                labels = {"starting": "Khởi tạo", "connecting": "Đang kết nối", "syncing": "Đang đồng bộ", "collecting": "Đang thu", "reconnecting": "Đang kết nối lại", "completed": "Đã kết thúc", "cancelled": "Đã dừng", "error": "Gặp lỗi"}
                st.write(f"Trạng thái ghi nhận: **{labels.get(health['status'], health['status'])}**. Cập nhật lúc **{health['updated_at']}**.")
                updated = datetime.fromisoformat(health["updated_at"])
                age = (datetime.now(VN_TIME) - updated).total_seconds()
                if health["status"] in ("collecting", "connecting", "syncing", "reconnecting") and age > 60:
                    st.warning("Trạng thái bộ thu đã hơn 60 giây chưa cập nhật. Kiểm tra Terminal để xác nhận tiến trình còn chạy.")
                show_table(pd.DataFrame([{"Đã lưu": health.get("saved"), "Lặp liên tiếp": health.get("repeated"), "Lỗi giải mã": health.get("malformed"), "Kết nối lại": health.get("reconnects")}]), hide_index=True)
                st.write("Số bản tin theo mã", health.get("per_symbol", {}))
            else:
                st.info("Chưa có nhật ký từ bộ thu v2.")
        st.subheader("Công thức và giả định")
        st.markdown("""
- **Spread (%)** = (ask1 − bid1) / ((ask1 + bid1) / 2) × 100.
- **Độ sâu** = tổng khối lượng tại ba mức của mỗi bên.
- **Giá trị chào** = tổng giá × khối lượng tại ba mức.
- **Mất cân bằng** = (độ sâu mua − độ sâu bán) / tổng độ sâu hai bên.
- **Giá bình quân mô phỏng** = tổng giá trị phân bổ / khối lượng được phân bổ.
- **Tác động giá mua (%)** = (giá bình quân − giá bán tốt nhất có lượng chào) / giá bán tốt nhất × 100.
- **Tác động giá bán (%)** = (giá mua tốt nhất có lượng chào − giá bình quân) / giá mua tốt nhất × 100.
""")
        st.write("Sổ lệnh có thể đổi trước khi giao dịch. Tính toán chưa mô hình hóa thời gian khớp, thứ tự ưu tiên, phí, thuế, lô giao dịch hoặc lệnh ẩn. Chỉ so sánh năm mã và thời gian đã quan sát.")
        st.write("Bộ thu đánh dấu lặp liên tiếp để báo cáo nhưng giữ bản tin gốc. Khi không có dấu thời gian nguồn trong stockInfo, chưa xác định được độ trễ hoặc thứ tự phát sinh tại máy chủ. Trục thời gian sử dụng giờ nhận.")
        st.write("Xếp hạng tác động giá là so sánh có điều kiện trên sổ lệnh tĩnh, không phải xếp hạng chất lượng doanh nghiệp hoặc tín hiệu mua/bán.")

    st.markdown('<div class="neo-footer">BANK LIQUIDITY LAB · NEO API<br>Dữ liệu đã lưu; thời điểm nhận được hiển thị theo UTC+7. Mô phỏng trên sổ lệnh tĩnh, chưa gồm phí và thuế.</div>', unsafe_allow_html=True)


if __name__ == "__main__":
    main()

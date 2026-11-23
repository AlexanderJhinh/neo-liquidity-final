"""Mỗi phút lấy nguyên bản ghi cuối, không điền tiếp giá trị vào phút trống."""
import json
import pandas as pd

from finance import indicators, simulate


def daily_summary(day, records_by_symbol, start, end, invalid_counts=None):
    """Một hàng/ngày/mã, chỉ dùng khung [start, end) UTC+7 người dùng chọn."""
    if start >= end:
        raise ValueError("Gio bat dau phai truoc gio ket thuc trong cung ngay")
    output = []
    for symbol, records in records_by_symbol.items():
        selected = sorted((r for r in records
                           if r["received"].date().isoformat() == day
                           and start <= r["received"].time() < end),
                          key=lambda r: (r["received"], r["id"]))
        repeated = 0
        previous = None
        for row in selected:
            digest = json.dumps(row["stock"], sort_keys=True, ensure_ascii=False)
            repeated += previous == digest
            previous = digest
        stats = summarize(minute_samples(selected))
        output.append({
            "Ngày UTC+7": day, "Mã": symbol, "Bản ghi trong khung": len(selected),
            "Nhận đầu tiên": selected[0]["received"].strftime("%H:%M:%S") if selected else None,
            "Nhận cuối cùng": selected[-1]["received"].strftime("%H:%M:%S") if selected else None,
            "Phút có quan sát": stats["minutes"], "Mẫu phút đủ chỉ số (%)": stats["valid_pct"],
            "Spread trung vị (%)": stats["median_spread"], "Spread P90 (%)": stats["p90_spread"],
            "Trung vị KL mua (CP)": stats["median_bid"], "Trung vị KL bán (CP)": stats["median_ask"],
            "Lặp nội dung trong khung": repeated,
            "Bản lỗi cấu trúc cả ngày": (invalid_counts or {}).get(symbol, 0),
        })
    return pd.DataFrame(output)


def minute_samples(records):
    last = {}
    for row in sorted(records, key=lambda r: (r["received"], r["id"])):
        minute = row["received"].replace(second=0, microsecond=0)
        last[minute] = row
    rows = []
    for minute, row in sorted(last.items()):
        metrics = indicators(row["stock"])
        rows.append({"minute": minute, **metrics})
    return pd.DataFrame(rows)


def summarize(samples):
    if samples.empty:
        return {"minutes": 0, "valid_pct": None, "median_spread": None, "p90_spread": None,
                "median_bid": None, "median_ask": None}
    spread = samples["spread"].dropna()
    return {
        "minutes": len(samples),
        "valid_pct": float(samples["complete"].mean() * 100),
        "median_spread": float(spread.median()) if not spread.empty else None,
        "p90_spread": float(spread.quantile(.9)) if not spread.empty else None,
        "median_bid": float(samples["bid"].dropna().median()) if samples["bid"].notna().any() else None,
        "median_ask": float(samples["ask"].dropna().median()) if samples["ask"].notna().any() else None,
    }


def compare_latest(records_by_symbol, direction, quantity, max_skew):
    """Xếp hạng tác động giá chỉ cho ảnh chụp đủ lượng và gần mốc mới nhất."""
    available = [rows[-1] for rows in records_by_symbol.values() if rows]
    anchor = max((row["received"] for row in available), default=None)
    output = []
    for symbol, records in records_by_symbol.items():
        if not records:
            output.append({"Mã": symbol, "Trạng thái": "Chưa có dữ liệu", "Đủ điều kiện": False})
            continue
        latest = records[-1]
        metrics = indicators(latest["stock"])
        result = simulate(latest["stock"], direction, quantity)
        skew = (anchor - latest["received"]).total_seconds()
        eligible = skew <= max_skew and result["status"] == "full" and metrics["complete"]
        status = "Đủ khối lượng" if result["status"] == "full" else "Chỉ bao phủ một phần"
        if result["status"] == "unavailable":
            status = "Thiếu hoặc sai sổ lệnh"
        elif not metrics["complete"]:
            status += " · Thiếu chỉ số so sánh"
        if skew > max_skew:
            # Giữ trạng thái bao phủ: một mã có thể vừa thiếu lượng vừa lệch giờ.
            status += " · Lệch thời điểm so sánh"
        output.append({
            "Mã": symbol, "Trạng thái": status, "Đủ điều kiện": eligible,
            "Giờ nhận (UTC+7)": latest["received"].strftime("%H:%M:%S"),
            "Lệch mốc mới nhất (s)": round(skew, 1),
            "Spread (%)": metrics["spread"], "Chào mua (triệu đồng)": None if metrics["bid_value"] is None else metrics["bid_value"] / 1e6,
            "Chào bán (triệu đồng)": None if metrics["ask_value"] is None else metrics["ask_value"] / 1e6,
            "Mất cân bằng": metrics["imbalance"], "KL được bao phủ": result["filled"],
            "KL còn thiếu": result["unfilled"], "Giá bình quân (đồng)": result["average_price"],
            "Tác động giá (%)": result["impact_pct"],
        })
    frame = pd.DataFrame(output)
    if "Tác động giá (%)" in frame:
        ranked = frame["Tác động giá (%)"].where(frame["Đủ điều kiện"])
        frame["Hạng tác động giá"] = ranked.rank(method="min", ascending=True).astype("Int64")
    return frame, anchor


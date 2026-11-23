"""Công thức và mô phỏng sổ lệnh, độc lập với giao diện và API."""
import math


def number(value, volume=False):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(result) or result < 0:
        return None
    if volume and not result.is_integer():
        return None
    return result


def book_levels(record, side):
    """Ba mức có thứ tự hợp lệ. Mức có khối lượng 0 không cần giá."""
    if side not in ("bid", "ask"):
        raise ValueError("side phai la bid hoac ask")
    levels = []
    previous = None
    for level in (1, 2, 3):
        volume = number(record.get(f"{side}Vol{level}"), volume=True)
        price = number(record.get(f"{side}Price{level}"))
        if volume is None:
            return None, f"Thiếu hoặc sai khối lượng mức {level}."
        if volume == 0:
            levels.append({"level": level, "price": price, "volume": 0})
            continue
        if price is None or price <= 0:
            return None, f"Giá mức {level} thiếu, sai hoặc đang là ATO/ATC."
        if previous is not None:
            out_of_order = price < previous if side == "ask" else price > previous
            if out_of_order:
                return None, "Thứ tự giá trong sổ lệnh không hợp lệ."
        previous = price
        levels.append({"level": level, "price": price, "volume": int(volume)})
    return levels, ""


def indicators(record):
    result = {"spread": None, "imbalance": None}
    for side in ("bid", "ask"):
        volumes = [number(record.get(f"{side}Vol{i}"), volume=True) for i in (1, 2, 3)]
        result[side] = None if any(v is None for v in volumes) else int(sum(volumes))
        levels, _ = book_levels(record, side)
        result[f"{side}_value"] = None if levels is None else math.fsum(
            item["price"] * item["volume"] for item in levels if item["volume"] > 0
        )
    bid = number(record.get("bidPrice1"))
    ask = number(record.get("askPrice1"))
    if bid is not None and ask is not None and 0 < bid <= ask:
        result["spread"] = (ask - bid) / ((bid + ask) / 2) * 100
    buy, sell = result["bid"], result["ask"]
    if buy is not None and sell is not None and buy + sell > 0:
        result["imbalance"] = (buy - sell) / (buy + sell)
    result["complete"] = all(result[key] is not None for key in (
        "spread", "imbalance", "bid_value", "ask_value"
    ))
    return result


def simulate(record, direction, quantity):
    """Quét tối đa ba mức trên ảnh chụp sổ lệnh tĩnh, chưa gồm phí."""
    q = number(quantity, volume=True)
    if q is None or q <= 0:
        raise ValueError("Khoi luong phai la so nguyen duong")
    if direction not in ("Mua", "Bán"):
        raise ValueError("Huong giao dich phai la Mua hoac Ban")
    side = "ask" if direction == "Mua" else "bid"
    levels, reason = book_levels(record, side)
    result = {
        "status": "unavailable", "reason": reason, "requested": int(q),
        "filled": None, "unfilled": None, "average_price": None,
        "notional": None, "best_price": None, "impact_pct": None,
        "extra_cost": None, "coverage": None, "fill_ratio": None, "fills": [],
    }
    bid, ask = number(record.get("bidPrice1")), number(record.get("askPrice1"))
    if bid is not None and ask is not None and bid > ask:
        result["reason"] = "Giá mua tốt nhất lớn hơn giá bán tốt nhất."
        return result
    if levels is None:
        return result
    remaining = int(q)
    fills = []
    for item in levels:
        take = min(remaining, item["volume"])
        if take > 0:
            fills.append({
                "Mức": item["level"], "Giá (đồng)": item["price"],
                "KL mô phỏng": take, "Giá trị (đồng)": take * item["price"],
            })
            remaining -= take
        if remaining == 0:
            break
    filled = int(q) - remaining
    total = math.fsum(row["Giá trị (đồng)"] for row in fills)
    best = next((item["price"] for item in levels if item["volume"] > 0), None)
    average = total / filled if filled else None
    result.update(
        status="full" if remaining == 0 else "partial", reason="",
        filled=filled, unfilled=remaining, average_price=average,
        notional=total, best_price=best, fills=fills,
        coverage=sum(item["volume"] for item in levels) / q,
        fill_ratio=filled / q,
    )
    if filled:
        sign = 1 if direction == "Mua" else -1
        result["impact_pct"] = sign * (average - best) / best * 100
        result["extra_cost"] = sign * (total - best * filled)
    return result


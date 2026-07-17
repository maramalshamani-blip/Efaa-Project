"""
comparison_engine.py
-----------------------
مقارنة الشهر الحالي بالشهر السابق لكل فئة/مجموعة — يعطي إحساس اتجاه
(تحسّن/تراجع) بدل أرقام مجردة.
"""

from __future__ import annotations


def compare_totals(current: dict[str, float], previous: dict[str, float]) -> list[dict]:
    """
    يقارن قاموسين (فئة → مبلغ) للشهر الحالي والسابق، ويرجع قائمة فروقات
    مرتبة من الأكبر تغييراً للأصغر.
    """
    all_keys = set(current.keys()) | set(previous.keys())
    result = []
    for key in all_keys:
        cur = current.get(key, 0.0)
        prev = previous.get(key, 0.0)
        if prev > 0:
            delta_pct = round((cur - prev) / prev * 100, 1)
        else:
            delta_pct = 100.0 if cur > 0 else 0.0
        result.append({
            "name": key,
            "current": round(cur, 2),
            "previous": round(prev, 2),
            "delta_pct": delta_pct,
            "direction": "up" if delta_pct > 0 else ("down" if delta_pct < 0 else "flat"),
        })

    result.sort(key=lambda x: abs(x["delta_pct"]), reverse=True)
    return result

"""
budget_engine.py
-----------------
يحسب توزيع الميزانية (احتياجات/رغبات/ادخار) وملخص الصرف انطلاقاً من
قائمة عمليات مصنّفة بالفعل (بعد ما تمر على categorizer.classify_transaction).

هذا يغذي مباشرة شاشة "تحليل الميزانية" اللي صممناها سابقاً:
- إجمالي الدخل
- إجمالي الصرف
- توزيع الصرف حسب المجموعة (لرسم الدونات)
- توزيع الصرف حسب الفئة التفصيلية (لبطاقات الفئات)
"""

from __future__ import annotations
from .categorizer import classify_transaction, get_budget_group, Category


def build_budget_summary(raw_transactions: list[dict]) -> dict:
    """
    يأخذ عمليات خام (فيها merchant_name و amount) ويرجع ملخص كامل:

    {
        "total_income": 6000.0,
        "total_spent": 3650.0,
        "remaining": 2350.0,
        "savings_rate_pct": 39.2,
        "group_totals": {"احتياجات": 2500.0, "رغبات": 1500.0, "ادخار": 0.0},
        "group_percentages": {"احتياجات": 62.5, "رغبات": 37.5, "ادخار": 0.0},
        "category_totals": {"طعام ومطاعم": 320.0, ...},
        "transactions": [ ...نفس العمليات لكن مع مفتاح category... ]
    }
    """
    classified = [classify_transaction(t) for t in raw_transactions]

    total_income = sum(t["amount"] for t in classified if t["amount"] > 0)
    total_spent = sum(-t["amount"] for t in classified if t["amount"] < 0)

    group_totals: dict[str, float] = {}
    category_totals: dict[str, float] = {}

    for t in classified:
        if t["amount"] >= 0:
            continue  # الدخل ما يدخل في توزيع المصروفات
        category = t["category"]
        group = get_budget_group(category)

        category_totals[category] = category_totals.get(category, 0.0) + (-t["amount"])
        group_totals[group] = group_totals.get(group, 0.0) + (-t["amount"])

    group_percentages = {}
    if total_spent > 0:
        for group, amount in group_totals.items():
            group_percentages[group] = round((amount / total_spent) * 100, 1)

    remaining = total_income - total_spent
    savings_rate_pct = round((remaining / total_income) * 100, 1) if total_income > 0 else 0.0

    return {
        "total_income": round(total_income, 2),
        "total_spent": round(total_spent, 2),
        "remaining": round(remaining, 2),
        "savings_rate_pct": savings_rate_pct,
        "group_totals": {k: round(v, 2) for k, v in group_totals.items()},
        "group_percentages": group_percentages,
        "category_totals": {k: round(v, 2) for k, v in category_totals.items()},
        "transactions": classified,
    }

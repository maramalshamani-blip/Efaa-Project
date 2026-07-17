"""
whatif_engine.py
------------------
محاكي "ماذا لو؟" (What-If Simulator) — يسمح للمستخدم يجرب سيناريو
("لو خفضت مصروف كذا بنسبة كذا؟") ويشوف الأثر فوراً على الرصيد، الادخار،
وحالة الشجرة — بدون ما يغيّر بياناته الفعلية (Read-only simulation).
"""

from __future__ import annotations

from .tree_state_engine import compute_growth_stage


def simulate_reduction(
    group_totals: dict[str, float],
    total_income: float,
    total_spent: float,
    reduction_group: str,
    reduction_pct: float,
    main_goal: dict | None = None,
) -> dict:
    """
    يحاكي أثر تخفيض مصروف مجموعة معينة (احتياجات/رغبات) بنسبة مئوية.

    يرجع مقارنة "قبل/بعد" للرصيد المتبقي، نسبة الادخار، وأثر ذلك على
    هدف الادخار الرئيسي (لو تم تحويل الفرق بالكامل للهدف).
    """
    reduction_pct = max(0.0, min(reduction_pct, 100.0))
    current_group_amount = group_totals.get(reduction_group, 0.0)
    saved_amount = current_group_amount * (reduction_pct / 100.0)

    new_total_spent = max(0.0, total_spent - saved_amount)
    new_remaining = total_income - new_total_spent
    old_remaining = total_income - total_spent

    new_savings_rate = round((new_remaining / total_income) * 100, 1) if total_income > 0 else 0.0
    old_savings_rate = round((old_remaining / total_income) * 100, 1) if total_income > 0 else 0.0

    result = {
        "reduction_group": reduction_group,
        "reduction_pct": reduction_pct,
        "extra_saved_amount": round(saved_amount, 2),
        "before": {
            "total_spent": round(total_spent, 2),
            "remaining": round(old_remaining, 2),
            "savings_rate_pct": old_savings_rate,
        },
        "after": {
            "total_spent": round(new_total_spent, 2),
            "remaining": round(new_remaining, 2),
            "savings_rate_pct": new_savings_rate,
        },
    }

    if main_goal:
        new_saved = min(main_goal["target"], main_goal["saved"] + saved_amount)
        new_pct = round((new_saved / main_goal["target"]) * 100, 1) if main_goal["target"] else 0
        old_pct = round((main_goal["saved"] / main_goal["target"]) * 100, 1) if main_goal["target"] else 0
        result["goal_impact"] = {
            "name": main_goal["name"],
            "before_saved": main_goal["saved"],
            "after_saved": round(new_saved, 2),
            "before_pct": old_pct,
            "after_pct": new_pct,
            "before_stage": compute_growth_stage(old_pct)["stage_name_ar"],
            "after_stage": compute_growth_stage(new_pct)["stage_name_ar"],
        }

    return result

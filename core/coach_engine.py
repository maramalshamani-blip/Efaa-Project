"""
coach_engine.py
-----------------
المستشار المالي الذكي (Financial Coach) — قواعد تحوّل الأرقام الجافة
إلى نصائح مفهومة بالعربي، بدل ما يشوف المستخدم أرقام بس.

كل دالة ترجع قائمة "insights" (نص + نوع + أيقونة) جاهزة للعرض في
بطاقات على الداشبورد أو شاشة مخصصة.
"""

from __future__ import annotations


def _pct_change(old: float, new: float) -> float:
    if old <= 0:
        return 0.0 if new <= 0 else 100.0
    return round((new - old) / old * 100, 1)


def build_coach_insights(
    current_category_totals: dict[str, float],
    previous_category_totals: dict[str, float],
    risks: list,
    main_goal: dict,
    monthly_savings_estimate: float,
) -> list[dict]:
    """
    يبني قائمة نصائح مالية بناءً على:
    - مقارنة الفئات بين الشهر الحالي والسابق
    - حالة الخطر الحالية
    - مدى قرب المستخدم من هدفه الرئيسي
    """
    insights: list[dict] = []

    # 1) أكبر زيادة إنفاق ملحوظة (>=15%) عن الشهر الماضي
    biggest = None
    for cat, current in current_category_totals.items():
        previous = previous_category_totals.get(cat, 0)
        if previous <= 0:
            continue
        change = _pct_change(previous, current)
        if change >= 15 and (biggest is None or change > biggest[1]):
            biggest = (cat, change, current, previous)

    if biggest:
        cat, change, current, previous = biggest
        insights.append({
            "type": "warning",
            "icon": "ti-trending-up",
            "message": f"لاحظنا أن إنفاقك على «{cat}» ارتفع بنسبة {change:.0f}% مقارنة بالشهر الماضي "
                       f"({previous:,.0f} ← {current:,.0f} ر.س).",
        })

    # 2) أكبر انخفاض إنفاق (تحسّن) — تحفيز إيجابي
    best = None
    for cat, current in current_category_totals.items():
        previous = previous_category_totals.get(cat, 0)
        if previous <= 0:
            continue
        change = _pct_change(previous, current)
        if change <= -15 and (best is None or change < best[1]):
            best = (cat, change)

    if best:
        cat, change = best
        insights.append({
            "type": "positive",
            "icon": "ti-trending-down",
            "message": f"أحسنت! قلّلت إنفاقك على «{cat}» بنسبة {abs(change):.0f}% عن الشهر الماضي. استمري 👏",
        })

    # 3) نصيحة مرتبطة بفئة في حالة تحذير/حرجة — كم لو خفضتيها توفرين؟
    risky = [r for r in risks if r.risk_state in (2, 3)]
    if risky:
        worst = max(risky, key=lambda r: r.risk_score_pct)
        potential_savings = max(0, worst.projected_total - worst.budget_limit)
        if potential_savings > 0:
            insights.append({
                "type": "critical" if worst.risk_state == 3 else "warning",
                "icon": "ti-alert-circle",
                "message": f"لو خفضت مصروف «{worst.name}» بمقدار {potential_savings:,.0f} ر.س بس، "
                           f"بترجع ضمن ميزانيتك المخطط لها هذا الشهر.",
            })

    # 4) توقع الوصول للهدف الرئيسي بمعدل الادخار الحالي
    if main_goal and monthly_savings_estimate > 0:
        remaining = max(0, main_goal["target"] - main_goal["saved"])
        months_needed = remaining / monthly_savings_estimate
        if months_needed > 0:
            if months_needed <= 1:
                msg = f"بمعدل ادخارك الحالي، بتوصل لهدف «{main_goal['name']}» خلال أقل من شهر! 🎉"
            else:
                msg = (f"بمعدل ادخارك الحالي ({monthly_savings_estimate:,.0f} ر.س/شهرياً)، "
                       f"بتوصل لهدف «{main_goal['name']}» خلال حوالي {months_needed:.1f} شهر.")
            insights.append({"type": "info", "icon": "ti-target-arrow", "message": msg})
    elif main_goal and monthly_savings_estimate <= 0:
        insights.append({
            "type": "warning",
            "icon": "ti-target-off",
            "message": f"بمعدل صرفك الحالي، ما راح توصل لهدف «{main_goal['name']}» — جربي تقللين "
                       f"المصاريف غير الضرورية شوي.",
        })

    # لو ما فيه أي شي مقلق ولا فيه تنبيهات ولا مقارنات، رسالة عامة إيجابية
    if not insights:
        insights.append({
            "type": "positive",
            "icon": "ti-thumb-up",
            "message": "وضعك المالي مستقر هذا الشهر، واصلي على نفس النهج 👍",
        })

    return insights

"""
demo.py
-------
سكربت تجريبي يوضح كيف تشتغل الخطوة الأولى كاملة مع بعض:

1) توليد عمليات مالية افتراضية لشهر معين.
2) تصنيفها تلقائياً حسب الكلمات المفتاحية.
3) حساب ملخص الميزانية (نفس الأرقام اللي تحتاجها شاشة "تحليل الميزانية").

شغّليه بـ:
    python demo.py
"""

from core.data_generator import generate_transactions, save_transactions_to_json
from core.budget_engine import build_budget_summary
from core.risk_engine import compute_all_risks, generate_alerts
from core.tree_state_engine import compute_tree_state
from pathlib import Path
from datetime import date
import json


def main():
    # 1) توليد البيانات
    transactions = generate_transactions(
        count=28,
        year=2024,
        month=5,
        salary_amount=6000,
        seed=7,
    )

    save_transactions_to_json(transactions, Path("data/mock_transactions.json"))
    print(f"✔ تم توليد {len(transactions)} عملية (data/mock_transactions.json)\n")

    # 2) التصنيف + 3) ملخص الميزانية
    summary = build_budget_summary(transactions)

    print("== ملخص الميزانية ==")
    print(f"إجمالي الدخل     : {summary['total_income']:,.2f} ر.س")
    print(f"إجمالي الصرف     : {summary['total_spent']:,.2f} ر.س")
    print(f"المتبقي           : {summary['remaining']:,.2f} ر.س")
    print(f"نسبة الادخار      : {summary['savings_rate_pct']}%\n")

    print("== توزيع المصروفات حسب المجموعة (لرسم الدونات) ==")
    for group, pct in summary["group_percentages"].items():
        amount = summary["group_totals"][group]
        print(f"  - {group}: {amount:,.2f} ر.س  ({pct}%)")

    print("\n== توزيع المصروفات حسب الفئة التفصيلية ==")
    for cat, amount in sorted(summary["category_totals"].items(), key=lambda x: -x[1]):
        print(f"  - {cat}: {amount:,.2f} ر.س")

    # حفظ الملخص كامل كـ JSON عشان تربطينه بأي واجهة لاحقاً (Flask/FastAPI)
    with open("data/budget_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print("\n✔ تم حفظ الملخص الكامل في data/budget_summary.json")

    # ------------------------------------------------------------------
    # 4) محرك الخطر والتنبيه (الخطوة الثانية)
    #    نفترض إننا الآن في يوم 20 من الشهر (مو آخر الشهر) عشان نشوف
    #    التنبيهات الاستباقية وهي شغالة قبل ما ينتهي الشهر فعلياً.
    # ------------------------------------------------------------------
    today_sim = date(2024, 5, 20)

    # خطة ميزانية شهرية لكل مجموعة (تقدرين تجيبينها من توصية 50/30/20
    # أو من إعدادات المستخدم نفسه)
    budget_plan = {
        "ضروريات": 3000,
        "كماليات": 1800,
        "ادخار": 1200,
    }

    risks = compute_all_risks(
        raw_transactions=transactions,
        budget_plan=budget_plan,
        year=2024,
        month=5,
        today=today_sim,
        group_by="group",
    )

    print(f"\n== محرك الخطر (بافتراض إننا في يوم {today_sim.day} من الشهر) ==")
    state_labels = {1: "🟢 ممتازة", 2: "🟡 تحذير", 3: "🔴 حرجة"}
    for r in risks:
        print(
            f"  - {r.name}: صرفت {r.spent_so_far:,.0f} من {r.budget_limit:,.0f} ر.س "
            f"| الإسقاط آخر الشهر: {r.projected_total:,.0f} ر.س "
            f"| الحالة: {state_labels[r.risk_state]}"
        )

    alerts = generate_alerts(risks)
    print("\n== التنبيهات الاستباقية ==")
    if not alerts:
        print("  لا يوجد تنبيهات حالياً، الوضع تمام 👍")
    for a in alerts:
        print(f"  {a['message']}")

    with open("data/risk_report.json", "w", encoding="utf-8") as f:
        json.dump(
            {"risks": [r.to_dict() for r in risks], "alerts": alerts},
            f, ensure_ascii=False, indent=2,
        )
    print("\n✔ تم حفظ تقرير الخطر والتنبيهات في data/risk_report.json")

    # ------------------------------------------------------------------
    # 5) آلة حالات الشجرة (الخطوة الثالثة)
    #    نفترض إن عندنا هدف ادخار "رحلة السفر" وصل لـ 57% من قيمته
    #    (نفس الرقم اللي كان في تصميم شاشة الداشبورد الأصلية)
    # ------------------------------------------------------------------
    savings_goal_progress_pct = 57.0  # 8,650 من 15,000 ر.س

    tree_state = compute_tree_state(risks, savings_goal_progress_pct)

    print(f"\n== حالة الشجرة (الداشبورد) ==")
    print(f"  الصحة        : {tree_state.health_name_ar} (لون: {tree_state.tint_color})")
    print(f"  مرحلة النمو  : {tree_state.stage_name_ar} ({tree_state.progress_pct}% من الهدف)")
    print(f"  الرسالة       : {tree_state.message}")
    print(f"  asset_key    : {tree_state.asset_key}  ← تستخدمه الواجهة لاختيار الرسمة/الأنيميشن")

    with open("data/tree_state.json", "w", encoding="utf-8") as f:
        json.dump(tree_state.to_dict(), f, ensure_ascii=False, indent=2)
    print("\n✔ تم حفظ حالة الشجرة في data/tree_state.json")


if __name__ == "__main__":
    main()

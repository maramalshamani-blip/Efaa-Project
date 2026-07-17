"""
challenge_engine.py
----------------------
التحديات الأسبوعية (Weekly Challenges) — مهام قصيرة تحفّز المستخدم على
سلوك مالي أفضل، وتُقيَّم تلقائياً من عمليات آخر 7 أيام.

كل تحدٍ عنده: عنوان، وصف، نقاط المكافأة، ونسبة تقدم (0-100) تُحسب من
البيانات الفعلية — مو مجرد Checkbox يدوي.
"""

from __future__ import annotations
from datetime import datetime, date, timedelta


def _transactions_last_n_days(transactions: list[dict], n: int, today: date) -> list[dict]:
    cutoff = today - timedelta(days=n)
    result = []
    for t in transactions:
        txn_date = datetime.fromisoformat(t["date"]).date()
        if cutoff <= txn_date <= today:
            result.append(t)
    return result


def build_weekly_challenges(
    transactions: list[dict],
    classified_transactions: list[dict],
    risks: list,
    today: date,
) -> list[dict]:
    """يبني قائمة التحديات الأسبوعية مع تقدّم كل واحد محسوب من البيانات الفعلية."""
    week_txns = _transactions_last_n_days(classified_transactions, 7, today)
    challenges = []

    # ---- تحدي 1: بدون مطاعم/مقاهي لمدة 5 أيام متتالية ----
    food_days = set()
    for t in week_txns:
        if t.get("category") == "طعام ومطاعم" and t["amount"] < 0:
            food_days.add(datetime.fromisoformat(t["date"]).date())

    # نحسب أطول سلسلة أيام بدون طعام خارجي خلال آخر 5 أيام
    clean_streak = 0
    for i in range(5):
        day = today - timedelta(days=i)
        if day not in food_days:
            clean_streak += 1
        else:
            break

    challenges.append({
        "id": "no_food_5days",
        "title": "بدون مطاعم/مقاهي 5 أيام",
        "description": "تجنبي الطلبات والمقاهي الخارجية لمدة 5 أيام متتالية",
        "points": 50,
        "progress_pct": min(100, round(clean_streak / 5 * 100)),
        "completed": clean_streak >= 5,
        "icon": "ti-coffee-off",
    })

    # ---- تحدي 2: توفير 100 ر.س إضافية هذا الأسبوع (مقارنة بمعدل الأسابيع) ----
    week_spent = sum(-t["amount"] for t in week_txns if t["amount"] < 0)
    weekly_target_spend = 900  # تقديري (يعادل ~3600 شهرياً موزع على 4 أسابيع)
    saved_vs_target = max(0, weekly_target_spend - week_spent)
    challenges.append({
        "id": "save_100_week",
        "title": "وفّر 100 ر.س إضافية هذا الأسبوع",
        "description": "خلي مصروفك الأسبوعي أقل من المعتاد بـ100 ر.س على الأقل",
        "points": 40,
        "progress_pct": min(100, round(saved_vs_target / 100 * 100)),
        "completed": saved_vs_target >= 100,
        "icon": "ti-pig-money",
    })

    # ---- تحدي 3: عدم تجاوز ميزانية الرغبات ----
    wants_risk = next((r for r in risks if r.name == "رغبات"), None)
    if wants_risk:
        not_critical = wants_risk.risk_state != 3
        progress = 100 if not_critical else max(0, 100 - int(wants_risk.risk_score_pct - 100))
        challenges.append({
            "id": "no_wants_overspend",
            "title": "لا تتجاوزي ميزانية الرغبات",
            "description": "خلي مصروف الرغبات (تسوق/ترفيه) ضمن حدود الميزانية المخطط لها",
            "points": 45,
            "progress_pct": max(0, min(100, progress)),
            "completed": not_critical,
            "icon": "ti-shopping-bag-off",
        })

    return challenges

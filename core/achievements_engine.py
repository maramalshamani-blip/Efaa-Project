"""
achievements_engine.py
-------------------------
الإنجازات والشارات (Achievements) — تُفتح تلقائياً بناءً على سلوك
المستخدم الفعلي (مو نقاط عشوائية)، عشان تعطي إحساس تقدّم طويل المدى.
"""

from __future__ import annotations


def build_achievements(risks: list, goals: list[dict], commitment_streak_days: int) -> list[dict]:
    """يرجع قائمة الشارات مع حالة كل وحدة (مفتوحة/مقفلة)."""
    all_healthy = bool(risks) and all(r.risk_state == 1 for r in risks)
    total_saved = sum(g["saved"] for g in goals)
    max_goal_pct = max((g["pct"] for g in goals), default=0)

    achievements = [
        {
            "id": "no_overspend_month",
            "title": "شهر بدون تجاوز الميزانية",
            "description": "خلّيت كل فئات ميزانيتك ضمن الحدود شهر كامل",
            "icon": "ti-medal",
            "tier": "gold",
            "unlocked": all_healthy,
        },
        {
            "id": "first_1000_saved",
            "title": "أول 1,000 ر.س ادخار",
            "description": "وصل إجمالي مدخراتك عبر كل الأهداف لـ1,000 ر.س",
            "icon": "ti-seedling",
            "tier": "bronze",
            "unlocked": total_saved >= 1000,
        },
        {
            "id": "commitment_streak_7",
            "title": "التزام 7 أيام متتالية",
            "description": "تابعت ميزانيتك 7 أيام على التوالي بدون انقطاع",
            "icon": "ti-flame",
            "tier": "silver",
            "unlocked": commitment_streak_days >= 7,
        },
        {
            "id": "goal_halfway",
            "title": "الوصول لـ50% من هدف",
            "description": "وصل أحد أهدافك لنص المبلغ المطلوب",
            "icon": "ti-diamond",
            "tier": "silver",
            "unlocked": max_goal_pct >= 50,
        },
        {
            "id": "goal_completed",
            "title": "إكمال هدف ادخار كامل",
            "description": "وصل أحد أهدافك لـ100% من المبلغ المطلوب",
            "icon": "ti-trophy",
            "tier": "diamond",
            "unlocked": max_goal_pct >= 100,
        },
    ]

    return achievements

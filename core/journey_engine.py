"""
journey_engine.py
--------------------
البند رقم 8 من ملاحظات لجنة التحكيم: صفحة "رحلتك المالية" — عرض تطور
المستخدم كـ Timeline بدل أرقام جافة، مبني على أحداث حقيقية من بياناته
(مو نص ثابت).

المحطات مبنية على: تاريخ إنشاء البروفايل (بداية الرحلة)، أول مرة وصل
فيها إجمالي مدخراته لـ1000 ر.س، إكمال أول تحدي، وأول إنجاز (شارة)
يفتحها.
"""

from __future__ import annotations
from datetime import date


def build_journey(
    profile_created_at: str | None,
    goals: list[dict],
    challenges: list[dict],
    achievements: list[dict],
) -> list[dict]:
    """يبني قائمة محطات الرحلة المالية بترتيب زمني منطقي."""
    milestones = []

    # 1) بداية الرحلة
    milestones.append({
        "icon": "ti-flag-3",
        "title": "بدأت رحلتك المالية",
        "description": "أنشأت خطتك الشخصية وحددت أول هدف ادخار",
        "date": profile_created_at,
        "achieved": True,
    })

    # 2) أول 1000 ريال ادخار
    total_saved = sum(g.get("saved", 0) for g in goals)
    milestones.append({
        "icon": "ti-seedling",
        "title": "حققت أول 1,000 ر.س ادخار",
        "description": f"إجمالي مدخراتك الحالي: {total_saved:,.0f} ر.س",
        "date": None,
        "achieved": total_saved >= 1000,
    })

    # 3) أول تحدي مكتمل
    completed_challenge = next((c for c in challenges if c.get("completed")), None)
    milestones.append({
        "icon": "ti-trophy",
        "title": "أكملت أول تحدي",
        "description": completed_challenge["title"] if completed_challenge else "لسا ما أكملت تحدي — جربي تحدي هذا الأسبوع!",
        "date": None,
        "achieved": completed_challenge is not None,
    })

    # 4) أول إنجاز (شارة)
    first_badge = next((a for a in achievements if a.get("unlocked")), None)
    milestones.append({
        "icon": "ti-medal",
        "title": "فتحت أول شارة إنجاز",
        "description": first_badge["title"] if first_badge else "استمري في الالتزام عشان تفتحين أول شارة",
        "date": None,
        "achieved": first_badge is not None,
    })

    # 5) الوصول لنص أي هدف
    max_pct = max((g.get("pct", 0) for g in goals), default=0)
    milestones.append({
        "icon": "ti-diamond",
        "title": "وصلت لنص هدف ادخار",
        "description": f"أقرب أهدافك لنص المبلغ: {max_pct}%",
        "date": None,
        "achieved": max_pct >= 50,
    })

    return milestones

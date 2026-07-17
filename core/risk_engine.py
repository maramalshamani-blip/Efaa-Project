"""
risk_engine.py
---------------
الخطوة الثانية: محرك الخطر والتنبيه الاستباقي (Risk & Alerting Engine).

الفكرة: لكل فئة/مجموعة ميزانية عندها حد أقصى شهري (budget_limit)، نحسب:

1) سرعة الصرف الفعلية (Spending Velocity):
   daily_rate = المصروف حتى الآن ÷ عدد الأيام المنقضية من الشهر

2) الإسقاط (Projection):
   لو استمر المستخدم يصرف بنفس المعدل، متى بالضبط راح تخلص ميزانية
   هذي الفئة؟ (اليوم المتوقع للنفاد = exhaustion_day)

3) معامل الخطر (Risk State):
   - 1 = ممتازة   → الإسقاط ما يتجاوز الميزانية إطلاقاً
   - 2 = تحذير    → الميزانية راح تخلص قبل نهاية الشهر بأقل من 10 أيام
   - 3 = ذبول/حرجة → الميزانية خلصت فعلاً، أو راح تخلص قبل النهاية بـ10 أيام أو أكثر

القيمة "10 أيام" قابلة للتعديل من العتبات (THRESHOLDS) تحت.
"""

from __future__ import annotations
import calendar
from datetime import datetime, date
from dataclasses import dataclass, field

from .categorizer import classify_transaction, get_budget_group


# ---------------------------------------------------------------------------
# العتبات (Thresholds) - عدد الأيام اللي لو الميزانية بتخلص قبلها نعتبرها حرجة
# ---------------------------------------------------------------------------
CRITICAL_EARLY_DAYS = 10   # تخلص 10 أيام أو أكثر قبل نهاية الشهر → حرجة
WARNING_EARLY_DAYS = 0     # تخلص أي وقت قبل نهاية الشهر (لكن أقل من 10 أيام) → تحذير


class RiskState:
    EXCELLENT = 1   # ممتازة (شجرة مورقة/مثمرة)
    WARNING = 2     # تحذير (شجرة بدأت تصفر)
    CRITICAL = 3    # حرجة (شجرة ذابلة)


@dataclass
class CategoryRisk:
    name: str                       # اسم الفئة أو المجموعة
    budget_limit: float             # الحد الأقصى الشهري
    spent_so_far: float             # المصروف حتى تاريخ اليوم
    days_elapsed: int               # عدد الأيام المنقضية من الشهر
    days_in_month: int              # إجمالي أيام الشهر
    daily_rate: float               # معدل الصرف اليومي الفعلي
    projected_total: float          # الإسقاط: كم بيكون إجمالي الصرف آخر الشهر
    exhaustion_day: float | None    # اليوم المتوقع لنفاد الميزانية (لو بينفد)
    days_early: float               # كم يوم بينفد قبل نهاية الشهر (سالب = ما بينفد)
    risk_state: int                 # 1/2/3 (ممتاز/تحذير/حرج)
    risk_score_pct: float           # نسبة الإسقاط من الميزانية (100% = بالضبط الحد)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "budget_limit": round(self.budget_limit, 2),
            "spent_so_far": round(self.spent_so_far, 2),
            "days_elapsed": self.days_elapsed,
            "days_in_month": self.days_in_month,
            "daily_rate": round(self.daily_rate, 2),
            "projected_total": round(self.projected_total, 2),
            "exhaustion_day": round(self.exhaustion_day, 1) if self.exhaustion_day else None,
            "days_early": round(self.days_early, 1),
            "risk_state": self.risk_state,
            "risk_score_pct": round(self.risk_score_pct, 1),
        }


def _days_in_month(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def compute_category_risk(
    name: str,
    budget_limit: float,
    spent_so_far: float,
    year: int,
    month: int,
    today: date | None = None,
) -> CategoryRisk:
    """يحسب حالة الخطر لفئة/مجموعة واحدة بناءً على مصروفها حتى الآن."""
    today = today or date.today()
    days_in_month = _days_in_month(year, month)
    days_elapsed = max(1, min(today.day, days_in_month))  # لا يقل عن يوم واحد (تفادي القسمة على صفر)

    daily_rate = spent_so_far / days_elapsed
    projected_total = daily_rate * days_in_month

    remaining_budget = budget_limit - spent_so_far
    exhaustion_day = None
    days_early = -1.0  # قيمة سالبة = ما فيه نفاد متوقع

    if budget_limit <= 0:
        risk_state = RiskState.EXCELLENT
    elif remaining_budget <= 0:
        # خلصت الميزانية فعلاً
        exhaustion_day = float(days_elapsed)
        days_early = days_in_month - days_elapsed
        risk_state = RiskState.CRITICAL
    elif daily_rate > 0:
        exhaustion_day = days_elapsed + (remaining_budget / daily_rate)
        if exhaustion_day < days_in_month:
            days_early = days_in_month - exhaustion_day
            risk_state = (
                RiskState.CRITICAL if days_early >= CRITICAL_EARLY_DAYS
                else RiskState.WARNING
            )
        else:
            risk_state = RiskState.EXCELLENT
    else:
        risk_state = RiskState.EXCELLENT

    risk_score_pct = (projected_total / budget_limit * 100) if budget_limit > 0 else 0.0

    return CategoryRisk(
        name=name,
        budget_limit=budget_limit,
        spent_so_far=spent_so_far,
        days_elapsed=days_elapsed,
        days_in_month=days_in_month,
        daily_rate=daily_rate,
        projected_total=projected_total,
        exhaustion_day=exhaustion_day,
        days_early=days_early,
        risk_state=risk_state,
        risk_score_pct=risk_score_pct,
    )


def compute_all_risks(
    raw_transactions: list[dict],
    budget_plan: dict[str, float],
    year: int,
    month: int,
    today: date | None = None,
    group_by: str = "group",
) -> list[CategoryRisk]:
    """
    يحسب الخطر لكل بند في budget_plan (مثال: {"احتياجات": 2500, "رغبات": 1500}).

    - group_by="group"    → يجمع العمليات حسب المجموعة الواسعة (احتياجات/رغبات/ادخار)
    - group_by="category" → يجمع العمليات حسب الفئة التفصيلية (طعام، مواصلات...)
    """
    today = today or date.today()
    spent_by_key: dict[str, float] = {key: 0.0 for key in budget_plan}

    for t in raw_transactions:
        if t["amount"] >= 0:
            continue  # نتجاهل الدخل

        txn_date = datetime.fromisoformat(t["date"]).date()
        if txn_date > today:
            continue  # عمليات مستقبلية (لو موجودة) ما تُحسب بعد

        classified = classify_transaction(t)
        key = classified["category"] if group_by == "category" else get_budget_group(classified["category"])

        if key in spent_by_key:
            spent_by_key[key] += -t["amount"]

    risks = [
        compute_category_risk(
            name=key,
            budget_limit=limit,
            spent_so_far=spent_by_key.get(key, 0.0),
            year=year,
            month=month,
            today=today,
        )
        for key, limit in budget_plan.items()
    ]

    # الأخطر أولاً (حرجة، ثم تحذير، ثم ممتازة)
    risks.sort(key=lambda r: (-r.risk_state, -r.risk_score_pct))
    return risks


# ---------------------------------------------------------------------------
# توليد رسائل التنبيه الاستباقي بالعربي
# ---------------------------------------------------------------------------
def generate_alerts(risks: list[CategoryRisk]) -> list[dict]:
    """يحوّل قائمة CategoryRisk إلى رسائل تنبيه جاهزة للعرض في مركز التنبيهات."""
    alerts = []

    for r in risks:
        if r.risk_state == RiskState.CRITICAL:
            if r.spent_so_far >= r.budget_limit:
                message = (
                    f"⚠️ تجاوزت ميزانية «{r.name}» بالكامل "
                    f"({r.spent_so_far:,.0f} من {r.budget_limit:,.0f} ر.س)."
                )
            else:
                message = (
                    f"⚠️ بمعدل صرفك الحالي، راح تخلص ميزانية «{r.name}» "
                    f"قبل نهاية الشهر بحوالي {int(r.days_early)} يوم."
                )
            alerts.append({"level": "critical", "category": r.name, "message": message, "risk": r.to_dict()})

        elif r.risk_state == RiskState.WARNING:
            message = (
                f"🔶 انتبهي، ميزانية «{r.name}» بتقارب النفاد قبل نهاية الشهر "
                f"بحوالي {int(r.days_early)} يوم لو استمر نفس المعدل."
            )
            alerts.append({"level": "warning", "category": r.name, "message": message, "risk": r.to_dict()})

    return alerts

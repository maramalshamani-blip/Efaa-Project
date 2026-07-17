"""
export_frontend_data.py
--------------------------
يجمع كل مخرجات المحرك البرمجي في JSON واحد جاهز يستهلكه الفرونت إند.

يعتمد الآن على:
- بروفايل المستخدم الحقيقي (core/profile_engine.py) بدل بيانات ثابتة
- ميزانية ديناميكية مبنية على دخل المستخدم الفعلي (قاعدة 50/30/20 قابلة للتعديل)
- عمليات مالية دائمة وقابلة للتعديل (core/transactions_store.py)
"""

from __future__ import annotations
import json
from datetime import date
from pathlib import Path

from core.categorizer import classify_transaction
from core.budget_engine import build_budget_summary
from core.risk_engine import compute_all_risks, generate_alerts
from core.tree_state_engine import compute_tree_state
from core.health_score_engine import compute_health_score
from core.coach_engine import build_coach_insights
from core.challenge_engine import build_weekly_challenges
from core.achievements_engine import build_achievements
from core.comparison_engine import compare_totals
from core.literacy_engine import get_daily_tip, get_daily_quiz, get_education_cards, get_literacy_status
from core.journey_engine import build_journey
from core.profile_engine import load_profile, compute_dynamic_budget_plan
from core.transactions_store import get_transactions, add_transaction, delete_transaction


DATA_DIR = Path(__file__).resolve().parent / "data"
GOALS_STORE_PATH = DATA_DIR / "goals_store.json"

GOAL_COLOR_PALETTE = ["#D85A30", "#5B9BE0", "#7F77DD", "#4FE89A", "#E0B84F", "#E0709A"]

# فئة → أيقونة Tabler مناسبة (تستخدمها الواجهة لعرض أيقونة كل عملية)
CATEGORY_ICON_MAP = {
    "طعام ومطاعم": "ti-coffee",
    "بقالة وسوبرماركت": "ti-shopping-cart",
    "تسوق": "ti-shopping-bag",
    "فواتير وخدمات": "ti-file-invoice",
    "مواصلات": "ti-car",
    "صحة": "ti-heart",
    "ترفيه": "ti-device-tv",
    "تعليم": "ti-school",
    "اشتراكات": "ti-refresh",
    "دخل": "ti-briefcase",
    "تحويلات": "ti-transfer",
    "ادخار": "ti-pig-money",
    "أخرى": "ti-dots",
}


# ---------------------------------------------------------------------------
# تخزين الأهداف
# ---------------------------------------------------------------------------
def load_goals() -> list[dict]:
    if not GOALS_STORE_PATH.exists():
        return []
    with open(GOALS_STORE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_goals(goals: list[dict]) -> None:
    GOALS_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(GOALS_STORE_PATH, "w", encoding="utf-8") as f:
        json.dump(goals, f, ensure_ascii=False, indent=2)


def init_first_goal(name: str, target: float) -> list[dict]:
    """تُستدعى مرة وحدة بعد إتمام Onboarding عشان تسجّل أول هدف للمستخدم."""
    goals = [{
        "id": "g1", "name": name, "icon": "ti-target",
        "target": target, "saved": 0, "color": GOAL_COLOR_PALETTE[0],
    }]
    save_goals(goals)
    return goals


def add_goal(name: str, target: float, icon: str = "ti-target", saved: float = 0) -> list[dict]:
    goals = load_goals()
    new_id = f"g{len(goals) + 1}_{int(target)}"
    color = GOAL_COLOR_PALETTE[len(goals) % len(GOAL_COLOR_PALETTE)]
    goals.append({
        "id": new_id, "name": name, "icon": icon,
        "target": target, "saved": saved, "color": color,
    })
    save_goals(goals)
    return goals


def update_goal(goal_id: str, name: str, target: float, saved: float, icon: str) -> list[dict]:
    """يعدّل هدف موجود (الاسم/المبلغ المستهدف/المبلغ المحفوظ/الأيقونة)."""
    goals = load_goals()
    for g in goals:
        if g["id"] == goal_id:
            g["name"] = name
            g["target"] = target
            g["saved"] = saved
            g["icon"] = icon
            break
    save_goals(goals)
    return goals


def delete_goal(goal_id: str) -> list[dict]:
    """يحذف هدف بمعرّفه."""
    goals = [g for g in load_goals() if g["id"] != goal_id]
    save_goals(goals)
    return goals


def _with_pct(goals: list[dict]) -> list[dict]:
    result = []
    for g in goals:
        g = dict(g)
        g["pct"] = round((g["saved"] / g["target"]) * 100) if g["target"] else 0
        result.append(g)
    return result


def build_frontend_payload(year: int = 2024, month: int = 5) -> dict:
    # 0) بروفايل المستخدم — لو ما فيه بروفايل، الواجهة تعرض شاشة Onboarding
    profile = load_profile()
    if profile is None:
        return {"needs_onboarding": True}

    income = profile["monthly_income"]
    savings_pref = profile.get("savings_preference_pct", 20)

    # 1) عمليات الشهر (دائمة وقابلة للتعديل، مبنية على دخل المستخدم الفعلي)
    transactions = get_transactions(year, month, salary_amount=income)

    # 2) ملخص الميزانية (تصنيف + تجميع)
    summary = build_budget_summary(transactions)

    # 3) محرك الخطر + التنبيهات — الميزانية محسوبة ديناميكياً من الدخل
    from calendar import monthrange
    sim_day = min(20, monthrange(year, month)[1])
    today_sim = date(year, month, sim_day)
    budget_plan = compute_dynamic_budget_plan(income, savings_pref)
    risks = compute_all_risks(transactions, budget_plan, year, month, today_sim, group_by="group")
    alerts = generate_alerts(risks)

    # 4) الأهداف (من التخزين الدائم)
    goals = _with_pct(load_goals())
    main_goal_pct = goals[0]["pct"] if goals else 0.0
    main_goal = goals[0] if goals else None

    # 5) حالة الشجرة (مرتبطة بنسبة تقدم الهدف الرئيسي)
    tree_state = compute_tree_state(risks, savings_progress_pct=main_goal_pct)

    # 6) العمليات (الأحدث أولاً)
    def _format_txn(t):
        classified = classify_transaction(t)
        return {
            "id": t["id"],
            "merchant_name": t["merchant_name"],
            "amount": t["amount"],
            "date": t["date"][:10],
            "category": classified["category"],
            "icon": CATEGORY_ICON_MAP.get(classified["category"], "ti-dots"),
            "is_income": t["amount"] >= 0,
        }

    recent = [_format_txn(t) for t in summary["transactions"][:3]]
    all_transactions = [_format_txn(t) for t in summary["transactions"][:30]]
    classified_all = [_format_txn(t) for t in summary["transactions"]]

    # 7) بيانات الشهر السابق (للمقارنة والمستشار المالي)
    prev_year, prev_month = (year - 1, 12) if month == 1 else (year, month - 1)
    prev_transactions = get_transactions(prev_year, prev_month, salary_amount=income)
    prev_summary = build_budget_summary(prev_transactions)

    # 8) مقارنة الفئات بين الشهرين
    category_comparison = compare_totals(summary["category_totals"], prev_summary["category_totals"])
    best_category = next((c for c in category_comparison if c["direction"] == "down" and c["previous"] > 0), None)
    worst_category = next((c for c in category_comparison if c["direction"] == "up" and c["previous"] > 0), None)

    # 9) مؤشر الصحة المالية
    health_score = compute_health_score(summary["savings_rate_pct"], risks)

    # 10) المستشار المالي الذكي
    monthly_savings_estimate = max(0.0, summary["remaining"])
    coach_insights = build_coach_insights(
        current_category_totals=summary["category_totals"],
        previous_category_totals=prev_summary["category_totals"],
        risks=risks,
        main_goal=main_goal,
        monthly_savings_estimate=monthly_savings_estimate,
    )

    # 11) التحديات الأسبوعية
    challenges = build_weekly_challenges(transactions, classified_all, risks, today_sim)

    # 12) الإنجازات
    txn_days = {t["date"] for t in classified_all}
    streak = 0
    cursor = today_sim
    while cursor.isoformat() in txn_days:
        streak += 1
        cursor = cursor.fromordinal(cursor.toordinal() - 1)
    achievements = build_achievements(risks, goals, commitment_streak_days=streak)

    # 13) الثقافة المالية
    daily_tip = get_daily_tip(today_sim)
    daily_quiz = get_daily_quiz(today_sim)
    education_cards = get_education_cards()
    literacy_status = get_literacy_status()

    # 14) رحلتك المالية (Timeline)
    journey = build_journey(
        profile_created_at=profile.get("created_at"),
        goals=goals,
        challenges=challenges,
        achievements=achievements,
    )

    payload = {
        "needs_onboarding": False,
        "year": year,
        "month": month,
        "user_name": profile["name"],
        "user_occupation": profile["occupation"],
        "monthly_income": income,
        "current_balance": round(summary["total_income"] - summary["total_spent"] + income * 3, 2),
        "balance_delta_pct": 12.5,
        "tree_state": tree_state.to_dict(),
        "budget_summary": {
            "total_income": summary["total_income"],
            "total_spent": summary["total_spent"],
            "remaining": summary["remaining"],
            "savings_rate_pct": summary["savings_rate_pct"],
            "group_totals": summary["group_totals"],
            "group_percentages": summary["group_percentages"],
            "category_totals": summary["category_totals"],
            "budget_plan": budget_plan,
        },
        "risks": [r.to_dict() for r in risks],
        "alerts": alerts,
        "recent_transactions": recent,
        "all_transactions": all_transactions,
        "goals": goals,
        "health_score": health_score.to_dict(),
        "coach_insights": coach_insights,
        "challenges": challenges,
        "achievements": achievements,
        "category_comparison": category_comparison,
        "best_category": best_category,
        "worst_category": worst_category,
        "daily_tip": daily_tip,
        "daily_quiz": daily_quiz,
        "education_cards": education_cards,
        "literacy_status": literacy_status,
        "streak_days": streak,
        "journey": journey,
        "generated_at": today_sim.isoformat(),
    }
    return payload


if __name__ == "__main__":
    data = build_frontend_payload()
    out_path = DATA_DIR / "frontend_data.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"✔ تم حفظ بيانات الواجهة في {out_path}")

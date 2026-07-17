"""
profile_engine.py
--------------------
البند رقم 1 و 2 من ملاحظات لجنة التحكيم: بروفايل شخصي حقيقي للمستخدم
(Onboarding) بدل بيانات ثابتة، وميزانية ديناميكية مبنية على دخله الفعلي
بدل أرقام مجمّدة (3000/1800/1200).

أول ما يفتح المستخدم التطبيق وما عنده بروفايل محفوظ، الواجهة تعرض شاشة
Onboarding تجمع: الاسم، العمر، الحالة الوظيفية، الدخل الشهري، أول
هدف ادخار، ونسبة الادخار المفضلة. بعدها كل شي (الميزانية، الشجرة،
المستشار، الأهداف) يُبنى على هذي البيانات.
"""

from __future__ import annotations
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PROFILE_PATH = DATA_DIR / "user_profile.json"


DEFAULT_SAVINGS_PCT = 20  # نسبة الادخار الافتراضية (قاعدة 50/30/20)


def load_profile() -> dict | None:
    """يرجع البروفايل المحفوظ، أو None لو المستخدم ما سوى Onboarding بعد."""
    if not PROFILE_PATH.exists():
        return None
    with open(PROFILE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_profile(
    name: str,
    age: int,
    occupation: str,
    monthly_income: float,
    first_goal_name: str,
    first_goal_target: float,
    savings_preference_pct: float = DEFAULT_SAVINGS_PCT,
) -> dict:
    """يحفظ بروفايل المستخدم بعد إتمام Onboarding."""
    from datetime import date as _date
    existing = load_profile()
    created_at = existing["created_at"] if existing and "created_at" in existing else _date.today().isoformat()

    profile = {
        "name": name,
        "age": age,
        "occupation": occupation,  # "طالب"/"موظف"/"عمل حر"/"صاحب عمل"/"متقاعد"/"بدون عمل"/"أخرى"
        "monthly_income": monthly_income,
        "first_goal_name": first_goal_name,
        "first_goal_target": first_goal_target,
        "savings_preference_pct": savings_preference_pct,
        "created_at": created_at,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)
    return profile


def reset_profile() -> None:
    """تحذف البروفايل (تُستخدم لو المستخدم بغى يبدأ Onboarding من جديد)."""
    if PROFILE_PATH.exists():
        PROFILE_PATH.unlink()


def compute_dynamic_budget_plan(monthly_income: float, savings_pct: float = DEFAULT_SAVINGS_PCT) -> dict[str, float]:
    """
    يحسب توزيع الميزانية (احتياجات/رغبات/ادخار) من دخل المستخدم الفعلي،
    بدل أرقام ثابتة. يحافظ على نسبة 50:30 بين الاحتياجات والرغبات ضمن
    الجزء المتبقي بعد الادخار، بحيث يقدر المستخدم يغيّر نسبة ادخاره
    (savings_pct) وتوزيع الباقي يتعدل تلقائيًا معه.
    """
    savings_pct = max(0.0, min(savings_pct, 90.0))  # حماية من قيم غير منطقية
    remaining_pct = 100 - savings_pct

    # نسبة الاحتياجات:الرغبات الأساسية هي 50:30 (= 5:3) ضمن الجزء المتبقي
    needs_pct = remaining_pct * (50 / 80)
    wants_pct = remaining_pct * (30 / 80)

    return {
        "احتياجات": round(monthly_income * needs_pct / 100, 2),
        "رغبات": round(monthly_income * wants_pct / 100, 2),
        "ادخار": round(monthly_income * savings_pct / 100, 2),
    }

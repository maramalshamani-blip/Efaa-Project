"""
test_risk_engine.py
---------------------
اختبارات سريعة للتأكد إن محرك الخطر يحسب الحالات الصح.

شغّليه بـ:
    python3 tests/test_risk_engine.py
"""

import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.risk_engine import compute_category_risk, RiskState


def test_critical_fast_spending():
    """صرف سريع جداً في أول الشهر → لازم تطلع 'حرجة'."""
    r = compute_category_risk(
        "كماليات", budget_limit=1000, spent_so_far=800,
        year=2024, month=5, today=date(2024, 5, 10),
    )
    assert r.risk_state == RiskState.CRITICAL, r.to_dict()


def test_warning_moderate_spending():
    """صرف بيخلص الميزانية بيوم أو يومين قبل النهاية → 'تحذير' مو 'حرجة'."""
    r = compute_category_risk(
        "طعام", budget_limit=1000, spent_so_far=500,
        year=2024, month=5, today=date(2024, 5, 15),
    )
    assert r.risk_state == RiskState.WARNING, r.to_dict()


def test_excellent_slow_spending():
    """صرف بطيء ومتحكم فيه → 'ممتازة'."""
    r = compute_category_risk(
        "مواصلات", budget_limit=1000, spent_so_far=100,
        year=2024, month=5, today=date(2024, 5, 15),
    )
    assert r.risk_state == RiskState.EXCELLENT, r.to_dict()


def test_critical_already_exceeded():
    """تجاوز فعلي للميزانية (المصروف أكبر من الحد) → 'حرجة' فورا."""
    r = compute_category_risk(
        "تسوق", budget_limit=500, spent_so_far=600,
        year=2024, month=5, today=date(2024, 5, 12),
    )
    assert r.risk_state == RiskState.CRITICAL, r.to_dict()


def test_zero_budget_never_critical():
    """لو ما فيه حد أقصى محدد (0)، ما لازم يطلع خطأ قسمة على صفر."""
    r = compute_category_risk(
        "أخرى", budget_limit=0, spent_so_far=0,
        year=2024, month=5, today=date(2024, 5, 15),
    )
    assert r.risk_state == RiskState.EXCELLENT


if __name__ == "__main__":
    tests = [
        test_critical_fast_spending,
        test_warning_moderate_spending,
        test_excellent_slow_spending,
        test_critical_already_exceeded,
        test_zero_budget_never_critical,
    ]
    for t in tests:
        t()
        print(f"✔ {t.__name__}")
    print("\nكل الاختبارات نجحت ✅")

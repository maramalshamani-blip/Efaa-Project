"""
test_tree_state_engine.py
----------------------------
اختبارات للتأكد إن آلة حالات الشجرة تجمع الصحة + النمو بشكل صحيح.

شغّليه بـ:
    python3 tests/test_tree_state_engine.py
"""

import sys
from pathlib import Path
from datetime import date

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.risk_engine import compute_category_risk, RiskState
from core.tree_state_engine import compute_tree_state, TreeHealth, compute_growth_stage


def test_healthy_and_full_grown():
    """كل الفئات ممتازة + هدف الادخار شبه مكتمل → شجرة صحية ومورقة."""
    risks = [
        compute_category_risk("ضروريات", 3000, 1200, 2024, 5, date(2024, 5, 15)),
        compute_category_risk("كماليات", 1800, 700, 2024, 5, date(2024, 5, 15)),
    ]
    state = compute_tree_state(risks, savings_progress_pct=90)
    assert state.health == TreeHealth.HEALTHY, state.to_dict()
    assert state.stage_code == "full_tree", state.to_dict()


def test_wilting_dominates_even_if_growth_high():
    """حتى لو الهدف قريب يخلص، لو فيه فئة متجاوزة الشجرة تصير ذابلة (worst-case)."""
    risks = [
        compute_category_risk("ضروريات", 3000, 1200, 2024, 5, date(2024, 5, 15)),
        compute_category_risk("كماليات", 500, 900, 2024, 5, date(2024, 5, 10)),  # تجاوز فعلي
    ]
    state = compute_tree_state(risks, savings_progress_pct=85)
    assert state.health == TreeHealth.WILTING, state.to_dict()
    # النمو (حجم الشجرة) ما يتأثر بالصحة، يفضل معتمد على نسبة الادخار فقط
    assert state.stage_code == "full_tree", state.to_dict()


def test_growth_stage_thresholds():
    assert compute_growth_stage(0)["stage_code"] == "seed"
    assert compute_growth_stage(19.9)["stage_code"] == "seed"
    assert compute_growth_stage(20)["stage_code"] == "sprout"
    assert compute_growth_stage(59)["stage_code"] == "sapling"
    assert compute_growth_stage(60)["stage_code"] == "young_tree"
    assert compute_growth_stage(100)["stage_code"] == "full_tree"


def test_no_risks_defaults_to_healthy():
    state = compute_tree_state([], savings_progress_pct=10)
    assert state.health == TreeHealth.HEALTHY


if __name__ == "__main__":
    tests = [
        test_healthy_and_full_grown,
        test_wilting_dominates_even_if_growth_high,
        test_growth_stage_thresholds,
        test_no_risks_defaults_to_healthy,
    ]
    for t in tests:
        t()
        print(f"✔ {t.__name__}")
    print("\nكل الاختبارات نجحت ✅")

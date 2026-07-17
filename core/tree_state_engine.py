"""
tree_state_engine.py
----------------------
الخطوة الثالثة: آلة الحالات للشجرة (Gamification State Machine).

الفكرة: عندنا بُعدين مختلفين نجمعهم في حالة بصرية وحدة للشجرة:

1) "الصحة" (Health) — مبنية على مخرجات محرك الخطر (risk_engine) في
   الخطوة الثانية: هل المستخدم ملتزم بميزانيته ولا يصرف بسرعة زايدة؟
   1 = صحية، 2 = متوترة (تحذير)، 3 = ذابلة (تجاوزت الميزانية)

2) "النمو" (Growth Stage) — مبنية على نسبة تقدم هدف الادخار (كم من
   المبلغ المستهدف تم توفيره فعلاً): كل ما زاد الادخار، كبرت الشجرة.

النتيجة النهائية: حالة شجرة واحدة (حجم + صحة + رسالة تحفيزية) تُستهلك
مباشرة من شاشة الداشبورد لعرض الرسمة/الأنيميشن المناسبة.
"""

from __future__ import annotations
from dataclasses import dataclass

from .risk_engine import CategoryRisk, RiskState


# ---------------------------------------------------------------------------
# 1) حالة الصحة (Health) — مبنية على أسوأ فئة ميزانية (Worst-case)
#    لو فئة وحدة بس "حرجة"، الشجرة كلها تعتبر متأثرة، حتى لو باقي
#    الفئات ممتازة. هذا يخلي المستخدم ينتبه فوراً.
# ---------------------------------------------------------------------------
class TreeHealth:
    HEALTHY = 1
    STRESSED = 2
    WILTING = 3


HEALTH_LABELS_AR = {
    TreeHealth.HEALTHY: "صحية",
    TreeHealth.STRESSED: "متوترة",
    TreeHealth.WILTING: "ذابلة",
}

HEALTH_TINT_COLOR = {
    TreeHealth.HEALTHY: "#4FE89A",   # أخضر يانع
    TreeHealth.STRESSED: "#D8B24A",  # أصفر/برتقالي تحذيري
    TreeHealth.WILTING: "#C4674A",   # بني/أحمر ذابل
}


def aggregate_health(risks: list[CategoryRisk]) -> int:
    """
    ياخذ قائمة نتائج محرك الخطر (لكل فئات الميزانية) ويرجع حالة صحة
    واحدة تمثل أسوأ حالة موجودة (worst-case)، لأن تجاوز فئة وحدة يكفي
    عشان ينبّه المستخدم.
    """
    if not risks:
        return TreeHealth.HEALTHY
    worst = max(r.risk_state for r in risks)
    return worst


# ---------------------------------------------------------------------------
# 2) مراحل النمو (Growth Stages) — مبنية على نسبة تقدم هدف الادخار
# ---------------------------------------------------------------------------
GROWTH_STAGES = [
    # (الحد الأدنى للنسبة%, اسم المرحلة بالعربي, رمز المرحلة)
    (0,  "بذرة",          "seed"),
    (20, "برعم",          "sprout"),
    (40, "شتلة",          "sapling"),
    (60, "شجرة صغيرة",     "young_tree"),
    (80, "شجرة مثمرة",     "full_tree"),
]


def compute_growth_stage(progress_pct: float) -> dict:
    """يحدد مرحلة نمو الشجرة بناءً على نسبة تقدم هدف الادخار (0-100+)."""
    progress_pct = max(0.0, min(progress_pct, 100.0))

    stage_index = 0
    stage_name = GROWTH_STAGES[0][1]
    stage_code = GROWTH_STAGES[0][2]

    for i, (threshold, name_ar, code) in enumerate(GROWTH_STAGES):
        if progress_pct >= threshold:
            stage_index = i
            stage_name = name_ar
            stage_code = code

    return {
        "stage_index": stage_index,
        "stage_name_ar": stage_name,
        "stage_code": stage_code,
        "progress_pct": round(progress_pct, 1),
    }


# ---------------------------------------------------------------------------
# 3) رسائل تحفيزية/تحذيرية حسب توليفة (الصحة × النمو)
# ---------------------------------------------------------------------------
def _build_message(health: int, stage_code: str) -> str:
    if health == TreeHealth.HEALTHY:
        return "استمر! مستقبلك ينمو 🌱"
    if health == TreeHealth.STRESSED:
        return "انتبه، بعض مصاريفك بتأثر على نمو شجرتك 🍂"
    return "شجرتك بدأت تذبل! راجع مصاريفك بأسرع وقت 🥀"


@dataclass
class TreeState:
    health: int
    health_name_ar: str
    tint_color: str
    stage_index: int
    stage_name_ar: str
    stage_code: str
    progress_pct: float
    message: str
    asset_key: str  # مثال: "young_tree_stressed" — تقدر الواجهة تستخدمه لاختيار الرسمة

    def to_dict(self) -> dict:
        return {
            "health": self.health,
            "health_name_ar": self.health_name_ar,
            "tint_color": self.tint_color,
            "stage_index": self.stage_index,
            "stage_name_ar": self.stage_name_ar,
            "stage_code": self.stage_code,
            "progress_pct": self.progress_pct,
            "message": self.message,
            "asset_key": self.asset_key,
        }


def compute_tree_state(risks: list[CategoryRisk], savings_progress_pct: float) -> TreeState:
    """
    الدالة الرئيسية: تجمع نتائج محرك الخطر + نسبة تقدم هدف الادخار،
    وترجع حالة الشجرة الكاملة الجاهزة للعرض في الداشبورد.
    """
    health = aggregate_health(risks)
    growth = compute_growth_stage(savings_progress_pct)

    health_name = HEALTH_LABELS_AR[health]
    health_key = {TreeHealth.HEALTHY: "healthy", TreeHealth.STRESSED: "stressed", TreeHealth.WILTING: "wilting"}[health]
    asset_key = f"{growth['stage_code']}_{health_key}"

    return TreeState(
        health=health,
        health_name_ar=health_name,
        tint_color=HEALTH_TINT_COLOR[health],
        stage_index=growth["stage_index"],
        stage_name_ar=growth["stage_name_ar"],
        stage_code=growth["stage_code"],
        progress_pct=growth["progress_pct"],
        message=_build_message(health, growth["stage_code"]),
        asset_key=asset_key,
    )

"""
health_score_engine.py
-------------------------
مؤشر الصحة المالية (Financial Health Score) — رقم واحد من 0 إلى 100
يلخّص وضع المستخدم المالي، مبني على 3 مكونات:

1) نسبة الادخار (40 نقطة كحد أقصى) — كل ما ارتفعت نسبة الادخار من الدخل
   زادت النقاط، وتوصل للحد الأقصى عند 30% ادخار (توصية مالية معروفة).
2) الالتزام بالميزانية (30 نقطة) — مبني على حالة كل مجموعة ميزانية من
   محرك الخطر (ممتازة = نقاط كاملة، تحذير = نص النقاط، حرجة = صفر).
3) عدم وجود تنبيهات حرجة (30 نقطة) — بونص لو ما فيه أي فئة تجاوزت
   ميزانيتها فعلياً هذا الشهر.
"""

from __future__ import annotations
from dataclasses import dataclass

from .risk_engine import CategoryRisk, RiskState


@dataclass
class HealthScore:
    score: int
    label_ar: str
    color: str
    savings_points: float
    adherence_points: float
    alerts_points: float
    reasons: list[dict]

    def to_dict(self) -> dict:
        return {
            "score": self.score,
            "label_ar": self.label_ar,
            "color": self.color,
            "breakdown": {
                "savings_points": round(self.savings_points, 1),
                "adherence_points": round(self.adherence_points, 1),
                "alerts_points": round(self.alerts_points, 1),
            },
            "reasons": self.reasons,
        }


def _label_for(score: int) -> tuple[str, str]:
    if score >= 80:
        return "ممتازة", "#4FE89A"
    if score >= 60:
        return "جيدة", "#8FE84F"
    if score >= 40:
        return "تحتاج تحسين", "#D8B24A"
    return "في خطر", "#C4674A"


def compute_health_score(savings_rate_pct: float, risks: list[CategoryRisk]) -> HealthScore:
    # 1) نقاط الادخار (40 كحد أقصى عند 30%+)
    savings_points = max(0.0, min(savings_rate_pct, 30.0)) / 30.0 * 40.0

    # 2) نقاط الالتزام بالميزانية (30 كحد أقصى)
    if risks:
        per_risk_points = {
            RiskState.EXCELLENT: 1.0,
            RiskState.WARNING: 0.5,
            RiskState.CRITICAL: 0.0,
        }
        avg_ratio = sum(per_risk_points[r.risk_state] for r in risks) / len(risks)
    else:
        avg_ratio = 1.0
    adherence_points = avg_ratio * 30.0

    # 3) بونص عدم وجود فئات حرجة (30 كحد أقصى)
    has_critical = any(r.risk_state == RiskState.CRITICAL for r in risks)
    has_warning = any(r.risk_state == RiskState.WARNING for r in risks)
    if has_critical:
        alerts_points = 0.0
    elif has_warning:
        alerts_points = 15.0
    else:
        alerts_points = 30.0

    total = round(savings_points + adherence_points + alerts_points)
    total = max(0, min(total, 100))
    label, color = _label_for(total)

    # ---- بناء أسباب واضحة (البند رقم 15: "ليش حصلت هذي الدرجة؟") ----
    reasons = []

    if savings_rate_pct >= 20:
        reasons.append({"positive": True, "text": f"نسبة ادخارك {savings_rate_pct:.0f}% ممتازة"})
    elif savings_rate_pct >= 10:
        reasons.append({"positive": True, "text": f"نسبة ادخارك {savings_rate_pct:.0f}% معقولة، بس فيه مجال تتحسّن"})
    else:
        reasons.append({"positive": False, "text": f"نسبة ادخارك {savings_rate_pct:.0f}% منخفضة، حاولي توصلين لـ20%"})

    critical_names = [r.name for r in risks if r.risk_state == RiskState.CRITICAL]
    warning_names = [r.name for r in risks if r.risk_state == RiskState.WARNING]

    if critical_names:
        reasons.append({"positive": False, "text": f"تجاوزت ميزانية: {', '.join(critical_names)}"})
    elif warning_names:
        reasons.append({"positive": False, "text": f"قاربت تتجاوز ميزانية: {', '.join(warning_names)}"})
    else:
        reasons.append({"positive": True, "text": "ما فيه أي تجاوز كبير بأي فئة ميزانية"})

    if not risks or all(r.risk_state == RiskState.EXCELLENT for r in risks):
        reasons.append({"positive": True, "text": "كل فئات ميزانيتك ضمن الحدود المسموحة"})

    return HealthScore(
        score=total,
        label_ar=label,
        color=color,
        savings_points=savings_points,
        adherence_points=adherence_points,
        alerts_points=alerts_points,
        reasons=reasons,
    )

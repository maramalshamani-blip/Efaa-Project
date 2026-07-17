"""
literacy_engine.py
---------------------
محتوى الثقافة المالية — بطاقة "هل تعلم" يومية (تتغيّر تلقائياً كل يوم
بناءً على التاريخ)، بالإضافة لصفحة تعليمية بطاقات قصيرة، وسؤال يومي
يعطي نقاط عند الإجابة الصحيحة.

البند رقم 5 من ملاحظات لجنة التحكيم: تتبّع نقاط الأسئلة ومستوى المستخدم
(مبتدئ/متوسط/خبير) بشكل دائم، بدل ما تكون الأسئلة للعرض فقط بلا أثر.
"""

from __future__ import annotations
import json
from datetime import date
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
LITERACY_STATE_PATH = DATA_DIR / "literacy_state.json"

POINTS_PER_CORRECT_ANSWER = 10

# عتبات المستوى (بالنقاط الكلية)
LEVEL_THRESHOLDS = [
    (0, "مبتدئ", "#8B95AD"),
    (50, "متوسط", "#5B9BE0"),
    (120, "خبير", "#4FE89A"),
]


DAILY_TIPS = [
    "الادخار بنسبة 20% من الدخل الشهري يُعتبر من أفضل الممارسات المالية (قاعدة 50/30/20).",
    "صندوق الطوارئ المثالي يغطي 3-6 أشهر من مصاريفك الأساسية.",
    "الفرق بين الأصل والالتزام: الأصل يزيد ثروتك (استثمار)، والالتزام يقللها (دين).",
    "تتبّع مصاريفك اليومية الصغيرة — أحياناً 'مصاريف القهوة' تجمع مبلغ كبير آخر الشهر.",
    "قبل أي عملية شراء كبيرة، انتظري 24 ساعة قبل ما تقرري — يقلل الشراء الاندفاعي.",
    "الديون ذات الفائدة العالية (بطاقات الائتمان) لازم تُسدّد أولاً قبل التفكير بالاستثمار.",
    "حددي هدف ادخار بمبلغ ومدة واضحين — الأهداف المحددة أسهل تحقيقاً من 'بدّي أوفر'.",
    "التنويع في الاستثمار يقلل المخاطرة — لا تحطين كل مدخراتك في مكان واحد.",
    "راجعي اشتراكاتك الشهرية (تطبيقات، قنوات) كل 3 أشهر — كثير منها ينسى ويستمر يخصم.",
    "ميزانية 50/30/20: 50% احتياجات، 30% رغبات، 20% ادخار/سداد ديون.",
]

EDUCATION_CARDS = [
    {
        "title": "كيف أبني صندوق طوارئ؟",
        "icon": "ti-shield-check",
        "summary": "ابدئي بهدف صغير (1000 ر.س)، ثم وسّعيه تدريجياً ليغطي 3-6 أشهر من مصاريفك الأساسية. خليه في حساب توفير منفصل ما تلمسينه إلا للطوارئ الفعلية.",
    },
    {
        "title": "ما هي قاعدة 50/30/20؟",
        "icon": "ti-chart-pie",
        "summary": "طريقة بسيطة لتوزيع الراتب: 50% للاحتياجات الأساسية (سكن، فواتير)، 30% للرغبات (ترفيه، تسوق)، و20% للادخار أو سداد الديون.",
    },
    {
        "title": "ما هو الاستثمار؟",
        "icon": "ti-chart-line",
        "summary": "توظيف جزء من أموالك في أصول (أسهم، صناديق، عقار) بهدف نموها مع الوقت، بدل تركها بدون عائد. يحتاج بحث ومعرفة بالمخاطر قبل البدء.",
    },
    {
        "title": "الأصل مقابل الالتزام",
        "icon": "ti-scale",
        "summary": "الأصل (Asset) يضيف لثروتك مع الوقت مثل استثمار أو عقار مؤجر. الالتزام (Liability) يستهلك من دخلك مثل قرض أو بطاقة ائتمان غير مسددة.",
    },
    {
        "title": "لماذا نتجنب الديون عالية الفائدة؟",
        "icon": "ti-alert-hexagon",
        "summary": "فوائد بطاقات الائتمان قد تتجاوز 20-30% سنوياً، أعلى بكثير من أي عائد استثماري متوقع، فسدادها أولوية قبل أي هدف ادخار آخر.",
    },
]

# بنك أسئلة أكبر (مو سؤال واحد باليوم بس) — يسمح بتتبّع تقدّم حقيقي
QUIZ_BANK = [
    {"q": "ما نسبة الادخار الموصى بها من الدخل الشهري؟", "options": ["5%", "20%", "50%"], "answer": 1},
    {"q": "أي مما يلي يُعتبر 'أصل' (Asset)؟", "options": ["بطاقة ائتمان مديونة", "عقار مؤجر", "قرض سيارة"], "answer": 1},
    {"q": "صندوق الطوارئ المثالي يغطي كم شهر من المصاريف؟", "options": ["1 أسبوع", "3-6 أشهر", "10 سنوات"], "answer": 1},
    {"q": "أي جزء من قاعدة 50/30/20 يمثّل الرغبات؟", "options": ["50%", "30%", "20%"], "answer": 1},
    {"q": "ما أفضل وقت لسداد ديون بطاقات الائتمان؟", "options": ["بعد الاستثمار", "بأسرع وقت ممكن", "لا داعي للسداد"], "answer": 1},
    {"q": "التنويع في الاستثمار يهدف إلى:", "options": ["زيادة المخاطرة", "تقليل المخاطرة", "لا علاقة له بالمخاطرة"], "answer": 1},
]


def get_daily_tip(today: date) -> str:
    idx = today.toordinal() % len(DAILY_TIPS)
    return DAILY_TIPS[idx]


def get_daily_quiz(today: date) -> dict:
    idx = today.toordinal() % len(QUIZ_BANK)
    return {**QUIZ_BANK[idx], "id": idx}


def get_education_cards() -> list[dict]:
    return EDUCATION_CARDS


# ---------------------------------------------------------------------------
# تتبّع نقاط ومستوى المستخدم بشكل دائم
# ---------------------------------------------------------------------------
def _load_state() -> dict:
    if not LITERACY_STATE_PATH.exists():
        return {"points": 0, "answered_quiz_ids": []}
    with open(LITERACY_STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_state(state: dict) -> None:
    LITERACY_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LITERACY_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def _level_for(points: int) -> tuple[str, str]:
    level_name, color = LEVEL_THRESHOLDS[0][1], LEVEL_THRESHOLDS[0][2]
    for threshold, name, c in LEVEL_THRESHOLDS:
        if points >= threshold:
            level_name, color = name, c
    return level_name, color


def get_literacy_status() -> dict:
    """يرجع النقاط والمستوى الحالي للمستخدم."""
    state = _load_state()
    points = state.get("points", 0)
    level_name, color = _level_for(points)

    # النقاط المطلوبة للمستوى الجاي (لعرض شريط تقدّم)
    next_threshold = None
    for threshold, name, _ in LEVEL_THRESHOLDS:
        if threshold > points:
            next_threshold = threshold
            break

    return {
        "points": points,
        "level_name": level_name,
        "level_color": color,
        "next_level_threshold": next_threshold,
        "questions_answered": len(state.get("answered_quiz_ids", [])),
    }


def submit_quiz_answer(quiz_id: int, selected_index: int) -> dict:
    """
    تسجّل إجابة المستخدم على سؤال معيّن (مرة وحدة بس لكل سؤال — ما تكرر
    نقاط لنفس السؤال)، وترجع صح/خطأ + الحالة المحدّثة.
    """
    state = _load_state()
    answered = set(state.get("answered_quiz_ids", []))

    quiz = QUIZ_BANK[quiz_id % len(QUIZ_BANK)]
    is_correct = selected_index == quiz["answer"]
    already_answered = quiz_id in answered

    if is_correct and not already_answered:
        state["points"] = state.get("points", 0) + POINTS_PER_CORRECT_ANSWER
        answered.add(quiz_id)
        state["answered_quiz_ids"] = list(answered)
        _save_state(state)

    return {
        "correct": is_correct,
        "already_answered": already_answered,
        "correct_index": quiz["answer"],
        "status": get_literacy_status(),
    }


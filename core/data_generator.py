"""
data_generator.py
------------------
مولّد بيانات مالية افتراضية (Mock Data) يشبه شكل كشف حساب بنكي حقيقي.
الهدف: نستخدمه الآن بدل الـ API البنكي الحقيقي، ولاحقاً (الخطوة 5 في
الخطة) بس نستبدل مصدر البيانات بدون ما نغيّر باقي الكود.

كل عملية تخرج بصيغة JSON فيها:
{
    "id": "txn_00001",
    "date": "2024-05-23T14:32:00",
    "merchant_name": "Amazon",
    "amount": -120.50,          # سالب = مصروف، موجب = دخل
    "currency": "SAR"
}
"""

from __future__ import annotations
import json
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path


# ---------------------------------------------------------------------------
# قائمة التجار الافتراضيين مع نطاق مبلغ نموذجي لكل واحد (min, max)
# هذا يمثل "قواعد كشف الحساب الافتراضي" المطلوبة في نقطة البداية
# ---------------------------------------------------------------------------
# الدخل المرجعي اللي عليه معايرة كل مبالغ التجار تحت. أي دخل مستخدم
# مختلف يُقاس نسبةً لهذا الرقم (شوفي scale داخل generate_transactions).
BASELINE_INCOME = 6000

MERCHANTS = [
    # (اسم التاجر, الحد الأدنى, الحد الأقصى, هل دخل؟, وزن التكرار)
    # وزن أعلى = يتكرر أكثر في الشهر (عمليات يومية صغيرة)، ووزن واطي
    # للمصاريف النادرة والكبيرة (تعليم/مستشفى/أثاث) عشان يطلع شكل الشهر واقعي.
    ("Subway", 25, 60, False, 6),
    ("Starbucks", 15, 45, False, 8),
    ("HungerStation", 40, 120, False, 7),
    ("Jahez", 35, 100, False, 6),
    ("Panda", 80, 400, False, 5),
    ("Carrefour", 100, 500, False, 3),
    ("Danube", 90, 450, False, 3),
    ("Amazon.sa", 50, 300, False, 4),
    ("Noon", 60, 250, False, 4),
    ("SHEIN", 80, 200, False, 2),
    ("جرير", 60, 400, False, 2),
    ("ماكدونالدز", 25, 70, False, 5),
    ("البيك", 30, 80, False, 5),
    ("إكسترا", 80, 600, False, 1),
    ("Noon Food", 35, 110, False, 4),
    ("هرفي", 20, 55, False, 4),
    ("IKEA", 150, 500, False, 1),
    ("STC", 120, 250, False, 1),
    ("Mobily", 100, 200, False, 1),
    ("SEC كهرباء", 200, 400, False, 1),
    ("Uber", 15, 60, False, 6),
    ("Careem", 15, 60, False, 5),
    ("Aramco محطة وقود", 50, 150, False, 4),
    ("Nahdi صيدلية", 20, 120, False, 3),
    ("مستشفى دله", 100, 600, False, 1),
    ("Netflix اشتراك", 39, 39, False, 1),
    ("Spotify اشتراك", 19, 19, False, 1),
    ("VOX Cinema", 45, 120, False, 2),
    ("جامعة - رسوم دراسية", 300, 800, False, 1),
    ("تحويل STC Pay", 50, 300, False, 2),
    ("دفعة تمارا", 100, 500, False, 1),
    ("دفعة تابي", 80, 400, False, 1),
]

# مصادر دخل متنوعة (بخلاف الراتب الأساسي) — البند رقم 22: تنويع الدخل
EXTRA_INCOME_SOURCES = [
    # (اسم المصدر, الحد الأدنى, الحد الأقصى, احتمالية الظهور بالشهر 0-1)
    ("مكافأة أداء", 300, 1500, 0.35),
    ("تحويل من صديق", 50, 400, 0.4),
    ("استرداد مبلغ (Refund)", 30, 250, 0.3),
]


def _random_datetime_in_month(year: int, month: int) -> datetime:
    """يرجع تاريخ/وقت عشوائي داخل شهر معين."""
    start = datetime(year, month, 1)
    if month == 12:
        end = datetime(year + 1, 1, 1)
    else:
        end = datetime(year, month + 1, 1)
    delta_seconds = int((end - start).total_seconds())
    return start + timedelta(seconds=random.randint(0, delta_seconds - 1))


def generate_transactions(
    count: int = 60,
    year: int = 2024,
    month: int = 5,
    salary_amount: float | None = None,
    seed: int | None = None,
) -> list[dict]:
    """
    يولّد قائمة عمليات مالية افتراضية لشهر معين.

    - count: عدد العمليات المطلوب توليدها (غير شاملة الراتب، اللي يُضاف
      تلقائياً مرة وحدة في أول الشهر لو salary_amount محددة).
    - salary_amount: لو محددة، تضيف عملية دخل واحدة بمبلغ ثابت (الراتب
      الحقيقي للمستخدم) بدل ما يكون عشوائي.

    ملاحظة مهمة: كل مبالغ التجار في MERCHANTS معايرة على دخل مرجعي
    (BASELINE_INCOME = 6000 ر.س). لو دخل المستخدم مختلف، نقيس كل
    المبالغ نسبياً (scale) عشان البيانات تفضل واقعية ومتّسقة داخلياً.
    """
    if seed is not None:
        random.seed(seed)

    if salary_amount:
        scale = salary_amount / BASELINE_INCOME
        scale = max(0.15, min(scale, 4.0))
    else:
        scale = 1.0

    transactions: list[dict] = []

    # إضافة الراتب كأول عملية في الشهر (لو محدد)
    if salary_amount is not None:
        transactions.append({
            "id": f"txn_{uuid.uuid4().hex[:8]}",
            "date": datetime(year, month, 1, 9, 0, 0).isoformat(),
            "merchant_name": "راتب شهري",
            "amount": round(salary_amount, 2),
            "currency": "SAR",
        })

    # مصادر دخل إضافية عشوائية (البند 22: تنويع الدخل بخلاف الراتب)
    for name, min_amt, max_amt, probability in EXTRA_INCOME_SOURCES:
        if random.random() < probability:
            transactions.append({
                "id": f"txn_{uuid.uuid4().hex[:8]}",
                "date": _random_datetime_in_month(year, month).isoformat(),
                "merchant_name": name,
                "amount": round(random.uniform(min_amt, max_amt) * scale, 2),
                "currency": "SAR",
            })

    names = [m[0] for m in MERCHANTS]
    weights = [m[4] for m in MERCHANTS]

    for _ in range(count):
        name, min_amt, max_amt, is_income, _weight = random.choices(
            MERCHANTS, weights=weights, k=1
        )[0]
        amount = round(max(1.0, random.uniform(min_amt, max_amt) * scale), 2)
        if not is_income:
            amount = -amount

        transactions.append({
            "id": f"txn_{uuid.uuid4().hex[:8]}",
            "date": _random_datetime_in_month(year, month).isoformat(),
            "merchant_name": name,
            "amount": amount,
            "currency": "SAR",
        })

    # ترتيب حسب التاريخ (الأحدث أولاً - زي أغلب تطبيقات البنوك)
    transactions.sort(key=lambda t: t["date"], reverse=True)
    return transactions


def save_transactions_to_json(transactions: list[dict], path: str | Path) -> None:
    """يحفظ قائمة العمليات في ملف JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(transactions, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # تشغيل مباشر: يولد شهر افتراضي ويحفظه في data/mock_transactions.json
    txns = generate_transactions(count=60, salary_amount=6000, seed=42)
    save_transactions_to_json(txns, Path(__file__).parent.parent / "data" / "mock_transactions.json")
    print(f"تم توليد {len(txns)} عملية وحفظها في data/mock_transactions.json")

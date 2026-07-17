"""
categorizer.py
----------------
قاموس الكلمات المفتاحية ومحرك تصنيف العمليات المالية.

الفكرة: كل عملية عندها اسم تاجر (merchant_name). نبحث عن كلمات مفتاحية
داخل الاسم (عربي/إنجليزي) ونحدد الفئة المناسبة. لو ما لقينا أي تطابق،
ترجع الفئة "أخرى".

هذا الملف مصمم يكون سهل التوسعة: بس تضيف كلمات جديدة في القاموس تحت.
"""

from __future__ import annotations
import re
from typing import Optional


# ---------------------------------------------------------------------------
# 1) الفئات الرئيسية المستخدمة في التطبيق
# ---------------------------------------------------------------------------
class Category:
    FOOD = "طعام ومطاعم"
    GROCERIES = "بقالة وسوبرماركت"
    SHOPPING = "تسوق"
    BILLS = "فواتير وخدمات"
    TRANSPORT = "مواصلات"
    HEALTH = "صحة"
    ENTERTAINMENT = "ترفيه"
    EDUCATION = "تعليم"
    SUBSCRIPTIONS = "اشتراكات"
    INCOME = "دخل"
    TRANSFER = "تحويلات"
    SAVINGS = "ادخار"
    OTHER = "أخرى"


# ---------------------------------------------------------------------------
# 2) قاموس الكلمات المفتاحية → الفئة
#    ملاحظة: المقارنة تتم بعد تحويل النص لأحرف صغيرة، فما يهم حالة الأحرف.
# ---------------------------------------------------------------------------
KEYWORD_MAP: dict[str, str] = {
    # طعام ومطاعم
    "subway": Category.FOOD,
    "مطعم": Category.FOOD,
    "كودو": Category.FOOD,
    "kudu": Category.FOOD,
    "starbucks": Category.FOOD,
    "ستاربكس": Category.FOOD,
    "مقهى": Category.FOOD,
    "كافيه": Category.FOOD,
    "cafe": Category.FOOD,
    "hungerstation": Category.FOOD,
    "هنقرستيشن": Category.FOOD,
    "jahez": Category.FOOD,
    "جاهز": Category.FOOD,
    "toyou": Category.FOOD,
    "مطاعم": Category.FOOD,
    "شاورما": Category.FOOD,
    "ماكدونالدز": Category.FOOD,
    "mcdonald": Category.FOOD,
    "البيك": Category.FOOD,
    "albaik": Category.FOOD,
    "هرفي": Category.FOOD,
    "herfy": Category.FOOD,
    "نون فود": Category.FOOD,
    "noon food": Category.FOOD,
    "بيتزا": Category.FOOD,
    "pizza": Category.FOOD,
    "مطبخ": Category.FOOD,

    # بقالة وسوبرماركت
    "بنده": Category.GROCERIES,
    "panda": Category.GROCERIES,
    "كارفور": Category.GROCERIES,
    "carrefour": Category.GROCERIES,
    "danube": Category.GROCERIES,
    "الدانوب": Category.GROCERIES,
    "othaim": Category.GROCERIES,
    "العثيم": Category.GROCERIES,
    "بقالة": Category.GROCERIES,
    "تموينات": Category.GROCERIES,

    # تسوق
    "amazon": Category.SHOPPING,
    "أمازون": Category.SHOPPING,
    "noon": Category.SHOPPING,
    "نون": Category.SHOPPING,
    "extra": Category.SHOPPING,
    "إكسترا": Category.SHOPPING,
    "جرير": Category.SHOPPING,
    "jarir": Category.SHOPPING,
    "shein": Category.SHOPPING,
    "شي إن": Category.SHOPPING,
    "ikea": Category.SHOPPING,
    "ايكيا": Category.SHOPPING,
    "h&m": Category.SHOPPING,
    "zara": Category.SHOPPING,
    "زارا": Category.SHOPPING,
    "مركز تسوق": Category.SHOPPING,
    "mall": Category.SHOPPING,

    # فواتير وخدمات
    "stc": Category.BILLS,
    "اس تي سي": Category.BILLS,
    "mobily": Category.BILLS,
    "موبايلي": Category.BILLS,
    "zain": Category.BILLS,
    "زين": Category.BILLS,
    "كهرباء": Category.BILLS,
    "electricity": Category.BILLS,
    "مياه": Category.BILLS,
    "water": Category.BILLS,
    "اتصالات": Category.BILLS,
    "فاتورة": Category.BILLS,
    "internet": Category.BILLS,
    "انترنت": Category.BILLS,

    # مواصلات
    "uber": Category.TRANSPORT,
    "اوبر": Category.TRANSPORT,
    "كريم": Category.TRANSPORT,
    "careem": Category.TRANSPORT,
    "بنزين": Category.TRANSPORT,
    "petrol": Category.TRANSPORT,
    "aramco": Category.TRANSPORT,
    "محطة وقود": Category.TRANSPORT,
    "sapco": Category.TRANSPORT,
    "توكل": Category.TRANSPORT,
    "parking": Category.TRANSPORT,
    "موقف": Category.TRANSPORT,

    # صحة
    "صيدلية": Category.HEALTH,
    "pharmacy": Category.HEALTH,
    "nahdi": Category.HEALTH,
    "النهدي": Category.HEALTH,
    "مستشفى": Category.HEALTH,
    "hospital": Category.HEALTH,
    "عيادة": Category.HEALTH,
    "clinic": Category.HEALTH,
    "تأمين طبي": Category.HEALTH,

    # ترفيه
    "netflix": Category.ENTERTAINMENT,
    "نتفلكس": Category.ENTERTAINMENT,
    "cinema": Category.ENTERTAINMENT,
    "سينما": Category.ENTERTAINMENT,
    "vox": Category.ENTERTAINMENT,
    "شاهد": Category.ENTERTAINMENT,
    "shahid": Category.ENTERTAINMENT,
    "playstation": Category.ENTERTAINMENT,
    "بلايستيشن": Category.ENTERTAINMENT,
    "steam": Category.ENTERTAINMENT,

    # تعليم
    "جامعة": Category.EDUCATION,
    "university": Category.EDUCATION,
    "مدرسة": Category.EDUCATION,
    "school": Category.EDUCATION,
    "udemy": Category.EDUCATION,
    "كورس": Category.EDUCATION,
    "course": Category.EDUCATION,

    # اشتراكات
    "spotify": Category.SUBSCRIPTIONS,
    "سبوتيفاي": Category.SUBSCRIPTIONS,
    "icloud": Category.SUBSCRIPTIONS,
    "google one": Category.SUBSCRIPTIONS,
    "اشتراك": Category.SUBSCRIPTIONS,
    "subscription": Category.SUBSCRIPTIONS,

    # دخل
    "راتب": Category.INCOME,
    "salary": Category.INCOME,
    "مكافأة": Category.INCOME,
    "bonus": Category.INCOME,

    # تحويلات
    "تحويل": Category.TRANSFER,
    "استرداد": Category.INCOME,
    "refund": Category.INCOME,
    "transfer": Category.TRANSFER,
    "stc pay": Category.TRANSFER,
    "stcpay": Category.TRANSFER,
    "tamara": Category.TRANSFER,
    "تمارا": Category.TRANSFER,
    "tabby": Category.TRANSFER,
    "تابي": Category.TRANSFER,
}


# ترتيب المطابقة: نتأكد إننا نبحث عن أطول الكلمات المفتاحية أولاً
# عشان "stc pay" ما تنطبق غلط على "stc" مثلاً.
_SORTED_KEYWORDS = sorted(KEYWORD_MAP.keys(), key=len, reverse=True)


def classify_merchant(merchant_name: str) -> str:
    """
    تاخذ اسم التاجر وترجع الفئة المناسبة بناءً على الكلمات المفتاحية.
    لو ما فيه أي تطابق، ترجع Category.OTHER.
    """
    if not merchant_name:
        return Category.OTHER

    normalized = merchant_name.strip().lower()

    for keyword in _SORTED_KEYWORDS:
        if keyword in normalized:
            return KEYWORD_MAP[keyword]

    return Category.OTHER


def classify_transaction(transaction: dict) -> dict:
    """
    تاخذ dict لعملية مالية فيها مفتاح merchant_name، وتضيف لها مفتاح
    'category' بناءً على التصنيف. ترجع نسخة معدّلة من العملية.
    """
    updated = dict(transaction)
    updated["category"] = classify_merchant(transaction.get("merchant_name", ""))
    return updated


# دمج الفئات إلى مجموعات أوسع (احتياجات / رغبات / ادخار) تستخدم في شاشة
# "تحليل الميزانية" (Needs / Wants / Savings) - تقدر تعدلها حسب استراتيجيتكم
BUDGET_GROUP_MAP: dict[str, str] = {
    Category.GROCERIES: "احتياجات",
    Category.BILLS: "احتياجات",
    Category.TRANSPORT: "احتياجات",
    Category.HEALTH: "احتياجات",
    Category.EDUCATION: "احتياجات",

    Category.FOOD: "رغبات",
    Category.SHOPPING: "رغبات",
    Category.ENTERTAINMENT: "رغبات",
    Category.SUBSCRIPTIONS: "رغبات",
    Category.OTHER: "رغبات",

    Category.SAVINGS: "ادخار",
    Category.TRANSFER: "ادخار",

    Category.INCOME: "دخل",  # لا تدخل ضمن توزيع الميزانية
}


def get_budget_group(category: str) -> str:
    """ترجع المجموعة الأوسع (احتياجات/رغبات/ادخار/دخل) لفئة معينة."""
    return BUDGET_GROUP_MAP.get(category, "رغبات")

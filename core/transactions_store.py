"""
transactions_store.py
------------------------
البند رقم 3 من ملاحظات لجنة التحكيم: خلي العمليات المالية قابلة
للتعديل (إضافة/حذف)، بدل ما تكون للعرض فقط، بحيث أي تعديل ينعكس
تلقائيًا على الشجرة، مؤشر الصحة، المستشار، والرسوم البيانية.

الفكرة: أول مرة نحتاج فيها عمليات شهر معين، نولّدها (بنفس منطق
data_generator سابقاً) ونحفظها بملف. بعدين أي طلب لنفس الشهر يرجع نفس
البيانات المحفوظة (مو توليد عشوائي جديد كل مرة)، وأي إضافة/حذف تُحفظ
مباشرة في نفس الملف.
"""

from __future__ import annotations
import json
import uuid
from datetime import datetime
from pathlib import Path

from .data_generator import generate_transactions

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STORE_PATH = DATA_DIR / "transactions_store.json"


def _load_store() -> dict[str, list[dict]]:
    if not STORE_PATH.exists():
        return {}
    with open(STORE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_store(store: dict[str, list[dict]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(STORE_PATH, "w", encoding="utf-8") as f:
        json.dump(store, f, ensure_ascii=False, indent=2)


def _month_key(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}"


def get_transactions(year: int, month: int, salary_amount: float | None = None) -> list[dict]:
    """
    يرجع عمليات شهر معين. أول مرة يتولد الشهر تلقائياً (عمليات واقعية
    مبنية على راتب المستخدم)، وبعدها يرجع نفس النسخة المحفوظة دائماً
    (حتى لو المستخدم عدّل/حذف/أضاف عمليات).
    """
    store = _load_store()
    key = _month_key(year, month)

    if key not in store:
        seed = year * 100 + month
        txns = generate_transactions(
            count=28, year=year, month=month,
            salary_amount=salary_amount or 6000, seed=seed,
        )
        store[key] = txns
        _save_store(store)

    return store[key]


def add_transaction(year: int, month: int, merchant_name: str, amount: float, date_str: str | None = None) -> list[dict]:
    """يضيف عملية جديدة يدوياً ويرجع القائمة المحدّثة كاملة."""
    store = _load_store()
    key = _month_key(year, month)

    if key not in store:
        store[key] = get_transactions(year, month)

    new_txn = {
        "id": f"txn_{uuid.uuid4().hex[:8]}",
        "date": date_str or datetime(year, month, min(28, datetime.now().day)).isoformat(),
        "merchant_name": merchant_name,
        "amount": amount,
        "currency": "SAR",
    }
    store[key].append(new_txn)
    store[key].sort(key=lambda t: t["date"], reverse=True)
    _save_store(store)
    return store[key]


def update_transaction(year: int, month: int, txn_id: str, merchant_name: str, amount: float, date_str: str | None = None) -> list[dict]:
    """يعدّل عملية موجودة (الاسم/المبلغ/التاريخ) ويرجع القائمة المحدّثة."""
    store = _load_store()
    key = _month_key(year, month)

    if key not in store:
        return []

    for t in store[key]:
        if t["id"] == txn_id:
            t["merchant_name"] = merchant_name
            t["amount"] = amount
            if date_str:
                t["date"] = date_str
            break

    store[key].sort(key=lambda t: t["date"], reverse=True)
    _save_store(store)
    return store[key]


def delete_transaction(year: int, month: int, txn_id: str) -> list[dict]:
    """يحذف عملية بمعرّفها ويرجع القائمة المحدّثة."""
    store = _load_store()
    key = _month_key(year, month)

    if key not in store:
        return []

    store[key] = [t for t in store[key] if t["id"] != txn_id]
    _save_store(store)
    return store[key]

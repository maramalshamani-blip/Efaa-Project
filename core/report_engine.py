"""
report_engine.py
-------------------
توليد تقرير شهري بصيغة PDF فيه: الرصيد، الميزانية، أفضل/أسوأ فئة صرف،
نسبة الادخار، مؤشر الصحة المالية، والأهداف.

يستخدم reportlab لإنشاء الملف، و arabic_reshaper + python-bidi عشان
النص العربي يطلع متصل وباتجاه صحيح (RTL) داخل الـ PDF — reportlab
لحاله ما يدعم تشكيل الحروف العربية تلقائياً.

الخط المستخدم (Amiri — خط نسخي عربي رسمي) مرفق داخل مجلد المشروع نفسه (assets/fonts)
عشان التقرير يشتغل على أي جهاز بدون الاعتماد على خطوط النظام.
"""

from __future__ import annotations
from pathlib import Path
from datetime import date

import arabic_reshaper
from bidi.algorithm import get_display

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"
FONT_REGULAR = "ArabicReport"
FONT_BOLD = "ArabicReportBold"

_fonts_registered = False


def _register_fonts():
    global _fonts_registered
    if _fonts_registered:
        return
    pdfmetrics.registerFont(TTFont(FONT_REGULAR, str(FONT_DIR / "Amiri-Regular.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(FONT_DIR / "Amiri-Bold.ttf")))
    _fonts_registered = True


def ar(text: str) -> str:
    """يشكّل النص العربي (يوصل الحروف) ويرتبه لاتجاه RTL صحيح داخل الـ PDF."""
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def _wrap_arabic(text: str, max_chars: int = 58) -> list[str]:
    """يلف نص عربي طويل لعدة أسطر (تقسيم بسيط على الكلمات)."""
    words = text.split(" ")
    lines, current = [], ""
    for w in words:
        if len(current) + len(w) + 1 > max_chars:
            lines.append(current.strip())
            current = w
        else:
            current += " " + w
    if current.strip():
        lines.append(current.strip())
    return lines


def _build_executive_summary(health_score: dict, budget_summary: dict, worst_category: dict | None) -> str:
    """جملة أو جملتين تلخّص شهر المستخدم المالي بالكامل (البند رقم 13)."""
    score = health_score["score"]
    savings_rate = budget_summary["savings_rate_pct"]

    if score >= 80:
        opening = f"شهر ممتاز! مؤشر صحتك المالية {score}/100 ونسبة ادخارك {savings_rate}%."
    elif score >= 60:
        opening = f"شهر جيد بشكل عام، مؤشر صحتك المالية {score}/100 ونسبة ادخارك {savings_rate}%."
    elif score >= 40:
        opening = f"شهر متوسط، مؤشر صحتك المالية {score}/100 — فيه مجال حقيقي للتحسّن."
    else:
        opening = f"هذا الشهر يحتاج انتباه، مؤشر صحتك المالية {score}/100 فقط."

    if worst_category and worst_category.get("delta_pct", 0) > 0:
        detail = f" أكبر ارتفاع كان في {worst_category['name']} بنسبة {worst_category['delta_pct']:.0f}%."
    else:
        detail = ""

    return opening + detail


def _build_recommendation(health_score: dict, worst_category: dict | None) -> str:
    """توصية عملية واحدة للشهر القادم بناءً على أضعف نقطة هذا الشهر."""
    if worst_category and worst_category.get("delta_pct", 0) > 15:
        return (
            f"ركّزي الشهر الجاي على تقليل مصروف «{worst_category['name']}» — "
            f"حتى تخفيض بسيط (10-15%) بيرفع مؤشر صحتك المالية ويقرّبك من أهدافك."
        )
    if health_score["score"] < 60:
        return "جرّبي تزيدين نسبة ادخارك تدريجياً 2-3% الشهر الجاي، وراقبي التنبيهات أول بأول بدل آخر الشهر."
    return "أداؤك مستقر — حاولي تحافظين على نفس النمط، وفكري تزيدين هدف ادخار جديد إذا قدرتِ."


def generate_monthly_report(
    output_path: str,
    user_name: str,
    year: int,
    month: int,
    budget_summary: dict,
    health_score: dict,
    goals: list[dict],
    best_category: dict | None,
    worst_category: dict | None,
    tree_state: dict,
) -> str:
    """يبني تقرير PDF شهري ويحفظه في output_path. يرجع نفس المسار."""
    _register_fonts()

    MONTH_NAMES = ["", "يناير","فبراير","مارس","أبريل","مايو","يونيو",
                   "يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]

    c = canvas.Canvas(output_path, pagesize=A4)
    width, height = A4
    right = width - 20 * mm
    y = height - 25 * mm

    # ---- إطار رسمي للصفحة ----
    c.setStrokeColor(colors.HexColor("#C9A24B"))
    c.setLineWidth(1.1)
    c.rect(9 * mm, 9 * mm, width - 18 * mm, height - 18 * mm, fill=0, stroke=1)

    def draw_line(text, size=11, bold=False, color=colors.HexColor("#1A1A2E"), gap=8 * mm):
        nonlocal y
        c.setFont(FONT_BOLD if bold else FONT_REGULAR, size)
        c.setFillColor(color)
        c.drawRightString(right, y, ar(text))
        y -= gap

    def draw_section_title(text):
        nonlocal y
        draw_line(text, size=14, bold=True, gap=6 * mm)
        c.setStrokeColor(colors.HexColor("#C9A24B"))
        c.setLineWidth(0.7)
        c.line(20 * mm, y, right, y)
        y -= 5 * mm

    # ---- الترويسة ----
    c.setFillColor(colors.HexColor("#0A0F1E"))
    c.rect(0, height - 32 * mm, width, 32 * mm, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#C9A24B"))
    c.rect(0, height - 32.8 * mm, width, 0.8 * mm, fill=1, stroke=0)
    c.setFont(FONT_BOLD, 20)
    c.setFillColor(colors.white)
    c.drawRightString(right, height - 15 * mm, ar("التقرير المالي الشهري"))
    c.setFont(FONT_REGULAR, 11)
    c.setFillColor(colors.HexColor("#8B95AD"))
    c.drawRightString(right, height - 23 * mm, ar(f"{user_name} — {MONTH_NAMES[month]} {year}"))

    y = height - 45 * mm

    # ---- ملخص تنفيذي ----
    draw_section_title("ملخص تنفيذي")
    summary_text = _build_executive_summary(health_score, budget_summary, worst_category)
    for line in _wrap_arabic(summary_text, max_chars=58):
        draw_line(line, size=10.5, gap=6 * mm)
    y -= 3 * mm

    # ---- مؤشر الصحة المالية ----
    draw_section_title("مؤشر الصحة المالية")
    c.setFont(FONT_BOLD, 26)
    c.setFillColor(colors.HexColor(health_score["color"]))
    c.drawRightString(right, y, f"{health_score['score']} / 100")
    y -= 7 * mm
    draw_line(f"التقييم: {health_score['label_ar']}", size=11, gap=12 * mm)

    # ---- ملخص الميزانية ----
    draw_section_title("ملخص الميزانية")
    draw_line(f"إجمالي الدخل: {budget_summary['total_income']:,.2f} ر.س")
    draw_line(f"إجمالي الصرف: {budget_summary['total_spent']:,.2f} ر.س")
    draw_line(f"المتبقي: {budget_summary['remaining']:,.2f} ر.س")
    draw_line(f"نسبة الادخار: {budget_summary['savings_rate_pct']}%", gap=12 * mm)

    # ---- أفضل/أسوأ فئة صرف ----
    draw_section_title("أبرز التغييرات")
    if worst_category:
        draw_line(
            f"أعلى زيادة صرف: {worst_category['name']} "
            f"({worst_category['previous']:,.0f} ← {worst_category['current']:,.0f} ر.س، "
            f"{worst_category['delta_pct']:+.0f}%)"
        )
    if best_category:
        draw_line(
            f"أكبر تحسّن: {best_category['name']} "
            f"({best_category['previous']:,.0f} ← {best_category['current']:,.0f} ر.س، "
            f"{best_category['delta_pct']:+.0f}%)",
            gap=12 * mm,
        )

    # ---- حالة الشجرة ----
    draw_section_title("حالة شجرة الادخار")
    draw_line(f"المرحلة: {tree_state['stage_name_ar']}   |   الصحة: {tree_state['health_name_ar']}", gap=12 * mm)

    # ---- الأهداف ----
    draw_section_title("الأهداف")
    for g in goals:
        draw_line(f"{g['name']}: {g['saved']:,.0f} / {g['target']:,.0f} ر.س ({g['pct']}%)")

    y -= 3 * mm
    # ---- توصية الشهر القادم ----
    draw_section_title("توصية الشهر القادم")
    recommendation = _build_recommendation(health_score, worst_category)
    for line in _wrap_arabic(recommendation, max_chars=58):
        draw_line(line, size=10.5, gap=6 * mm)

    # ---- تذييل رسمي ----
    from datetime import datetime as _dt
    ref_number = f"{year}{month:02d}-{abs(hash(user_name)) % 10000:04d}"
    c.setStrokeColor(colors.HexColor("#2A3552"))
    c.setLineWidth(0.5)
    c.line(20 * mm, 18 * mm, right, 18 * mm)
    c.setFont(FONT_REGULAR, 8)
    c.setFillColor(colors.HexColor("#8B95AD"))
    c.drawRightString(right, 14 * mm, ar(f"رقم التقرير: {ref_number}"))
    c.drawString(20 * mm, 14 * mm, f"{_dt.now().strftime('%Y-%m-%d')}")
    c.drawCentredString(width / 2, 14 * mm, ar("تم إنشاء هذا التقرير تلقائياً من تطبيق الادخار الذكي"))
    c.drawCentredString(width / 2, 10.5 * mm, "1 / 1")

    c.save()
    return output_path

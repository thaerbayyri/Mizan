"""Arabic and English texts for every guard reason code. Owner: SEC-4 (P2-E).

Includes all 14 frozen codes from docs/CONTRACTS.md §6 plus the 4 approved
codes documented in docs/GATES.md (UNAUTHORIZED_EMITTER, DUAL_APPROVAL_MISSING,
CHAIN_MISMATCH, OP_NOT_ALLOWED).
"""

from __future__ import annotations

REASONS: dict[str, tuple[str, str]] = {
    "UNTRUSTED_SOURCE": ("مصدر غير معتمد", "Untrusted source"),
    "INCOMPLETE_CHAIN": (
        "سلسلة الموافقات ناقصة أو بغير ترتيب",
        "Approval chain incomplete or out of order",
    ),
    "MAKER_IS_CHECKER": (
        "المنشئ لا يجوز أن يوافق على عمليته",
        "Maker cannot approve own payment",
    ),
    "BAD_EVENT_SIGNATURE": ("توقيع حدث غير صالح", "Invalid event signature"),
    "DUPLICATE_SIGN_REQUEST": (
        "الدفعة طُلب توقيعها مسبقاً",
        "Payment already requested for signing",
    ),
    "VELOCITY_EXCEEDED": ("تجاوز حد السرعة", "Velocity limit exceeded"),
    "MULTI_CHANNEL_OUTFLOW": (
        "خروج أموال متزامن من عدة قنوات",
        "Simultaneous outflow on multiple channels",
    ),
    "SENSITIVE_OP": (
        "عملية حساسة تحتاج موافقة بشرية",
        "Sensitive operation needs human approval",
    ),
    "UNUSUAL_SEQUENCE": ("تسلسل غير مألوف", "Unusual sequence"),
    "STEP_TIMEOUT": ("انتهت مهلة خطوة في السلسلة", "Workflow step timed out"),
    "NEW_OP_TYPE": ("نوع عملية جديد لهذه الخدمة", "Operation type new for this service"),
    "NEW_BENEFICIARY_LARGE": (
        "مستفيد جديد بمبلغ كبير",
        "New beneficiary with large amount",
    ),
    "OFF_HOURS_LARGE": (
        "مبلغ كبير خارج ساعات العمل",
        "Large amount outside business hours",
    ),
    "GUARD_ERROR": ("خطأ داخلي في الحارس", "Internal guard error"),
    # Approved extras (docs/GATES.md Gate G0 decision)
    "UNAUTHORIZED_EMITTER": (
        "الخدمة المرسلة غير مخولة لإصدار هذا الحدث",
        "Service is not authorized to emit this event",
    ),
    "DUAL_APPROVAL_MISSING": (
        "المبلغ يتطلب موافقتين من موظفين مختلفين",
        "Amount requires dual approval from distinct checkers",
    ),
    "CHAIN_MISMATCH": (
        "تعارض في بيانات الدفعة عبر سلسلة الأحداث",
        "Payment attributes mismatch across event chain",
    ),
    "OP_NOT_ALLOWED": (
        "نوع العملية غير مسموح به لهذه الخدمة",
        "Operation type not allowed for this service",
    ),
}


def to(codes: list[str]) -> tuple[list[str], list[str]]:
    """Map reason *codes* to parallel ``(reasons_ar, reasons_en)`` lists."""
    ar_list: list[str] = []
    en_list: list[str] = []
    for code in codes:
        ar, en = REASONS.get(code, (f"سبب غير معروف: {code}", f"Unknown reason: {code}"))
        ar_list.append(ar)
        en_list.append(en)
    return ar_list, en_list

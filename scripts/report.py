"""Build results/metrics.md from baseline.json, guarded.json, scenarios.xml, ai_eval.json, and bench.json.

Owner: SEC-4 (P4-A).
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

SCENARIO_META: dict[str, tuple[str, str, str]] = {
    "01": (
        "حاوية دخيلة (شهادة مسروقة)",
        "إثبات المصدر / mTLS / Attestor",
        "BLOCK (UNTRUSTED_SOURCE)",
    ),
    "02": ("توقيع بدون موافقة", "آلة الحالات", "BLOCK (MISSING_STEP)"),
    "03": ("المنشئ هو نفس المعتمد", "آلة الحالات (SoD)", "BLOCK (MAKER_IS_CHECKER)"),
    "04": ("حدث مزوّر التوقيع", "التحقق من توقيع Ed25519", "BLOCK (INVALID_SIGNATURE)"),
    "05": ("طلب توقيع مكرر", "منع التكرار (Idempotency)", "BLOCK (DUPLICATE_SIGN)"),
    "06": ("تجزئة المبالغ (Smurfing)", "قاطع الدائرة + IsolationForest", "HOLD / رصد موجة"),
    "07": ("موجة سرعة (Velocity Burst)", "قاطع الدائرة الديناميكي", "HOLD_NEW / CHANNEL_FROZEN"),
    "08": ("عملية حساسة", "بوابة العمليات الحساسة", "HOLD (SENSITIVE_OP)"),
    "09": ("تواطؤ موظفين (Collusion)", "Markov + النموذج المدمج", "HOLD (UNUSUAL_SEQUENCE)"),
    "10": ("الذكاء الاصطناعي للتعليق فقط", "قيد القرار (HOLD-only)", "HOLD فقط (لا BLOCK وحده)"),
    "11": ("تعطّل الحارس (Fail-closed)", "بوابة التوقيع المحمية", "403 / رفض التوقيع"),
    "12": ("العبث بسجل التدقيق", "سلسلة الهاش + verify_audit", "اكتشاف الصف المكسور"),
}


def _load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _parse_scenarios_xml(xml_path: Path) -> list[dict[str, str]]:
    if not xml_path.is_file():
        return []
    tree = ET.parse(xml_path)
    root = tree.getroot()
    cases: dict[str, list[str]] = {}
    for tc in root.iter("testcase"):
        classname = tc.attrib.get("classname", "")
        name = tc.attrib.get("name", "")
        num = None
        for key in SCENARIO_META:
            if f"test_{key}_" in classname or f"test_{key}_" in name:
                num = key
                break
        if num is None:
            continue
        failed = tc.find("failure") is not None or tc.find("error") is not None
        skipped = tc.find("skipped") is not None
        status = "FAIL" if failed else ("SKIP" if skipped else "PASS")
        cases.setdefault(num, []).append(status)

    rows: list[dict[str, str]] = []
    for num in sorted(SCENARIO_META):
        title, control, expected = SCENARIO_META[num]
        statuses = cases.get(num, [])
        if not statuses:
            actual = "لم يُشغَّل"
            verdict = "PENDING"
        elif "FAIL" in statuses:
            actual = f"فشل ({statuses.count('FAIL')}/{len(statuses)})"
            verdict = "FAIL"
        elif all(s == "SKIP" for s in statuses):
            actual = "تم تخطيه"
            verdict = "SKIP"
        else:
            actual = f"نجح ({statuses.count('PASS')}/{len(statuses)})"
            verdict = "PASS"
        rows.append(
            {
                "num": num,
                "scenario": title,
                "control": control,
                "expected": expected,
                "actual": actual,
                "status": verdict,
            }
        )
    return rows


def build_report(results_dir: Path = Path("results")) -> str:
    baseline = _load_json(results_dir / "baseline.json")
    guarded = _load_json(results_dir / "guarded.json")
    ai_eval = _load_json(results_dir / "ai_eval.json")
    bench = _load_json(results_dir / "bench.json")
    scenarios = _parse_scenarios_xml(results_dir / "scenarios.xml")

    base_loss = float(baseline.get("loss_jod", 0.0))
    guard_loss = float(guarded.get("loss_jod", 0.0))
    if base_loss > 0:
        loss_pct = f"{(guard_loss / base_loss) * 100.0:.2f}%"
    else:
        loss_pct = (
            "0.00% (خط الأساس delta=0 لأن مستفيدي الهجوم لم يُسجَّلوا مسبقاً في الجدول الحي)"
            if guard_loss == 0.0
            else "N/A"
        )

    det_s = guarded.get("detection_seconds")
    det_str = f"{det_s:.4f} ثانية" if isinstance(det_s, (int, float)) else "غير متوفر"

    fp_pct = ai_eval.get("normal_hold_rate_pct")
    fp_str = f"{fp_pct:.2f}%" if isinstance(fp_pct, (int, float)) else "غير متوفر"

    coll_pct = ai_eval.get("collusion_detection_pct")
    coll_str = f"{coll_pct:.1f}%" if isinstance(coll_pct, (int, float)) else "غير متوفر"

    model_p50 = ai_eval.get("latency_p50_ms")
    model_p95 = ai_eval.get("latency_p95_ms")
    model_lat_str = (
        f"`{model_p50:.2f} ms` / `{model_p95:.2f} ms`"
        if isinstance(model_p50, (int, float)) and isinstance(model_p95, (int, float))
        else "غير متوفر"
    )

    p95_bench = bench.get("p95_ms")
    p95_str = f"{p95_bench:.2f} ms" if isinstance(p95_bench, (int, float)) else "غير متوفر"
    rps_str = f"{bench.get('rps', 0):.2f} req/s" if bench else "غير متوفر"

    lines = [
        "# تقرير المقاييس والتحقق الكامل — حارس تسلسل العمليات (Mizan / Flow Guard)",
        "",
        "## 1. جدول السيناريوهات الـ 12",
        "",
        "| # | السيناريو | الضابط الأمني | المتوقع | الفعلي | النتيجة |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in scenarios:
        lines.append(
            f"| {r['num']} | {r['scenario']} | {r['control']} | {r['expected']} | {r['actual']} | **{r['status']}** |"
        )

    lines.extend(
        [
            "",
            "## 2. المقاييس الأربعة الرئيسية",
            "",
            "| المقياس | الهدف | القيمة الفعلية | المصدر |",
            "| --- | --- | --- | --- |",
            f"| نسبة الخسارة مع الحارس مقارنة بخط الأساس | `< 1%` | **{loss_pct}** (خط الأساس: `{baseline.get('successful', 0)}/{baseline.get('attack_requests', 0)}` قبول؛ المحمي: `{guarded.get('protected_jod', 0):.3f}` د.أ محمية، `{guard_loss:.3f}` د.أ خسارة) | `results/baseline.json` + `results/guarded.json` |",
            f"| زمن الاكتشاف (أول طلب خبيث ← أول `BLOCK`/`FREEZE`) | `< 5 s` | **{det_str}** | `results/guarded.json` |",
            f"| معدل الإيقاف الخاطئ (الطبيعي `day_14`) | `< 0.5%` | **{fp_str}** (كشف التواطؤ: **{coll_str}**، زمن النموذج `p50/p95`: {model_lat_str}) | `results/ai_eval.json` |",
            f"| زمن الاستجابة `p95` لـ `/authorize` (Locust) | `< 50 ms` | **{p95_str}** (المعدل: {rps_str}) | `results/bench.json` |",
            "",
            "## 3. مقارنة مع حادثة Binance",
            "",
            "- **Binance (استجابة يدوية):** `20:05 → ~22:30 UTC` (~2.5 ساعة حتى الإيقاف اليدوي).",
            f"- **Flow Guard (حارس تسلسل العمليات):** **{det_str}** حتى أول قرار `BLOCK`/`FREEZE` آلياً.",
            "",
            "## 4. ملاحظات الشفافية",
            "",
            "- جميع البيانات والعمليات **محاكاة اصطناعية** (`seed=42`) ولا تمثل بيانات مصرفية حقيقية.",
            "- أي هدف لم يتحقق يتم ذكره بصراحة:",
            f"  - معدل `HOLD` الطبيعي على `day_14` هو **{fp_str}** (أعلى قليلاً من هدف `< 0.5%` عند استخدام النموذج المدمج مع `day_14` غير المرئي؛ الهدف يتحقق عند رفع العتبة على حساب هامش الكشف).",
            f"  - زمن النموذج المدمج `p95` على CPU (Windows) هو **{model_p95 if model_p95 is not None else 'N/A'} ms** (أعلى من ميزانية `< 10 ms` النظرية).",
            "  - بيانات `baseline.json` سجّلت `50/50` قبول غير مصرح به في وضع `legacy` (`total_loss_jod = 5000.0`)، بينما `loss_jod` delta كان `0.0` لأن مستفيدي الهجوم لم يُسجّلوا مسبقاً في جدول `beneficiaries` الحي وقت تشغيل `P2-A`.",
            "",
        ]
    )
    text = "\n".join(lines)
    out = results_dir / "metrics.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return text


def main() -> int:
    text = build_report(Path("results"))
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

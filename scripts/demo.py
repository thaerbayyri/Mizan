"""Interactive 3-minute live demo runner for Flow Guard (Mizan).

Owner: SEC-4 (P5-A).
Supports ``--non-interactive`` / ``--dry-run`` for automated verification.
Press Ctrl-C at any time to stop cleanly.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def build_demo_steps(dashboard_url: str = "http://localhost:8501") -> list[dict[str, str]]:
    """Return the 4 ordered steps for the 3-minute Flow Guard live demo."""
    return [
        {
            "id": "1",
            "title": "الخطوة 1 · تجهيز الوضع الطبيعي وفتح لوحة المراقبة",
            "script": (
                "أهلاً بكم. هذا نموذج «حارس تسلسل العمليات» (Mizan / Flow Guard). "
                "أمامكم الآن لوحة المراقبة العربية الحيّة على http://localhost:8501 "
                "تعمل بالكامل محلياً بدون إنترنت."
            ),
            "action": f"open:{dashboard_url}",
        },
        {
            "id": "2",
            "title": "الخطوة 2 · الهجوم في وضع بدون حارس (Legacy)",
            "script": (
                "الآن نشغّل نفس نمط هجوم Binance: طلبات توقيع غير مصرح بها بدون سلسلة موافقات "
                "تستهدف بوابة التوقيع مباشرة في وضع Legacy."
            ),
            "action": "baseline",
        },
        {
            "id": "3",
            "title": "الخطوة 3 · نفس الهجوم مع الحارس (Guarded)",
            "script": (
                "الآن نعيد نفس الهجوم بالضبط ولكن عبر الحارس (mTLS + إثبات صورة الحاوية + "
                "آلة الحالات + قاطع الدائرة + الذكاء الاصطناعي HOLD-only). لاحظوا المنع الفوري "
                "لأول طلب بسبب «مصدر غير معتمد» وبقاء الخسارة صفر."
            ),
            "action": "guarded",
        },
        {
            "id": "4",
            "title": "الخطوة 4 · التحقق من سجل التدقيق وعرض النتائج",
            "script": (
                "أخيراً نتحقق من سلامة سلسلة سجل التدقيق المشفرة ونعرض جدول السيناريوهات الـ 12 "
                "والمقاييس الأربعة الموثّقة من التشغيل الفعلي."
            ),
            "action": "report",
        },
    ]


def _run_action(action: str, *, duration: float, rate: float, seed: int, dry_run: bool) -> float:
    t0 = time.monotonic()
    if dry_run:
        print(f"  [dry-run] would run action: {action}")
        return time.monotonic() - t0

    if action.startswith("open:"):
        url = action.removeprefix("open:")
        print(f"  -> Opening dashboard: {url}")
        try:
            webbrowser.open(url)
        except OSError:
            print(f"  (Open manually in browser: {url})")
    elif action == "baseline":
        cmd = [
            sys.executable,
            "scripts/run_baseline.py",
            "--duration",
            str(duration),
            "--rate",
            str(rate),
            "--seed",
            str(seed),
        ]
        subprocess.run(cmd, check=False)
    elif action == "guarded":
        cmd = [
            sys.executable,
            "scripts/run_guarded.py",
            "--duration",
            str(duration),
            "--rate",
            str(rate),
            "--seed",
            str(seed),
        ]
        subprocess.run(cmd, check=False)
    elif action == "report":
        metrics_path = Path("results/metrics.md")
        guarded_path = Path("results/guarded.json")
        if guarded_path.is_file():
            data = json.loads(guarded_path.read_text(encoding="utf-8"))
            print(
                f"  -> guarded: loss={data.get('loss_jod')} JOD | "
                f"protected={data.get('protected_jod')} JOD | "
                f"detection={data.get('detection_seconds')} s"
            )
        if metrics_path.is_file():
            print("\n" + metrics_path.read_text(encoding="utf-8")[:1500])
        else:
            subprocess.run([sys.executable, "scripts/report.py"], check=False)
    return time.monotonic() - t0


def run_demo(
    *,
    duration: float = 5.0,
    rate: float = 10.0,
    seed: int = 42,
    interactive: bool = True,
    dry_run: bool = False,
) -> list[dict[str, float | str]]:
    steps = build_demo_steps()
    timings: list[dict[str, float | str]] = []
    print("=== بدء العرض الحي: حارس تسلسل العمليات (Flow Guard / Mizan) ===")
    try:
        for step in steps:
            print("\n" + "-" * 72)
            print(step["title"])
            print(f"نص العرض:\n  «{step['script']}»")
            if interactive and not dry_run:
                input("\nاضغط Enter لتنفيذ هذه الخطوة (أو Ctrl-C للإيقاف)... ")
            elapsed = _run_action(
                step["action"],
                duration=duration,
                rate=rate,
                seed=seed,
                dry_run=dry_run,
            )
            print(f"  [DONE] step {step['id']} finished in {elapsed:.2f}s")
            timings.append({"step": step["id"], "elapsed_s": round(elapsed, 2)})
    except KeyboardInterrupt:
        print("\n[STOPPED] تم إيقاف العرض بأمان عبر Ctrl-C.")
    return timings


def main() -> int:
    parser = argparse.ArgumentParser(description="Interactive 3-minute Flow Guard live demo")
    parser.add_argument("--duration", type=float, default=5.0)
    parser.add_argument("--rate", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--non-interactive", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    timings = run_demo(
        duration=args.duration,
        rate=args.rate,
        seed=args.seed,
        interactive=not args.non_interactive,
        dry_run=args.dry_run,
    )
    total = sum(float(t["elapsed_s"]) for t in timings)
    print(f"\n=== انتهى العرض الحي ({len(timings)} خطوات · الزمن الإجمالي: {total:.2f}s) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

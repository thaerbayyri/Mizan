"""Realistic distribution constants for Flow Guard synthetic traffic. Owner: AI-1.

See docs/TEAM_TASKS.md (AI-1) and P1-F.
"""

from __future__ import annotations

import math

# Daily payment volume range for a normal business day (Sun–Thu).
BUSINESS_DAY_MIN_PAYMENTS = 5_000
BUSINESS_DAY_MAX_PAYMENTS = 10_000  # Keeps 14 days fast and realistic (< 5 min, ~80k-100k tx).
WEEKEND_VOLUME_FACTOR = 0.02  # Fri/Sat ≈ 2% of business-day volume.

# Asia/Amman hourly relative intensity weights (hours 0..23):
# peak 09:00–12:00, dip 13:00–14:00, decline after 16:00, near zero 22:00–07:00.
HOURLY_WEIGHTS: tuple[float, ...] = (
    0.02,  # 00
    0.01,  # 01
    0.01,  # 02
    0.01,  # 03
    0.01,  # 04
    0.02,  # 05
    0.05,  # 06
    0.25,  # 07
    0.85,  # 08
    1.35,  # 09 (peak)
    1.50,  # 10 (peak)
    1.40,  # 11 (peak)
    1.05,  # 12
    0.55,  # 13 (lunch dip)
    0.80,  # 14
    0.75,  # 15
    0.45,  # 16 (decline)
    0.30,  # 17
    0.20,  # 18
    0.12,  # 19
    0.08,  # 20
    0.05,  # 21
    0.02,  # 22 (near zero)
    0.02,  # 23 (near zero)
)

# Channel probabilities (must sum to 1.0).
CHANNELS: tuple[str, ...] = ("cliq", "rtgs", "swift")
CHANNEL_PROBS: tuple[float, ...] = (0.70, 0.20, 0.10)

# Log-normal parameters per channel: mu = ln(median), sigma, hard cap (JOD).
CHANNEL_AMOUNT_PARAMS: dict[str, tuple[float, float, float]] = {
    "cliq": (math.log(80.0), 0.90, 5_000.0),
    "rtgs": (math.log(15_000.0), 0.85, 500_000.0),
    "swift": (math.log(40_000.0), 0.95, 2_000_000.0),
    "payroll": (math.log(120_000.0), 0.60, 1_500_000.0),
}

# Workflow rule thresholds and probabilities.
DUAL_APPROVAL_OUTGOING_JOD = 50_000.0
DUAL_APPROVAL_SALARY_JOD = 200_000.0
USUAL_CHECKER_PROB = 0.97
NEW_BENEFICIARY_PROB = 0.03

# Month-end payroll burst settings (last business day of month, 10:00–11:00 Asia/Amman).
PAYROLL_HOUR_AMMAN = 10
PAYROLL_BATCH_COUNT = 25

# Timing offsets between steps (seconds).
VALIDATED_MIN_S = 1
VALIDATED_MAX_S = 5
APPROVED_MIN_S = 120  # 2 min
APPROVED_MAX_S = 2_400  # 40 min
LIMIT_CHECKED_MIN_S = 1
LIMIT_CHECKED_MAX_S = 10
SIGN_REQUESTED_MIN_S = 5
SIGN_REQUESTED_MAX_S = 120
SIGNED_MAX_MS = 999
SETTLED_MAX_MS = 999

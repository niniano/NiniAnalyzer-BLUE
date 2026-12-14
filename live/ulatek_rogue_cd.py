"""Ula'tek mythic Subtlety Shadow Blades: observational P3/H3 reference checks.

This rule is *not* an encounter-mechanic failure or a proven DPS loss.
Source: saved WoWUtils top-50 visual snapshots (2026-12-14), compared to
local 2026-12-13 kill.  Reference P3 timestamps are aligned to the
ACTUALLY OBSERVED second-heart start, rather than the raid's wall clock.

For H3, the actual 1299526 heart-window start is authoritative.  If there
is no third heart, no third-heart "miss" is emitted.  An early H3 cast is informational, not a mistake: the player may start early
intentionally to use the buff before the boss dies.  Neither optimal timing nor
damage loss can be inferred from cast timestamps alone.
"""
from __future__ import annotations

from math import isfinite

ENCOUNTER_ID = 3492
SPEC_ID = 261
SHADOW_BLADES_ID = 121471
REFERENCE = "wowutils-2026-12-14-mythic-top50-visual"
# Top-50 median: H2 4:55, first P3 6:26, second P3 7:57.
P3_OFFSETS_FROM_H2 = (91.0, 182.0)
P3_MAX_DISTANCE = 25.0
P3_MATCH_DISTANCE = 12.0
HEART3_EARLY_TOLERANCE = 2.5
HEART3_CANDIDATE_BEFORE = 45.0
HEART3_LATE_GRACE = 1.0


def _sec(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (ValueError, TypeError):
        return None
    return value if isfinite(value) else None


def _mmss(value):
    value = max(0.0, float(value))
    return f"{int(value // 60)}:{int(value % 60):02d}"


def _result(key, label, status, text, actual=None, expected=None):
    return {
        "key": key, "label": label, "status": status, "text": text,
        "sec": actual, "referenceSec": expected, "source": REFERENCE,
        "evidence": "observed_cast_plus_reference" if actual is not None else "reference_only",
        "observationOnly": True,
    }


def evaluate_ulatek_p3_h3(*, encounter_id, difficulty, spec_id, duration,
                          shadow_blades_casts, heart_windows, death=None):
    """Three checks (P3 #1/#2, H3), without affecting combat verdicts.

    Eligibility:
      - Ula'tek mythic, observed Subtlety actor, valid combat duration.
      - P3 clocks only when the second heart is actually observed.
      - H3 early/late relative to third-heart start, never fixed 9:43.
      - No cast never proves availability, intent, resource or cooldown.
      - Dead/short fights are not scored.
    """
    if (encounter_id != ENCOUNTER_ID or difficulty != 16 or spec_id != SPEC_ID):
        return []
    dur = _sec(duration)
    if dur is None or dur <= 0:
        return []
    casts = sorted(set(float(x) for x in (
        _sec(x) for x in shadow_blades_casts or []) if x is not None and 0 <= x <= dur + 1))
    death = _sec(death)
    hearts = {}
    for h in heart_windows or []:
        if not isinstance(h, dict):
            continue
        try:
            index = int(h.get("index"))
        except (ValueError, TypeError):
            continue
        start = _sec(h.get("startSec"))
        if start is not None and 0 <= start <= dur:
            hearts[index] = {"start": start, "end": _sec(h.get("endSec"))}
    h2 = hearts.get(2)
    out = []

    for index, offset in enumerate(P3_OFFSETS_FROM_H2, 1):
        key = f"p3_sb_{index}"
        label = f"3페 {index}번째 어칼"
        if h2 is None:
            out.append(_result(key, label, "na", "2심장 기준 시각 미관측 · 3페 비교 제외"))
            continue
        expect = h2["start"] + offset
        if dur < expect + 5 or (death is not None and death < expect - P3_MATCH_DISTANCE):
            out.append(_result(key, label, "na", f"참고 시각 {_mmss(expect)} 전에 종료/사망", expected=expect))
            continue
        # Only compare against this reference once the later phase is reached.
        # Do not label a fight's actual phase by an unverified fixed timestamp.
        possible = [t for t in casts if abs(t-expect) <= P3_MAX_DISTANCE]
        actual = min(possible, key=lambda t: abs(t-expect)) if possible else None
        if actual is None:
            out.append(_result(key, label, "cand",
                f"상위 50명 참고 {_mmss(expect)} 전후에 시전 관측 없음 · 쿨/페이즈/생존 확인 필요",
                expected=expect))
        else:
            delta = actual - expect
            if abs(delta) <= P3_MATCH_DISTANCE:
                status = "ok"
                txt = f"어칼 {_mmss(actual)} · 상위 50명 참고 {_mmss(expect)}와 {delta:+.1f}초 차이 (정보)"
            else:
                status = "cand"
                txt = f"어칼 {_mmss(actual)} · 상위 50명 참고 {_mmss(expect)}와 {delta:+.1f}초 차이 · 페이즈 확인 후보"
            out.append(_result(key, label, status, txt, actual=actual, expected=expect))

    key = "h3_sb"
    label = "3심장 어칼"
    h3 = hearts.get(3)
    if h3 is None:
        out.append(_result(key, label, "na", "3심장 노출 미관측 · 미사용 판정 제외"))
        return out
    start = h3["start"]
    end = max(start, min(dur, h3["end"] if h3["end"] is not None else dur))
    if death is not None and death < start - HEART3_EARLY_TOLERANCE:
        out.append(_result(key, label, "na", f"3심장 전에 사망 ({_mmss(death)})", expected=start))
        return out
    candidates = [t for t in casts if start - HEART3_CANDIDATE_BEFORE <= t <= end + HEART3_LATE_GRACE]
    if not candidates:
        out.append(_result(key, label, "na" if end - start < 3 else "cand",
            f"3심장 {_mmss(start)}~{_mmss(end)}에 어칼 관측 없음 · 쿨 여부/보유 이유 확인 필요",
            expected=start))
        return out
    actual = min(candidates, key=lambda t: abs(t - start))
    diff = actual - start
    if diff < -HEART3_EARLY_TOLERANCE:
        status = "ok"
        txt = (f"어칼 {_mmss(actual)} · 실제 3심장 {_mmss(start)}보다 {-diff:.1f}초 먼저 사용 "
               "· 조기 사용 관측 (보스 사망 전 어칼 지속시간 활용 목적일 수 있음 · 손실/실수 판정 안 함)")
    else:
        status = "ok"
        txt = f"어칼 {_mmss(actual)} · 실제 3심장 {_mmss(start)}와 {diff:+.1f}초 차이 (정보)"
    out.append(_result(key, label, status, txt, actual=actual, expected=start))
    return out

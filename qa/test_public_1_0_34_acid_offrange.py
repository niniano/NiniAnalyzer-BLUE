"""1.0.34 울라텍: 로그 거리 밖 유체 산성 배출 · 큰 알 늦음은 공대 계획 기준 · 킬 참고 시각 — 가짜 이름."""
import gzip
import tempfile
import unittest
from pathlib import Path

from live import ulatek_conclusion_v1 as U

START = "11/30/2026 23:25:34.6109"
RAWLING = "Creature-0-1-3004-1-261874-0000000001"
OTHER = "Creature-0-1-3004-1-273577-0000000002"   # 3페 비명꾼 (정상 산성 배출)


def _line(sec, ev, src, dst, sid=U.ACID, name="산성 배출"):
    m, s = divmod(25 * 60 + 34.6109 + sec, 60)
    h = 23 + int(m // 60)
    ts = f"11/30/2026 {h:02d}:{int(m % 60):02d}:{s:07.4f}"
    return (f'{ts}  {ev},{src},"src",0xa48,0x0,{dst},"{dst[-4:]}",0x512,0x0,{sid},"{name}",0x8,0,0,0\n')


class AcidOffRange(unittest.TestCase):
    def _scan(self, lines):
        d = Path(tempfile.mkdtemp())
        p = d / "raw.log.gz"
        with gzip.open(p, "wt", encoding="utf-8") as f:
            f.writelines(lines)
        return U.scan_raw(p, START)

    def test_hits_without_cast_count_once(self):
        lines = [_line(276.3, "SPELL_DAMAGE", RAWLING, f"Player-1-0000000{i}") for i in range(5)]
        lines += [_line(278.7, "SPELL_DAMAGE", RAWLING, "Player-1-00000009")]          # 같은 묶음 (4초 안)
        lines += [_line(301.8, "SPELL_CAST_START", RAWLING, "0000000000000000"),
                  _line(303.0, "SPELL_CAST_SUCCESS", RAWLING, "0000000000000000"),
                  _line(303.0, "SPELL_DAMAGE", RAWLING, "Player-1-00000001")]          # 시전 찍힌 것 = 그 시전
        lines += [_line(520.0, "SPELL_DAMAGE", OTHER, "Player-1-00000001")]            # 비명꾼은 안 셈
        raw = self._scan(lines)
        ev = U.acid_events(raw)
        self.assertEqual([round(a["sec"]) for a in ev], [276, 303])
        self.assertEqual([a["kind"] for a in ev], ["hit", "done"])

    def test_cry_label_mentions_acid(self):
        src = Path(U.__file__).read_text(encoding="utf-8")
        self.assertIn("그 전에 유체 산성 배출", src)
        self.assertEqual(U.ACID_HIT_GAP, 4.0)


class BigEggPlan(unittest.TestCase):
    def _raw(self, picks):
        return {"bigEggHatch": [174.2], "shell": [],
                "bigEgg": [{"sec": t, "event": "SPELL_AURA_APPLIED", "target": n} for n, t in picks]}

    def test_plan_after_last_alert(self):
        picks = [("가짜하나", 260.5), ("가짜둘", 261.2), ("가짜셋", 261.7), ("가짜넷", 263.8)]
        hearts = [{"startSec": 145.0, "endSec": 165.0}]
        be = U.big_egg_review(self._raw(picks), hearts, [], 300.0, plan={"bigEggPick": 260.0})
        self.assertEqual(be["late"], ["가짜넷"])                  # 계획 4:20 +2초 넘은 사람만
        be0 = U.big_egg_review(self._raw(picks), hearts, [], 300.0)
        self.assertEqual(len(be0["late"]), 4)                     # 계획 없으면 예전처럼 마지막 알림(4:19) 기준

    def test_plan_before_last_alert_unchanged(self):
        picks = [("가짜하나", 252.0), ("가짜둘", 260.4)]
        hearts = [{"startSec": 145.0, "endSec": 165.0}]
        be = U.big_egg_review(self._raw(picks), hearts, [], 300.0, plan={"bigEggPick": 252.0})
        self.assertEqual(be["late"], ["가짜둘"])


class KillReference(unittest.TestCase):
    def test_kill_time(self):
        self.assertEqual(U.KILL_TIME_MYTHIC, "9:23~10:02 처치")
        self.assertEqual(U.VERSION.split()[0], "ULATEK-CONCLUSION-V3.1")


if __name__ == "__main__":
    unittest.main()

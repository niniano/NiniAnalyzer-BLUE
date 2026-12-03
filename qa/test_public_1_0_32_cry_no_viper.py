"""1.0.32 절규 놓침은 살무사 없어도 뿌리 · 알 운반 조언 · 버전 (가짜 이름)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "qa") not in sys.path:
    sys.path.insert(0, str(ROOT / "qa"))

from live import day_summary_v1 as ds
from live import ulatek_conclusion_v1 as U
from test_public_1_0_30_pus_dome import HEARTS, death, make


def cry(sec, kind, add, by=None):
    e = {"sec": sec, "kind": kind, "add": add}
    if by:
        e["by"] = by
    return e


class CryNoViper(unittest.TestCase):
    def test_cry_miss_without_viper_is_root(self):
        hearts = HEARTS + [{"index": 2, "startSec": 294.5, "endSec": 305.9, "startBossHpPct": 65.8, "endBossHpPct": 64.7,
                            "evidenceLevel": "verified", "status": "observed"}]
        crys = [cry(294.5, "start", "A"), cry(295.7, "start", "B"), cry(295.8, "kick", "B", "가짜하나"),
                cry(296.9, "start", "C"), cry(298.2, "done", "A"), cry(299.7, "done", "C")]
        ds_ = [death(f"가짜{i}", 298.2, "고통스러운 절규") for i in range(7)]
        meta, mech, raid, facts, raw = make({"cry": crys}, ds_, col=297.3, duration=305.9, hearts=hearts)
        raid["collapse"]["spells"] = {"고통스러운 절규": 7, "구속된 자의 격노": 4}
        out = U.build(meta, mech, raid, facts, raw)
        self.assertEqual(out["cause"]["code"], "CRY_MISS")
        self.assertEqual(out["cause"]["confidence"], "verified")
        self.assertIn("고통스러운 절규 2번 못 끊음", out["lines"]["첫 실수"])
        self.assertNotIn("그 전에 살무사", out["cause"]["label"])

    def test_egg_advice_and_versions(self):
        self.assertTrue(U.NEXT["egg_viper"].startswith("꼬리 내려찍기 소킹(2:14 무렵)까지 들고 파도 피하기"))
        self.assertNotIn("못 내려놓", U.NEXT["egg_viper"])
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V2."))   # 1.0.33: 다음 판에서도 통과하게
        self.assertTrue(ds.VERSION.endswith("-DAY"))


if __name__ == "__main__":
    unittest.main()

"""1.3.0 키식스 2단계 시작 근거 · 보스 등록 · 기존 판정 (합성 이벤트 · 가짜 이름)."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live import boss_guides_v1 as BG
from live import boss_registry as BR
from live import v43_layout as Layout

BOSS = 3513
META = {"encounterID": BOSS, "difficultyID": 16, "durationSec": 398.0, "result": "Kill"}
FACTS = {
    "encounter": {"encounterID": BOSS, "difficultyID": 16},
    "roster": [],
    "deaths": [],
    "enemyCastSummary": [
        {"spellID": 1302884, "event": "SPELL_CAST_START", "times": [5, 125, 235], "count": 3},
        {"spellID": 1302951, "event": "SPELL_CAST_START", "times": [52, 161], "count": 2},
        {"spellID": 1301479, "event": "SPELL_CAST_START", "times": [375], "count": 1},
    ],
}


class KithixVerdictSafetyTests(unittest.TestCase):
    def test_boss_id_and_public_dispatch(self):
        self.assertEqual(BR.boss_key(3513), "kithix")
        self.assertEqual(BR.boss_name(3513), "키식스")
        self.assertEqual(Layout._BOSS_MODULES.get(3513), "boss_guides_v1")
        # 3777 is only a synthetic prelive test ID; not proven to be this boss.
        self.assertIsNone(BR.boss_key(3777))

    def test_last_light_success_is_raw_phase_anchor(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "raw.log"
            p.write_text(
                '12/13/2026 15:05:54.0000  SPELL_CAST_SUCCESS,Creature-0-1-2-3-267862-0001,"여군주 리아드린",0xa48,0x0,0000000000000000,nil,0x80000000,0x0,1305427,"마지막 빛",0x1\n',
                encoding="utf-8")
            scan = BG.scan_raw_checks(p, "12/13/2026 15:00:00.0000", BG.SPECS[BOSS]["raw_checks"])
        self.assertTrue(scan["available"])
        self.assertEqual(scan["phase2Start"], 354.0)

    def test_last_light_is_preferred_over_eclipse_minus_four(self):
        legacy = BG.stages(BG.SPECS[BOSS], FACTS, 398.0, True)
        exact = BG.stages(BG.SPECS[BOSS], FACTS, 398.0, True, phase2_start=354.0)
        self.assertEqual(next(x for x in legacy if x["name"] == "2단계")["start"], 371.0)
        self.assertEqual(next(x for x in exact if x["name"] == "2단계")["start"], 354.0)
        reviewed = BG.build(META, FACTS, rawc={"phase2Start": 354.0})
        self.assertEqual(next(x for x in reviewed["stages"] if x["name"] == "2단계")["start"], 354.0)
        self.assertEqual(reviewed["cause"]["confidence"], "확정")
        self.assertEqual(reviewed["cause"]["text"], "처치")

    def test_late_wave_does_not_rewind_confirmed_p2(self):
        facts = dict(FACTS)
        facts["enemyCastSummary"] = [
            dict(row, times=[5, 125, 370] if row["spellID"] == 1302884 else row["times"])
            for row in FACTS["enemyCastSummary"]
        ]
        chips = BG.stages(BG.SPECS[BOSS], facts, 398, True, phase2_start=354)
        phase = next(c for c in chips if c["name"] == "2단계")
        self.assertEqual(phase["start"], 354.0)
        # Finished fights intentionally suppress stage chips whose start was not observed.
        self.assertFalse(any(c["name"] == "3웨이브" for c in chips))

    def test_unverified_encounter_id_not_silently_classified(self):
        meta = dict(META, encounterID=3777)
        self.assertFalse(BG.build(meta, FACTS).get("supported", True))

    def test_empty_information_remains_nonjudgment(self):
        meta = dict(META, result="Wipe", durationSec=10)
        r = BG.build(meta, dict(FACTS, deaths=[]))
        self.assertEqual(r["cause"]["confidence"], "추정")
        self.assertNotEqual(r["cause"]["text"], "처치")


if __name__ == "__main__":
    unittest.main()

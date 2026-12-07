"""1.0.31 울라텍 리셋 전 원인 · 알 든 채 똥물 · 버전 (가짜 이름)."""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live import day_summary_v1 as ds
from live import ulatek_conclusion_v1 as U


def death(n, sec, spell, sid=0):
    return {"name": n + "-서버-KR", "sec": sec, "lastHit": {"spellName": spell, "spellID": sid}}



HEARTS = [{"index": 1, "startSec": 145.0, "endSec": 165.0, "startBossHpPct": 78.0, "endBossHpPct": 70.7,
           "evidenceLevel": "verified", "status": "observed"}]


def lk(sec, ev, n):
    return {"sec": sec, "event": "SPELL_AURA_" + ev, "target": n}


def make(raw_extra, deaths, col=170.0, duration=174.0, hearts=HEARTS):
    raw = {"available": True, "hp": [(170.0, 70.0)]}
    raw.update(raw_extra)
    meta = {"durationSec": duration, "result": "Wipe", "difficultyID": 16, "tryNo": 3}
    mech = {"observations": {"heartWindows": hearts}, "encounter": {"result": "Wipe", "difficultyID": 16}}
    raid = {"collapse": {"startSec": col, "spells": {"죽음의 맹독": 4}} if col is not None else None}
    facts = {"deaths": deaths, "roster": [{"name": "가짜탱-서버", "specID": 104}]
             + [{"name": f"가짜{i}-서버", "specID": 71} for i in range(19)]}
    return meta, mech, raid, facts, raw


NAMES = ["가짜하나", "가짜둘", "가짜셋", "가짜넷", "가짜다섯", "가짜여섯"]


def lake_dive(t0):
    ev = []
    for i, n in enumerate(NAMES):
        ev += [lk(t0 + i * 0.5, "APPLIED", n), lk(t0 + i * 0.5 + 6.0, "REMOVED", n)]
    return ev, [death(n, t0 + i * 0.5 + 6.0, "죽음의 맹독", U.VENOM_LAKE) for i, n in enumerate(NAMES)]



class ResetRoots(unittest.TestCase):
    def test_lake_fall_before_reset_is_root(self):
        # 두 명이 따로 먼저 빠져 한 명이 죽고, 15초 뒤 여럿이 한꺼번에 빠짐(리셋) → 첫 실수 = 먼저 빠진 것
        ev = [lk(145.0, "APPLIED", "가짜탱"), lk(154.0, "REMOVED", "가짜탱"), lk(148.0, "APPLIED", "가짜탱둘"), lk(150.0, "REMOVED", "가짜탱둘")]
        dive, ds_ = lake_dive(160.0)
        out = U.build(*make({"lake": ev + dive}, [death("가짜탱", 154.0, "독소 구름")] + ds_, col=None, duration=175.0))
        self.assertEqual(out["cause"]["code"], "LAKE_FALL_RESET")
        self.assertIn("2:25 똥물에 빠짐 가짜탱·가짜탱둘 (빠진 채 사망 1명)", out["lines"]["첫 실수"])
        self.assertIn("(리셋)", out["lines"]["전멸 원인"])

    def test_two_deaths_before_reset_is_root(self):
        # 리셋 전에 2명 넘게 죽었으면 그 사망들이 뿌리 (알방 딜 부족) · 살무사 1마리는 보통 딜로 잡음
        ev, ds_ = lake_dive(155.0)
        early = [death("가짜일곱", 131.0, "유령의 똬리"), death("가짜여덟", 140.5, "곪은 폭발")]
        out = U.build(*make({"lake": ev, "pus": [{"sec": 140.4, "hits": ["가짜탱", "가짜여덟"]}]}, early + ds_))
        self.assertEqual(out["cause"]["code"], "PRE_RESET_DEATHS")
        self.assertIn("리셋 전 사망 2명 (유령의 똬리 1 · 흉물 돔 밖(곪은 폭발) 1)", out["lines"]["전멸 원인"])
        self.assertIn("2:35 똥물 6명 (리셋)", out["lines"]["전멸 원인"])

    def test_trigger_text_lake_fall(self):
        c = {"trigger": "break", "triggerSec": 119.0, "names": ["가짜하나"], "lakeFall": ["가짜하나"]}
        self.assertIn("알 든 가짜하나 똥물에 빠짐 1:59 → 알 깨짐", U._trigger_txt(c))



class Pins(unittest.TestCase):
    def test_versions(self):
        gui = (ROOT / "nini_wcl_gui.py").read_text(encoding="utf-8")
        self.assertRegex(gui, r'PUBLIC_APP_VERSION = "1\.\d+\.\d+"')   # 1.1.0: 가운데 숫자가 올라가도 통과
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V"))
        self.assertTrue(ds.VERSION.endswith("-DAY"))


if __name__ == "__main__":
    unittest.main()

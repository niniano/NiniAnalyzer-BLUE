"""1.0.30 울라텍 흉물 곪은 폭발 돔 밖 → 전멸 · 그 뒤 한꺼번에 똥물 = 리셋 (가짜 이름)."""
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


class PusReview(unittest.TestCase):
    def test_fail_by_hits_or_kills_and_tank_excluded(self):
        raw = {"pus": [{"sec": 38.6, "hits": ["가짜탱"]},
                       {"sec": 140.4, "hits": ["가짜탱", "가짜하나", "가짜둘", "가짜셋"]},
                       {"sec": 200.0, "hits": ["가짜탱", "가짜하나", "가짜둘", "가짜셋", "가짜넷", "가짜다섯"]}]}
        ds_ = [death("가짜하나", 140.5, "곪은 폭발", U.PUS_BLAST), death("가짜둘", 143.0, "곪은 폭발"),
               death("가짜셋", 160.0, "곪은 폭발")]   # 10초 넘어서 죽은 건 폭발 사망 아님
        rows = U.pus_review(raw, ds_, {"가짜탱"})
        self.assertEqual([r["fail"] for r in rows], [False, True, True])
        self.assertEqual(rows[0]["hits"], [])
        self.assertEqual(rows[0]["tanks"], 1)
        self.assertEqual(rows[1]["killed"], ["가짜하나", "가짜둘"])     # 2명 넘게 죽어서 실패
        self.assertEqual(len(rows[2]["hits"]), 5)                       # 탱 빼고 5명 맞아서 실패

    def test_lake_reset_group(self):
        rows = [{"name": "가짜하나", "sec": 100.0, "died": 104.0}, {"name": "가짜둘", "sec": 152.0, "died": 156.0},
                {"name": "가짜셋", "sec": 153.5, "died": 157.0}, {"name": "가짜넷", "sec": 157.0, "died": 161.0},
                {"name": "가짜다섯", "sec": 170.0, "died": 172.0}]
        r = U.lake_reset(rows, 140.4)
        self.assertEqual((r["sec"], r["n"], r["reset"]), (152.0, 3, True))   # 폭발 뒤 6초 안 3명 · 빠진 채 사망 = 리셋
        alive = [dict(x, died=None) for x in rows]
        self.assertFalse(U.lake_reset(alive, 140.4)["reset"])                 # 빠졌다 나와서 계속 싸움 = 리셋 아님
        self.assertFalse(U.lake_reset(rows[:2], 140.4)["reset"])
        self.assertIsNone(U.lake_reset(rows[:1], 140.4))

    def test_lake_reset_sliding_window(self):
        # 앞에 두 명(탱)이 먼저 빠지고 10초 넘게 지나 나머지가 한꺼번에 → 그 무리를 리셋으로
        rows = [{"name": "가짜탱", "sec": 145.9, "died": 154.0}, {"name": "가짜탱둘", "sec": 148.3},
                {"name": "가짜하나", "sec": 160.0, "died": 165.0}, {"name": "가짜둘", "sec": 162.6, "died": 166.0},
                {"name": "가짜셋", "sec": 163.6, "died": 167.0}]
        r = U.lake_reset(rows, 140.0)
        self.assertEqual((r["sec"], r["n"], r["reset"]), (160.0, 3, True))

    def test_lake_line_marks_reset(self):
        rows = [{"name": "가짜하나", "sec": 152.0, "dur": 3.0, "died": 155.0, "lakeKill": True, "reset": True},
                {"name": "가짜둘", "sec": 153.0, "dur": 2.0, "died": None, "lakeKill": False, "reset": True}]
        self.assertIn("그중 리셋(일부러 빠짐) 2명", U.lake_line(rows))

    def test_version_and_next(self):
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V"))
        self.assertIn("10미터 안(돔)", U.NEXT["pus_dome"])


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


class BuildDomeAndReset(unittest.TestCase):
    def test_dome_is_root_and_lake_is_reset(self):
        ev, ds_ = lake_dive(155.0)
        pus = [{"sec": 140.4, "hits": ["가짜탱"] + NAMES}]
        out = U.build(*make({"lake": ev, "pus": pus}, ds_))
        L = out["lines"]
        self.assertIn("2:20 흉물 곪은 폭발 돔 밖 6명", L["첫 실수"])
        self.assertIn("1심장 70.7% 미달", L["전멸 원인"])
        self.assertIn("2:35 똥물 6명 (리셋)", L["전멸 원인"])
        self.assertNotIn("빠진 채", L["전멸 원인"])
        self.assertEqual(out["cause"]["code"], "PUS_DOME")
        self.assertEqual(L["다음 풀"], U.NEXT["pus_dome"])

    def test_reset_without_other_root(self):
        ev, ds_ = lake_dive(155.0)
        early = [death("가짜일곱", 131.0, "부식의 파도")]
        out = U.build(*make({"lake": ev, "pus": [{"sec": 140.4, "hits": ["가짜탱"]}]}, early + ds_))
        self.assertEqual(out["cause"]["code"], "LAKE_RESET")   # 1심장 도중(2:35) 리셋 → 1심장 미달은 결과
        self.assertIn("2:35 똥물 6명 (리셋)", out["lines"]["전멸 원인"])
        self.assertIn("리셋 전 사망 1명 (첫 가짜일곱 2:11 부식의 파도)", out["lines"]["전멸 원인"])
        self.assertNotIn("똥물에 빠짐", out["lines"]["첫 실수"])

    def test_one_person_fall_still_counts(self):
        ev = [lk(160.0, "APPLIED", "가짜하나"), lk(169.0, "REMOVED", "가짜하나"),
              lk(161.0, "APPLIED", "가짜둘"), lk(169.5, "REMOVED", "가짜둘")]
        ds_ = [death("가짜하나", 169.0, "죽음의 맹독", U.VENOM_LAKE), death("가짜둘", 169.5, "죽음의 맹독", U.VENOM_LAKE)]
        out = U.build(*make({"lake": ev}, ds_, hearts=[dict(HEARTS[0], endBossHpPct=63.0)]))
        self.assertEqual(out["cause"]["code"], "VENOM_LAKE")   # 2명이 따로 빠져 죽음 = 리셋 아님


class ReleasePins(unittest.TestCase):
    def test_version_pins(self):
        gui = (ROOT / "nini_wcl_gui.py").read_text(encoding="utf-8")
        self.assertRegex(gui, r'PUBLIC_APP_VERSION = "1\.(0\.(3\d|[4-9]\d)|[1-9]\d*\.\d+)"')   # 1.1.0: 가운데 숫자가 올라가도 통과
        self.assertTrue(ds.VERSION.endswith("-DAY"))



class DayDome(unittest.TestCase):
    def test_summary_and_todo(self):
        base = {"dur": 175.0, "result": "wipe", "kill": False, "heart1Short": True, "fang": [], "bigEgg": {}, "south": {},
                "lake": {"n": 6, "dead": 6, "lakeKill": 2, "short": 0, "shortKill": 0, "reset": 6}}
        fs = [dict(base, tryNo=3, lines={"첫 실수": "1페 2:20 흉물 곪은 폭발 돔 밖 8명 [확정]", "다음 풀": "x"},
                   cause={"group": "흉물 곪은 폭발 (돔 밖)", "code": "PUS_DOME", "confidence": "verified"})]
        it = iter(fs)
        with mock.patch.object(ds, "try_facts", lambda enc, d, use_cache=True: next(it)):
            out = ds.build_day(3492, ["/u/3"])
        s = "\n".join(out["summary"])
        self.assertIn("흉물 곪은 폭발 돔 밖 → 전멸 1트 (#3)", s)
        self.assertIn("그중 리셋(일부러) 6", s)
        self.assertTrue(any("10미터 안(돔)" in t for t in out["todo"]))
        self.assertFalse(any("똥물 빠지면" in t for t in out["todo"]))   # 리셋 똥물은 보완사항 아님


if __name__ == "__main__":
    unittest.main()

"""BLUE 1.5.2: 리셋 중에 알 든 사람도 똥물 → 알은 리셋의 결과 ·
곪은 폭발 돔 밖에서 맞은 사람이 물어뜯기 대상 → 사망 → 석회화한 시체 = 폭발이 뿌리 (가짜 이름 · 합성)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "qa")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from live import ulatek_conclusion_v1 as U  # noqa: E402
from test_public_1_0_30_pus_dome import make  # noqa: E402

H3 = [{"index": 1, "startSec": 145.0, "endSec": 165.0, "startBossHpPct": 79.0, "endBossHpPct": 61.7, "evidenceLevel": "verified", "status": "observed"},
      {"index": 2, "startSec": 294.0, "endSec": 314.0, "startBossHpPct": 61.0, "endBossHpPct": 37.0, "evidenceLevel": "verified", "status": "observed"}]


def death(n, sec, spell, src="울라텍"):
    hit = {"sourceName": src, "spellName": spell, "spellID": 0}
    return {"name": n + "-서버-KR", "sec": sec, "lastHit": hit, "recentDamage": [hit]}


def corpse_fail(sec, target):
    return {"kind": "calcified_corpse", "sec": sec, "label": "뱀의 물어뜯기 미흡수 → 석회화한 시체",
            "status": "failed", "target": target, "targetDeadBeforeApply": False, "failureEligible": True}


class PusBiteCorpse(unittest.TestCase):
    def build(self, pus_hits):
        ds_ = [death("가짜대상", 467.8, "뱀의 물어뜯기")] + [death(f"가짜{i}", 469.9, "석회화한 시체", "nil") for i in range(1, 11)]
        meta, mech, raid, facts, raw = make({"pus": [{"sec": 465.2, "hits": pus_hits}]}, ds_, col=468.8, duration=470.0, hearts=H3)
        raid["collapse"]["spells"] = {"석회화한 시체": 10}
        mech["observations"]["verifiedFailures"] = [corpse_fail(467.8, "가짜대상-서버-KR")]
        return U.build(meta, mech, raid, facts, raw)

    def test_pus_on_bite_target_is_root(self):
        out = self.build(["가짜대상", "가짜하나"])
        self.assertEqual(out["cause"]["code"], "PUS_DOME")
        lab = out["cause"]["label"]
        self.assertTrue(lab.startswith("7:45 흉물 곪은 폭발 돔 밖 가짜대상·가짜하나 → 물어뜯기 대상 가짜대상 사망 → 석회화한 시체 7:47"), lab)
        self.assertIn("10명 사망 (7:49)", lab)
        self.assertEqual(out["cause"]["next"], U.NEXT["pus_bite"])
        self.assertIn("7:45 흉물 곪은 폭발 돔 밖 가짜대상 (물어뜯기 대상) [확정]", out["lines"]["첫 실수"])

    def test_pus_on_others_keeps_corpse(self):
        out = self.build(["가짜하나", "가짜둘"])
        self.assertEqual(out["cause"]["code"], "CALCIFIED_CORPSE")


class ResetEggWired(unittest.TestCase):
    src = Path(U.__file__).read_text(encoding="utf-8")

    def test_wired(self):
        self.assertIn('_c["resetFall"] = _rsf', self.src)
        self.assertIn('inwin = [c for c in _cl if not c.get("resetFall")', self.src)
        self.assertEqual(U.PUS_BITE_SEC, 10.0)


if __name__ == "__main__":
    unittest.main()

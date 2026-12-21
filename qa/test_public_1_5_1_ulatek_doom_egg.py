"""BLUE 1.5.1: 파멸비늘이 2심장 뒤까지 살아서 탱부터 줄줄이 (앞에 딴 사망이 있어도) ·
똥물 빠짐보다 먼저 알 든 채 사망 → 살무사가 사람을 죽였으면 알이 뿌리 (가짜 이름 · 합성)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "qa")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from live import ulatek_conclusion_v1 as U  # noqa: E402
from test_public_1_0_30_pus_dome import make  # noqa: E402

H = [{"index": 1, "startSec": 145.0, "endSec": 165.0, "startBossHpPct": 79.0, "endBossHpPct": 61.7, "evidenceLevel": "verified", "status": "observed"},
     {"index": 2, "startSec": 294.0, "endSec": 314.0, "startBossHpPct": 61.0, "endBossHpPct": 40.5, "evidenceLevel": "verified", "status": "observed"}]


def doom_death(n, sec, spell="필사적인 난타"):
    hit = {"sourceName": "약화된 파멸비늘", "spellName": spell, "spellID": 1305709, "amount": 900000.0, "hostileSource": True}
    return {"name": n + "-서버-KR", "sec": sec, "lastHit": hit, "recentDamage": [hit], "damage8s": 9000000.0}


class DoomLateTank(unittest.TestCase):
    def test_tank_after_heart2_with_earlier_dps_death(self):
        ds_ = [dict(doom_death("가짜1", 274.0, "근접 공격"))]            # 47초 앞 딜러 1명 따로 사망
        ds_ += [doom_death("가짜탱", 321.9, "근접 공격")] + [doom_death(f"가짜{i}", 324.8) for i in range(2, 7)]
        meta, mech, raid, facts, raw = make({"doomSeen": {f"g{i}": 270.0 for i in range(4)}, "doomDied": {}},
                                            ds_, col=323.2, duration=357.0, hearts=H)
        raid["collapse"]["spells"] = {"필사적인 난타": 5}
        out = U.build(meta, mech, raid, facts, raw)
        self.assertEqual(out["cause"]["code"], "TANK_DEATH")
        lab = out["cause"]["label"]
        self.assertTrue(lab.startswith("약화된 파멸비늘 4/4마리 2심장 끝까지 생존 → 탱 가짜탱 약화된 파멸비늘에 사망 5:21"), lab)
        self.assertIn("파멸비늘에 5명 더 사망", lab)
        self.assertTrue(out["cause"]["next"].startswith(U.NEXT["doomscale_alive"]))

    def test_first_death_tank_still_works(self):
        ds_ = [doom_death("가짜탱", 321.9, "근접 공격")] + [doom_death(f"가짜{i}", 324.8) for i in range(2, 6)]
        meta, mech, raid, facts, raw = make({"doomSeen": {}, "doomDied": {}}, ds_, col=321.9, duration=357.0, hearts=H)
        raid["collapse"]["spells"] = {"필사적인 난타": 4}
        out = U.build(meta, mech, raid, facts, raw)
        self.assertEqual(out["cause"]["code"], "TANK_DEATH")
        self.assertTrue(out["cause"]["label"].startswith("탱 가짜탱 약화된 파멸비늘에 사망"))


class EggBeforeLakeFall(unittest.TestCase):
    src = Path(U.__file__).read_text(encoding="utf-8")

    def test_wired(self):
        self.assertIn('_fall_at0 = _fall_at if _code0 == "LAKE_FALL_RESET" else None', self.src)
        self.assertIn('_ct(_chain[0]) < _fall_at0 and (_vkill or _chain[0].get("diedHolding"))', self.src)
        self.assertIn("elif len(D) >= RESET_PRE_DEATHS and _fall_at0 is None:", self.src)


if __name__ == "__main__":
    unittest.main()

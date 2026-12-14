"""1.3.0 키식스 기믹 판정: 같은 기믹으로 3명 이상 죽은 첫 시점을 전멸 원인으로 (실제 신화 15풀 기준 · 가짜 이름 · 합성 이벤트)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from live.boss_mechanics import engine as E  # noqa: E402

ENC_WIPE = {"encounterID": 3513, "difficultyID": 16, "name": "키식스", "result": "Wipe", "durationSec": 170.0}
ENC_KILL = dict(ENC_WIPE, result="Kill", durationSec=300.0)


def cast(sec, sid):
    return {"sec": sec, "event": "cast", "sourceType": "NPC", "spellID": sid}


def wcl_death(sec, name, ability):
    return {"sec": sec, "event": "death", "targetType": "Player", "targetName": name,
            "raw": {"killingAbilityGameID": ability}}


def raw_hit(sec, guid, sid):
    return {"sec": sec, "event": "SPELL_DAMAGE", "targetType": "Player", "destGUID": guid, "spellID": sid}


def raw_died(sec, guid, name):
    return {"sec": sec, "event": "UNIT_DIED", "targetType": "Player", "destGUID": guid, "destName": name}


class KithixMechanics(unittest.TestCase):
    def test_rule_is_registered(self):
        self.assertTrue(E.supports_encounter({"encounterID": 3513}))

    def test_beetle_mass_is_wipe_cause(self):
        rows = [cast(57, 1302951), wcl_death(20.0, "가짜A", 1302319)]
        rows += [wcl_death(130.0 + i, f"가짜{i}", 1302319) for i in range(5)]
        v = E.analyze_events(rows, ENC_WIPE)
        self.assertEqual(v["verdict"]["severity"], "HIGH")
        self.assertEqual(v["verdict"]["primary"], "딱정벌레 소화액")
        self.assertIn("5명 사망", v["verdict"]["why"])
        self.assertIn("하나씩 맹독 거한 위로", v["verdict"]["nextAction"])

    def test_suffocation_and_frenzy_together_at_second_darkness(self):
        rows = [cast(57, 1302951), cast(166, 1302951)]
        rows += [wcl_death(168.0 + i * .2, f"빛밖{i}", 1303257) for i in range(4)]
        rows += [wcl_death(168.5 + i * .2, f"광란{i}", 1303261) for i in range(6)]
        v = E.analyze_events(rows, ENC_WIPE)
        self.assertIn("어둠의 광란", v["verdict"]["primary"])
        self.assertIn("질식", v["verdict"]["primary"])
        self.assertIn("2번째 암흑", v["verdict"]["why"])
        self.assertEqual(v["observations"]["darknessCasts"], [57.0, 166.0])

    def test_single_extinguish_is_personal_not_failure(self):
        rows = [cast(36, 1304424), wcl_death(36.5, "가짜B", 1304424), wcl_death(78.5, "가짜C", 1304424)]
        v = E.analyze_events(rows, ENC_WIPE)
        chk = next(c for c in v["checks"] if c["key"] == "kithix_extinguish")
        self.assertEqual(chk["status"], "observed")
        self.assertTrue(chk.get("informational"))
        self.assertNotEqual(v["verdict"]["severity"], "HIGH")

    def test_raw_unit_died_uses_last_damage(self):
        rows = [cast(36, 1304424)]
        for i in range(3):
            g = f"Player-1-{i}"
            rows += [raw_hit(145.0 + i * .3, g, 1304424), raw_died(145.2 + i * .3, g, f"원본{i}-서버")]
        v = E.analyze_events(rows, ENC_WIPE, source_kind="raw")
        self.assertEqual(v["verdict"]["primary"], "소멸 (빛의 은총 못 먹음)")
        self.assertEqual([d["player"] for d in v["observations"]["deathEvents"]], ["원본0", "원본1", "원본2"])

    def test_old_damage_is_not_the_killer(self):
        g = "Player-1-9"
        rows = [raw_hit(10.0, g, 1304424), raw_died(30.0, g, "오래전")]
        v = E.analyze_events(rows, ENC_WIPE, source_kind="raw")
        self.assertIsNone(v["observations"]["deathEvents"][0]["abilityID"])

    def test_kill_with_phase2_nullify_deaths_stays_kill(self):
        rows = [cast(254, 1301479)] + [wcl_death(281.0 + i, f"관문{i}", 1308877) for i in range(4)]
        v = E.analyze_events(rows, ENC_KILL)
        self.assertEqual(v["verdict"]["severity"], "INFO")
        self.assertTrue(v["verdict"]["primary"].startswith("처치"))
        self.assertIn("무효화", v["verdict"]["primary"])
        self.assertEqual(v["observations"]["phase2Casts"], [254.0])


if __name__ == "__main__":
    unittest.main()

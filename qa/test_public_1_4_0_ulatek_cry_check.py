"""BLUE 1.4.0 — 울라텍 「고통스러운 절규 차단」 칸: 놓친 차단은 징-몇 번째 · 없으면 완료 · 상태 success (합성 이벤트)."""
import unittest

from live.boss_mechanics import engine as E

ENC = {"encounterID": 3492, "difficultyID": 16, "name": "울라텍", "result": "Wipe", "durationSec": 330.0}


def row(sec, ev, guid, flags="0x0", sid=1305650):
    return {"sec": sec, "event": ev, "spellID": sid, "sourceGUID": guid, "sourceType": "NPC",
            "sourceRaidFlags": flags, "sourceName": "약화된 파멸비늘"}


def check(rows, key="anguished_cry"):
    rv = E.analyze_events(rows, ENC, source_kind="raw")
    return next(c for c in rv["checks"] if c["key"] == key)


class UlatekCryCheck(unittest.TestCase):
    def test_all_interrupted_is_complete_success(self):
        rows = [row(276.0, "SPELL_CAST_START", "Creature-1-A", "0x8"), row(292.0, "SPELL_CAST_START", "Creature-1-A", "0x8")]
        c = check(rows)
        self.assertEqual(c["status"], "success")          # 예전 "passed" 는 화면에서 「?」로 보였음
        self.assertEqual(c["displayValue"], "완료")
        self.assertEqual(c["summary"], "절규 2번 모두 차단")

    def test_missed_shows_marker_and_nth(self):
        rows = [row(276.0, "SPELL_CAST_START", "Creature-1-A", "0x8"),          # 세모 1 (차단)
                row(292.0, "SPELL_CAST_START", "Creature-1-A", "0x8"),          # 세모 2 → 완료 = 놓침
                row(294.0, "SPELL_CAST_SUCCESS", "Creature-1-A", "0x8"),
                row(277.0, "SPELL_CAST_START", "Creature-1-B", "0x40"),
                row(293.0, "SPELL_CAST_START", "Creature-1-B", "0x40"),
                row(309.0, "SPELL_CAST_START", "Creature-1-B", "0x40"),         # 엑스 3 → 놓침
                row(311.0, "SPELL_CAST_SUCCESS", "Creature-1-B", "0x40")]
        c = check(rows)
        self.assertEqual(c["status"], "failed")
        self.assertEqual(c["displayValue"], "세모-2 · 엑스-3")
        self.assertEqual(c["summary"], "놓침 2 / 절규 5")

    def test_marker_from_other_rows_then_no_marker(self):
        rows = [{"sec": 270.0, "event": "SPELL_DAMAGE", "spellID": 1, "sourceGUID": "Player-1", "destGUID": "Creature-1-C",
                 "destRaidFlags": "0x80", "targetType": "NPC"},                  # 해골은 맞은 줄에서만 보임
                row(276.0, "SPELL_CAST_START", "Creature-1-C"), row(278.0, "SPELL_CAST_SUCCESS", "Creature-1-C"),
                row(280.0, "SPELL_CAST_START", "Creature-1-D"), row(296.0, "SPELL_CAST_START", "Creature-1-D"),
                row(298.0, "SPELL_CAST_SUCCESS", "Creature-1-D")]
        self.assertEqual(check(rows)["displayValue"], "해골-1 · 징없음-2")

    def test_unchecked_rage_none_is_success(self):
        c = check([row(276.0, "SPELL_CAST_START", "Creature-1-A", "0x8")], key="unchecked_rage")
        self.assertEqual(c["status"], "success")

    def test_no_separate_cry_card_on_screen(self):
        from pathlib import Path
        src = (Path(__file__).resolve().parents[1] / "live/v43_layout.py").read_text(encoding="utf-8")
        self.assertNotIn('_cry_card(app, result.get("_cryCard") or [], names)', src)

    def test_raid_marker_table(self):
        self.assertEqual([E._raid_marker(x) for x in ("0x1", "0x8", "0x80", "0x0", None, "nil")],
                         ["별", "세모", "해골", None, None, None])


if __name__ == "__main__":
    unittest.main()

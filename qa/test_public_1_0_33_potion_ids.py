"""1.0.33 울라텍 물약 줄: 이름에 「물약」이 없는 빛의 잠재력(1236616)도 물약으로 센다 · 가짜 이름."""
import gzip
import tempfile
import unittest
from pathlib import Path

from live import ulatek_conclusion_v1 as U
from live import day_summary_v1 as ds

T0 = "11/30/2026 21:00:00.0000"


def line(ts, ev, sid, name):
    g = "Player-1-0000BBBB"
    return (f'{ts}  {ev},{g},"가짜둘-서버-KR",0x511,0x80000000,{g},"가짜둘-서버-KR",0x511,0x80000000,'
            f'{sid},"{name}",0x1,BUFF')


class PotionIds(unittest.TestCase):
    def test_lights_potential_counted(self):
        self.assertIn(1236616, U.POTION_IDS)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "raw.log.gz"
            with gzip.open(p, "wt", encoding="utf-8") as fh:
                fh.write(f'{T0}  ENCOUNTER_START,3492,"울라텍",16,20,3004\n')
                fh.write(line("11/30/2026 21:00:15.0000", "SPELL_AURA_REMOVED", 1236616, "빛의 잠재력") + "\n")
                fh.write(line("11/30/2026 21:02:00.0000", "SPELL_AURA_APPLIED", 1236994, "무모함의 물약") + "\n")
            raw = U.scan_raw(p, T0)
        self.assertEqual([(x["player"], x["event"]) for x in raw["potions"]],
                         [("가짜둘", "SPELL_AURA_REMOVED"), ("가짜둘", "SPELL_AURA_APPLIED")])
        facts = {"roster": [{"name": "가짜둘-서버-KR", "specID": 261}]}
        pr = U.potion_review(raw, [], facts, 200.0)
        self.assertEqual(pr["pre"], ["가짜둘"])          # 풀 15초 전 선물약

    def test_versions(self):
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V"))
        self.assertTrue(ds.VERSION.endswith("-DAY"))   # 1.0.34: 다음 판에서도 통과하게


if __name__ == "__main__":
    unittest.main()

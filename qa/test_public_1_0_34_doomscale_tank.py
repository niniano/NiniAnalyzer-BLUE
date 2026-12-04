"""1.0.34 울라텍: 약화된 파멸비늘이 탱을 먼저 죽이고 줄줄이 → 탱 사망이 뿌리."""
import unittest
from pathlib import Path

from live import ulatek_conclusion_v1 as U


class DoomscaleTankFirst(unittest.TestCase):
    src = Path(U.__file__).read_text(encoding="utf-8")

    def test_constants(self):
        self.assertEqual((U.DOOMSCALE_NAME, U.DOOM_FOLLOW_SEC, U.DOOM_FOLLOW_MIN), ("약화된 파멸비늘", 25.0, 3))
        self.assertTrue(U.VERSION.startswith("ULATEK-CONCLUSION-V3."))

    def test_rule_wired(self):
        self.assertIn('"next": "doomscale_tank"', self.src)
        self.assertIn('파멸비늘에 {tank_chain[\'doomFollow\']}명 더 사망', self.src)
        self.assertIn('not cause.get("chainDone")', self.src)
        self.assertIn("탱 둘이 하나씩", U.NEXT["doomscale_tank"])


if __name__ == "__main__":
    unittest.main()

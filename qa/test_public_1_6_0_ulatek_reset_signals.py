"""BLUE 1.6.0 (사용자 12/31): 리셋은 그 전에 원인이 있어서 함 → 리셋 전 신호 (풀 시작 최대 생명력 · 반복 사망 ·
유체/꼬리 평타 · 파도 인원 · 공대 피). 12/28 6트: 풀 시작 최대 생명력 35% → 0:48 · 1:02 사망 → 1:15 리셋 (가짜 이름 · 합성)."""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from live import ulatek_conclusion_v1 as U  # noqa: E402

START = "12/28/2026 21:25:14.000"


def ts(sec):
    m, s = divmod(14.0 + sec, 60)
    return f"12/28/2026 21:{25 + int(m):02d}:{s:06.3f}"


def dmg(sec, who, cur, mx, src="Vehicle-0-1-1-1-257758-0", srcname="울라텍", spell="유해한 난타", ev="SPELL_DAMAGE"):
    pg = f"Player-1-{abs(hash(who)) % 10**8:08d}"
    adv = [pg, "0000000000000000", str(cur), str(mx)] + ["0"] * 13
    tail = ["50000", "50000", "-1", "8", "0", "0", "0", "nil", "nil", "nil", "ST"]
    if ev == "SWING_DAMAGE":
        f = [ev, src, f'"{srcname}"', "0xa48", "0x0", pg, f'"{who}-서버-KR"', "0x514", "0x0"] + adv + tail
    else:
        f = [ev, src, f'"{srcname}"', "0xa48", "0x0", pg, f'"{who}-서버-KR"', "0x514", "0x0", "1", f'"{spell}"', "0x8"] + adv + tail
    return f"{ts(sec)}  " + ",".join(f)


def died(sec, who):
    pg = f"Player-1-{abs(hash(who)) % 10**8:08d}"
    return f"{ts(sec)}  UNIT_DIED,0000000000000000,nil,0x80000000,0x80000000,{pg},\"{who}-서버-KR\",0x514,0x80000000,0"


class Probe(unittest.TestCase):
    def make(self, lines):
        d = Path(tempfile.mkdtemp())
        with gzip.open(d / "raw.log.gz", "wt", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return d / "raw.log.gz"

    def test_low_hp_repeat_death_tankless_wave(self):
        L = [dmg(1.0, f"가짜{i}", 900000, 1000000) for i in range(1, 12)]
        L += [dmg(1.5, "가짜약함", 340000, 348000)]
        L += [dmg(48.9, "가짜약함", 0, 348000), died(48.95, "가짜약함")]
        L += [dmg(62.5, "가짜약함", 0, 348000, spell="부식의 파도"), died(62.55, "가짜약함")]
        L += [dmg(41.0 + i * 0.1, n, 800000, 1000000, src="Creature-0-1-1-1-261874-0", srcname="역병비늘 유체", ev="SWING_DAMAGE")
              for i, n in enumerate(["가짜탱1"] * 5 + ["가짜탱2"] * 5 + ["가짜3", "가짜4"])]
        L += [dmg(70.0, f"가짜{i}", 500000, 1000000, spell="부식의 파도") for i in range(1, 6)]
        L += [dmg(90.0, "가짜1", 1, 1000000), died(90.1, "가짜1")]   # 리셋 뒤 → 안 셈
        pr = U.reset_probe(self.make(L), START, 75.0)
        self.assertTrue(pr["available"])
        self.assertEqual(pr["pullMaxHp"]["가짜약함"], 348000)
        self.assertEqual([(t, n) for t, n, _s in pr["deaths"]], [(48.95, "가짜약함"), (62.55, "가짜약함")])
        self.assertEqual([s for _t, _n, s in pr["deaths"]], ["유해한 난타", "부식의 파도"])
        tanks = {n for n, _c in sorted(pr["meleeCount"].items(), key=lambda kv: -kv[1])[:2]}
        self.assertEqual(tanks, {"가짜탱1", "가짜탱2"})
        self.assertEqual(pr["melee"][40] - tanks, {"가짜3", "가짜4"})
        self.assertEqual(len(pr["waves"][70]), 5)


class Wired(unittest.TestCase):
    src = Path(U.__file__).read_text(encoding="utf-8")

    def test_rules(self):
        self.assertEqual((U.PULL_LOW_HP_SHARE, U.TANKLESS_NONTANK_MIN, U.RESET_WAVE_MIN), (0.5, 2, 4))
        self.assertIn('"code": "PULL_LOW_HP"', self.src)
        self.assertIn('"code": "TANKLESS_ADDS"', self.src)
        self.assertIn('extra.append("리셋전 " + " · ".join(reset_signals))', self.src)
        self.assertIn("pull_low_hp", U.NEXT)
        self.assertIn("tankless_adds", U.NEXT)


if __name__ == "__main__":
    unittest.main()

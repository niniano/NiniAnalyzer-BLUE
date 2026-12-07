"""1.1.0 똬리 사이페 영혼 말소 메모 (최고 중첩 · 영혼 말소 사망 · 많이 맞은 사람)."""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1]))
import tempfile
import unittest
from pathlib import Path

from live import coiled_wipe_cause_v1 as m

START = "12/7/2026 22:15:57.0000"
MAL = 'Creature-0-1-2-3-259854-0000000001,"사술 군주 말라크라스",0xa48,0x80000000'


def player(i):
    return f'Player-1-{i:08X},"가짜{i}-서버",0x514,0x80000000'


def aura(ts, ev, i, stack=None):
    tail = f",DEBUFF,{stack}" if stack is not None else ",DEBUFF"
    return f'{ts}  {ev},{MAL},{player(i)},1300665,"영혼 말소",0x20{tail}'


def hit(ts, i, amount, maxhp=1000000):
    adv = f'Player-1-{i:08X},0000000000000000,500000,{maxhp},1,1,1,1,1,0,0,100,100,0,1.0,2.0,2610,1.0,330'
    return f'{ts}  SPELL_DAMAGE,{MAL},{player(i)},1287722,"영혼 말소",0x20,{adv},{amount},160000,-1,32,0,0,0,nil,nil,nil,AOE'


class Erasure(unittest.TestCase):
    def scan(self, lines):
        d = tempfile.mkdtemp()
        p = Path(d) / "raw.log"
        p.write_text("\n".join([f'{START}  ENCOUNTER_START,3429,"똬리의 제단",16,20,3004'] + lines) + "\n", encoding="utf-8")
        return m.scan_raw(p, START)

    def test_stacks_deaths_and_heavy(self):
        lines = []
        for i in (1, 2):
            lines.append(aura("12/7/2026 22:21:10.0000", "SPELL_AURA_APPLIED", i))
            for n, sec in ((2, 11), (5, 12), (8, 13)):
                lines.append(aura(f"12/7/2026 22:21:{sec}.0000", "SPELL_AURA_APPLIED_DOSE", i, n))
        lines.append(hit("12/7/2026 22:21:13.1000", 1, 290000))
        lines.append(hit("12/7/2026 22:21:13.1000", 2, 120000))
        lines.append(aura("12/7/2026 22:21:13.5000", "SPELL_AURA_REMOVED", 1))
        lines.append(aura("12/7/2026 22:21:15.0000", "SPELL_AURA_REMOVED", 2))
        raw = self.scan(lines)
        self.assertEqual(len(raw["erasure"]), 10)
        deaths = [{"name": "가짜1-서버", "sec": 316.5, "lastHit": {"spellID": 1287722, "spellName": "영혼 말소"}},
                  {"name": "가짜2-서버", "sec": 500.0, "lastHit": {"spellID": 1, "spellName": "맹독성 파열"}}]
        s = m.erasure_summary(raw, deaths)
        self.assertEqual(s["maxStack"], 8)
        self.assertEqual(m.mmss(s["maxSec"]), "5:16")
        self.assertEqual([(d["name"], d["stack"]) for d in s["deaths"]], [("가짜1", 8)])
        self.assertEqual(s["heavy"][0], ("가짜1", 29))
        lines_out = m.erasure_lines(raw, deaths)
        self.assertIn("최고 8중 (5:16)", lines_out[0])
        self.assertIn("영혼 말소 사망 1명: 가짜1 5:16(8중)", lines_out[0])
        self.assertIn("7중 넘어가면 생존기", lines_out[1])

    def test_no_soul_phase_no_lines(self):
        raw = self.scan([])
        self.assertEqual(m.erasure_lines(raw, []), [])

    def test_low_stack_one_line(self):
        lines = [aura("12/7/2026 22:21:10.0000", "SPELL_AURA_APPLIED", 1),
                 aura("12/7/2026 22:21:11.0000", "SPELL_AURA_APPLIED_DOSE", 1, 4)]
        out = m.erasure_lines(self.scan(lines), [])
        self.assertEqual(len(out), 1)
        self.assertIn("최고 4중", out[0])


if __name__ == "__main__":
    unittest.main()

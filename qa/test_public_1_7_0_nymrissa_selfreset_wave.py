"""BLUE 1.7.0 (GOLD V5.4.65): 님리사 전용 판정 · 똬리 공대가 직접 끊은 리셋 · 울라텍 파도 출처 (가짜 이름 · 합성)."""
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from live import boss_guides_v1 as B
from live import coiled_wipe_cause_v1 as C
from live import ulatek_conclusion_v1 as U

START = "12/28/2026 21:00:00.000"


def ts(sec):
    m, s = divmod(sec, 60)
    return f"12/28/2026 21:{int(m):02d}:{s:06.3f}"


def write(lines):
    p = Path(tempfile.mkdtemp()) / "raw.log.gz"
    with gzip.open(p, "wt", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return p


def hit(sec, i, cur, mx, amt):
    g = f"Player-1-{i:08d}"
    f = ["SPELL_DAMAGE", "Vehicle-0-1-1-1-257911-0", '"줄잔"', "0xa48", "0x0", g, f'"가짜{i}-서버-KR"', "0x514", "0x0", "1", '"시험"', "0x8",
         g, "0000000000000000", str(cur), str(mx)] + ["0"] * 13 + [str(amt), str(amt), "-1", "8", "0", "0", "0", "nil", "nil", "nil", "ST"]
    return f"{ts(sec)}  " + ",".join(f)


def died(sec, i, feign="0"):
    return f'{ts(sec)}  UNIT_DIED,0000000000000000,nil,0x80000000,0x80000000,Player-1-{i:08d},"가짜{i}-서버-KR",0x514,0x80000000,{feign}'


class SelfReset(unittest.TestCase):
    def rows(self, healthy=10, killed=2):
        L = []
        for i in range(healthy):
            L += [hit(120.0 + i * .1, i, 900000, 1000000, 10000), died(121.0 + i * .1, i)]
        for i in range(50, 50 + killed):
            L += [hit(121.9, i, 0, 1000000, 900000), died(122.0, i)]
        L.append(died(121.0, 90, "1"))
        return C.healthy_deaths(write(sorted(L)), START)

    def facts(self, spec=0):
        return {"roster": [{"name": "가짜딜", "specID": spec}],
                "deaths": [{"sec": 108.0, "name": "가짜딜"}, {"sec": 9.0, "name": "가짜옛날"}]}

    def test_root_before_reset(self):
        rows = self.rows()
        self.assertEqual(len(rows), 12)   # 죽은 척하기 제외
        r = C.self_reset_root(rows, self.facts(), 121.0)
        self.assertEqual((r["n"], r["total"], r["root"]["name"], r["tank"]), (10, 12, "가짜딜", False))
        self.assertTrue(C.self_reset_root(rows, self.facts(73), 121.0)["tank"])

    def test_real_wipe_is_not_reset(self):
        self.assertIsNone(C.self_reset_root(self.rows(8, 10), self.facts(), 121.0))


class Nymrissa(unittest.TestCase):
    def test_scan(self):
        cr = "Creature-0-1-1-1-253180-{}"
        L = [f'{ts(96)}  SPELL_AURA_APPLIED,Creature-0-1-1-1-253026-0,"거품 추적기",0xa48,0x0,x,"y",0xa48,0x0,1258025,"[DNT]3 Murloc in bubble",0x1,BUFF',
             f'{ts(99)}  SPELL_AURA_APPLIED,Creature-0-1-1-1-253026-0,"거품 추적기",0xa48,0x0,x,"y",0xa48,0x0,1258027,"[DNT]5 Murloc in bubble",0x1,BUFF']
        L += [f'{ts(120 + i * .1)}  SPELL_CAST_SUCCESS,{cr.format(i)},"광전사",0xa48,0x0,0,nil,0x0,0x0,1258894,"고동치는 해일",0x10' for i in range(5)]
        b = B.scan_bubble(write(L), START)
        self.assertEqual([n for _t, n in b["murlocs"]], [3, 5])
        self.assertEqual(len(b["berserkers"]), 5)

    def go(self, bubble, result="wipe"):
        facts = {"roster": [{"name": f"가짜{i}", "specID": 0} for i in range(20)],
                 "deaths": [{"sec": 124.0 + i * .05, "name": f"가짜{i}", "lastHit": {"spellID": 1271380, "spellName": "고동치는 해일"},
                             "killingBlow": {"spellID": 1271380, "spell": "고동치는 해일"}} for i in range(15)]}
        meta = {"encounterID": 3379, "difficultyID": 15, "durationSec": 145.0, "result": result, "startTimestamp": START}
        return B.build(meta, facts, [(0.0, 100.0), (144.0, 35.0)], {"bubble": bubble})

    def test_cause_chain(self):
        r = self.go({"murlocs": [(96.0, 3), (99.0, 5)], "berserkers": [120.0, 120.1, 120.2, 121.0, 121.1], "pulses": [123.0]})
        self.assertIn("멀록 5마리가 거품에 닿음 (1:39) → 2:00 광전사 5마리", r["lines"]["전멸 원인"])
        self.assertIn("1:36 멀록 3마리", r["lines"]["첫 실수"])

    def test_no_berserker_no_claim(self):
        self.assertNotIn("광전사 5", self.go({"murlocs": [], "berserkers": [], "pulses": []})["lines"]["전멸 원인"])

    def test_routed(self):
        from live.v528_review import FIVE_LINE_BOSSES
        self.assertIn(3379, FIVE_LINE_BOSSES)
        self.assertIn('3379: "boss_guides_v1"', (Path(B.__file__).parent / "v43_layout.py").read_text(encoding="utf-8"))


class Wave(unittest.TestCase):
    def test_origin(self):
        casts = [(113.0, "앞"), (113.1, "앞"), (116.0, "꼬리"), (132.0, "꼬리"), (132.1, "꼬리")]
        self.assertEqual(U.wave_origin(casts, 137), "2:12 꼬리 파도")
        self.assertEqual(U.wave_origin(casts, 120), "1:53 앞 파도나 1:56 꼬리 파도")
        self.assertEqual(U.wave_origin(casts, 90), "")

    def test_probe_reads_casts(self):
        L = [f'{ts(38)}  SPELL_CAST_SUCCESS,Creature-0-1-1-1-267418-0,"선혈 방울꼬리",0xa48,0x0,0,nil,0x0,0x0,1298570,"부식의 파도",0x8',
             hit(44, 1, 500000, 1000000, 10000)]
        self.assertEqual(U.reset_probe(write(L), START, 60)["waveCasts"], [(38.0, "꼬리")])


if __name__ == "__main__":
    unittest.main()

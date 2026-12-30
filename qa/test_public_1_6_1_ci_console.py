"""BLUE 1.6.1: verify_release.py 가 cp1252 콘솔(GitHub Windows 빌드 서버)에서도 끝까지 돈다.
1.5.2 · 1.6.0 은 출력 글자 하나 때문에 UnicodeEncodeError 로 멈춰 설치 파일이 안 나왔다."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CiConsole(unittest.TestCase):
    def test_verify_release_on_cp1252(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")
        r = subprocess.run([sys.executable, str(ROOT / "verify_release.py")], cwd=str(ROOT), env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = r.stdout.decode("cp1252", errors="replace")
        self.assertEqual(r.returncode, 0, out[-1500:])
        self.assertIn("1.6.1 GATE PASS", out)


if __name__ == "__main__":
    unittest.main()

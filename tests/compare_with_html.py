"""index.html의 실제 JavaScript 계산과 Python 참조 구현이 같은 값을 내는지 대조한다.

필요: Python 3, Node.js (선택 도구). 저장소 루트에서 실행: python3 tests/compare_with_html.py
"""
import json
import os
import random
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from model_reference import week  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
CANDIDATES = ["index.html", "NeuroFocus.html", "neurofocus.html"]


def find_html():
    """저장소 루트에서 프로토타입 HTML 파일을 찾는다 (이름이 달라도 동작)."""
    for name in CANDIDATES:
        path = os.path.join(ROOT, name)
        if os.path.exists(path):
            return path
    print("프로토타입 HTML 파일을 찾지 못했습니다:", CANDIDATES)
    sys.exit(2)

HARNESS = r"""
const vm = require('vm');
const src = %s;
const pick = (re) => { const m = src.match(re); if (!m) throw new Error('not found: ' + re); return m[0]; };
const code = [
  pick(/const Z=\{[\s\S]*?\n\};/),
  pick(/const DEC=[^\n]*\n/),
  pick(/const K=8[^\n]*\n/),
  pick(/function normalize[^\n]*\n/),
  pick(/function sig[^\n]*\n/),
  pick(/function zoneScore[^\n]*\n/),
  pick(/function topFactor[^\n]*\n/),
  pick(/function compute\(v\)\{[^\n]*\n[^\n]*\n/),
  pick(/function weekCalc\(\)\{[\s\S]*?return\{res,avg,base,debts\};\}/),
].join('\n');
const cases = %s;
const out = cases.map(days => {
  const ctx = {days, Math, Object};
  vm.createContext(ctx);
  vm.runInContext(code + '\nvar W = weekCalc();', ctx);
  return {avg: ctx.W.avg, base: ctx.W.base, debts: ctx.W.debts};
});
console.log(JSON.stringify(out));
"""


def extract_script(html):
    return re.findall(r"<script>(.*?)</script>", html, re.S)[-1]


def main():
    random.seed(2026)
    with open(find_html(), encoding="utf-8") as f:
        script = extract_script(f.read())
    cases = []
    for _ in range(300):
        cases.append([{
            "slp": random.choice([x / 2 for x in range(6, 21)]),
            "blk": random.choice(range(0, 181, 15)),
            "hrs": random.choice([x / 2 for x in range(0, 29)]),
            "scr": random.choice([x / 2 for x in range(0, 29)]),
            "cog": random.randint(0, 10),
        } for _ in range(7)])
    js = HARNESS % (json.dumps(script), json.dumps(cases))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tmp:
        tmp.write(js)
    try:
        res = subprocess.run(["node", tmp.name], capture_output=True, text=True)
    except FileNotFoundError:
        print("Node.js가 설치되어 있지 않아 이 대조 테스트를 건너뜁니다.")
        sys.exit(2)
    finally:
        os.unlink(tmp.name)
    if res.returncode != 0:
        print("Node 실행 실패:", res.stderr)
        sys.exit(2)
    got = json.loads(res.stdout)
    mismatches = 0
    for days, g in zip(cases, got):
        avg, base, debts = week(days)
        if avg != g["avg"] or base != g["base"] or any(abs(a - b) > 1e-9 for a, b in zip(debts, g["debts"])):
            mismatches += 1
    print(f"대조 사례 {len(cases)}개 (각 7일), 불일치 {mismatches}개")
    sys.exit(1 if mismatches else 0)


if __name__ == "__main__":
    main()

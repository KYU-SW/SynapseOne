"""NeuroFocus 모델 단위 테스트 (표준 라이브러리만 사용).

실행: python3 -m unittest -v tests.test_model   (저장소 루트에서)
또는: cd tests && python3 -m unittest -v test_model
"""
import itertools
import unittest

try:
    from tests.model_reference import *  # noqa
except ImportError:
    from model_reference import *  # noqa


def day(slp, blk, hrs, scr, cog):
    return {"slp": slp, "blk": blk, "hrs": hrs, "scr": scr, "cog": cog}


class TestExamples(unittest.TestCase):
    """README 4.5의 계산 예시 (단일 일자, 전날 부채 0 가정)."""

    def check(self, d, expected, expected_overall):
        debt = max(0, SLEEP_TARGET - d["slp"])
        scores = zone_scores(d, debt)
        self.assertEqual([scores[z] for z in ("prefrontal", "parietal", "temporal", "occipital")], expected)
        self.assertEqual(overall(scores), expected_overall)

    def test_fresh(self):
        self.check(day(8, 30, 3, 2, 3), [94, 93, 94, 93], 94)

    def test_normal(self):
        self.check(day(7, 45, 7, 5, 5), [69, 69, 66, 53], 64)

    def test_overload(self):
        self.check(day(4, 150, 12, 11, 9), [3, 3, 4, 1], 3)


class TestRequirements(unittest.TestCase):
    """기능명세서의 알고리즘 요구사항 AR-01 ~ AR-06."""

    def test_ar01_deterministic(self):
        d = day(6, 90, 8, 7, 6)
        self.assertEqual(zone_scores(d, 2.0), zone_scores(d, 2.0))

    def test_ar02_range_and_integer(self):
        sleeps = [3, 5.5, 8, 10]
        blks = [0, 60, 180]
        hrs = [0, 7, 14]
        scrs = [0, 7, 14]
        cogs = [0, 5, 10]
        for s, b, h, r, c in itertools.product(sleeps, blks, hrs, scrs, cogs):
            d = day(s, b, h, r, c)
            for score in zone_scores(d, max(0, 8 - s)).values():
                self.assertIsInstance(score, int)
                self.assertTrue(0 <= score <= 100)

    def test_ar03_more_sleep_never_lowers_score(self):
        base = dict(blk=60, hrs=7, scr=6, cog=5)
        prev = None
        for slp in [3, 4, 5, 6, 7, 8, 9, 10]:
            scores = zone_scores(day(slp, **base), max(0, 8 - slp))
            if prev:
                for z in scores:
                    self.assertGreaterEqual(scores[z], prev[z])
            prev = scores

    def test_ar04_more_load_never_raises_score(self):
        base = dict(slp=7, blk=60, hrs=7, scr=6, cog=5)
        for key, values in [("blk", range(0, 181, 15)), ("hrs", [x / 2 for x in range(0, 29)]),
                            ("scr", [x / 2 for x in range(0, 29)]), ("cog", range(0, 11))]:
            prev = None
            for v in values:
                d = dict(base)
                d[key] = v
                scores = zone_scores(d, 1.0)
                if prev:
                    for z in scores:
                        self.assertLessEqual(scores[z], prev[z], (key, v, z))
                prev = scores

    def test_ar05_status_boundaries(self):
        self.assertEqual(status(71), "ok")
        self.assertEqual(status(70), "warn")
        self.assertEqual(status(40), "warn")
        self.assertEqual(status(39), "bad")

    def test_ar06_weights_sum_to_one(self):
        for zone, w in WEIGHTS.items():
            self.assertAlmostEqual(sum(w.values()), 1.0, places=9, msg=zone)


class TestSleepDebt(unittest.TestCase):
    def test_accumulates_and_decays(self):
        self.assertEqual(sleep_debts([8, 7, 6]), [0.0, 1.0, 0.7 * 1.0 + 2])

    def test_oversleep_reduces_debt_but_not_below_zero(self):
        d = sleep_debts([5, 10, 10])
        self.assertAlmostEqual(d[0], 3.0)
        self.assertAlmostEqual(d[1], 0.7 * 3.0 - 2)
        self.assertEqual(d[2], 0.0)

    def test_debt_lowers_overall_index(self):
        days = [day(5, 90, 8, 7, 6)] * 5
        avg, base, debts = week(days)
        for a, b in zip(avg[1:], base[1:]):
            self.assertLess(a, b)
        self.assertEqual(avg[0], overall(zone_scores(days[0], debts[0])))


if __name__ == "__main__":
    unittest.main(verbosity=2)

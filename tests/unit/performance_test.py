import unittest

from tests.performance.metrics import speedup, summarize


class Timings(unittest.TestCase):
    def test_ratio_of_percentiles(self):
        self.assertEqual(speedup([20,10,100],[10,50,5]),dict(median_ms=2,p95_ms=2))
        self.assertEqual(summarize(list(range(1,21))),dict(n=20,median_ms=10.5,p95_ms=19))

    def test_invalid_samples(self):
        for value in (0,-1,True,None,float('nan'),float('inf')):
            with self.assertRaises(ValueError):
                speedup([1],[value])
        for pair in (([],[]),([2],[1,2])):
            with self.assertRaises(ValueError):
                speedup(*pair)

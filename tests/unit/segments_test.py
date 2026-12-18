from backend.segments import segments
from unittest import TestCase,main
class TestSegments(TestCase):
    def test_empty(self):
        self.assertEqual(segments([]),[])
    def test_all_same(self):
        rows=[("a","x",1,0),("a","x",1,1),("a","x",1,0)]
        self.assertEqual(segments(rows),[("a","x",1,3,1)])
    def test_count_conservation(self):
        rows=[("a","x",1,1),("a","y",0,0),("b","x",0,1),("c","z",1,0)]
        out=segments(rows)
        self.assertEqual(sum(g[3] for g in out),len(rows))
        self.assertEqual(sum(g[4] for g in out),sum(r[3] for r in rows))
        self.assertLessEqual(len(out),3)
        self.assertTrue(all(g[3]>0 for g in out))
if __name__=="__main__":
    main()

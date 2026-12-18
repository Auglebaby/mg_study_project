import unittest
from demo.fixtures.validate import validate_samples

class Samples(unittest.TestCase):
    def test_scope_and_contents(self):
        sample=dict(title='课表',detail='示例',scope='学员',source='虚构示例 · 指南')
        self.assertEqual(validate_samples([sample]),[sample])
        for bad in [None,[],[1],[sample,sample],[dict(sample,title=' ')],[dict(sample,source='真实')],[dict(sample,scope='全部')],[dict(sample,detail=5)]]:
            with self.assertRaises(ValueError):
                validate_samples(bad)

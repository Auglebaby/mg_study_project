import unittest
from backend.accounts import valid_password

class Boundaries(unittest.TestCase):
    def test_password_bounds(self):
        cases = [('A1'+'x'*(n-2), n in (8,100)) for n in (7,8,100,101)]
        cases += [('A'*8,False),('1'*8,False),(None,False),(12345678,False),
                  (b'A1234567',False),('A'+'１'*7,False),(' A1234567',False),('A1234567 ',False)]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(valid_password(value),expected)

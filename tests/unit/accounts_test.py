import unittest
from backend.accounts import validate_name

class NameTests(unittest.TestCase):
    def test_valid_boundaries(self):
        for s in ('abc','a'*28,'a_0'):
            self.assertEqual(validate_name(s),s)
        for s in ('','ab','a'*29):
            with self.assertRaises(ValueError):validate_name(s)
    def test_invalid_chars(self):
        for s in ('1abc','_abc','aBc',' abc','abc ','abc\n','abc\t','ａbc','abc中','a-b','a.b','a@b'):
            with self.assertRaises(ValueError):validate_name(s)
    def test_reserved(self):
        for s in ('admin','guest','Admin','student','staff','system','pending'):
            with self.assertRaises(ValueError):validate_name(s)
    def test_invalid_type(self):
        for value in (None,123,b'abc',['abc']):
            with self.assertRaises(ValueError):validate_name(value)

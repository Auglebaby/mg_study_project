import unittest
from backend.profile import clean_name
from backend.identity import session_version
from backend.accounts import valid_email

class ProfileTests(unittest.TestCase):
    def test_display_name(self):
        valid_cases=[("a","a"),("  Alice  ","Alice"),("  张伟  ","张伟"),(" 李Alice ","李Alice"),
                     ("a"*30,"a"*30),("  "+"测"*30+"  ","测"*30)]
        for raw,expected in valid_cases:
            with self.subTest(raw=raw):
                self.assertEqual(clean_name(raw),expected)
        invalid_cases=[None,123,3.14,b"Alice",["Alice"],"","   ","\t","\n"," \n ",
                       "Alice\nBob","Alice\r\n","Al\x00ice","Al\x1fice","Al\x7fice","a"*31,
                       "测"*31," "+"a"*31+" ","试\u202e验","13800000001","user@example.org"]
        for raw in invalid_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    clean_name(raw)

    def test_contact(self):
        self.assertTrue(valid_email('name+tag@example.org'))
        for value in ['a..b@example.com','a***@example.com','x@-invalid.org','@a.com']:
            self.assertFalse(valid_email(value))

    def test_password_version_does_not_replace_authorization_epoch(self):
        self.assertEqual(session_version(dict(epoch=2)),'2')
        self.assertNotEqual(session_version(dict(epoch=2,passwordVersion=1)),
                            session_version(dict(epoch=2,passwordVersion=2)))
        self.assertNotEqual(session_version(dict(epoch=1,passwordVersion=2)),
                            session_version(dict(epoch=2,passwordVersion=2)))

    def test_password_change_requires_a_fresh_second_factor(self):
        from unittest.mock import patch
        from fastapi import HTTPException
        from backend import profile
        data=dict(current='Current990',password='Changed990',confirm='Changed990')
        me=dict(rid='sample',epoch=7)
        with patch.object(profile,'slow'),patch.object(profile.identity,'factor',return_value='test'), \
             patch.object(profile.identity,'password_matches',return_value=True), \
             patch.object(profile.identity,'verify_code',side_effect=HTTPException(401,'invalid')) as otp, \
             patch.object(profile,'change') as change:
            with self.assertRaises(HTTPException) as exc:
                profile.change_password(None,'sample',me,data)
            self.assertEqual(exc.exception.status_code,401)
            otp.assert_called_once()
            change.assert_not_called()

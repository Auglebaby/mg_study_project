import base64
import io
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from PIL import Image

from backend import avatar


def encode(pic, fmt='PNG', **kwargs):
    out = io.BytesIO()
    pic.save(out, fmt, **kwargs)
    return base64.b64encode(out.getvalue()).decode()


class AvatarTest(unittest.TestCase):
    def test_safe_static_thumbnail(self):
        for fmt in ('JPEG', 'PNG', 'WEBP'):
            data = encode(Image.new('RGB', (300, 160), 'green'), fmt, exif=b'Exif\x00\x00MM\x00*\x00\x00\x00\x08\x00\x00\x00\x00\x00\x00')
            jpg = avatar.thumbnail(data)
            with Image.open(io.BytesIO(jpg)) as image:
                self.assertEqual((image.format, image.size), ('JPEG', (256, 256)))
                self.assertNotIn('exif', image.info)
                image.load()

    def test_invalid_input(self):
        frame = Image.new('RGB', (10, 10), 'blue')
        animation = encode(frame, save_all=True, append_images=[Image.new('RGB', frame.size, 'red')])
        for data in (None, 1, '', 'invalid', 'A'*700001, 'A'*699052,
                     base64.b64encode(b'<svg/>').decode(), animation,
                     encode(frame, 'GIF'), encode(Image.new('RGB', (1024, 1025)))):
            with self.assertRaises(HTTPException) as err:
                avatar.thumbnail(data)
            self.assertEqual(err.exception.status_code, 422)

    def test_delete_after_commit_only(self):
        with patch.object(avatar, 'discard') as discard:
            with avatar.pending() as files:
                files.update(new='current', old='previous')
                discard.assert_not_called()
            discard.assert_called_once_with('previous')
            discard.reset_mock()
            with self.assertRaises(RuntimeError):
                with avatar.pending() as files:
                    files.update(new='current', old='previous')
                    raise RuntimeError()
            discard.assert_called_once_with('current')

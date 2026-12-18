"""Only a cropped, re-encoded thumbnail lives in the private file store."""
import base64
import io
import logging
import re
from contextlib import contextmanager

from fastapi import HTTPException
from PIL import Image, ImageOps

from backend import storage
from backend.storage import require, uid


def thumbnail(value):
    require(isinstance(value, str) and 0 < len(value) <= 700000, '请重新选择头像')
    try:
        raw = base64.b64decode(value, validate=True)
        require(len(raw) <= 512 * 1024, '裁剪后的头像不能超过 512 KB')
        with Image.open(io.BytesIO(raw), formats=['JPEG', 'PNG', 'WEBP']) as source:
            require(1 <= source.width * source.height <= 1024 * 1024 and
                    not getattr(source, 'is_animated', False), '请选择静态照片并裁剪后上传')
            photo = ImageOps.exif_transpose(source).convert('RGBA')
            photo = ImageOps.fit(photo, (256, 256), method=Image.Resampling.LANCZOS)
            clean = Image.new('RGB', photo.size, '#fffaf1')
            clean.paste(photo, mask=photo.getchannel('A'))
            out = io.BytesIO()
            clean.save(out, format='JPEG', quality=87)
            return out.getvalue()
    except (Image.DecompressionBombError, OSError, ValueError, SyntaxError, EOFError, OverflowError) as exc:
        raise HTTPException(422, '图片损坏或格式不支持，请选择 JPG、PNG 或 WebP') from exc


def key(token):
    require(isinstance(token, str) and re.fullmatch('[a-f0-9]{24}', token), '头像不可用', 404)
    return 'avatars/' + token + '.jpg'


@contextmanager
def pending():
    # SQL owns the pointer. Only discard the previous file after commit.
    files = {}
    try:
        yield files
    except BaseException:
        discard(files.get('new'))
        raise
    else:
        discard(files.get('old'))


def discard(token):
    if token:
        try:
            storage.blobs.remove_object(storage.bucket, key(token))
        except Exception:
            logging.getLogger(__name__).warning('Avatar cleanup pending')


def replace(account, op, data, files):
    files['old'] = account.get('avatar')
    if op == 'avatar_remove':
        require(set(data) == {'version'}, '移除头像参数无效')
        require(files['old'], '当前未设置头像')
        return ''
    require(set(data) == {'base64', 'version'}, '仅能上传自己的头像')
    image = thumbnail(data['base64'])
    token = files['new'] = uid()
    storage.savefile(key(token), image)
    return token

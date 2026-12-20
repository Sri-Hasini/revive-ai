"""Safe local image upload handling, with no personal photo metadata in the response."""
from pathlib import Path
import secrets
from fastapi import HTTPException
from PIL import Image, UnidentifiedImageError
from io import BytesIO

MAX_BYTES=5*1024*1024
UPLOAD_DIR=Path(__file__).resolve().parents[1]/'data'/'uploads'
EXTS={'image/jpeg':'.jpg','image/png':'.png','image/webp':'.webp'}

def validate_image(data:bytes,content_type:str):
    if content_type not in EXTS: raise HTTPException(400,'Only JPG, PNG and WebP images are allowed.')
    if not data: raise HTTPException(400,'Image is empty.')
    if len(data)>MAX_BYTES: raise HTTPException(413,'Image must not exceed 5MB.')
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            if image.format not in ('JPEG','PNG','WEBP'): raise ValueError('Unsupported image contents')
            if image.width*image.height>24_000_000: raise ValueError('Image dimensions too large')
    except (UnidentifiedImageError,ValueError,Image.DecompressionBombError, OSError):
        raise HTTPException(400,'Invalid or damaged image.')

def save_image(data:bytes,content_type:str)->str:
    validate_image(data,content_type)
    UPLOAD_DIR.mkdir(parents=True,exist_ok=True)
    name=secrets.token_hex(16)+EXTS[content_type]
    (UPLOAD_DIR/name).write_bytes(data)
    return '/uploads/'+name

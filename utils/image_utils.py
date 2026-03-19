import base64
from io import BytesIO
from PIL import Image
from typing import Tuple, Optional
import mimetypes

def validate_image_format(filename: str, allowed_extensions: list) -> bool:
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    return ext in allowed_extensions

def image_to_base64(image_path: str) -> str:
    with open(image_path, 'rb') as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def pil_image_to_base64(image: Image.Image, format: str = 'JPEG') -> str:
    buffered = BytesIO()
    image.save(buffered, format=format)
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def get_image_mime_type(filename: str) -> str:
    mime_type, _ = mimetypes.guess_type(filename)
    return mime_type or 'image/jpeg'

def resize_image(image: Image.Image, max_size: Tuple[int, int] = (1024, 1024)) -> Image.Image:
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    return image

def open_image(image_path: str) -> Optional[Image.Image]:
    try:
        return Image.open(image_path)
    except Exception as e:
        print(f"Error opening image: {e}")
        return None

def prepare_image_for_analysis(image_path: str, allowed_extensions: list) -> dict:
    if not validate_image_format(image_path, allowed_extensions):
        raise ValueError(f"Invalid image format. Allowed: {', '.join(allowed_extensions)}")
    
    image = open_image(image_path)
    if image is None:
        raise ValueError("Failed to open image")
    
    resized_image = resize_image(image)
    base64_image = pil_image_to_base64(resized_image)
    mime_type = get_image_mime_type(image_path)
    
    return {
        'base64': base64_image,
        'mime_type': mime_type,
        'format': resized_image.format
    }

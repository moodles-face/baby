import cv2
import base64
from io import BytesIO
from PIL import Image
from typing import List, Dict, Any
import tempfile
import os

def extract_frames_from_video(video_path: str, num_frames: int = 5) -> List[Dict[str, Any]]:
    try:
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError("无法打开视频文件")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        if total_frames <= 0:
            raise ValueError("视频没有帧")
        
        frames_data = []
        
        frame_indices = []
        if total_frames <= num_frames:
            frame_indices = list(range(total_frames))
        else:
            step = total_frames // num_frames
            frame_indices = [i * step for i in range(num_frames)]
        
        for frame_idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            
            if ret:
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pil_image = Image.fromarray(rgb_frame)
                
                buffered = BytesIO()
                pil_image.save(buffered, format="JPEG")
                base64_image = base64.b64encode(buffered.getvalue()).decode('utf-8')
                
                frames_data.append({
                    'base64': base64_image,
                    'mime_type': 'image/jpeg',
                    'frame_number': frame_idx,
                    'timestamp': frame_idx / fps if fps > 0 else 0
                })
        
        cap.release()
        return frames_data
        
    except Exception as e:
        print(f"Error extracting frames from video: {e}")
        return []

def get_video_info(video_path: str) -> Dict[str, Any]:
    try:
        cap = cv2.VideoCapture(video_path)
        
        if not cap.isOpened():
            raise ValueError("无法打开视频文件")
        
        info = {
            'width': int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
            'height': int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            'fps': cap.get(cv2.CAP_PROP_FPS),
            'total_frames': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
            'duration': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) / cap.get(cv2.CAP_PROP_FPS) if cap.get(cv2.CAP_PROP_FPS) > 0 else 0
        }
        
        cap.release()
        return info
        
    except Exception as e:
        print(f"Error getting video info: {e}")
        return {}

def validate_video_format(filename: str, allowed_extensions: List[str]) -> bool:
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    return ext in allowed_extensions

import threading
from enum import Enum
from typing import Optional, Callable
import time

class DetectionType(Enum):
    NONE = "none"
    IMAGE = "image"
    VIDEO = "video"
    CAMERA = "camera"

class DetectionState:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.current_detection = DetectionType.NONE
                    cls._instance.detection_lock = threading.Lock()
                    cls._instance.camera_monitoring_active = False
                    cls._instance.camera_monitoring_thread = None
                    cls._instance.stop_camera_monitoring_flag = False
                    cls._instance.video_processing_active = False
        return cls._instance
    
    def start_detection(self, detection_type: DetectionType) -> bool:
        with self.detection_lock:
            if self.current_detection != DetectionType.NONE:
                return False
            
            self.current_detection = detection_type
            return True
    
    def stop_detection(self, detection_type: DetectionType) -> bool:
        with self.detection_lock:
            if self.current_detection == detection_type:
                self.current_detection = DetectionType.NONE
                return True
            return False
    
    def get_current_detection(self) -> DetectionType:
        with self.detection_lock:
            return self.current_detection
    
    def is_detection_active(self, detection_type: DetectionType) -> bool:
        with self.detection_lock:
            return self.current_detection == detection_type
    
    def can_start_detection(self, detection_type: DetectionType) -> bool:
        with self.detection_lock:
            return self.current_detection == DetectionType.NONE or self.current_detection == detection_type
    
    def force_stop_all(self) -> None:
        with self.detection_lock:
            self.current_detection = DetectionType.NONE
            self.stop_camera_monitoring_flag = True
    
    def start_camera_monitoring(self, monitor_func: Callable, interval: int = 30) -> bool:
        with self.detection_lock:
            if self.camera_monitoring_active:
                return False
            
            self.camera_monitoring_active = True
            self.stop_camera_monitoring_flag = False
        
        def monitoring_loop():
            while not self.stop_camera_monitoring_flag:
                try:
                    monitor_func()
                    time.sleep(interval)
                except Exception as e:
                    print(f"Camera monitoring error: {e}")
                    time.sleep(interval)
            
            with self.detection_lock:
                self.camera_monitoring_active = False
        
        self.camera_monitoring_thread = threading.Thread(target=monitoring_loop, daemon=True)
        self.camera_monitoring_thread.start()
        return True
    
    def stop_camera_monitoring(self) -> bool:
        with self.detection_lock:
            if not self.camera_monitoring_active:
                return False
            self.stop_camera_monitoring_flag = True
        
        if self.camera_monitoring_thread:
            self.camera_monitoring_thread.join(timeout=5)
        
        # 确保状态被重置
        with self.detection_lock:
            self.camera_monitoring_active = False
            self.camera_monitoring_thread = None
        
        return True
    
    def is_camera_monitoring_active(self) -> bool:
        with self.detection_lock:
            return self.camera_monitoring_active
    
    def set_video_processing_active(self, active: bool):
        with self.detection_lock:
            self.video_processing_active = active
    
    def is_video_processing_active(self) -> bool:
        with self.detection_lock:
            return self.video_processing_active

detection_state = DetectionState()

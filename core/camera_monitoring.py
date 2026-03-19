import base64
import time
from io import BytesIO
from PIL import Image
from typing import Dict, Any, Optional
from core.analyzer import BabyExpressionAnalyzer
from core.detection_state import detection_state, DetectionType
from core.database import DatabaseManager
from core.notification_service import NotificationService
from utils.image_utils import resize_image, pil_image_to_base64

class CameraMonitoringService:
    def __init__(self, analyzer: BabyExpressionAnalyzer, notification_service: NotificationService):
        self.analyzer = analyzer
        self.notification_service = notification_service
        self.db = DatabaseManager()
        self.is_monitoring = False
    
    def start_monitoring(self, interval: int = 30) -> Dict[str, Any]:
        # 如果监控已经在运行，先停止它
        if self.is_monitoring:
            print("检测到监控已在运行，正在重置状态...")
            self.stop_monitoring()
            # 等待一小段时间确保完全停止
            import time
            time.sleep(0.5)
        
        # 如果检测状态显示有其他检测在运行，强制停止
        if not detection_state.can_start_detection(DetectionType.CAMERA):
            print("检测到其他检测在运行，正在强制停止...")
            detection_state.force_stop_all()
            time.sleep(0.5)
        
        if not detection_state.start_detection(DetectionType.CAMERA):
            return {"success": False, "error": "Failed to start detection"}
        
        self.is_monitoring = True
        
        def monitor_func():
            self._monitoring_loop(interval)
        
        success = detection_state.start_camera_monitoring(monitor_func, interval)
        
        if not success:
            detection_state.stop_detection(DetectionType.CAMERA)
            self.is_monitoring = False
            return {"success": False, "error": "Failed to start camera monitoring"}
        
        return {"success": True, "message": "Camera monitoring started"}
    
    def stop_monitoring(self) -> Dict[str, Any]:
        # 即使监控未运行，也尝试清理状态
        print("正在停止摄像头监控...")
        try:
            detection_state.stop_camera_monitoring()
        except Exception as e:
            print(f"Error stopping camera monitoring thread: {e}")
        
        try:
            detection_state.stop_detection(DetectionType.CAMERA)
        except Exception as e:
            print(f"Error stopping detection state: {e}")
        
        self.is_monitoring = False
        print("摄像头监控已停止")
        
        return {"success": True, "message": "Camera monitoring stopped"}
    
    def _monitoring_loop(self, interval: int):
        while self.is_monitoring and detection_state.is_camera_monitoring_active():
            pass
    
    def analyze_camera_frame(self, image_base64: str, mime_type: str = "image/jpeg") -> Dict[str, Any]:
        # 允许在监控未启动时也进行分析（用于手动捕获和测试）
        try:
            analysis_result = self.analyzer.analyze_expression(image_base64, mime_type)
            
            if not analysis_result.get('success'):
                return analysis_result
            
            data = analysis_result.get('data', {})
            
            expression = data.get('expression', '')
            emotion_intensity = data.get('emotion_intensity', 0)
            overall_state = data.get('overall_state', '')
            
            # 只有在监控启动时才保存到时间线
            if self.is_monitoring:
                self.db.add_timeline_record(
                    image_data=image_base64,
                    analysis_result=data,
                    expression=expression,
                    emotion_intensity=emotion_intensity,
                    overall_state=overall_state
                )
            
            # 只有在监控启动且启用通知时才发送通知
            is_negative = self.notification_service.is_negative_emotion(expression, overall_state)
            notification_sent = False
            
            if self.is_monitoring and is_negative:
                settings = self.db.get_monitoring_settings()
                if settings and settings.get('notification_enabled', True):
                    notification_result = self.notification_service.send_negative_emotion_notification(
                        "camera", data
                    )
                    notification_sent = notification_result.get('success', False)
            
            return {
                "success": True,
                "data": data,
                "notification_sent": notification_sent,
                "is_negative": is_negative,
                "monitoring_active": self.is_monitoring
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        settings = self.db.get_monitoring_settings()
        
        return {
            "is_monitoring": self.is_monitoring,
            "camera_enabled": settings.get('camera_monitoring_enabled', False) if settings else False,
            "notification_enabled": settings.get('notification_enabled', True) if settings else True,
            "capture_interval": settings.get('capture_interval', 30) if settings else 30
        }
    
    def update_settings(self, camera_enabled: bool = None, 
                       notification_enabled: bool = None,
                       capture_interval: int = None) -> Dict[str, Any]:
        success = self.db.update_monitoring_settings(
            camera_enabled=camera_enabled,
            notification_enabled=notification_enabled,
            capture_interval=capture_interval
        )
        
        return {
            "success": success,
            "message": "Settings updated successfully" if success else "Failed to update settings"
        }

import json
import requests
import sqlite3
from typing import List, Dict, Any, Optional
from core.database import DatabaseManager

class NotificationService:
    def __init__(self, firebase_api_key: str = None):
        self.firebase_api_key = firebase_api_key
        self.fcm_url = "https://fcm.googleapis.com/v1/projects/{project_id}/messages:send"
        self.legacy_fcm_url = "https://fcm.googleapis.com/fcm/send"
        self.db = DatabaseManager()
        
        self.negative_emotions = {
            '哭闹', '哭泣', '生气', '不安', '痛苦', '烦躁',
            'crying', 'angry', 'upset', 'pain', 'distressed'
        }
    
    def is_negative_emotion(self, expression: str, overall_state: str) -> bool:
        if not expression and not overall_state:
            return False
        
        combined_text = f"{expression} {overall_state}".lower()
        return any(emotion in combined_text for emotion in self.negative_emotions)
    
    def send_notification(self, device_tokens: List[str], title: str, body: str, 
                         data: Dict[str, Any] = None) -> Dict[str, Any]:
        if not device_tokens:
            return {"success": False, "error": "No device tokens provided"}
        
        if not self.firebase_api_key:
            print("Warning: Firebase API key not configured")
            return {"success": False, "error": "Firebase API key not configured"}
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"key={self.firebase_api_key}"
        }
        
        results = []
        for token in device_tokens:
            payload = {
                "to": token,
                "notification": {
                    "title": title,
                    "body": body
                },
                "data": data or {}
            }
            
            try:
                response = requests.post(
                    self.legacy_fcm_url,
                    headers=headers,
                    json=payload,
                    timeout=10
                )
                
                result = {
                    "token": token,
                    "status_code": response.status_code,
                    "success": response.status_code == 200
                }
                
                if response.status_code != 200:
                    result["error"] = response.text
                
                results.append(result)
                
            except Exception as e:
                results.append({
                    "token": token,
                    "success": False,
                    "error": str(e)
                })
        
        success_count = sum(1 for r in results if r["success"])
        
        return {
            "success": success_count > 0,
            "total_tokens": len(device_tokens),
            "successful_tokens": success_count,
            "failed_tokens": len(device_tokens) - success_count,
            "results": results
        }
    
    def send_negative_emotion_notification(self, detection_type: str, 
                                        analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        settings = self.db.get_monitoring_settings()
        if not settings or not settings.get('notification_enabled', True):
            return {"success": False, "error": "Notifications disabled"}
        
        expression = analysis_result.get('expression', '')
        overall_state = analysis_result.get('overall_state', '')
        
        if not self.is_negative_emotion(expression, overall_state):
            return {"success": False, "error": "Not a negative emotion"}
        
        device_tokens = self.db.get_device_tokens()
        if not device_tokens:
            return {"success": False, "error": "No registered devices"}
        
        title = "👶 婴儿需要关注"
        
        if detection_type == "camera":
            body = f"检测到婴儿可能需要关注：{expression}"
        else:
            body = f"检测到婴儿可能需要关注：{expression}"
        
        data = {
            "detection_type": detection_type,
            "expression": expression,
            "overall_state": overall_state,
            "timestamp": str(analysis_result.get('timestamp', ''))
        }
        
        return self.send_notification(device_tokens, title, body, data)
    
    def register_device(self, user_id: str, device_token: str, 
                       device_name: str = None, platform: str = None) -> Dict[str, Any]:
        success = self.db.register_device(user_id, device_token, device_name, platform)
        
        return {
            "success": success,
            "message": "Device registered successfully" if success else "Failed to register device"
        }
    
    def unregister_device(self, device_token: str) -> Dict[str, Any]:
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM user_devices WHERE device_token = ?', (device_token,))
                conn.commit()
                
                return {
                    "success": True,
                    "message": "Device unregistered successfully"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_registered_devices(self, user_id: str = None) -> List[Dict[str, Any]]:
        try:
            with self.db.get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if user_id:
                    cursor.execute('SELECT * FROM user_devices WHERE user_id = ?', (user_id,))
                else:
                    cursor.execute('SELECT * FROM user_devices')
                
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error getting registered devices: {e}")
            return []

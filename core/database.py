import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import threading
import os

class DatabaseManager:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, db_path: str = "baby_monitor.db"):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.db_path = db_path
                    cls._instance.init_database()
        return cls._instance
    
    def init_database(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS user_devices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    device_token TEXT NOT NULL UNIQUE,
                    device_name TEXT,
                    platform TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS detection_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    detection_type TEXT NOT NULL,
                    image_data TEXT,
                    analysis_result TEXT NOT NULL,
                    is_negative_emotion BOOLEAN DEFAULT FALSE,
                    notification_sent BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS timeline_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    image_data TEXT,
                    analysis_result TEXT NOT NULL,
                    expression TEXT,
                    emotion_intensity INTEGER,
                    overall_state TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS monitoring_settings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_monitoring_enabled BOOLEAN DEFAULT FALSE,
                    notification_enabled BOOLEAN DEFAULT TRUE,
                    capture_interval INTEGER DEFAULT 30,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.commit()
    
    def register_device(self, user_id: str, device_token: str, device_name: str = None, platform: str = None) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO user_devices 
                    (user_id, device_token, device_name, platform, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, device_token, device_name, platform, datetime.now()))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error registering device: {e}")
            return False
    
    def get_device_tokens(self, user_id: str = None) -> List[str]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                if user_id:
                    cursor.execute('SELECT device_token FROM user_devices WHERE user_id = ?', (user_id,))
                else:
                    cursor.execute('SELECT device_token FROM user_devices')
                return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting device tokens: {e}")
            return []
    
    def add_detection_record(self, detection_type: str, image_data: str, 
                            analysis_result: Dict[str, Any], is_negative: bool = False) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO detection_records 
                    (detection_type, image_data, analysis_result, is_negative_emotion, created_at)
                    VALUES (?, ?, ?, ?, ?)
                ''', (detection_type, image_data, str(analysis_result), is_negative, datetime.now()))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error adding detection record: {e}")
            return False
    
    def get_detection_history(self, detection_type: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if detection_type:
                    cursor.execute('''
                        SELECT * FROM detection_records 
                        WHERE detection_type = ?
                        ORDER BY created_at DESC 
                        LIMIT ?
                    ''', (detection_type, limit))
                else:
                    cursor.execute('''
                        SELECT * FROM detection_records 
                        ORDER BY created_at DESC 
                        LIMIT ?
                    ''', (limit,))
                
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error getting detection history: {e}")
            return []
    
    def delete_detection_records(self, ids: List[int]) -> int:
        """批量删除检测记录，返回删除的记录数"""
        if not ids:
            return 0
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                # 使用IN语句批量删除
                placeholders = ','.join('?' * len(ids))
                cursor.execute(f'''
                    DELETE FROM detection_records 
                    WHERE id IN ({placeholders})
                ''', ids)
                conn.commit()
                return cursor.rowcount
        except Exception as e:
            print(f"Error deleting detection records: {e}")
            return 0
    
    def get_records_by_ids(self, ids: List[int]) -> List[Dict[str, Any]]:
        """根据ID列表获取记录"""
        if not ids:
            return []
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                placeholders = ','.join('?' * len(ids))
                cursor.execute(f'''
                    SELECT * FROM detection_records 
                    WHERE id IN ({placeholders})
                    ORDER BY created_at DESC
                ''', ids)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error getting records by ids: {e}")
            return []
    
    def add_timeline_record(self, image_data: str, analysis_result: Dict[str, Any],
                           expression: str, emotion_intensity: int, overall_state: str) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO timeline_records 
                    (image_data, analysis_result, expression, emotion_intensity, overall_state, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (image_data, str(analysis_result), expression, emotion_intensity, overall_state, datetime.now()))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error adding timeline record: {e}")
            return False
    
    def get_timeline_records(self, limit: int = 100) -> List[Dict[str, Any]]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM timeline_records 
                    ORDER BY created_at DESC 
                    LIMIT ?
                ''', (limit,))
                
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error getting timeline records: {e}")
            return []
    
    def update_monitoring_settings(self, camera_enabled: bool = None, 
                                  notification_enabled: bool = None,
                                  capture_interval: int = None) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                settings = self.get_monitoring_settings()
                if not settings:
                    cursor.execute('''
                        INSERT INTO monitoring_settings 
                        (camera_monitoring_enabled, notification_enabled, capture_interval, updated_at)
                        VALUES (?, ?, ?, ?)
                    ''', (
                        camera_enabled if camera_enabled is not None else False,
                        notification_enabled if notification_enabled is not None else True,
                        capture_interval if capture_interval is not None else 30,
                        datetime.now()
                    ))
                else:
                    updates = []
                    params = []
                    
                    if camera_enabled is not None:
                        updates.append("camera_monitoring_enabled = ?")
                        params.append(camera_enabled)
                    if notification_enabled is not None:
                        updates.append("notification_enabled = ?")
                        params.append(notification_enabled)
                    if capture_interval is not None:
                        updates.append("capture_interval = ?")
                        params.append(capture_interval)
                    
                    updates.append("updated_at = ?")
                    params.append(datetime.now())
                    
                    cursor.execute(f'''
                        UPDATE monitoring_settings 
                        SET {', '.join(updates)}
                        WHERE id = ?
                    ''', params + [settings['id']])
                
                conn.commit()
                return True
        except Exception as e:
            print(f"Error updating monitoring settings: {e}")
            return False
    
    def get_monitoring_settings(self) -> Optional[Dict[str, Any]]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM monitoring_settings ORDER BY id DESC LIMIT 1')
                row = cursor.fetchone()
                return dict(row) if row else None
        except Exception as e:
            print(f"Error getting monitoring settings: {e}")
            return None
    
    def cleanup_old_records(self, days: int = 30) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cutoff_date = datetime.now() - timedelta(days=days)
                
                cursor.execute('DELETE FROM detection_records WHERE created_at < ?', (cutoff_date,))
                cursor.execute('DELETE FROM timeline_records WHERE created_at < ?', (cutoff_date,))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"Error cleaning up old records: {e}")
            return False
    
    def delete_timeline_records(self, ids: List[int]) -> int:
        """批量删除时间线记录，返回删除的记录数"""
        if not ids:
            return 0
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                placeholders = ','.join('?' * len(ids))
                cursor.execute(f'''
                    DELETE FROM timeline_records 
                    WHERE id IN ({placeholders})
                ''', ids)
                conn.commit()
                return cursor.rowcount
        except Exception as e:
            print(f"Error deleting timeline records: {e}")
            return 0
    
    def get_timeline_records_by_ids(self, ids: List[int]) -> List[Dict[str, Any]]:
        """根据ID列表获取时间线记录"""
        if not ids:
            return []
        
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                placeholders = ','.join('?' * len(ids))
                cursor.execute(f'''
                    SELECT * FROM timeline_records 
                    WHERE id IN ({placeholders})
                    ORDER BY created_at DESC
                ''', ids)
                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error getting timeline records by ids: {e}")
            return []
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)

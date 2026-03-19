from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import json
import ast
from core.database import DatabaseManager

def safe_parse_json(data):
    """安全解析JSON/Python字典字符串"""
    if data is None:
        return None
    if isinstance(data, dict):
        return data
    if not isinstance(data, str):
        return None
    
    try:
        return json.loads(data)
    except (json.JSONDecodeError, ValueError):
        pass
    
    try:
        return ast.literal_eval(data)
    except (ValueError, SyntaxError):
        pass
    
    return None

class HistoryService:
    def __init__(self):
        self.db = DatabaseManager()
    
    def add_detection_record(self, detection_type: str, image_data: str, 
                            analysis_result: Dict[str, Any], is_negative: bool = False) -> Dict[str, Any]:
        print(f"[HistoryService] 添加检测记录: type={detection_type}, is_negative={is_negative}")
        success = self.db.add_detection_record(
            detection_type=detection_type,
            image_data=image_data,
            analysis_result=analysis_result,
            is_negative=is_negative
        )
        print(f"[HistoryService] 添加记录结果: {success}")
        
        return {
            "success": success,
            "message": "Detection record added successfully" if success else "Failed to add detection record"
        }
    
    def get_detection_history(self, detection_type: str = None, limit: int = 50) -> List[Dict[str, Any]]:
        records = self.db.get_detection_history(detection_type=detection_type, limit=limit)
        
        for record in records:
            record['analysis_result'] = safe_parse_json(record.get('analysis_result'))
        
        return records
    
    def get_image_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self.get_detection_history(detection_type="image", limit=limit)
    
    def get_video_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self.get_detection_history(detection_type="video", limit=limit)
    
    def get_negative_emotion_history(self, detection_type: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        records = self.get_detection_history(detection_type=detection_type, limit=limit)
        
        negative_records = [record for record in records if record.get('is_negative_emotion', False)]
        
        return negative_records
    
    def get_history_summary(self, detection_type: str = None, hours: int = 24) -> Dict[str, Any]:
        print(f"[HistoryService] 获取统计，类型: {detection_type}")
        records = self.get_detection_history(detection_type=detection_type, limit=1000)
        print(f"[HistoryService] 获取到 {len(records)} 条记录")
        
        if not records:
            return {
                "total_records": 0,
                "negative_count": 0,
                "positive_count": 0,
                "detection_type": detection_type or "all",
                "time_range": "所有时间"
            }
        
        # 统计所有记录，不限于最近24小时
        negative_count = sum(1 for record in records if record.get('is_negative_emotion', False))
        positive_count = len(records) - negative_count
        
        return {
            "total_records": len(records),
            "negative_count": negative_count,
            "positive_count": positive_count,
            "detection_type": detection_type or "all",
            "time_range": "所有时间"
        }
    
    def get_detection_statistics(self, detection_type: str = None, days: int = 7) -> Dict[str, Any]:
        records = self.get_detection_history(detection_type=detection_type, limit=1000)
        
        if not records:
            return {
                "total_detections": 0,
                "negative_emotions": 0,
                "average_confidence": 0,
                "daily_breakdown": {}
            }
        
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_records = [
            record for record in records 
            if datetime.fromisoformat(record['created_at']) >= cutoff_date
        ]
        
        total_detections = len(recent_records)
        negative_emotions = sum(1 for record in recent_records if record.get('is_negative_emotion', False))
        
        total_confidence = 0
        confidence_count = 0
        daily_breakdown = {}
        
        for record in recent_records:
            try:
                analysis_data = record.get('analysis_result', {})
                if isinstance(analysis_data, dict):
                    confidence = analysis_data.get('confidence', 0)
                    if confidence:
                        total_confidence += confidence
                        confidence_count += 1
                
                date_key = datetime.fromisoformat(record['created_at']).strftime('%Y-%m-%d')
                if date_key not in daily_breakdown:
                    daily_breakdown[date_key] = {
                        'total': 0,
                        'negative': 0
                    }
                
                daily_breakdown[date_key]['total'] += 1
                if record.get('is_negative_emotion', False):
                    daily_breakdown[date_key]['negative'] += 1
                    
            except Exception as e:
                continue
        
        average_confidence = total_confidence / confidence_count if confidence_count > 0 else 0
        
        return {
            "total_detections": total_detections,
            "negative_emotions": negative_emotions,
            "negative_percentage": (negative_emotions / total_detections * 100) if total_detections > 0 else 0,
            "average_confidence": average_confidence,
            "daily_breakdown": daily_breakdown,
            "time_range": f"Last {days} days"
        }
    
    def search_history(self, keyword: str, detection_type: str = None, limit: int = 20) -> List[Dict[str, Any]]:
        records = self.get_detection_history(detection_type=detection_type, limit=limit)
        
        keyword_lower = keyword.lower()
        
        matching_records = []
        for record in records:
            try:
                analysis_data = record.get('analysis_result', {})
                if isinstance(analysis_data, dict):
                    expression = analysis_data.get('expression', '').lower()
                    overall_state = analysis_data.get('overall_state', '').lower()
                    
                    if keyword_lower in expression or keyword_lower in overall_state:
                        matching_records.append(record)
            except:
                continue
        
        return matching_records
    
    def clear_history(self, detection_type: str = None, days: int = 30) -> Dict[str, Any]:
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cutoff_date = datetime.now().replace(day=datetime.now().day - days)
                
                if detection_type:
                    cursor.execute(
                        'DELETE FROM detection_records WHERE detection_type = ? AND created_at < ?',
                        (detection_type, cutoff_date)
                    )
                else:
                    cursor.execute(
                        'DELETE FROM detection_records WHERE created_at < ?',
                        (cutoff_date,)
                    )
                
                conn.commit()
                
                return {
                    "success": True,
                    "message": f"History cleared successfully for {detection_type or 'all types'} (last {days} days)"
                }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def delete_records_by_ids(self, ids: List[int]) -> Dict[str, Any]:
        """根据ID列表删除记录"""
        if not ids:
            return {
                "success": False,
                "error": "No IDs provided"
            }
        
        deleted_count = self.db.delete_detection_records(ids)
        
        return {
            "success": deleted_count > 0,
            "deleted_count": deleted_count,
            "message": f"Successfully deleted {deleted_count} records"
        }
    
    def export_records_by_ids(self, ids: List[int], format: str = 'json') -> Dict[str, Any]:
        """根据ID列表导出记录"""
        if not ids:
            return {
                "success": False,
                "error": "No IDs provided"
            }
        
        records = self.db.get_records_by_ids(ids)
        
        for record in records:
            record['analysis_result'] = safe_parse_json(record.get('analysis_result'))
        
        if format.lower() == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            if records:
                fieldnames = ['id', 'detection_type', 'created_at', 'is_negative_emotion', 
                             'expression', 'emotion_intensity', 'overall_state', 'confidence']
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for record in records:
                    analysis = record.get('analysis_result', {}) or {}
                    row = {
                        'id': record.get('id'),
                        'detection_type': record.get('detection_type'),
                        'created_at': record.get('created_at'),
                        'is_negative_emotion': record.get('is_negative_emotion'),
                        'expression': analysis.get('expression', ''),
                        'emotion_intensity': analysis.get('emotion_intensity', ''),
                        'overall_state': analysis.get('overall_state', ''),
                        'confidence': analysis.get('confidence', '')
                    }
                    writer.writerow(row)
            
            return {
                "success": True,
                "data": output.getvalue(),
                "format": "csv",
                "count": len(records)
            }
        else:
            return {
                "success": True,
                "data": json.dumps(records, ensure_ascii=False, indent=2),
                "format": "json",
                "count": len(records)
            }

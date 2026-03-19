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

class TimelineService:
    def __init__(self):
        self.db = DatabaseManager()
    
    def add_timeline_record(self, image_data: str, analysis_result: Dict[str, Any],
                           expression: str, emotion_intensity: int, overall_state: str) -> Dict[str, Any]:
        success = self.db.add_timeline_record(
            image_data=image_data,
            analysis_result=analysis_result,
            expression=expression,
            emotion_intensity=emotion_intensity,
            overall_state=overall_state
        )
        
        return {
            "success": success,
            "message": "Timeline record added successfully" if success else "Failed to add timeline record"
        }
    
    def get_timeline_records(self, limit: int = 100, hours: int = None) -> List[Dict[str, Any]]:
        records = self.db.get_timeline_records(limit)
        
        if hours:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            records = [
                record for record in records 
                if datetime.fromisoformat(record['created_at']) >= cutoff_time
            ]
        
        for record in records:
            record['analysis_result'] = safe_parse_json(record.get('analysis_result'))
        
        return records
    
    def get_timeline_summary(self, hours: int = 24) -> Dict[str, Any]:
        records = self.get_timeline_records(limit=1000, hours=hours)
        
        if not records:
            return {
                "total_records": 0,
                "emotions": {},
                "negative_count": 0,
                "positive_count": 0,
                "neutral_count": 0,
                "average_intensity": 0
            }
        
        emotions = {}
        negative_count = 0
        positive_count = 0
        neutral_count = 0
        total_intensity = 0
        
        negative_emotions = {'哭闹', '哭泣', '生气', '不安', '痛苦', '烦躁', 
                           'crying', 'angry', 'upset', 'pain', 'distressed'}
        positive_emotions = {'开心', '高兴', '微笑', '快乐', 'happy', 'smiling', 'joyful'}
        
        for record in records:
            expression = record.get('expression', '')
            intensity = record.get('emotion_intensity', 0)
            
            emotions[expression] = emotions.get(expression, 0) + 1
            total_intensity += intensity
            
            if any(neg in expression.lower() for neg in negative_emotions):
                negative_count += 1
            elif any(pos in expression.lower() for pos in positive_emotions):
                positive_count += 1
            else:
                neutral_count += 1
        
        return {
            "total_records": len(records),
            "emotions": emotions,
            "negative_count": negative_count,
            "positive_count": positive_count,
            "neutral_count": neutral_count,
            "average_intensity": total_intensity / len(records) if records else 0
        }
    
    def get_emotion_trends(self, hours: int = 24) -> List[Dict[str, Any]]:
        records = self.get_timeline_records(limit=1000, hours=hours)
        
        if not records:
            return []
        
        trends = []
        
        for record in records:
            try:
                created_at = datetime.fromisoformat(record['created_at'])
                hour_key = created_at.strftime('%Y-%m-%d %H:00')
                
                existing_trend = next((t for t in trends if t['hour'] == hour_key), None)
                
                if existing_trend:
                    existing_trend['count'] += 1
                    existing_trend['total_intensity'] += record.get('emotion_intensity', 0)
                else:
                    trends.append({
                        'hour': hour_key,
                        'count': 1,
                        'total_intensity': record.get('emotion_intensity', 0),
                        'emotions': {}
                    })
                
                expression = record.get('expression', '')
                trend = trends[-1]
                trend['emotions'][expression] = trend['emotions'].get(expression, 0) + 1
                
            except Exception as e:
                print(f"Error processing record for trends: {e}")
                continue
        
        for trend in trends:
            trend['average_intensity'] = trend['total_intensity'] / trend['count'] if trend['count'] > 0 else 0
        
        trends.sort(key=lambda x: x['hour'])
        
        return trends
    
    def get_recent_negative_emotions(self, limit: int = 10) -> List[Dict[str, Any]]:
        records = self.db.get_timeline_records(limit=limit)
        
        negative_emotions = {'哭闹', '哭泣', '生气', '不安', '痛苦', '烦躁', 
                           'crying', 'angry', 'upset', 'pain', 'distressed'}
        
        negative_records = []
        
        for record in records:
            expression = record.get('expression', '').lower()
            if any(neg in expression for neg in negative_emotions):
                negative_records.append(record)
            
            if len(negative_records) >= limit:
                break
        
        return negative_records
    
    def clear_timeline(self, days: int = 30) -> Dict[str, Any]:
        success = self.db.cleanup_old_records(days=days)
        
        return {
            "success": success,
            "message": f"Timeline cleared successfully (last {days} days)" if success else "Failed to clear timeline"
        }
    
    def delete_records_by_ids(self, ids: List[int]) -> Dict[str, Any]:
        """根据ID列表删除时间线记录"""
        if not ids:
            return {
                "success": False,
                "error": "No IDs provided"
            }
        
        deleted_count = self.db.delete_timeline_records(ids)
        
        return {
            "success": deleted_count > 0,
            "deleted_count": deleted_count,
            "message": f"Successfully deleted {deleted_count} records"
        }
    
    def export_records_by_ids(self, ids: List[int], format: str = 'json') -> Dict[str, Any]:
        """根据ID列表导出时间线记录"""
        if not ids:
            return {
                "success": False,
                "error": "No IDs provided"
            }
        
        records = self.db.get_timeline_records_by_ids(ids)
        
        for record in records:
            record['analysis_result'] = safe_parse_json(record.get('analysis_result'))
        
        if format.lower() == 'csv':
            import csv
            import io
            
            output = io.StringIO()
            if records:
                fieldnames = ['id', 'created_at', 'expression', 'emotion_intensity', 'overall_state']
                
                writer = csv.DictWriter(output, fieldnames=fieldnames)
                writer.writeheader()
                
                for record in records:
                    row = {
                        'id': record.get('id'),
                        'created_at': record.get('created_at'),
                        'expression': record.get('expression', ''),
                        'emotion_intensity': record.get('emotion_intensity', ''),
                        'overall_state': record.get('overall_state', '')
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

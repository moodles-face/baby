from flask import Flask, request, jsonify, render_template, Response
import os
import tempfile
from datetime import datetime
from functools import wraps
from config import config
from core.analyzer import BabyExpressionAnalyzer
from core.database import DatabaseManager
from core.notification_service import NotificationService
from core.email_service import EmailService
from core.camera_monitoring import CameraMonitoringService
from core.timeline_service import TimelineService
from core.history_service import HistoryService
from core.detection_state import detection_state, DetectionType
from utils.image_utils import prepare_image_for_analysis

app = Flask(__name__, 
            template_folder='web/templates',
            static_folder='web/static')
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024
print(f"最大上传大小: 500 MB")

db = DatabaseManager()

if config.DASHSCOPE_API_KEY:
    analyzer = BabyExpressionAnalyzer(
        api_key=config.DASHSCOPE_API_KEY,
        base_url=config.DASHSCOPE_BASE_URL,
        model=config.MODEL_NAME,
        provider="dashscope"
    )
    print(f"使用阿里云通义千问模型: {config.MODEL_NAME}")
else:
    analyzer = BabyExpressionAnalyzer(
        api_key=config.OPENAI_API_KEY,
        base_url=config.OPENAI_BASE_URL
    )
    print("使用OpenAI模型")

notification_service = NotificationService(firebase_api_key=os.getenv('FIREBASE_API_KEY'))
email_service = EmailService()
camera_monitoring = CameraMonitoringService(analyzer, notification_service)
timeline_service = TimelineService()
history_service = HistoryService()

def send_negative_emotion_notification(detection_type: str, data: dict):
    """统一的负面情绪通知发送函数"""
    expression = data.get('expression', '')
    overall_state = data.get('overall_state', '')
    
    notification_service.send_negative_emotion_notification(detection_type, data)
    
    notification_emails = os.getenv('NOTIFICATION_EMAILS', '')
    if notification_emails and email_service.is_configured():
        emails = [e.strip() for e in notification_emails.split(',') if e.strip()]
        email_service.send_negative_emotion_alert(
            to_emails=emails,
            detection_type=f"{'视频检测' if detection_type == 'video' else '摄像头监测'}",
            expression=expression,
            overall_state=overall_state,
            emotion_intensity=data.get('emotion_intensity', 0),
            timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/camera-test')
def camera_test():
    return render_template('camera_test.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    if not detection_state.can_start_detection(DetectionType.IMAGE):
        detection_state.force_stop_all()
    
    if not detection_state.start_detection(DetectionType.IMAGE):
        return jsonify({'success': False, 'error': '无法开始检测，请先停止其他检测'})
    
    try:
        if 'image' not in request.files:
            detection_state.stop_detection(DetectionType.IMAGE)
            return jsonify({'success': False, 'error': '没有上传图片'})
        
        file = request.files['image']
        if file.filename == '':
            detection_state.stop_detection(DetectionType.IMAGE)
            return jsonify({'success': False, 'error': '没有选择文件'})
        
        if not file.filename.lower().endswith(tuple('.' + ext for ext in config.ALLOWED_EXTENSIONS)):
            detection_state.stop_detection(DetectionType.IMAGE)
            return jsonify({'success': False, 'error': f'不支持的文件格式，支持的格式：{", ".join(config.ALLOWED_EXTENSIONS)}'})
        
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
                file.save(tmp_file.name)
                tmp_file_path = tmp_file.name
            
            try:
                image_data = prepare_image_for_analysis(tmp_file_path, config.ALLOWED_EXTENSIONS)
                result = analyzer.analyze_expression(image_data['base64'], image_data['mime_type'])
                
                print(f"[图片检测] 分析结果: success={result.get('success')}")
                
                if result.get('success'):
                    data = result.get('data', {})
                    expression = data.get('expression', '')
                    overall_state = data.get('overall_state', '')
                    is_negative = notification_service.is_negative_emotion(expression, overall_state)
                    
                    print(f"[图片检测] 准备保存记录: expression={expression}, is_negative={is_negative}")
                    
                    history_service.add_detection_record(
                        detection_type="image",
                        image_data=image_data['base64'],
                        analysis_result=data,
                        is_negative=is_negative
                    )
                else:
                    print(f"[图片检测] 分析失败: {result.get('error')}")
                
                return jsonify(result)
            finally:
                if os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)
                detection_state.stop_detection(DetectionType.IMAGE)
                
        except Exception as e:
            detection_state.stop_detection(DetectionType.IMAGE)
            return jsonify({'success': False, 'error': str(e)})
    except Exception as e:
        detection_state.stop_detection(DetectionType.IMAGE)
        return jsonify({'success': False, 'error': str(e)})

@app.route('/health')
def health():
    return jsonify({'status': 'healthy'})

@app.route('/api/video/analyze', methods=['POST'])
def analyze_video():
    if not detection_state.can_start_detection(DetectionType.VIDEO):
        detection_state.force_stop_all()
    
    if not detection_state.start_detection(DetectionType.VIDEO):
        return jsonify({'success': False, 'error': '无法开始检测，请先停止其他检测'})
    
    try:
        if 'video' not in request.files:
            detection_state.stop_detection(DetectionType.VIDEO)
            return jsonify({'success': False, 'error': '没有上传视频'})
        
        file = request.files['video']
        if file.filename == '':
            detection_state.stop_detection(DetectionType.VIDEO)
            return jsonify({'success': False, 'error': '没有选择文件'})
        
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
                file.save(tmp_file.name)
                tmp_file_path = tmp_file.name
            
            try:
                from utils.video_utils import extract_frames_from_video
                frames = extract_frames_from_video(tmp_file_path, num_frames=5)
                
                results = []
                for frame_data in frames:
                    result = analyzer.analyze_expression(frame_data['base64'], frame_data['mime_type'])
                    if result.get('success'):
                        data = result.get('data', {})
                        expression = data.get('expression', '')
                        overall_state = data.get('overall_state', '')
                        is_negative = notification_service.is_negative_emotion(expression, overall_state)
                        
                        history_service.add_detection_record(
                            detection_type="video",
                            image_data=frame_data['base64'],
                            analysis_result=data,
                            is_negative=is_negative
                        )
                        
                        if is_negative:
                            send_negative_emotion_notification("video", data)
                        
                        results.append({
                            'success': True,
                            'data': data,
                            'is_negative': is_negative
                        })
                
                detection_state.stop_detection(DetectionType.VIDEO)
                return jsonify({
                    'success': True,
                    'results': results,
                    'total_frames': len(results)
                })
                
            finally:
                if os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)
                detection_state.stop_detection(DetectionType.VIDEO)
                
        except Exception as e:
            detection_state.stop_detection(DetectionType.VIDEO)
            return jsonify({'success': False, 'error': str(e)})
    except Exception as e:
        detection_state.stop_detection(DetectionType.VIDEO)
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/camera/start', methods=['POST'])
def start_camera_monitoring():
    data = request.get_json() or {}
    interval = data.get('interval', 30)
    
    result = camera_monitoring.start_monitoring(interval=interval)
    return jsonify(result)

@app.route('/api/camera/stop', methods=['POST'])
def stop_camera_monitoring():
    result = camera_monitoring.stop_monitoring()
    return jsonify(result)

@app.route('/api/camera/status', methods=['GET'])
def get_camera_status():
    status = camera_monitoring.get_monitoring_status()
    return jsonify(status)

@app.route('/api/camera/analyze', methods=['POST'])
def analyze_camera_frame():
    data = request.get_json()
    if not data or 'image' not in data:
        return jsonify({'success': False, 'error': 'No image data provided'})
    
    image_base64 = data.get('image')
    mime_type = data.get('mime_type', 'image/jpeg')
    
    result = camera_monitoring.analyze_camera_frame(image_base64, mime_type)
    
    if result.get('success') and result.get('is_negative'):
        send_negative_emotion_notification("camera", result.get('data', {}))
    
    return jsonify(result)

@app.route('/api/camera/settings', methods=['POST', 'GET'])
def camera_settings():
    if request.method == 'POST':
        data = request.get_json() or {}
        result = camera_monitoring.update_settings(
            camera_enabled=data.get('camera_enabled'),
            notification_enabled=data.get('notification_enabled'),
            capture_interval=data.get('capture_interval')
        )
        return jsonify(result)
    else:
        status = camera_monitoring.get_monitoring_status()
        return jsonify(status)

@app.route('/api/timeline', methods=['GET'])
def get_timeline():
    limit = request.args.get('limit', 100, type=int)
    hours = request.args.get('hours', type=int)
    
    records = timeline_service.get_timeline_records(limit=limit, hours=hours)
    return jsonify({
        'success': True,
        'records': records,
        'total': len(records)
    })

@app.route('/api/timeline/summary', methods=['GET'])
def get_timeline_summary():
    hours = request.args.get('hours', 24, type=int)
    summary = timeline_service.get_timeline_summary(hours=hours)
    return jsonify(summary)

@app.route('/api/timeline/trends', methods=['GET'])
def get_timeline_trends():
    hours = request.args.get('hours', 24, type=int)
    trends = timeline_service.get_emotion_trends(hours=hours)
    return jsonify({
        'success': True,
        'trends': trends
    })

@app.route('/api/history', methods=['GET'])
def get_history():
    detection_type = request.args.get('type')
    limit = request.args.get('limit', 50, type=int)
    
    if detection_type == 'image':
        records = history_service.get_image_history(limit=limit)
    elif detection_type == 'video':
        records = history_service.get_video_history(limit=limit)
    elif detection_type == 'all' or detection_type is None:
        # 全部记录 - 不传入类型限制
        records = history_service.get_detection_history(detection_type=None, limit=limit)
    else:
        records = history_service.get_detection_history(detection_type=detection_type, limit=limit)
    
    return jsonify({
        'success': True,
        'records': records,
        'total': len(records)
    })

@app.route('/api/history/summary', methods=['GET'])
def get_history_summary():
    detection_type = request.args.get('type')
    hours = request.args.get('hours', 24, type=int)
    
    # 处理 'all' 类型
    if detection_type == 'all':
        detection_type = None
    
    print(f"[统计] 请求类型: {detection_type}")
    
    summary = history_service.get_history_summary(detection_type=detection_type, hours=hours)
    return jsonify(summary)

@app.route('/api/history/statistics', methods=['GET'])
def get_history_statistics():
    detection_type = request.args.get('type')
    days = request.args.get('days', 7, type=int)
    
    stats = history_service.get_detection_statistics(detection_type=detection_type, days=days)
    return jsonify(stats)

@app.route('/api/history/export', methods=['POST'])
def export_history():
    data = request.get_json()
    if not data or 'ids' not in data:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    ids = data.get('ids', [])
    format_type = data.get('format', 'json')
    
    if not ids:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    result = history_service.export_records_by_ids(ids, format_type)
    
    if not result.get('success'):
        return jsonify(result)
    
    mimetype = 'text/csv' if format_type == 'csv' else 'application/json'
    return Response(
        result['data'],
        mimetype=mimetype,
        headers={
            'Content-Disposition': f'attachment; filename=history_export_{datetime.now().strftime("%Y%m%d")}.{format_type}'
        }
    )

@app.route('/api/history/delete', methods=['POST'])
def delete_history():
    data = request.get_json()
    if not data or 'ids' not in data:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    ids = data.get('ids', [])
    
    if not ids:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    result = history_service.delete_records_by_ids(ids)
    return jsonify(result)

# ========== 时间线导出和删除API ==========
@app.route('/api/timeline/export', methods=['POST'])
def export_timeline():
    data = request.get_json()
    if not data or 'ids' not in data:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    ids = data.get('ids', [])
    format_type = data.get('format', 'json')
    
    if not ids:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    result = timeline_service.export_records_by_ids(ids, format_type)
    
    if not result.get('success'):
        return jsonify(result)
    
    mimetype = 'text/csv' if format_type == 'csv' else 'application/json'
    return Response(
        result['data'],
        mimetype=mimetype,
        headers={
            'Content-Disposition': f'attachment; filename=timeline_export_{datetime.now().strftime("%Y%m%d")}.{format_type}'
        }
    )

@app.route('/api/timeline/delete', methods=['POST'])
def delete_timeline():
    data = request.get_json()
    if not data or 'ids' not in data:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    ids = data.get('ids', [])
    
    if not ids:
        return jsonify({'success': False, 'error': 'No IDs provided'})
    
    result = timeline_service.delete_records_by_ids(ids)
    return jsonify(result)

@app.route('/api/device/register', methods=['POST'])
def register_device():
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'error': 'No data provided'})
    
    user_id = data.get('user_id', 'default')
    device_token = data.get('device_token')
    device_name = data.get('device_name')
    platform = data.get('platform')
    device_id = data.get('device_id')
    device_type = data.get('device_type', 'unknown')
    
    # Web端设备注册（不需要FCM token）
    if device_type == 'web' or not device_token:
        # 保存Web设备到数据库
        try:
            db.register_device(
                user_id=user_id,
                device_token=device_id or 'web_' + str(datetime.now().timestamp()),
                device_name=device_name or 'Web Browser',
                platform=platform or 'web'
            )
            return jsonify({
                'success': True,
                'message': 'Web device registered successfully',
                'device_id': device_id
            })
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)})
    
    # 移动端FCM注册
    if not device_token:
        return jsonify({'success': False, 'error': 'Device token is required'})
    
    result = notification_service.register_device(user_id, device_token, device_name, platform)
    return jsonify(result)

# ========== 邮件通知API ==========
@app.route('/api/email/test', methods=['POST'])
def test_email():
    """测试邮件配置"""
    data = request.get_json() or {}
    test_email = data.get('email')
    
    if not test_email:
        # 使用配置文件中的邮箱
        test_email = os.getenv('NOTIFICATION_EMAILS', '').split(',')[0].strip()
    
    if not test_email:
        return jsonify({
            'success': False,
            'error': '请提供测试邮箱地址或配置NOTIFICATION_EMAILS'
        })
    
    if not email_service.is_configured():
        return jsonify({
            'success': False,
            'error': '邮件服务未配置，请在.env中设置SMTP_USERNAME和SMTP_PASSWORD'
        })
    
    result = email_service.send_test_email(test_email)
    return jsonify(result)

@app.route('/api/email/status', methods=['GET'])
def get_email_status():
    """获取邮件服务状态"""
    return jsonify({
        'configured': email_service.is_configured(),
        'notification_emails': os.getenv('NOTIFICATION_EMAILS', ''),
        'smtp_server': os.getenv('SMTP_SERVER', 'smtp.qq.com'),
        'smtp_port': os.getenv('SMTP_PORT', '465')
    })

@app.route('/api/detection/status', methods=['GET'])
def get_detection_status():
    current = detection_state.get_current_detection()
    camera_active = detection_state.is_camera_monitoring_active()
    
    return jsonify({
        'current_detection': current.value,
        'camera_monitoring_active': camera_active
    })

@app.route('/api/detection/stop', methods=['POST'])
def stop_current_detection():
    current = detection_state.get_current_detection()
    
    if current == DetectionType.CAMERA:
        result = camera_monitoring.stop_monitoring()
    else:
        detection_state.force_stop_all()
        result = {'success': True, 'message': 'Detection stopped'}
    
    return jsonify(result)

@app.errorhandler(413)
def request_entity_too_large(error):
    print(f"413错误触发: {error}")
    return jsonify({
        'success': False, 
        'error': f'文件太大，最大允许 500 MB。请上传更小的文件或压缩视频。'
    }), 200  # 返回200让前端能正常解析JSON

if __name__ == '__main__':
    try:
        config.validate()
        print(f"启动服务器: http://{config.APP_HOST}:{config.APP_PORT}")
        app.run(host=config.APP_HOST, port=config.APP_PORT, debug=config.DEBUG)
    except ValueError as e:
        print(f"配置错误: {e}")
        print("请确保在.env文件中设置了正确的API密钥")

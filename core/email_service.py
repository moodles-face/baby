import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from typing import List, Dict, Any, Optional
from datetime import datetime
import os

class EmailService:
    def __init__(self, smtp_server: str = None, smtp_port: int = None,
                 smtp_username: str = None, smtp_password: str = None,
                 sender_name: str = "婴儿监测系统"):
        self.smtp_server = smtp_server or os.getenv('SMTP_SERVER', 'smtp.qq.com')
        self.smtp_port = smtp_port or int(os.getenv('SMTP_PORT', '465'))
        self.smtp_username = smtp_username or os.getenv('SMTP_USERNAME', '')
        self.smtp_password = smtp_password or os.getenv('SMTP_PASSWORD', '')
        self.sender_name = sender_name
        self.enabled = bool(self.smtp_username and self.smtp_password)
        
        if self.enabled:
            print(f"邮件服务已启用: {self.smtp_username}")
        else:
            print("邮件服务未配置，请在.env中设置SMTP_USERNAME和SMTP_PASSWORD")
    
    def send_email(self, to_emails: List[str], subject: str, 
                   body: str, html_body: str = None) -> Dict[str, Any]:
        """发送邮件"""
        if not self.enabled:
            return {
                "success": False,
                "error": "邮件服务未配置"
            }
        
        if not to_emails:
            return {
                "success": False,
                "error": "没有收件人地址"
            }
        
        try:
            # 创建邮件对象
            message = MIMEMultipart('alternative')
            message['From'] = formataddr((self.sender_name, self.smtp_username))
            message['To'] = ', '.join(to_emails)
            message['Subject'] = subject
            message['Date'] = datetime.now().strftime('%a, %d %b %Y %H:%M:%S %z')
            
            # 添加纯文本内容
            message.attach(MIMEText(body, 'plain', 'utf-8'))
            
            # 添加HTML内容（如果提供）
            if html_body:
                message.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            # 连接SMTP服务器并发送
            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port) as server:
                server.login(self.smtp_username, self.smtp_password)
                server.sendmail(self.smtp_username, to_emails, message.as_string())
            
            return {
                "success": True,
                "message": f"邮件已发送至 {len(to_emails)} 个收件人",
                "recipients": to_emails
            }
            
        except smtplib.SMTPAuthenticationError:
            return {
                "success": False,
                "error": "SMTP认证失败，请检查用户名和密码"
            }
        except smtplib.SMTPException as e:
            return {
                "success": False,
                "error": f"SMTP错误: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"发送邮件失败: {str(e)}"
            }
    
    def send_negative_emotion_alert(self, to_emails: List[str], 
                                     detection_type: str, expression: str,
                                     overall_state: str, emotion_intensity: int,
                                     timestamp: str = None) -> Dict[str, Any]:
        """发送负面情绪警报邮件"""
        if not to_emails:
            return {
                "success": False,
                "error": "没有配置收件人邮箱"
            }
        
        # 邮件主题
        subject = f"👶 婴儿情绪异常警报 - {expression}"
        
        # 纯文本内容
        body = f"""
婴儿监测系统检测到负面情绪！

检测类型: {detection_type}
表情: {expression}
整体状态: {overall_state}
情绪强度: {emotion_intensity}/10
检测时间: {timestamp or datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

请及时查看宝宝情况。

---
此邮件由婴儿监测系统自动发送，请勿回复。
"""
        
        # HTML内容
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                   color: white; padding: 20px; border-radius: 10px 10px 0 0; text-align: center; }}
        .content {{ background: #f9f9f9; padding: 20px; border-radius: 0 0 10px 10px; }}
        .info-box {{ background: white; padding: 15px; border-radius: 8px; margin: 10px 0; 
                     border-left: 4px solid #f5576c; }}
        .label {{ font-weight: bold; color: #666; }}
        .value {{ color: #333; font-size: 1.1em; }}
        .alert {{ color: #f5576c; font-weight: bold; }}
        .footer {{ text-align: center; color: #999; font-size: 0.9em; margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>👶 婴儿情绪异常警报</h1>
        </div>
        <div class="content">
            <p class="alert">检测到宝宝可能需要关注，请及时查看！</p>
            
            <div class="info-box">
                <p><span class="label">检测类型：</span><span class="value">{detection_type}</span></p>
                <p><span class="label">表情：</span><span class="value">{expression}</span></p>
                <p><span class="label">整体状态：</span><span class="value">{overall_state}</span></p>
                <p><span class="label">情绪强度：</span><span class="value">{emotion_intensity}/10</span></p>
                <p><span class="label">检测时间：</span><span class="value">{timestamp or datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span></p>
            </div>
        </div>
        <div class="footer">
            <p>此邮件由婴儿监测系统自动发送，请勿回复</p>
        </div>
    </div>
</body>
</html>
"""
        
        return self.send_email(to_emails, subject, body, html_body)
    
    def send_test_email(self, to_email: str) -> Dict[str, Any]:
        """发送测试邮件"""
        subject = "婴儿监测系统 - 测试邮件"
        body = "这是一封测试邮件，如果您收到此邮件，说明邮件服务配置成功！"
        html_body = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                   color: white; padding: 20px; border-radius: 10px; text-align: center; }}
        .content {{ background: #f9f9f9; padding: 20px; border-radius: 10px; margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>👶 婴儿监测系统</h1>
        </div>
        <div class="content">
            <p>这是一封测试邮件，如果您收到此邮件，说明邮件服务配置成功！</p>
            <p>发送时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
"""
        return self.send_email([to_email], subject, body, html_body)
    
    def is_configured(self) -> bool:
        """检查邮件服务是否已配置"""
        return self.enabled

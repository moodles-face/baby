import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY')
    DASHSCOPE_BASE_URL = os.getenv('DASHSCOPE_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
    MODEL_NAME = os.getenv('MODEL_NAME', 'qwen-plus')
    
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_BASE_URL = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com/v1')
    
    APP_HOST = os.getenv('APP_HOST', '0.0.0.0')
    APP_PORT = int(os.getenv('APP_PORT', 8000))
    DEBUG = os.getenv('DEBUG', 'True').lower() == 'true'
    
    MAX_UPLOAD_SIZE = int(os.getenv('MAX_UPLOAD_SIZE', 10485760))
    ALLOWED_EXTENSIONS = os.getenv('ALLOWED_EXTENSIONS', 'jpg,jpeg,png,gif,bmp,webp').split(',')
    
    @staticmethod
    def validate():
        if Config.DASHSCOPE_API_KEY:
            return True
        if Config.OPENAI_API_KEY:
            return True
        raise ValueError("API密钥未找到，请在.env文件中设置DASHSCOPE_API_KEY或OPENAI_API_KEY")

config = Config()

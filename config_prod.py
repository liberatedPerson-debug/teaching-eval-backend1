import os

class ProductionConfig:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'prod-secret-key-change-this'
    DATA_FILE = 'data.json'
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    
    # CORS配置 - 生产环境应该更严格
    CORS_ORIGINS = ['https://yourdomain.com']  # 替换为实际域名
    CORS_HEADERS = ['Content-Type', 'Authorization']
    CORS_METHODS = ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']
    
    # 会话配置
    SESSION_TYPE = 'filesystem'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    
    # 生产环境设置
    DEBUG = False
    TESTING = False
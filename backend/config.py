import os
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or SECRET_KEY
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi'}
    MODEL_PATH = 'models/my_custom_plate_model.pth'
    CONFIDENCE_THRESHOLD = 0.7

if not Config.SECRET_KEY or not Config.SQLALCHEMY_DATABASE_URI:
    raise RuntimeError('请在 backend/.env 中配置 SECRET_KEY 和 DATABASE_URL')

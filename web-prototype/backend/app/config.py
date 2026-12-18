import os
from dotenv import load_dotenv

load_dotenv()

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-key-please-change')
    UPLOAD_FOLDER = os.path.join(BACKEND_DIR, 'uploads')
    OUTPUT_FOLDER = os.path.join(BACKEND_DIR, 'outputs')
    ALLOWED_EXTENSIONS = {'mp3'}
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:3000')

    @staticmethod
    def init_app(app):
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

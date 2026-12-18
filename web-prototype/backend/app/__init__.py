from flask import Flask, send_from_directory
from flask_cors import CORS
from .config import Config
from .services.file_service import FileService
from .services.video_service import VideoGenerationService


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    config_class.init_app(app)

    # Allow the React dev server to call the API
    CORS(app, resources={r"/api/*": {"origins": app.config['CORS_ORIGINS']}})

    # Initialize services directly on the app instance
    app.file_service = FileService(app.config['UPLOAD_FOLDER'])
    app.video_service = VideoGenerationService(app.config['OUTPUT_FOLDER'])

    # Register blueprints
    from .routes.upload import upload_bp
    from .routes.generation import generation_bp
    app.register_blueprint(upload_bp)
    app.register_blueprint(generation_bp)

    @app.route('/outputs/<path:filename>')
    def serve_output(filename):
        return send_from_directory(app.config['OUTPUT_FOLDER'], filename)

    return app

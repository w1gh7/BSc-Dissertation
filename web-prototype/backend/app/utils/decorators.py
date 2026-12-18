from functools import wraps
from flask import request, jsonify, current_app  # Add current_app import

def validate_file_upload(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'file' not in request.files:
            return jsonify({'error': 'No file part in request'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No selected file'}), 400
        
        # Get allowed extensions from app config
        allowed_extensions = current_app.config.get('ALLOWED_EXTENSIONS', {'mp3'})
        if not allowed_file(file.filename, allowed_extensions):
            return jsonify({'error': 'File type not allowed'}), 400
        
        return f(*args, **kwargs)
    return decorated_function

def allowed_file(filename, allowed_extensions):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions
from flask import Blueprint, jsonify, request, current_app  # Add current_app import
from app.services.file_service import FileService
from app.utils.decorators import validate_file_upload

upload_bp = Blueprint('upload', __name__)

@upload_bp.route('/api/upload-mp3', methods=['POST'])
@validate_file_upload
def upload_mp3():
    file = request.files['file']
    
    # Correct way to access the file service
    file_service = current_app.file_service  # Changed to use current_app
    
    try:
        filename, filepath = file_service.save_uploaded_file(file)
        duration = file_service.get_audio_duration(filepath)
        
        if not duration:
            return jsonify({'error': 'Could not process audio file'}), 400
        
        return jsonify({
            'status': 'success',
            'filename': filename,
            'duration': duration
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
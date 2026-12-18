import os
from datetime import datetime

from flask import Blueprint, jsonify, request, current_app
from werkzeug.utils import secure_filename

from app.utils.validators import validate_lyrics_data

generation_bp = Blueprint('generation', __name__)


@generation_bp.route('/api/generate-video', methods=['POST'])
def generate_video():
    data = request.get_json(silent=True) or {}

    # Validate input
    if not validate_lyrics_data(data.get('lyrics')):
        return jsonify({'error': 'Invalid lyrics data'}), 400

    if not data.get('mp3_filename'):
        return jsonify({'error': 'MP3 filename required'}), 400

    video_service = current_app.video_service
    file_service = current_app.file_service

    audio_path = os.path.join(file_service.upload_folder, secure_filename(data['mp3_filename']))
    if not os.path.exists(audio_path):
        return jsonify({'error': 'Uploaded MP3 not found, please upload it again'}), 404

    try:
        # Generate video segments (placeholder for Pika)
        segments = video_service.generate_video_segments(
            data['lyrics'],
            data.get('settings', {})
        )

        output_filename = f"output_{datetime.now().strftime('%Y%m%d%H%M%S')}.mp4"
        video_service.stitch_video(segments, audio_path, output_filename)

        return jsonify({
            'status': 'success',
            'video_url': f"/outputs/{output_filename}",
            'segments': segments
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

import os
import uuid
from werkzeug.utils import secure_filename
from moviepy.editor import AudioFileClip

class FileService:
    def __init__(self, upload_folder):
        self.upload_folder = upload_folder
        os.makedirs(upload_folder, exist_ok=True)

    def save_uploaded_file(self, file):
        """Save the uploaded file and return its path"""
        filename = secure_filename(f"{uuid.uuid4()}.mp3")
        filepath = os.path.join(self.upload_folder, filename)
        file.save(filepath)
        return filename, filepath

    def get_audio_duration(self, filepath):
        try:
            with AudioFileClip(filepath) as audio:
                return audio.duration
        except Exception as e:
            print(f"Error getting audio duration: {e}")
            return None
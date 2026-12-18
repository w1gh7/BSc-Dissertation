import os
import colorsys

from moviepy.editor import AudioFileClip, ColorClip, concatenate_videoclips


class VideoGenerationService:
    """
    Prototype video service.

    The web prototype never got an AI video backend: each lyric segment is
    rendered as a solid-colour placeholder clip, then stitched together with
    the song audio. The desktop app (main.py in the repo root) is the version
    that calls the Pika API.
    """

    SIZE = (640, 360)
    FPS = 24

    def __init__(self, output_folder):
        self.output_folder = output_folder

    def generate_video_segments(self, lyrics_data, settings):
        """Placeholder for actual Pika video generation"""
        segments = []
        for i, lyric in enumerate(lyrics_data):
            segments.append({
                'text': lyric['text'],
                'start': lyric['start'],
                'end': lyric['end'],
                'color': self._segment_color(i, len(lyrics_data)),
            })
        return segments

    def stitch_video(self, segments, audio_path, output_filename):
        """Concatenate one placeholder clip per segment and add the song audio."""
        output_path = os.path.join(self.output_folder, output_filename)
        clips = [
            ColorClip(self.SIZE, color=seg['color'], duration=seg['end'] - seg['start'])
            for seg in segments
        ]
        video = concatenate_videoclips(clips)

        audio = AudioFileClip(audio_path)
        try:
            start = min(segments[0]['start'], audio.duration)
            end = min(start + video.duration, audio.duration)
            video = video.set_audio(audio.subclip(start, end)).set_duration(end - start)
            video.write_videofile(output_path, fps=self.FPS, codec='libx264',
                                  audio_codec='aac', logger=None)
        finally:
            audio.close()
            video.close()
        return output_path

    @staticmethod
    def _segment_color(index, total):
        r, g, b = colorsys.hsv_to_rgb(index / max(total, 1), 0.6, 0.8)
        return [int(r * 255), int(g * 255), int(b * 255)]

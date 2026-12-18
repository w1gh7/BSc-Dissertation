import sys
import os
import random
import time
import requests
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                            QHBoxLayout, QLabel, QPushButton, QFileDialog,
                            QLineEdit, QDoubleSpinBox, QSpinBox,
                            QGroupBox, QScrollArea, QProgressDialog,
                            QCheckBox, QDialog, QTextEdit, QMessageBox, QFormLayout, QSlider, QProgressBar, QComboBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QFont, QIcon, QDesktopServices
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips
from moviepy.audio.fx.all import audio_loop
from moviepy.video.fx.all import loop as video_loop
from textblob import TextBlob
import nltk
from nltk import pos_tag, word_tokenize
from nltk.corpus import stopwords
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

BASE_DIR = Path(__file__).resolve().parent

# Load a local .env file if python-dotenv is installed (optional)
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

# Pika API credentials come from the environment, never from source control.
PIKA_API_BASE = os.environ.get("PIKA_API_BASE", "https://api.pikapikapika.io/web")
PIKA_TOKEN = os.environ.get("PIKA_API_KEY", "")

OUTPUT_DIR = BASE_DIR / "output"
SEGMENT_DIR = OUTPUT_DIR / "segments"

# NLTK / TextBlob corpora used by the story engine
NLTK_RESOURCES = {
    "tokenizers/punkt": "punkt",
    "tokenizers/punkt_tab": "punkt_tab",
    "taggers/averaged_perceptron_tagger": "averaged_perceptron_tagger",
    "taggers/averaged_perceptron_tagger_eng": "averaged_perceptron_tagger_eng",
    "corpora/stopwords": "stopwords",
    "corpora/brown": "brown",
}


def ensure_nltk_data():
    """Download any missing NLTK data on first run."""
    for resource_path, package in NLTK_RESOURCES.items():
        try:
            nltk.data.find(resource_path)
        except LookupError:
            print(f"Downloading NLTK data: {package}")
            nltk.download(package, quiet=True)

# ======================
# APPLICATION SETTINGS
# ======================
APP_NAME = "AI Music Video Generator"
VERSION = "1.0"
COMPANY = "22066063 Final Year Project"
ICON_PATH = str(BASE_DIR / "resources" / "app_icon.png")

STYLESHEET = """
QMainWindow {
    background-color: #2b2b2b;
    color: #ffffff;
}
QGroupBox {
    border: 1px solid #3c3c3c;
    border-radius: 5px;
    margin-top: 1ex;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 3px;
}
QPushButton {
    background-color: #3c3c3c;
    border: 1px solid #4c4c4c;
    border-radius: 3px;
    padding: 5px;
}
QPushButton:hover {
    background-color: #4c4c4c;
}
QLabel {
    color: #ffffff;
}
QLineEdit, QSpinBox, QDoubleSpinBox {
    background-color: #353535;
    border: 1px solid #4c4c4c;
    color: #ffffff;
    padding: 3px;
}
QScrollArea {
    border: 1px solid #3c3c3c;
}
QDialog, QWidget#lyricContainer, QWidget#promptContainer {
    background-color: #2b2b2b;
    color: #ffffff;
}
QTextEdit {
    background-color: #353535;
    border: 1px solid #4c4c4c;
    color: #ffffff;
}
"""
class SegmentError(Exception):
    """Base class for segment-related errors"""
    pass

class EmptySegmentError(SegmentError):
    """Raised when segments list is empty"""
    def __init__(self):
        super().__init__("No lyric segments found. Please add at least one segment.")

class InvalidSegmentError(SegmentError):
    """Raised when a segment has invalid data"""
    def __init__(self, segment_index, message):
        super().__init__(f"Segment {segment_index + 1} error: {message}")
# ======================
# STORY GENERATION ENGINE
# ======================
class StoryEngine:
    def __init__(self):
        self.narrative_arcs = {
            'redemption': ["Struggle", "Turning Point", "Growth", "Triumph"],
            'transformation': ["Ordinary World", "Call to Adventure", "Trials", "New Reality"],
            'cyclical': ["Establishment", "Disruption", "Crisis", "Resolution"]
        }
        
        self.visual_mappings = {
            'rock': {
                'positive': {"lighting": "dramatic spotlights", "colors": "crimson and gold"},
                'negative': {"lighting": "smoky haze", "colors": "deep blues and greys"}
            },
            'electronic': {
                'positive': {"transitions": "glitch effects", "elements": "neon grid lines"},
                'negative': {"transitions": "liquid morphing", "elements": "fractal patterns"}
            }
        }

    def analyze_lyrics(self, segments):
        """
        Perform holistic and per-segment analysis of lyric segments.
        Returns a dict with:
        - full_analysis: overall sentiment, adjectives/actions, themes, trend
        - segment_analysis: list of dicts for each segment (text, polarity, sentiment, keywords)
        """
        # 1. Full‐text aggregation
        full_text = " ".join(seg['text'] for seg in segments)
        blob = TextBlob(full_text)

        # 2. Sentiment trend across segments
        sentiment_sequence = [TextBlob(seg['text']).sentiment.polarity for seg in segments]
        sentiment_trend = self._calculate_trend(sentiment_sequence)

        # 3. Part‐of‐speech analysis on full text
        tokens = word_tokenize(full_text)
        tagged = pos_tag(tokens)

        # 4. Theme extraction from full text
        themes = self._extract_themes(full_text)

        # 5. Build a tiny TF-IDF over the segments
        seg_texts = [seg['text'] for seg in segments]
        try:
            vectorizer = TfidfVectorizer(stop_words='english', ngram_range=(1,1))
            tfidf_matrix = vectorizer.fit_transform(seg_texts)
            feature_names = vectorizer.get_feature_names_out()
        except ValueError:
            tfidf_matrix = None
            feature_names = []

        # 6. Per-segment analysis
        segment_analysis = []
        for idx, seg in enumerate(segments):
            # Extract top-2 TF-IDF terms if available
            tfidf_keywords = []
            if tfidf_matrix is not None:
                row = tfidf_matrix[idx].toarray().flatten()
                top_i = row.argsort()[-2:][::-1]
                tfidf_keywords = [feature_names[i] for i in top_i if row[i] > 0]

            # Delegate to helper with TF-IDF hints
            seg_info = self._analyze_segment(seg['text'], tfidf_keywords)
            segment_analysis.append(seg_info)

        # 7. Package full_analysis
        full_analysis = {
            'sentiment': blob.sentiment,
            'key_adjectives': [w for w,p in tagged if p.startswith('JJ')],
            'key_actions': [w for w,p in tagged if p.startswith('VB')],
            'themes': themes,
            'trend': sentiment_trend
        }

        return {
            'full_analysis': full_analysis,
            'segment_analysis': segment_analysis
        }

    def _extract_themes(self, text):
        try:
            tfidf = TfidfVectorizer(stop_words='english', ngram_range=(1, 2))
            tfidf_matrix = tfidf.fit_transform([text])
            features = tfidf.get_feature_names_out()
            return features[np.argsort(tfidf_matrix.toarray()[0])[-3:]].tolist()
        except ValueError:
            return []
        
    def create_storyboard(self, analysis, genre, era):
        # 1. extract all polarities and build phase_map as before
        polarities = [seg['polarity'] for seg in analysis['segment_analysis']]
        climax_idx = int(np.argmax(polarities))
        mid_idx = climax_idx // 2

        def phase_for(i):
            if i < mid_idx:               return "Beginning"
            elif i < climax_idx:          return "Rising Tension"
            elif i == climax_idx:         return "Climax"
            else:                         return "Resolution"

        # 2. build a scene *per* segment
        storyboard = []
        n = len(polarities)
        for i in range(n):
            phase = phase_for(i)

            # get a mini-analysis for just this one segment
            stage_analysis = self._get_stage_analysis([i], analysis)
            mood           = self._calculate_mood([i], analysis['segment_analysis'])
            visuals        = self._generate_visuals(stage_analysis, genre, era)
            focus_pts      = self._generate_focus_points(stage_analysis['text'])

            storyboard.append({
                'stage':        phase,
                'segment_idx':  i,                # for reference
                'polarity':     stage_analysis['polarity'],
                'visuals':      visuals,
                'focus':        focus_pts,
                'mood':         mood
            })

        return storyboard

    def _generate_visuals(self, analysis, genre, era):
        genre_style = self.visual_mappings.get(genre.lower(), {})
        return {
            'camera': "dolly zoom" if analysis['intensity'] > 0.7 else "steady cam",
            'lighting': genre_style.get('lighting', "natural lighting"),
            'color_palette': self._era_colors(era),
            'transitions': genre_style.get('transitions', "cross dissolve")
        }

    def _calculate_trend(self, sentiments):
        """Determine overall sentiment trajectory"""
        if len(sentiments) < 2:
            return 'neutral'
        
        # Calculate trend using linear regression
        x = np.arange(len(sentiments))
        y = np.array(sentiments)
        slope = np.polyfit(x, y, 1)[0]
        
        if slope > 0.1:
            return 'positive'
        elif slope < -0.1:
            return 'negative'
        return 'neutral'

    def _select_arc_type(self, analysis):
        """Choose narrative arc based on analysis"""
        if analysis['trend'] == 'positive':
            return 'redemption'
        elif analysis['trend'] == 'negative':
            return 'transformation'
        return 'cyclical'

    def _era_colors(self, year):
        """Get era-appropriate color palette"""
        if year >= 2020:
            return "cyberpunk neon"
        elif year >= 2010:
            return "modern pastel"
        elif year >= 2000:
            return "retro vibrant"
        return "vintage sepia"

    def _get_stage_analysis(self, stage_segments, analysis):
        """Analyze segments for a specific stage"""
        # collect each segment’s polarity
        pols = [analysis['segment_analysis'][i]['polarity']
                for i in stage_segments]
        # include neighbors if you like (as before), or just avg in-stage
        avg_pol = float(np.mean(pols)) if pols else 0.0

        # collect the raw lyric text for this stage
        texts = [analysis['segment_analysis'][i]['text'] 
                for i in stage_segments]
        stage_text = " ".join(texts)

        return {
            'text': stage_text,
            'polarity': avg_pol,                 # ← new
            'intensity': np.mean([
                abs(analysis['segment_analysis'][i]['polarity'])
                for i in stage_segments
            ]) if stage_segments else 0.0,
            'keywords': list(set(
                kw for i in stage_segments
                for kw in analysis['segment_analysis'][i]['keywords']
            ))[:3]
        }



    def _generate_focus_points(self, text):
        """Extract focus points from text"""
        blob = TextBlob(text)
        return [str(phrase) for phrase in blob.noun_phrases][:3]
    
    def _calculate_mood(self, segment_ids, segment_analysis_list):
        """
        Determine mood by averaging the polarities of the given segments,
        plus the immediate neighbors for context, then mapping into
        an emotion transition.
        """
        # collect in-stage polarities
        pols = [segment_analysis_list[i]['polarity'] for i in segment_ids]
        
        # add neighbor context
        first, last = segment_ids[0], segment_ids[-1]
        if first > 0:
            pols.append(segment_analysis_list[first - 1]['polarity'])
        if last < len(segment_analysis_list) - 1:
            pols.append(segment_analysis_list[last + 1]['polarity'])
        
        avg = sum(pols) / len(pols)
        
        # choose transitions
        if avg >= 0.6:
            return {"from": "tense", "to": "exhilarated"}
        elif avg >= 0.2:
            return {"from": "curious", "to": "hopeful"}
        elif avg > -0.2:
            return {"from": "neutral", "to": "contemplative"}
        elif avg > -0.6:
            return {"from": "reflective", "to": "calm"}
        else:
            return {"from": "calm", "to": "angsty"}



    def _analyze_segment(self, text, tfidf_keywords):
        blob = TextBlob(text)

        # 1. noun phrases
        phrases = list(blob.noun_phrases)

        # 2. POS nouns & adjectives
        tokens = word_tokenize(text)
        tagged = pos_tag(tokens)
        nouns = [w for w,p in tagged if p.startswith('NN')]
        adjs  = [w for w,p in tagged if p.startswith('JJ')]

        # 3. filter stop words
        stops = set(stopwords.words('english'))
        candidates = [
            w.lower() for w in (phrases + nouns + adjs + tfidf_keywords)
            if w.lower() not in stops and len(w) > 2
        ]

        # 4. uniquify & pick top 2
        seen = set()
        keywords = []
        for w in candidates:
            if w not in seen:
                seen.add(w)
                keywords.append(w)
            if len(keywords) >= 2:
                break

        # 5. final fallback: split words
        if not keywords:
            keywords = text.split()[:2]

        return {
            'text': text,
            'polarity': blob.sentiment.polarity,
            'sentiment': blob.sentiment,
            'keywords': keywords
        }

# ======================
# PROMPT PREVIEW DIALOG
# ======================
class PromptPreviewDialog(QDialog):
    def __init__(self, storyboard, prompts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Storyboard & Prompt Preview")
        self.setMinimumSize(1000, 800)
        
        layout = QVBoxLayout()
        
        # Storyboard Display
        story_group = QGroupBox("Narrative Structure")
        story_layout = QVBoxLayout()
        self.story_text = QTextEdit()
        self.story_text.setReadOnly(True)
        self.story_text.setPlainText("\n\n".join(
            f"{scene['stage']} (polarity {scene['polarity']:.2f}):\n"  # ← added
            + "\n".join([
                "Visuals: " + ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in scene['visuals'].items()),
                f"Focus: {', '.join(scene['focus']) or '-'}",
                f"Mood: {scene['mood']['from']} → {scene['mood']['to']}"
            ])
            for scene in storyboard
        ))
        story_layout.addWidget(self.story_text)
        story_group.setLayout(story_layout)
        
        # Prompts Display: one editable box per segment
        self.prompts = prompts
        prompt_group = QGroupBox("Segment Prompts")
        prompt_scroll = QScrollArea()
        prompt_scroll.setWidgetResizable(True)
        prompt_container = QWidget()
        prompt_container.setObjectName("promptContainer")
        prompt_layout = QVBoxLayout(prompt_container)
        self.prompt_edits = []
        for i, p in enumerate(prompts):
            prompt_layout.addWidget(QLabel(f"Segment {i+1} ({p['start']:.1f}-{p['end']:.1f}s):"))
            edit = QTextEdit()
            edit.setPlainText(p['prompt'])
            edit.setReadOnly(True)
            edit.setMinimumHeight(110)
            prompt_layout.addWidget(edit)
            self.prompt_edits.append(edit)
        prompt_scroll.setWidget(prompt_container)
        group_layout = QVBoxLayout()
        group_layout.addWidget(prompt_scroll)
        prompt_group.setLayout(group_layout)
        
        # Control Buttons
        btn_box = QHBoxLayout()
        self.confirm_btn = QPushButton("Generate Video")
        self.edit_btn = QPushButton("Edit Prompts")
        self.cancel_btn = QPushButton("Cancel")
        
        btn_box.addWidget(self.confirm_btn)
        btn_box.addWidget(self.edit_btn)
        btn_box.addWidget(self.cancel_btn)
        
        layout.addWidget(story_group)
        layout.addWidget(prompt_group)
        layout.addLayout(btn_box)
        self.setLayout(layout)
        
        self.confirm_btn.clicked.connect(self.accept)
        self.edit_btn.clicked.connect(self.enable_editing)
        self.cancel_btn.clicked.connect(self.reject)

    def enable_editing(self):
        for edit in self.prompt_edits:
            edit.setReadOnly(False)
        self.edit_btn.setEnabled(False)

    def edited_prompts(self):
        """Return the prompts with any edits the user made applied."""
        return [
            {**p, 'prompt': edit.toPlainText().strip() or p['prompt']}
            for p, edit in zip(self.prompts, self.prompt_edits)
        ]

# ======================
# LYRIC SEGMENT WIDGET
# ======================
class LyricSegmentWidget(QWidget):
    def __init__(self, start_time=0.0, end_time=5.0, max_duration=3600, parent=None):
        super().__init__(parent)
        self.max_duration = max_duration
        self.layout = QHBoxLayout()
        
        self.start_time = QDoubleSpinBox()
        self.start_time.setRange(0, 3600)
        self.start_time.setValue(start_time)
        self.start_time.setSingleStep(0.1)
        self.start_time.setDecimals(1)
        
        self.end_time = QDoubleSpinBox()
        self.end_time.setRange(0, 3600)
        self.end_time.setValue(end_time)
        self.end_time.setSingleStep(0.1)
        self.end_time.setDecimals(1)
        
        self.lyric_text = QLineEdit()
        self.lyric_text.setPlaceholderText("Enter lyric text...")
        
        self.remove_btn = QPushButton("×")
        self.remove_btn.setFixedSize(20, 20)
        self.remove_btn.clicked.connect(self.deleteLater)
        
        self.start_time.valueChanged.connect(self.update_end_time_range)
        self.update_end_time_range()
        
        self.layout.addWidget(QLabel("Start:"))
        self.layout.addWidget(self.start_time)
        self.layout.addWidget(QLabel("End:"))
        self.layout.addWidget(self.end_time)
        self.layout.addWidget(self.lyric_text)
        self.layout.addWidget(self.remove_btn)
        self.setLayout(self.layout)

    def update_end_time_range(self):
        max_end = min(self.start_time.value() + 5.0, self.max_duration)
        self.end_time.setMinimum(self.start_time.value() + 0.1)
        self.end_time.setMaximum(max_end)
        if self.end_time.value() > max_end:
            self.end_time.setValue(max_end)

# ======================
# MAIN APPLICATION
# ======================
class PromptEditor(QDialog):
    def __init__(self, storyboard, prompts, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Structured Prompt Editor")
        layout = QVBoxLayout()
        
        # Stage-by-stage editing
        self.editors = []
        self.editors = self.editors  
        for idx, (stage, prompt) in enumerate(zip(storyboard, prompts)):
            group = QGroupBox(f"Stage {idx+1}: {stage['stage']}")
            form = QFormLayout()
            
            # Visual elements
            lighting = QComboBox()
            lighting.addItems(["Dramatic", "Natural", "Moody"])
            form.addRow(QLabel("Lighting:"), lighting)
            
            # Focus points
            focus = QLineEdit(", ".join(stage['focus']))
            form.addRow(QLabel("Focus Elements:"), focus)
            
            group.setLayout(form)
            self.editors.append({
                'lighting': lighting,
                'focus': focus
            })
            layout.addWidget(group)
        
        # Control buttons
        btn_box = QHBoxLayout()
        self.save_btn = QPushButton("Save Changes")
        self.cancel_btn = QPushButton("Cancel")
        btn_box.addWidget(self.save_btn)
        btn_box.addWidget(self.cancel_btn)
        
        layout.addLayout(btn_box)
        self.setLayout(layout)

class MusicVideoApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_file = None
        self.processing_thread = None
        self.duration = 0.0
        self.story_engine = StoryEngine()
        self.generated_prompts = []
        self.storyboard = []
        self.failed_segments = []
        self.generation_thread = None
        self.progress_dialog = None
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle(f"{APP_NAME} {VERSION}")
        self.setGeometry(100, 100, 1000, 800)
        self.setStyleSheet(STYLESHEET)
        
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        
        main_layout.addWidget(self.create_file_group())
        main_layout.addWidget(self.create_settings_group())
        main_layout.addWidget(self.create_lyrics_group())
        main_layout.addWidget(self.create_action_buttons())
        
        main_widget.setLayout(main_layout)
        self.setCentralWidget(main_widget)
        
        if os.path.exists(ICON_PATH):
            self.setWindowIcon(QIcon(ICON_PATH))

    def _apply_editor_changes(self, editors):
        for idx, editor in enumerate(editors):
            self.storyboard[idx]['visuals']['lighting'] = editor['lighting'].currentText().lower()
            self.storyboard[idx]['focus'] = [f.strip() for f in editor['focus'].text().split(',')]

    def create_file_group(self):
        group = QGroupBox("Audio File Selection")
        layout = QVBoxLayout()
        
        self.btn_select = QPushButton("Select MP3 File")
        self.btn_select.clicked.connect(self.select_file)
        self.lbl_file = QLabel("No file selected")
        
        layout.addWidget(self.btn_select)
        layout.addWidget(self.lbl_file)
        group.setLayout(layout)
        return group

    def create_settings_group(self):
        group = QGroupBox("Video Settings")
        layout = QFormLayout()

        # Motion Strength slider
        self.motion_slider = QSlider(Qt.Orientation.Horizontal)
        self.motion_slider.setRange(1, 4)
        self.motion_slider.setValue(2)
        layout.addRow("Motion Strength:", self.motion_slider)

        # Guidance Scale spinbox
        self.guidance_spin = QSpinBox()
        self.guidance_spin.setRange(5, 25)
        self.guidance_spin.setValue(12)
        layout.addRow("Guidance Scale:", self.guidance_spin)

        # Other inputs
        self.inputs = {
            'genre': QLineEdit("Pop"),
            'tone': QLineEdit("Energetic"),
            'theme': QLineEdit("Transformation"),
            'era': QSpinBox(),
            'duration': QDoubleSpinBox()
        }

        # Configure era and duration ranges
        self.inputs['era'].setRange(1900, 2100)
        self.inputs['era'].setValue(2023)
        self.inputs['duration'].setRange(5, 30)
        self.inputs['duration'].setValue(20)

        # Add each as a form row—no intermediate QHBoxLayout needed
        for label, widget in self.inputs.items():
            layout.addRow(f"{label.capitalize()}:", widget)

        group.setLayout(layout)
        return group

    def create_lyrics_group(self):
        group = QGroupBox("Lyric Segments")
        layout = QVBoxLayout()
        
        self.lyric_scroll = QScrollArea()
        self.lyric_scroll.setWidgetResizable(True)
        
        self.lyric_container = QWidget()
        self.lyric_container.setObjectName("lyricContainer")
        self.lyric_container_layout = QVBoxLayout()
        self.lyric_container_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.lyric_container.setLayout(self.lyric_container_layout)
        
        self.lyric_scroll.setWidget(self.lyric_container)
        
        self.btn_add_segment = QPushButton("Add Segment")
        self.btn_add_segment.clicked.connect(self.add_lyric_segment)
        self.btn_add_segment.setEnabled(False)  # enabled once an MP3 is loaded
        
        layout.addWidget(self.lyric_scroll)
        layout.addWidget(self.btn_add_segment)
        group.setLayout(layout)
        return group

    def add_lyric_segment(self):
        last_end = 0.0
        if self.lyric_container_layout.count() > 0:
            last_widget = self.lyric_container_layout.itemAt(
                self.lyric_container_layout.count() - 1).widget()
            last_end = last_widget.end_time.value()
        
        new_segment = LyricSegmentWidget(
            start_time=last_end,
            end_time=min(last_end + 5.0, self.duration),
            max_duration=self.duration,
            parent=self
        )
        self.lyric_container_layout.addWidget(new_segment)

    def create_action_buttons(self):
        widget = QWidget()
        layout = QHBoxLayout()
        
        self.preview_check = QCheckBox("Preview prompts before generation")
        self.preview_check.setChecked(False)
        
        self.btn_generate = QPushButton("Generate Video Prompts")
        self.btn_generate.clicked.connect(self.generate_video_prompts)
        self.btn_generate.setEnabled(False)
        
        btn_exit = QPushButton("Exit")
        btn_exit.clicked.connect(self.close)
        
        layout.addWidget(self.preview_check)
        layout.addWidget(self.btn_generate)
        layout.addWidget(btn_exit)
        widget.setLayout(layout)
        return widget

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select MP3 File", "", "MP3 Files (*.mp3)"
        )
        if file_path:
            self.show_processing_dialog(file_path)

    def show_processing_dialog(self, file_path):
        progress = QProgressDialog("Processing audio file...", "Cancel", 0, 100, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        
        self.processing_thread = ProcessingThread(file_path)
        self.processing_thread.progress.connect(progress.setValue)
        self.processing_thread.loaded.connect(
            lambda data: self.handle_file_processed(data, progress))
        self.processing_thread.error.connect(
            lambda err: self.handle_processing_error(err, progress))
        
        self.processing_thread.start()
        progress.exec()

    def handle_file_processed(self, data, progress):
        progress.close()
        self.duration = data['duration']
        self.lbl_file.setText(f"Loaded: {data['filename']} ({self.duration:.2f}s)")
        self.btn_generate.setEnabled(True)
        self.btn_add_segment.setEnabled(True)
        self.inputs['duration'].setValue(self.duration)
        self.current_file = data['path']

        # Clear existing segments
        while self.lyric_container_layout.count():
            item = self.lyric_container_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def handle_processing_error(self, error, progress):
        progress.close()
        self.lbl_file.setText(f"Error: {error}")
        self.btn_generate.setEnabled(False)

    def get_lyric_segments(self):
        """Safely retrieve and validate lyric segments"""
        segments = []
        for i in range(self.lyric_container_layout.count()):
            widget = self.lyric_container_layout.itemAt(i).widget()
            
            if not widget or not isinstance(widget, LyricSegmentWidget):
                continue
                
            try:
                start = widget.start_time.value()
                end = widget.end_time.value()
                text = widget.lyric_text.text().strip()
                
                # Validate times
                if start >= end:
                    raise InvalidSegmentError(i, "Start time must be before end time")
                    
                if end - start > 5:
                    raise InvalidSegmentError(i, "Segment exceeds 5 second limit")
                    
                # Validate text content
                if not text:
                    raise InvalidSegmentError(i, "Missing lyric text")
                    
                segments.append({
                    'start': start,
                    'end': end,
                    'text': text
                })
                
            except Exception as e:
                raise InvalidSegmentError(i, str(e)) from e
                
        if not segments:
            raise EmptySegmentError()
            
        # Validate temporal sequence
        previous_end = 0
        for idx, seg in enumerate(segments):
            if seg['start'] < previous_end:
                raise InvalidSegmentError(
                    idx, 
                    f"Overlaps with previous segment (starts at {seg['start']}, "
                    f"previous ended at {previous_end})"
                )
            previous_end = seg['end']
        total_segment_duration = segments[-1]['end']
        if total_segment_duration > self.duration:
            raise InvalidSegmentError(
                len(segments)-1,
                f"Total segment duration {total_segment_duration:.1f}s exceeds audio duration {self.duration:.1f}s"
            )
        return segments

    def generate_video_prompts(self):
        """Generate video prompts with comprehensive error handling"""
        try:
            # Validate and retrieve segments
            segments = self.get_lyric_segments()
            
            # Perform lyrical analysis
            analysis = self.story_engine.analyze_lyrics(segments)
            if 'error' in analysis:
                raise ValueError(analysis['error'])

            # Get user settings
            settings = {
                'genre': self.inputs['genre'].text().strip(),
                'era': self.inputs['era'].value(),
                'duration': self.inputs['duration'].value()
            }

            # Validate genre input
            if not settings['genre']:
                raise ValueError("Genre field cannot be empty")

            # Create storyboard
            self.storyboard = self.story_engine.create_storyboard(
                analysis, 
                settings['genre'], 
                settings['era']
            )

            # Generate prompts for each segment
            self.generated_prompts = []
            for idx, segment in enumerate(segments):
                try:
                    stage_index = min(idx, len(self.storyboard) - 1)
                    prompt = self._create_segment_prompt(
                        segment=segment,
                        stage_info=self.storyboard[stage_index],
                        global_analysis=analysis,
                        segment_index=idx
                    )
                    self.generated_prompts.append(prompt)
                except Exception as e:
                    raise RuntimeError(
                        f"Failed to generate prompt for segment {idx+1}: {str(e)}"
                    ) from e

            # Show preview if enabled
            if self.preview_check.isChecked():
                preview = PromptPreviewDialog(
                    self.storyboard, 
                    self.generated_prompts, 
                    self
                )
                if preview.exec() == QDialog.DialogCode.Accepted:
                    self.generated_prompts = preview.edited_prompts()
                    self._start_video_generation()
                else:
                    QMessageBox.information(
                        self, 
                        "Generation Canceled", 
                        "Prompt generation was canceled by user."
                    )
            else:
                self._start_video_generation()

        except EmptySegmentError:
            QMessageBox.warning(
                self, 
                "No Segments", 
                "Please add at least one lyric segment before generating prompts."
            )
        except InvalidSegmentError as e:
            QMessageBox.critical(
                self, 
                "Invalid Segment", 
                f"Segment validation failed:\n{str(e)}"
            )
        except ValueError as e:
            QMessageBox.critical(
                self, 
                "Input Error", 
                f"Invalid input parameters:\n{str(e)}"
            )
        except RuntimeError as e:
            QMessageBox.critical(
                self, 
                "Generation Error", 
                f"Failed to create prompts:\n{str(e)}"
            )
        except Exception as e:
            QMessageBox.critical(
                self, 
                "Unexpected Error", 
                f"An unexpected error occurred:\n{str(e)}"
            )

    def _create_segment_prompt(self, segment, stage_info, global_analysis, segment_index):
        # Safe keyword extraction
        kws = global_analysis['segment_analysis'][segment_index]['keywords']
        first_kw = kws[0] if len(kws) > 0 else "lyric"
        
        # Safe focus extraction (at least one element)
        foc = stage_info['focus']
        focus_text = ", ".join(foc[:2]) if foc else "the scene"

        components = [
            f"{stage_info['stage']} sequence focusing on {focus_text}",
            f"Visual style: {stage_info['visuals']['lighting']} with {stage_info['visuals']['color_palette']}",
            f"Incorporate: {first_kw}",
            f"Mood transition: {stage_info['mood']['from']} → {stage_info['mood']['to']}",
            f"Lyric reference: \"{self._extract_key_line(segment['text'])}\"",
            "Cinematic 4K composition with dynamic framing"
        ]

        return {
            'start': segment['start'],
            'end': segment['end'],
            'prompt': "\n".join(components)
        }
    
    def _extract_key_line(self, text):
        blob = TextBlob(text)
        return str(blob.sentences[0]) if blob.sentences else text[:50] + "..."
    
    def _build_pika_payload(self, idx, prompt_info):
        return {
            "promptText": prompt_info['prompt'],
            "model": "1.0",  # basic model (lowest Pika plan)
            "options": {
                "frameRate": 24,
                "aspectRatio": "16:9",
                "extend": False,
                "camera": {
                    "zoom": None,
                    "pan": None,
                    "tilt": None,
                    "rotate": None
                },
                "parameters": {
                    "motion": self.motion_slider.value(),
                    "guidanceScale": self.guidance_spin.value(),
                    "negativePrompt": "low quality, blurry, distorted",
                    "seed": random.randint(0, 100000)
                }
            },
            "ref": f"segment_{idx+1}"
        }

    def _start_video_generation(self, indices=None):
        """
        Send each prompt segment to Pika individually (avoids PikaFrames errors),
        then poll and download the results on a background thread.
        Pass `indices` to regenerate only some segments (retry).
        """
        if not PIKA_TOKEN:
            QMessageBox.critical(
                self,
                "Pika API key missing",
                "Set the PIKA_API_KEY environment variable (or put it in a .env "
                "file next to main.py) before generating videos.\n\n"
                "See README.md for details."
            )
            return

        if indices is None:
            indices = list(range(len(self.generated_prompts)))
            self.failed_segments = []
            if self.progress_dialog is not None:
                self.progress_dialog.close()
            self.progress_dialog = VideoGenerationDialog(
                total_segments=len(self.generated_prompts),
                parent=self
            )
            self.progress_dialog.retry_requested.connect(self.retry_failed_segments)
            self.progress_dialog.rejected.connect(self._cancel_generation)
            self.progress_dialog.show()
        else:
            for idx in indices:
                self.progress_dialog.mark_segment_reset(idx)

        jobs = [
            {
                'segment': idx,
                'payload': self._build_pika_payload(idx, self.generated_prompts[idx])
            }
            for idx in indices
        ]

        self.generation_thread = PikaGenerationThread(jobs)
        self.generation_thread.progress.connect(self.progress_dialog.update_segment_progress)
        self.generation_thread.segment_done.connect(self.progress_dialog.mark_segment_complete)
        self.generation_thread.segment_failed.connect(self._on_segment_failed)
        self.generation_thread.all_done.connect(self._on_generation_finished)
        self.generation_thread.start()

    def retry_failed_segments(self):
        failed = sorted(set(self.failed_segments))
        self.failed_segments = []
        if failed:
            self._start_video_generation(failed)

    def _cancel_generation(self):
        if self.generation_thread is not None and self.generation_thread.isRunning():
            self.generation_thread.cancel()

    def _on_segment_failed(self, segment_idx, error_msg):
        print(f"[Pika] segment {segment_idx+1} failed: {error_msg}")
        self.failed_segments.append(segment_idx)
        self.progress_dialog.mark_segment_error(segment_idx, error_msg)

    def _on_generation_finished(self):
        """Called when every queued segment has either downloaded or failed."""
        if self.failed_segments:
            self.progress_dialog.show_retry()
            return
        self.progress_dialog.close()
        self.stitch_video_with_audio()

    def stitch_video_with_audio(self):
        """Combine downloaded segments with the original audio."""
        audio_clip = None
        video_clips = []
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            segments = self.generated_prompts  # already validated as chronological

            # Load and trim each clip to its lyric segment length
            for idx, seg in enumerate(segments):
                clip_path = SEGMENT_DIR / f"segment_{idx+1}.mp4"
                if not clip_path.exists():
                    raise FileNotFoundError(f"Missing segment {idx+1} ({clip_path})")

                seg_len = seg['end'] - seg['start']
                clip = VideoFileClip(str(clip_path))
                if clip.duration >= seg_len:
                    clip = clip.subclip(0, seg_len)
                else:
                    # Generated clip is shorter than the lyric: loop it to fill
                    clip = clip.fx(video_loop, duration=seg_len)
                video_clips.append(clip)

            if not video_clips:
                raise ValueError("No video segments found for stitching")

            final_video = concatenate_videoclips(video_clips, method="compose")

            # Take the audio starting at the first lyric so visuals stay in sync
            audio_clip = AudioFileClip(self.current_file)
            audio_start = min(segments[0]['start'], audio_clip.duration)
            audio_end = min(audio_start + final_video.duration, audio_clip.duration)
            song_audio = audio_clip.subclip(audio_start, audio_end)
            if song_audio.duration < final_video.duration:
                song_audio = audio_loop(song_audio, duration=final_video.duration)

            final_video = final_video.set_audio(song_audio)

            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            timestamp = time.strftime("%Y%m%d-%H%M%S")
            output_path = OUTPUT_DIR / f"final_video_{timestamp}.mp4"
            final_video.write_videofile(
                str(output_path),
                codec="libx264",
                audio_codec="aac",
                threads=4,
                logger=None
            )
            QApplication.restoreOverrideCursor()
            self.show_stitching_complete_dialog(output_path)

        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(
                self,
                "Stitching Error",
                f"Failed to create final video:\n{str(e)}"
            )
        finally:
            if audio_clip is not None:
                audio_clip.close()
            for clip in video_clips:
                clip.close()

    def show_stitching_complete_dialog(self, output_path):
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle("Video Complete")
        msg.setText(f"Final video saved to:\n{output_path}")
        open_btn = msg.addButton("Open Folder", QMessageBox.ButtonRole.ActionRole)
        msg.addButton(QMessageBox.StandardButton.Ok)
        msg.exec()

        if msg.clickedButton() == open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(output_path.parent)))


# ======================
# PROCESSING THREAD
# ======================
class ProcessingThread(QThread):
    progress = pyqtSignal(int)
    loaded = pyqtSignal(dict)  # not named "finished": that would shadow QThread.finished
    error = pyqtSignal(str)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path

    def run(self):
        try:
            self.progress.emit(10)
            with AudioFileClip(self.file_path) as audio:
                duration = audio.duration
            self.progress.emit(100)
            self.loaded.emit({
                'filename': os.path.basename(self.file_path),
                'duration': duration,
                'path': self.file_path
            })
        except Exception as e:
            self.error.emit(str(e))

# ========================
# PIKA
# ========================
class VideoGenerationDialog(QDialog):
    retry_requested = pyqtSignal()

    def __init__(self, total_segments, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Video Generation Progress")
        self.setMinimumSize(600, 400)
        layout = QVBoxLayout()

        self.retry_btn = QPushButton("Retry Failed Segments")
        self.retry_btn.setStyleSheet("background-color: #4a90e2;")
        self.retry_btn.hide()
        self.retry_btn.clicked.connect(self._trigger_retry)
        layout.addWidget(self.retry_btn)

        # Scroll area for multiple segments
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        self.segment_layout = QVBoxLayout(content)

        # Create progress items for each segment
        self.segment_progress = {}
        for i in range(total_segments):
            group = QGroupBox(f"Segment {i+1}")
            group_layout = QVBoxLayout()

            status_label = QLabel("Pending...")
            progress_bar = QProgressBar()

            status_layout = QHBoxLayout()
            status_layout.addWidget(QLabel("Status:"))
            status_layout.addWidget(status_label)
            group_layout.addLayout(status_layout)
            group_layout.addWidget(progress_bar)

            self.segment_progress[i] = {
                'status': status_label,
                'bar': progress_bar
            }
            group.setLayout(group_layout)
            self.segment_layout.addWidget(group)

        scroll.setWidget(content)

        # Overall progress (number of completed segments)
        self.completed = set()
        self.overall_progress = QProgressBar()
        self.overall_progress.setRange(0, total_segments)
        self.overall_progress.setValue(0)

        self.btn_cancel = QPushButton("Cancel Generation")
        self.btn_cancel.clicked.connect(self.reject)

        layout.addWidget(scroll)
        layout.addWidget(QLabel("Overall Progress:"))
        layout.addWidget(self.overall_progress)
        layout.addWidget(self.btn_cancel)
        self.setLayout(layout)

    def _trigger_retry(self):
        self.retry_btn.hide()
        self.retry_requested.emit()

    def show_retry(self):
        self.retry_btn.show()

    def mark_segment_reset(self, segment_idx):
        progress = self.segment_progress.get(segment_idx)
        if progress:
            progress['bar'].setValue(0)
            progress['status'].setText("Retrying...")
            progress['bar'].setStyleSheet("")

    def update_segment_progress(self, segment_idx, percent):
        progress = self.segment_progress.get(segment_idx)
        if progress:
            progress['bar'].setValue(percent)
            status_text = "Generating" if percent < 5 else f"Downloading ({percent}%)"
            progress['status'].setText(status_text)

    def mark_segment_complete(self, segment_idx, filepath):
        progress = self.segment_progress.get(segment_idx)
        if progress:
            progress['bar'].setValue(100)
            progress['status'].setText("Completed")
            progress['bar'].setStyleSheet("QProgressBar::chunk { background-color: #00ff00; }")
        self.completed.add(segment_idx)
        self.overall_progress.setValue(len(self.completed))

    def mark_segment_error(self, segment_idx, error_msg):
        progress = self.segment_progress.get(segment_idx)
        if progress:
            progress['bar'].setValue(0)
            progress['status'].setText(f"Error: {error_msg}")
            progress['bar'].setStyleSheet("QProgressBar::chunk { background-color: #ff0000; }")


class PikaGenerationThread(QThread):
    """Submits every segment to Pika, then polls and downloads each result."""
    progress = pyqtSignal(int, int)        # segment_idx, percent
    segment_done = pyqtSignal(int, str)    # segment_idx, filepath
    segment_failed = pyqtSignal(int, str)  # segment_idx, error_msg
    all_done = pyqtSignal()

    POLL_INTERVAL = 5          # seconds between status checks
    MAX_WAIT = 15 * 60         # give up on a job after 15 minutes

    def __init__(self, jobs):
        super().__init__()
        self.jobs = jobs
        self._is_cancelled = False

    def _headers(self):
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {PIKA_TOKEN}",
            "Content-Type": "application/json"
        }

    def run(self):
        headers = self._headers()

        # 1) Submit every segment so Pika can work on them in parallel
        submitted = []
        for job in self.jobs:
            if self._is_cancelled:
                return
            idx = job['segment']
            try:
                self.progress.emit(idx, 1)
                resp = requests.post(f"{PIKA_API_BASE}/generate",
                                     json=job['payload'], headers=headers, timeout=30)
                print(f"[Pika] generate segment {idx+1} ->", resp.status_code)
                resp.raise_for_status()
                job_id = resp.json().get('job', {}).get('pikaJobId')
                if not job_id:
                    raise ValueError("No job ID returned from Pika")
                submitted.append((idx, job_id))
                time.sleep(1)  # avoid hammering the API
            except Exception as e:
                self.segment_failed.emit(idx, str(e))

        # 2) Poll each job and download the finished video
        for idx, job_id in submitted:
            if self._is_cancelled:
                return
            try:
                video_url = self._wait_for_video(job_id, headers)
                if video_url is None:  # cancelled
                    return
                video_path = self._download_video(idx, video_url)
                self.segment_done.emit(idx, video_path)
            except Exception as e:
                self.segment_failed.emit(idx, str(e))

        if not self._is_cancelled:
            self.all_done.emit()

    def _wait_for_video(self, job_id, headers):
        waited = 0
        while not self._is_cancelled:
            resp = requests.get(f"{PIKA_API_BASE}/jobs/{job_id}", headers=headers, timeout=30)
            resp.raise_for_status()
            video = (resp.json().get('videos') or [{}])[0]
            status = video.get('status')

            if status == "finished":
                return video['resultUrl']
            if status in ("failed", "cancelled"):
                raise RuntimeError(f"Job failed with status: {status}")
            if waited >= self.MAX_WAIT:
                raise TimeoutError("Timed out waiting for Pika to finish")

            time.sleep(self.POLL_INTERVAL)
            waited += self.POLL_INTERVAL
        return None

    def _download_video(self, idx, url):
        try:
            SEGMENT_DIR.mkdir(parents=True, exist_ok=True)
            file_path = SEGMENT_DIR / f"segment_{idx+1}.mp4"

            with requests.get(url, stream=True, timeout=60) as r:
                r.raise_for_status()
                total_size = int(r.headers.get('content-length', 0))
                downloaded = 0

                with open(file_path, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        if self._is_cancelled:
                            raise RuntimeError("Download cancelled")
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size:
                            self.progress.emit(idx, int(downloaded / total_size * 100))

            return str(file_path)

        except Exception as e:
            raise RuntimeError(f"Download failed: {str(e)}") from e

    def cancel(self):
        self._is_cancelled = True


# ========================
# RUN APPLICATION
# ========================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Arial", 10))
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(COMPANY)

    ensure_nltk_data()

    window = MusicVideoApp()
    window.show()
    sys.exit(app.exec())

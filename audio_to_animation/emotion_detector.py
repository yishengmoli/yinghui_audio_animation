import numpy as np
from .constants import EMOTION_TYPES, EMOTION_KEYWORDS, EMOTION_INTENSITY_MODIFIERS

try:
    import librosa
    HAS_LIBROSA = True
except ImportError:
    HAS_LIBROSA = False


class EmotionDetector:
    def __init__(self):
        self.librosa_available = HAS_LIBROSA
        self.prev_emotions = None
        self.smoothing_factor = 0.7
        self.text_emotion_cache = {}
    
    def analyze_emotion(self, audio_path: str) -> dict:
        emotions = {emo: 0.0 for emo in EMOTION_TYPES}
        emotions['neutral'] = 1.0
        
        if not self.librosa_available:
            return emotions
        
        try:
            import librosa
            
            y, sr = librosa.load(audio_path, sr=16000, mono=True)
            
            if len(y) == 0:
                return emotions
            
            features = self._extract_audio_features(y, sr)
            emotions = self._classify_emotion_from_features(features)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
        
        return emotions
    
    def _extract_audio_features(self, y, sr):
        features = {}
        
        try:
            import librosa
            
            rms = librosa.feature.rms(y=y)[0]
            features['energy_mean'] = float(np.mean(rms))
            features['energy_std'] = float(np.std(rms))
            features['energy_max'] = float(np.max(rms))
            
            pitches, magnitudes = librosa.piptrack(y=y, sr=sr, fmin=75, fmax=600)
            pitch_values = pitches[magnitudes > 0.1]
            
            if len(pitch_values) > 0:
                features['pitch_mean'] = float(np.mean(pitch_values))
                features['pitch_std'] = float(np.std(pitch_values))
                features['pitch_range'] = float(np.max(pitch_values) - np.min(pitch_values))
                features['pitch_median'] = float(np.median(pitch_values))
            else:
                features['pitch_mean'] = 150.0
                features['pitch_std'] = 20.0
                features['pitch_range'] = 50.0
                features['pitch_median'] = 150.0
            
            zcr = librosa.feature.zero_crossing_rate(y)[0]
            features['zcr_mean'] = float(np.mean(zcr))
            features['zcr_std'] = float(np.std(zcr))
            
            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            features['spectral_centroid_mean'] = float(np.mean(spectral_centroid))
            
            spectral_bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
            features['spectral_bandwidth_mean'] = float(np.mean(spectral_bandwidth))
            
            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
            features['spectral_rolloff_mean'] = float(np.mean(spectral_rolloff))
            
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            features['mfcc_mean'] = [float(np.mean(m)) for m in mfccs]
            features['mfcc_std'] = [float(np.std(m)) for m in mfccs]
            
            onset_env = librosa.onset.onset_strength(y=y, sr=sr)
            tempo = librosa.beat.tempo(onset_envelope=onset_env, sr=sr)
            features['tempo'] = float(tempo[0]) if len(tempo) > 0 else 120.0
            
            features['duration'] = float(len(y) / sr)
            
            energy_changes = np.diff(rms)
            features['energy_change_rate'] = float(np.sum(np.abs(energy_changes) > 0.01) / len(energy_changes)) if len(energy_changes) > 0 else 0.0
            
        except Exception as e:
            import traceback
            traceback.print_exc()
        
        return features
    
    def _classify_emotion_from_features(self, features: dict) -> dict:
        emotions = {emo: 0.0 for emo in EMOTION_TYPES}
        
        energy = features.get('energy_mean', 0.0)
        energy_std = features.get('energy_std', 0.0)
        pitch_mean = features.get('pitch_mean', 150.0)
        pitch_std = features.get('pitch_std', 20.0)
        pitch_range = features.get('pitch_range', 50.0)
        zcr = features.get('zcr_mean', 0.05)
        spectral_centroid = features.get('spectral_centroid_mean', 2000.0)
        tempo = features.get('tempo', 120.0)
        energy_change_rate = features.get('energy_change_rate', 0.0)
        
        if energy > 0.08 and pitch_mean > 200 and pitch_std > 40:
            emotions['happy'] = 0.5
            emotions['happy'] += min(0.3, energy * 2)
            emotions['happy'] += min(0.2, pitch_std / 100)
        
        if energy < 0.03 and pitch_mean < 150 and pitch_std < 30:
            emotions['sad'] = 0.5
            emotions['sad'] += max(0, 0.3 - energy * 5)
            emotions['sad'] += max(0, 0.2 - pitch_std / 100)
        
        if energy > 0.1 and pitch_mean > 180 and energy_std > 0.03:
            emotions['angry'] = 0.4
            emotions['angry'] += min(0.3, energy * 2)
            emotions['angry'] += min(0.2, energy_std * 5)
        
        if pitch_range > 100 and energy_change_rate > 0.3:
            emotions['surprised'] = 0.4
            emotions['surprised'] += min(0.3, pitch_range / 200)
            emotions['surprised'] += min(0.2, energy_change_rate)
        
        if pitch_mean > 200 and energy < 0.05 and pitch_std > 30:
            emotions['fear'] = 0.3
            emotions['fear'] += min(0.2, pitch_mean / 300)
            emotions['fear'] += max(0, 0.2 - energy * 3)
        
        total = sum(emotions.values())
        if total > 0:
            for key in emotions:
                emotions[key] = min(1.0, emotions[key] / total)
        else:
            emotions['neutral'] = 1.0
        
        return emotions
    
    def get_emotion_per_frame(self, audio_path: str, fps: float = 30.0) -> list:
        emotion_list = []
        
        if not self.librosa_available:
            return emotion_list
        
        try:
            import librosa
            
            y, sr = librosa.load(audio_path, sr=16000, mono=True)
            duration = len(y) / sr
            num_frames = int(duration * fps)
            
            samples_per_frame = int(sr / fps)
            
            self.prev_emotions = None
            
            for i in range(num_frames):
                start_sample = i * samples_per_frame
                end_sample = min((i + 1) * samples_per_frame, len(y))
                
                frame_audio = y[start_sample:end_sample]
                
                if len(frame_audio) > 0:
                    emotions = self._analyze_frame_emotion_advanced(frame_audio, sr, i, fps)
                else:
                    emotions = {emotion: 0.0 for emotion in EMOTION_TYPES}
                    emotions['neutral'] = 1.0
                
                emotion_list.append(emotions)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
        
        return emotion_list
    
    def _analyze_frame_emotion_advanced(self, frame_audio, sr, frame_idx, fps):
        emotions = {emo: 0.0 for emo in EMOTION_TYPES}
        
        if len(frame_audio) == 0:
            emotions['neutral'] = 1.0
            return emotions
        
        try:
            import librosa
            
            energy = float(np.mean(np.square(frame_audio)))
            rms = float(np.mean(librosa.feature.rms(y=frame_audio)))
            
            pitches, magnitudes = librosa.piptrack(y=frame_audio, sr=sr, fmin=75, fmax=600)
            pitch_values = pitches[magnitudes > 0.1]
            pitch_mean = float(np.mean(pitch_values)) if len(pitch_values) > 0 else 150.0
            
            zcr = float(np.mean(librosa.feature.zero_crossing_rate(frame_audio)))
            
            if energy > 0.05:
                if pitch_mean > 200:
                    emotions['happy'] = 0.25
                    emotions['surprised'] = 0.15
                elif pitch_mean < 120:
                    emotions['sad'] = 0.2
                    emotions['angry'] = 0.15
                else:
                    emotions['neutral'] = 0.4
                
                if zcr > 0.1:
                    emotions['happy'] += 0.1
                    emotions['surprised'] += 0.05
            else:
                if pitch_mean < 150:
                    emotions['sad'] = 0.3
                emotions['neutral'] = 0.5
            
            if self.prev_emotions is not None:
                for emo in emotions:
                    emotions[emo] = (emotions[emo] * (1 - self.smoothing_factor) + 
                                    self.prev_emotions.get(emo, 0) * self.smoothing_factor)
            
            self.prev_emotions = emotions.copy()
            
            total = sum(emotions.values())
            if total > 0:
                for key in emotions:
                    emotions[key] = min(1.0, emotions[key] / total)
            
        except Exception as e:
            emotions['neutral'] = 1.0
        
        return emotions
    
    def analyze_text_emotion(self, text: str) -> dict:
        if not text or not text.strip():
            return {emo: 0.0 for emo in EMOTION_TYPES}
        
        if text in self.text_emotion_cache:
            return self.text_emotion_cache[text].copy()
        
        emotions = {emo: 0.0 for emo in EMOTION_TYPES}
        
        text_lower = text.lower()
        
        for emotion, keywords in EMOTION_KEYWORDS.items():
            if emotion == 'question':
                continue
            
            for keyword in keywords:
                if keyword in text:
                    emotions[emotion] += 0.15
        
        for modifier in EMOTION_INTENSITY_MODIFIERS.get('very', []):
            if modifier in text:
                for emo in emotions:
                    if emotions[emo] > 0:
                        emotions[emo] *= 1.5
                break
        
        for modifier in EMOTION_INTENSITY_MODIFIERS.get('slightly', []):
            if modifier in text:
                for emo in emotions:
                    if emotions[emo] > 0:
                        emotions[emo] *= 0.6
                break
        
        has_question = False
        for keyword in EMOTION_KEYWORDS.get('question', []):
            if keyword in text:
                has_question = True
                break
        
        if has_question:
            emotions['surprised'] = max(emotions.get('surprised', 0), 0.2)
        
        total = sum(emotions.values())
        if total > 0:
            for key in emotions:
                emotions[key] = min(1.0, emotions[key] / total)
        else:
            emotions['neutral'] = 1.0
        
        self.text_emotion_cache[text] = emotions.copy()
        
        return emotions
    
    def combine_emotions(self, audio_emotions: dict, text_emotions: dict, 
                         audio_weight: float = 0.6, text_weight: float = 0.4) -> dict:
        combined = {}
        
        for emo in EMOTION_TYPES:
            audio_val = audio_emotions.get(emo, 0.0)
            text_val = text_emotions.get(emo, 0.0)
            combined[emo] = audio_val * audio_weight + text_val * text_weight
        
        total = sum(combined.values())
        if total > 0:
            for key in combined:
                combined[key] = min(1.0, combined[key] / total)
        
        return combined
    
    def get_overall_emotion(self, audio_path: str, text: str = None) -> dict:
        audio_emotions = self.analyze_emotion(audio_path)
        
        if text and text.strip():
            text_emotions = self.analyze_text_emotion(text)
            return self.combine_emotions(audio_emotions, text_emotions)
        
        return audio_emotions
    
    def reset_state(self):
        self.prev_emotions = None
        self.text_emotion_cache.clear()

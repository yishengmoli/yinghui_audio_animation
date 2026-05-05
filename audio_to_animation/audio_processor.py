import os

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    np = None

try:
    import librosa
    HAS_LIBROSA = True
except ImportError:
    HAS_LIBROSA = False
    librosa = None

try:
    import soundfile as sf
    HAS_SOUNDFILE = True
except ImportError:
    HAS_SOUNDFILE = False
    sf = None

from .constants import (
    DEFAULT_SAMPLE_RATE,
    SUPPORTED_AUDIO_FORMATS
)


class AudioProcessor:
    def __init__(self):
        self.audio_data = None
        self.sample_rate = DEFAULT_SAMPLE_RATE
        self.duration = 0.0
        self.filepath = None
        
    def load_audio(self, filepath: str) -> bool:
        if not HAS_LIBROSA and not HAS_SOUNDFILE:
            return False
            
        if not os.path.exists(filepath):
            return False
            
        self.filepath = filepath
        
        try:
            if HAS_LIBROSA:
                self.audio_data, self.sample_rate = librosa.load(
                    filepath, 
                    sr=DEFAULT_SAMPLE_RATE,
                    mono=True
                )
            elif HAS_SOUNDFILE:
                self.audio_data, self.sample_rate = sf.read(filepath)
                if len(self.audio_data.shape) > 1:
                    self.audio_data = self.audio_data.mean(axis=1)
                    
            if self.audio_data is not None:
                self.duration = len(self.audio_data) / self.sample_rate
                return True
                
        except Exception as e:
            return False
            
        return False
        
    def get_audio_info(self) -> dict:
        return {
            'duration': self.duration,
            'sample_rate': self.sample_rate,
            'filepath': self.filepath
        }
        
    def get_frame_data(self, fps: float = 30.0) -> list:
        if self.audio_data is None or not HAS_NUMPY:
            return []
            
        total_frames = int(self.duration * fps)
        frames = []
        
        for i in range(total_frames):
            start_sample = int(i * self.sample_rate / fps)
            end_sample = int((i + 1) * self.sample_rate / fps)
            
            # 处理最后一帧可能超出范围的情况
            if end_sample > len(self.audio_data):
                end_sample = len(self.audio_data)
            
            frame_data = self.audio_data[start_sample:end_sample]
            energy = float(np.mean(np.abs(frame_data))) if len(frame_data) > 0 else 0.0
            
            frames.append({
                'frame': i + 1,
                'energy': energy,
                'start_time': i / fps,
                'end_time': (i + 1) / fps,
                'time': i / fps  # 添加time字段，与动画生成器期望的格式一致
            })
            
        return frames
        
    def get_energy_per_frame(self, fps: float = 30.0) -> list:
        frame_data = self.get_frame_data(fps)
        return [frame['energy'] for frame in frame_data]

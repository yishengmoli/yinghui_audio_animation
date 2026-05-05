from .constants import EMOTION_TYPES, EMOTION_TO_BLENDSHAPES


class EmotionMapper:
    def __init__(self):
        self.emotion_map = EMOTION_TO_BLENDSHAPES
    
    def get_blendshapes_for_emotion(self, emotion: str, intensity: float = 1.0) -> dict:
        if emotion not in self.emotion_map:
            return {}
        
        blendshapes = self.emotion_map[emotion].copy()
        
        intensity = max(0.0, min(1.0, intensity))
        
        for key in blendshapes:
            blendshapes[key] *= intensity
        
        return blendshapes
    
    def blend_emotions(self, emotions: dict) -> dict:
        result = {}
        
        total_weight = sum(emotions.values())
        if total_weight <= 0:
            return {}
        
        normalized_emotions = {}
        for emotion, weight in emotions.items():
            normalized_emotions[emotion] = weight / total_weight
        
        for emotion, weight in normalized_emotions.items():
            if emotion in self.emotion_map:
                emotion_blendshapes = self.get_blendshapes_for_emotion(emotion, weight)
                
                for key, value in emotion_blendshapes.items():
                    if key in result:
                        result[key] = max(result[key], value)
                    else:
                        result[key] = value
        
        return result
    
    def smooth_emotions(self, emotion_list: list, window_size: int = 5) -> list:
        if len(emotion_list) <= window_size:
            return emotion_list
        
        smoothed = []
        half_window = window_size // 2
        
        for i in range(len(emotion_list)):
            start_idx = max(0, i - half_window)
            end_idx = min(len(emotion_list), i + half_window + 1)
            
            window_emotions = emotion_list[start_idx:end_idx]
            
            avg_emotions = {}
            for emotion in EMOTION_TYPES:
                total = 0.0
                for frame_data in window_emotions:
                    emotions = frame_data.get('emotions', {})
                    total += emotions.get(emotion, 0.0)
                avg_emotions[emotion] = total / len(window_emotions)
            
            smoothed_frame = emotion_list[i].copy()
            smoothed_frame['emotions'] = avg_emotions
            smoothed.append(smoothed_frame)
        
        return smoothed
    
    def get_dominant_emotion(self, emotions: dict) -> tuple:
        if not emotions:
            return 'neutral', 0.0
        
        dominant = max(emotions, key=emotions.get)
        intensity = emotions.get(dominant, 0.0)
        
        return dominant, intensity
    
    def mix_with_neutral(self, emotion_blendshapes: dict, neutral_ratio: float = 0.3) -> dict:
        result = emotion_blendshapes.copy()
        
        for key in result:
            result[key] = result[key] * (1 - neutral_ratio)
        
        return result

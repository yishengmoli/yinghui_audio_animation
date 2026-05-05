from .constants import CHINESE_PHONEMES


PHONEME_TO_BLENDSHAPES = {
    'a': {'jawOpen': 0.8, 'mouthAah': 1.0, 'mouthUpperUpLeft': 0.2, 'mouthUpperUpRight': 0.2},
    'o': {'jawOpen': 0.6, 'mouthOh': 1.0, 'mouthPucker': 0.3},
    'e': {'jawOpen': 0.5, 'mouthEe': 1.0, 'mouthStretchLeft': 0.2, 'mouthStretchRight': 0.2},
    'i': {'jawOpen': 0.3, 'mouthEe': 0.8, 'mouthStretchLeft': 0.3, 'mouthStretchRight': 0.3},
    'u': {'jawOpen': 0.3, 'mouthOoh': 1.0, 'mouthPucker': 0.5},
    'v': {'jawOpen': 0.3, 'mouthOoh': 0.8, 'mouthPucker': 0.6},
    'ai': {'jawOpen': 0.7, 'mouthAah': 0.6, 'mouthEe': 0.4},
    'ei': {'jawOpen': 0.5, 'mouthEe': 0.8, 'mouthAah': 0.2},
    'ao': {'jawOpen': 0.7, 'mouthAah': 0.5, 'mouthOh': 0.5},
    'ou': {'jawOpen': 0.4, 'mouthOh': 0.6, 'mouthOoh': 0.4},
    'an': {'jawOpen': 0.7, 'mouthAah': 0.7, 'mouthClose': 0.1},
    'en': {'jawOpen': 0.5, 'mouthEe': 0.5, 'mouthClose': 0.1},
    'ang': {'jawOpen': 0.8, 'mouthAah': 0.8, 'jawOpen': 0.8},
    'eng': {'jawOpen': 0.6, 'mouthEe': 0.4, 'jawOpen': 0.6},
    'ong': {'jawOpen': 0.6, 'mouthOh': 0.5, 'mouthOoh': 0.3},
    'b': {'mouthPress': 1.0, 'jawOpen': 0.0, 'mouthFunnel': 0.2},
    'p': {'mouthPress': 1.0, 'jawOpen': 0.0, 'mouthFunnel': 0.3},
    'm': {'mouthPress': 1.0, 'jawOpen': 0.0, 'mouthFunnel': 0.1},
    'f': {'mouthUpperUpLeft': 0.5, 'mouthUpperUpRight': 0.5, 'mouthLowerDownLeft': 0.3, 'mouthLowerDownRight': 0.3},
    'd': {'jawOpen': 0.2, 'mouthClose': 0.5, 'tongueOut': 0.2},
    't': {'jawOpen': 0.2, 'mouthClose': 0.6, 'tongueOut': 0.3},
    'n': {'jawOpen': 0.2, 'mouthClose': 0.3, 'tongueOut': 0.1},
    'l': {'jawOpen': 0.3, 'mouthStretchLeft': 0.2, 'mouthStretchRight': 0.2, 'tongueOut': 0.2},
    'g': {'jawOpen': 0.3, 'mouthClose': 0.3, 'mouthAah': 0.2},
    'k': {'jawOpen': 0.3, 'mouthClose': 0.4, 'mouthAah': 0.2},
    'h': {'jawOpen': 0.4, 'mouthAah': 0.3},
    'j': {'jawOpen': 0.3, 'mouthEe': 0.5, 'mouthClose': 0.2},
    'q': {'jawOpen': 0.3, 'mouthEe': 0.6, 'mouthClose': 0.3},
    'x': {'jawOpen': 0.3, 'mouthEe': 0.4, 'mouthClose': 0.2},
    'zh': {'jawOpen': 0.3, 'mouthPucker': 0.3, 'mouthClose': 0.2},
    'ch': {'jawOpen': 0.3, 'mouthPucker': 0.4, 'mouthClose': 0.3},
    'sh': {'jawOpen': 0.3, 'mouthPucker': 0.3, 'mouthClose': 0.2},
    'r': {'jawOpen': 0.3, 'mouthPucker': 0.2, 'tongueOut': 0.3},
    'z': {'jawOpen': 0.2, 'mouthClose': 0.4, 'mouthStretchLeft': 0.1, 'mouthStretchRight': 0.1},
    'c': {'jawOpen': 0.2, 'mouthClose': 0.5, 'mouthStretchLeft': 0.1, 'mouthStretchRight': 0.1},
    's': {'jawOpen': 0.2, 'mouthClose': 0.3, 'mouthStretchLeft': 0.2, 'mouthStretchRight': 0.2},
    'ia': {'jawOpen': 0.6, 'mouthEe': 0.4, 'mouthAah': 0.6},
    'ie': {'jawOpen': 0.5, 'mouthEe': 0.7, 'mouthAah': 0.3},
    'iao': {'jawOpen': 0.6, 'mouthEe': 0.3, 'mouthOh': 0.5, 'mouthAah': 0.3},
    'iou': {'jawOpen': 0.4, 'mouthEe': 0.3, 'mouthOoh': 0.5, 'mouthOh': 0.3},
    'ian': {'jawOpen': 0.6, 'mouthEe': 0.4, 'mouthAah': 0.4},
    'in': {'jawOpen': 0.4, 'mouthEe': 0.6, 'mouthClose': 0.1},
    'iang': {'jawOpen': 0.7, 'mouthEe': 0.3, 'mouthAah': 0.6},
    'ing': {'jawOpen': 0.5, 'mouthEe': 0.5, 'jawOpen': 0.5},
    'ua': {'jawOpen': 0.7, 'mouthOoh': 0.3, 'mouthAah': 0.7},
    'uo': {'jawOpen': 0.5, 'mouthOoh': 0.3, 'mouthOh': 0.7},
    'uai': {'jawOpen': 0.6, 'mouthOoh': 0.2, 'mouthAah': 0.5, 'mouthEe': 0.3},
    'uei': {'jawOpen': 0.4, 'mouthOoh': 0.2, 'mouthEe': 0.6},
    'uan': {'jawOpen': 0.6, 'mouthOoh': 0.2, 'mouthAah': 0.5},
    'uen': {'jawOpen': 0.4, 'mouthOoh': 0.2, 'mouthClose': 0.2},
    'uang': {'jawOpen': 0.7, 'mouthOoh': 0.2, 'mouthAah': 0.6},
    'ueng': {'jawOpen': 0.5, 'mouthOoh': 0.2, 'jawOpen': 0.5},
    've': {'jawOpen': 0.4, 'mouthOoh': 0.6, 'mouthEe': 0.4},
    'van': {'jawOpen': 0.5, 'mouthOoh': 0.5, 'mouthAah': 0.3},
    'vn': {'jawOpen': 0.3, 'mouthOoh': 0.5, 'mouthClose': 0.2}
}


class PhonemeMapper:
    def __init__(self):
        self.blendshape_map = PHONEME_TO_BLENDSHAPES
    
    def get_blendshapes_for_phoneme(self, phoneme: str) -> dict:
        phoneme_lower = phoneme.lower()
        
        if phoneme_lower in self.blendshape_map:
            return self.blendshape_map[phoneme_lower].copy()
        
        if len(phoneme_lower) >= 2:
            for i in range(min(3, len(phoneme_lower)), 0, -1):
                sub_phoneme = phoneme_lower[:i]
                if sub_phoneme in self.blendshape_map:
                    return self.blendshape_map[sub_phoneme].copy()
        
        return {'jawOpen': 0.1}
    
    def interpolate_phonemes(self, blendshapes1: dict, blendshapes2: dict, t: float) -> dict:
        result = {}
        all_keys = set(blendshapes1.keys()).union(set(blendshapes2.keys()))
        
        for key in all_keys:
            v1 = blendshapes1.get(key, 0.0)
            v2 = blendshapes2.get(key, 0.0)
            result[key] = v1 * (1 - t) + v2 * t
        
        return result
    
    def get_blendshapes_for_frame(self, phonemes: list, current_time: float, fps: float = 30.0) -> dict:
        if not phonemes:
            return {}
        
        active_phonemes = []
        for phoneme in phonemes:
            start = phoneme.get('start', 0.0)
            end = phoneme.get('end', 0.0)
            if start <= current_time <= end:
                active_phonemes.append(phoneme)
        
        if not active_phonemes:
            return {}
        
        result = {}
        weight_sum = 0.0
        
        for phoneme in active_phonemes:
            start = phoneme.get('start', 0.0)
            end = phoneme.get('end', 0.0)
            duration = end - start
            if duration <= 0:
                continue
            
            center = (start + end) / 2
            distance = abs(current_time - center)
            weight = max(0.0, 1.0 - (distance / (duration / 2)))
            
            blendshapes = self.get_blendshapes_for_phoneme(phoneme.get('word', ''))
            
            for key, value in blendshapes.items():
                if key in result:
                    result[key] += value * weight
                else:
                    result[key] = value * weight
            
            weight_sum += weight
        
        if weight_sum > 0:
            for key in result:
                result[key] = min(1.0, max(0.0, result[key] / weight_sum))
        
        return result

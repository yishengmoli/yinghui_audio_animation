import os
import json
from pathlib import Path
from .bcut_asr import BcutASR
from .constants import INITIAL_DURATION_FACTORS, DEFAULT_INITIAL_DURATION

try:
    from ..deps_audio.pypinyin import pinyin, Style
    HAS_PYPINYIN = True
except ImportError:
    HAS_PYPINYIN = False


class SpeechAnalyzer:
    def __init__(self):
        self.bcut_asr = BcutASR()
        self.transcription_result = None
        self.phonemes = []
        self.recognized_text = ""
    
    def transcribe_audio(self, audio_path: str, callback=None) -> dict:
        try:
            self.bcut_asr.recognize(audio_path=audio_path, callback=callback)
            
            task_resp = self.bcut_asr._query_result()
            if not task_resp:
                return {'text': '', 'words': [], 'chars': []}
            
            results = self.bcut_asr._parse_results(task_resp)
            self.recognized_text = self.bcut_asr.get_text(results)
            words = self.bcut_asr.get_words_with_timestamps(results)
            chars = self.bcut_asr.get_chars_with_timestamps(task_resp)
            
            self.transcription_result = {
                'text': self.recognized_text,
                'words': words,
                'chars': chars
            }
            
            self._extract_phonemes_from_chars(chars)
            
            return self.transcription_result
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return {'text': '', 'words': [], 'chars': []}
    
    def transcribe_from_text(self, text: str):
        self.recognized_text = text
        self.phonemes = []
        
        words = [{'word': text, 'start': 0.0, 'end': 1.0, 'conf': 1.0}]
        self._extract_phonemes(words)
        
        self.transcription_result = {
            'text': text,
            'words': words
        }
        
        return self.transcription_result
    
    def _get_initial_duration_factor(self, initial: str) -> float:
        if not initial:
            return DEFAULT_INITIAL_DURATION
        return INITIAL_DURATION_FACTORS.get(initial, DEFAULT_INITIAL_DURATION)
    
    def _calculate_phoneme_timing(self, char_duration: float, initial: str = None):
        initial_factor = self._get_initial_duration_factor(initial)
        initial_duration = char_duration * initial_factor
        overlap = char_duration * 0.12
        return initial_duration, overlap
    
    def _extract_phonemes(self, words: list):
        self.phonemes = []
        
        for word in words:
            word_text = word.get('word', '').strip()
            if not word_text:
                continue
            
            start_time = word.get('start', 0.0)
            end_time = word.get('end', 0.0)
            
            char_count = len(word_text)
            if char_count == 0:
                continue
            
            duration = end_time - start_time
            char_duration = duration / char_count if char_count > 0 else 0.1
            
            for idx, char in enumerate(word_text):
                if not char.strip():
                    continue
                
                pinyin_str = self._get_pinyin(char)
                initial = self._get_initial(pinyin_str)
                final = self._get_final(pinyin_str)
                
                char_start = start_time + idx * char_duration
                char_end = char_start + char_duration
                
                initial_duration, overlap = self._calculate_phoneme_timing(char_duration, initial)
                
                if initial:
                    self.phonemes.append({
                        'word': char,
                        'pinyin': pinyin_str,
                        'initial': initial,
                        'final': None,
                        'start': char_start,
                        'end': char_start + initial_duration + overlap,
                        'confidence': word.get('conf', 1.0)
                    })
                
                self.phonemes.append({
                    'word': char,
                    'pinyin': pinyin_str,
                    'initial': None,
                    'final': final,
                    'start': char_start + initial_duration - overlap if initial else char_start,
                    'end': char_end,
                    'confidence': word.get('conf', 1.0)
                })
    
    def _extract_phonemes_from_chars(self, chars: list):
        self.phonemes = []
        
        NUMBER_TO_PINYIN = {
            '0': 'ling', '1': 'yi', '2': 'er', '3': 'san', '4': 'si',
            '5': 'wu', '6': 'liu', '7': 'qi', '8': 'ba', '9': 'jiu',
            '.': 'dian'
        }
        
        for char_info in chars:
            char = char_info.get('char', '').strip()
            if not char:
                continue
            
            start_time = char_info.get('start', 0.0)
            end_time = char_info.get('end', 0.0)
            
            if end_time <= start_time:
                continue
            
            if char in ',;:!?，；：！？、':
                continue
            
            char_duration = end_time - start_time
            
            if char in NUMBER_TO_PINYIN:
                pinyin_str = NUMBER_TO_PINYIN[char]
            else:
                pinyin_str = self._get_pinyin(char)
            
            initial = self._get_initial(pinyin_str)
            final = self._get_final(pinyin_str)
            
            initial_duration, overlap = self._calculate_phoneme_timing(char_duration, initial)
            
            if initial:
                self.phonemes.append({
                    'word': char,
                    'pinyin': pinyin_str,
                    'initial': initial,
                    'final': None,
                    'start': start_time,
                    'end': start_time + initial_duration + overlap,
                    'confidence': char_info.get('conf', 1.0)
                })
            
            self.phonemes.append({
                'word': char,
                'pinyin': pinyin_str,
                'initial': None,
                'final': final,
                'start': start_time + initial_duration - overlap if initial else start_time,
                'end': end_time,
                'confidence': char_info.get('conf', 1.0)
            })
    
    def _get_pinyin(self, char: str) -> str:
        if HAS_PYPINYIN:
            try:
                py_result = pinyin(char, style=Style.NORMAL)
                return py_result[0][0] if py_result and py_result[0] else 'a'
            except Exception as e:
                return 'a'
        return 'a'
    
    def get_phonemes(self) -> list:
        return self.phonemes
    
    def get_phonemes_from_text(self, text: str, transcription_result: dict = None) -> list:
        if not text or not text.strip():
            return self.phonemes
        
        if not transcription_result:
            return self.phonemes
        
        chars = transcription_result.get('chars', [])
        
        if not chars:
            return self.phonemes
        
        asr_text = ''.join([c.get('char', '') for c in chars])
        
        clean_asr = ''.join(c for c in asr_text if not c.isdigit() and c not in '.,;:!?，。；：！？、' and c.strip())
        clean_user = ''.join(c for c in text if not c.isdigit() and c not in '.,;:!?，。；：！？、' and c.strip())
        
        if clean_asr == clean_user:
            self._extract_phonemes_from_chars(chars)
            return self.phonemes
        
        if len(chars) == len(text):
            self._extract_phonemes_from_chars_with_user_text(chars, text)
            return self.phonemes
        
        self.phonemes = []
        
        words = transcription_result.get('words', [])
        if words:
            total_duration = words[-1].get('end', 1.0)
        else:
            total_duration = 1.0
        
        char_count = len(clean_user)
        char_duration = total_duration / char_count if char_count > 0 else 0.1
        
        for idx, char in enumerate(clean_user):
            if not char.strip():
                continue
            
            pinyin_str = self._get_pinyin(char)
            initial = self._get_initial(pinyin_str)
            final = self._get_final(pinyin_str)
            
            char_start = idx * char_duration
            char_end = char_start + char_duration
            
            initial_duration, overlap = self._calculate_phoneme_timing(char_duration, initial)
            
            if initial:
                self.phonemes.append({
                    'word': char,
                    'pinyin': pinyin_str,
                    'initial': initial,
                    'final': None,
                    'start': char_start,
                    'end': char_start + initial_duration + overlap,
                    'confidence': 1.0
                })
            
            self.phonemes.append({
                'word': char,
                'pinyin': pinyin_str,
                'initial': None,
                'final': final,
                'start': char_start + initial_duration - overlap if initial else char_start,
                'end': char_end,
                'confidence': 1.0
            })
        
        return self.phonemes
    
    def _extract_phonemes_from_chars_with_user_text(self, chars: list, user_text: str):
        self.phonemes = []
        
        NUMBER_TO_PINYIN = {
            '0': 'ling', '1': 'yi', '2': 'er', '3': 'san', '4': 'si',
            '5': 'wu', '6': 'liu', '7': 'qi', '8': 'ba', '9': 'jiu',
            '.': 'dian'
        }
        
        for i, char_info in enumerate(chars):
            asr_char = char_info.get('char', '')
            
            if i < len(user_text):
                user_char = user_text[i]
            else:
                user_char = asr_char
            
            start_time = char_info.get('start', 0.0)
            end_time = char_info.get('end', 0.0)
            
            if end_time <= start_time:
                continue
            
            if user_char == '.':
                pass
            elif user_char.isdigit() or user_char in ',;:!?，；：！？、' or not user_char.strip():
                continue
            
            char_duration = end_time - start_time
            
            if user_char in NUMBER_TO_PINYIN:
                pinyin_str = NUMBER_TO_PINYIN[user_char]
            else:
                pinyin_str = self._get_pinyin(user_char)
            
            initial = self._get_initial(pinyin_str)
            final = self._get_final(pinyin_str)
            
            initial_duration, overlap = self._calculate_phoneme_timing(char_duration, initial)
            
            if initial:
                self.phonemes.append({
                    'word': user_char,
                    'pinyin': pinyin_str,
                    'initial': initial,
                    'final': None,
                    'start': start_time,
                    'end': start_time + initial_duration + overlap,
                    'confidence': char_info.get('conf', 1.0)
                })
            
            self.phonemes.append({
                'word': user_char,
                'pinyin': pinyin_str,
                'initial': None,
                'final': final,
                'start': start_time + initial_duration - overlap if initial else start_time,
                'end': end_time,
                'confidence': char_info.get('conf', 1.0)
            })
    
    def _get_initial(self, pinyin: str) -> str:
        if not pinyin:
            return None
        initials = ['zh', 'ch', 'sh', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 
                    'g', 'k', 'h', 'j', 'q', 'x', 'r', 'z', 'c', 's', 'w', 'y']
        for init in initials:
            if pinyin.startswith(init):
                return init
        return None
    
    def _get_final(self, pinyin: str) -> str:
        if not pinyin:
            return 'a'
        finals = ['iang', 'uang', 'iong', 'uai', 'uei', 'iao', 'iou',
                  'ia', 'ua', 'uo', 'ie', 've', 'ei', 'ui', 'ao', 'ou', 'iu', 
                  'an', 'en', 'in', 'un', 'ang', 'eng', 'ing', 'ong',
                  'ian', 'uan', 'van', 'ai', 'a', 'o', 'e', 'i', 'u', 'v', 'er']
        for final in finals:
            if pinyin.endswith(final):
                return final
        if len(pinyin) > 0:
            ch = pinyin[-1]
            if ch in 'aeiou':
                return ch
        return 'a'
    
    def get_recognized_text(self) -> str:
        return self.recognized_text
    
    def get_speech_rate(self) -> float:
        if not self.phonemes:
            return 0.0
        
        if len(self.phonemes) < 2:
            return 0.0
        
        total_duration = self.phonemes[-1]['end'] - self.phonemes[0]['start']
        if total_duration <= 0:
            return 0.0
        
        return len(self.phonemes) / total_duration
    
    def get_sentence_segments(self) -> list:
        if not self.phonemes:
            return []
        
        segments = []
        current_segment = {
            'start': self.phonemes[0]['start'],
            'phonemes': [],
            'text': ''
        }
        
        for phoneme in self.phonemes:
            current_segment['phonemes'].append(phoneme)
            current_segment['text'] += phoneme.get('word', '')
            
            if phoneme.get('word', '') in '，。！？、;:':
                current_segment['end'] = phoneme['end']
                segments.append(current_segment)
                current_segment = {
                    'start': phoneme['end'],
                    'phonemes': [],
                    'text': ''
                }
        
        if current_segment['phonemes']:
            current_segment['end'] = self.phonemes[-1]['end']
            segments.append(current_segment)
        
        return segments

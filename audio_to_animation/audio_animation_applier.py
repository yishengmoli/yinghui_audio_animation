import os
import bpy
import numpy as np
from pathlib import Path

from . import audio_processor
from . import speech_analyzer
from . import emotion_detector
from .constants import (
    DEFAULT_FPS, EMOTION_TYPES, EMOTION_TO_BLENDSHAPES,
    INITIAL_GROUPS, INITIAL_GROUP_TO_VISEME, FINAL_TO_VISEME,
    COARTICULATION_RULES, MICRO_EXPRESSION_PARAMS,
    BLINK_PARAMS, EYE_MOVEMENT_PARAMS, VISEME_BLEND_SPEEDS
)
from ..animation.arkit_csv_importer import ARKitCSVImporter
from ..animation.constants import ARKIT_BLENDSHAPES

_base_animation_backup = {}


def get_backup_key(armature):
    return f"yh_audio_backup_{armature.name}"


def save_base_animation(armature, fcurves_data):
    global _base_animation_backup
    key = get_backup_key(armature)
    _base_animation_backup[key] = fcurves_data


def load_base_animation(armature):
    global _base_animation_backup
    key = get_backup_key(armature)
    return _base_animation_backup.get(key, None)


def has_base_animation(armature):
    global _base_animation_backup
    key = get_backup_key(armature)
    return key in _base_animation_backup


class AudioAnimationApplier:
    def __init__(self):
        self.audio_processor = audio_processor.AudioProcessor()
        self.speech_analyzer = speech_analyzer.SpeechAnalyzer()
        self.emotion_detector = emotion_detector.EmotionDetector()
        
        self.audio_path = None
        self.target_armature = None
        self.start_frame = 1
        self.fps = DEFAULT_FPS
        self.emotion_weights = None
        self.recognized_text = ""
        
        self.state = {
            'prev_blendshapes': {},
            'prev_phoneme': None,
            'blink_timer': 0.0,
            'last_blink_time': 0.0,
            'eye_target_x': 0.0,
            'eye_target_y': 0.0,
            'eye_current_x': 0.0,
            'eye_current_y': 0.0,
            'brow_trend': 0.0,
            'inner_brow': 0.0,
            'pause_counter': 0,
            'sentence_start': True,
            'last_energy_peak': 0.0,
            'emphasis_count': 0,
            'micro_expr_active': None,
            'micro_expr_timer': 0.0,
        }
    
    def _get_action_fcurves(self, action, obj=None, id_type='OBJECT', ensure=False):
        import bpy
        from bpy_extras import anim_utils

        if bpy.app.version >= (4, 4, 0):
            id_type = obj.id_type if obj is not None else id_type
            slot = None
            
            if bpy.app.version >= (5, 0, 0):
                slot = anim_utils.action_get_first_suitable_slot(action, id_type)
            else:
                slot_types = ('UNSPECIFIED', id_type)
                for s in action.slots:
                    if s.target_id_type in slot_types:
                        slot = s
                        break
            
            if not slot:
                return []
            
            channelbag = anim_utils.action_get_channelbag_for_slot(action, slot)
            if not channelbag:
                return []
            
            return channelbag.fcurves
        
        if hasattr(action, 'fcurves'):
            return action.fcurves
        else:
            return []
    
    def _extract_fcurves_data(self, target_armature):
        if not target_armature or not target_armature.animation_data:
            return None
        
        action = target_armature.animation_data.action
        if not action:
            return None
        
        fcurves_data = {}
        fcurves = self._get_action_fcurves(action, obj=target_armature)
        
        for fcurve in fcurves:
            try:
                key = fcurve.data_path
                if key not in fcurves_data:
                    fcurves_data[key] = {}
                
                fcurves_data[key][fcurve.array_index] = []
                for kf in fcurve.keyframe_points:
                    fcurves_data[key][fcurve.array_index].append({
                        'frame': float(kf.co[0]),
                        'value': float(kf.co[1])
                    })
            except Exception as e:
                pass
        
        return fcurves_data
    
    def _apply_fcurves_data(self, target_armature, fcurves_data):
        if not target_armature or not target_armature.animation_data:
            return False
        
        action = target_armature.animation_data.action
        if not action:
            return False
        
        fcurves = self._get_action_fcurves(action, obj=target_armature)
        
        for fcurve in fcurves:
            key = fcurve.data_path
            if key not in fcurves_data:
                continue
            
            if fcurve.array_index not in fcurves_data[key]:
                continue
            
            try:
                backup_data = fcurves_data[key][fcurve.array_index]
                fcurve.keyframe_points.clear()
                
                for data in backup_data:
                    fcurve.keyframe_points.insert(data['frame'], data['value'])
            except Exception as e:
                pass
        
        return True
    
    def set_emotion_weights(self, emotions: dict):
        self.emotion_weights = emotions
    
    def process_audio(self, audio_path: str, target_armature: bpy.types.Object,
                     start_frame: int = 1, fps: float = DEFAULT_FPS, 
                     text: str = None, blink_frequency: float = 1.0, 
                     blink_speed: float = 1.0) -> bool:
        if not os.path.exists(audio_path):
            return False
        
        if target_armature is None or target_armature.type != 'ARMATURE':
            return False
        
        self.audio_path = audio_path
        self.target_armature = target_armature
        self.start_frame = start_frame
        self.fps = fps
        self.blink_frequency = blink_frequency
        self.blink_speed = blink_speed
        
        self._reset_state()
        
        success = True
        
        if not self.audio_processor.load_audio(audio_path):
            success = False
        
        phonemes = []
        try:
            transcription = self.speech_analyzer.transcribe_audio(audio_path)
            self.recognized_text = transcription.get('text', '')
            
            if text and text.strip():
                phonemes = self.speech_analyzer.get_phonemes_from_text(text, transcription)
            else:
                phonemes = self.speech_analyzer.get_phonemes()
        except Exception as e:
            pass
        
        frame_data = self.audio_processor.get_frame_data(fps)
        emotion_per_frame = self.emotion_detector.get_emotion_per_frame(audio_path, fps)
        
        text_emotion = None
        if self.recognized_text:
            text_emotion = self.emotion_detector.analyze_text_emotion(self.recognized_text)
        
        scene = bpy.context.scene
        scene.yh_audio_generating = True
        scene.yh_audio_progress = 0.0
        
        def progress_callback(progress):
            scene.yh_audio_progress = progress
            bpy.context.view_layer.update()
        
        self._apply_animation(frame_data, phonemes, emotion_per_frame, text_emotion, progress_callback)
        
        scene.yh_audio_generating = False
        scene.yh_audio_progress = 1.0
        
        return success
    
    def _reset_state(self):
        self.state = {
            'prev_blendshapes': {},
            'prev_phoneme': None,
            'blink_timer': 0.0,
            'last_blink_time': 0.0,
            'eye_target_x': 0.0,
            'eye_target_y': 0.0,
            'eye_current_x': 0.0,
            'eye_current_y': 0.0,
            'brow_trend': 0.0,
            'inner_brow': 0.0,
            'pause_counter': 0,
            'sentence_start': True,
            'last_energy_peak': 0.0,
            'emphasis_count': 0,
            'micro_expr_active': None,
            'micro_expr_timer': 0.0,
        }
        self.emotion_detector.reset_state()
    
    def _get_initial_group(self, initial: str) -> str:
        if not initial:
            return None
        for group_name, initials in INITIAL_GROUPS.items():
            if initial in initials:
                return group_name
        return None
    
    def _get_phoneme_viseme(self, phoneme, prev_phoneme=None):
        initial = phoneme.get('initial')
        final = phoneme.get('final')
        
        viseme = {}
        
        if initial and initial != 'None':
            group = self._get_initial_group(initial)
            if group and group in INITIAL_GROUP_TO_VISEME:
                viseme = INITIAL_GROUP_TO_VISEME[group].copy()
        
        if final and final != 'None' and final in FINAL_TO_VISEME:
            final_viseme = FINAL_TO_VISEME[final]
            for bs_name, value in final_viseme.items():
                viseme[bs_name] = value
        
        if prev_phoneme and viseme:
            prev_final = prev_phoneme.get('final')
            if prev_final:
                for rule_name, rule in COARTICULATION_RULES.items():
                    if rule['condition'](prev_final, initial):
                        for bs_name, value in rule.get('effect', {}).items():
                            if bs_name in viseme:
                                viseme[bs_name] = viseme[bs_name] * 0.7 + value * 0.3
                            else:
                                viseme[bs_name] = value * 0.3
        
        if not viseme:
            viseme = {'JawOpen': 0.2, 'MouthFunnel': 0.1}
        
        return viseme
    
    def _get_blend_speed(self, bs_name: str, is_attack: bool = True) -> float:
        speeds = VISEME_BLEND_SPEEDS.get(bs_name, VISEME_BLEND_SPEEDS['default'])
        return speeds['attack'] if is_attack else speeds['release']
    
    def _apply_viseme_with_speed(self, blendshapes: dict, viseme: dict, phoneme_progress: float):
        for bs_name, target_value in viseme.items():
            prev_val = self.state['prev_blendshapes'].get(bs_name, 0)
            
            diff = abs(target_value - prev_val)
            if diff < 0.01:
                blendshapes[bs_name] = prev_val
                continue
            
            is_attack = target_value > prev_val
            base_speed = self._get_blend_speed(bs_name, is_attack)
            
            if phoneme_progress < 0.2:
                speed = base_speed * 1.3
            elif phoneme_progress < 0.5:
                speed = base_speed * 1.1
            elif phoneme_progress > 0.8:
                speed = base_speed * 0.7
            else:
                speed = base_speed
            
            blend_factor = min(1.0, speed * (0.4 + phoneme_progress * 0.6))
            
            new_value = prev_val + (target_value - prev_val) * blend_factor
            
            if is_attack:
                new_value = min(target_value, new_value)
            else:
                new_value = max(target_value, new_value)
            
            blendshapes[bs_name] = new_value
    
    def _should_blink(self, current_time: float, energy: float, pause_detected: bool, 
                      is_sentence_start: bool) -> bool:
        params = BLINK_PARAMS
        
        frequency = getattr(self, 'blink_frequency', 1.0)
        
        if pause_detected and energy < 0.1:
            adjusted_prob = params['pause_blink_probability'] * frequency
            if np.random.random() < adjusted_prob:
                return True
        
        if is_sentence_start:
            adjusted_prob = params['sentence_start_blink_probability'] * frequency
            if np.random.random() < adjusted_prob:
                return True
        
        time_since_last = current_time - self.state['last_blink_time']
        base_interval = params['base_interval_seconds']
        variance = params['interval_variance']
        
        adjusted_interval = base_interval / max(0.3, frequency)
        
        if time_since_last > adjusted_interval - variance:
            if np.random.random() < 0.02 * frequency:
                return True
        
        if time_since_last > adjusted_interval + variance:
            return True
        
        return False
    
    def _generate_blink(self, blendshapes: dict, current_time: float):
        params = BLINK_PARAMS
        duration = params['duration_seconds']
        close_ratio = params['close_duration_ratio']
        
        speed = getattr(self, 'blink_speed', 1.0)
        adjusted_duration = duration / max(0.3, speed)
        
        time_since_blink = current_time - self.state['last_blink_time']
        
        if time_since_blink < adjusted_duration:
            progress = time_since_blink / adjusted_duration
            
            if progress < close_ratio:
                blink_value = np.sin(progress / close_ratio * np.pi / 2)
            else:
                blink_value = np.cos((progress - close_ratio) / (1 - close_ratio) * np.pi / 2)
            
            blink_value = min(1.0, blink_value)
            blendshapes['EyeBlinkLeft'] = max(blendshapes.get('EyeBlinkLeft', 0), blink_value)
            blendshapes['EyeBlinkRight'] = max(blendshapes.get('EyeBlinkRight', 0), blink_value)
    
    def _update_eye_movement(self, blendshapes: dict, current_time: float, energy: float, 
                            pause_detected: bool, is_thinking: bool):
        params = EYE_MOVEMENT_PARAMS
        
        if is_thinking or pause_detected:
            if np.random.random() < 0.02:
                self.state['eye_target_x'] = np.random.uniform(-params['max_deviation'], params['max_deviation'])
                self.state['eye_target_y'] = np.random.uniform(-params['max_deviation'] * 0.5, params['max_deviation'] * 0.5)
        else:
            if np.random.random() < params['saccade_frequency'] * 0.1:
                self.state['eye_target_x'] = np.random.uniform(-params['max_deviation'] * 0.5, params['max_deviation'] * 0.5)
                self.state['eye_target_y'] = np.random.uniform(-params['max_deviation'] * 0.3, params['max_deviation'] * 0.3)
        
        jitter_x = np.random.uniform(-params['natural_jitter_amplitude'], params['natural_jitter_amplitude'])
        jitter_y = np.random.uniform(-params['natural_jitter_amplitude'], params['natural_jitter_amplitude'])
        
        self.state['eye_current_x'] += (self.state['eye_target_x'] + jitter_x - self.state['eye_current_x']) * params['base_movement_speed']
        self.state['eye_current_y'] += (self.state['eye_target_y'] + jitter_y - self.state['eye_current_y']) * params['base_movement_speed']
        
        x = self.state['eye_current_x']
        y = self.state['eye_current_y']
        
        blendshapes['EyeLookInLeft'] = max(0.0, min(1.0, -x))
        blendshapes['EyeLookOutLeft'] = max(0.0, min(1.0, x))
        blendshapes['EyeLookUpLeft'] = max(0.0, min(1.0, -y))
        blendshapes['EyeLookDownLeft'] = max(0.0, min(1.0, y))
        blendshapes['EyeLookInRight'] = max(0.0, min(1.0, x))
        blendshapes['EyeLookOutRight'] = max(0.0, min(1.0, -x))
        blendshapes['EyeLookUpRight'] = max(0.0, min(1.0, -y))
        blendshapes['EyeLookDownRight'] = max(0.0, min(1.0, y))
    
    def _apply_micro_expressions(self, blendshapes: dict, energy: float, 
                                 pause_detected: bool, current_time: float):
        params = MICRO_EXPRESSION_PARAMS
        
        if energy > params['speech_effort']['energy_threshold']:
            effort_intensity = min(1.0, (energy - params['speech_effort']['energy_threshold']) * 1.5)
            for bs_name, value in params['speech_effort']['blendshapes'].items():
                current = blendshapes.get(bs_name, 0)
                target = value * effort_intensity
                blendshapes[bs_name] = current * 0.7 + target * 0.3
        
        energy_change = energy - self.state.get('prev_energy', 0)
        if energy_change > 0.12 and energy > 0.35:
            emphasis_intensity = min(1.0, energy_change * 3)
            for bs_name, value in params['emphasis']['blendshapes'].items():
                current = blendshapes.get(bs_name, 0)
                target = value * emphasis_intensity
                blendshapes[bs_name] = max(current, current * 0.5 + target * 0.5)
        
        if pause_detected and self.state['pause_counter'] > 8:
            thinking_intensity = min(0.6, self.state['pause_counter'] * 0.02)
            for bs_name, value in params['thinking']['blendshapes'].items():
                current = blendshapes.get(bs_name, 0)
                target = value * thinking_intensity
                blendshapes[bs_name] = current * 0.85 + target * 0.15
        
        self.state['prev_energy'] = energy
    
    def _apply_emotion(self, blendshapes: dict, emotion_data: dict, text_emotion: dict = None):
        if emotion_data is None:
            return
        
        combined_emotion = emotion_data.copy()
        
        if text_emotion:
            for emo in EMOTION_TYPES:
                audio_val = emotion_data.get(emo, 0)
                text_val = text_emotion.get(emo, 0)
                combined_emotion[emo] = audio_val * 0.6 + text_val * 0.4
        
        dominant_emotion = max(combined_emotion, key=combined_emotion.get)
        intensity = combined_emotion[dominant_emotion]
        
        if intensity > 0.15 and dominant_emotion in EMOTION_TO_BLENDSHAPES:
            emotion_preset = EMOTION_TO_BLENDSHAPES[dominant_emotion]
            for bs_name, value in emotion_preset.items():
                if bs_name in blendshapes:
                    blendshapes[bs_name] = blendshapes[bs_name] * 0.7 + value * intensity * 0.3
                else:
                    blendshapes[bs_name] = value * intensity
        
        if self.emotion_weights:
            for emotion, weight in self.emotion_weights.items():
                if weight > 0 and emotion in EMOTION_TO_BLENDSHAPES:
                    emotion_preset = EMOTION_TO_BLENDSHAPES[emotion]
                    for bs_name, value in emotion_preset.items():
                        if bs_name in blendshapes:
                            blendshapes[bs_name] = max(blendshapes[bs_name], value * weight)
                        else:
                            blendshapes[bs_name] = value * weight
    
    def _apply_animation(self, frame_data: list, phonemes: list, emotion_per_frame: list, 
                        text_emotion: dict, progress_callback=None):
        if self.target_armature is None:
            return
        
        scene = bpy.context.scene
        original_frame = scene.frame_current
        
        total_frames = len(frame_data)
        wm = bpy.context.window_manager
        wm.progress_begin(0, total_frames)
        
        try:
            importer = ARKitCSVImporter()
            importer.set_target_armature(self.target_armature)
            
            animation_timestamps = []
            blendshape_lists = []
            
            phoneme_time_map = []
            for phoneme in phonemes:
                start_time = phoneme.get('start', 0.0)
                end_time = phoneme.get('end', 0.0)
                phoneme_time_map.append((start_time, end_time, phoneme))
            
            for i, frame_info in enumerate(frame_data):
                frame_num = self.start_frame + i
                current_time = frame_info.get('time', i / self.fps)
                
                blendshapes = {}
                
                energy = frame_info.get('energy', 0.0)
                
                pause_detected = energy < 0.05
                if pause_detected:
                    self.state['pause_counter'] += 1
                else:
                    self.state['pause_counter'] = 0
                
                is_sentence_start = i < 15 or (self.state['pause_counter'] > 10 and energy > 0.1)
                
                has_valid_phonemes = len(phoneme_time_map) > 0
                
                if has_valid_phonemes:
                    current_phoneme = None
                    phoneme_progress = 0.0
                    
                    for start, end, phoneme_data in phoneme_time_map:
                        if start <= current_time <= end:
                            current_phoneme = phoneme_data
                            duration = end - start
                            if duration > 0:
                                phoneme_progress = (current_time - start) / duration
                            break
                    
                    if current_phoneme:
                        viseme = self._get_phoneme_viseme(current_phoneme, self.state['prev_phoneme'])
                        self._apply_viseme_with_speed(blendshapes, viseme, phoneme_progress)
                        self.state['prev_phoneme'] = current_phoneme
                    else:
                        if energy > 0.03:
                            target_open = min(0.6, energy * 0.8)
                            prev_open = self.state['prev_blendshapes'].get('JawOpen', 0)
                            blendshapes['JawOpen'] = prev_open * 0.5 + target_open * 0.5
                else:
                    if energy > 0.02:
                        base_open = min(0.5, energy * 0.7)
                        prev_open = self.state['prev_blendshapes'].get('JawOpen', 0)
                        blendshapes['JawOpen'] = prev_open * 0.4 + base_open * 0.6
                
                self._apply_micro_expressions(blendshapes, energy, pause_detected, current_time)
                
                if i < len(emotion_per_frame):
                    emotion_data = emotion_per_frame[i]
                    self._apply_emotion(blendshapes, emotion_data, text_emotion)
                
                is_thinking = pause_detected and self.state['pause_counter'] > 10
                self._update_eye_movement(blendshapes, current_time, energy, pause_detected, is_thinking)
                
                if self._should_blink(current_time, energy, pause_detected, is_sentence_start):
                    self.state['last_blink_time'] = current_time
                
                self._generate_blink(blendshapes, current_time)
                
                target_brow = energy * 0.8
                self.state['brow_trend'] = self.state['brow_trend'] * 0.85 + target_brow * 0.15
                blendshapes['BrowOuterUpLeft'] = max(-1.0, min(1.0, self.state['brow_trend']))
                blendshapes['BrowOuterUpRight'] = max(-1.0, min(1.0, self.state['brow_trend']))
                
                inner_brow_target = (energy - 0.3) * 0.5
                self.state['inner_brow'] = self.state['inner_brow'] * 0.8 + inner_brow_target * 0.2
                blendshapes['BrowInnerUp'] = max(-1.5, min(1.0, self.state['inner_brow']))
                
                for bs_name in blendshapes:
                    if 'Brow' in bs_name or 'NoseSneer' in bs_name:
                        blendshapes[bs_name] = max(-2.0, min(1.0, blendshapes[bs_name]))
                    elif 'EyeWide' in bs_name:
                        blendshapes[bs_name] = max(-2.0, min(1.0, blendshapes[bs_name]))
                    else:
                        blendshapes[bs_name] = max(0.0, min(1.0, blendshapes[bs_name]))
                
                self.state['prev_blendshapes'] = blendshapes.copy()
                
                animation_timestamps.append(frame_num)
                
                blendshape_values = []
                for bs_name in ARKIT_BLENDSHAPES:
                    blendshape_values.append(blendshapes.get(bs_name, 0.0))
                
                blendshape_lists.append(blendshape_values)
                
                progress = (i + 1) / total_frames
                wm.progress_update(i + 1)
                if progress_callback:
                    progress_callback(progress)
            
            importer.animation_timestamps = animation_timestamps
            importer.sk_animation_lists = blendshape_lists
            importer.fps = self.fps
            
            if not importer.apply_animation():
                pass
            
            base_data = self._extract_fcurves_data(self.target_armature)
            if base_data:
                save_base_animation(self.target_armature, base_data)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
        
        scene.frame_set(original_frame)
        
        wm.progress_end()
    
    def _smooth_value(self, current: float, previous: float, smoothing_factor: float = 0.8) -> float:
        return current * (1 - smoothing_factor) + previous * smoothing_factor
    
    def apply_adjustments(self, target_armature, frame_start, frame_end, smoothing, 
                         emotion_weights, amplitude_settings=None, blink_settings=None, 
                         animation_smoothing=0.0):
        try:
            import bpy
            import numpy as np
            from ..animation.constants import ARKIT_BLENDSHAPES
            
            self.target_armature = target_armature
            
            if not target_armature:
                return False
            
            if not target_armature.animation_data:
                return False
            
            if not target_armature.animation_data.action:
                return False
            
            action = target_armature.animation_data.action
            
            if has_base_animation(target_armature):
                base_data = load_base_animation(target_armature)
                self._apply_fcurves_data(target_armature, base_data)
            else:
                base_data = self._extract_fcurves_data(target_armature)
                save_base_animation(target_armature, base_data)
            
            fcurves = self._get_action_fcurves(action, obj=target_armature)
            
            bone_to_fcurve = {}
            for fcurve in fcurves:
                data_path = fcurve.data_path
                if 'pose.bones' in data_path:
                    import re
                    match = re.search(r'pose\.bones\["([^"]+)"\]', data_path)
                    if match:
                        bone_name = match.group(1)
                        if bone_name not in bone_to_fcurve:
                            bone_to_fcurve[bone_name] = {}
                        bone_to_fcurve[bone_name][fcurve.array_index] = fcurve
            
            EYEBROW_BONES = ['c_brow_down.l', 'c_brow_down.r', 'c_eyebrow_mid', 'c_brow_outer.l', 'c_brow_outer.r']
            EYE_OPEN_BONES = ['c_eyelid_upper.l', 'c_eyelid_upper.r', 'c_eyelid_lower.l', 'c_eyelid_lower.r']
            EYE_ROTATION_BONES = ['c_eye.l', 'c_eye.r']
            MOUTH_BONES = ['c_lips_closed', 'c_mouthFunnel_slider', 'c_mouthPucker_slider', 
                           'c_lips_corner.l', 'c_lips_corner.r', 'c_lips_corner_adjust.l', 'c_lips_corner_adjust.r',
                           'c_lips_upper', 'c_lips_lower_roll', 'c_LowerTeeth', 'c_jaw_target',
                           'c_cheekPuff_slider', 'c_cheek_upper.l', 'c_cheek_upper.r']
            EYELID_BONES = ['c_eyelid_upper.L', 'c_eyelid_upper.R']
            
            if amplitude_settings:
                for bone_name, fcurve_dict in bone_to_fcurve.items():
                    amplitude = 1.0
                    
                    if bone_name in EYEBROW_BONES:
                        amplitude = amplitude_settings.get('eyebrow', 1.0)
                    elif bone_name in EYE_OPEN_BONES:
                        amplitude = amplitude_settings.get('eye_open', 1.0)
                    elif bone_name in EYE_ROTATION_BONES:
                        amplitude = amplitude_settings.get('eye_rotation', 1.0)
                    elif bone_name in MOUTH_BONES:
                        amplitude = amplitude_settings.get('mouth', 1.0)
                    
                    if amplitude != 1.0:
                        for array_idx, fcurve in fcurve_dict.items():
                            for kf in fcurve.keyframe_points:
                                if frame_start <= kf.co[0] <= frame_end:
                                    kf.co[1] = kf.co[1] * amplitude
            
            if blink_settings:
                frequency = blink_settings.get('frequency', 1.0)
                speed = blink_settings.get('speed', 1.0)
                
                for bone_name in EYELID_BONES:
                    if bone_name not in bone_to_fcurve:
                        continue
                    
                    fcurve_dict = bone_to_fcurve[bone_name]
                    for array_idx, fcurve in fcurve_dict.items():
                        all_keyframes = list(fcurve.keyframe_points)
                        
                        if len(all_keyframes) < 3:
                            continue
                        
                        blink_events = []
                        in_blink = False
                        blink_start = -1
                        peak_idx = -1
                        peak_val = 0
                        
                        for i, kf in enumerate(all_keyframes):
                            if frame_start <= kf.co[0] <= frame_end:
                                val = kf.co[1]
                                
                                if val > 0.4 and not in_blink:
                                    in_blink = True
                                    blink_start = i
                                    peak_val = val
                                    peak_idx = i
                                elif in_blink:
                                    if val > peak_val:
                                        peak_val = val
                                        peak_idx = i
                                    
                                    if val < 0.3:
                                        in_blink = False
                                        if peak_val > 0.5:
                                            blink_events.append({
                                                'start': blink_start,
                                                'peak': peak_idx,
                                                'end': i,
                                                'peak_value': peak_val
                                            })
                                        peak_val = 0
                                        peak_idx = -1
                        
                        if in_blink and peak_val > 0.5:
                            blink_events.append({
                                'start': blink_start,
                                'peak': peak_idx,
                                'end': len(all_keyframes) - 1,
                                'peak_value': peak_val
                            })
                        
                        if frequency != 1.0 and len(blink_events) > 0:
                            if frequency < 1.0:
                                num_to_remove = int(len(blink_events) * (1.0 - frequency))
                                
                                if num_to_remove > 0:
                                    step = max(1, len(blink_events) // num_to_remove)
                                    for j in range(num_to_remove):
                                        idx = min(j * step, len(blink_events) - 1)
                                        event = blink_events[idx]
                                        for k in range(event['start'], event['end'] + 1):
                                            if 0 <= k < len(all_keyframes):
                                                all_keyframes[k].co[1] = all_keyframes[k].co[1] * 0.05
                        
                        if speed != 1.0 and len(blink_events) > 0:
                            for event in blink_events:
                                start_idx = event['start']
                                end_idx = event['end']
                                peak_idx = event['peak']
                                
                                if speed < 1.0:
                                    slowdown_factor = 1.0 / speed
                                    peak_val = all_keyframes[peak_idx].co[1]
                                    
                                    for k in range(start_idx, end_idx + 1):
                                        if 0 <= k < len(all_keyframes):
                                            current_val = all_keyframes[k].co[1]
                                            if current_val > 0.1:
                                                distance_from_peak = abs(k - peak_idx)
                                                max_distance = max(peak_idx - start_idx, end_idx - peak_idx)
                                                if max_distance > 0:
                                                    normalized_distance = distance_from_peak / max_distance
                                                    stretch_range = int(max_distance * (slowdown_factor - 1.0))
                                                    
                                                    if stretch_range > 0:
                                                        new_val = current_val * (1.0 - normalized_distance * 0.3)
                                                        all_keyframes[k].co[1] = max(0, new_val)
                                    
                                    if peak_idx > 0:
                                        all_keyframes[peak_idx - 1].co[1] = peak_val * 0.7
                                    if peak_idx < len(all_keyframes) - 1:
                                        all_keyframes[peak_idx + 1].co[1] = peak_val * 0.7
                                    
                                    if peak_idx > 1:
                                        all_keyframes[peak_idx - 2].co[1] = peak_val * 0.4
                                    if peak_idx < len(all_keyframes) - 2:
                                        all_keyframes[peak_idx + 2].co[1] = peak_val * 0.4
                                
                                elif speed > 1.0:
                                    speedup_factor = speed
                                    peak_val = all_keyframes[peak_idx].co[1]
                                    
                                    for k in range(start_idx, end_idx + 1):
                                        if 0 <= k < len(all_keyframes):
                                            current_val = all_keyframes[k].co[1]
                                            if k != peak_idx and current_val > 0.1:
                                                new_val = current_val * (1.0 / speedup_factor)
                                                all_keyframes[k].co[1] = max(0, new_val)
            
            if animation_smoothing > 0:
                for fcurve in fcurves:
                    if len(fcurve.keyframe_points) < 3:
                        continue
                    
                    original_values = np.array([kf.co[1] for kf in fcurve.keyframe_points])
                    
                    smoothed_values = np.copy(original_values)
                    window_size = max(3, int(animation_smoothing * 15))
                    
                    for i in range(len(smoothed_values)):
                        start_idx = max(0, i - window_size // 2)
                        end_idx = min(len(original_values), i + window_size // 2 + 1)
                        smoothed_values[i] = np.mean(original_values[start_idx:end_idx])
                    
                    final_values = original_values * (1.0 - animation_smoothing) + smoothed_values * animation_smoothing
                    
                    for i, kf in enumerate(fcurve.keyframe_points):
                        if frame_start <= kf.co[0] <= frame_end:
                            kf.co[1] = final_values[i]
            
            if smoothing > 0:
                for fcurve in fcurves:
                    if len(fcurve.keyframe_points) < 2:
                        continue
                    
                    original_values = np.array([kf.co[1] for kf in fcurve.keyframe_points])
                    
                    smoothed_values = np.copy(original_values)
                    window_size = max(2, int(smoothing * 10))
                    
                    for i in range(len(smoothed_values)):
                        start_idx = max(0, i - window_size // 2)
                        end_idx = min(len(original_values), i + window_size // 2 + 1)
                        smoothed_values[i] = np.mean(original_values[start_idx:end_idx])
                    
                    final_values = original_values * (1.0 - smoothing) + smoothed_values * smoothing
                    
                    for i, kf in enumerate(fcurve.keyframe_points):
                        if frame_start <= kf.co[0] <= frame_end:
                            kf.co[1] = final_values[i]
            
            if emotion_weights:
                from .constants import ARKIT_TO_BONE
                
                for emotion, weight in emotion_weights.items():
                    if weight <= 0:
                        continue
                    
                    emotion_preset = EMOTION_TO_BLENDSHAPES.get(emotion, {})
                    if not emotion_preset:
                        continue
                    
                    for bs_name, emotion_value in emotion_preset.items():
                        bone_name = ARKIT_TO_BONE.get(bs_name)
                        if not bone_name or bone_name not in bone_to_fcurve:
                            continue
                        
                        fcurve_dict = bone_to_fcurve[bone_name]
                        for array_idx, fcurve in fcurve_dict.items():
                            for kf in fcurve.keyframe_points:
                                if frame_start <= kf.co[0] <= frame_end:
                                    current_value = kf.co[1]
                                    new_value = current_value + emotion_value * weight
                                    kf.co[1] = max(-2.0, min(1.0, new_value))
            
            return True
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False

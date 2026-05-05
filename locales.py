"""
Localization system for Yinghui Audio Animation plugin.
"""

TRANSLATIONS_EN = {
    "audio_section": "Audio Import",
    "import_audio_to_vse": "Import Audio to VSE",
    "text_recognition": "Text Recognition",
    "current_text": "Current Text",
    "recognize_text": "Recognize Text",
    "edit_text": "Edit Text",
    "audio_capture_section": "Audio Capture",
    "target_armature": "Target Armature",
    "start_generation": "Start Generation",
    "generating": "Generating...",
    "generation_progress": "Generation Progress",
    "audio_adjustment_section": "Animation Adjustment",
    "adjustment_range": "Adjustment Range",
    "all_frames": "All Frames",
    "custom_range": "Custom Range",
    "start_frame": "Start Frame",
    "end_frame": "End Frame",
    "smoothing": "Smoothing",
    "amplitude_adjustment": "Amplitude Adjustment",
    "amplitude_eyebrow": "Eyebrow",
    "amplitude_eye_open": "Eye Open",
    "amplitude_eye_rotation": "Eye Rotation",
    "amplitude_mouth": "Mouth",
    "emotion": "Emotion",
    "emotion_happy": "Happy",
    "emotion_sad": "Sad",
    "emotion_angry": "Angry",
    "emotion_surprised": "Surprised",
    "emotion_fear": "Fear",
    "emotion_neutral": "Neutral",
    "apply_audio_adjustments": "Apply Adjustments",
    "activation_section": "Activation",
    "device_id": "Device ID",
    "activation_code": "Activation Code",
    "activate": "Activate",
    "edit_text_dialog_title": "Recognized Text (Editable)",
    "edit_text_hint": "Tip: Correct recognition errors and click OK",
    "msg_please_activate_first": "Please activate the plugin first",
    "msg_please_select_audio": "Please select an audio file first",
    "msg_please_enter_code": "Please enter activation code",
    "msg_activation_success": "Activation successful!",
    "msg_activation_failed": "Invalid activation code",
    "msg_device_id_copied": "Device ID copied to clipboard!",
}

TRANSLATIONS_ZH = {
    "audio_section": "音频导入",
    "import_audio_to_vse": "导入音频到VSE",
    "text_recognition": "文本识别",
    "current_text": "当前文本",
    "recognize_text": "识别文本",
    "edit_text": "编辑文本",
    "audio_capture_section": "音频面捕",
    "target_armature": "目标骨骼",
    "start_generation": "开始生成",
    "generating": "生成中...",
    "generation_progress": "生成进度",
    "audio_adjustment_section": "动画调整",
    "adjustment_range": "调整范围",
    "all_frames": "全部帧",
    "custom_range": "自定义范围",
    "start_frame": "起始帧",
    "end_frame": "结束帧",
    "smoothing": "平滑度",
    "amplitude_adjustment": "动作幅度调整",
    "amplitude_eyebrow": "眉毛",
    "amplitude_eye_open": "眼睛睁大",
    "amplitude_eye_rotation": "眼球转动",
    "amplitude_mouth": "嘴部",
    "emotion": "情绪",
    "emotion_happy": "开心",
    "emotion_sad": "悲伤",
    "emotion_angry": "愤怒",
    "emotion_surprised": "惊讶",
    "emotion_fear": "恐惧",
    "emotion_neutral": "平静",
    "apply_audio_adjustments": "应用调整",
    "activation_section": "激活授权",
    "device_id": "设备码",
    "activation_code": "激活码",
    "activate": "激活",
    "edit_text_dialog_title": "识别文本 (可编辑)",
    "edit_text_hint": "提示: 修正识别错误后点击确定",
    "msg_please_activate_first": "请先激活插件",
    "msg_please_select_audio": "请先选择音频文件",
    "msg_please_enter_code": "请输入激活码",
    "msg_activation_success": "激活成功！",
    "msg_activation_failed": "激活码无效",
    "msg_device_id_copied": "设备码已复制到剪贴板！",
}

_current_language = "zh"

def set_language(language_code: str):
    global _current_language
    if language_code in ["en", "zh"]:
        _current_language = language_code
    else:
        _current_language = "zh"

def get_language() -> str:
    return _current_language

def t(key: str) -> str:
    if _current_language == "zh":
        return TRANSLATIONS_ZH.get(key, TRANSLATIONS_EN.get(key, key))
    else:
        return TRANSLATIONS_EN.get(key, key)

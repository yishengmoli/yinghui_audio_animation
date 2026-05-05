AUDIO_EXTENSIONS = ['.wav', '.mp3', '.ogg', '.flac', '.m4a']
SUPPORTED_AUDIO_FORMATS = AUDIO_EXTENSIONS

SUPPORTED_SAMPLE_RATES = [16000, 22050, 44100, 48000]
DEFAULT_SAMPLE_RATE = 16000

DEFAULT_FPS = 30.0

EMOTION_TYPES = [
    'happy',
    'sad',
    'angry',
    'surprised',
    'fear',
    'neutral'
]

CHINESE_PHONEMES = {
    'initials': [
        'b', 'p', 'm', 'f', 'd', 't', 'n', 'l', 
        'g', 'k', 'h', 'j', 'q', 'x', 
        'zh', 'ch', 'sh', 'r', 'z', 'c', 's'
    ],
    'finals': [
        'a', 'o', 'e', 'i', 'u', 'v',
        'ai', 'ei', 'ao', 'ou', 'an', 'en', 'ang', 'eng',
        'ia', 'ie', 'iao', 'iu', 'ian', 'in', 'iang', 'ing', 'iong',
        'ua', 'uo', 'uai', 'ui', 'uan', 'un', 'uang', 'ueng',
        've', 'van', 'vn', 'er'
    ]
}

INITIAL_DURATION_FACTORS = {
    'b': 0.25, 'p': 0.30, 'm': 0.25, 'f': 0.20,
    'd': 0.22, 't': 0.25, 'n': 0.20, 'l': 0.22,
    'g': 0.20, 'k': 0.22, 'h': 0.18,
    'j': 0.28, 'q': 0.30, 'x': 0.25,
    'zh': 0.35, 'ch': 0.38, 'sh': 0.32, 'r': 0.30,
    'z': 0.28, 'c': 0.30, 's': 0.25,
}

DEFAULT_INITIAL_DURATION = 0.28

INITIAL_GROUPS = {
    'bilabial_stop': ['b', 'p'],
    'bilabial_nasal': ['m'],
    'labiodental': ['f'],
    'alveolar_stop': ['d', 't'],
    'alveolar_nasal': ['n'],
    'alveolar_lateral': ['l'],
    'velar': ['g', 'k', 'h'],
    'palatal': ['j', 'q', 'x'],
    'retroflex': ['zh', 'ch', 'sh', 'r'],
    'dental_sibilant': ['z', 'c', 's'],
}

INITIAL_GROUP_TO_VISEME = {
    'bilabial_stop': {
        'JawOpen': 0.0,
        'MouthClose': 0.4,
        'MouthPucker': 0.05,
    },
    'bilabial_nasal': {
        'JawOpen': 0.0,
        'MouthClose': 0.35,
        'MouthPucker': 0.08,
    },
    'labiodental': {
        'JawOpen': 0.08,
        'MouthFunnel': 0.3,
        'MouthRollLower': 0.6,
        'LowerTeethOpen': 0.4,
    },
    'alveolar_stop': {
        'JawOpen': 0.15,
        'MouthClose': 0.3,
        'TongueUp': 0.25,
    },
    'alveolar_nasal': {
        'JawOpen': 0.12,
        'MouthClose': 0.2,
        'TongueUp': 0.2,
    },
    'alveolar_lateral': {
        'JawOpen': 0.18,
        'TongueUp': 0.3,
        'MouthSmileLeft': 0.08,
        'MouthSmileRight': 0.08,
    },
    'velar': {
        'JawOpen': 0.25,
        'MouthFunnel': 0.15,
    },
    'palatal': {
        'JawOpen': 0.2,
        'MouthSmileLeft': 0.35,
        'MouthSmileRight': 0.35,
        'MouthFunnel': 0.2,
    },
    'retroflex': {
        'JawOpen': 0.22,
        'MouthPucker': 0.35,
        'TongueUp': 0.4,
        'TongueCurlUp': 0.3,
    },
    'dental_sibilant': {
        'JawOpen': 0.15,
        'MouthSmileLeft': 0.2,
        'MouthSmileRight': 0.2,
        'LowerTeethOpen': 0.45,
        'MouthShrugUpper': 0.2,
    },
}

FINAL_TO_VISEME = {
    'a': {
        'JawOpen': 0.85,
        'MouthFunnel': 0.0,
        'MouthPucker': 0.0,
    },
    'o': {
        'JawOpen': 0.55,
        'MouthPucker': 0.7,
        'MouthFunnel': 0.55,
    },
    'e': {
        'JawOpen': 0.55,
        'MouthFunnel': 0.25,
        'MouthSmileLeft': 0.05,
        'MouthSmileRight': 0.05,
    },
    'i': {
        'JawOpen': 0.12,
        'MouthSmileLeft': 0.45,
        'MouthSmileRight': 0.45,
        'MouthFunnel': 0.1,
        'LowerTeethOpen': 0.35,
        'MouthShrugUpper': 0.18,
    },
    'u': {
        'JawOpen': 0.25,
        'MouthPucker': 0.85,
        'MouthFunnel': 0.3,
    },
    'v': {
        'JawOpen': 0.2,
        'MouthPucker': 0.75,
        'MouthFunnel': 0.45,
        'MouthSmileLeft': 0.15,
        'MouthSmileRight': 0.15,
    },
    'ai': {
        'JawOpen': 0.72,
        'MouthSmileLeft': 0.25,
        'MouthSmileRight': 0.25,
    },
    'ei': {
        'JawOpen': 0.48,
        'MouthSmileLeft': 0.3,
        'MouthSmileRight': 0.3,
        'MouthFunnel': 0.2,
    },
    'ao': {
        'JawOpen': 0.65,
        'MouthPucker': 0.4,
        'MouthFunnel': 0.3,
    },
    'ou': {
        'JawOpen': 0.4,
        'MouthPucker': 0.65,
        'MouthFunnel': 0.45,
    },
    'an': {
        'JawOpen': 0.58,
        'MouthFunnel': 0.1,
    },
    'en': {
        'JawOpen': 0.42,
        'MouthFunnel': 0.3,
    },
    'ang': {
        'JawOpen': 0.75,
        'MouthFunnel': 0.05,
    },
    'eng': {
        'JawOpen': 0.52,
        'MouthFunnel': 0.28,
    },
    'ia': {
        'JawOpen': 0.45,
        'MouthSmileLeft': 0.35,
        'MouthSmileRight': 0.35,
    },
    'ie': {
        'JawOpen': 0.4,
        'MouthSmileLeft': 0.3,
        'MouthSmileRight': 0.3,
        'MouthFunnel': 0.2,
    },
    'iao': {
        'JawOpen': 0.58,
        'MouthPucker': 0.35,
        'MouthSmileLeft': 0.15,
        'MouthSmileRight': 0.15,
    },
    'iu': {
        'JawOpen': 0.3,
        'MouthPucker': 0.55,
        'MouthSmileLeft': 0.1,
        'MouthSmileRight': 0.1,
    },
    'ian': {
        'JawOpen': 0.35,
        'MouthSmileLeft': 0.28,
        'MouthSmileRight': 0.28,
        'LowerTeethOpen': 0.22,
        'MouthShrugUpper': 0.12,
    },
    'in': {
        'JawOpen': 0.28,
        'MouthSmileLeft': 0.35,
        'MouthSmileRight': 0.35,
    },
    'iang': {
        'JawOpen': 0.62,
        'MouthSmileLeft': 0.15,
        'MouthSmileRight': 0.15,
    },
    'ing': {
        'JawOpen': 0.38,
        'MouthSmileLeft': 0.3,
        'MouthSmileRight': 0.3,
    },
    'iong': {
        'JawOpen': 0.45,
        'MouthPucker': 0.6,
    },
    'ua': {
        'JawOpen': 0.52,
        'MouthPucker': 0.45,
    },
    'uo': {
        'JawOpen': 0.45,
        'MouthPucker': 0.68,
        'MouthFunnel': 0.4,
    },
    'uai': {
        'JawOpen': 0.58,
        'MouthPucker': 0.25,
        'MouthSmileLeft': 0.2,
        'MouthSmileRight': 0.2,
    },
    'ui': {
        'JawOpen': 0.38,
        'MouthPucker': 0.5,
        'MouthSmileLeft': 0.15,
        'MouthSmileRight': 0.15,
    },
    'uan': {
        'JawOpen': 0.52,
        'MouthPucker': 0.35,
    },
    'un': {
        'JawOpen': 0.32,
        'MouthPucker': 0.52,
    },
    'uang': {
        'JawOpen': 0.62,
        'MouthPucker': 0.3,
    },
    'ueng': {
        'JawOpen': 0.45,
        'MouthPucker': 0.5,
    },
    've': {
        'JawOpen': 0.28,
        'MouthPucker': 0.7,
        'MouthFunnel': 0.35,
        'MouthSmileLeft': 0.12,
        'MouthSmileRight': 0.12,
    },
    'van': {
        'JawOpen': 0.4,
        'MouthPucker': 0.58,
    },
    'vn': {
        'JawOpen': 0.28,
        'MouthPucker': 0.68,
    },
    'er': {
        'JawOpen': 0.48,
        'MouthFunnel': 0.2,
        'TongueCurlUp': 0.35,
    },
}

COARTICULATION_RULES = {
    'rounding_before_round': {
        'condition': lambda prev_final, curr_initial: prev_final in ['u', 'o', 'uo', 'ou', 'ao'],
        'effect': {'MouthPucker': 0.15, 'MouthFunnel': 0.1},
        'description': 'Round vowels affect following consonant',
    },
    'smile_after_i': {
        'condition': lambda prev_final, curr_initial: prev_final in ['i', 'ie', 'ian', 'in', 'ing'],
        'effect': {'MouthSmileLeft': 0.1, 'MouthSmileRight': 0.1},
        'description': 'Spread vowels leave residual smile',
    },
    'jaw_transition': {
        'condition': lambda prev_final, curr_initial: True,
        'effect': {},
        'blend_factor': 0.3,
        'description': 'Smooth jaw transition between phonemes',
    },
}

EMOTION_KEYWORDS = {
    'happy': [
        '开心', '高兴', '快乐', '喜欢', '爱', '棒', '好', '太好了', '哈哈', '嘻嘻',
        '谢谢', '感谢', '美好', '幸福', '甜蜜', '精彩', '漂亮', '美丽', '可爱',
        '太棒', '厉害', '赞', '牛', '优秀', '完美', '成功', '胜利', '赢了',
    ],
    'sad': [
        '难过', '伤心', '悲伤', '痛苦', '哭', '泪', '遗憾', '可惜', '失望',
        '孤独', '寂寞', '想念', '思念', '离开', '失去', '再见', '拜拜',
        '不好', '糟糕', '失败', '输', '累', '烦', '无聊', '郁闷',
    ],
    'angry': [
        '生气', '愤怒', '讨厌', '恨', '烦死', '气死', '可恶', '混蛋', '滚',
        '不行', '不要', '拒绝', '反对', '抗议', '不公平', '凭什么',
        '够了', '闭嘴', '住手', '住口', '别', '不许',
    ],
    'surprised': [
        '哇', '天哪', '什么', '真的吗', '不会吧', '怎么可能', '太神奇',
        '意外', '没想到', '居然', '竟然', '原来', '啊', '呀', '咦',
        '真的假的', '骗人', '不可思议', '震惊', '惊讶',
    ],
    'fear': [
        '害怕', '恐惧', '担心', '焦虑', '紧张', '不安', '可怕', '恐怖',
        '危险', '小心', '注意', '当心', '救命', '帮帮我', '不敢',
        '吓死', '惊吓', '慌', '乱', '急',
    ],
    'question': [
        '吗', '呢', '什么', '怎么', '为什么', '哪里', '谁', '几', '多少',
        '怎样', '如何', '是否', '能不能', '可不可以', '是不是',
    ],
}

EMOTION_INTENSITY_MODIFIERS = {
    'very': ['太', '好', '真', '特别', '非常', '超级', '极其', '十分', '相当'],
    'slightly': ['有点', '稍微', '一点', '有些'],
    'negative': ['不', '没', '别', '勿'],
}

EMOTION_TO_BLENDSHAPES = {
    'happy': {
        'MouthSmileLeft': 0.6,
        'MouthSmileRight': 0.6,
        'CheekSquintLeft': 0.4,
        'CheekSquintRight': 0.4,
        'BrowOuterUpLeft': 0.25,
        'BrowOuterUpRight': 0.25,
    },
    'sad': {
        'MouthFrownLeft': 0.45,
        'MouthFrownRight': 0.45,
        'BrowInnerUp': 0.35,
        'BrowDownLeft': 0.2,
        'BrowDownRight': 0.2,
    },
    'angry': {
        'BrowDownLeft': 0.5,
        'BrowDownRight': 0.5,
        'NoseSneerLeft': 0.35,
        'NoseSneerRight': 0.35,
        'EyeSquintLeft': 0.3,
        'EyeSquintRight': 0.3,
        'MouthPressLeft': 0.2,
        'MouthPressRight': 0.2,
    },
    'surprised': {
        'BrowInnerUp': 0.5,
        'BrowOuterUpLeft': 0.45,
        'BrowOuterUpRight': 0.45,
        'JawOpen': 0.35,
        'MouthFunnel': 0.15,
    },
    'fear': {
        'BrowInnerUp': 0.35,
        'BrowOuterUpLeft': 0.3,
        'BrowOuterUpRight': 0.3,
        'BrowDownLeft': 0.15,
        'BrowDownRight': 0.15,
        'MouthStretchLeft': 0.2,
        'MouthStretchRight': 0.2,
        'JawOpen': 0.2,
    },
    'neutral': {},
    'question': {
        'BrowInnerUp': 0.2,
        'BrowOuterUpLeft': 0.12,
        'BrowOuterUpRight': 0.12,
    },
}

MICRO_EXPRESSION_PARAMS = {
    'thinking': {
        'blendshapes': {
            'BrowDownLeft': 0.1,
            'BrowDownRight': 0.1,
            'BrowInnerUp': 0.08,
        },
        'trigger': 'pause_after_speech',
        'duration_range': (0.4, 1.0),
    },
    'emphasis': {
        'blendshapes': {
            'BrowOuterUpLeft': 0.25,
            'BrowOuterUpRight': 0.25,
        },
        'trigger': 'energy_peak',
        'duration_range': (0.2, 0.5),
    },
    'speech_effort': {
        'blendshapes': {
            'EyeSquintLeft': 0.1,
            'EyeSquintRight': 0.1,
        },
        'trigger': 'high_energy',
        'energy_threshold': 0.5,
    },
    'breath': {
        'blendshapes': {
            'JawOpen': 0.05,
        },
        'trigger': 'pause_detected',
        'duration_range': (0.3, 0.6),
    },
}

BLINK_PARAMS = {
    'base_interval_seconds': 6.0,
    'interval_variance': 2.5,
    'duration_seconds': 0.25,
    'close_duration_ratio': 0.35,
    'pause_blink_probability': 0.12,
    'emphasis_blink_probability': 0.08,
    'sentence_start_blink_probability': 0.06,
}

EYE_MOVEMENT_PARAMS = {
    'base_movement_speed': 0.15,
    'saccade_frequency': 0.3,
    'max_deviation': 0.15,
    'thinking_look_away_probability': 0.6,
    'emphasis_focus_probability': 0.7,
    'natural_jitter_amplitude': 0.02,
}

ARKIT_TO_BONE = {
    'MouthClose': 'c_lips_closed',
    'MouthFunnel': 'c_mouthFunnel_slider',
    'MouthPucker': 'c_mouthPucker_slider',
    'MouthSmileLeft': 'c_lips_corner.L',
    'MouthSmileRight': 'c_lips_corner.R',
    'MouthFrownLeft': 'c_lips_corner.L',
    'MouthFrownRight': 'c_lips_corner.R',
    'MouthDimpleLeft': 'c_lips_corner_adjust.L',
    'MouthDimpleRight': 'c_lips_corner_adjust.R',
    'MouthPressLeft': 'c_lips_corner_adjust.L',
    'MouthPressRight': 'c_lips_corner_adjust.R',
    'MouthStretchLeft': 'c_lips_corner_adjust.L',
    'MouthStretchRight': 'c_lips_corner_adjust.R',
    'MouthLowerDownLeft': 'c_lips_lower_roll',
    'MouthLowerDownRight': 'c_lips_lower_roll',
    'MouthRollLower': 'c_lips_lower_roll',
    'MouthShrugUpper': 'c_lips_upper',
    'LowerTeethOpen': 'c_LowerTeethOpen_slider',
    'JawOpen': 'c_jaw_target',
    'JawForward': 'c_jaw_target',
    'JawLeft': 'c_jaw_target',
    'JawRight': 'c_jaw_target',
    'BrowDownLeft': 'c_brow_inner.L',
    'BrowDownRight': 'c_brow_inner.R',
    'BrowInnerUp': 'c_eyebrow_mid',
    'BrowOuterUpLeft': 'c_brow_outer.L',
    'BrowOuterUpRight': 'c_brow_outer.R',
    'CheekPuff': 'c_cheekPuff_slider',
    'CheekSquintLeft': 'c_cheek_upper.L',
    'CheekSquintRight': 'c_cheek_upper.R',
    'NoseSneerLeft': 'c_nose_sneer.L',
    'NoseSneerRight': 'c_nose_sneer.R',
    'EyeBlinkLeft': 'c_eyelid_upper.L',
    'EyeBlinkRight': 'c_eyelid_upper.R',
    'EyeWideLeft': 'c_eyelid_upper.L',
    'EyeWideRight': 'c_eyelid_upper.R',
    'EyeSquintLeft': 'c_eyelid_lower.L',
    'EyeSquintRight': 'c_eyelid_lower.R',
    'EyeLookInLeft': 'c_eye.L',
    'EyeLookOutLeft': 'c_eye.L',
    'EyeLookUpLeft': 'c_eye.L',
    'EyeLookDownLeft': 'c_eye.L',
    'EyeLookInRight': 'c_eye.R',
    'EyeLookOutRight': 'c_eye.R',
    'EyeLookUpRight': 'c_eye.R',
    'EyeLookDownRight': 'c_eye.R',
    'MouthOpen': 'c_jaw_target',
    'TongueOut': 'c_tongueOut_slider',
    'TongueUp': 'c_tongueUp_slider',
    'TongueDown': 'c_tongueDown_slider',
    'TongueBack': 'c_tongueBack_slider',
    'TongueCurlUp': 'c_tongueCurlUp_slider',
    'TongueCurlDown': 'c_tongueCurlDown_slider',
}

VISEME_BLEND_SPEEDS = {
    'JawOpen': {'attack': 0.4, 'release': 0.3},
    'MouthClose': {'attack': 0.45, 'release': 0.35},
    'MouthPucker': {'attack': 0.3, 'release': 0.25},
    'MouthFunnel': {'attack': 0.3, 'release': 0.25},
    'MouthSmileLeft': {'attack': 0.25, 'release': 0.2},
    'MouthSmileRight': {'attack': 0.25, 'release': 0.2},
    'MouthFrownLeft': {'attack': 0.25, 'release': 0.2},
    'MouthFrownRight': {'attack': 0.25, 'release': 0.2},
    'BrowOuterUpLeft': {'attack': 0.15, 'release': 0.12},
    'BrowOuterUpRight': {'attack': 0.15, 'release': 0.12},
    'BrowInnerUp': {'attack': 0.15, 'release': 0.12},
    'BrowDownLeft': {'attack': 0.18, 'release': 0.15},
    'BrowDownRight': {'attack': 0.18, 'release': 0.15},
    'EyeBlinkLeft': {'attack': 0.7, 'release': 0.4},
    'EyeBlinkRight': {'attack': 0.7, 'release': 0.4},
    'default': {'attack': 0.3, 'release': 0.25},
}

EXPRESSION_INERTIA = {
    'decay_rate': 0.15,
    'min_hold_time': 0.05,
    'max_hold_time': 0.3,
}

EXPRESSION_SMOOTHING = {
    'velocity_threshold': 0.3,
    'smoothing_factor': 0.5,
    'hold_frames': 3,
}

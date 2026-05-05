import bpy
import sys
import os
from pathlib import Path

_MODULE_REGISTERED = False

def _fix_module_name():
    global _MODULE_REGISTERED
    
    addon_dir = os.path.dirname(__file__)
    correct_module_name = os.path.basename(addon_dir)
    
    if _MODULE_REGISTERED:
        return
    
    if correct_module_name not in sys.modules:
        sys.modules[correct_module_name] = sys.modules[__name__]
    
    plugin_display_name = "Yinghui Audio Animation"
    if plugin_display_name not in sys.modules:
        sys.modules[plugin_display_name] = sys.modules[__name__]
    
    _MODULE_REGISTERED = True

_fix_module_name()

addon_dir = os.path.dirname(__file__)

blender_version = bpy.app.version
python_version = sys.version_info

is_blender_40 = (blender_version[0] == 4 and blender_version[1] == 0)

modules_to_remove = [
    'numpy', 'numpy._core', 'numpy.core',
]

for mod in modules_to_remove:
    if mod in sys.modules:
        try:
            del sys.modules[mod]
        except Exception as e:
            pass

for mod_name in list(sys.modules.keys()):
    if any(mod_name.startswith(prefix) for prefix in ['numpy']):
        try:
            mod_file = str(sys.modules[mod_name].__file__) if hasattr(sys.modules[mod_name], '__file__') else ''
            if addon_dir not in mod_file:
                del sys.modules[mod_name]
        except Exception as e:
            pass

audio_deps_path = os.path.join(addon_dir, 'deps_audio')
if is_blender_40:
    audio_deps_40_path = os.path.join(addon_dir, 'deps_40_audio')
    if os.path.exists(audio_deps_40_path):
        audio_deps_path = audio_deps_40_path

if audio_deps_path not in sys.path:
    sys.path.insert(0, audio_deps_path)

numpy_path = os.path.join(audio_deps_path, 'numpy')
if os.path.exists(numpy_path) and numpy_path not in sys.path:
    sys.path.insert(1, numpy_path)

numpy_loaded = False
librosa_loaded = False
soundfile_loaded = False
pydub_loaded = False
vosk_loaded = False
scipy_loaded = False

try:
    import numpy
    numpy_loaded = True
except ImportError as e:
    pass

try:
    import librosa
    librosa_loaded = True
except ImportError as e:
    pass

try:
    import soundfile
    soundfile_loaded = True
except ImportError as e:
    pass

try:
    import pydub
    pydub_loaded = True
except ImportError as e:
    pass

try:
    import vosk
    vosk_loaded = True
except ImportError as e:
    pass

try:
    import scipy
    scipy_loaded = True
except ImportError as e:
    pass

bl_info = {
    "name": "影绘音频动画",
    "author": "老齐玩3D",
    "version": (1, 0, 0),
    "blender": (4, 0, 0),
    "location": "3D View > Sidebar > 影绘音频动画",
    "description": "Generate facial animation from audio",
    "warning": "",
    "doc_url": "",
    "category": "Animation",
}

def register():
    try:
        try:
            from .auth import get_auth_manager
            auth_mgr = get_auth_manager()
            auth_mgr.reset_cache()
        except Exception as e:
            pass
        
        try:
            from . import audio_ui
            audio_ui.register()
        except Exception as e:
            import traceback
            traceback.print_exc()
            raise
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise

def unregister():
    try:
        from . import audio_ui
        audio_ui.unregister()
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    register()

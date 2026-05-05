import bpy
from . import audio_panel

def register():
    try:
        audio_panel.register()
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise

def unregister():
    try:
        audio_panel.unregister()
    except Exception as e:
        import traceback
        traceback.print_exc()

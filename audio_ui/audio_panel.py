import bpy
from bpy.types import Operator
from bpy.props import StringProperty, IntProperty, FloatProperty, BoolProperty, EnumProperty
from bpy_extras.io_utils import ImportHelper

from ..locales import t
from ..auth import get_auth_manager

audio_processor = None
audio_animation_applier = None

try:
    from ..audio_to_animation import audio_processor as ap_module
    audio_processor = ap_module
except Exception as e:
    pass

try:
    from ..audio_to_animation import audio_animation_applier as aaa_module
    audio_animation_applier = aaa_module
except Exception as e:
    pass


class YINGHUI_OT_select_audio(bpy.types.Operator, ImportHelper):
    bl_idname = "yinghui.select_audio"
    bl_label = "Select Audio File"
    
    filename_ext = ".mp3;.wav;.ogg;.flac;.m4a"
    filter_glob: bpy.props.StringProperty(
        default="*.mp3;*.wav;*.ogg;*.flac;*.m4a",
        options={'HIDDEN'},
        maxlen=255,
    )
    
    def execute(self, context):
        import os
        absolute_path = os.path.abspath(self.filepath)
        blender_path = absolute_path.replace('\\', '/')
        context.scene.yh_audio_filepath = blender_path
        
        if audio_processor is not None:
            try:
                processor = audio_processor.AudioProcessor()
                if processor.load_audio(blender_path):
                    info = processor.get_audio_info()
                    context.scene.yh_audio_duration = info['duration']
                    context.scene.yh_audio_samplerate = info['sample_rate']
                    self.report({'INFO'}, f"Audio loaded: {info['duration']:.2f}s, {info['sample_rate']}Hz")
                else:
                    self.report({'WARNING'}, "Audio loaded but failed to read details")
            except Exception as e:
                self.report({'WARNING'}, f"Audio info reading failed: {e}")
        
        return {'FINISHED'}


class YINGHUI_OT_edit_text_dialog(bpy.types.Operator):
    bl_idname = "yinghui.edit_text_dialog"
    bl_label = "Edit Recognized Text"
    bl_description = "Open dialog to edit recognized text"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        return {'FINISHED'}
    
    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=800)
    
    def draw(self, context):
        scene = context.scene
        layout = self.layout
        
        col = layout.column()
        col.label(text=t("edit_text_dialog_title"))
        
        box = col.box()
        box.scale_y = 2.0
        row = box.row()
        row.prop(scene, "yh_recognized_text", text="")
        
        col.label(text=t("edit_text_hint"), icon='INFO')


class YINGHUI_OT_recognize_text(bpy.types.Operator):
    bl_idname = "yinghui.recognize_text"
    bl_label = "Recognize Text"
    bl_description = "Recognize text from audio using ASR"
    
    def execute(self, context):
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self.report({'ERROR'}, t("msg_please_activate_first"))
            return {'CANCELLED'}
        
        scene = context.scene
        
        if not scene.yh_audio_filepath:
            self.report({'ERROR'}, t("msg_please_select_audio"))
            return {'CANCELLED'}
        
        import os
        
        audio_path = scene.yh_audio_filepath
        if audio_path.startswith('//'):
            audio_path = bpy.path.abspath(audio_path)
        
        try:
            from ..audio_to_animation.speech_analyzer import SpeechAnalyzer
            analyzer = SpeechAnalyzer()
            result = analyzer.transcribe_audio(audio_path)
            text = result.get('text', '') if result else ''
            
            if text:
                scene.yh_recognized_text = text
                self.report({'INFO'}, f"Text recognized: {len(text)} characters")
                bpy.ops.yinghui.edit_text_dialog('INVOKE_DEFAULT')
            else:
                self.report({'WARNING'}, "No text recognized")
                
        except Exception as e:
            self.report({'ERROR'}, f"Recognition failed: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return {'FINISHED'}


class YINGHUI_OT_generate_from_audio(bpy.types.Operator):
    bl_idname = "yinghui.generate_from_audio"
    bl_label = "Generate Animation from Audio"
    bl_description = "Generate facial animation from audio file"
    bl_options = {'REGISTER', 'UNDO'}
    
    has_conflict: bpy.props.BoolProperty(default=False)
    conflict_frames: bpy.props.IntProperty(default=1)
    
    def check_animation_conflict(self, context, start_frame, duration_frames):
        """Check if new animation will conflict with existing animation"""
        obj = context.scene.yh_audio_target_armature
        if not obj or obj.type != 'ARMATURE':
            return False, 0
        
        if not obj.animation_data or not obj.animation_data.action:
            return False, 1
        
        action = obj.animation_data.action
        end_frame = start_frame + duration_frames
        conflict_count = 0
        
        for fcurve in action.fcurves:
            if fcurve.data_path.startswith('pose.bones['):
                for keyframe in fcurve.keyframe_points:
                    if start_frame <= keyframe.co.x <= end_frame:
                        conflict_count += 1
                        break
        
        return conflict_count > 0, conflict_count
    
    def invoke(self, context, event):
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self.report({'ERROR'}, t("msg_please_activate_first"))
            return {'CANCELLED'}
        
        scene = context.scene
        current_frame = context.scene.frame_current
        
        if not scene.yh_audio_filepath:
            self.report({'ERROR'}, t("msg_please_select_audio"))
            return {'CANCELLED'}
        
        if not scene.yh_audio_target_armature:
            self.report({'ERROR'}, "Please select target armature")
            return {'CANCELLED'}
        
        import os
        
        audio_path = scene.yh_audio_filepath
        if audio_path.startswith('//'):
            audio_path = bpy.path.abspath(audio_path)
        
        try:
            import librosa
            duration = librosa.get_duration(path=audio_path)
            fps = context.scene.render.fps
            duration_frames = int(duration * fps)
            
            has_conflict, conflict_count = self.check_animation_conflict(context, current_frame, duration_frames)
            
            if has_conflict:
                self.has_conflict = True
                self.conflict_frames = conflict_count
                return context.window_manager.invoke_props_dialog(self, width=400)
            
        except Exception as e:
            pass
        
        recognized_text = scene.yh_recognized_text.strip() if scene.yh_recognized_text else None
        
        scene.yh_audio_generating = True
        scene.yh_audio_progress = 0.0
        
        try:
            applier = audio_animation_applier.AudioAnimationApplier()
            
            success = applier.process_audio(
                scene.yh_audio_filepath,
                scene.yh_audio_target_armature,
                start_frame=current_frame,
                fps=context.scene.render.fps,
                text=recognized_text,
                blink_frequency=scene.yh_blink_frequency,
                blink_speed=scene.yh_blink_speed
            )
            
            if success:
                self.report({'INFO'}, f"Animation generated successfully! (Start frame: {current_frame})")
            else:
                self.report({'WARNING'}, "Animation generated with some issues")
            
        except Exception as e:
            self.report({'ERROR'}, f"Generation failed: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            scene.yh_audio_generating = False
            scene.yh_audio_progress = 1.0
        
        return {'FINISHED'}
    
    def draw(self, context):
        if self.has_conflict:
            layout = self.layout
            col = layout.column()
            col.label(text="Warning: Animation Conflict Detected!", icon='ERROR')
            col.label(text=f"Current position will overwrite existing animation data.")
            col.label(text=f"Affected keyframes: {self.conflict_frames}")
            col.separator()
            col.label(text="Click OK to continue, or Cancel to abort.")
    
    def execute(self, context):
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self.report({'ERROR'}, t("msg_please_activate_first"))
            return {'CANCELLED'}
        
        scene = context.scene
        
        if not scene.yh_audio_filepath:
            self.report({'ERROR'}, t("msg_please_select_audio"))
            return {'CANCELLED'}
        
        if not scene.yh_audio_target_armature:
            self.report({'ERROR'}, "Please select target armature")
            return {'CANCELLED'}
        
        if audio_animation_applier is None:
            self.report({'ERROR'}, "Audio animation features not available (missing dependencies)")
            return {'CANCELLED'}
        
        current_frame = context.scene.frame_current
        
        recognized_text = scene.yh_recognized_text.strip() if scene.yh_recognized_text else None
        
        scene.yh_audio_generating = True
        scene.yh_audio_progress = 0.0
        
        try:
            applier = audio_animation_applier.AudioAnimationApplier()
            
            success = applier.process_audio(
                scene.yh_audio_filepath,
                scene.yh_audio_target_armature,
                start_frame=current_frame,
                fps=context.scene.render.fps,
                text=recognized_text,
                blink_frequency=scene.yh_blink_frequency,
                blink_speed=scene.yh_blink_speed
            )
            
            if success:
                self.report({'INFO'}, f"Animation generated successfully! (Start frame: {current_frame})")
            else:
                self.report({'WARNING'}, "Animation generated with some issues")
            
        except Exception as e:
            self.report({'ERROR'}, f"Generation failed: {str(e)}")
            import traceback
            traceback.print_exc()
        finally:
            scene.yh_audio_generating = False
            scene.yh_audio_progress = 1.0
        
        return {'FINISHED'}


class YINGHUI_OT_import_audio_to_vse(bpy.types.Operator):
    bl_idname = "yinghui.import_audio_to_vse"
    bl_label = "Import Audio to VSE"
    bl_description = "Import selected audio to Blender's Video Sequence Editor at current frame position"
    
    def execute(self, context):
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self.report({'ERROR'}, t("msg_please_activate_first"))
            return {'CANCELLED'}
        
        scene = context.scene
        
        if not scene.yh_audio_filepath:
            self.report({'ERROR'}, t("msg_please_select_audio"))
            return {'CANCELLED'}
        
        import os
        
        audio_path = scene.yh_audio_filepath
        
        if audio_path.startswith('//'):
            audio_path = audio_path[2:]
        
        if not os.path.isabs(audio_path):
            blend_dir = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else os.getcwd()
            audio_path = os.path.join(blend_dir, audio_path)
        
        normalized_path = os.path.normpath(audio_path)
        
        if not normalized_path or not os.path.exists(normalized_path):
            self.report({'ERROR'}, "Audio file not found")
            return {'CANCELLED'}
        
        audio_path = normalized_path
        current_frame = scene.frame_current
        
        try:
            if scene.sequence_editor is None:
                scene.sequence_editor_create()
            
            if bpy.app.version >= (4, 4, 0):
                sequence = scene.sequence_editor.strips.new_sound(
                    name="YingHui_Audio",
                    filepath=audio_path,
                    channel=1,
                    frame_start=current_frame
                )
            else:
                sequence = scene.sequence_editor.sequences.new_sound(
                    name="YingHui_Audio",
                    filepath=audio_path,
                    channel=1,
                    frame_start=current_frame
                )
            
            if audio_processor is not None:
                try:
                    processor = audio_processor.AudioProcessor()
                    if processor.load_audio(audio_path):
                        info = processor.get_audio_info()
                        duration_frames = int(info['duration'] * scene.render.fps)
                        sequence.frame_final_end = sequence.frame_final_start + duration_frames
                except Exception as e:
                    pass
            
            self.report({'INFO'}, f"Audio imported to VSE at frame {current_frame}: {os.path.basename(audio_path)}")
            return {'FINISHED'}
            
        except Exception as e:
            self.report({'ERROR'}, f"Audio import failed: {str(e)}")
            import traceback
            traceback.print_exc()
            return {'CANCELLED'}


class YINGHUI_OT_apply_audio_adjustments(bpy.types.Operator):
    bl_idname = "yinghui.apply_audio_adjustments"
    bl_label = "Apply Audio Adjustments"
    bl_description = "Apply audio animation adjustments"
    
    def execute(self, context):
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self.report({'ERROR'}, t("msg_please_activate_first"))
            return {'CANCELLED'}
        
        scene = context.scene
        
        if not scene.yh_audio_target_armature:
            self.report({'ERROR'}, "Please select target armature first")
            return {'CANCELLED'}
        
        if audio_animation_applier is None:
            self.report({'ERROR'}, "Audio animation features not available (missing dependencies)")
            return {'CANCELLED'}
        
        frame_start = scene.frame_start
        frame_end = scene.frame_end
        
        if scene.yh_audio_adjustment_range == 'CUSTOM':
            frame_start = scene.yh_audio_start_frame
            frame_end = scene.yh_audio_end_frame
        
        emotion_weights = {
            'happy': scene.yh_emotion_happy,
            'sad': scene.yh_emotion_sad,
            'angry': scene.yh_emotion_angry,
            'surprised': scene.yh_emotion_surprised,
            'fear': scene.yh_emotion_fear,
            'neutral': scene.yh_emotion_neutral
        }
        
        amplitude_settings = {
            'eyebrow': scene.yh_amplitude_eyebrow,
            'eye_open': scene.yh_amplitude_eye_open,
            'eye_rotation': scene.yh_amplitude_eye_rotation,
            'mouth': scene.yh_amplitude_mouth
        }
        
        blink_settings = {
            'frequency': scene.yh_blink_frequency,
            'speed': scene.yh_blink_speed
        }
        
        animation_smoothing = scene.yh_animation_smoothing
        
        try:
            applier = audio_animation_applier.AudioAnimationApplier()
            
            success = applier.apply_adjustments(
                scene.yh_audio_target_armature,
                frame_start,
                frame_end,
                scene.yh_audio_smoothing,
                emotion_weights,
                amplitude_settings,
                blink_settings,
                animation_smoothing
            )
            
            if success:
                self.report({'INFO'}, "Adjustments applied successfully!")
            else:
                self.report({'WARNING'}, "Failed to apply some adjustments")
            
        except Exception as e:
            self.report({'ERROR'}, f"Adjustment failed: {str(e)}")
            import traceback
            traceback.print_exc()
        
        return {'FINISHED'}


class YINGHUI_OT_copy_device_id(bpy.types.Operator):
    bl_idname = "yinghui.copy_device_id"
    bl_label = "Copy Device ID"
    bl_description = "Copy device ID to clipboard"
    
    device_id: StringProperty(default="")
    
    def execute(self, context):
        if self.device_id:
            context.window_manager.clipboard = self.device_id
            self.report({'INFO'}, t("msg_device_id_copied"))
        return {'FINISHED'}


class YINGHUI_PT_audio_main(bpy.types.Panel):
    bl_label = "影绘音频动画"
    bl_idname = "YINGHUI_PT_audio_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "影绘音频动画"
    
    def draw(self, context):
        layout = self.layout
        scene = context.scene
        
        auth_mgr = get_auth_manager()
        if not auth_mgr.is_activated():
            self._draw_activation_ui(layout, scene, auth_mgr)
            return
        
        draw_audio_panel(layout, scene)
    
    def _draw_activation_ui(self, layout, scene, auth_mgr):
        box = layout.box()
        box.label(text=t("activation_section"), icon='LOCKED')
        
        device_id = auth_mgr.get_device_id()
        
        device_box = box.box()
        device_box.label(text=t("device_id"), icon='COPY_ID')
        
        row = device_box.row(align=True)
        row.label(text=device_id, icon='COPY_ID')
        op = row.operator("yinghui.copy_device_id", text="", icon='COPYDOWN')
        op.device_id = device_id
        
        box.separator()
        
        code_box = box.box()
        code_box.label(text=t("activation_code"), icon='DECORATE_KEYFRAME')
        
        row = code_box.row()
        row.scale_y = 1.5
        row.prop(scene, "yh_activation_code", text="")
        
        box.separator()
        
        row = box.row()
        row.scale_y = 1.8
        row.operator("yinghui.activate", text=t("activate"), icon='CHECKMARK')


class YINGHUI_OT_activate(bpy.types.Operator):
    bl_idname = "yinghui.activate"
    bl_label = "Activate License"
    bl_description = "Activate the plugin with your activation code"
    
    def execute(self, context):
        scene = context.scene
        code = scene.yh_activation_code.strip()
        
        if not code:
            self.report({'ERROR'}, t("msg_please_enter_code"))
            return {'CANCELLED'}
        
        auth_mgr = get_auth_manager()
        if auth_mgr.activate(code):
            self.report({'INFO'}, t("msg_activation_success"))
            return {'FINISHED'}
        else:
            self.report({'ERROR'}, t("msg_activation_failed"))
            return {'CANCELLED'}


def draw_audio_panel(layout, scene):
    box = layout.box()
    box.label(text=t("audio_section"), icon='FILE_SOUND')
    box.prop(scene, "yh_audio_filepath", text="")
    
    button_row = box.row(align=True)
    button_row.operator("yinghui.import_audio_to_vse", text=t("import_audio_to_vse"), icon='SPEAKER')
    
    box = layout.box()
    box.label(text=t("text_recognition"), icon='TEXT')
    
    text_preview = scene.yh_recognized_text[:50] + "..." if len(scene.yh_recognized_text) > 50 else scene.yh_recognized_text
    if text_preview:
        row = box.row()
        row.label(text=f"{t('current_text')}: {text_preview}")
    
    button_row = box.row(align=True)
    button_row.scale_y = 1.2
    button_row.operator("yinghui.recognize_text", text=t("recognize_text"), icon='VIEWZOOM')
    button_row.operator("yinghui.edit_text_dialog", text=t("edit_text"), icon='TEXT')
    
    box = layout.box()
    box.label(text=t("audio_capture_section"), icon='ARMATURE_DATA')
    box.prop(scene, "yh_audio_target_armature", text=t("target_armature"))
    
    button_row = box.row(align=True)
    button_row.scale_y = 1.5
    button_row.operator("yinghui.generate_from_audio", text=t("start_generation"), icon='PLAY')
    
    if scene.yh_audio_generating:
        box.label(text=t("generating"))
        box.prop(scene, "yh_audio_progress", text=t("generation_progress"), slider=True)
    
    box = layout.box()
    box.label(text=t("audio_adjustment_section"), icon='MODIFIER')
    
    box.prop(scene, "yh_audio_adjustment_range", text=t("adjustment_range"))
    
    if scene.yh_audio_adjustment_range == 'CUSTOM':
        row = box.row(align=True)
        row.prop(scene, "yh_audio_start_frame", text=t("start_frame"))
        row.prop(scene, "yh_audio_end_frame", text=t("end_frame"))
    
    box.label(text=t("smoothing"))
    box.prop(scene, "yh_audio_smoothing", text="")
    
    box.label(text=t("amplitude_adjustment"))
    
    row = box.row(align=True)
    row.label(text=f"{t('amplitude_eyebrow')}:")
    row.prop(scene, "yh_amplitude_eyebrow", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('amplitude_eye_open')}:")
    row.prop(scene, "yh_amplitude_eye_open", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('amplitude_eye_rotation')}:")
    row.prop(scene, "yh_amplitude_eye_rotation", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('amplitude_mouth')}:")
    row.prop(scene, "yh_amplitude_mouth", text="", slider=True)
    
    box.label(text=t("emotion"))
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_happy')}:")
    row.prop(scene, "yh_emotion_happy", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_sad')}:")
    row.prop(scene, "yh_emotion_sad", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_angry')}:")
    row.prop(scene, "yh_emotion_angry", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_surprised')}:")
    row.prop(scene, "yh_emotion_surprised", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_fear')}:")
    row.prop(scene, "yh_emotion_fear", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text=f"{t('emotion_neutral')}:")
    row.prop(scene, "yh_emotion_neutral", text="", slider=True)
    
    box.separator()
    
    box.label(text="Blink Settings:", icon='HIDE_OFF')
    
    row = box.row(align=True)
    row.label(text="Frequency:")
    row.prop(scene, "yh_blink_frequency", text="", slider=True)
    
    row = box.row(align=True)
    row.label(text="Speed:")
    row.prop(scene, "yh_blink_speed", text="", slider=True)
    
    box.separator()
    
    box.label(text="Animation Settings:", icon='ANIM')
    
    row = box.row(align=True)
    row.label(text="Smoothing:")
    row.prop(scene, "yh_animation_smoothing", text="", slider=True)
    
    box.separator()
    
    col = box.column()
    col.scale_y = 1.5
    col.operator("yinghui.apply_audio_adjustments", text=t("apply_audio_adjustments"), icon='CHECKMARK')


def register():
    bpy.utils.register_class(YINGHUI_PT_audio_main)
    bpy.utils.register_class(YINGHUI_OT_copy_device_id)
    bpy.utils.register_class(YINGHUI_OT_activate)
    bpy.utils.register_class(YINGHUI_OT_select_audio)
    bpy.utils.register_class(YINGHUI_OT_edit_text_dialog)
    bpy.utils.register_class(YINGHUI_OT_recognize_text)
    bpy.utils.register_class(YINGHUI_OT_generate_from_audio)
    bpy.utils.register_class(YINGHUI_OT_import_audio_to_vse)
    bpy.utils.register_class(YINGHUI_OT_apply_audio_adjustments)
    
    bpy.types.Scene.yh_activation_code = StringProperty(
        name="Activation Code",
        description="Enter your activation code",
        default=""
    )
    
    bpy.types.Scene.yh_audio_filepath = StringProperty(
        name="Audio File Path",
        description="Select audio file for facial animation",
        subtype='FILE_PATH'
    )
    bpy.types.Scene.yh_audio_duration = FloatProperty(default=0.0)
    bpy.types.Scene.yh_audio_samplerate = IntProperty(default=44100)
    
    bpy.types.Scene.yh_audio_generating = BoolProperty(default=False)
    bpy.types.Scene.yh_audio_progress = FloatProperty(default=0.0, min=0.0, max=1.0)
    
    bpy.types.Scene.yh_recognized_text = StringProperty(
        name="Recognized Text",
        description="Recognized text from audio (can be edited)",
        default=""
    )
    
    bpy.types.Scene.yh_audio_target_armature = bpy.props.PointerProperty(
        name="Target Armature",
        description="Select target armature to apply facial animation",
        type=bpy.types.Object,
        poll=lambda self, obj: obj.type == 'ARMATURE'
    )
    
    bpy.types.Scene.yh_audio_adjustment_range = EnumProperty(
        name="Adjustment Range",
        description="Select animation range to adjust",
        items=[
            ('ALL', 'All Frames', 'Adjust all keyframes'),
            ('CUSTOM', 'Custom Range', 'Adjust keyframes in specified range')
        ],
        default='ALL'
    )
    
    bpy.types.Scene.yh_audio_start_frame = IntProperty(default=1, min=1)
    bpy.types.Scene.yh_audio_end_frame = IntProperty(default=250, min=1)
    
    bpy.types.Scene.yh_audio_smoothing = FloatProperty(default=0.0, min=0.0, max=1.0)
    
    bpy.types.Scene.yh_amplitude_eyebrow = FloatProperty(default=1.0, min=0.0, max=2.0)
    bpy.types.Scene.yh_amplitude_eye_open = FloatProperty(default=1.0, min=0.0, max=2.0)
    bpy.types.Scene.yh_amplitude_eye_rotation = FloatProperty(default=1.0, min=0.0, max=2.0)
    bpy.types.Scene.yh_amplitude_mouth = FloatProperty(default=1.0, min=0.0, max=2.0)
    
    bpy.types.Scene.yh_emotion_happy = FloatProperty(default=0.0, min=0.0, max=1.0)
    bpy.types.Scene.yh_emotion_sad = FloatProperty(default=0.0, min=0.0, max=1.0)
    bpy.types.Scene.yh_emotion_angry = FloatProperty(default=0.0, min=0.0, max=1.0)
    bpy.types.Scene.yh_emotion_surprised = FloatProperty(default=0.0, min=0.0, max=1.0)
    bpy.types.Scene.yh_emotion_fear = FloatProperty(default=0.0, min=0.0, max=1.0)
    bpy.types.Scene.yh_emotion_neutral = FloatProperty(default=0.0, min=0.0, max=1.0)
    
    bpy.types.Scene.yh_blink_frequency = FloatProperty(
        name="Blink Frequency",
        description="Blink frequency multiplier (1.0 = normal, lower = less frequent)",
        default=1.0,
        min=0.2,
        max=3.0
    )
    
    bpy.types.Scene.yh_blink_speed = FloatProperty(
        name="Blink Speed",
        description="Blink animation speed (1.0 = normal, lower = slower)",
        default=0.6,
        min=0.3,
        max=2.0
    )
    
    bpy.types.Scene.yh_animation_smoothing = FloatProperty(
        name="Animation Smoothing",
        description="Overall animation smoothing factor (higher = smoother but slower)",
        default=0.3,
        min=0.0,
        max=0.8
    )


def unregister():
    bpy.utils.unregister_class(YINGHUI_OT_apply_audio_adjustments)
    bpy.utils.unregister_class(YINGHUI_OT_import_audio_to_vse)
    bpy.utils.unregister_class(YINGHUI_OT_generate_from_audio)
    bpy.utils.unregister_class(YINGHUI_OT_recognize_text)
    bpy.utils.unregister_class(YINGHUI_OT_edit_text_dialog)
    bpy.utils.unregister_class(YINGHUI_OT_select_audio)
    bpy.utils.unregister_class(YINGHUI_OT_activate)
    bpy.utils.unregister_class(YINGHUI_OT_copy_device_id)
    bpy.utils.unregister_class(YINGHUI_PT_audio_main)
    
    del bpy.types.Scene.yh_activation_code
    
    del bpy.types.Scene.yh_emotion_neutral
    del bpy.types.Scene.yh_emotion_fear
    del bpy.types.Scene.yh_emotion_surprised
    del bpy.types.Scene.yh_emotion_angry
    del bpy.types.Scene.yh_emotion_sad
    del bpy.types.Scene.yh_emotion_happy
    
    del bpy.types.Scene.yh_blink_frequency
    del bpy.types.Scene.yh_blink_speed
    del bpy.types.Scene.yh_animation_smoothing
    del bpy.types.Scene.yh_amplitude_mouth
    del bpy.types.Scene.yh_amplitude_eye_rotation
    del bpy.types.Scene.yh_amplitude_eye_open
    del bpy.types.Scene.yh_amplitude_eyebrow
    del bpy.types.Scene.yh_audio_smoothing
    del bpy.types.Scene.yh_audio_end_frame
    del bpy.types.Scene.yh_audio_start_frame
    del bpy.types.Scene.yh_audio_adjustment_range
    del bpy.types.Scene.yh_audio_target_armature
    del bpy.types.Scene.yh_recognized_text
    del bpy.types.Scene.yh_audio_progress
    del bpy.types.Scene.yh_audio_generating
    del bpy.types.Scene.yh_audio_samplerate
    del bpy.types.Scene.yh_audio_duration
    del bpy.types.Scene.yh_audio_filepath

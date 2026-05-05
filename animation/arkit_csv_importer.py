import bpy
import csv
import numpy as np
from typing import List, Dict, Optional
from .constants import ARKIT_BLENDSHAPES


class ARKitCSVImporter:
    def __init__(self):
        self.target_armature = None
        self.animation_timestamps = []
        self.sk_animation_lists = []
        self.fps = 30
        self.brow_amplitude = 1.0
        self.eye_blink_amplitude = 1.0
        self.eye_look_amplitude = 1.0
        self.mouth_amplitude = 1.0
        self.overall_smoothing = 0.0
        self.brow_smoothing = 0.0
        self.eye_smoothing = 0.0
        self.mouth_smoothing = 0.0

        self.animate_shapes = True
        self.animate_head_location = False
        self.animate_head_rotation = False
        self.animate_eye_bones = False
        self.mix_mode = 'REPLACE'

    def set_target_armature(self, armature):
        self.target_armature = armature

    def parse_animation_data(self, csv_path, frame_start=1):
        try:
            import bpy

            self.clear_animation_data()

            with open(csv_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile)

                headers = next(reader)

                blendshape_indices = {}
                for i, header in enumerate(headers):
                    if header in ARKIT_BLENDSHAPES:
                        blendshape_indices[header] = i

                if len(blendshape_indices) == 0:
                    return False

                for i, row in enumerate(reader):
                    if not row:
                        continue

                    current_frame = frame_start + i

                    blendshape_values = []
                    for bs_name in ARKIT_BLENDSHAPES:
                        if bs_name in blendshape_indices:
                            col_idx = blendshape_indices[bs_name]
                            if col_idx < len(row):
                                try:
                                    value = float(row[col_idx].strip())
                                except:
                                    value = 0.0
                            else:
                                value = 0.0
                        else:
                            value = 0.0
                        blendshape_values.append(value)

                    self.animation_timestamps.append(current_frame)
                    self.sk_animation_lists.append(blendshape_values)

                return True

        except Exception as e:
            return False

    def _get_blendshape_region(self, bs_name):
        eye_blink_keywords = ['EyeBlink', 'EyeSquint', 'EyeWide']
        eye_look_keywords = ['EyeLook']
        mouth_keywords = ['Mouth', 'Jaw', 'Cheek', 'Tongue']
        brow_keywords = ['Brow']

        for kw in eye_blink_keywords:
            if kw in bs_name:
                return 'eye_blink'
        for kw in eye_look_keywords:
            if kw in bs_name:
                return 'eye_look'
        for kw in mouth_keywords:
            if kw in bs_name:
                return 'mouth'
        for kw in brow_keywords:
            if kw in bs_name:
                return 'brow'
        return 'other'

    def _apply_amplitude_to_data(self, data, bs_name):
        region = self._get_blendshape_region(bs_name)

        amplitude = 1.0

        if region == 'brow':
            amplitude = self.brow_amplitude
        elif region == 'eye_blink':
            amplitude = self.eye_blink_amplitude
        elif region == 'eye_look':
            amplitude = self.eye_look_amplitude
        elif region == 'mouth':
            amplitude = self.mouth_amplitude

        if amplitude == 1.0:
            return data

        return data * amplitude

    def _get_smoothing_for_region(self, bs_name):
        region = self._get_blendshape_region(bs_name)

        smoothing = self.overall_smoothing

        if region == 'brow':
            smoothing = max(smoothing, self.brow_smoothing)
        elif region in ['eye_blink', 'eye_look']:
            smoothing = max(smoothing, self.eye_smoothing)
        elif region == 'mouth':
            smoothing = max(smoothing, self.mouth_smoothing)

        return smoothing

    def _smooth_animation_data(self, data, smoothing_strength):
        if smoothing_strength <= 0.0 or len(data) <= 1:
            return data

        import numpy as np

        alpha = 1.0 - smoothing_strength
        smoothed = np.copy(data)

        for i in range(1, len(smoothed)):
            smoothed[i] = alpha * smoothed[i] + (1 - alpha) * smoothed[i-1]

        return smoothed

    def clear_animation_data(self):
        self.animation_timestamps = []
        self.sk_animation_lists = []

    def apply_animation(self, replace_action=False):
        if not self.target_armature:
            return False

        try:
            import bpy
            import numpy as np
            from bpy_extras import anim_utils
            from mathutils import Vector

            bone_action_name = "ARKit_Bone_Animation"
            bone_action = self._get_action(bone_action_name, replace=replace_action, id_type='OBJECT', name=self.target_armature.name)
            bone_action.use_fake_user = True

            if not self.target_armature.animation_data:
                self.target_armature.animation_data_create()

            self.target_armature.animation_data.action = bone_action

            slot = None
            if bpy.app.version >= (4, 4, 0):
                if self.target_armature.animation_data:
                    slot = self.target_armature.animation_data.action_slot
                if slot is None:
                    slot = bone_action.slots.new(id_type='OBJECT', name=self.target_armature.name)
                if self.target_armature.animation_data:
                    self.target_armature.animation_data.action_slot = slot

            fcurves = self._get_action_fcurves(bone_action, slot, id=self.target_armature, ensure=True)

            sk_animation_lists = np.array(self.sk_animation_lists)

            bone_motion_data = {}

            crig_version = self.target_armature.get('ctrl_rig_version', 1.0)

            # 预计算需要跳过的blendshapes
            skip_blendshapes = set()
            if crig_version > 1.2:
                skip_blendshapes.update(['EyeLookUpRight', 'EyeLookDownRight', 'EyeLookInRight', 'EyeLookOutRight'])

            # 批量处理blendshapes
            for i, bs_name in enumerate(ARKIT_BLENDSHAPES):
                if bs_name in skip_blendshapes:
                    continue

                dp, array_index, max_range, min_range, bone_range, main_dir, bone_name = self._get_bone_animation_data(bs_name, self.target_armature)

                if not dp or bone_name is None:
                    continue

                try:
                    anim_values = sk_animation_lists[:, i]
                except IndexError:
                    continue

                anim_values = self._apply_amplitude_to_data(anim_values, bs_name)

                smoothing = self._get_smoothing_for_region(bs_name)
                anim_values = self._smooth_animation_data(anim_values, smoothing)

                sk_max = 1.0
                sk_min = 0.0

                # 优化时间戳和动画值的组合
                kf_data = np.column_stack((self.animation_timestamps, anim_values))
                scaled_kf_data = self._scale_to_new_range(
                    kf_data,
                    min_range, max_range,
                    sk_max, sk_min,
                    bone_range, main_dir
                )

                self._populate_motion_data_dict(dp, array_index, scaled_kf_data, bone_motion_data)

            keyframes_added = False

            # 批量处理关键帧
            fcurve_cache = {}
            for motion_id, motion_data in bone_motion_data.items():
                data = motion_data['kf_data']
                dp = motion_data['data_path']
                array_index = motion_data['array_index']

                # 缓存fcurve，避免重复查找
                cache_key = (dp, array_index)
                if cache_key not in fcurve_cache:
                    fcurve_cache[cache_key] = self._get_fcurve_from_bpy_struct(fcurves, dp=dp, array_index=array_index, replace=False)
                fc = fcurve_cache[cache_key]

                self._populate_keyframe_points_from_np_array(fc, data, add=True, join_with_existing=self.mix_mode == 'MIX')

                keyframes_added = True

            if self.animation_timestamps:
                bpy.context.scene.frame_end = max(bpy.context.scene.frame_end, max(self.animation_timestamps))

            if bpy.context.active_object != self.target_armature:
                bpy.context.view_layer.objects.active = self.target_armature
                self.target_armature.select_set(True)
            bpy.ops.object.mode_set(mode='POSE')

            self._force_update_scene()

            if self.target_armature.animation_data:
                self.target_armature.animation_data.action = bone_action
                if hasattr(self.target_armature.animation_data, 'action_slot') and slot:
                    self.target_armature.animation_data.action_slot = slot

            return keyframes_added

        except Exception as e:
            import traceback
            traceback.print_exc()
            return False

    def _get_action(self, action_name, replace=False, id_type='OBJECT', name=None):
        import bpy

        action = bpy.data.actions.get(action_name)
        if action and replace:
            bpy.data.actions.remove(action, do_unlink=True)
            action = None
        if not action:
            action = bpy.data.actions.new(name=action_name)
            if bpy.app.version >= (4, 4, 0):
                if name:
                    action.slots.new(id_type=id_type, name=name)
                else:
                    action.slots.new(id_type=id_type, name=action_name)
        return action

    def _get_action_fcurves(self, action, slot=None, id=None, id_type='OBJECT', ensure=False):
        import bpy
        from bpy_extras import anim_utils

        if bpy.app.version >= (4, 4, 0):
            id_type = id.id_type if id is not None else id_type
            if slot is None:
                slot = self._action_get_first_suitable_slot(action, id_type)
                if slot is None and ensure:
                    slot = action.slots.new(id_type=id_type, name=id.name if id is not None else "DefaultSlot")
                elif slot is None:
                    return []

            channelbag = anim_utils.action_get_channelbag_for_slot(action, slot)
            if not channelbag:
                if ensure:
                    channelbag = self._action_ensure_channelbag_for_slot(action, slot)
                else:
                    return []

            return channelbag.fcurves

        if hasattr(action, 'fcurves'):
            return action.fcurves
        else:
            return []

    def _action_get_first_suitable_slot(self, action, target_id_type='OBJECT'):
        import bpy
        from bpy_extras import anim_utils

        if bpy.app.version >= (5, 0, 0):
            return anim_utils.action_get_first_suitable_slot(action, target_id_type)
        else:
            if not action:
                return None
            slot_types = ('UNSPECIFIED', target_id_type)
            for slot in action.slots:
                if slot.target_id_type in slot_types:
                    return slot
            return None

    def _action_ensure_channelbag_for_slot(self, action, slot):
        import bpy
        from bpy_extras import anim_utils

        if bpy.app.version >= (5, 0, 0):
            return anim_utils.action_ensure_channelbag_for_slot(action, slot)
        else:
            return anim_utils._ensure_channelbag_exists(action, slot)

    def _get_bone_animation_data(self, shape_key_name, c_rig):
        import bpy
        from mathutils import Vector

        driver_dict = self._get_control_rig_driver_dict(c_rig)

        sk_name_lower = shape_key_name[0].lower() + shape_key_name[1:]
        dr_info = driver_dict.get(sk_name_lower)

        if not dr_info:
            dr_info = driver_dict.get(shape_key_name)

        if not dr_info:
            dr_info = self._get_default_driver_info_dict(shape_key_name)

        bone_name, transform_type, _transform_space = self._get_bone_settings_from_driver_dict(dr_info)

        pose_bone = c_rig.pose.bones.get(bone_name)
        if not pose_bone:
            pose_bone = c_rig.pose.bones.get('c_slider_ref')

        if not pose_bone:
            return None, None, None, None, None, None, None

        transform, axis = transform_type.split('_')
        array_index = {'X': 0, 'Y': 1, 'Z': 2, 'AVG': 0}[axis]
        driver_data_path = {'LOC': 'location', 'ROT': 'rotation_euler', 'SCALE': 'scale'}[transform]
        dp = f'pose.bones["{bone_name}"].{driver_data_path}'

        max_range, min_range = self._get_pose_bone_range_from_limit_constraint(pose_bone)

        if not min_range and max_range:
            pass

        max_range, min_range = max_range[array_index], min_range[array_index]

        bone_range = dr_info.get('range')
        main_dir = dr_info.get('main_dir', -1)

        return dp, array_index, max_range, min_range, bone_range, main_dir, bone_name

    def _get_control_rig_driver_dict(self, control_rig):
        ctrl_rig_version = control_rig.get('ctrl_rig_version', 1.0)
        driver_dict = self._control_rig_drivers_dict

        if ctrl_rig_version > 1.3:
            driver_dict.update(self._get_eye_2d_driver_dict(control_rig))

        if ctrl_rig_version > 1.5:
            driver_dict.update(self._update_drivers_1_6())
        
        if ctrl_rig_version > 1.7:
            driver_dict.update(self._get_tongue_2d_driver_dict(control_rig))

        return driver_dict

    def _get_default_driver_info_dict(self, expression_name, range='all'):
        return {
            'variables': {
                'var': {
                    'bone_name': f'c_{expression_name}_slider',
                    'transform_type': 'LOC_Y',
                    'transform_space': 'LOCAL_SPACE',
                },
            },
            'range': range,
            'main_dir': 1,
        }

    def _get_bone_settings_from_driver_dict(self, dr_info):
        bone_name = transform_type = transform_space = None
        vars = dr_info.get('variables')
        if vars:
            var = vars.get('var')
            if var:
                bone_name = var.get('bone_name')
                transform_type = var.get('transform_type')
                transform_space = var.get('transform_space')
        return bone_name, transform_type, transform_space

    def _get_pose_bone_range_from_limit_constraint(self, pose_bone):
        from mathutils import Vector
        max_val = min_val = None
        if pose_bone is None:
            return max_val, min_val
        for c in pose_bone.constraints:
            if c.type in ('LIMIT_LOCATION', 'LIMIT_ROTATION', 'LIMIT_SCALE'):
                max_val = Vector((c.max_x, c.max_y, c.max_z))
                min_val = Vector((c.min_x, c.min_y, c.min_z))
                break
        return max_val, min_val

    def _scale_to_new_range(self, kf_data, min_range, max_range, sk_max, sk_min, range_type, main_dir=1):
        import numpy as np

        frames = kf_data[:, 0]
        data = kf_data[:, 1]

        if range_type == 'pos':
            pass
        elif range_type == 'neg':
            max_range = min_range
        if range_type == 'all':
            if main_dir == -1:
                max_range = min_range

        min_range = 0

        scaled_data = ((max_range - min_range) * ((data - sk_min)) / (sk_max - sk_min)) + min_range
        recombined_data = np.vstack((frames, scaled_data)).T

        return recombined_data

    def _populate_motion_data_dict(self, dp, array_index, new_kf_data, bone_motion_data=None):
        if bone_motion_data is None:
            bone_motion_data = {}

        if not isinstance(array_index, list):
            array_index = [array_index]

        for i in array_index:
            fcurve_identifier = f'{dp}_{i}'
            motion_data = bone_motion_data.get(fcurve_identifier)

            if motion_data and 'scale' not in dp:
                try:
                    motion_data['kf_data'][:, 1] += new_kf_data[:, 1]
                except ValueError:
                    pass
            else:
                bone_motion_data[fcurve_identifier] = {
                    'data_path': dp,
                    'array_index': i,
                    'kf_data': new_kf_data,
                }

        return bone_motion_data

    def _get_fcurve_from_bpy_struct(self, fcurves_struct, dp='', array_index=-1, replace=False):
        fc = fcurves_struct.find(dp, index=array_index)
        if fc:
            if replace:
                fcurves_struct.remove(fc)
                fc = fcurves_struct.new(data_path=dp, index=array_index)
        else:
            fc = fcurves_struct.new(data_path=dp, index=array_index)
        return fc

    def _populate_keyframe_points_from_np_array(self, fc, data, attr='co', add=False, join_with_existing=True):
        import numpy as np
        import bpy

        result = False
        if not fc:
            return False
        elif isinstance(data, np.ndarray) is False:
            return False
        elif data.size == 0:
            return False

        if add:
            # First build a dictionary to easily find existing keyframes
            existing_kfs = {}
            for kf in fc.keyframe_points:
                existing_kfs[kf.co[0]] = kf

            # Process new keyframe data one by one
            for i in range(data.shape[0]):
                frame_num = data[i, 0]
                value = data[i, 1]

                if frame_num in existing_kfs:
                    # Update existing keyframe
                    existing_kfs[frame_num].co[1] = value
                    if bpy.app.version >= (4, 2, 0):
                        existing_kfs[frame_num].type = 'KEYFRAME'
                else:
                    # Add new keyframe
                    kf = fc.keyframe_points.insert(frame_num, value)
                    if bpy.app.version >= (4, 2, 0):
                        kf.type = 'KEYFRAME'

            result = True
        else:
            # Original behavior: completely replace
            self._clear_fcurve_kf_points(fc)
            count = data.shape[0]
            fc.keyframe_points.add(count=count)

            if data.shape[0] == len(fc.keyframe_points):
                fc.keyframe_points.foreach_set(attr, data.flatten())

                if bpy.app.version >= (4, 2, 0):
                    for kf in fc.keyframe_points:
                        kf.type = 'KEYFRAME'

                result = True

        fc.update()
        return result

    def _clear_fcurve_kf_points(self, fc):
        kf_count = len(fc.keyframe_points)
        for _ in range(kf_count):
            kf = fc.keyframe_points[-1]
            fc.keyframe_points.remove(kf, fast=True)

    def _force_update_scene(self):
        import bpy

        bpy.context.view_layer.update()

        dg = bpy.context.evaluated_depsgraph_get()
        dg.update()

    @property
    def _control_rig_drivers_dict(self):
        return {
            'eyeBlinkLeft': {'variables': {'var': {'bone_name': 'c_eyelid_upper.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeLookDownLeft': {'variables': {'var': {'bone_name': 'c_eye.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'eyeLookInLeft': {'variables': {'var': {'bone_name': 'c_eye.L', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'eyeLookOutLeft': {'variables': {'var': {'bone_name': 'c_eye.L', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeLookUpLeft': {'variables': {'var': {'bone_name': 'c_eye.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeSquintLeft': {'variables': {'var': {'bone_name': 'c_eyelid_lower.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'eyeWideLeft': {'variables': {'var': {'bone_name': 'c_eyelid_upper.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'eyeBlinkRight': {'variables': {'var': {'bone_name': 'c_eyelid_upper.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeLookDownRight': {'variables': {'var': {'bone_name': 'c_eye.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'eyeLookInRight': {'variables': {'var': {'bone_name': 'c_eye.R', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeLookOutRight': {'variables': {'var': {'bone_name': 'c_eye.R', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'eyeLookUpRight': {'variables': {'var': {'bone_name': 'c_eye.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'eyeSquintRight': {'variables': {'var': {'bone_name': 'c_eyelid_lower.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'eyeWideRight': {'variables': {'var': {'bone_name': 'c_eyelid_upper.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'jawForward': {'variables': {'var': {'bone_name': 'c_jaw_target', 'transform_type': 'LOC_Z', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'jawLeft': {'variables': {'var': {'bone_name': 'c_jaw_target', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'jawRight': {'variables': {'var': {'bone_name': 'c_jaw_target', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'jawOpen': {'variables': {'var': {'bone_name': 'c_jaw_target', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthClose': {'variables': {'var': {'bone_name': 'c_lips_closed', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos', 'main_dir': 1,},
            'mouthFunnel': {'variables': {'var': {'bone_name': 'c_mouthFunnel_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthPucker': {'variables': {'var': {'bone_name': 'c_mouthPucker_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthRight': {'variables': {'var': {'bone_name': 'c_mouth_controller', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'mouthLeft': {'variables': {'var': {'bone_name': 'c_mouth_controller', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'mouthSmileLeft': {'variables': {'var': {'bone_name': 'c_lips_corner.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'mouthSmileRight': {'variables': {'var': {'bone_name': 'c_lips_corner.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'mouthFrownRight': {'variables': {'var': {'bone_name': 'c_lips_corner.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'mouthFrownLeft': {'variables': {'var': {'bone_name': 'c_lips_corner.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',},
            'mouthDimpleLeft': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.L', 'transform_type': 'LOC_Z', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthDimpleRight': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.R', 'transform_type': 'LOC_Z', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthStretchLeft': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.L', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthStretchRight': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.R', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthRollLower': {'variables': {'var': {'bone_name': 'c_lips_lower_roll', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthRollUpper': {'variables': {'var': {'bone_name': 'c_lips_upper_roll', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthShrugLower': {'variables': {'var': {'bone_name': 'c_lips_lower', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthShrugUpper': {'variables': {'var': {'bone_name': 'c_lips_upper', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthPressLeft': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthPressRight': {'variables': {'var': {'bone_name': 'c_lips_corner_adjust.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthLowerDownLeft': {'variables': {'var': {'bone_name': 'c_lips_outer_lower.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthLowerDownRight': {'variables': {'var': {'bone_name': 'c_lips_outer_lower.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
            'mouthUpperUpLeft': {'variables': {'var': {'bone_name': 'c_lips_outer_upper.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'mouthUpperUpRight': {'variables': {'var': {'bone_name': 'c_lips_outer_upper.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'browDownLeft': {'variables': {'var': {'bone_name': 'c_brow_inner.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'browDownRight': {'variables': {'var': {'bone_name': 'c_brow_inner.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'browInnerUp': {'variables': {'var': {'bone_name': 'c_eyebrow_mid', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'browOuterUpLeft': {'variables': {'var': {'bone_name': 'c_brow_outer.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'browOuterUpRight': {'variables': {'var': {'bone_name': 'c_brow_outer.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'cheekPuff': {'variables': {'var': {'bone_name': 'c_cheekPuff_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'cheekSquintLeft': {'variables': {'var': {'bone_name': 'c_cheek_upper.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'cheekSquintRight': {'variables': {'var': {'bone_name': 'c_cheek_upper.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'noseSneerLeft': {'variables': {'var': {'bone_name': 'c_nose_sneer.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'noseSneerRight': {'variables': {'var': {'bone_name': 'c_nose_sneer.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},
            'tongueOut': {'variables': {'var': {'bone_name': 'c_tongueOut_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueUp': {'variables': {'var': {'bone_name': 'c_tongueUp_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueDown': {'variables': {'var': {'bone_name': 'c_tongueDown_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueBack': {'variables': {'var': {'bone_name': 'c_tongueBack_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueTwistLeft': {'variables': {'var': {'bone_name': 'c_tongueTwistLeft_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueTwistRight': {'variables': {'var': {'bone_name': 'c_tongueTwistRight_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueLeft': {'variables': {'var': {'bone_name': 'c_tongueLeft_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueRight': {'variables': {'var': {'bone_name': 'c_tongueRight_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueWide': {'variables': {'var': {'bone_name': 'c_tongueWide_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueThin': {'variables': {'var': {'bone_name': 'c_tongueThin_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueCurlUp': {'variables': {'var': {'bone_name': 'c_tongueCurlUp_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'tongueCurlDown': {'variables': {'var': {'bone_name': 'c_tongueCurlDown_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': 1,},
            'lowerTeethOpen': {'variables': {'var': {'bone_name': 'c_LowerTeethOpen_slider', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'all', 'main_dir': -1,},
        }

    def _get_eye_2d_driver_dict(self, control_rig):
        driver_dict = {}
        mocap2dtarget = control_rig.pose.bones.get('c_LookAt2D_slider2d')
        driver_dict['eyeLookUpLeft'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
        driver_dict['eyeLookDownLeft'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
        driver_dict['eyeLookInLeft'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
        driver_dict['eyeLookOutLeft'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
        driver_dict['eyeLookUpRight'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
        driver_dict['eyeLookDownRight'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
        driver_dict['eyeLookInRight'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
        driver_dict['eyeLookOutRight'] = {'variables': {'var': {'bone_name': f'{mocap2dtarget.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
        return driver_dict

    def _update_drivers_1_6(self):
        driver_dict = {'noseSneerLeft': {'variables': {'var': {'bone_name': 'c_nose_sneer.L', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}, 'noseSneerRight': {'variables': {'var': {'bone_name': 'c_nose_sneer.R', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',},}
        return driver_dict
    
    def _get_tongue_2d_driver_dict(self, control_rig):
        driver_dict = {}
        tongue_2d_target = control_rig.pose.bones.get('c_TongueTip_slider2d')
        if tongue_2d_target:
            driver_dict['tongueUp'] = {'variables': {'var': {'bone_name': f'{tongue_2d_target.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
            driver_dict['tongueDown'] = {'variables': {'var': {'bone_name': f'{tongue_2d_target.name}', 'transform_type': 'LOC_X', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
            driver_dict['tongueLeft'] = {'variables': {'var': {'bone_name': f'{tongue_2d_target.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'pos',}
            driver_dict['tongueRight'] = {'variables': {'var': {'bone_name': f'{tongue_2d_target.name}', 'transform_type': 'LOC_Y', 'transform_space': 'LOCAL_SPACE',},}, 'range': 'neg',}
        return driver_dict

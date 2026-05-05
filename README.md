# 影绘音频动画 (Yinghui Audio Animation)

Blender 音频转口型动画插件，支持中文语音识别与情感分析，自动生成面部动画。

## 功能特性

- **中文语音识别**：基于 BcutASR 实现高精度中文语音转文字
- **拼音音素映射**：汉字→拼音→声母/韵母分解，覆盖 60+ 中文音素
- **ARKit Blendshape 驱动**：音素到面部形变键的逐帧映射与平滑插值
- **情绪检测**：音频声学特征（MFCC/基频/能量/频谱）+ 文本关键词双层融合
- **逐帧动画生成**：自动生成 Blender 骨骼与形变键关键帧

## 技术架构

```
音频输入 → 特征提取(Librosa) → ASR语音识别(BcutASR)
    → 拼音转换(PyPinyin) → 音素分解 → Blendshape映射
    → 情绪检测(声学+文本) → Blender动画驱动
```

## 兼容性

- Blender 4.0+

## 开发方式

本插件全程基于 Claude Code 进行 AI 辅助开发，日均 Token 消耗约 5000 万 - 1 亿。

## 许可

Copyright (c) 2025 老齐玩3D. All rights reserved. 详见 [LICENSE](LICENSE) 文件。

第三方开源组件声明详见 [THIRD-PARTY.md](THIRD-PARTY.md)。

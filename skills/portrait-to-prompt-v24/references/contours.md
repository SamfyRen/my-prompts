# 读数与核对方法

在有 Python、MediaPipe Tasks、NumPy、Pillow 的本地环境中使用。使用官方 [Face Landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) 的 [模型文件](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)。仅下载模型，图片不上传。首次使用可在隔离环境中安装 mediapipe 和 pillow，模型路径优先采用用户已有的本地副本。脚本不会在线查找模型。

从技能目录调用以下命令，替换为实际绝对路径，指定新的输出目录。输出为每张图同名的 .measure.json，已存在时拒绝覆盖。不同路径下的同名图片使用不同的输出目录。
    
    python scripts/measure.py "face_landmarker.task" "photo.png" --out "run-01"

脚本针对单张单人图。在多种取景范围重复定位，用分量中位数计算 metrics。points 保存用于检查的像素位置，lines 给出连接顺序，spread 为取景变化范围，runs 是有效检测次数，并非独立试验。缺模型或检测失败时保留纯视觉版并说明情况，不虚构读数。大侧脸、闭眼、强遮挡也不要勉强测量。

## 从初稿到基础比例版

- gap_eye 是两内眼角距离除以单眼平均宽，nose_gap 是两鼻翼间距除以内眼角距离。mouth_nose 表示口宽相对于鼻宽。三项互相校验，不足以区分时不写数字。eye_open 是上下眼睑中部间距与平均眼宽之比，lip_height 是含唇缝的整体纵向高度除以口宽，舌、齿或张口会干扰唇厚判断。
- 对照原图查看落点，眼线末端、鼻翼阴影、唇妆边界常有偏差。机器与目测冲突时优先保留可见的粗略关系。每一处改动都要在同一文本中检查冲突，不更新与比例无关的段落。

## 从基础版到轮廓版

- 每只眼按画面从左到右连接两个眼角，连线长度为单位，算出上下睑离线的最大垂直距离。upper_arc 和 lower_arc 为双眼平均。peak_l、peak_r 是上弧最高点距画面左端的相对落点。gaze 是两眼虹膜中心在各自眼角连线上的平均投影，0 为画面左端，1 为右端。分别看 iris_l 与 iris_r，避免把单眼定位误差写成斜视。观察到的弧度是二维投影。
- nose_drop 是鼻底中央相对鼻翼连线的下落除以鼻宽。lip_bow 是唇峰中央凹口的相对深度。seam_depth 仅在闭唇时近似表示唇缝中点下落，张嘴时是上唇内缘，不应当成唇缝。检查 seam 的折点与走向，保留清楚的不对称。
- 下颌计算用左右眼角中点连线校正倾斜，按脸侧折线与横线的交点比较宽度。jaw_mouth 是嘴角高度处脸宽相对两侧颊点间距，jaw_half 和 jaw_low 分别是从颏底向上到口角的二分之一、五分之一高度处宽度除以口角处脸宽。把宽度变化写成先缓后急或转折位置，别把一个比值当成完整下巴形状。
- 局部线条只挑最有辨识度的几处。实测对照时使用相同程序检查原照和生成图，事先确定评估内容。分开判断长相、美感与神态，任何单一数值都不能证明身份还原。

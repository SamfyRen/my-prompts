# 特效索引

仅在本次任务确需特效时读取。索引用于选少量条目；选定后必须读条目完整正文，不能只凭标题编写。
条目实例中的人物、方向、时长、颜色和结果均不是当前项目默认值。

完整库：[独立特效库](effects-library.md)。本索引不是第二份规则或正文。
使用 `scripts/read_library.py effects --guide` 读取本库调用规则和取用后检查；使用 `--ids 编号1 编号2` 只取所需完整条目，使用 `--sources 来源编号` 核对来源。
没有 Python 时，直接在对应库文件查找行首编号并读取至下一个同级编号或章节；不必全文加载。


## 00 调用规则


## 01 检索入口


## 02 粒子与运动

- P01 脉冲发射  Burst emission
- P02 粒子生命周期衰减  Particle lifetime and decay
- P03 运动拖尾  Motion trail
- P04 速度场平流  Advection
- P05 阻力与随风减速  Drag
- P06 抛射轨迹  Ballistic trajectory
- P07 碰撞触发次级粒子  Collision-triggered secondary emission
- P08 局部旋涡携粒  Localized vortical particle transport

## 03 烟雾云尘

- G01 体积密度分层  Volumetric density layering
- G02 团簇翻卷  Billowing
- G03 浮力上升  Buoyant rise
- G04 湍流多尺度扰动  Turbulence
- G05 涡量与卷吸  Vorticity and entrainment
- G06 烟雾消散  Dissipation
- G07 障碍绕流与尾流  Flow separation and wake
- G08 触地尘浪前沿  Impact-driven dust front

## 04 火焰燃烧与爆炸

- F01 持续燃烧火舌  Sustained combustion flame
- F02 表面燃烧前沿  Flame spread front
- F03 沿分支路径燃烧  Branching path-bound flame spread
- F04 定向火焰喷流  Flame jet
- F05 单次爆燃膨胀  Single combustion burst
- F06 介质显影的冲击前沿  Medium-revealed blast front
- F07 余烬与火星携烟  Embers and sparks with smoke
- F08 熄焰与残留烟气  Flame extinction and residual smoke

## 05 液体与波浪

- L01 接触涟漪传播  Contact-generated ripples
- L02 长涌浪与短波叠加  Swell and wind-wave superposition
- L03 破碎浪与卷落浪唇  Breaking wave and curling lip
- L04 白水分层  Whitewater
- L05 液滴喷溅与雾化  Splash and atomization
- L06 液膜拉伸与断裂  Liquid sheet breakup
- L07 船首波与尾流  Bow wave and wake
- L08 黏性拉丝与铺展  Viscous stretching and spreading

## 06 破坏冲击与碎屑

- D01 混凝土块体破裂  Concrete fracture and chipping
- D02 玻璃放射与环形裂纹  Radial and concentric glass cracking
- D03 顺纹木材劈裂  Wood splitting along grain
- D04 金属塑性凹折  Plastic deformation
- D05 金属拉伸撕裂  Ductile tearing
- D06 支撑失效与连续坍塌  Support failure and progressive collapse
- D07 分级碎屑与二次碰撞  Debris hierarchy and secondary impacts
- D08 撞击坑与抛掷堆积  Impact crater and ejecta deposition
- D09 局部腐蚀与材料逐步损失  Localized material erosion

## 07 电弧与放电

- E01 分叉放电通道  Branched lightning channel
- E02 短寿命电弧闪烁  Short-lived arcing
- E03 贴面爬行电弧  Surface-following arc
- E04 雷光与迟到雷声  Lightning flash and delayed thunder
- E05 不规则雷电团  Irregular arc volume
- E06 多源连续电击  Repeated multi-source strikes
- E07 最后齐发的多路电击  Simultaneous terminal volley
- E08 沿路径前进的脉冲光  Travelling light pulse

## 08 虚构场与组织运动

- N01 分层能量束  Layered energy beam
- N02 薄片弧形冲击面  Curved sheet wavefront
- N03 受击曲面屏障  Deforming protective shell
- N04 构件翻卷组成的洪流  Rolling component wave
- N05 逐层展开的立体阵列  Layered radial array
- N06 持续倾泻的实体瀑流  Continuous falling component stream
- N07 非接触局部崩解  Localized non-contact disintegration
- N08 悬浮场的可见证据  Visible levitation cues
- N09 附着印记的延后激活  Delayed activation of surface marks
- N10 驻留轨迹组成的空间网  Persistent path lattice
- N11 向内推进的闭合边界  Inward moving boundary enclosure
- N12 局部向下压缩场  Localized downward compression field
- N13 虚构吸引场的汇入轨迹  Fictional attraction field
- N14 双方作用前沿的拉锯  Competing Fronts Design

## 09 光学与体积照明

- O01 体积散射  Volumetric Scattering
- O02 光束与体积阴影  Light Shafts and Volumetric Shadows
- O03 高亮辉光  Bloom
- O04 镜头眩光  Lens Flare
- O05 横向光条与眩光组合  Horizontal Flare Streak Design
- O06 景深与散景  Depth of Field and Bokeh
- O07 方向性运动模糊  Motion Blur
- O08 镜头色差  Chromatic Aberration

## 10 材质反射与折射

- M01 菲涅耳反射  Fresnel Reflection
- M02 粗糙度与高光宽度  Surface Roughness and Specular Highlight
- M03 折射与色散  Refraction and Dispersion
- M04 焦散  Caustics
- M05 次表面散射  Subsurface Scattering
- M06 各向异性高光  Anisotropic Specular Reflection
- M07 薄膜干涉虹彩  Thin-film Interference / Iridescence
- M08 自发光与环境投光分层  Emission and Interactive Lighting

## 11 合成透明度与主体提取

- C01 透明度遮罩与边缘提取  Alpha Matte
- C02 直通与预乘边缘一致性  Straight and Premultiplied Alpha
- C03 前景遮挡与保留遮罩  Holdout / Occlusion Matte
- C04 边缘光包裹  Light Wrap
- C05 接触阴影与落地融合  Contact Shadow Integration
- C06 按深度分层合成  Depth-aware / Deep Compositing
- C07 局部折射扰动合成  Localized Refraction Distortion Design
- C08 亮部加合与暗部保留  Additive Glow Integration
- C09 时间回声与逐层残像  Temporal echo

## 12 形态与状态转化

- T01 形态插值  Morphing / Blend Shapes
- T02 表面隆起与结构生长  Surface Displacement Growth Design
- T03 生物或机械分阶段展开  Staged Anatomical or Mechanical Transformation
- T04 沿表面剥离的消散  Surface Disintegration Design
- T05 分层凝聚成形  Layered Materialization Design
- T06 固体液化过渡  Solid-to-Liquid Transition Design
- T07 扫描带逐区显影  Scan-band Reveal Design
- T08 数字错位与短暂重构  Glitch Displacement Design
- T09 沿接触面推进的结冰前沿  Advancing frost and ice front

## 13 风格化视觉

- Y01 分区平涂卡通着色  Cel / Toon Shading
- Y02 手绘拖形与速度线  Smear-frame and Speed-line Design
- Y03 短促冲击帧  Impact-frame Design
- Y04 定格材质与步进节奏  Stop-motion Look
- Y05 水墨晕染与留白运动  Ink-wash Motion Design
- Y06 水彩湿画与色块流动  Watercolor Wet-on-wet Design
- Y07 网点印刷与色版错位  Halftone and Print-registration Design
- Y08 剪纸分件与层叠视差  Cut-out Animation

## 14 天气与大范围环境

- W01 分层雨幕  Layered rainfall
- W02 风雪与积雪变化  Wind-driven snow
- W03 冰雹落地弹跳  Hail impact
- W04 推进的沙尘墙  Advancing dust wall
- W05 龙卷的漏斗与碎屑区  Tornado condensation funnel
- W06 水龙卷的水面喷雾环  Waterspout spray ring
- W07 分区雷暴场景  Localized thunderstorm activity
- W08 极光帘幕  Auroral curtain

## 15 组合方法与镜头取舍

- Q01 无特效的表演镜头
- Q02 短促实体撞击
- Q03 大型结构连续坍塌
- Q04 有燃料路径的分支点燃
- Q05 液体冲击与波浪
- Q06 不规则电弧聚能体
- Q07 多源持续攻击与末次爆发
- Q08 立体阵列逐层展开
- Q09 阵列供给连续瀑流
- Q10 构件洪流越过大范围地形
- Q11 整体防护与局部连续碰撞
- Q12 无接触作用与透明形态
- Q13 巨大物体从介质中显露
- Q14 风格化冲击与转场
- Q15 随动作收放的附着能量
- Q16 双源接触后收缩并分层释放
- Q17 已设映像的显现与动作同步
- Q18 巨型阵列与持续命中的分镜配合

## 16 取用后的检查


## 17 专业来源与支持范围

- S-P01 SideFX — Particle Trail
- S-P02 SideFX — POP Advect by Volumes
- S-P03 SideFX — POP Drag
- S-P04 SideFX — Ballistic Path
- S-P05 SideFX — POP Collision Behavior
- S-G01 SideFX — Pyro Solver Sparse
- S-G02 SideFX — Pyro look development
- S-G03 SideFX — Pyro effects smoke and flames
- S-F01 SideFX — Introduction to Pyro
- S-F02 SideFX — Pyro Source Spread
- S-L01 SideFX — Particle fluids
- S-L02 SideFX — Whitewater Source
- S-L03 SideFX — Ripple Solver SOP
- S-L04 SideFX — Ocean spectra
- S-L05 SideFX — FLIP Solver
- S-D01 SideFX — Working with concrete
- S-D02 SideFX — Working with glass
- S-D03 SideFX — Working with wood
- S-D04 SideFX — Constraints
- S-D05 SideFX — Bending and breaking
- S-D06 SideFX — Debris Source
- S-E1 SideFX Labs Lightning
- S-E2 Epic Games Beam Effect
- S-E3 NOAA Determining distance to a Thunderstorm
- S-N1 SideFX POP Curve Force
- S-N2 Epic Games Physically Based Materials
- S-W1 NOAA Types of Weather Phenomena
- S-W2 National Weather Service Dust Storms and Haboobs
- S-W3 National Weather Service Tornado Life Cycle
- S-W4 National Weather Service About Waterspouts
- S-W5 NOAA Space Weather Prediction Center Aurora
- S-O01 Epic Games — Volumetric Fog
- S-O02 Epic Games — Bloom
- S-O03 Epic Games — Post Process Effects
- S-O04 Adobe — Alpha channel interpretation: premultiplied or straight
- S-O05 Foundry Nuke — LightWrap
- S-O06 SideFX — Principled Shader Core
- S-O07 Foundry Nuke — Deep Compositing
- S-O08 Epic Games — Using Refraction
- S-O09 Epic Games — Using Fresnel in Your Materials
- S-O10 SideFX — Principled Shader 2.0
- S-O11 SideFX — MtlX Standard Surface
- S-O12 NVIDIA Omniverse — Thin Film
- S-O13 SideFX — Toon Color Shader
- S-O14 SideFX — Common Image Effects
- S-O15 SideFX — Blend Shapes 2.0
- S-O16 Adobe — Stop Motion Animation
- S-O17 Adobe — Apply Distortion and Stylize Filters
- S-O18 Adobe Fresco — Paint with Watercolors that Stay Wet
- S-O19 Adobe — Cut-Out Animation
- S-O20 SideFX — Displacement Context
- S-O21 SideFX — Indirect Light
- S-X01 Adobe After Effects Time effects Echo
- S-X02 SideFX Surface Deform
- S-X03 SideFX Following a leader or leaders

## 18 用户资料与取舍范围

- U01 用户提供的打斗文档组
- U02 用户提供的定制与388参考包
- U03 用户提供的模块化打斗参考包
- U04 用户提供的国风水墨单文件

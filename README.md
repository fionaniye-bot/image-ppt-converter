# Image PPT Converter (图片PPT转换器)

将 **NotebookLM 生成的图片式 PPT**（每页为整张不可编辑图片）转换为**完全可编辑的 PPTX 文件**。

核心策略：OCR 识别文字 → OpenCV inpainting 擦除原图文字 → 叠加可编辑文本框，最终输出保留原始背景设计、文字可编辑的 PPTX。

## 功能特点

- **双 OCR 引擎**：默认使用 PaddleOCR（中文准确率 95%+），备选 Tesseract
- **智能 Inpainting**：OpenCV Telea 算法擦除文字区域，保留原始背景
- **样式保留**：自动检测字体大小、颜色、背景色、对齐方式、项目符号
- **布局分析**：列检测、标题/正文分类、双栏布局识别
- **QA 模式**：置信度颜色标注（绿=高，橙=中，红=低），便于人工校对
- **Windows 一键转换**：拖拽 PPTX 文件到 `convert-ppt.bat` 即可
- **智能预处理**：自适应图像增强（CLAHE、降噪、锐化、去偏斜）

## 工作原理

```
输入 PPTX → 图片提取 → OCR 识别 → 样式分析 → Inpainting → 叠加文本框 → 可编辑 PPTX
```

1. **图片提取**：从每页幻灯片提取 `p:pic` 图像，缩放到 1920×1080
2. **OCR 识别**：PaddleOCR 检测文字位置和内容
3. **样式分析**：K-means 聚类采样文字/背景颜色，像素-to-pt 估算字号
4. **Inpainting 擦除**：OpenCV Telea 算法从原图擦除文字区域
5. **叠加文本框**：在擦除后的背景上添加带样式的可编辑文本框

## 快速开始

### 安装依赖

```bash
# 克隆仓库
git clone https://github.com/fionaniye-bot/image-ppt-converter.git
cd image-ppt-converter

# 安装核心依赖
pip install python-pptx opencv-python pillow lxml numpy

# 安装 PaddleOCR（推荐，中文最佳）
pip install paddlepaddle paddleocr

# 或安装 Tesseract（备选）
pip install pytesseract
# Windows 需额外安装 Tesseract OCR 引擎:
# https://github.com/UB-Mannheim/tesseract/wiki
```

### 使用方式

**方式一：命令行**

```bash
# 基本转换（使用 PaddleOCR）
python -m image_ppt_converter "input.pptx" "output.pptx"

# QA 模式（颜色标注置信度）
python -m image_ppt_converter "input.pptx" "output_qa.pptx" --qa-mode --verbose

# 使用 Tesseract 引擎
python -m image_ppt_converter "input.pptx" "output.pptx" --ocr-engine tesseract
```

**方式二：Windows 拖拽（双击 `convert-ppt.bat`）**

直接将 PPTX 文件拖拽到 `convert-ppt.bat` 图标上，自动转换并打开输出目录。

**方式三：Python API**

```python
from image_ppt_converter import ImagePPTConverter

converter = ImagePPTConverter(
    ocr_engine='paddle',       # 'paddle' 或 'tesseract'
    confidence_threshold=30,   # 置信度阈值 0-100
    qa_mode=False,             # QA 模式标注置信度
)

success = converter.convert("input.pptx", "output.pptx")
```

### 完整参数

| 参数 | 说明 |
|------|------|
| `input` | 输入 PPTX 文件路径（必填） |
| `output` | 输出 PPTX 路径（默认: `input_editable.pptx`） |
| `--ocr-engine {paddle,tesseract}` | OCR 引擎（默认: paddle） |
| `--lang LANG` | Tesseract 语言（默认: eng+chi_sim） |
| `--confidence INT` | 置信度阈值（默认: 30） |
| `--qa-mode` | 颜色标注置信度（绿/橙/红） |
| `--keep-temp` | 保留临时文件 |
| `--verbose` | 详细日志 |

## OCR 引擎对比

| 特性 | PaddleOCR（默认） | Tesseract |
|------|:---:|:---:|
| 中文识别 | ★★★★★ | ★★★ |
| 英文识别 | ★★★★ | ★★★★★ |
| 首次加载 | ~1-2 分钟（下载模型） | 即时 |
| 安装复杂度 | 中等 | 简单 |
| 硬件要求 | 较高 | 低 |
| 适用场景 | 中英文混合文档 | 纯英文/轻量场景 |

## 项目结构

```
image-ppt-converter/
├── image_ppt_converter/       # 核心 Python 包
│   ├── cli.py                 # 命令行入口
│   ├── config.py              # 全局配置常量
│   ├── converter.py           # 转换编排器
│   ├── models.py              # 数据模型 (TextBlock, TextLine, SlideData)
│   ├── preprocessor.py        # 智能图像预处理
│   ├── ocr_engine.py          # Tesseract OCR 引擎
│   ├── ocr_engine_paddle.py   # PaddleOCR 引擎
│   ├── style_analyzer.py      # 样式分析（颜色、字号、对齐）
│   ├── layout_analyzer.py     # 布局分析（列、标题、项目符号）
│   ├── pptx_builder.py        # PPTX 叠加构建器（含 inpainting）
│   └── utils.py               # 工具函数
├── scripts/
│   ├── convert-ppt.bat        # Windows 一键转换脚本
│   └── start-ppt-converter.bat# 启动器
├── tests/                     # 测试文件
├── demo_converter.py          # 演示脚本
├── pyproject.toml             # 包配置
└── README.md
```

## 架构设计

### 坐标映射系统

OCR 识别的文字坐标（1920×1080 图片像素）精确映射到幻灯片 EMU 坐标（1280×720 pt），确保文本框位置与原图文字位置一致。

### Inpainting 策略

- 对每个文字区域创建二进制遮罩
- OpenCV `INPAINT_TELEA` 算法基于邻域像素智能填充
- 文字覆盖面积 >40% 时自动跳过，防止过度修复失真

### 智能图像预处理

自适应预处理流水线（`SmartImagePreprocessor`）：
1. **质量评估**：分析图像亮度、对比度、模糊度
2. **自适应策略选择**：根据质量评分选择预处理步骤
3. **可选步骤**：CLAHE 增强、OTSU 二值化、降噪、锐化、去偏斜

## 开发指南

```bash
# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
python -m pytest tests/
```

## 许可证

MIT License

## 技术栈

- Python ≥ 3.8
- PaddleOCR / Tesseract OCR
- OpenCV (inpainting, 图像处理)
- python-pptx (PPTX 操作)
- Pillow (图像处理)
- lxml (XML 解析)

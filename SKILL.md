---
name: image-ppt-converter
description: "将NotebookLM生成的图片式PPT转换为完全可编辑的PPTX文件。Convert image-based PPT from NotebookLM to fully editable PPTX with OCR text extraction and inpainting. | 当用户要求转换PPT、提取PPT文字、将图片PPT变为可编辑时使用。Use when user asks to convert PPT, extract text from PPT, or make image-based PPT editable."
---

# Image PPT Converter Skill

NotebookLM 生成的 PPT 每页是一张完整图片，文字不可编辑。本技能通过 OCR 识别 + OpenCV inpainting 擦除原图文字 + 叠加可编辑文本框，输出与原始背景一致的可编辑 PPTX。

## 工作原理

1. **图片提取**: 从 PPTX 提取每页幻灯片为 1920x1080 图片
2. **OCR 识别**: 使用 PaddleOCR 提取文字内容和位置
3. **样式分析**: 从原图采样文字颜色、背景色，估算字号，检测对齐方式
4. **Inpainting 擦除**: 用 OpenCV Telea 算法从原图擦除文字区域，保留背景
5. **叠加文本框**: 在擦除后的图片上叠加带背景色的可编辑文本框

## 触发方式

当用户说以下内容时自动调用：
- "把 xxx.pptx 转成可编辑的 PPT"
- "帮我转换这个 PPT"
- "提取 PPT 中的文字"
- "convert this PPT to editable format"

## 执行流程

### 1. 定位项目目录

```bash
cd ~/projects/ppt-converter
```

### 2. 检查依赖（如缺失则自动安装）

```bash
pip install paddlepaddle paddleocr python-pptx opencv-python pillow lxml
```

### 3. 执行转换

基本用法：
```bash
python -m image_ppt_converter "<input.pptx>" "<output.pptx>"
```

完整选项：
```bash
python -m image_ppt_converter <input> [output] [options]
```

### 4. 输出文件

输出文件保存到 `~/projects/ppt-converter/output/` 目录。
默认输出文件名为 `<input>_editable.pptx`。

## 参数说明

| 参数 | 说明 |
|------|------|
| `input` | 输入 PPTX 文件路径（必填） |
| `output` | 输出 PPTX 文件路径（可选，默认: input_editable.pptx） |
| `--ocr-engine {paddle,tesseract}` | OCR 引擎（默认: paddle，推荐） |
| `--lang LANG` | Tesseract 语言（默认: eng+chi_sim，仅 tesseract 引擎） |
| `--confidence INT` | 置信度阈值 0-100（默认: 30） |
| `--qa-mode` | QA 模式：颜色标注置信度（绿=高，橙=中，红=低） |
| `--keep-temp` | 保留临时文件（调试用） |
| `--verbose` | 详细日志输出 |

## 使用示例

**基本转换**：
```bash
cd ~/projects/ppt-converter
python -m image_ppt_converter "演示文稿1.pptx" "output/演示文稿1_editable.pptx" --verbose
```

**QA 模式（人工校对）**：
```bash
python -m image_ppt_converter "input.pptx" "output/input_qa.pptx" --qa-mode --verbose
```

**使用 Tesseract 引擎**：
```bash
python -m image_ppt_converter "input.pptx" "output/output.pptx" --ocr-engine tesseract --lang eng
```

## 故障排除

| 问题 | 解决方法 |
|------|----------|
| PaddleOCR 下载模型慢 | 首次运行需下载模型，耗时约1-2分钟，耐心等待 |
| 输出文件文字位置偏移 | 确认 PPTX 是 NotebookLM 标准格式（1280x720pt） |
| Inpainting 未生效 | 文字覆盖面积 >40% 时自动跳过，属正常保护机制 |
| 中文识别率低 | 确保使用 PaddleOCR（默认），其对中文支持最佳 |
| ModuleNotFoundError | 运行 `pip install paddlepaddle paddleocr python-pptx opencv-python` |

## 项目结构

```
~/projects/ppt-converter/
├── image_ppt_converter/    # 核心 Python 包
│   ├── cli.py              # 命令行入口
│   ├── converter.py        # 转换编排器
│   ├── pptx_builder.py     # PPTX 叠加构建器（含 inpainting）
│   ├── ocr_engine_paddle.py # PaddleOCR 引擎
│   ├── style_analyzer.py   # 样式分析
│   ├── models.py           # 数据模型
│   ├── utils.py            # 工具函数
│   └── config.py           # 全局配置
├── convert-ppt.bat          # 一键转换脚本（Windows）
├── output/                  # 输出文件目录
└── README_PPT_CONVERTER.md  # 完整文档
```

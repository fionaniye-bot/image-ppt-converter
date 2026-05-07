"""
类型化数据模型
"""
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Any


@dataclass
class TextBlock:
    """单次 OCR 词级别识别结果"""
    text: str
    x: int              # 距离图片左边缘的像素坐标
    y: int              # 距离图片顶部的像素坐标
    width: int
    height: int
    confidence: int     # 0-100
    block_num: int
    line_num: int
    word_num: int


@dataclass
class TextLine:
    """合并后的行级别文本，含推断样式"""
    text: str
    x: int              # 图片像素坐标
    y: int
    width: int
    height: int
    confidence: float   # 平均置信度 0-100

    # 推断样式
    font_size_pt: float = 12.0
    font_color_rgb: Tuple[int, int, int] = (0, 0, 0)
    bg_color_rgb: Tuple[int, int, int] = (255, 255, 255)  # 背景色，用于文本框填充
    font_name: str = 'Calibri'
    is_bold: bool = False
    is_title: bool = False
    alignment: str = 'left'   # 'left', 'center', 'right'
    is_bullet: bool = False

    # PPTX EMU 坐标（由 utils.image_to_slide_coords 计算）
    emu_x: int = 0
    emu_y: int = 0
    emu_w: int = 0
    emu_h: int = 0


@dataclass
class SlideData:
    """单页幻灯片的完整数据"""
    slide_index: int              # 0-based
    image_path: str               # 提取的幻灯片图片路径
    image_width: int = 1920
    image_height: int = 1080
    text_lines: List[TextLine] = field(default_factory=list)
    original_slide: Optional[Any] = None  # python-pptx Slide 对象引用


@dataclass
class ColorInfo:
    """从图片采样的文本颜色"""
    rgb: Tuple[int, int, int]
    is_dark: bool                 # luminance < 128
    confidence: float             # 0-1 采样质量

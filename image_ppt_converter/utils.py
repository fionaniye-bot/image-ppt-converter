"""
工具函数：坐标映射、安全输出、日志、字号估算
"""
import sys
import os
import logging
import tempfile
import shutil
from contextlib import contextmanager
from typing import Tuple

from . import config

logger = logging.getLogger(__name__)


# ============================================================
# 坐标映射
# ============================================================

def image_to_slide_coords(
    img_x: int, img_y: int, img_w: int, img_h: int,
    img_width: int = config.IMAGE_WIDTH,
    img_height: int = config.IMAGE_HEIGHT,
    slide_width_emu: int = config.SLIDE_WIDTH_EMU,
    slide_height_emu: int = config.SLIDE_HEIGHT_EMU,
) -> Tuple[int, int, int, int]:
    """
    将图片像素坐标映射到幻灯片 EMU 坐标。

    注意：NotebookLM 的图片在幻灯片中可能有顶部偏移 (top=38100 EMU)。
    但我们使用复制+叠加策略时，文本框相对于幻灯片定位，
    所以需要将 OCR 检测到的图片坐标映射到幻灯片坐标系。
    """
    emu_x = int(img_x / img_width * slide_width_emu)
    emu_y = int(img_y / img_height * slide_height_emu)
    emu_w = int(img_w / img_width * slide_width_emu)
    emu_h = int(img_h / img_height * slide_height_emu)
    return emu_x, emu_y, emu_w, emu_h


# ============================================================
# 安全输出（解决 Windows GBK 编码问题）
# ============================================================

def safe_print(text: str, file=None, end='\n'):
    """安全打印，避免 Windows GBK 控制台的 UnicodeEncodeError。"""
    if file is None:
        file = sys.stdout
    try:
        print(text, file=file, end=end)
    except UnicodeEncodeError:
        safe = text.encode('ascii', errors='replace').decode('ascii')
        print(safe, file=file, end=end)


# ============================================================
# 日志配置
# ============================================================

def setup_logging(verbose: bool = False):
    """配置统一日志。"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S',
    )


# ============================================================
# 临时目录管理
# ============================================================

@contextmanager
def tempdir_context(prefix: str = 'ppt_conv_', keep: bool = False):
    """自动清理的临时目录上下文管理器。"""
    path = tempfile.mkdtemp(prefix=prefix)
    try:
        yield path
    finally:
        if not keep:
            shutil.rmtree(path, ignore_errors=True)


# ============================================================
# 字号估算
# ============================================================

def estimate_font_size(
    bbox_height_px: int,
    image_height: int = config.IMAGE_HEIGHT,
    slide_height_pt: int = config.SLIDE_HEIGHT_PT,
) -> float:
    """
    从 OCR 边界框高度估算字号（点）。

    校准：
      px_per_pt = 图片高度像素 / 幻灯片高度点
      例如：1080 / 720 = 1.5 px/pt
      bbox 高度包括上下伸部和额外边距，乘以 0.65 修正
    """
    px_per_pt = image_height / slide_height_pt
    estimated_pt = bbox_height_px / px_per_pt * 0.65
    # 四舍五入到 0.5pt
    estimated_pt = round(estimated_pt * 2) / 2
    return max(config.MIN_FONT_PT, min(config.MAX_FONT_PT, estimated_pt))


# ============================================================
# 文本验证
# ============================================================

def validate_text_line(line_text: str, confidence: float) -> bool:
    """
    验证 OCR 文本行是否有效（过滤噪音）。

    跳过条件：
    - 空文本/纯空白
    - 单个非字母数字字符（标点、杂点）
    - 置信度低于阈值（但由调用方处理）
    """
    text = line_text.strip()
    if not text:
        return False
    if len(text) == 1 and not text.isalnum():
        return False
    return True


# ============================================================
# 字体选择
# ============================================================

def select_font(text: str) -> str:
    """根据文本内容选择合适字体。"""
    for ch in text:
        if '\u4e00' <= ch <= '\u9fff' or '\u3400' <= ch <= '\u4dbf':
            return config.FONT_CJK
    return config.FONT_LATIN

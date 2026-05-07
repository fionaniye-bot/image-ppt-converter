"""
样式检测引擎：文本颜色采样、字号校准、对齐检测。
"""
import logging
from typing import List, Tuple

import cv2
import numpy as np

from . import config
from .models import TextLine
from .utils import estimate_font_size, select_font

logger = logging.getLogger(__name__)


def sample_text_color_from_image(
    image_path: str,
    bbox_x: int, bbox_y: int,
    bbox_w: int, bbox_h: int,
) -> Tuple[int, int, int]:
    """
    从原始图片采样文本颜色（RGB）。

    使用 cv2.kmeans(k=2) 聚类分离文字和背景像素，
    取较小簇（文字）的均值。
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return (0, 0, 0)

        h, w = img.shape[:2]
        roi_x = max(0, bbox_x)
        roi_y = max(0, bbox_y)
        roi_w = min(w - roi_x, bbox_w)
        roi_h = min(h - roi_y, bbox_h)

        if roi_w < 4 or roi_h < 4:
            return (0, 0, 0)

        roi = img[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        pixels = roi.reshape(-1, 3).astype(np.float32)

        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels, 2, None, criteria, 5, cv2.KMEANS_RANDOM_CENTERS
        )

        cluster_sizes = [int(np.sum(labels == i)) for i in range(2)]
        # 文字通常是较小簇
        text_cluster = 0 if cluster_sizes[0] <= cluster_sizes[1] else 1
        text_color_bgr = centers[text_cluster].astype(int)

        # BGR -> RGB
        return (int(text_color_bgr[2]), int(text_color_bgr[1]), int(text_color_bgr[0]))
    except Exception as e:
        logger.debug(f"Color sampling failed: {e}")
        return (0, 0, 0)


def sample_bg_color_from_image(
    image_path: str,
    bbox_x: int, bbox_y: int,
    bbox_w: int, bbox_h: int,
) -> Tuple[int, int, int]:
    """
    从原始图片采样文本区域的背景色（RGB）。

    与 sample_text_color_from_image 共享 k-means 聚类结果，
    取较大簇（背景）的均值，作为文本框填充色，使其融入背景。
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return (255, 255, 255)

        h, w = img.shape[:2]
        roi_x = max(0, bbox_x)
        roi_y = max(0, bbox_y)
        roi_w = min(w - roi_x, bbox_w)
        roi_h = min(h - roi_y, bbox_h)

        if roi_w < 4 or roi_h < 4:
            return (255, 255, 255)

        roi = img[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        pixels = roi.reshape(-1, 3).astype(np.float32)

        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels, 2, None, criteria, 5, cv2.KMEANS_RANDOM_CENTERS
        )

        cluster_sizes = [int(np.sum(labels == i)) for i in range(2)]
        # 背景是较大簇
        bg_cluster = 1 if cluster_sizes[0] <= cluster_sizes[1] else 0
        bg_color_bgr = centers[bg_cluster].astype(int)

        # BGR -> RGB
        return (int(bg_color_bgr[2]), int(bg_color_bgr[1]), int(bg_color_bgr[0]))
    except Exception as e:
        logger.debug(f"Background color sampling failed: {e}")
        return (255, 255, 255)


def detect_alignment(
    text_lines: List[TextLine],
    slide_width_emu: int = config.SLIDE_WIDTH_EMU,
) -> str:
    """
    检测文本对齐方式。

    通过分析每行的左/右边距方差判断对齐类型。
    """
    if not text_lines:
        return 'left'

    left_edges = [l.emu_x for l in text_lines]
    right_edges = [l.emu_x + l.emu_w for l in text_lines]
    centers = [l.emu_x + l.emu_w / 2 for l in text_lines]
    slide_center = slide_width_emu / 2

    left_var = np.var(left_edges) if len(left_edges) > 1 else 0
    right_var = np.var(right_edges) if len(right_edges) > 1 else 0

    # 居中检测：中心点是否都靠近幻灯片中心
    center_dists = [abs(c - slide_center) for c in centers]
    center_consistent = np.mean(center_dists) < slide_width_emu * 0.15

    if center_consistent and left_var > slide_width_emu * 0.02:
        return 'center'
    elif right_var < left_var and right_var < slide_width_emu * 0.01:
        return 'right'
    else:
        return 'left'


def detect_bullet(text: str, emu_x: int, avg_indent: float = 0) -> bool:
    """
    检测文本行是否为项目符号。

    基于前缀匹配和缩进位置。
    """
    stripped = text.strip()
    if not stripped:
        return False

    # 前缀匹配
    bullet_prefixes = ('- ', '* ', '\u2022 ', '\u25cf ', '\u25cb ', '\u25a0 ')
    for prefix in bullet_prefixes:
        if stripped.startswith(prefix):
            return True

    # 数字列表
    import re
    if re.match(r'^\d+[\.)]\s', stripped):
        return True

    # 缩进检测（如果行明显缩进且不是标题）
    if avg_indent > 0 and emu_x > avg_indent * 2:
        return True

    return False


def apply_styles(
    text_lines: List[TextLine],
    image_path: str,
    image_height: int = config.IMAGE_HEIGHT,
    slide_height_pt: int = config.SLIDE_HEIGHT_PT,
    qa_mode: bool = False,
) -> List[TextLine]:
    """
    对 OCR 文本行应用样式检测。

    包括：字号校准、颜色采样、字体选择、对齐检测、项目符号检测。
    """
    if not text_lines:
        return text_lines

    # 1. 字号校准
    for line in text_lines:
        line.font_size_pt = estimate_font_size(line.height, image_height, slide_height_pt)

    # 2. 字体选择（基于文本内容）
    for line in text_lines:
        line.font_name = select_font(line.text)

    # 3. 颜色采样（从原始图片）
    for line in text_lines:
        if qa_mode:
            # QA 模式：颜色标注置信度
            if line.confidence >= 80:
                line.font_color_rgb = (0, 140, 0)      # 绿色 - 高置信度
            elif line.confidence >= 50:
                line.font_color_rgb = (200, 120, 0)    # 橙色 - 中等
            else:
                line.font_color_rgb = (180, 0, 0)      # 红色 - 低置信度
        else:
            rgb = sample_text_color_from_image(
                image_path, line.x, line.y, line.width, line.height
            )
            line.font_color_rgb = rgb

        # 背景色采样（用于文本框填充，与背景融合）
        bg_rgb = sample_bg_color_from_image(
            image_path, line.x, line.y, line.width, line.height
        )
        line.bg_color_rgb = bg_rgb

    # 4. 标题检测
    title_y_threshold = config.SLIDE_HEIGHT_EMU * config.TITLE_AREA_RATIO
    # 先按 EMU y 排序再做标题判断
    for line in text_lines:
        is_title = (line.y < image_height * config.TITLE_AREA_RATIO
                    and line.font_size_pt >= config.TITLE_MIN_FONT_PT)
        line.is_title = is_title

    return text_lines

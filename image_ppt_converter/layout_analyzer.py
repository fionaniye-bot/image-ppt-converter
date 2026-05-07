"""
布局分析引擎：标题检测、列检测、项目符号分析。
"""
import logging
from typing import List, Tuple

import numpy as np

from . import config
from .models import TextLine

logger = logging.getLogger(__name__)


def detect_title_lines(
    text_lines: List[TextLine],
    image_height: int = config.IMAGE_HEIGHT,
) -> List[bool]:
    """
    检测标题行。

    规则：
    - 页面顶部 15% 区域 + 字号 >= 20pt → 标题
    - 或字号 >= 24pt 且显著高于平均行高 → 标题
    """
    if not text_lines:
        return []

    title_y = image_height * config.TITLE_AREA_RATIO
    avg_font = np.mean([l.font_size_pt for l in text_lines]) if text_lines else 12

    result = []
    for line in text_lines:
        is_title = (
            (line.y < title_y and line.font_size_pt >= config.TITLE_MIN_FONT_PT)
            or (line.font_size_pt >= 24 and line.font_size_pt > avg_font * 1.4)
        )
        result.append(is_title)
    return result


def detect_columns(text_lines: List[TextLine]) -> int:
    """
    检测文本列数。

    通过分析 X 中心点聚类判断是否为多列布局。
    返回 1（单列）或 2（双列）。
    """
    if len(text_lines) < 4:
        return 1

    centers = np.array([l.x + l.width / 2 for l in text_lines]).reshape(-1, 1)

    # 尝试 K-means 聚类为 2 组
    from sklearn.cluster import KMeans
    try:
        kmeans = KMeans(n_clusters=2, random_state=0, n_init='auto')
        labels = kmeans.fit_predict(centers)
        c0 = centers[labels == 0]
        c1 = centers[labels == 1]
        if len(c0) > 0 and len(c1) > 0:
            gap = abs(kmeans.cluster_centers_[0][0] - kmeans.cluster_centers_[1][0])
            if gap > config.COLUMN_GAP_EMU / (config.SLIDE_WIDTH_EMU / config.IMAGE_WIDTH):
                return 2
    except Exception:
        pass

    return 1


def analyze_layout(text_lines: List[TextLine]) -> dict:
    """
    综合分析布局。

    返回：
    {
        'num_columns': 1/2,
        'has_title': bool,
        'has_bullets': bool,
        'layout_type': 'simple'/'two_column'/'complex',
    }
    """
    if not text_lines:
        return {'num_columns': 1, 'has_title': False, 'has_bullets': False, 'layout_type': 'empty'}

    num_cols = detect_columns(text_lines)
    title_flags = detect_title_lines(text_lines)

    # 排序并确定标题行
    sorted_lines = sorted(text_lines, key=lambda l: l.y)
    first_line = sorted_lines[0] if sorted_lines else None

    has_title = any(title_flags) or (
        first_line is not None
        and first_line.y < config.IMAGE_HEIGHT * config.TITLE_AREA_RATIO
        and first_line.font_size_pt >= config.TITLE_MIN_FONT_PT
    )

    has_bullets = any(l.is_bullet for l in text_lines)

    if num_cols == 2:
        layout_type = 'two_column'
    elif has_title and not has_bullets:
        layout_type = 'simple'
    else:
        layout_type = 'complex'

    return {
        'num_columns': num_cols,
        'has_title': has_title,
        'has_bullets': has_bullets,
        'layout_type': layout_type,
    }

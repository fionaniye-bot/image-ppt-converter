"""
PaddleOCR 引擎封装层

使用 PaddleOCR v2 进行文字检测+识别，
输出与现有 TextBlock/TextLine 模型兼容。
"""
import os
import logging
from typing import List, Optional, Tuple
from dataclasses import dataclass

from . import config
from .models import TextBlock, TextLine
from .utils import estimate_font_size, select_font

logger = logging.getLogger(__name__)

# PaddlePaddle oneDNN 兼容性设置
os.environ['FLAGS_use_mkldnn'] = '0'
os.environ['PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK'] = 'True'


def _setup_paddle():
    """配置 PaddlePaddle 运行环境（CPU only）。"""
    import paddle
    paddle.set_flags({'FLAGS_use_mkldnn': 0})
    paddle.set_device('cpu')


def _polygon_to_bbox(polygon: List[List[float]]) -> Tuple[int, int, int, int]:
    """将 PaddleOCR 四点多边形转为 (x, y, w, h) 轴对齐矩形。"""
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    x_min, x_max = int(min(xs)), int(max(xs))
    y_min, y_max = int(min(ys)), int(max(ys))
    return x_min, y_min, x_max - x_min, y_max - y_min


class PaddleOCREngine:
    """
    PaddleOCR 引擎封装。

    与 OCREngine (Tesseract) 保持相同接口：
      - initialize()
      - process_image(image_path) -> List[TextLine]
    """

    def __init__(
        self,
        lang: str = config.PADDLE_LANG,
        confidence_threshold: int = config.OCR_MIN_CONFIDENCE,
        use_angle_cls: bool = config.PADDLE_USE_ANGLE_CLS,
    ):
        self.lang = lang
        self.confidence_threshold = confidence_threshold
        self.use_angle_cls = use_angle_cls
        self._ocr = None
        self.has_ocr = False

    def initialize(self):
        """初始化 PaddleOCR 引擎（下载模型等）。"""
        try:
            _setup_paddle()
            from paddleocr import PaddleOCR

            self._ocr = PaddleOCR(
                use_angle_cls=self.use_angle_cls,
                lang=self.lang,
                det_db_thresh=config.PADDLE_DET_DB_THRESH,
                det_db_box_thresh=config.PADDLE_DET_DB_BOX_THRESH,
                show_log=False,
            )
            self.has_ocr = True
            logger.info(
                f"PaddleOCR initialized: lang={self.lang}, "
                f"angle_cls={self.use_angle_cls}"
            )
        except Exception as e:
            logger.warning(f"PaddleOCR initialization failed: {e}")
            self.has_ocr = False

    def process_image(self, image_path: str, use_preprocessing: bool = True) -> List[TextLine]:
        """
        对单张图片执行 OCR 识别。

        Args:
            image_path: 图片路径
            use_preprocessing: 是否启用预处理（PaddleOCR 自带预处理，此参数保留接口兼容）

        Returns:
            TextLine 列表
        """
        if not self.has_ocr or self._ocr is None:
            logger.warning("PaddleOCR not available, returning empty result")
            return []

        try:
            result = self._ocr.ocr(image_path, cls=self.use_angle_cls)
        except Exception as e:
            logger.error(f"PaddleOCR recognition failed: {e}")
            return []

        if not result or not result[0]:
            logger.info(f"PaddleOCR: no text detected in {image_path}")
            return []

        # 解析结果
        raw_items = result[0]
        text_lines = self._parse_result(raw_items)

        logger.info(
            f"PaddleOCR: {len(text_lines)} lines from {image_path}"
        )
        return text_lines

    def _parse_result(self, raw_items: list) -> List[TextLine]:
        """
        将 PaddleOCR 原始输出解析为 TextLine 列表。

        PaddleOCR 输出格式：
          [ (polygon, (text, confidence)), ... ]
          polygon = [[x1,y1],[x2,y2],[x3,y3],[x4,y4]]
        """
        lines = []

        for item in raw_items:
            polygon, (text, conf) = item
            text = text.strip()
            if not text:
                continue

            # 置信度转换（PaddleOCR 输出 0-1，我们使用 0-100）
            conf_pct = int(conf * 100)
            if conf_pct < self.confidence_threshold:
                continue

            x, y, w, h = _polygon_to_bbox(polygon)

            # 过滤过小的噪音框
            if w < 4 or h < 4:
                continue

            # 过滤短噪音
            if len(text) <= 2 and conf_pct < 60:
                continue

            # 估算字号
            font_size = estimate_font_size(h)

            # 字体选择
            font_name = select_font(text)

            lines.append(TextLine(
                text=text,
                x=x, y=y,
                width=w, height=h,
                confidence=float(conf_pct),
                font_size_pt=font_size,
                font_name=font_name,
            ))

        return lines

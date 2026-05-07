"""
编排器类 — 协调整个转换流程。

流程：
  输入PPT → 提取图片 → OCR识别 → 样式分析 → 布局分析 → 叠加构建 → 输出PPTX
"""
import os
import logging
from typing import List, Optional
from pathlib import Path

from . import config
from .models import SlideData, TextLine
from .preprocessor import SmartImagePreprocessor
from .ocr_engine import OCREngine
from .ocr_engine_paddle import PaddleOCREngine
from .style_analyzer import apply_styles, detect_alignment, detect_bullet
from .layout_analyzer import analyze_layout
from .pptx_builder import build_overlay_pptx, _extract_images_from_ppt
from .utils import tempdir_context, safe_print, image_to_slide_coords

logger = logging.getLogger(__name__)


class ImagePPTConverter:
    """
    图片格式PPT转换器。

    将 NotebookLM 生成的每页为整张图片的 PPTX 转换为完全可编辑的 PPTX。
    """

    def __init__(
        self,
        ocr_lang: str = config.OCR_LANG_DEFAULT,
        ocr_engine: str = 'paddle',
        confidence_threshold: int = config.OCR_MIN_CONFIDENCE,
        qa_mode: bool = False,
        keep_temp: bool = False,
    ):
        self.ocr_lang = ocr_lang
        self.ocr_engine_type = ocr_engine
        self.confidence_threshold = confidence_threshold
        self.qa_mode = qa_mode
        self.keep_temp = keep_temp

        # 初始化组件
        self.preprocessor = SmartImagePreprocessor(mode='auto', accuracy_priority=True)

        if ocr_engine == 'tesseract':
            self.ocr_engine = OCREngine(
                lang=ocr_lang,
                confidence_threshold=confidence_threshold,
                preprocessor=self.preprocessor,
            )
        else:
            self.ocr_engine = PaddleOCREngine(
                lang='ch',
                confidence_threshold=confidence_threshold,
            )

    def convert(self, input_path: str, output_path: str) -> bool:
        """
        执行完整转换流程。

        Args:
            input_path: 输入 PPTX 文件路径
            output_path: 输出 PPTX 文件路径

        Returns:
            True 表示成功，False 表示失败
        """
        if not os.path.exists(input_path):
            logger.error(f"Input file not found: {input_path}")
            return False

        # 初始化 OCR
        logger.info("Initializing OCR engine...")
        self.ocr_engine.initialize()

        if not self.ocr_engine.has_ocr:
            logger.warning("OCR not available. The output PPTX will contain the original "
                          "images but no editable text layers.")

        # 使用临时目录
        with tempdir_context(prefix='ppt_conv_', keep=self.keep_temp) as temp_dir:
            safe_print(f"工作目录: {temp_dir}")

            # 1. 提取图片
            safe_print(">> 步骤 1/4: 提取幻灯片图片...")
            try:
                image_paths = _extract_images_from_ppt(input_path, temp_dir)
                safe_print(f"   提取了 {len(image_paths)} 页图片")
            except Exception as e:
                logger.error(f"Image extraction failed: {e}")
                return False

            # 2. OCR 识别 + 样式分析
            safe_print(">> 步骤 2/4: OCR 文字识别...")
            slides_data = self._process_images(image_paths, temp_dir)

            total_lines = sum(len(sd.text_lines) for sd in slides_data)
            safe_print(f"   识别出 {total_lines} 行文字")

            # 3. 布局分析
            safe_print(">> 步骤 3/4: 布局分析...")
            for sd in slides_data:
                layout = analyze_layout(sd.text_lines)
                logger.debug(f"Slide {sd.slide_index + 1} layout: {layout}")

            # 4. 构建叠加 PPTX
            safe_print(">> 步骤 4/4: 构建可编辑 PPTX...")
            success = build_overlay_pptx(input_path, slides_data, output_path, temp_dir)

            if success:
                safe_print(f"   输出文件: {output_path}")
            else:
                logger.error("Failed to build overlay PPTX")

            return success

    def _process_images(
        self,
        image_paths: List[str],
        temp_dir: str,
    ) -> List[SlideData]:
        """逐页处理图片：OCR → 样式分析 → 构建 SlideData。"""
        slides_data = []

        for idx, image_path in enumerate(image_paths):
            logger.info(f"Processing slide {idx + 1}/{len(image_paths)}: {image_path}")
            safe_print(f"   第 {idx + 1} 页...", end=' ')

            try:
                # OCR 识别
                text_lines = self.ocr_engine.process_image(image_path)

                # 样式分析
                text_lines = apply_styles(
                    text_lines, image_path,
                    qa_mode=self.qa_mode,
                )

                # 项目符号检测
                self._detect_bullets(text_lines)

                # 对齐检测
                alignment = detect_alignment(text_lines)
                for line in text_lines:
                    line.alignment = alignment

                # 创建 SlideData
                slide_data = SlideData(
                    slide_index=idx,
                    image_path=image_path,
                    text_lines=text_lines,
                )

                slides_data.append(slide_data)
                safe_print(f"{len(text_lines)} 行文字")

            except Exception as e:
                logger.error(f"Slide {idx + 1} failed: {e}")
                # 失败页保留空数据（原始图片仍在）
                slides_data.append(SlideData(
                    slide_index=idx,
                    image_path=image_path,
                    text_lines=[],
                ))
                safe_print("失败（保留原始图片）")

        return slides_data

    def _detect_bullets(self, text_lines: List[TextLine]):
        """检测文本行中的项目符号。"""
        if not text_lines:
            return

        # 计算平均缩进
        avg_x = sum(l.x for l in text_lines) / len(text_lines)

        for line in text_lines:
            line.is_bullet = detect_bullet(line.text, line.x, avg_x)

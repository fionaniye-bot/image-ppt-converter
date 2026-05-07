"""
OCR 引擎封装层
提供 Tesseract 检测、双通道 OCR、Y 轴聚类行合并、置信度过滤。
"""
import os
import logging
from typing import List, Optional, Tuple

import cv2
import numpy as np

from . import config
from .models import TextBlock, TextLine
from .preprocessor import SmartImagePreprocessor

logger = logging.getLogger(__name__)


def find_tesseract() -> Optional[str]:
    """查找 Tesseract 可执行文件路径。"""
    # 检查常见安装路径
    for path in config.TESSERACT_PATHS:
        if os.path.exists(path):
            return path
    # 检查 PATH 环境变量
    import shutil
    path = shutil.which('tesseract')
    if path:
        return path
    return None


def check_tesseract_languages() -> List[str]:
    """检查 Tesseract 可用语言列表。"""
    import pytesseract
    try:
        langs = pytesseract.get_languages()
        logger.info(f"Tesseract available languages: {langs}")
        return langs
    except Exception as e:
        logger.warning(f"Failed to get Tesseract languages: {e}")
        return []


def setup_ocr():
    """
    初始化 OCR 引擎。
    检测 Tesseract 安装和可用语言。
    返回 (has_ocr, available_languages) 元组。
    """
    tesseract_path = find_tesseract()
    if not tesseract_path:
        logger.warning("Tesseract not found. OCR will use fallback mode.")
        return False, []

    # 设置 pytesseract 路径
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
    logger.info(f"Tesseract found: {tesseract_path}")

    try:
        version = pytesseract.get_tesseract_version()
        logger.info(f"Tesseract version: {version}")
    except Exception as e:
        logger.warning(f"Tesseract version check failed: {e}")

    langs = check_tesseract_languages()
    return True, langs


def _select_psm_mode(quality_report: dict) -> int:
    """
    根据图像质量选择最佳 PSM 模式。

    PSM 模式:
      3 = 全自动页面分割（默认）
      4 = 单列文本
      6 = 统一的文本块
     11 = 稀疏文本
    """
    if quality_report.get('text_clarity') == 'high':
        return 6  # 清晰文本用统一块
    elif quality_report.get('contrast_level') == 'low':
        return 3  # 低对比度用全自动
    else:
        return 3


def _merge_words_into_lines_y_clustering(
    word_blocks: List[TextBlock],
    y_threshold: float = config.LINE_MERGE_Y_THRESHOLD,
    word_gap: float = config.WORD_GAP_THRESHOLD,
) -> List[TextLine]:
    """
    使用 Y 轴聚类将词合并为行。

    不依赖 Tesseract 的 block_num/line_num（这些对幻灯片布局不可靠），
    而是基于词块的 Y 坐标自然聚类。
    """
    if not word_blocks:
        return []

    # 按 Y 排序
    sorted_blocks = sorted(word_blocks, key=lambda b: (b.y, b.x))

    # 计算平均行高用于 Y 阈值
    avg_height = np.mean([b.height for b in sorted_blocks if b.height > 0]) if sorted_blocks else 20

    lines = []
    current_line_words = [sorted_blocks[0]]

    for block in sorted_blocks[1:]:
        prev = current_line_words[-1]
        y_diff = abs(block.y - prev.y)

        if y_diff < avg_height * y_threshold:
            # 同一行
            current_line_words.append(block)
        else:
            # 新行
            lines.append(current_line_words)
            current_line_words = [block]

    if current_line_words:
        lines.append(current_line_words)

    # 将每行的词合并为 TextLine
    result = []
    for word_line in lines:
        word_line.sort(key=lambda b: b.x)  # 行内按 X 排序

        texts = []
        for i, w in enumerate(word_line):
            if i > 0:
                gap = w.x - (word_line[i - 1].x + word_line[i - 1].width)
                if gap > word_line[i - 1].width * word_gap:
                    texts.append(' ')
            texts.append(w.text)

        full_text = ''.join(texts)
        if not full_text.strip():
            continue

        x = min(w.x for w in word_line)
        y = min(w.y for w in word_line)
        right = max(w.x + w.width for w in word_line)
        bottom = max(w.y + w.height for w in word_line)
        avg_conf = float(np.mean([w.confidence for w in word_line]))

        result.append(TextLine(
            text=full_text.strip(),
            x=x, y=y,
            width=right - x,
            height=bottom - y,
            confidence=avg_conf,
        ))

    return result


def _post_process_text(text: str) -> str:
    """OCR 后处理：常见错误修正。"""
    replacements = {
        'rn': 'm',
        '0': 'O',
        '1': 'l',
        '|': 'I',
    }
    # 谨慎替换：只在特定上下文中替换
    # （简化版，避免过于激进的替换）
    return text


def sample_text_color(
    image_path: str,
    bbox_x: int, bbox_y: int,
    bbox_w: int, bbox_h: int,
) -> Tuple[int, int, int]:
    """
    从原始图片采样文本颜色。

    使用 cv2.kmeans(k=2) 聚类分离文字和背景像素，
    取较小簇（文字）的均值颜色。
    """
    try:
        img = cv2.imread(image_path)
        if img is None:
            return (0, 0, 0)

        h, w = img.shape[:2]
        # 防止越界
        roi_x = max(0, bbox_x)
        roi_y = max(0, bbox_y)
        roi_w = min(w - roi_x, bbox_w)
        roi_h = min(h - roi_y, bbox_h)

        if roi_w < 4 or roi_h < 4:
            return (0, 0, 0)

        roi = img[roi_y:roi_y + roi_h, roi_x:roi_x + roi_w]
        pixels = roi.reshape(-1, 3).astype(np.float32)

        # K-means 聚类
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels, 2, None, criteria, 5, cv2.KMEANS_RANDOM_CENTERS
        )

        # 确定文字簇（较小簇）
        cluster_sizes = [int(np.sum(labels == i)) for i in range(2)]
        text_cluster = 0 if cluster_sizes[0] <= cluster_sizes[1] else 1

        text_color = centers[text_cluster].astype(int)
        # OpenCV BGR -> RGB
        return (int(text_color[2]), int(text_color[1]), int(text_color[0]))
    except Exception as e:
        logger.debug(f"Color sampling failed: {e}")
        return (0, 0, 0)


class OCREngine:
    """
    OCR 引擎，封装 Tesseract 调用。
    支持双通道（eng + chi_sim）、重试机制、Y 轴聚类行合并。
    """

    def __init__(
        self,
        lang: str = config.OCR_LANG_DEFAULT,
        confidence_threshold: int = config.OCR_MIN_CONFIDENCE,
        preprocessor: Optional[SmartImagePreprocessor] = None,
    ):
        self.lang = lang
        self.confidence_threshold = confidence_threshold
        self.preprocessor = preprocessor or SmartImagePreprocessor(mode='auto')
        self.has_ocr = False
        self.available_langs: List[str] = []

    def initialize(self):
        """初始化 OCR 引擎。"""
        self.has_ocr, self.available_langs = setup_ocr()

        # 检查请求的语言是否可用
        requested = self.lang.split('+')
        available = []
        for lang in requested:
            if lang in self.available_langs:
                available.append(lang)
            else:
                logger.warning(f"Language '{lang}' not available")

        if not available:
            # 回退到英文
            if 'eng' in self.available_langs:
                available = ['eng']
                logger.info("Falling back to English-only OCR")

        if available:
            self.lang = '+'.join(available)
            logger.info(f"OCR initialized: lang={self.lang}, has_ocr={self.has_ocr}")
        else:
            self.has_ocr = False
            logger.warning("No OCR languages available")

    def process_image(self, image_path: str, use_preprocessing: bool = True) -> List[TextLine]:
        """
        对单张图片执行 OCR 识别。

        流程:
        1. 加载图片（保留原图）
        2. 先试原图 OCR（对高质量幻灯片效果好）
        3. 如置信度低，再用预处理 + 重试机制
        4. Y 轴聚类行合并
        5. 后处理
        """
        if not self.has_ocr:
            logger.warning("OCR not available, returning empty result")
            return []

        import pytesseract

        # 1. 加载图片
        img = cv2.imread(image_path)
        if img is None:
            logger.error(f"Failed to load image: {image_path}")
            return []

        original_img = img.copy()  # 保留用于直接 OCR 和颜色采样

        # 2. 质量分析
        quality = self.preprocessor.analyze_image_quality(img)

        # 3. OCR 识别：先试原图，再试预处理
        best_data = self._run_ocr_with_retry(original_img, processed_img=None, quality=quality)

        if best_data is None:
            logger.warning("All OCR attempts failed")
            return []

        # 4. 解析为 TextBlock
        word_blocks = self._parse_ocr_data(best_data)

        # 5. Y 轴聚类行合并
        text_lines = _merge_words_into_lines_y_clustering(word_blocks)

        # 6. 后处理
        for line in text_lines:
            line.text = _post_process_text(line.text)

        # 7. 过滤低置信度噪音
        text_lines = [
            line for line in text_lines
            if self._is_valid_line(line)
        ]

        logger.info(f"OCR: {len(text_lines)} lines from {image_path}")
        return text_lines

    def _run_ocr_with_retry(self, original_img, processed_img=None, quality=None):
        """
        运行 OCR 并实现重试机制。

        策略:
        1. 先试原图（对高清幻灯片效果好）
        2. 如果原图结果置信度低，试预处理图像
        3. 如果还低，试 Otsu 二值化
        4. 返回置信度最高的结果
        """
        import pytesseract

        psm = _select_psm_mode(quality or {})
        attempts = []

        # 尝试 1：原图（无预处理）
        try:
            data = pytesseract.image_to_data(
                original_img, lang=self.lang,
                config=f'--psm {psm} --oem 3', output_type=pytesseract.Output.DICT
            )
            confs = [c for c in data['conf'] if c > 0]
            avg_conf = np.mean(confs) if confs else 0
            attempts.append((avg_conf, data, 'original'))
            logger.debug(f"OCR original (PSM {psm}): avg_conf={avg_conf:.1f}, words={sum(1 for t in data['text'] if t.strip())}")
        except Exception as e:
            logger.warning(f"OCR original failed: {e}")

        # 尝试 2：预处理图像（如果原图置信度低）
        if processed_img is None and (not attempts or max(a[0] for a in attempts) < config.OCR_RETRY_CONFIDENCE):
            # 用原图生成预处理版本
            try:
                processed_img = self.preprocessor.process(original_img.copy())
            except Exception as e:
                logger.warning(f"Preprocessing failed: {e}")

        if processed_img is not None and (not attempts or max(a[0] for a in attempts) < config.OCR_RETRY_CONFIDENCE):
            try:
                data = pytesseract.image_to_data(
                    processed_img, lang=self.lang,
                    config=f'--psm {psm} --oem 3', output_type=pytesseract.Output.DICT
                )
                confs = [c for c in data['conf'] if c > 0]
                avg_conf = np.mean(confs) if confs else 0
                attempts.append((avg_conf, data, 'preprocessed'))
                logger.debug(f"OCR preprocessed (PSM {psm}): avg_conf={avg_conf:.1f}")
            except Exception as e:
                logger.warning(f"OCR preprocessed failed: {e}")

        # 尝试 3：Otsu 二值化
        if not attempts or max(a[0] for a in attempts) < config.OCR_RETRY_CONFIDENCE:
            try:
                gray = cv2.cvtColor(original_img, cv2.COLOR_BGR2GRAY)
                _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                data = pytesseract.image_to_data(
                    otsu, lang=self.lang,
                    config='--psm 6 --oem 3', output_type=pytesseract.Output.DICT
                )
                confs = [c for c in data['conf'] if c > 0]
                avg_conf = np.mean(confs) if confs else 0
                attempts.append((avg_conf, data, 'otsu'))
                logger.debug(f"OCR Otsu (PSM 6): avg_conf={avg_conf:.1f}")
            except Exception as e:
                logger.warning(f"OCR Otsu failed: {e}")

        # 尝试 4：仅灰度
        if not attempts or max(a[0] for a in attempts) < config.OCR_RETRY_CONFIDENCE:
            try:
                gray = cv2.cvtColor(original_img, cv2.COLOR_BGR2GRAY)
                data = pytesseract.image_to_data(
                    gray, lang=self.lang,
                    config='--psm 3 --oem 3', output_type=pytesseract.Output.DICT
                )
                confs = [c for c in data['conf'] if c > 0]
                avg_conf = np.mean(confs) if confs else 0
                attempts.append((avg_conf, data, 'gray'))
                logger.debug(f"OCR gray (PSM 3): avg_conf={avg_conf:.1f}")
            except Exception as e:
                logger.warning(f"OCR gray failed: {e}")

        if not attempts:
            return None

        # 选择最佳结果：综合置信度和实际单词数量
        # 预处理可能产生高置信度但实际内容被破坏（如二值化删除文字）
        scored = []
        for conf, data, method in attempts:
            word_count = sum(1 for t in data['text'] if t.strip())
            # 综合评分：置信度 * 有内容的单词数
            # 单词数为 0 的结果直接排除（预处理可能过度）
            if word_count == 0:
                scored.append((0, data, method))
            else:
                scored.append((conf * word_count, data, method))

        scored.sort(key=lambda x: x[0], reverse=True)
        best = scored[0]
        method = best[2]
        conf_orig = next(a[0] for a in attempts if a[2] == method)
        word_count = sum(1 for t in best[1]['text'] if t.strip())
        logger.info(f"Best OCR: method={method}, conf={conf_orig:.1f}, words={word_count}")
        return best[1]  # return the data dict

    def _parse_ocr_data(self, data: dict) -> List[TextBlock]:
        """解析 Tesseract image_to_data 输出为 TextBlock 列表。"""
        blocks = []
        n = len(data['text'])

        for i in range(n):
            text = data['text'][i].strip()
            conf = int(data['conf'][i])

            if not text or conf < self.confidence_threshold:
                continue

            block = TextBlock(
                text=text,
                x=int(data['left'][i]),
                y=int(data['top'][i]),
                width=int(data['width'][i]),
                height=int(data['height'][i]),
                confidence=conf,
                block_num=int(data['block_num'][i]),
                line_num=int(data['line_num'][i]),
                word_num=int(data['word_num'][i]),
            )

            # 过滤短噪音
            if len(text) <= 2 and conf < 60:
                continue

            blocks.append(block)

        return blocks

    def _is_valid_line(self, line: TextLine) -> bool:
        """验证文本行是否有效。"""
        text = line.text.strip()
        if not text:
            return False
        if len(text) == 1 and not text.isalnum():
            return False
        if line.confidence < self.confidence_threshold:
            return False
        return True

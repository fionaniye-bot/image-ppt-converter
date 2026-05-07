"""
智能图像预处理流水线
自动分析图像质量，智能选择预处理步骤，最大化OCR准确率。
（从现有 image_ppt_converter.py 迁移）
"""
import os
import logging
from typing import List, Dict, Any, Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class SmartImagePreprocessor:
    """
    智能图像预处理流水线
    自动分析图像质量特征，智能选择最佳预处理步骤组合，最大化OCR准确率
    """

    STEP_GRAYSCALE = 'grayscale'
    STEP_DENOISE = 'denoise'
    STEP_ENHANCE_CONTRAST = 'enhance_contrast'
    STEP_SHARPEN = 'sharpen'
    STEP_BINARIZE = 'binarize'
    STEP_MORPHOLOGY = 'morphology'
    STEP_DESKEW = 'deskew'
    STEP_CLEAN_BORDERS = 'clean_borders'

    PRESET_MODES = {
        'auto': None,
        'basic': [STEP_GRAYSCALE],
        'standard': [STEP_GRAYSCALE, STEP_DENOISE, STEP_ENHANCE_CONTRAST, STEP_BINARIZE],
        'advanced': [
            STEP_GRAYSCALE, STEP_DENOISE, STEP_ENHANCE_CONTRAST, STEP_SHARPEN,
            STEP_BINARIZE, STEP_MORPHOLOGY, STEP_DESKEW, STEP_CLEAN_BORDERS
        ],
    }

    def __init__(self, mode: str = 'auto', accuracy_priority: bool = True,
                 custom_steps: Optional[List[str]] = None, save_preprocessed: bool = False):
        self.mode = mode
        self.accuracy_priority = accuracy_priority
        self.custom_steps = custom_steps or []
        self.save_preprocessed = save_preprocessed
        self.results = {}

    def analyze_image_quality(self, image) -> Dict[str, Any]:
        """分析图像质量特征，为智能步骤选择提供依据"""
        report = {
            'has_color': len(image.shape) == 3,
            'contrast_level': 'medium',
            'noise_level': 'medium',
            'brightness': 'normal',
            'has_skew': False,
            'skew_angle': 0.0,
            'text_clarity': 'medium',
            'needs_denoise': True,
            'needs_contrast_enhance': True,
            'needs_sharpen': True,
            'needs_binarize': True,
            'needs_deskew': False,
            'recommended_steps': [self.STEP_GRAYSCALE]
        }
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if report['has_color'] else image

            # 对比度
            contrast = gray.std()
            if contrast < 30:
                report['contrast_level'] = 'low'
                report['needs_contrast_enhance'] = True
            elif contrast < 60:
                report['contrast_level'] = 'medium'
                report['needs_contrast_enhance'] = True
            else:
                report['contrast_level'] = 'high'
                report['needs_contrast_enhance'] = False

            # 噪声
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            if laplacian_var < 100:
                report['noise_level'] = 'high'
                report['needs_denoise'] = True
            elif laplacian_var < 500:
                report['noise_level'] = 'medium'
                report['needs_denoise'] = True
            else:
                report['noise_level'] = 'low'
                report['needs_denoise'] = False

            # 亮度
            mean_bright = gray.mean()
            if mean_bright < 50:
                report['brightness'] = 'dark'
            elif mean_bright < 200:
                report['brightness'] = 'normal'
            else:
                report['brightness'] = 'bright'

            # 清晰度
            if laplacian_var > 1000:
                report['text_clarity'] = 'high'
                report['needs_sharpen'] = False
            elif laplacian_var > 300:
                report['text_clarity'] = 'medium'
                report['needs_sharpen'] = True
            else:
                report['text_clarity'] = 'low'
                report['needs_sharpen'] = True

            # 倾斜
            skew_angle = self._detect_skew_angle(gray)
            if abs(skew_angle) > 1.0:
                report['has_skew'] = True
                report['skew_angle'] = skew_angle
                report['needs_deskew'] = True

            # 步骤选择
            if self.accuracy_priority or self.mode == 'advanced':
                report['recommended_steps'] = list(self.PRESET_MODES['advanced'])
            else:
                steps = [self.STEP_GRAYSCALE]
                if report['needs_denoise']:
                    steps.append(self.STEP_DENOISE)
                if report['needs_contrast_enhance']:
                    steps.append(self.STEP_ENHANCE_CONTRAST)
                if report['needs_sharpen']:
                    steps.append(self.STEP_SHARPEN)
                steps.append(self.STEP_BINARIZE)
                if report['needs_deskew']:
                    steps.append(self.STEP_DESKEW)
                steps.append(self.STEP_CLEAN_BORDERS)
                report['recommended_steps'] = steps

            logger.debug(f"Image quality: contrast={report['contrast_level']}, "
                        f"noise={report['noise_level']}, brightness={report['brightness']}, "
                        f"skew={report['has_skew']}, clarity={report['text_clarity']}")
        except Exception as e:
            logger.warning(f"Image quality analysis failed: {e}. Using advanced preset.")
            report['recommended_steps'] = list(self.PRESET_MODES['advanced'])
        return report

    def _detect_skew_angle(self, gray_image) -> float:
        """检测图像倾斜角度（度）"""
        try:
            _, binary = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            coords = np.column_stack(np.where(binary > 0))
            if len(coords) < 100:
                return 0.0
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = 90 + angle
            return angle
        except Exception:
            return 0.0

    @staticmethod
    def grayscale(image) -> np.ndarray:
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    @staticmethod
    def denoise(image, method='gaussian', kernel_size=3) -> np.ndarray:
        if method == 'gaussian':
            return cv2.GaussianBlur(image, (kernel_size, kernel_size), 0)
        elif method == 'median':
            return cv2.medianBlur(image, kernel_size)
        elif method == 'nlm':
            return cv2.fastNlMeansDenoising(image, None, 10, 7, 21)
        return image

    @staticmethod
    def enhance_contrast(image, method='clahe') -> np.ndarray:
        if method == 'clahe':
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            return clahe.apply(image)
        elif method == 'histogram_equalization':
            return cv2.equalizeHist(image)
        return image

    @staticmethod
    def sharpen(image) -> np.ndarray:
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
        return cv2.filter2D(image, -1, kernel)

    @staticmethod
    def binarize(image, method='adaptive') -> np.ndarray:
        if method == 'adaptive':
            return cv2.adaptiveThreshold(image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                         cv2.THRESH_BINARY, 11, 2)
        elif method == 'otsu':
            _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            return binary
        elif method == 'combined':
            _, otsu = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            adaptive = cv2.adaptiveThreshold(image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                             cv2.THRESH_BINARY, 11, 2)
            return cv2.addWeighted(otsu, 0.5, adaptive, 0.5, 0)
        return image

    @staticmethod
    def morphological_ops(image) -> np.ndarray:
        kernel_open = np.ones((2, 2), np.uint8)
        opened = cv2.morphologyEx(image, cv2.MORPH_OPEN, kernel_open)
        kernel_close = np.ones((2, 2), np.uint8)
        return cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel_close)

    @staticmethod
    def deskew(image) -> np.ndarray:
        try:
            if len(image.shape) == 2 and image.max() > 1:
                _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            else:
                binary = image
            coords = np.column_stack(np.where(binary > 0))
            if len(coords) < 100:
                return image
            angle = cv2.minAreaRect(coords)[-1]
            if angle < -45:
                angle = 90 + angle
            if abs(angle) < 0.5:
                return image
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            return cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_CUBIC,
                                  borderMode=cv2.BORDER_REPLICATE)
        except Exception:
            return image

    @staticmethod
    def clean_borders(image, border_size=5) -> np.ndarray:
        result = image.copy()
        h, w = result.shape[:2]
        cv2.rectangle(result, (0, 0), (w, border_size), 255, -1)
        cv2.rectangle(result, (0, h - border_size), (w, h), 255, -1)
        cv2.rectangle(result, (0, 0), (border_size, h), 255, -1)
        cv2.rectangle(result, (w - border_size, 0), (w, h), 255, -1)
        return result

    def get_steps(self, image) -> List[Dict]:
        if self.mode == 'custom' and self.custom_steps:
            step_names = self.custom_steps
        elif self.mode == 'auto':
            quality_report = self.analyze_image_quality(image)
            step_names = quality_report['recommended_steps']
            logger.info(f"Auto-selected steps: {step_names}")
        elif self.mode in self.PRESET_MODES:
            step_names = self.PRESET_MODES[self.mode]
        else:
            step_names = self.PRESET_MODES['advanced']

        step_map = {
            self.STEP_GRAYSCALE: ('grayscale', self.grayscale, {}),
            self.STEP_DENOISE: ('denoise', self.denoise, {'method': 'gaussian', 'kernel_size': 3}),
            self.STEP_ENHANCE_CONTRAST: ('enhance_contrast', self.enhance_contrast, {'method': 'clahe'}),
            self.STEP_SHARPEN: ('sharpen', self.sharpen, {}),
            self.STEP_BINARIZE: ('binarize', self.binarize, {'method': 'combined'}),
            self.STEP_MORPHOLOGY: ('morphology', self.morphological_ops, {}),
            self.STEP_DESKEW: ('deskew', self.deskew, {}),
            self.STEP_CLEAN_BORDERS: ('clean_borders', self.clean_borders, {'border_size': 5}),
        }
        steps = []
        for name in step_names:
            if name in step_map:
                disp, func, params = step_map[name]
                steps.append({'name': disp, 'func': func, 'params': params})
        return steps

    def process(self, image, output_debug_dir: Optional[str] = None):
        """执行预处理流水线"""
        current_image = image.copy()
        self.results = {'original': current_image.copy()}
        steps = self.get_steps(current_image)
        logger.info(f"Running {len(steps)} steps: {[s['name'] for s in steps]}")
        for step in steps:
            try:
                current_image = step['func'](current_image, **step['params'])
                self.results[step['name']] = current_image.copy()
            except Exception as e:
                logger.warning(f"Step '{step['name']}' failed: {e}")
        if self.save_preprocessed or output_debug_dir:
            save_dir = output_debug_dir or 'preprocessed_debug'
            os.makedirs(save_dir, exist_ok=True)
            for name, img in self.results.items():
                cv2.imwrite(os.path.join(save_dir, f"{name}.png"), img)
        return current_image

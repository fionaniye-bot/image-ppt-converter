"""
PPTX 叠加构建器。

核心策略：
1. 复制原始 PPTX
2. 对每页的 p:pic 图片执行 inpainting，擦除 OCR 识别出的文字区域
3. 叠加已填入 OCR 文字的文本框
4. 输出：背景设计完整保留 + 原图文字被擦除 + 可编辑文本框

文本框位置由 OCR 坐标精确映射。
"""
import os
import shutil
import logging
from typing import List, Optional
from lxml import etree

from pptx import Presentation
from pptx.util import Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn

from . import config
from .models import SlideData, TextLine
from .utils import image_to_slide_coords

logger = logging.getLogger(__name__)


# 对齐映射
ALIGNMENT_MAP = {
    'left': PP_ALIGN.LEFT,
    'center': PP_ALIGN.CENTER,
    'right': PP_ALIGN.RIGHT,
}


def _extract_images_from_ppt(ppt_path: str, output_dir: str) -> List[str]:
    """
    从 PPTX 文件中提取每页幻灯片为图片。

    支持多层回退：
    1. 提取嵌入的 p:pic 图片
    2. 提取 p:bg 背景图片
    3. 渲染形状文本
    4. 创建占位符

    返回：图片路径列表（按幻灯片顺序）
    """
    if not os.path.exists(ppt_path):
        raise FileNotFoundError(f"PPT file not found: {ppt_path}")

    prs = Presentation(ppt_path)
    image_paths = []

    for slide_idx, slide in enumerate(prs.slides):
        slide_image_path = os.path.join(output_dir, f"slide_{slide_idx + 1}.png")
        image_extracted = False

        # 方法1：从形状中提取 p:pic 图片
        for shape in slide.shapes:
            if shape.shape_type == 13:  # PICTURE
                try:
                    image = shape.image
                    blob = image.blob

                    # 保存为 PNG
                    from PIL import Image
                    import io
                    img = Image.open(io.BytesIO(blob))
                    # 缩放到标准尺寸
                    img = img.resize((config.IMAGE_WIDTH, config.IMAGE_HEIGHT), Image.LANCZOS)
                    img.save(slide_image_path, 'PNG')
                    image_extracted = True
                    logger.debug(f"Slide {slide_idx + 1}: extracted image from p:pic")
                    break
                except Exception as e:
                    logger.warning(f"Slide {slide_idx + 1}: p:pic extraction failed: {e}")

        # 方法2：从幻灯片背景提取
        if not image_extracted:
            try:
                bg = slide.background
                if bg.fill.type is not None:
                    # 尝试获取背景图片
                    from pptx.oxml.ns import qn
                    spTree = slide.shapes._spTree
                    bg_elements = spTree.findall(qn('p:bg'))
                    if bg_elements:
                        logger.debug(f"Slide {slide_idx + 1}: found bg element")
                        # 背景图暂不支持直接提取，fall through
            except Exception:
                pass

        # 方法3：创建纯白占位图
        if not image_extracted:
            _create_placeholder_image(slide_image_path)
            logger.debug(f"Slide {slide_idx + 1}: created placeholder image")

        image_paths.append(slide_image_path)

    logger.info(f"Extracted {len(image_paths)} slide images")
    return image_paths


def _create_placeholder_image(path: str):
    """创建纯白占位图片。"""
    from PIL import Image
    img = Image.new('RGB', (config.IMAGE_WIDTH, config.IMAGE_HEIGHT), 'white')
    img.save(path, 'PNG')


def _inpaint_text_from_image(
    img_cv,
    text_lines: List[TextLine],
    image_width: int = config.IMAGE_WIDTH,
    image_height: int = config.IMAGE_HEIGHT,
):
    """
    基于 OpenCV inpainting 从图像中擦除文字区域，保留背景。

    对每个文字区域创建遮罩，用 Telea 算法根据周围像素智能填充，
    使原本有文字的位置呈现自然的背景纹理/颜色。

    Args:
        img_cv: OpenCV BGR 格式图像
        text_lines: OCR 识别的文字行列表（坐标基于 image_width/height）
        image_width / image_height: OCR 处理的图像尺寸

    Returns:
        擦除文字后的 OpenCV BGR 图像；若失败或文字面积过大则返回原图
    """
    import cv2
    import numpy as np

    h, w = img_cv.shape[:2]
    # 坐标缩放（如果传入的图像尺寸与 OCR 图像不一致）
    scale_x = w / image_width if image_width > 0 else 1
    scale_y = h / image_height if image_height > 0 else 1

    # 创建遮罩
    mask = np.zeros((h, w), dtype=np.uint8)
    total_pixels = h * w
    masked_pixels = 0

    for line in text_lines:
        # 扩展包围盒 padding，确保完整覆盖文字
        pad_x = max(4, int(8 * scale_x))
        pad_y = max(4, int(8 * scale_y))
        x1 = max(0, int(line.x * scale_x) - pad_x)
        y1 = max(0, int(line.y * scale_y) - pad_y)
        x2 = min(w, int((line.x + line.width) * scale_x) + pad_x)
        y2 = min(h, int((line.y + line.height) * scale_y) + pad_y)

        if x2 <= x1 or y2 <= y1:
            continue

        mask[y1:y2, x1:x2] = 255
        masked_pixels += (x2 - x1) * (y2 - y1)

    # 如果文字覆盖面积 >40%，跳过 inpainting（防止过度修复导致失真）
    if masked_pixels > total_pixels * 0.4:
        logger.warning(f"Text covers {masked_pixels / total_pixels * 100:.1f}% of image, "
                       "skipping inpainting to avoid artifacts")
        return img_cv

    if not np.any(mask):
        return img_cv

    try:
        logger.debug(f"Inpainting {masked_pixels / total_pixels * 100:.1f}% of image area")
        result = cv2.inpaint(img_cv, mask, 3, cv2.INPAINT_TELEA)
        return result
    except Exception as e:
        logger.warning(f"Inpainting failed: {e}. Falling back to original image.")
        return img_cv


def _inpaint_slide_image(
    slide,
    text_lines: List[TextLine],
    slide_data: SlideData,
    temp_dir: str,
) -> bool:
    """
    对幻灯片中的 p:pic 图片执行 inpainting，擦除文字区域。

    流程：
    1. 从 slide_data.image_path 加载 OCR 用的图像（1920x1080）
    2. 使用 OpenCV inpainting 擦除文字
    3. 获取 p:pic 在幻灯片中的位置和尺寸
    4. 移除旧 p:pic，在相同位置插入修复后的图片

    Args:
        slide: python-pptx Slide 对象
        text_lines: OCR 识别的文字行
        slide_data: 幻灯片数据（含 image_path）
        temp_dir: 临时目录（存放修复后的图片）

    Returns:
        True 表示成功执行 inpainting，False 表示跳过
    """
    if not text_lines:
        return False

    import cv2
    from PIL import Image
    import io
    import numpy as np

    # 查找幻灯片中的 p:pic 元素
    ns_p = '{http://schemas.openxmlformats.org/presentationml/2006/main}'
    ns_a = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
    ns_r = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'

    pic = slide._element.find(f'.//{ns_p}pic')
    if pic is None:
        logger.debug(f"Slide {slide_data.slide_index + 1}: no p:pic found, skipping inpainting")
        return False

    try:
        # 获取 p:pic 的位置和尺寸
        xfrm = pic.find(f'.//{ns_a}xfrm')
        if xfrm is None:
            return False
        off = xfrm.find(f'{ns_a}off')
        ext = xfrm.find(f'{ns_a}ext')
        if off is None or ext is None:
            return False
        pic_x = int(off.get('x'))
        pic_y = int(off.get('y'))
        pic_w = int(ext.get('cx'))
        pic_h = int(ext.get('cy'))

        # 加载 OCR 提取的图像（1920x1080）
        image_path = slide_data.image_path
        if not os.path.exists(image_path):
            logger.warning(f"Image not found: {image_path}, skipping inpainting")
            return False

        # 读取并转换为 OpenCV 格式
        pil_img = Image.open(image_path)
        img_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        # 执行 inpainting
        inpainted = _inpaint_text_from_image(
            img_cv, text_lines,
            image_width=slide_data.image_width,
            image_height=slide_data.image_height,
        )

        # 保存修复后的图像
        inpainted_path = os.path.join(
            temp_dir, f"slide_{slide_data.slide_index + 1}_inpainted.png"
        )
        inpainted_rgb = cv2.cvtColor(inpainted, cv2.COLOR_BGR2RGB)
        Image.fromarray(inpainted_rgb).save(inpainted_path, 'PNG')

        # 在 PPTX 中替换 p:pic
        spTree = slide.shapes._spTree
        spTree.remove(pic)

        slide.shapes.add_picture(
            inpainted_path,
            Emu(pic_x) if pic_x > 0 else 0,
            Emu(pic_y) if pic_y > 0 else 0,
            Emu(pic_w) if pic_w > 0 else None,
            Emu(pic_h) if pic_h > 0 else None,
        )

        logger.info(f"Slide {slide_data.slide_index + 1}: inpainted {len(text_lines)} text regions")
        return True

    except Exception as e:
        logger.warning(f"Slide inpainting failed for slide {slide_data.slide_index + 1}: {e}")
        return False


def _add_textbox_to_slide(slide, line: TextLine, slide_width_emu: int, slide_height_emu: int):
    """
    在幻灯片上添加一个透明文本框，填入 OCR 识别出的文字。

    文本框特性：
    - 无填充（透明背景）
    - 无线框
    - 文字内容 = OCR 提取的真实文字
    - 样式 = 检测到的样式
    """
    # 坐标转换：图片像素 → 幻灯片 EMU
    emu_x, emu_y, emu_w, emu_h = image_to_slide_coords(
        line.x, line.y, line.width, line.height,
        img_width=config.IMAGE_WIDTH,
        img_height=config.IMAGE_HEIGHT,
        slide_width_emu=slide_width_emu,
        slide_height_emu=slide_height_emu,
    )

    # 确保不越界
    emu_x = max(0, min(emu_x, slide_width_emu - Emu(1)))
    emu_y = max(0, min(emu_y, slide_height_emu - Emu(1)))
    emu_w = max(Emu(1000), min(emu_w, slide_width_emu - emu_x))
    emu_h = max(Emu(1000), min(emu_h, slide_height_emu - emu_y))

    # 创建文本框
    txBox = slide.shapes.add_textbox(emu_x, emu_y, emu_w, emu_h)

    # 背景色填充 — 采样自原图对应区域，使文本框融入背景
    txBox.fill.solid()
    txBox.fill.fore_color.rgb = RGBColor(*line.bg_color_rgb)
    # 设置95%不透明度，略微透明以更柔和融合
    try:
        sF = txBox.fill._xPr.solidFill
        if sF is not None:
            srgbClr = sF.find(qn('a:srgbClr'))
            if srgbClr is not None:
                alpha = srgbClr.makeelement(qn('a:alpha'), {'val': '242000'})
                srgbClr.append(alpha)
    except Exception:
        pass
    # 无线框
    txBox.line.fill.background()

    # 配置文本框架
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0

    # 设置文本
    p = tf.paragraphs[0]
    p.text = line.text

    # 字体样式
    p.font.size = Pt(line.font_size_pt)
    p.font.name = line.font_name
    p.font.color.rgb = RGBColor(*line.font_color_rgb)

    if line.is_title:
        p.font.bold = True

    # 对齐方式
    p.alignment = ALIGNMENT_MAP.get(line.alignment, PP_ALIGN.LEFT)

    # 项目符号
    if line.is_bullet:
        _apply_bullet(p)


def _apply_bullet(paragraph):
    """通过 XML 操作应用项目符号。"""
    try:
        pPr = paragraph._p.get_or_add_pPr()
        ns = '{http://schemas.openxmlformats.org/drawingml/2006/main}'
        buChar = pPr.makeelement(ns + 'buChar', {'char': '\u2022'})
        # 移除已有 buChar
        for existing in pPr.findall(ns + 'buChar'):
            pPr.remove(existing)
        pPr.append(buChar)
    except Exception as e:
        logger.debug(f"Failed to apply bullet: {e}")


def build_overlay_pptx(
    original_ppt_path: str,
    slides_data: List[SlideData],
    output_path: str,
    temp_dir: Optional[str] = None,
) -> bool:
    """
    核心函数：构建叠加了 OCR 文字的 PPTX。

    步骤：
    1. 复制原始 PPTX 文件
    2. 对每页的 p:pic 图片执行 inpainting，擦除原图文字
    3. 在每页添加文本框，填入 OCR 文字
    """
    if not os.path.exists(original_ppt_path):
        logger.error(f"Original PPT not found: {original_ppt_path}")
        return False

    # 1. 复制原始文件
    try:
        shutil.copy2(original_ppt_path, output_path)
        logger.info(f"Copied original to: {output_path}")
    except Exception as e:
        logger.error(f"Failed to copy original PPT: {e}")
        return False

    # 2. 打开副本
    try:
        prs = Presentation(output_path)
    except Exception as e:
        logger.error(f"Failed to open output PPT: {e}")
        return False

    slide_width = prs.slide_width
    slide_height = prs.slide_height
    logger.info(f"Slide dimensions: {slide_width} x {slide_height} EMU")

    # 3. 遍历每页，叠加文本框
    for slide_data in slides_data:
        idx = slide_data.slide_index
        if idx >= len(prs.slides):
            logger.warning(f"Slide index {idx} out of range")
            continue

        slide = prs.slides[idx]
        text_lines = slide_data.text_lines

        # === 从原图擦除文字区域（inpainting） ===
        if text_lines and temp_dir:
            _inpaint_slide_image(slide, text_lines, slide_data, temp_dir)

        logger.info(f"Slide {idx + 1}: adding {len(text_lines)} text boxes")

        for line in text_lines:
            try:
                _add_textbox_to_slide(slide, line, slide_width, slide_height)
            except Exception as e:
                logger.warning(f"Failed to add text box on slide {idx + 1}: {e}")

    # 4. 保存
    try:
        prs.save(output_path)
        logger.info(f"Saved overlay PPTX: {output_path}")
        return True
    except Exception as e:
        logger.error(f"Failed to save overlay PPTX: {e}")
        return False

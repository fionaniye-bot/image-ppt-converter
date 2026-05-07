"""
命令行接口：参数解析与入口函数。
"""
import sys
import argparse
import logging

from . import __version__
from .config import OCR_LANG_DEFAULT, OCR_LANG_FALLBACK, OCR_MIN_CONFIDENCE
from .utils import setup_logging, safe_print
from .converter import ImagePPTConverter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='image_ppt_converter',
        description='将图片格式PPT（NotebookLM生成）转换为完全可编辑的PPTX文件',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m image_ppt_converter input.pptx output.pptx
  python -m image_ppt_converter input.pptx --lang eng --confidence 40
  python -m image_ppt_converter input.pptx --qa-mode --verbose
        """,
    )
    parser.add_argument('input', help='输入 PPTX 文件路径')
    parser.add_argument('output', nargs='?', help='输出 PPTX 文件路径（默认: input_editable.pptx）')
    parser.add_argument('--ocr-engine', default='paddle',
                        choices=['paddle', 'tesseract'],
                        help='OCR 引擎: paddle（推荐，中英文准确率95%+）或 tesseract（默认: paddle）')
    parser.add_argument('--lang', default=OCR_LANG_DEFAULT,
                        help=f'Tesseract OCR 语言（默认: {OCR_LANG_DEFAULT}，仅 tesseract 引擎使用）')
    parser.add_argument('--confidence', type=int, default=OCR_MIN_CONFIDENCE,
                        help=f'OCR 置信度阈值（默认: {OCR_MIN_CONFIDENCE}）')
    parser.add_argument('--qa-mode', action='store_true',
                        help='QA 模式：用颜色标注 OCR 置信度，便于人工校对')
    parser.add_argument('--keep-temp', action='store_true',
                        help='保留临时文件（用于调试）')
    parser.add_argument('--verbose', action='store_true',
                        help='详细日志输出')
    parser.add_argument('--version', action='version',
                        version=f'image_ppt_converter v{__version__}')
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    logger.debug(f'参数: {args}')

    # 补全输出路径
    output_path = args.output
    if not output_path:
        base = args.input
        if base.lower().endswith('.pptx'):
            base = base[:-5]
        output_path = f'{base}_editable.pptx'

    # 处理语言回退
    lang = args.lang
    converter = ImagePPTConverter(
        ocr_lang=lang,
        ocr_engine=args.ocr_engine,
        confidence_threshold=args.confidence,
        qa_mode=args.qa_mode,
        keep_temp=args.keep_temp,
    )

    safe_print(f'image_ppt_converter v{__version__}')
    safe_print(f'输入: {args.input}')
    safe_print(f'输出: {output_path}')
    safe_print(f'OCR 引擎: {args.ocr_engine}')
    if args.ocr_engine == 'tesseract':
        safe_print(f'OCR 语言: {lang}')
    safe_print(f'置信度阈值: {args.confidence}')
    safe_print('')

    success = converter.convert(args.input, output_path)
    if success:
        safe_print(f'转换完成: {output_path}')
    else:
        safe_print('转换失败，请查看日志了解详情')
        sys.exit(1)


if __name__ == '__main__':
    main()

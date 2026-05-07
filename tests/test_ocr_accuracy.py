# file: test_ocr_accuracy.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_extract_text_from_converted_pptx():
    """从转换后的PPTX提取文本进行准确率评估"""
    from pptx import Presentation

    def extract_text(filepath):
        texts = []
        try:
            prs = Presentation(filepath)
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_texts = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_texts.append(shape.text.strip())
                if slide_texts:
                    texts.append((slide_num, slide_texts))
            return texts
        except Exception as e:
            print(f"  ERROR: 提取文本失败: {e}")
            return []

    return extract_text

def run_text_extraction():
    """运行文本提取测试"""
    print("INFO: 开始文本提取测试...")

    extract_func = test_extract_text_from_converted_pptx()

    # 从详细模式输出文件提取文本
    verbose_file = "test_results/verbose_conversion.pptx"
    if os.path.exists(verbose_file):
        texts = extract_func(verbose_file)
        print(f"提取到 {len(texts)} 张幻灯片有文本")
        total_texts = sum(len(slide_texts) for _, slide_texts in texts)
        print(f"总文本框数: {total_texts}")

        # 显示前几张幻灯片的文本摘要
        print("\n前3张幻灯片文本摘要:")
        for slide_num, slide_texts in texts[:3]:
            print(f"  幻灯片 {slide_num}: {len(slide_texts)} 个文本框")
            for i, text in enumerate(slide_texts[:2], 1):
                text_preview = text[:50] + "..." if len(text) > 50 else text
                print(f"    文本框 {i}: {text_preview}")
            if len(slide_texts) > 2:
                print(f"    还有 {len(slide_texts) - 2} 个文本框...")
    else:
        print(f"WARNING: {verbose_file} 不存在")

    print("INFO: 文本提取测试完成")

if __name__ == "__main__":
    run_text_extraction()
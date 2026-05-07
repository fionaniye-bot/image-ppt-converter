# file: test_editability_check.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_pptx_has_editable_text(filepath):
    """检查PPTX文件是否包含可编辑文本"""
    from pptx import Presentation

    try:
        prs = Presentation(filepath)
        editable_shapes = 0
        total_shapes = 0

        for slide in prs.slides:
            for shape in slide.shapes:
                total_shapes += 1
                if hasattr(shape, "text") and shape.text.strip():
                    editable_shapes += 1

        return editable_shapes, total_shapes
    except Exception as e:
        print(f"  ERROR: 检查文件 {filepath} 时出错: {e}")
        return 0, 0

def run_editability_check():
    """运行可编辑性检查"""
    print("INFO: 开始可编辑性检查...")

    # 检查基本模式输出文件
    basic_file = "test_results/basic_conversion.pptx"
    if os.path.exists(basic_file):
        editable, total = test_pptx_has_editable_text(basic_file)
        print(f"基本模式 - 可编辑形状: {editable}, 总形状: {total}")
    else:
        print(f"WARNING: {basic_file} 不存在")

    # 检查详细模式输出文件
    verbose_file = "test_results/verbose_conversion.pptx"
    if os.path.exists(verbose_file):
        editable, total = test_pptx_has_editable_text(verbose_file)
        print(f"详细模式 - 可编辑形状: {editable}, 总形状: {total}")
    else:
        print(f"WARNING: {verbose_file} 不存在")

    print("INFO: 可编辑性检查完成")

if __name__ == "__main__":
    run_editability_check()
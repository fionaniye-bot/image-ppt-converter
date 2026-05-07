# file: test_basic_conversion_validation.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_converted_file_exists():
    """检查转换后的文件是否存在"""
    file_path = "test_results/basic_conversion.pptx"
    if os.path.exists(file_path):
        file_size = os.path.getsize(file_path)
        print(f"  INFO: 转换文件存在: {file_path}")
        print(f"  INFO: 文件大小: {file_size} 字节")
        return True
    else:
        print(f"  ERROR: 转换文件不存在: {file_path}")
        return False

def test_converted_file_is_valid_pptx():
    """检查转换后的文件是否是有效的PPTX文件"""
    try:
        from pptx import Presentation

        file_path = "test_results/basic_conversion.pptx"

        # 尝试打开PPTX文件
        pres = Presentation(file_path)
        slide_count = len(pres.slides)

        print(f"  INFO: 成功打开转换后的PPTX文件")
        print(f"  INFO: 幻灯片数量: {slide_count}")

        # 检查每张幻灯片的形状
        for i, slide in enumerate(pres.slides, 1):
            shapes = slide.shapes
            text_shapes = 0
            for shape in shapes:
                if hasattr(shape, 'text') and shape.text:
                    text_shapes += 1

            print(f"    幻灯片 {i}: {len(shapes)} 个形状, {text_shapes} 个文本形状")

            # 如果形状数大于0，显示第一个形状的文本（如果有）
            if shapes and text_shapes > 0:
                first_shape = shapes[0]
                if hasattr(first_shape, 'text') and first_shape.text:
                    text_preview = first_shape.text[:50] + "..." if len(first_shape.text) > 50 else first_shape.text
                    print(f"      示例文本: {text_preview}")

        return True

    except ImportError:
        print(f"  ERROR: 无法导入python-pptx模块")
        return False
    except Exception as e:
        print(f"  ERROR: 打开转换文件失败: {e}")
        return False

def test_converted_file_is_editable():
    """检查转换后的文件是否可编辑（是否有文本形状）"""
    try:
        from pptx import Presentation

        file_path = "test_results/basic_conversion.pptx"
        pres = Presentation(file_path)

        total_shapes = 0
        total_text_shapes = 0
        editable = False

        for i, slide in enumerate(pres.slides, 1):
            shapes = slide.shapes
            total_shapes += len(shapes)

            for shape in shapes:
                if hasattr(shape, 'text') and shape.text and shape.text.strip():
                    total_text_shapes += 1

        print(f"  INFO: 总形状数: {total_shapes}")
        print(f"  INFO: 文本形状数: {total_text_shapes}")

        if total_text_shapes > 0:
            print(f"  INFO: 文件包含可编辑文本，可编辑性: ✅ 通过")
            editable = True
        else:
            print(f"  WARNING: 文件没有文本形状，可编辑性: ⚠️ 有限")
            editable = False

        return editable

    except Exception as e:
        print(f"  ERROR: 检查可编辑性失败: {e}")
        return False

if __name__ == "__main__":
    # 运行所有测试
    results = []

    print("=== 开始基本转换验证测试 ===\n")

    # 测试1: 转换文件是否存在
    if test_converted_file_exists():
        print("PASS: 转换文件存在性检查通过")
        results.append(("转换文件存在性", "PASS"))
    else:
        print("FAIL: 转换文件存在性检查失败")
        results.append(("转换文件存在性", "FAIL"))

    print()

    # 测试2: 是否是有效的PPTX文件
    if test_converted_file_is_valid_pptx():
        print("PASS: 转换文件有效性检查通过")
        results.append(("转换文件有效性", "PASS"))
    else:
        print("FAIL: 转换文件有效性检查失败")
        results.append(("转换文件有效性", "FAIL"))

    print()

    # 测试3: 是否可编辑
    if test_converted_file_is_editable():
        print("PASS: 转换文件可编辑性检查通过")
        results.append(("转换文件可编辑性", "PASS"))
    else:
        print("FAIL: 转换文件可编辑性检查失败")
        results.append(("转换文件可编辑性", "FAIL"))

    print("\n=== 测试结果汇总 ===")
    for test_name, result in results:
        print(f"{test_name}: {result}")
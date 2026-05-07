# file: test_pptx_analysis.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_pptx_module_available():
    """检查python-pptx模块是否可用"""
    try:
        import pptx
        print(f"  INFO: python-pptx模块可用")
        return True
    except ImportError:
        print(f"  ERROR: python-pptx模块不可用")
        return False

def test_open_pptx_file():
    """测试是否能打开PPTX文件"""
    try:
        # 导入pptx模块
        import pptx
        from pptx import Presentation

        # 指定测试文件路径
        test_file = "C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx"

        # 检查文件是否存在
        if not os.path.exists(test_file):
            print(f"  ERROR: PPTX文件不存在: {test_file}")
            return False

        print(f"  INFO: PPTX文件存在: {test_file}")

        # 尝试打开PPTX文件
        pres = Presentation(test_file)
        slide_count = len(pres.slides)
        print(f"  INFO: 成功打开PPTX文件，包含 {slide_count} 张幻灯片")

        return True

    except ImportError as e:
        print(f"  ERROR: 无法导入python-pptx: {e}")
        return False
    except Exception as e:
        print(f"  ERROR: 打开PPTX文件失败: {e}")
        return False

def test_pptx_structure_analysis():
    """测试PPT文件结构分析功能"""
    try:
        import pptx
        from pptx import Presentation

        test_file = "C:/Users/Lenovo/Desktop/Fluid_Commerce_2026.pptx"

        if not os.path.exists(test_file):
            print(f"  ERROR: PPTX文件不存在: {test_file}")
            return False

        # 打开PPTX文件
        pres = Presentation(test_file)

        # 分析幻灯片结构
        slide_count = len(pres.slides)
        print(f"  INFO: 幻灯片总数: {slide_count}")

        # 分析每张幻灯片的内容
        for i, slide in enumerate(pres.slides, 1):
            shapes = slide.shapes
            print(f"   幻灯片 {i}: {len(shapes)} 个形状")

            # 统计不同类型形状
            text_shapes = 0
            picture_shapes = 0
            other_shapes = 0

            for shape in shapes:
                if hasattr(shape, 'text') and shape.text:
                    text_shapes += 1
                elif shape.shape_type == 13:  # 图片类型
                    picture_shapes += 1
                else:
                    other_shapes += 1

            print(f"     文本形状: {text_shapes}, 图片形状: {picture_shapes}, 其他形状: {other_shapes}")

        return True

    except Exception as e:
        print(f"  ERROR: PPTX结构分析失败: {e}")
        return False

if __name__ == "__main__":
    # 运行所有测试
    results = []

    print("=== 开始PPTX分析测试 ===\n")

    # 测试1: python-pptx模块可用性
    if test_pptx_module_available():
        print("PASS: python-pptx模块可用性检查通过")
        results.append(("python-pptx模块可用性", "PASS"))
    else:
        print("FAIL: python-pptx模块可用性检查失败")
        results.append(("python-pptx模块可用性", "FAIL"))

    print()

    # 测试2: 打开PPTX文件
    if test_open_pptx_file():
        print("PASS: 打开PPTX文件测试通过")
        results.append(("打开PPTX文件", "PASS"))
    else:
        print("FAIL: 打开PPTX文件测试失败")
        results.append(("打开PPTX文件", "FAIL"))

    print()

    # 测试3: PPTX结构分析
    if test_pptx_structure_analysis():
        print("PASS: PPTX结构分析测试通过")
        results.append(("PPTX结构分析", "PASS"))
    else:
        print("FAIL: PPTX结构分析测试失败")
        results.append(("PPTX结构分析", "FAIL"))

    print("\n=== 测试结果汇总 ===")
    for test_name, result in results:
        print(f"{test_name}: {result}")
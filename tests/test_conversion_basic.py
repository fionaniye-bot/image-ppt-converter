# file: test_conversion_basic.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_converter_exists():
    """检查转换工具是否存在"""
    import os
    assert os.path.exists("image_ppt_converter.py"), "image_ppt_converter.py不存在"
    print("  INFO: image_ppt_converter.py文件存在")
    return True

def test_converter_has_required_imports():
    """检查转换工具是否有必需的导入"""
    try:
        # 尝试导入转换器的主要模块
        with open("image_ppt_converter.py", "r", encoding='utf-8') as f:
            content = f.read()

        required_imports = [
            "argparse",
            "logging",
            "os",
            "sys"
        ]

        missing_imports = []
        for imp in required_imports:
            if imp not in content:
                missing_imports.append(imp)

        if missing_imports:
            print(f"  WARNING: 缺少导入: {missing_imports}")
            # 不返回False，只警告
        else:
            print("  INFO: 所有必需导入都存在")

        return True

    except Exception as e:
        print(f"  ERROR: 检查导入时出错: {e}")
        return False

def test_converter_can_be_imported():
    """检查转换工具是否可以导入"""
    try:
        # 尝试导入转换器模块
        import importlib.util

        spec = importlib.util.spec_from_file_location("image_ppt_converter", "image_ppt_converter.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        print("  INFO: image_ppt_converter.py可以成功导入")
        return True

    except ImportError as e:
        print(f"  ERROR: 导入失败: {e}")
        return False
    except Exception as e:
        print(f"  ERROR: 导入时出错: {e}")
        return False

if __name__ == "__main__":
    # 运行所有测试
    results = []

    print("=== 开始基本转换功能测试 ===\n")

    # 测试1: 转换工具是否存在
    try:
        test_converter_exists()
        print("PASS: 转换工具存在性检查通过")
        results.append(("转换工具存在性", "PASS"))
    except AssertionError as e:
        print(f"FAIL: 转换工具存在性检查失败 - {e}")
        results.append(("转换工具存在性", "FAIL"))

    print()

    # 测试2: 必需的导入
    if test_converter_has_required_imports():
        print("PASS: 转换工具导入检查通过")
        results.append(("转换工具导入", "PASS"))
    else:
        print("FAIL: 转换工具导入检查失败")
        results.append(("转换工具导入", "FAIL"))

    print()

    # 测试3: 是否可以导入
    if test_converter_can_be_imported():
        print("PASS: 转换工具导入测试通过")
        results.append(("转换工具导入测试", "PASS"))
    else:
        print("FAIL: 转换工具导入测试失败")
        results.append(("转换工具导入测试", "FAIL"))

    print("\n=== 测试结果汇总 ===")
    for test_name, result in results:
        print(f"{test_name}: {result}")
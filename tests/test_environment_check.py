# file: test_environment_check.py
def test_python_version():
    """检查Python版本是否支持"""
    import sys
    version = sys.version_info
    # 实际Python版本检查
    if version.major == 3 and version.minor >= 7:
        return True
    return False

def test_tesseract_installed():
    """检查Tesseract是否安装"""
    import subprocess
    import sys

    try:
        # 1. 检查tesseract命令是否可用
        result = subprocess.run(['tesseract', '--version'],
                              capture_output=True, text=True,
                              shell=True, timeout=5)

        if result.returncode != 0:
            print(f"  ERROR: tesseract命令执行失败: {result.stderr}")
            return False

        # 2. 检查版本信息
        version_output = result.stdout
        if 'tesseract' not in version_output.lower():
            print(f"  ERROR: 未找到tesseract版本信息")
            return False

        # 3. 检查pytesseract模块
        try:
            import pytesseract
            # 测试pytesseract是否能正常工作
            pytesseract.get_tesseract_version()
            print(f"  INFO: Tesseract版本: {version_output.split()[1] if len(version_output.split()) > 1 else '未知'}")
            return True
        except ImportError:
            print(f"  ERROR: 无法导入pytesseract模块")
            return False
        except Exception as e:
            print(f"  ERROR: pytesseract测试失败: {e}")
            return False

    except FileNotFoundError:
        print(f"  ERROR: tesseract命令未找到，请安装Tesseract OCR")
        return False
    except subprocess.TimeoutExpired:
        print(f"  ERROR: tesseract命令执行超时")
        return False
    except Exception as e:
        print(f"  ERROR: Tesseract检查异常: {e}")
        return False

def test_python_dependencies():
    """检查Python依赖包"""
    required_packages = [
        ('pytesseract', 'pytesseract'),
        ('Pillow', 'PIL'),
        ('opencv-python', 'cv2'),
        ('python-pptx', 'pptx'),
        ('numpy', 'numpy')
    ]

    missing_packages = []
    available_packages = []

    for package_name, import_name in required_packages:
        try:
            if import_name == 'PIL':
                # PIL的特殊处理
                import importlib
                module = importlib.import_module('PIL')
                version = getattr(module, '__version__', '未知')
            elif import_name == 'cv2':
                # opencv-python的特殊处理
                import importlib
                module = importlib.import_module('cv2')
                version = getattr(module, '__version__', '未知')
            else:
                # 其他包的标准导入
                import importlib
                module = importlib.import_module(import_name)
                version = getattr(module, '__version__', '未知')

            available_packages.append((package_name, import_name, version))
            print(f"  INFO: {package_name} ({import_name}) 版本: {version}")

        except ImportError as e:
            missing_packages.append((package_name, import_name, str(e)))
            print(f"  ERROR: 无法导入{package_name} ({import_name}): {e}")
        except Exception as e:
            missing_packages.append((package_name, import_name, f"导入异常: {e}"))
            print(f"  ERROR: {package_name} ({import_name}) 导入异常: {e}")

    # 检查结果
    if missing_packages:
        print(f"  ERROR: 缺失 {len(missing_packages)} 个包: {', '.join([p[0] for p in missing_packages])}")
        return False
    else:
        print(f"  INFO: 所有 {len(available_packages)} 个依赖包都可用")
        return True

def test_input_file_accessible():
    """检查输入文件是否可访问"""
    import os
    import sys

    file_path = "C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx"

    try:
        # 1. 检查文件是否存在
        if not os.path.exists(file_path):
            print(f"  ERROR: 文件不存在: {file_path}")
            return False

        print(f"  INFO: 文件存在: {file_path}")

        # 2. 检查文件是否可读
        if not os.access(file_path, os.R_OK):
            print(f"  ERROR: 文件不可读: {file_path}")
            return False

        print(f"  INFO: 文件可读: {file_path}")

        # 3. 检查文件大小
        file_size = os.path.getsize(file_path)
        if file_size <= 0:
            print(f"  ERROR: 文件大小为0: {file_path}")
            return False

        print(f"  INFO: 文件大小: {file_size} 字节 ({file_size/1024/1024:.2f} MB)")

        # 4. 检查文件扩展名
        if not file_path.lower().endswith('.pptx'):
            print(f"  WARNING: 文件扩展名不是.pptx: {file_path}")
            # 不返回False，只警告

        # 5. 可选：检查是否是有效的PPTX格式
        try:
            # 尝试导入pptx并打开文件
            from pptx import Presentation
            try:
                pres = Presentation(file_path)
                slide_count = len(pres.slides)
                print(f"  INFO: PPTX文件有效，包含 {slide_count} 张幻灯片")
                return True
            except Exception as e:
                print(f"  WARNING: 文件可能不是有效的PPTX格式: {e}")
                # 仍然返回True，因为文件存在且可读
                return True
        except ImportError:
            print(f"  INFO: 跳过PPTX格式验证（python-pptx不可用）")
            return True

    except Exception as e:
        print(f"  ERROR: 文件检查异常: {e}")
        return False

if __name__ == "__main__":
    # 运行所有测试
    results = []

    # Python版本检查
    if test_python_version():
        print("PASS: Python版本检查通过")
        results.append(("Python版本", "PASS"))
    else:
        print("FAIL: Python版本检查失败")
        results.append(("Python版本", "FAIL"))

    # Tesseract检查
    if test_tesseract_installed():
        print("PASS: Tesseract安装检查通过")
        results.append(("Tesseract安装", "PASS"))
    else:
        print("FAIL: Tesseract安装检查失败")
        results.append(("Tesseract安装", "FAIL"))

    # Python依赖包检查
    if test_python_dependencies():
        print("PASS: Python依赖包检查通过")
        results.append(("Python依赖包", "PASS"))
    else:
        print("FAIL: Python依赖包检查失败")
        results.append(("Python依赖包", "FAIL"))

    # 输入文件检查
    if test_input_file_accessible():
        print("PASS: 输入文件检查通过")
        results.append(("输入文件", "PASS"))
    else:
        print("FAIL: 输入文件检查失败")
        results.append(("输入文件", "FAIL"))

    # 汇总结果
    print("\n=== 测试结果汇总 ===")
    for test_name, result in results:
        print(f"{test_name}: {result}")

def test_output_directory_exists():
    """检查测试输出目录是否存在"""
    import os
    # 检查test_results目录是否存在
    assert os.path.exists("test_results"), "test_results目录不存在"

def test_input_file_exists():
    """检查输入PPT文件是否存在"""
    import os
    input_file = "C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx"
    assert os.path.exists(input_file), f"输入文件不存在: {input_file}"
    assert os.path.getsize(input_file) > 0, f"输入文件为空: {input_file}"

def test_ocr_functionality():
    """检查OCR功能是否正常"""
    try:
        import pytesseract
        from PIL import Image
        import numpy as np

        # 创建测试图像
        img = np.ones((100, 100, 3), dtype=np.uint8) * 255
        test_image = Image.fromarray(img)

        # 尝试OCR
        text = pytesseract.image_to_string(test_image)
        return True
    except Exception as e:
        print(f"OCR功能测试失败: {e}")
        return False
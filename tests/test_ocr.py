#!/usr/bin/env python
"""
测试OCR功能，验证Tesseract是否可以正常工作
"""

import sys
import os
import pytesseract
from PIL import Image
import cv2
import numpy as np

def test_ocr_installation():
    """测试OCR安装状态"""
    print("测试OCR安装状态...")

    # 测试PIL/Pillow
    try:
        from PIL import Image
        print("[OK] PIL/Pillow installed")
    except ImportError as e:
        print(f"[ERROR] PIL/Pillow not installed: {e}")
        return False

    # 测试pytesseract
    try:
        import pytesseract
        print("[OK] pytesseract installed")
    except ImportError as e:
        print(f"[ERROR] pytesseract not installed: {e}")
        return False

    # 测试OpenCV
    try:
        import cv2
        print("[OK] OpenCV installed")
    except ImportError as e:
        print(f"[WARNING] OpenCV not installed: {e}")

    # 测试Tesseract可执行文件
    try:
        # 在Windows上，可能需要指定tesseract路径
        tesseract_cmd = None

        # 常见Windows Tesseract安装路径
        possible_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            r"C:\Users\Lenovo\AppData\Local\Tesseract-OCR\tesseract.exe",
        ]

        for path in possible_paths:
            if os.path.exists(path):
                pytesseract.pytesseract.tesseract_cmd = path
                tesseract_cmd = path
                print(f"[OK] Found Tesseract: {path}")
                break

        if not tesseract_cmd:
            # 尝试系统PATH
            try:
                pytesseract.get_tesseract_version()
                print("[OK] Tesseract in system PATH")
            except:
                print("[ERROR] Tesseract executable not found")
                print("  Please install Tesseract on Windows:")
                print("  1. Download from https://github.com/UB-Mannheim/tesseract/wiki")
                print("  2. Or use Chocolatey: choco install tesseract")
                return False
    except Exception as e:
        print(f"[ERROR] Tesseract test failed: {e}")
        return False

    return True

def test_ocr_on_sample_image():
    """在示例图片上测试OCR"""
    print("\nTesting OCR recognition function...")

    # 创建一个简单的测试图片（白色背景上的黑色文字）
    from PIL import Image, ImageDraw, ImageFont

    # 创建图像
    img = Image.new('RGB', (400, 200), color='white')
    draw = ImageDraw.Draw(img)

    # 尝试使用系统字体
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except:
        font = ImageFont.load_default()

    # 添加文本
    text = "Hello, Tesseract OCR Test!"
    draw.text((50, 80), text, fill='black', font=font)

    # 保存测试图片
    test_image_path = "test_ocr_image.png"
    img.save(test_image_path)
    print(f"[OK] Created test image: {test_image_path}")

    # 使用OCR识别
    try:
        result = pytesseract.image_to_string(img)
        print(f"[OK] OCR result: {result.strip()}")

        # 检查识别准确性
        if text.lower() in result.lower():
            print("[OK] OCR recognition is accurate")
        else:
            print("[WARNING] OCR recognition may have deviation")

        # 获取详细数据
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
        print(f"[OK] Detected {len(data['text'])} text elements")

        # 显示置信度
        confidences = [c for c in data['conf'] if c != '-1']
        if confidences:
            avg_conf = sum(confidences) / len(confidences)
            print(f"[OK] Average confidence: {avg_conf:.1f}%")

    except Exception as e:
        print(f"[ERROR] OCR recognition failed: {e}")
        return False

    return True

def main():
    """主测试函数"""
    print("=" * 60)
    print("OCR Function Test")
    print("=" * 60)

    # 测试安装
    if not test_ocr_installation():
        print("\nOCR installation test failed, please check dependencies.")
        return 1

    # 测试OCR功能
    if not test_ocr_on_sample_image():
        print("\nOCR function test failed.")
        return 1

    print("\n" + "=" * 60)
    print("All tests passed! OCR function is working properly.")
    print("=" * 60)

    # 清理测试文件
    if os.path.exists("test_ocr_image.png"):
        os.remove("test_ocr_image.png")
        print("[OK] Cleaned up test files")

    return 0

if __name__ == "__main__":
    sys.exit(main())
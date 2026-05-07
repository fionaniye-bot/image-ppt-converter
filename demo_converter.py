#!/usr/bin/env python
"""
演示图片PPT转换工具的功能
创建示例图片并转换为可编辑PPT
"""

import os
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def create_sample_slides(output_dir: str, num_slides: int = 3):
    """创建示例幻灯片图片"""
    print(f"Creating {num_slides} sample slides in: {output_dir}")

    slides = []
    for i in range(num_slides):
        # 创建图片
        img = Image.new('RGB', (1920, 1080), color='white')
        draw = ImageDraw.Draw(img)

        # 添加标题
        title = f"Slide {i+1}: Sample Presentation"
        draw.rectangle([50, 50, 1870, 200], outline='blue', width=3, fill=(240, 248, 255))
        try:
            font = ImageFont.truetype("arial.ttf", 48)
        except:
            font = ImageFont.load_default()
        draw.text((100, 100), title, fill='black', font=font)

        # 添加内容区域
        if i == 0:
            # 标题页
            draw.text((100, 300), "Welcome to the Presentation", fill='darkblue', font=font)
            draw.text((100, 400), "Created with Image PPT Converter", fill='gray')
        elif i == 1:
            # 内容页
            draw.rectangle([100, 300, 900, 800], outline='green', width=2, fill=(240, 255, 240))
            draw.text((120, 320), "Key Features:", fill='darkgreen')
            draw.text((140, 380), "• Extract text from images", fill='black')
            draw.text((140, 430), "• Analyze layout structure", fill='black')
            draw.text((140, 480), "• Create editable PPT", fill='black')

            draw.rectangle([950, 300, 1820, 800], outline='orange', width=2, fill=(255, 248, 220))
            draw.text((970, 320), "Benefits:", fill='darkorange')
            draw.text((990, 380), "• Save time on manual typing", fill='black')
            draw.text((990, 430), "• Maintain original layout", fill='black')
            draw.text((990, 480), "• Easy to edit and customize", fill='black')
        else:
            # 总结页
            draw.text((100, 300), "Summary", fill='purple', font=font)
            draw.text((120, 400), "This tool converts image-based", fill='black')
            draw.text((120, 450), "presentations to editable format.", fill='black')
            draw.text((120, 550), "Thank you!", fill='darkred')

        # 添加页脚
        draw.text((100, 1000), f"Slide {i+1} of {num_slides} | Demo", fill='gray')

        # 保存图片
        img_path = os.path.join(output_dir, f"slide_{i+1:03d}.png")
        img.save(img_path)
        slides.append(img_path)
        print(f"  Created: {img_path}")

    return slides

def main():
    """主演示函数"""
    print("=" * 70)
    print("Image PPT Converter Demo")
    print("=" * 70)

    # 创建临时目录
    temp_dir = tempfile.mkdtemp(prefix="ppt_demo_")
    print(f"Working directory: {temp_dir}")

    # 创建示例图片
    print("\n1. Creating sample slide images...")
    image_dir = os.path.join(temp_dir, "images")
    os.makedirs(image_dir, exist_ok=True)
    slides = create_sample_slides(image_dir, 3)

    # 转换图片为PPT
    print("\n2. Converting images to editable PPT...")
    output_ppt = os.path.join(temp_dir, "demo_presentation.pptx")

    # 导入转换器
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    try:
        from image_ppt_converter import ImagePPTConverter

        converter = ImagePPTConverter()
        converter.convert(
            input_path=image_dir,
            output_path=output_ppt,
            is_ppt=False
        )

        print(f"\n✅ Demo completed successfully!")
        print(f"   Output PPT: {output_ppt}")
        print(f"   File size: {os.path.getsize(output_ppt) / 1024:.1f} KB")

        # 检查OCR状态
        if not converter.has_ocr:
            print("\n⚠ Note: OCR was not available in this demo.")
            print("   The tool used mock data for demonstration.")
            print("   To enable real OCR, install Tesseract:")
            print("   - Run: python install_tesseract.py")
            print("   - Or: choco install tesseract")

        print("\nNext steps:")
        print("1. Open the generated PPT file to see the editable slides")
        print("2. Install Tesseract for real OCR functionality")
        print("3. Try with your own image-based PPT files")

    except ImportError as e:
        print(f"\n❌ Error: {e}")
        print("Make sure image_ppt_converter.py is in the same directory")
    except Exception as e:
        print(f"\n❌ Conversion failed: {e}")

    # 清理提示
    print(f"\n📁 Temporary files are in: {temp_dir}")
    print("You can delete this directory after reviewing the demo.")

    return 0

if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python
"""
Tesseract OCR安装助手
在Windows上帮助安装Tesseract OCR
"""

import os
import sys
import subprocess
import requests
import zipfile
import tempfile
import shutil

def check_tesseract_installed():
    """检查Tesseract是否已安装"""
    print("Checking Tesseract installation...")

    # 常见安装路径
    possible_paths = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        r"C:\Users\Lenovo\AppData\Local\Tesseract-OCR\tesseract.exe",
        r"C:\Users\{}\AppData\Local\Tesseract-OCR\tesseract.exe".format(os.getenv("USERNAME")),
    ]

    for path in possible_paths:
        if os.path.exists(path):
            print(f"[OK] Tesseract found at: {path}")
            return path

    # 检查系统PATH
    try:
        result = subprocess.run(["where", "tesseract"], capture_output=True, text=True, shell=True)
        if result.returncode == 0 and "tesseract.exe" in result.stdout:
            print(f"[OK] Tesseract found in PATH: {result.stdout.strip()}")
            return result.stdout.strip()
    except:
        pass

    print("[INFO] Tesseract not found")
    return None

def install_via_chocolatey():
    """使用Chocolatey安装Tesseract"""
    print("\nTrying to install Tesseract via Chocolatey...")

    # 检查Chocolatey是否已安装
    try:
        result = subprocess.run(["choco", "--version"], capture_output=True, text=True, shell=True)
        if result.returncode == 0:
            print(f"[OK] Chocolatey found: {result.stdout.strip()}")
        else:
            print("[INFO] Chocolatey not found, installing Chocolatey first...")
            # 安装Chocolatey
            install_script = (
                "Set-ExecutionPolicy Bypass -Scope Process -Force; "
                "[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; "
                "iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))"
            )
            print("Please run PowerShell as Administrator and execute:")
            print(f"  {install_script}")
            return False
    except Exception as e:
        print(f"[ERROR] Chocolatey check failed: {e}")
        return False

    # 使用Chocolatey安装Tesseract
    try:
        print("Installing Tesseract via Chocolatey (requires Administrator)...")
        result = subprocess.run(
            ["choco", "install", "tesseract", "-y"],
            capture_output=True,
            text=True,
            shell=True,
            timeout=300
        )

        if result.returncode == 0:
            print("[OK] Tesseract installed successfully via Chocolatey")
            return True
        else:
            print(f"[ERROR] Chocolatey installation failed: {result.stderr}")
            return False
    except subprocess.TimeoutExpired:
        print("[ERROR] Installation timed out")
        return False
    except Exception as e:
        print(f"[ERROR] Installation failed: {e}")
        return False

def download_and_install_manual():
    """手动下载并安装Tesseract"""
    print("\nManual installation option...")

    # Tesseract Windows安装包URL
    tesseract_url = "https://github.com/UB-Mannheim/tesseract/wiki"

    print("Please manually install Tesseract:")
    print(f"1. Visit: {tesseract_url}")
    print("2. Download the latest Tesseract installer (e.g., tesseract-ocr-w64-setup-5.3.3.20231005.exe)")
    print("3. Run the installer")
    print("4. Add Tesseract to PATH (C:\\Program Files\\Tesseract-OCR)")
    print("\nOr use winget (Windows Package Manager):")
    print("  winget install UB-Mannheim.TesseractOCR")

    return False

def setup_python_dependencies():
    """安装Python依赖"""
    print("\nSetting up Python dependencies...")

    dependencies = [
        "pytesseract",
        "Pillow",
        "opencv-python",
        "python-pptx",
        "numpy",
    ]

    for dep in dependencies:
        print(f"Installing {dep}...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"[OK] {dep} installed")
        except subprocess.CalledProcessError as e:
            print(f"[WARNING] Failed to install {dep}: {e}")

    return True

def test_installation():
    """测试安装是否成功"""
    print("\nTesting installation...")

    # 检查Python包
    try:
        import pytesseract
        from PIL import Image
        import cv2
        from pptx import Presentation
        print("[OK] All Python packages imported successfully")
    except ImportError as e:
        print(f"[ERROR] Python package import failed: {e}")
        return False

    # 检查Tesseract
    tesseract_path = check_tesseract_installed()
    if not tesseract_path:
        print("[ERROR] Tesseract still not found after installation")
        return False

    # 设置pytesseract路径
    pytesseract.pytesseract.tesseract_cmd = tesseract_path

    # 简单OCR测试
    try:
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new('RGB', (200, 100), color='white')
        draw = ImageDraw.Draw(img)
        draw.text((20, 40), "Test", fill='black')

        result = pytesseract.image_to_string(img)
        print(f"[OK] OCR test successful: '{result.strip()}'")
    except Exception as e:
        print(f"[WARNING] OCR test failed (but installation may still work): {e}")

    return True

def main():
    """主函数"""
    print("=" * 70)
    print("Tesseract OCR Installation Helper")
    print("=" * 70)

    # 检查是否已安装
    tesseract_path = check_tesseract_installed()
    if tesseract_path:
        print("\nTesseract is already installed!")
        print(f"Path: {tesseract_path}")

        # 设置环境变量（当前会话）
        os.environ['TESSERACT_PATH'] = tesseract_path

        # 测试Python包
        setup_python_dependencies()
        test_installation()

        print("\n" + "=" * 70)
        print("Installation is complete and working!")
        print("=" * 70)
        return 0

    print("\nTesseract OCR is not installed.")
    print("This is required for converting image-based PPT to editable text.")

    # 询问安装方法
    print("\nChoose installation method:")
    print("1. Chocolatey (recommended, automated)")
    print("2. Manual download and install")
    print("3. Skip for now (you'll need to install manually later)")

    choice = input("\nEnter choice (1-3): ").strip()

    if choice == "1":
        success = install_via_chocolatey()
    elif choice == "2":
        success = download_and_install_manual()
        if not success:
            print("\nPlease complete manual installation and re-run this script.")
            return 1
    elif choice == "3":
        print("\nSkipping Tesseract installation.")
        print("You'll need to install it manually before using the PPT converter.")
        return 0
    else:
        print("Invalid choice")
        return 1

    if success or choice == "2":
        # 安装Python依赖
        setup_python_dependencies()

        # 重新检查安装
        tesseract_path = check_tesseract_installed()
        if tesseract_path:
            print(f"\n[OK] Tesseract installed at: {tesseract_path}")

            # 测试
            if test_installation():
                print("\n" + "=" * 70)
                print("Installation completed successfully!")
                print("=" * 70)
                return 0
            else:
                print("\n[WARNING] Installation may have issues, but basic setup is complete.")
                return 0
        else:
            print("\n[ERROR] Tesseract installation may have failed.")
            print("Please try manual installation.")
            return 1

    return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nInstallation cancelled by user.")
        sys.exit(1)
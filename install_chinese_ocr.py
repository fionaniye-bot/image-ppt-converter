#!/usr/bin/env python
"""
安装 Tesseract 中文语言包 (chi_sim)

由于网络限制，自动下载可能失败。如果自动下载失败，
请手动下载 chi_sim.traineddata 并放置到 Tesseract 的 tessdata 目录。

手动下载地址：
  https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata
  或使用镜像: https://github.com/tesseract-ocr/tessdata_fast/raw/main/chi_sim.traineddata
"""
import os
import sys
import shutil
import logging

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)


def find_tessdata_dirs():
    """查找可能的 tessdata 目录。"""
    candidates = [
        r'C:\Program Files\Tesseract-OCR\tessdata',
        r'C:\Program Files (x86)\Tesseract-OCR\tessdata',
    ]
    # 检查 PATH 中的 tesseract
    tesseract = shutil.which('tesseract')
    if tesseract:
        base = os.path.dirname(tesseract)
        candidates.append(os.path.join(base, 'tessdata'))
    return [d for d in candidates if os.path.isdir(d)]


def check_installed_langs(tessdata_dir):
    """检查已安装的语言包。"""
    if not os.path.isdir(tessdata_dir):
        return []
    langs = []
    for f in os.listdir(tessdata_dir):
        if f.endswith('.traineddata') and f not in ('osd.traineddata',):
            langs.append(f.replace('.traineddata', ''))
    return langs


def download_via_curl(url, output_path, timeout=120):
    """使用 curl 下载文件。"""
    import subprocess
    cmd = ['curl', '-L', '--connect-timeout', '30', '--max-time', str(timeout),
           '-o', output_path, url]
    logger.info(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0 and os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
        return True
    logger.warning(f"curl failed: {result.stderr}")
    return False


def download_via_python(url, output_path, timeout=120):
    """使用 Python urllib 下载文件。"""
    import urllib.request
    try:
        logger.info(f"Downloading: {url}")
        urllib.request.urlretrieve(url, output_path)
        if os.path.exists(output_path) and os.path.getsize(output_path) > 10000:
            return True
    except Exception as e:
        logger.warning(f"Python download failed: {e}")
    return False


def main():
    logger.info("=" * 60)
    logger.info("Tesseract 中文语言包安装工具")
    logger.info("=" * 60)

    # 查找 tessdata 目录
    tessdata_dirs = find_tessdata_dirs()
    if not tessdata_dirs:
        logger.error("未找到 Tesseract 安装目录！")
        logger.error("请先安装 Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki")
        sys.exit(1)

    tessdata_dir = tessdata_dirs[0]
    logger.info(f"Tesseract tessdata 目录: {tessdata_dir}")

    # 检查已有语言包
    installed = check_installed_langs(tessdata_dir)
    logger.info(f"已安装语言包: {installed}")

    if 'chi_sim' in installed:
        logger.info("中文语言包 (chi_sim) 已安装！")
        return

    # 下载 chi_sim
    output_path = os.path.join(tessdata_dir, 'chi_sim.traineddata')
    urls = [
        'https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata',
        'https://github.com/tesseract-ocr/tessdata_fast/raw/main/chi_sim.traineddata',
    ]

    for url in urls:
        logger.info(f"尝试下载: {url}")
        if download_via_curl(url, output_path):
            logger.info("下载成功！")
            break
        if download_via_python(url, output_path):
            logger.info("下载成功！")
            break
    else:
        logger.error("=" * 60)
        logger.error("自动下载失败！请手动安装：")
        logger.error("1. 打开浏览器访问:")
        logger.error("   https://github.com/tesseract-ocr/tessdata/raw/main/chi_sim.traineddata")
        logger.error(f"2. 下载文件后放入: {tessdata_dir}")
        logger.error("3. 文件名必须是: chi_sim.traineddata")
        logger.error("=" * 60)
        sys.exit(1)

    # 验证
    installed = check_installed_langs(tessdata_dir)
    if 'chi_sim' in installed:
        logger.info("中文语言包 (chi_sim) 安装成功！")
        logger.info(f"当前可用语言包: {installed}")
    else:
        logger.warning("安装可能未成功，请检查 tessdata 目录。")


if __name__ == '__main__':
    main()

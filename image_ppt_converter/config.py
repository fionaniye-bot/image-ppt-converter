"""
全局常量配置
"""
from pathlib import Path

# ============================================================
# 幻灯片尺寸（NotebookLM 默认 1280x720 pt）
# ============================================================
SLIDE_WIDTH_EMU = 16256000    # 1280 pt in EMU
SLIDE_HEIGHT_EMU = 9144000    # 720 pt in EMU
SLIDE_WIDTH_PT = 1280
SLIDE_HEIGHT_PT = 720

# ============================================================
# 图片提取尺寸（提取幻灯片图片时缩放到此分辨率）
# ============================================================
IMAGE_WIDTH = 1920
IMAGE_HEIGHT = 1080

# ============================================================
# OCR 配置
# ============================================================
OCR_LANG_DEFAULT = 'eng+chi_sim'  # 优先中英文混合
OCR_LANG_FALLBACK = 'eng'         # 回退仅英文
OCR_MIN_CONFIDENCE = 30           # 最低置信度阈值（0-100）
OCR_HIGH_CONFIDENCE = 60          # 高置信度阈值
OCR_RETRY_CONFIDENCE = 40         # 低于此值触发重试

# ============================================================
# 字体配置
# ============================================================
MIN_FONT_PT = 8
MAX_FONT_PT = 72
FONT_CJK = 'Microsoft YaHei'      # 中文字体
FONT_LATIN = 'Calibri'             # 西文字体
FONT_FALLBACK = 'Arial'            # 通用回退字体

# ============================================================
# 布局分析阈值
# ============================================================
TITLE_AREA_RATIO = 0.15           # 页面顶部多少比例以内算标题区
TITLE_MIN_FONT_PT = 20            # 标题最小字号
COLUMN_GAP_EMU = 100000           # 两列之间的最小间距（EMU）
LINE_MERGE_Y_THRESHOLD = 0.5      # Y坐标聚类阈值（占平均行高的比例）
WORD_GAP_THRESHOLD = 1.5          # 同行动词间距超过此倍数则加空格

# ============================================================
# 颜色采样配置
# ============================================================
COLOR_SAMPLE_CLUSTERS = 2         # K-means 聚类数
COLOR_DARK_LUMINANCE = 128        # 深色/亮色分界线

# ============================================================
# 路径
# ============================================================
TESSERACT_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
]
TESSDATA_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tessdata',
    r'C:\Program Files (x86)\Tesseract-OCR\tessdata',
]

# ============================================================
# PaddleOCR 配置
# ============================================================
PADDLE_LANG = 'ch'                 # PaddleOCR 语言（ch = 中英文混合）
PADDLE_USE_ANGLE_CLS = True        # 启用文字方向分类
PADDLE_DET_DB_THRESH = 0.3         # 检测阈值（降低以检出更多文本）
PADDLE_DET_DB_BOX_THRESH = 0.5     # 检测框阈值
PADDLE_GPU = False                 # 是否使用 GPU

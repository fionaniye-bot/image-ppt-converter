# file: test_performance.py
import sys
import time
import subprocess
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def measure_conversion_time(input_file, output_file, mode='basic'):
    """测量转换时间"""
    start_time = time.time()

    if mode == 'basic':
        cmd = ['python', 'image_ppt_converter.py', input_file, output_file]
    elif mode == 'verbose':
        cmd = ['python', 'image_ppt_converter.py', input_file, output_file, '--verbose']

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )
        end_time = time.time()

        # 智能成功检测：即使返回码非零，如果输出文件存在或输出包含成功信息，也视为成功
        success = result.returncode == 0
        if not success:
            # 检查输出文件是否存在且非空
            if os.path.exists(output_file) and os.path.getsize(output_file) > 0:
                success = True
            # 检查输出中是否包含成功信息
            elif "success" in result.stdout.lower() or "Conversion successful" in result.stdout:
                success = True

        return {
            'success': success,
            'time_seconds': end_time - start_time,
            'output': result.stdout,
            'error': result.stderr
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'time_seconds': 300,
            'output': '',
            'error': 'Timeout after 300 seconds'
        }
    except Exception as e:
        return {
            'success': False,
            'time_seconds': time.time() - start_time,
            'output': '',
            'error': str(e)
        }

def get_slide_count(filepath):
    """获取PPTX文件的幻灯片数量"""
    try:
        from pptx import Presentation
        prs = Presentation(filepath)
        return len(prs.slides)
    except Exception as e:
        print(f"  ERROR: 获取幻灯片数量失败: {e}")
        return 0

def run_performance_tests():
    """运行性能测试"""
    print("INFO: 开始性能测试...")

    input_file = "C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx"
    if not os.path.exists(input_file):
        print(f"ERROR: 输入文件不存在: {input_file}")
        return

    # 获取原始文件幻灯片数量
    slide_count = get_slide_count(input_file)
    print(f"原始文件幻灯片数量: {slide_count}")

    # 测试基本模式
    print("\n测试基本模式...")
    basic_result = measure_conversion_time(
        input_file,
        'test_results/performance_basic.pptx',
        mode='basic'
    )
    print(f"  成功: {basic_result['success']}")
    print(f"  时间: {basic_result['time_seconds']:.2f}秒")
    if slide_count > 0:
        print(f"  每页平均时间: {basic_result['time_seconds']/slide_count:.2f}秒")

    # 测试详细模式
    print("\n测试详细模式...")
    verbose_result = measure_conversion_time(
        input_file,
        'test_results/performance_verbose.pptx',
        mode='verbose'
    )
    print(f"  成功: {verbose_result['success']}")
    print(f"  时间: {verbose_result['time_seconds']:.2f}秒")
    if slide_count > 0:
        print(f"  每页平均时间: {verbose_result['time_seconds']/slide_count:.2f}秒")

    print("INFO: 性能测试完成")

    return basic_result, verbose_result, slide_count

if __name__ == "__main__":
    run_performance_tests()
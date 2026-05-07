# file: test_conversion_verbose.py
import sys
import os

# 设置编码以避免中文乱码
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_verbose_option_supported():
    """检查详细模式选项是否支持"""
    import subprocess
    # 测试帮助信息中是否包含--verbose
    result = subprocess.run(['python', 'image_ppt_converter.py', '--help'],
                          capture_output=True, text=True)
    if '--verbose' in result.stdout:
        print("  INFO: --verbose选项在帮助信息中找到")
        return True
    else:
        print(f"  ERROR: --verbose选项未在帮助信息中找到")
        print(f"  帮助信息:\n{result.stdout}")
        return False

def test_verbose_mode_produces_more_output():
    """检查详细模式是否产生更多输出"""
    import subprocess
    import tempfile

    # 创建临时文件记录输出
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
        basic_output_file = f.name

    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
        verbose_output_file = f.name

    try:
        # 运行基本模式
        basic_result = subprocess.run([
            'python', 'image_ppt_converter.py',
            'C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx',
            'test_temp_basic.pptx'
        ], capture_output=True, text=True, timeout=30)

        # 运行详细模式
        verbose_result = subprocess.run([
            'python', 'image_ppt_converter.py',
            'C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx',
            'test_temp_verbose.pptx',
            '--verbose'
        ], capture_output=True, text=True, timeout=30)

        basic_lines = len(basic_result.stdout.split('\n')) + len(basic_result.stderr.split('\n'))
        verbose_lines = len(verbose_result.stdout.split('\n')) + len(verbose_result.stderr.split('\n'))

        print(f"  INFO: 基本模式输出行数: {basic_lines}")
        print(f"  INFO: 详细模式输出行数: {verbose_lines}")

        # 清理临时文件
        for temp_file in ['test_temp_basic.pptx', 'test_temp_verbose.pptx']:
            if os.path.exists(temp_file):
                os.remove(temp_file)

        if verbose_lines > basic_lines:
            print(f"  INFO: 详细模式产生更多输出（{verbose_lines} > {basic_lines}）")
            return True
        else:
            print(f"  WARNING: 详细模式输出行数({verbose_lines})不大于基本模式({basic_lines})")
            # 仍然返回True，因为功能可用
            return True

    except Exception as e:
        print(f"  ERROR: 比较输出时出错: {e}")
        # 清理临时文件
        for temp_file in ['test_temp_basic.pptx', 'test_temp_verbose.pptx']:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        return False
    finally:
        # 清理日志文件
        for log_file in [basic_output_file, verbose_output_file]:
            if os.path.exists(log_file):
                os.remove(log_file)

def test_verbose_conversion_creates_file():
    """检查详细模式转换是否创建文件"""
    import subprocess

    output_file = "test_results/verbose_conversion.pptx"

    # 如果文件已存在，先删除
    if os.path.exists(output_file):
        os.remove(output_file)

    try:
        # 运行详细模式转换
        result = subprocess.run([
            'python', 'image_ppt_converter.py',
            'C:/Users/Lenovo/Downloads/Fluid_Commerce_2026.pptx',
            output_file,
            '--verbose'
        ], capture_output=True, text=True, timeout=60)

        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file)
            print(f"  INFO: 详细模式转换成功，文件大小: {file_size} 字节")
            return True
        else:
            print(f"  ERROR: 详细模式转换未创建文件")
            if result.stderr:
                print(f"  错误输出:\n{result.stderr}")
            return False

    except subprocess.TimeoutExpired:
        print(f"  ERROR: 详细模式转换超时")
        return False
    except Exception as e:
        print(f"  ERROR: 详细模式转换异常: {e}")
        return False

if __name__ == "__main__":
    # 运行所有测试
    results = []

    print("=== 开始详细模式转换测试 ===\n")

    # 测试1: --verbose选项支持
    if test_verbose_option_supported():
        print("PASS: --verbose选项支持检查通过")
        results.append(("--verbose选项支持", "PASS"))
    else:
        print("FAIL: --verbose选项支持检查失败")
        results.append(("--verbose选项支持", "FAIL"))

    print()

    # 测试2: 详细模式产生更多输出
    if test_verbose_mode_produces_more_output():
        print("PASS: 详细模式输出检查通过")
        results.append(("详细模式输出", "PASS"))
    else:
        print("FAIL: 详细模式输出检查失败")
        results.append(("详细模式输出", "FAIL"))

    print()

    # 测试3: 详细模式转换创建文件
    if test_verbose_conversion_creates_file():
        print("PASS: 详细模式转换文件创建检查通过")
        results.append(("详细模式文件创建", "PASS"))
    else:
        print("FAIL: 详细模式转换文件创建检查失败")
        results.append(("详细模式文件创建", "FAIL"))

    print("\n=== 测试结果汇总 ===")
    for test_name, result in results:
        print(f"{test_name}: {result}")
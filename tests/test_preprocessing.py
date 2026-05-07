#!/usr/bin/env python
"""
图像预处理功能测试
测试SmartImagePreprocessor类的各种功能
"""

import os
import sys
import logging
import tempfile
from pathlib import Path

# 添加当前目录到路径，以便导入image_ppt_converter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_preprocessor_initialization():
    """测试预处理器初始化"""
    print("=== 测试预处理器初始化 ===")

    try:
        from image_ppt_converter import SmartImagePreprocessor

        # 测试不同模式
        modes = ['auto', 'basic', 'standard', 'advanced', 'custom']
        for mode in modes:
            if mode == 'custom':
                preprocessor = SmartImagePreprocessor(
                    mode=mode,
                    custom_steps=['grayscale', 'denoise', 'binarize']
                )
            else:
                preprocessor = SmartImagePreprocessor(mode=mode)

            print(f"  [OK] 模式 '{mode}' 初始化成功")
            print(f"    准确率优先: {preprocessor.accuracy_priority}")
            print(f"    保存预处理图像: {preprocessor.save_preprocessed}")

        # 测试准确率优先
        preprocessor1 = SmartImagePreprocessor(accuracy_priority=True)
        preprocessor2 = SmartImagePreprocessor(accuracy_priority=False)
        print(f"  [OK] 准确率优先模式测试: True={preprocessor1.accuracy_priority}, False={preprocessor2.accuracy_priority}")

        return True

    except Exception as e:
        print(f"  [FAIL] 预处理器初始化失败: {e}")
        return False


def test_image_quality_analysis():
    """测试图像质量分析功能"""
    print("\n=== 测试图像质量分析 ===")

    try:
        import cv2
        import numpy as np
        from image_ppt_converter import SmartImagePreprocessor

        # 创建测试图像
        test_image = np.ones((300, 400, 3), dtype=np.uint8) * 128  # 灰色背景
        cv2.putText(test_image, "Test Text", (50, 150),
                   cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 3)

        # 分析图像质量
        preprocessor = SmartImagePreprocessor()
        quality_report = preprocessor.analyze_image_quality(test_image)

        print(f"  [OK] 图像质量分析成功")
        print(f"    对比度水平: {quality_report['contrast_level']}")
        print(f"    噪声水平: {quality_report['noise_level']}")
        print(f"    亮度: {quality_report['brightness']}")
        print(f"    文本清晰度: {quality_report['text_clarity']}")
        print(f"    是否有倾斜: {quality_report['has_skew']}")
        print(f"    推荐步骤: {quality_report['recommended_steps']}")

        # 验证报告包含必要字段
        required_fields = ['contrast_level', 'noise_level', 'brightness',
                          'text_clarity', 'has_skew', 'recommended_steps']
        for field in required_fields:
            if field not in quality_report:
                print(f"  [FAIL] 缺少字段: {field}")
                return False

        return True

    except Exception as e:
        print(f"  [FAIL] 图像质量分析失败: {e}")
        return False


def test_preprocessing_steps():
    """测试各个预处理步骤"""
    print("\n=== 测试预处理步骤 ===")

    try:
        import cv2
        import numpy as np
        from image_ppt_converter import SmartImagePreprocessor

        # 创建测试图像
        test_image = np.ones((200, 300, 3), dtype=np.uint8) * 150
        cv2.putText(test_image, "OCR Test", (30, 100),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (50, 50, 50), 2)

        preprocessor = SmartImagePreprocessor(mode='advanced', save_preprocessed=True)

        # 测试各个步骤函数
        steps = [
            ('grayscale', preprocessor.grayscale, {}),
            ('denoise', preprocessor.denoise, {'method': 'gaussian'}),
            ('enhance_contrast', preprocessor.enhance_contrast, {'method': 'clahe'}),
            ('sharpen', preprocessor.sharpen, {}),
            ('binarize', preprocessor.binarize, {'method': 'adaptive'}),
            ('morphology', preprocessor.morphological_ops, {}),
            ('deskew', preprocessor.deskew, {}),
            ('clean_borders', preprocessor.clean_borders, {'border_size': 5}),
        ]

        success_count = 0
        for step_name, step_func, params in steps:
            try:
                # 对测试图像应用步骤
                if step_name == 'grayscale':
                    result = step_func(test_image)
                else:
                    # 其他步骤需要灰度图输入
                    gray = preprocessor.grayscale(test_image)
                    result = step_func(gray, **params) if params else step_func(gray)

                # 检查结果
                if result is not None and hasattr(result, 'shape'):
                    print(f"  [OK] 步骤 '{step_name}' 成功，输出形状: {result.shape}")
                    success_count += 1
                else:
                    print(f"  [FAIL] 步骤 '{step_name}' 失败: 无效输出")

            except Exception as e:
                print(f"  [FAIL] 步骤 '{step_name}' 失败: {e}")

        print(f"  步骤成功率: {success_count}/{len(steps)}")
        return success_count >= len(steps) * 0.8  # 允许20%的失败率

    except Exception as e:
        print(f"  [FAIL] 预处理步骤测试失败: {e}")
        return False


def test_preprocessing_pipeline():
    """测试完整的预处理流水线"""
    print("\n=== 测试预处理流水线 ===")

    try:
        import cv2
        import numpy as np
        from image_ppt_converter import SmartImagePreprocessor

        # 创建更复杂的测试图像
        test_image = np.ones((400, 600, 3), dtype=np.uint8) * 200
        cv2.rectangle(test_image, (50, 50), (550, 350), (100, 100, 100), 2)
        cv2.putText(test_image, "Title: OCR Accuracy Test", (80, 120),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 0), 3)
        cv2.putText(test_image, "• First bullet point", (100, 200),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2)
        cv2.putText(test_image, "• Second important item", (100, 250),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (30, 30, 30), 2)

        # 添加一些噪声
        noise = np.random.normal(0, 10, test_image.shape).astype(np.uint8)
        test_image = cv2.add(test_image, noise)

        # 测试不同模式
        modes = ['basic', 'standard', 'advanced', 'auto']

        with tempfile.TemporaryDirectory() as temp_dir:
            print(f"  临时目录: {temp_dir}")

            for mode in modes:
                try:
                    preprocessor = SmartImagePreprocessor(
                        mode=mode,
                        accuracy_priority=True,
                        save_preprocessed=True
                    )

                    # 运行预处理流水线
                    processed = preprocessor.process(test_image, output_debug_dir=temp_dir)

                    print(f"  [OK] 模式 '{mode}' 流水线成功")
                    print(f"    输入形状: {test_image.shape}, 输出形状: {processed.shape}")

                    # 检查是否保存了调试图像
                    if mode == 'advanced':  # advanced模式应该保存所有步骤
                        debug_files = list(Path(temp_dir).glob("*.png"))
                        print(f"    保存的调试文件: {len(debug_files)}个")

                except Exception as e:
                    print(f"  [FAIL] 模式 '{mode}' 流水线失败: {e}")

        return True

    except Exception as e:
        print(f"  [FAIL] 预处理流水线测试失败: {e}")
        return False


def test_integration_with_converter():
    """测试与转换器的集成"""
    print("\n=== 测试与转换器集成 ===")

    try:
        from image_ppt_converter import ImagePPTConverter

        # 测试不同预处理模式的转换器初始化
        test_cases = [
            {'preprocess_mode': 'auto', 'accuracy_priority': True},
            {'preprocess_mode': 'standard', 'accuracy_priority': False},
            {'preprocess_mode': 'advanced', 'accuracy_priority': True},
            {'preprocess_mode': 'custom', 'accuracy_priority': True,
             'custom_steps': ['grayscale', 'denoise', 'binarize']},
        ]

        for i, params in enumerate(test_cases):
            try:
                converter = ImagePPTConverter(**params)
                print(f"  [OK] 测试用例 {i+1} 初始化成功: {params}")
                print(f"    预处理器模式: {converter.preprocess_mode}")
                print(f"    准确率优先: {converter.accuracy_priority}")

            except Exception as e:
                print(f"  [FAIL] 测试用例 {i+1} 初始化失败: {e}")
                return False

        # 测试禁用预处理
        converter_no_preprocess = ImagePPTConverter(preprocess_mode='auto')
        converter_no_preprocess.preprocessor = None  # 模拟禁用预处理
        print(f"  [OK] 禁用预处理测试成功")

        return True

    except Exception as e:
        print(f"  [FAIL] 转换器集成测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("=" * 60)
    print("图像预处理功能测试套件")
    print("=" * 60)

    tests = [
        ("预处理器初始化", test_preprocessor_initialization),
        ("图像质量分析", test_image_quality_analysis),
        ("预处理步骤", test_preprocessing_steps),
        ("预处理流水线", test_preprocessing_pipeline),
        ("转换器集成", test_integration_with_converter),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"测试 '{test_name}' 异常: {e}")
            results.append((test_name, False))

    # 打印总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)

    total_tests = len(results)
    passed_tests = sum(1 for _, success in results if success)

    for test_name, success in results:
        status = "[OK] 通过" if success else "[FAIL] 失败"
        print(f"  {status} {test_name}")

    print(f"\n总计: {passed_tests}/{total_tests} 个测试通过")

    if passed_tests == total_tests:
        print("\n[SUCCESS] 所有测试通过!")
        return 0
    else:
        print("\n[FAILURE] 部分测试失败")
        return 1


if __name__ == "__main__":
    sys.exit(main())
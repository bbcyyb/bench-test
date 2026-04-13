#!/usr/bin/env python3
"""测试数据集加载功能"""

import sys
sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

from swe_bench_multilingual.dataset.loader import DatasetLoader
from swe_bench_multilingual.core.logging import get_logger

# 获取日志器
logger = get_logger()

def test_java_instance():
    """测试获取Java实例"""
    print("=== 测试获取Java实例 ===")
    
    try:
        # 创建数据集加载器
        loader = DatasetLoader(cache_enabled=False, streaming=True)
        
        # 加载数据集（仅Java）
        print("加载数据集（仅Java）...")
        dataset = loader.load_dataset(split="test", language_filter=["java"])
        
        # 获取数据集信息
        info = loader.get_dataset_info()
        print(f"数据集信息: {info['name']}")
        print(f"描述: {info['description']}")
        print(f"分割: {info['splits']}")
        print(f"特征: {info['features']}")
        
        # 尝试获取第一个Java实例
        print("\n尝试获取第一个Java实例...")
        java_example = None
        count = 0
        
        for example in dataset:
            if example.get("language", "").lower() == "java":
                java_example = example
                break
            count += 1
            if count > 100:  # 最多检查100个示例
                break
        
        if java_example:
            print("✓ 成功获取Java实例")
            print(f"实例ID: {java_example.get('instance_id', 'N/A')}")
            print(f"仓库: {java_example.get('repo', 'N/A')}")
            print(f"语言: {java_example.get('language', 'N/A')}")
            print(f"问题描述长度: {len(java_example.get('problem_statement', ''))} 字符")
            print(f"补丁长度: {len(java_example.get('patch', ''))} 字符")
            
            # 检查测试用例
            test_cases = java_example.get('test_cases', [])
            if test_cases:
                print(f"测试用例数量: {len(test_cases)}")
                if len(test_cases) > 0:
                    print(f"第一个测试用例: {test_cases[0][:100]}...")
            else:
                print("测试用例: 无")
            
            return java_example
        else:
            print("✗ 未找到Java实例")
            return None
            
    except Exception as e:
        print(f"✗ 获取Java实例失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_typescript_instance():
    """测试获取TypeScript实例"""
    print("\n=== 测试获取TypeScript实例 ===")
    
    try:
        # 创建数据集加载器
        loader = DatasetLoader(cache_enabled=False, streaming=True)
        
        # 加载数据集（仅TypeScript）
        print("加载数据集（仅TypeScript）...")
        dataset = loader.load_dataset(split="test", language_filter=["typescript"])
        
        # 尝试获取第一个TypeScript实例
        print("尝试获取第一个TypeScript实例...")
        ts_example = None
        count = 0
        
        for example in dataset:
            if example.get("language", "").lower() == "typescript":
                ts_example = example
                break
            count += 1
            if count > 100:  # 最多检查100个示例
                break
        
        if ts_example:
            print("✓ 成功获取TypeScript实例")
            print(f"实例ID: {ts_example.get('instance_id', 'N/A')}")
            print(f"仓库: {ts_example.get('repo', 'N/A')}")
            print(f"语言: {ts_example.get('language', 'N/A')}")
            print(f"问题描述长度: {len(ts_example.get('problem_statement', ''))} 字符")
            print(f"补丁长度: {len(ts_example.get('patch', ''))} 字符")
            
            # 检查测试用例
            test_cases = ts_example.get('test_cases', [])
            if test_cases:
                print(f"测试用例数量: {len(test_cases)}")
                if len(test_cases) > 0:
                    print(f"第一个测试用例: {test_cases[0][:100]}...")
            else:
                print("测试用例: 无")
            
            return ts_example
        else:
            print("✗ 未找到TypeScript实例")
            return None
            
    except Exception as e:
        print(f"✗ 获取TypeScript实例失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """主函数"""
    print("开始测试数据集加载...")
    
    # 测试Java实例
    java_instance = test_java_instance()
    
    # 测试TypeScript实例
    ts_instance = test_typescript_instance()
    
    print("\n=== 测试结果 ===")
    if java_instance:
        print(f"✓ Java实例获取成功: {java_instance.get('instance_id', 'N/A')}")
    else:
        print("✗ Java实例获取失败")
    
    if ts_instance:
        print(f"✓ TypeScript实例获取成功: {ts_instance.get('instance_id', 'N/A')}")
    else:
        print("✗ TypeScript实例获取失败")
    
    return java_instance, ts_instance

if __name__ == "__main__":
    main()
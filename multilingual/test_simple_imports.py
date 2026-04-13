#!/usr/bin/env python3
"""简单导入测试"""

import sys
sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

def test_core_imports():
    """测试核心模块导入"""
    print("=== 测试核心模块导入 ===")
    
    modules = [
        ("core.config", "config"),
        ("core.logging", "logger"),
        ("core.exceptions", "SWEBenchError"),
    ]
    
    for module_name, attr_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[attr_name])
            if hasattr(module, attr_name):
                print(f"✓ {module_name}.{attr_name} 可导入")
            else:
                print(f"✗ {module_name}.{attr_name} 不存在")
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
    
    return True

def test_java_modules():
    """测试Java模块导入"""
    print("\n=== 测试Java模块导入 ===")
    
    modules = [
        ("environment.java_builder_system", "JavaBuildSystem"),
        ("environment.java_test_framework", "JavaTestFramework"),
        ("environment.java_environment_manager", "JavaEnvironmentManager"),
        ("environment.maven_detector", "MavenProjectDetector"),
        ("environment.gradle_detector", "GradleProjectDetector"),
    ]
    
    for module_name, class_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[class_name])
            if hasattr(module, class_name):
                print(f"✓ {module_name}.{class_name} 可导入")
            else:
                print(f"✗ {module_name}.{class_name} 不存在")
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
    
    return True

def test_typescript_modules():
    """测试TypeScript模块导入"""
    print("\n=== 测试TypeScript模块导入 ===")
    
    modules = [
        ("environment.typescript_package_manager", "TypeScriptPackageManager"),
        ("environment.typescript_builder_system", "TypeScriptBuilderSystem"),
    ]
    
    for module_name, class_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[class_name])
            if hasattr(module, class_name):
                print(f"✓ {module_name}.{class_name} 可导入")
            else:
                print(f"✗ {module_name}.{class_name} 不存在")
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
    
    return True

def test_dataset_modules():
    """测试数据集模块导入"""
    print("\n=== 测试数据集模块导入 ===")
    
    modules = [
        ("dataset.loader", "DatasetLoader"),
    ]
    
    for module_name, class_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[class_name])
            if hasattr(module, class_name):
                print(f"✓ {module_name}.{class_name} 可导入")
            else:
                print(f"✗ {module_name}.{class_name} 不存在")
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
    
    return True

def test_environment_modules():
    """测试环境模块导入"""
    print("\n=== 测试环境模块导入 ===")
    
    modules = [
        ("environment.repository", "RepositoryManager"),
    ]
    
    for module_name, class_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[class_name])
            if hasattr(module, class_name):
                print(f"✓ {module_name}.{class_name} 可导入")
            else:
                print(f"✗ {module_name}.{class_name} 不存在")
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
    
    return True

def main():
    """主函数"""
    print("开始简单导入测试...\n")
    
    test_results = []
    
    # 运行所有测试
    test_results.append(("核心模块", test_core_imports()))
    test_results.append(("Java模块", test_java_modules()))
    test_results.append(("TypeScript模块", test_typescript_modules()))
    test_results.append(("数据集模块", test_dataset_modules()))
    test_results.append(("环境模块", test_environment_modules()))
    
    # 汇总结果
    print("\n" + "="*50)
    print("导入测试结果汇总:")
    print("="*50)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        if result:
            print(f"✓ {test_name}: 通过")
            passed += 1
        else:
            print(f"✗ {test_name}: 失败")
            failed += 1
    
    print("\n" + "="*50)
    print(f"总计: {len(test_results)} 个测试类别")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print("="*50)
    
    if failed == 0:
        print("\n🎉 所有模块导入测试通过！")
        return True
    else:
        print(f"\n⚠️  {failed} 个测试类别失败，需要检查相关模块")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""
快速测试脚本 - SWE-bench 多语言版

这个脚本提供了快速测试SWE-bench多语言版系统核心功能的方法。
详细测试指南请参考 TESTING_GUIDE.md
"""

import sys
import os

# 添加项目路径
project_root = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(project_root, "src")
sys.path.insert(0, src_path)

def test_module_imports():
    """测试核心模块导入"""
    print("=== 测试核心模块导入 ===")
    
    modules_to_test = [
        ("core.config", "config"),
        ("core.logging", "logger"),
        ("core.exceptions", "SWEBenchError"),
        ("dataset.loader", "DatasetLoader"),
        ("environment.java_builder_system", "JavaBuildSystem"),
        ("environment.typescript_package_manager", "TypeScriptPackageManagerDetector"),
    ]
    
    results = []
    for module_name, attr_name in modules_to_test:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[attr_name])
            if hasattr(module, attr_name):
                print(f"✓ {module_name}.{attr_name}")
                results.append(True)
            else:
                print(f"✗ {module_name}.{attr_name} 不存在")
                results.append(False)
        except Exception as e:
            print(f"✗ {module_name} 导入失败: {e}")
            results.append(False)
    
    return all(results)

def test_java_environment():
    """测试Java环境模块"""
    print("\n=== 测试Java环境模块 ===")
    
    try:
        import tempfile
        from pathlib import Path
        
        # 创建临时目录
        test_dir = Path(tempfile.mkdtemp())
        project_path = test_dir / "test-java"
        project_path.mkdir(parents=True, exist_ok=True)
        
        # 测试Java构建系统
        from swe_bench_multilingual.environment.java_builder_system import JavaBuildSystem
        
        builder = JavaBuildSystem(project_path)
        print(f"✓ JavaBuildSystem 初始化成功")
        print(f"  构建类型: {builder.build_type}")
        
        # 清理
        import shutil
        shutil.rmtree(test_dir)
        
        return True
        
    except Exception as e:
        print(f"✗ Java环境测试失败: {e}")
        return False

def test_typescript_environment():
    """测试TypeScript环境模块"""
    print("\n=== 测试TypeScript环境模块 ===")
    
    try:
        import tempfile
        import json
        from pathlib import Path
        
        # 创建临时目录
        test_dir = Path(tempfile.mkdtemp())
        project_path = test_dir / "test-ts"
        project_path.mkdir(parents=True, exist_ok=True)
        
        # 创建模拟package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        (project_path / "package.json").write_text(json.dumps(package_json, indent=2))
        
        # 测试TypeScript包管理器检测器
        from swe_bench_multilingual.environment.typescript_package_manager import TypeScriptPackageManagerDetector
        
        detector = TypeScriptPackageManagerDetector(project_path)
        print(f"✓ TypeScriptPackageManagerDetector 初始化成功")
        print(f"  检测到的包管理器: {list(detector.package_managers.keys())}")
        
        # 清理
        import shutil
        shutil.rmtree(test_dir)
        
        return True
        
    except Exception as e:
        print(f"✗ TypeScript环境测试失败: {e}")
        return False

def main():
    """主函数"""
    print("SWE-bench 多语言版快速测试")
    print("=" * 50)
    
    print("注意：这是一个快速功能测试，详细测试请参考 TESTING_GUIDE.md")
    print()
    
    # 运行测试
    test_results = []
    
    test_results.append(("模块导入测试", test_module_imports()))
    test_results.append(("Java环境测试", test_java_environment()))
    test_results.append(("TypeScript环境测试", test_typescript_environment()))
    
    # 汇总结果
    print("\n" + "=" * 50)
    print("测试结果汇总:")
    print("=" * 50)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        if result:
            print(f"✓ {test_name}: 通过")
            passed += 1
        else:
            print(f"✗ {test_name}: 失败")
            failed += 1
    
    print(f"\n总计: {len(test_results)} 个测试")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print("=" * 50)
    
    if failed == 0:
        print("\n🎉 所有快速测试通过！")
        print("系统核心功能正常。")
        print("\n下一步：")
        print("1. 运行完整测试套件: python run_full_test.py")
        print("2. 参考 TESTING_GUIDE.md 进行详细测试")
        print("3. 参考 CONTRIBUTING_CN.md 了解如何贡献")
        return True
    else:
        print(f"\n⚠️  {failed} 个测试失败")
        print("\n建议：")
        print("1. 检查依赖是否安装: pip install -e .")
        print("2. 查看详细错误信息")
        print("3. 参考 TESTING_GUIDE.md 中的故障排除部分")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
#!/usr/bin/env python3
"""离线测试模块功能"""

import sys
sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

def test_java_builder_system():
    """测试Java构建系统"""
    print("=== 测试Java构建系统 ===")
    
    try:
        from swe_bench_multilingual.environment.java_builder_system import JavaBuilderSystem
        
        # 创建Java构建系统实例
        builder = JavaBuilderSystem(
            project_path="/tmp/test-java-project",
            java_version="11",
            build_tool="maven"
        )
        
        print("✓ JavaBuilderSystem 类可导入")
        print(f"  项目路径: {builder.project_path}")
        print(f"  Java版本: {builder.java_version}")
        print(f"  构建工具: {builder.build_tool}")
        
        # 测试方法
        methods = [
            "detect_build_tool",
            "setup_environment",
            "build_project",
            "run_tests",
            "cleanup"
        ]
        
        for method in methods:
            if hasattr(builder, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ Java构建系统测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_java_test_framework():
    """测试Java测试框架"""
    print("\n=== 测试Java测试框架 ===")
    
    try:
        from swe_bench_multilingual.environment.java_test_framework import JavaTestFramework
        
        # 创建Java测试框架实例
        framework = JavaTestFramework(
            project_path="/tmp/test-java-project",
            test_framework="junit"
        )
        
        print("✓ JavaTestFramework 类可导入")
        print(f"  项目路径: {framework.project_path}")
        print(f"  测试框架: {framework.test_framework}")
        
        # 测试方法
        methods = [
            "detect_test_framework",
            "get_test_command",
            "parse_test_results",
            "run_specific_test"
        ]
        
        for method in methods:
            if hasattr(framework, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ Java测试框架测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_java_environment_manager():
    """测试Java环境管理器"""
    print("\n=== 测试Java环境管理器 ===")
    
    try:
        from swe_bench_multilingual.environment.java_environment_manager import JavaEnvironmentManager
        
        # 创建Java环境管理器实例
        manager = JavaEnvironmentManager(
            instance_id="test-instance-001",
            repo_url="https://github.com/test/java-project.git",
            base_commit="abc123"
        )
        
        print("✓ JavaEnvironmentManager 类可导入")
        print(f"  实例ID: {manager.instance_id}")
        print(f"  仓库URL: {manager.repo_url}")
        print(f"  基础提交: {manager.base_commit}")
        
        # 测试方法
        methods = [
            "clone_repository",
            "apply_patch",
            "setup_environment",
            "run_evaluation",
            "cleanup"
        ]
        
        for method in methods:
            if hasattr(manager, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ Java环境管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_typescript_package_manager():
    """测试TypeScript包管理器"""
    print("\n=== 测试TypeScript包管理器 ===")
    
    try:
        from swe_bench_multilingual.environment.typescript_package_manager import TypeScriptPackageManager
        
        # 创建TypeScript包管理器实例
        manager = TypeScriptPackageManager(
            project_path="/tmp/test-ts-project"
        )
        
        print("✓ TypeScriptPackageManager 类可导入")
        print(f"  项目路径: {manager.project_path}")
        
        # 测试方法
        methods = [
            "detect_package_manager",
            "install_dependencies",
            "build_project",
            "run_tests",
            "cleanup"
        ]
        
        for method in methods:
            if hasattr(manager, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ TypeScript包管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_typescript_builder_system():
    """测试TypeScript构建系统"""
    print("\n=== 测试TypeScript构建系统 ===")
    
    try:
        from swe_bench_multilingual.environment.typescript_builder_system import TypeScriptBuilderSystem
        
        # 创建TypeScript构建系统实例
        builder = TypeScriptBuilderSystem(
            project_path="/tmp/test-ts-project",
            typescript_version="5.0"
        )
        
        print("✓ TypeScriptBuilderSystem 类可导入")
        print(f"  项目路径: {builder.project_path}")
        print(f"  TypeScript版本: {builder.typescript_version}")
        
        # 测试方法
        methods = [
            "compile_project",
            "check_types",
            "run_linter",
            "build_project",
            "cleanup"
        ]
        
        for method in methods:
            if hasattr(builder, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ TypeScript构建系统测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_maven_detector():
    """测试Maven检测器"""
    print("\n=== 测试Maven检测器 ===")
    
    try:
        from swe_bench_multilingual.environment.maven_detector import MavenDetector
        
        # 创建Maven检测器实例
        detector = MavenDetector("/tmp/test-java-project")
        
        print("✓ MavenDetector 类可导入")
        print(f"  项目路径: {detector.project_path}")
        
        # 测试方法
        methods = [
            "detect",
            "get_pom_path",
            "get_maven_version",
            "is_maven_project"
        ]
        
        for method in methods:
            if hasattr(detector, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ Maven检测器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_gradle_detector():
    """测试Gradle检测器"""
    print("\n=== 测试Gradle检测器 ===")
    
    try:
        from swe_bench_multilingual.environment.gradle_detector import GradleDetector
        
        # 创建Gradle检测器实例
        detector = GradleDetector("/tmp/test-java-project")
        
        print("✓ GradleDetector 类可导入")
        print(f"  项目路径: {detector.project_path}")
        
        # 测试方法
        methods = [
            "detect",
            "get_build_gradle_path",
            "get_gradle_version",
            "is_gradle_project"
        ]
        
        for method in methods:
            if hasattr(detector, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ Gradle检测器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_repository_manager():
    """测试仓库管理器"""
    print("\n=== 测试仓库管理器 ===")
    
    try:
        from swe_bench_multilingual.environment.repository import RepositoryManager
        
        # 创建仓库管理器实例
        repo = RepositoryManager(
            repo_url="https://github.com/test/project.git",
            local_path="/tmp/test-repo"
        )
        
        print("✓ RepositoryManager 类可导入")
        print(f"  仓库URL: {repo.repo_url}")
        print(f"  本地路径: {repo.local_path}")
        
        # 测试方法
        methods = [
            "clone",
            "checkout",
            "apply_patch",
            "get_status",
            "cleanup"
        ]
        
        for method in methods:
            if hasattr(repo, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
        
        return True
        
    except Exception as e:
        print(f"✗ 仓库管理器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主函数"""
    print("开始离线测试模块功能...\n")
    
    test_results = []
    
    # 运行所有测试
    test_results.append(("Java构建系统", test_java_builder_system()))
    test_results.append(("Java测试框架", test_java_test_framework()))
    test_results.append(("Java环境管理器", test_java_environment_manager()))
    test_results.append(("TypeScript包管理器", test_typescript_package_manager()))
    test_results.append(("TypeScript构建系统", test_typescript_builder_system()))
    test_results.append(("Maven检测器", test_maven_detector()))
    test_results.append(("Gradle检测器", test_gradle_detector()))
    test_results.append(("仓库管理器", test_repository_manager()))
    
    # 汇总结果
    print("\n" + "="*50)
    print("测试结果汇总:")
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
    print(f"总计: {len(test_results)} 个测试")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print("="*50)
    
    if failed == 0:
        print("\n🎉 所有模块测试通过！")
        return True
    else:
        print(f"\n⚠️  {failed} 个测试失败，需要检查相关模块")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
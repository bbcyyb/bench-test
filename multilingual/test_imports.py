#!/usr/bin/env python3
"""测试所有模块的导入"""

import sys
import os

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

modules_to_test = [
    # 核心模块
    ("swe_bench_multilingual.core.logging", "logger"),
    ("swe_bench_multilingual.core.config", "config"),
    ("swe_bench_multilingual.core.exceptions", "BuildError"),
    
    # 数据集模块
    ("swe_bench_multilingual.dataset.loader", "DatasetLoader"),
    ("swe_bench_multilingual.dataset.parser", "DatasetParser"),
    
    # Java环境模块
    ("swe_bench_multilingual.environment.java_builder", "JavaDockerBuilder"),
    ("swe_bench_multilingual.environment.java_builder_system", "JavaBuildSystem"),
    ("swe_bench_multilingual.environment.java_test_framework", "JavaTestFrameworkDetector"),
    ("swe_bench_multilingual.environment.java_environment_manager", "JavaEnvironmentManager"),
    
    # TypeScript环境模块
    ("swe_bench_multilingual.environment.typescript_docker_builder", "TypeScriptDockerBuilder"),
    ("swe_bench_multilingual.environment.typescript_package_manager", "TypeScriptPackageManagerDetector"),
    ("swe_bench_multilingual.environment.typescript_builder_system", "TypeScriptBuilderSystem"),
]

print("开始测试模块导入...")
print("=" * 60)

success_count = 0
fail_count = 0

for module_name, class_name in modules_to_test:
    try:
        # 尝试导入模块
        module = __import__(module_name, fromlist=[class_name])
        
        # 尝试获取类
        if hasattr(module, class_name):
            cls = getattr(module, class_name)
            print(f"✅ {module_name}.{class_name} - 导入成功")
            success_count += 1
        else:
            print(f"❌ {module_name}.{class_name} - 类未找到")
            fail_count += 1
            
    except ImportError as e:
        print(f"❌ {module_name}.{class_name} - 导入失败: {e}")
        fail_count += 1
    except Exception as e:
        print(f"❌ {module_name}.{class_name} - 错误: {e}")
        fail_count += 1

print("=" * 60)
print(f"测试完成: 成功 {success_count}, 失败 {fail_count}, 总计 {len(modules_to_test)}")

if fail_count > 0:
    print("\n注意: 由于缺少依赖，部分导入失败是预期的。")
    print("需要安装的依赖:")
    print("  pip install pydantic docker gitpython click rich psutil pyyaml datasets")
    sys.exit(1)
else:
    print("\n所有模块导入成功!")
    sys.exit(0)
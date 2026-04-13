# SWE-bench 多语言版测试指南

## 概述

本指南将帮助你逐步测试SWE-bench多语言版系统，包括从Multi-SWE-bench数据集获取Java和TypeScript实例，并运行全套测试。

## 环境准备

### 1. 系统要求
- Python 3.8+
- Docker
- Git
- 网络连接（访问Hugging Face）

### 2. 项目设置
```bash
# 克隆项目（如果尚未克隆）
git clone <repository-url>
cd swe-bench/multilingual

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -e .
```

## 测试步骤

### 步骤1: 验证环境配置

#### 1.1 检查核心依赖
```bash
# 在虚拟环境中运行
python -c "
import datasets
import docker
import git
import click
import pydantic
print('所有核心依赖已安装')
"
```

#### 1.2 测试模块导入
```bash
# 运行导入测试
python test_simple_imports.py
```

### 步骤2: 测试数据集加载

#### 2.1 创建测试脚本
创建文件 `test_dataset_real.py`:
```python
#!/usr/bin/env python3
"""真实数据集测试"""

import sys
sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

from swe_bench_multilingual.dataset.loader import DatasetLoader
from swe_bench_multilingual.core.logging import get_logger

logger = get_logger()

def load_java_instance():
    """加载Java实例"""
    print("=== 加载Java实例 ===")
    
    try:
        loader = DatasetLoader(cache_enabled=True, streaming=True)
        
        # 加载测试分割的Java数据
        dataset = loader.load_dataset(
            split="test",
            language_filter=["java"]
        )
        
        print("数据集加载成功，开始查找Java实例...")
        
        # 获取前几个Java实例
        java_instances = []
        count = 0
        
        for example in dataset:
            if example.get("language", "").lower() == "java":
                java_instances.append(example)
                print(f"找到Java实例 {len(java_instances)}: {example.get('instance_id', 'N/A')}")
                
                if len(java_instances) >= 3:  # 获取3个实例
                    break
            
            count += 1
            if count >= 1000:  # 安全限制
                print("搜索了1000个实例，停止搜索")
                break
        
        if java_instances:
            print(f"\n成功获取 {len(java_instances)} 个Java实例")
            return java_instances[0]  # 返回第一个实例
        else:
            print("未找到Java实例")
            return None
            
    except Exception as e:
        print(f"加载Java实例失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def load_typescript_instance():
    """加载TypeScript实例"""
    print("\n=== 加载TypeScript实例 ===")
    
    try:
        loader = DatasetLoader(cache_enabled=True, streaming=True)
        
        # 加载测试分割的TypeScript数据
        dataset = loader.load_dataset(
            split="test",
            language_filter=["typescript"]
        )
        
        print("数据集加载成功，开始查找TypeScript实例...")
        
        # 获取前几个TypeScript实例
        ts_instances = []
        count = 0
        
        for example in dataset:
            if example.get("language", "").lower() == "typescript":
                ts_instances.append(example)
                print(f"找到TypeScript实例 {len(ts_instances)}: {example.get('instance_id', 'N/A')}")
                
                if len(ts_instances) >= 3:  # 获取3个实例
                    break
            
            count += 1
            if count >= 1000:  # 安全限制
                print("搜索了1000个实例，停止搜索")
                break
        
        if ts_instances:
            print(f"\n成功获取 {len(ts_instances)} 个TypeScript实例")
            return ts_instances[0]  # 返回第一个实例
        else:
            print("未找到TypeScript实例")
            return None
            
    except Exception as e:
        print(f"加载TypeScript实例失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def analyze_instance(instance, language):
    """分析实例详情"""
    print(f"\n=== {language.upper()} 实例分析 ===")
    
    if not instance:
        print("实例为空")
        return
    
    print(f"实例ID: {instance.get('instance_id', 'N/A')}")
    print(f"仓库: {instance.get('repo', 'N/A')}")
    print(f"基础提交: {instance.get('base_commit', 'N/A')}")
    print(f"语言: {instance.get('language', 'N/A')}")
    
    # 问题描述
    problem = instance.get('problem_statement', '')
    print(f"问题描述长度: {len(problem)} 字符")
    if problem:
        print(f"问题描述预览: {problem[:200]}...")
    
    # 补丁
    patch = instance.get('patch', '')
    print(f"补丁长度: {len(patch)} 字符")
    if patch:
        print(f"补丁预览: {patch[:200]}...")
    
    # 测试用例
    test_cases = instance.get('test_cases', [])
    print(f"测试用例数量: {len(test_cases)}")
    if test_cases and len(test_cases) > 0:
        print(f"第一个测试用例预览: {test_cases[0][:200]}...")

def main():
    """主函数"""
    print("开始从Multi-SWE-bench数据集获取实例...")
    
    # 加载Java实例
    java_instance = load_java_instance()
    analyze_instance(java_instance, "java")
    
    # 加载TypeScript实例
    ts_instance = load_typescript_instance()
    analyze_instance(ts_instance, "typescript")
    
    print("\n=== 测试完成 ===")
    
    if java_instance and ts_instance:
        print("✓ 成功获取Java和TypeScript实例")
        return java_instance, ts_instance
    else:
        print("⚠️ 未能获取完整的实例集")
        return java_instance, ts_instance

if __name__ == "__main__":
    main()
```

#### 2.2 运行数据集测试
```bash
# 确保有网络连接
python test_dataset_real.py
```

### 步骤3: 测试Java评估环境

#### 3.1 创建Java测试脚本
创建文件 `test_java_evaluation.py`:
```python
#!/usr/bin/env python3
"""Java评估环境测试"""

import sys
import tempfile
import shutil
from pathlib import Path
import json

sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

def test_java_instance_evaluation(instance):
    """测试Java实例评估"""
    if not instance:
        print("实例为空，跳过测试")
        return False
    
    print(f"\n=== 测试Java实例评估: {instance.get('instance_id')} ===")
    
    test_dir = Path(tempfile.mkdtemp())
    try:
        # 1. 创建项目目录
        project_path = test_dir / "java-project"
        project_path.mkdir(parents=True, exist_ok=True)
        
        print(f"测试目录: {test_dir}")
        
        # 2. 初始化Java环境管理器
        from swe_bench_multilingual.environment.java_environment_manager import JavaEnvironmentManager
        
        manager = JavaEnvironmentManager(
            instance_id=instance.get('instance_id', 'test-instance'),
            repo_url=instance.get('repo', ''),
            base_commit=instance.get('base_commit', '')
        )
        
        print("✓ JavaEnvironmentManager 初始化成功")
        
        # 3. 测试方法
        methods_to_test = [
            ("clone_repository", "克隆仓库"),
            ("setup_environment", "设置环境"),
            ("apply_patch", "应用补丁"),
            ("run_evaluation", "运行评估"),
            ("cleanup", "清理")
        ]
        
        for method_name, description in methods_to_test:
            if hasattr(manager, method_name):
                print(f"  ✓ {description} 方法可用")
            else:
                print(f"  ✗ {description} 方法不可用")
        
        # 4. 测试Java构建系统
        from swe_bench_multilingual.environment.java_builder_system import JavaBuildSystem
        
        builder = JavaBuildSystem(project_path)
        print(f"✓ JavaBuildSystem 初始化成功")
        print(f"  构建类型: {builder.build_type}")
        
        # 5. 测试Java测试框架
        from swe_bench_multilingual.environment.java_test_framework import JavaTestFrameworkDetector
        
        detector = JavaTestFrameworkDetector(project_path)
        print(f"✓ JavaTestFrameworkDetector 初始化成功")
        print(f"  检测到的框架: {list(detector.frameworks.keys())}")
        
        print("✓ Java评估环境测试完成")
        return True
        
    except Exception as e:
        print(f"✗ Java评估环境测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 清理
        if test_dir.exists():
            shutil.rmtree(test_dir)

def create_mock_java_instance():
    """创建模拟Java实例（用于离线测试）"""
    return {
        "instance_id": "java-test-001",
        "repo": "https://github.com/example/java-project.git",
        "base_commit": "abc123def456",
        "language": "java",
        "problem_statement": "Fix null pointer exception in calculateTotal method",
        "patch": "diff --git a/src/main/java/com/example/Calculator.java b/src/main/java/com/example/Calculator.java\nindex 1234567..89abcdef 100644\n--- a/src/main/java/com/example/Calculator.java\n+++ b/src/main/java/com/example/Calculator.java\n@@ -10,7 +10,7 @@ public class Calculator {\n     public int calculateTotal(List<Integer> numbers) {\n         int total = 0;\n         for (Integer num : numbers) {\n-            total += num;\n+            total += num != null ? num : 0;\n         }\n         return total;\n     }",
        "test_cases": [
            "Test that calculateTotal handles null values correctly",
            "Test that calculateTotal returns correct sum for valid input"
        ]
    }

def main():
    """主函数"""
    print("开始Java评估环境测试...")
    
    # 如果有真实实例，使用真实实例
    # 否则使用模拟实例
    mock_instance = create_mock_java_instance()
    
    success = test_java_instance_evaluation(mock_instance)
    
    if success:
        print("\n🎉 Java评估环境测试通过！")
        return True
    else:
        print("\n⚠️ Java评估环境测试失败")
        return False

if __name__ == "__main__":
    main()
```

#### 3.2 运行Java测试
```bash
python test_java_evaluation.py
```

### 步骤4: 测试TypeScript评估环境

#### 4.1 创建TypeScript测试脚本
创建文件 `test_typescript_evaluation.py`:
```python
#!/usr/bin/env python3
"""TypeScript评估环境测试"""

import sys
import tempfile
import shutil
from pathlib import Path
import json

sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

def test_typescript_instance_evaluation(instance):
    """测试TypeScript实例评估"""
    if not instance:
        print("实例为空，跳过测试")
        return False
    
    print(f"\n=== 测试TypeScript实例评估: {instance.get('instance_id')} ===")
    
    test_dir = Path(tempfile.mkdtemp())
    try:
        # 1. 创建项目目录
        project_path = test_dir / "ts-project"
        project_path.mkdir(parents=True, exist_ok=True)
        
        print(f"测试目录: {test_dir}")
        
        # 2. 创建模拟TypeScript项目结构
        package_json = {
            "name": "test-ts-project",
            "version": "1.0.0",
            "scripts": {
                "build": "tsc",
                "test": "jest"
            },
            "devDependencies": {
                "typescript": "^5.0.0",
                "jest": "^29.0.0",
                "@types/jest": "^29.0.0"
            }
        }
        
        (project_path / "package.json").write_text(json.dumps(package_json, indent=2))
        
        # 3. 测试TypeScript包管理器
        from swe_bench_multilingual.environment.typescript_package_manager import TypeScriptPackageManagerDetector
        
        detector = TypeScriptPackageManagerDetector(project_path)
        print(f"✓ TypeScriptPackageManagerDetector 初始化成功")
        print(f"  检测到的包管理器: {list(detector.package_managers.keys())}")
        print(f"  推荐包管理器: {detector.recommended_manager}")
        
        # 4. 测试TypeScript构建系统
        from swe_bench_multilingual.environment.typescript_builder_system import TypeScriptBuilderSystem
        
        builder = TypeScriptBuilderSystem(project_path)
        print(f"✓ TypeScriptBuilderSystem 初始化成功")
        
        info = builder.get_project_info()
        print(f"  项目信息: TypeScript版本={info.get('typescript_version')}")
        
        # 5. 测试方法
        methods_to_test = [
            ("compile_project", "编译项目"),
            ("check_types", "类型检查"),
            ("run_linter", "运行linter"),
            ("build_project", "构建项目")
        ]
        
        for method_name, description in methods_to_test:
            if hasattr(builder, method_name):
                print(f"  ✓ {description} 方法可用")
            else:
                print(f"  ✗ {description} 方法不可用")
        
        print("✓ TypeScript评估环境测试完成")
        return True
        
    except Exception as e:
        print(f"✗ TypeScript评估环境测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 清理
        if test_dir.exists():
            shutil.rmtree(test_dir)

def create_mock_typescript_instance():
    """创建模拟TypeScript实例"""
    return {
        "instance_id": "ts-test-001",
        "repo": "https://github.com/example/ts-project.git",
        "base_commit": "def456ghi789",
        "language": "typescript",
        "problem_statement": "Fix type error in calculateTotal function",
        "patch": "diff --git a/src/calculator.ts b/src/calculator.ts\nindex 1234567..89abcdef 100644\n--- a/src/calculator.ts\n+++ b/src/calculator.ts\n@@ -5,7 +5,7 @@ export function calculateTotal(numbers: number[]): number {\n     let total = 0;\n     for (const num of numbers) {\n         if (num !== undefined && num !== null) {\n-            total += num;\n+            total += num as number;\n         }\n     }\n     return total;",
        "test_cases": [
            "Test that calculateTotal handles undefined values",
            "Test that calculateTotal returns correct sum"
        ]
    }

def main():
    """主函数"""
    print("开始TypeScript评估环境测试...")
    
    mock_instance = create_mock_typescript_instance()
    
    success = test_typescript_instance_evaluation(mock_instance)
    
    if success:
        print("\n🎉 TypeScript评估环境测试通过！")
        return True
    else:
        print("\n⚠️ TypeScript评估环境测试失败")
        return False

if __name__ == "__main__":
    main()
```

#### 4.2 运行TypeScript测试
```bash
python test_typescript_evaluation.py
```

### 步骤5: 运行完整测试套件

#### 5.1 创建完整测试脚本
创建文件 `run_full_test.py`:
```python
#!/usr/bin/env python3
"""运行完整测试套件"""

import subprocess
import sys
import os

def run_test(test_file, description):
    """运行单个测试"""
    print(f"\n{'='*60}")
    print(f"运行测试: {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, test_file],
            capture_output=True,
            text=True,
            timeout=300  # 5分钟超时
        )
        
        if result.returncode == 0:
            print("✓ 测试通过")
            print(f"输出:\n{result.stdout[-500:]}")  # 显示最后500字符
            return True
        else:
            print("✗ 测试失败")
            print(f"返回码: {result.returncode}")
            print(f"标准输出:\n{result.stdout[-500:]}")
            print(f"标准错误:\n{result.stderr[-500:]}")
            return False
            
    except subprocess.TimeoutExpired:
        print("✗ 测试超时（5分钟）")
        return False
    except Exception as e:
        print(f"✗ 测试执行异常: {e}")
        return False

def main():
    """主函数"""
    print("开始运行完整测试套件...")
    
    # 测试列表
    tests = [
        ("test_simple_imports.py", "模块导入测试"),
        ("test_e2e_simple.py", "端到端工作流测试"),
        ("test_java_evaluation.py", "Java评估环境测试"),
        ("test_typescript_evaluation.py", "TypeScript评估环境测试")
    ]
    
    # 检查文件是否存在
    existing_tests = []
    for test_file, description in tests:
        if os.path.exists(test_file):
            existing_tests.append((test_file, description))
        else:
            print(f"⚠️ 测试文件不存在: {test_file}")
    
    if not existing_tests:
        print("没有可运行的测试文件")
        return False
    
    # 运行所有测试
    results = []
    for test_file, description in existing_tests:
        success = run_test(test_file, description)
        results.append((description, success))
    
    # 汇总结果
    print(f"\n{'='*60}")
    print("测试结果汇总:")
    print(f"{'='*60}")
    
    passed = 0
    failed = 0
    
    for description, success in results:
        if success:
            print(f"✓ {description}: 通过")
            passed += 1
        else:
            print(f"✗ {description}: 失败")
            failed += 1
    
    print(f"\n总计: {len(results)} 个测试")
    print(f"通过: {passed}")
    print(f"失败: {failed}")
    print(f"{'='*60}")
    
    if failed == 0:
        print("\n🎉 所有测试通过！")
        return True
    else:
        print(f"\n⚠️  {failed} 个测试失败")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
```

#### 5.2 运行完整测试
```bash
python run_full_test.py
```

### 步骤6: 网络问题解决方案

如果遇到网络连接问题，可以尝试以下解决方案：

#### 6.1 使用代理
```python
# 在测试脚本开头添加
import os
os.environ['HTTP_PROXY'] = 'http://your-proxy:port'
os.environ['HTTPS_PROXY'] = 'http://your-proxy:port'
```

#### 6.2 使用离线模式
创建 `test_offline.py`:
```python
#!/usr/bin/env python3
"""离线测试模式"""

import sys
sys.path.insert(0, '/home/bbcyyb/workspace/00.source/local/swe-bench/multilingual/src')

def test_offline():
    """离线测试所有模块"""
    print("=== 离线测试模式 ===")
    
    # 测试所有核心模块导入
    modules = [
        ("core.config", "config"),
        ("core.logging", "logger"),
        ("core.exceptions", "SWEBenchError"),
        ("dataset.loader", "DatasetLoader"),
        ("environment.java_builder_system", "JavaBuildSystem"),
        ("environment.java_test_framework", "JavaTestFrameworkDetector"),
        ("environment.typescript_package_manager", "TypeScriptPackageManagerDetector"),
        ("environment.repository", "RepositoryManager"),
    ]
    
    for module_name, attr_name in modules:
        try:
            module = __import__(f"swe_bench_multilingual.{module_name}", fromlist=[attr_name])
            print(f"✓ {module_name}.{attr_name}")
        except Exception as e:
            print(f"✗ {module_name}: {e}")
    
    print("\n离线测试完成")
    return True

if __name__ == "__main__":
    test_offline()
```

#### 6.3 使用本地数据集文件
如果已有数据集文件，可以修改DatasetLoader使用本地文件：
```python
# 修改dataset/loader.py中的load_dataset方法
def load_dataset(self, split="test", language_filter=None):
    # 尝试从本地文件加载
    local_path = Path("./local_dataset.jsonl")
    if local_path.exists():
        import json
        examples = []
        with open(local_path, "r") as f:
            for line in f:
                examples.append(json.loads(line))
        # 过滤语言
        if language_filter:
            examples = [e for e in examples if e.get("language") in language_filter]
        return examples
    else:
        # 回退到原始实现
        ...
```

## 故障排除

### 常见问题

#### 1. 网络连接失败
```
错误: [Errno 101] Network is unreachable
```
**解决方案**:
- 检查网络连接
- 使用代理
- 使用离线测试模式

#### 2. 模块导入错误
```
ImportError: cannot import name 'X' from 'Y'
```
**解决方案**:
- 确保已安装所有依赖: `pip install -e .`
- 检查Python路径是否正确
- 运行 `test_simple_imports.py` 验证导入

#### 3. Docker相关问题
```
DockerError: Docker not available
```
**解决方案**:
- 确保Docker已安装并运行: `docker --version`
- 当前用户是否有Docker权限

#### 4. Git相关问题
```
GitError: Failed to clone repository
```
**解决方案**:
- 检查Git是否安装: `git --version`
- 检查网络连接
- 使用有效的仓库URL

### 调试技巧

1. **启用详细日志**:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

2. **检查配置**:
```python
from swe_bench_multilingual.core.config import config
print(config.dict())
```

3. **逐步测试**:
- 先测试模块导入
- 再测试单个功能
- 最后测试完整工作流

## 测试报告

完成测试后，创建测试报告：

```bash
# 运行测试并生成报告
python run_full_test.py 2>&1 | tee test_report.txt

# 查看关键信息
grep -E "(✓|✗|===|测试结果)" test_report.txt
```

## 下一步

完成基本测试后，可以进行:

1. **性能测试**: 测试大规模实例处理
2. **集成测试**: 测试完整评估流程
3. **Docker测试**: 测试Docker环境构建和运行
4. **基准测试**: 与其他系统对比性能

## 联系支持

如果遇到问题:
1. 检查项目README
2. 查看issues页面
3. 联系项目维护者

---

**注意**: 本指南假设项目已正确设置。如果遇到问题，请参考项目文档或联系支持。
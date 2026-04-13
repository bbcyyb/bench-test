"""TypeScript包管理器模块测试"""

import pytest
from pathlib import Path
import tempfile
import shutil
import json
from unittest.mock import Mock, patch

from src.swe_bench_multilingual.environment.typescript_package_manager import (
    TypeScriptPackageManagerDetector,
    PackageManagerConfigurator
)


class TestTypeScriptPackageManagerDetector:
    """TypeScriptPackageManagerDetector测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-typescript-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_detect_npm_project(self):
        """测试检测npm项目"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0",
            "scripts": {
                "build": "tsc",
                "test": "jest"
            }
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        # 创建package-lock.json
        lock_file = self.project_path / "package-lock.json"
        lock_file.write_text('{"lockfileVersion": 2}')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        info = detector.get_package_manager_info()
        
        assert "npm" in info["package_managers"]
        assert info["package_managers"]["npm"]["available"] is True
        assert info["package_managers"]["npm"]["lock_file"] == "package-lock.json"
        assert info["recommended_manager"] == "npm"
    
    def test_detect_yarn_project(self):
        """测试检测yarn项目"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        # 创建yarn.lock
        lock_file = self.project_path / "yarn.lock"
        lock_file.write_text('# yarn lockfile v1\n\npackage@^1.0.0:\n  version "1.0.0"')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        info = detector.get_package_manager_info()
        
        assert "yarn" in info["package_managers"]
        assert info["package_managers"]["yarn"]["available"] is True
        assert info["package_managers"]["yarn"]["lock_file"] == "yarn.lock"
        assert info["recommended_manager"] == "yarn"
    
    def test_detect_pnpm_project(self):
        """测试检测pnpm项目"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        # 创建pnpm-lock.yaml
        lock_file = self.project_path / "pnpm-lock.yaml"
        lock_file.write_text('lockfileVersion: 5.4\n\npackages:')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        info = detector.get_package_manager_info()
        
        assert "pnpm" in info["package_managers"]
        assert info["package_managers"]["pnpm"]["available"] is True
        assert info["package_managers"]["pnpm"]["lock_file"] == "pnpm-lock.yaml"
        assert info["recommended_manager"] == "pnpm"
    
    def test_detect_multiple_managers(self):
        """测试检测多个包管理器"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        # 创建多个锁文件（不应该出现，但测试检测逻辑）
        lock_files = [
            ("package-lock.json", '{"lockfileVersion": 2}'),
            ("yarn.lock", '# yarn lockfile v1'),
            ("pnpm-lock.yaml", 'lockfileVersion: 5.4')
        ]
        
        for filename, content in lock_files:
            lock_file = self.project_path / filename
            lock_file.write_text(content)
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        info = detector.get_package_manager_info()
        
        # 应该检测到所有三个
        assert "npm" in info["package_managers"]
        assert "yarn" in info["package_managers"]
        assert "pnpm" in info["package_managers"]
        
        # 推荐应该是pnpm（优先级最高）
        assert info["recommended_manager"] == "pnpm"
    
    def test_detect_no_package_json(self):
        """测试检测没有package.json的项目"""
        detector = TypeScriptPackageManagerDetector(self.project_path)
        info = detector.get_package_manager_info()
        
        assert info["has_package_json"] is False
        assert len(info["package_managers"]) == 0
        assert info["recommended_manager"] is None
    
    @patch('subprocess.run')
    def test_get_install_command_npm(self, mock_run):
        """测试获取npm安装命令"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 测试普通安装命令
        command = detector.get_install_command("npm")
        assert "npm install" in command
        assert "--no-audit" in command
        assert "--no-fund" in command
        
        # 测试生产模式安装命令
        prod_command = detector.get_install_command("npm", production=True)
        assert "npm install" in prod_command
        assert "--production" in prod_command
    
    @patch('subprocess.run')
    def test_get_install_command_yarn(self, mock_run):
        """测试获取yarn安装命令"""
        # 创建yarn.lock
        lock_file = self.project_path / "yarn.lock"
        lock_file.write_text('# yarn lockfile v1')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 测试普通安装命令
        command = detector.get_install_command("yarn")
        assert "yarn install" in command
        assert "--no-progress" in command
        assert "--non-interactive" in command
        
        # 测试生产模式安装命令
        prod_command = detector.get_install_command("yarn", production=True)
        assert "yarn install" in prod_command
        assert "--production" in prod_command
    
    @patch('subprocess.run')
    def test_get_install_command_pnpm(self, mock_run):
        """测试获取pnpm安装命令"""
        # 创建pnpm-lock.yaml
        lock_file = self.project_path / "pnpm-lock.yaml"
        lock_file.write_text('lockfileVersion: 5.4')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 测试普通安装命令
        command = detector.get_install_command("pnpm")
        assert "pnpm install" in command
        assert "--no-audit" in command
        assert "--no-fund" in command
        
        # 测试生产模式安装命令
        prod_command = detector.get_install_command("pnpm", production=True)
        assert "pnpm install" in prod_command
        assert "--prod" in prod_command
    
    def test_get_run_command(self):
        """测试获取运行脚本命令"""
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 测试npm运行命令
        npm_command = detector.get_run_command("build", "npm")
        assert npm_command == "npm run build"
        
        # 测试yarn运行命令
        yarn_command = detector.get_run_command("build", "yarn")
        assert yarn_command == "yarn build"
        
        # 测试pnpm运行命令
        pnpm_command = detector.get_run_command("build", "pnpm")
        assert pnpm_command == "pnpm run build"
    
    def test_get_test_command(self):
        """测试获取测试命令"""
        # 创建带测试脚本的package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0",
            "scripts": {
                "test": "jest",
                "test:ci": "jest --ci"
            }
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 应该返回package.json中的测试脚本
        command = detector.get_test_command("npm")
        assert command == "npm run test"
    
    def test_get_build_command(self):
        """测试获取构建命令"""
        # 创建带构建脚本的package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0",
            "scripts": {
                "build": "tsc",
                "build:prod": "tsc --project tsconfig.prod.json"
            }
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 应该返回package.json中的构建脚本
        command = detector.get_build_command("npm")
        assert command == "npm run build"
    
    def test_validate_package_manager(self):
        """测试验证包管理器"""
        # 创建package.json和npm锁文件
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        lock_file = self.project_path / "package-lock.json"
        lock_file.write_text('{"lockfileVersion": 2}')
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 验证npm
        validation = detector.validate_package_manager("npm")
        
        assert validation["manager"] == "npm"
        assert validation["available"] is True
        assert validation["lock_file"] == "package-lock.json"
        assert validation["valid"] is True
    
    @patch('subprocess.run')
    def test_install_dependencies(self, mock_run):
        """测试安装依赖"""
        # 模拟命令执行成功
        mock_result = Mock()
        mock_result.returncode = 0
        mock_result.stdout = "依赖安装成功"
        mock_result.stderr = ""
        mock_run.return_value = mock_result
        
        # 创建package.json
        package_json = {
            "name": "test-project",
            "version": "1.0.0"
        }
        
        package_file = self.project_path / "package.json"
        package_file.write_text(json.dumps(package_json))
        
        detector = TypeScriptPackageManagerDetector(self.project_path)
        
        # 安装依赖
        result = detector.install_dependencies("npm")
        
        assert result["success"] is True
        assert result["manager"] == "npm"
        assert "npm install" in result["command"]
        mock_run.assert_called()


class TestPackageManagerConfigurator:
    """PackageManagerConfigurator测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-typescript-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_configure_for_npm(self):
        """测试配置npm项目"""
        configurator = PackageManagerConfigurator(self.project_path)
        
        success = configurator.configure_for_npm()
        assert success is True
        
        # 检查创建的文件
        assert (self.project_path / "package.json").exists()
        assert (self.project_path / ".gitignore").exists()
        assert (self.project_path / "tsconfig.json").exists()
        
        # 检查package.json内容
        package_content = json.loads((self.project_path / "package.json").read_text())
        assert package_content["name"] == "typescript-project"
        assert "scripts" in package_content
        assert "devDependencies" in package_content
    
    def test_configure_for_yarn(self):
        """测试配置yarn项目"""
        configurator = PackageManagerConfigurator(self.project_path)
        
        success = configurator.configure_for_yarn()
        assert success is True
        
        # 检查创建的文件
        assert (self.project_path / "package.json").exists()
        assert (self.project_path / ".gitignore").exists()
        assert (self.project_path / "tsconfig.json").exists()
        assert (self.project_path / ".yarnrc.yml").exists()
    
    def test_configure_for_pnpm(self):
        """测试配置pnpm项目"""
        configurator = PackageManagerConfigurator(self.project_path)
        
        success = configurator.configure_for_pnpm()
        assert success is True
        
        # 检查创建的文件
        assert (self.project_path / "package.json").exists()
        assert (self.project_path / ".gitignore").exists()
        assert (self.project_path / "tsconfig.json").exists()
        assert (self.project_path / ".pnpmfile.cjs").exists()
    
    def test_get_configuration_report(self):
        """测试获取配置报告"""
        configurator = PackageManagerConfigurator(self.project_path)
        
        # 先配置项目
        configurator.configure_for_npm()
        
        report = configurator.get_configuration_report()
        
        assert "project_path" in report
        assert "detected_managers" in report
        assert "recommended_manager" in report
        assert "configuration_files" in report
        assert "recommendations" in report
        
        # 检查配置文件列表
        config_files = report["configuration_files"]
        assert len(config_files) >= 3  # package.json, .gitignore, tsconfig.json
        
        # 检查文件存在性
        file_names = [f["name"] for f in config_files]
        assert "package.json" in file_names
        assert ".gitignore" in file_names
        assert "tsconfig.json" in file_names


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
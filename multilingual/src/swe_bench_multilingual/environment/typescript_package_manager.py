"""TypeScript包管理器检测和自动选择模块

支持检测和选择npm、yarn、pnpm包管理器。
"""

import json
import re
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import subprocess

from ..core.logging import logger
from ..core.exceptions import PackageManagerError
from ..core.config import config


class TypeScriptPackageManagerDetector:
    """TypeScript包管理器检测器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.package_managers = self._detect_package_managers()
        self.recommended_manager = self._recommend_package_manager()
    
    def _detect_package_managers(self) -> Dict[str, Dict[str, Any]]:
        """检测项目中使用的包管理器"""
        managers = {}
        
        # 检测配置文件
        config_files = self._detect_config_files()
        
        # 检测npm
        npm_info = self._detect_npm(config_files)
        if npm_info["available"]:
            managers["npm"] = npm_info
        
        # 检测yarn
        yarn_info = self._detect_yarn(config_files)
        if yarn_info["available"]:
            managers["yarn"] = yarn_info
        
        # 检测pnpm
        pnpm_info = self._detect_pnpm(config_files)
        if pnpm_info["available"]:
            managers["pnpm"] = pnpm_info
        
        # 检测全局安装的包管理器
        self._detect_global_managers(managers)
        
        return managers
    
    def _detect_config_files(self) -> Dict[str, Path]:
        """检测配置文件"""
        config_files = {}
        
        # package.json - 必须的
        package_json = self.project_path / "package.json"
        if package_json.exists():
            config_files["package_json"] = package_json
        
        # 包管理器锁文件
        lock_files = {
            "package-lock.json": "npm",
            "yarn.lock": "yarn",
            "pnpm-lock.yaml": "pnpm",
            "shrinkwrap.json": "npm"
        }
        
        for lock_file, manager in lock_files.items():
            lock_path = self.project_path / lock_file
            if lock_path.exists():
                config_files[lock_file] = lock_path
        
        # 包管理器配置文件
        config_file_patterns = {
            ".npmrc": "npm",
            ".yarnrc": "yarn",
            ".yarnrc.yml": "yarn",
            ".pnpmfile.cjs": "pnpm"
        }
        
        for config_file, manager in config_file_patterns.items():
            config_path = self.project_path / config_file
            if config_path.exists():
                config_files[config_file] = config_path
        
        return config_files
    
    def _detect_npm(self, config_files: Dict[str, Path]) -> Dict[str, Any]:
        """检测npm"""
        npm_info = {
            "name": "npm",
            "available": False,
            "version": None,
            "config_files": [],
            "lock_file": None,
            "workspaces": False
        }
        
        # 检查package.json
        if "package_json" in config_files:
            npm_info["config_files"].append("package.json")
            
            # 检查package.json中的npm配置
            try:
                package_content = json.loads(config_files["package_json"].read_text())
                
                # 检查workspaces
                if "workspaces" in package_content:
                    npm_info["workspaces"] = True
                
                # 检查npm脚本
                if "scripts" in package_content:
                    npm_info["has_scripts"] = True
                    npm_info["script_count"] = len(package_content["scripts"])
                
            except Exception as e:
                logger.debug(f"解析package.json失败: {e}")
        
        # 检查npm锁文件
        if "package-lock.json" in config_files:
            npm_info["lock_file"] = "package-lock.json"
            npm_info["available"] = True
        
        if "shrinkwrap.json" in config_files:
            npm_info["lock_file"] = "shrinkwrap.json"
            npm_info["available"] = True
        
        # 检查npm配置文件
        if ".npmrc" in config_files:
            npm_info["config_files"].append(".npmrc")
            npm_info["available"] = True
        
        # 如果没有锁文件但有package.json，也认为npm可用
        if "package_json" in config_files and not npm_info["available"]:
            npm_info["available"] = True
        
        # 检查npm版本
        if npm_info["available"]:
            version = self._get_npm_version()
            if version:
                npm_info["version"] = version
        
        return npm_info
    
    def _detect_yarn(self, config_files: Dict[str, Path]) -> Dict[str, Any]:
        """检测yarn"""
        yarn_info = {
            "name": "yarn",
            "available": False,
            "version": None,
            "config_files": [],
            "lock_file": None,
            "workspaces": False,
            "berry": False  # Yarn 2+ (Berry)
        }
        
        # 检查yarn锁文件
        if "yarn.lock" in config_files:
            yarn_info["lock_file"] = "yarn.lock"
            yarn_info["available"] = True
            
            # 检查Yarn版本（通过锁文件格式）
            try:
                lock_content = config_files["yarn.lock"].read_text()
                if "# yarn lockfile v1" in lock_content:
                    yarn_info["berry"] = False
                else:
                    yarn_info["berry"] = True
            except Exception:
                pass
        
        # 检查yarn配置文件
        yarn_configs = [".yarnrc", ".yarnrc.yml"]
        for config_file in yarn_configs:
            if config_file in config_files:
                yarn_info["config_files"].append(config_file)
                yarn_info["available"] = True
                
                # 检查Yarn Berry配置
                try:
                    config_content = config_files[config_file].read_text()
                    if "nodeLinker:" in config_content or "yarnPath:" in config_content:
                        yarn_info["berry"] = True
                except Exception:
                    pass
        
        # 检查package.json中的workspaces
        if "package_json" in config_files:
            try:
                package_content = json.loads(config_files["package_json"].read_text())
                if "workspaces" in package_content:
                    yarn_info["workspaces"] = True
            except Exception:
                pass
        
        # 检查yarn版本
        if yarn_info["available"]:
            version = self._get_yarn_version()
            if version:
                yarn_info["version"] = version
                
                # 根据版本判断是否为Berry
                if version.startswith("2.") or version.startswith("3.") or version.startswith("4."):
                    yarn_info["berry"] = True
        
        return yarn_info
    
    def _detect_pnpm(self, config_files: Dict[str, Path]) -> Dict[str, Any]:
        """检测pnpm"""
        pnpm_info = {
            "name": "pnpm",
            "available": False,
            "version": None,
            "config_files": [],
            "lock_file": None,
            "workspaces": False
        }
        
        # 检查pnpm锁文件
        if "pnpm-lock.yaml" in config_files:
            pnpm_info["lock_file"] = "pnpm-lock.yaml"
            pnpm_info["available"] = True
        
        # 检查pnpm配置文件
        if ".pnpmfile.cjs" in config_files:
            pnpm_info["config_files"].append(".pnpmfile.cjs")
            pnpm_info["available"] = True
        
        # 检查package.json中的workspaces
        if "package_json" in config_files:
            try:
                package_content = json.loads(config_files["package_json"].read_text())
                if "workspaces" in package_content:
                    pnpm_info["workspaces"] = True
            except Exception:
                pass
        
        # 检查pnpm版本
        if pnpm_info["available"]:
            version = self._get_pnpm_version()
            if version:
                pnpm_info["version"] = version
        
        return pnpm_info
    
    def _detect_global_managers(self, managers: Dict[str, Dict[str, Any]]):
        """检测全局安装的包管理器"""
        # 检查全局npm
        if "npm" not in managers:
            npm_version = self._get_npm_version()
            if npm_version:
                managers["npm"] = {
                    "name": "npm",
                    "available": True,
                    "version": npm_version,
                    "config_files": [],
                    "lock_file": None,
                    "workspaces": False,
                    "global_only": True
                }
        
        # 检查全局yarn
        if "yarn" not in managers:
            yarn_version = self._get_yarn_version()
            if yarn_version:
                managers["yarn"] = {
                    "name": "yarn",
                    "available": True,
                    "version": yarn_version,
                    "config_files": [],
                    "lock_file": None,
                    "workspaces": False,
                    "global_only": True
                }
        
        # 检查全局pnpm
        if "pnpm" not in managers:
            pnpm_version = self._get_pnpm_version()
            if pnpm_version:
                managers["pnpm"] = {
                    "name": "pnpm",
                    "available": True,
                    "version": pnpm_version,
                    "config_files": [],
                    "lock_file": None,
                    "workspaces": False,
                    "global_only": True
                }
    
    def _get_npm_version(self) -> Optional[str]:
        """获取npm版本"""
        try:
            result = subprocess.run(
                ["npm", "--version"],
                capture_output=True,
                text=True,
                cwd=self.project_path,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, FileNotFoundError):
            pass
        return None
    
    def _get_yarn_version(self) -> Optional[str]:
        """获取yarn版本"""
        try:
            result = subprocess.run(
                ["yarn", "--version"],
                capture_output=True,
                text=True,
                cwd=self.project_path,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, FileNotFoundError):
            pass
        return None
    
    def _get_pnpm_version(self) -> Optional[str]:
        """获取pnpm版本"""
        try:
            result = subprocess.run(
                ["pnpm", "--version"],
                capture_output=True,
                text=True,
                cwd=self.project_path,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (subprocess.SubprocessError, FileNotFoundError):
            pass
        return None
    
    def _recommend_package_manager(self) -> Optional[str]:
        """推荐包管理器"""
        if not self.package_managers:
            return None
        
        # 优先级：锁文件 > 配置文件 > 全局安装
        lock_file_managers = []
        config_file_managers = []
        global_managers = []
        
        for name, info in self.package_managers.items():
            if info.get("lock_file"):
                lock_file_managers.append(name)
            elif info.get("config_files"):
                config_file_managers.append(name)
            elif info.get("global_only"):
                global_managers.append(name)
        
        # 如果有锁文件，使用对应的包管理器
        if lock_file_managers:
            # 优先级：pnpm > yarn > npm
            for preferred in ["pnpm", "yarn", "npm"]:
                if preferred in lock_file_managers:
                    return preferred
        
        # 如果有配置文件
        if config_file_managers:
            for preferred in ["pnpm", "yarn", "npm"]:
                if preferred in config_file_managers:
                    return preferred
        
        # 如果有全局安装
        if global_managers:
            # 优先级：pnpm > yarn > npm
            for preferred in ["pnpm", "yarn", "npm"]:
                if preferred in global_managers:
                    return preferred
        
        # 默认返回第一个可用的
        return list(self.package_managers.keys())[0]
    
    def get_package_manager_info(self) -> Dict[str, Any]:
        """获取包管理器信息"""
        return {
            "project_path": str(self.project_path),
            "package_managers": self.package_managers,
            "recommended_manager": self.recommended_manager,
            "has_package_json": (self.project_path / "package.json").exists(),
            "manager_count": len(self.package_managers)
        }
    
    def get_install_command(self, manager: str = None, production: bool = False) -> str:
        """获取安装命令"""
        if not manager:
            manager = self.recommended_manager
        
        if manager not in self.package_managers:
            raise PackageManagerError(f"包管理器不可用: {manager}")
        
        base_commands = {
            "npm": "npm install",
            "yarn": "yarn install",
            "pnpm": "pnpm install"
        }
        
        command = base_commands.get(manager)
        if not command:
            raise PackageManagerError(f"不支持的包管理器: {manager}")
        
        # 添加生产模式标志
        if production:
            if manager == "npm":
                command += " --production"
            elif manager == "yarn":
                command += " --production"
            elif manager == "pnpm":
                command += " --prod"
        
        # 添加其他常见选项
        if manager == "npm":
            command += " --no-audit --no-fund"
        elif manager == "yarn":
            command += " --no-progress --non-interactive"
        elif manager == "pnpm":
            command += " --no-audit --no-fund"
        
        return command
    
    def get_run_command(self, script: str, manager: str = None) -> str:
        """获取运行脚本命令"""
        if not manager:
            manager = self.recommended_manager
        
        if manager not in self.package_managers:
            raise PackageManagerError(f"包管理器不可用: {manager}")
        
        run_commands = {
            "npm": f"npm run {script}",
            "yarn": f"yarn {script}",
            "pnpm": f"pnpm run {script}"
        }
        
        command = run_commands.get(manager)
        if not command:
            raise PackageManagerError(f"不支持的包管理器: {manager}")
        
        return command
    
    def get_test_command(self, manager: str = None) -> str:
        """获取测试命令"""
        # 首先检查package.json中的测试脚本
        package_json = self.project_path / "package.json"
        if package_json.exists():
            try:
                package_content = json.loads(package_json.read_text())
                scripts = package_content.get("scripts", {})
                
                # 查找测试脚本
                test_scripts = ["test", "test:ci", "test:unit", "test:e2e"]
                for script in test_scripts:
                    if script in scripts:
                        return self.get_run_command(script, manager)
            except Exception:
                pass
        
        # 默认测试命令
        if not manager:
            manager = self.recommended_manager
        
        test_commands = {
            "npm": "npm test",
            "yarn": "yarn test",
            "pnpm": "pnpm test"
        }
        
        return test_commands.get(manager, "npm test")
    
    def get_build_command(self, manager: str = None) -> str:
        """获取构建命令"""
        # 首先检查package.json中的构建脚本
        package_json = self.project_path / "package.json"
        if package_json.exists():
            try:
                package_content = json.loads(package_json.read_text())
                scripts = package_content.get("scripts", {})
                
                # 查找构建脚本
                build_scripts = ["build", "build:prod", "build:dev", "compile"]
                for script in build_scripts:
                    if script in scripts:
                        return self.get_run_command(script, manager)
            except Exception:
                pass
        
        # 默认构建命令
        if not manager:
            manager = self.recommended_manager
        
        build_commands = {
            "npm": "npm run build",
            "yarn": "yarn build",
            "pnpm": "pnpm run build"
        }
        
        return build_commands.get(manager, "npm run build")
    
    def validate_package_manager(self, manager: str) -> Dict[str, Any]:
        """验证包管理器"""
        validation = {
            "valid": False,
            "manager": manager,
            "available": False,
            "version": None,
            "config_files": [],
            "lock_file": None,
            "errors": [],
            "warnings": []
        }
        
        if manager not in self.package_managers:
            validation["errors"].append(f"包管理器未检测到: {manager}")
            return validation
        
        info = self.package_managers[manager]
        validation["available"] = info["available"]
        validation["version"] = info.get("version")
        validation["config_files"] = info.get("config_files", [])
        validation["lock_file"] = info.get("lock_file")
        
        if info.get("global_only"):
            validation["warnings"].append("包管理器为全局安装，项目中没有配置文件")
        
        # 检查版本兼容性
        if validation["version"]:
            if manager == "npm":
                # npm 6+ 推荐
                try:
                    major_version = int(validation["version"].split(".")[0])
                    if major_version < 6:
                        validation["warnings"].append(f"npm版本较低: {validation['version']}，推荐使用6+")
                except (ValueError, IndexError):
                    pass
        
        # 如果没有错误，标记为有效
        if validation["available"] and not validation["errors"]:
            validation["valid"] = True
        
        return validation
    
    def install_dependencies(self, manager: str = None, production: bool = False) -> Dict[str, Any]:
        """安装依赖"""
        if not manager:
            manager = self.recommended_manager
        
        if manager not in self.package_managers:
            raise PackageManagerError(f"包管理器不可用: {manager}")
        
        command = self.get_install_command(manager, production)
        
        logger.info(f"使用 {manager} 安装依赖: {command}")
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                cwd=self.project_path,
                timeout=config.evaluation.timeout_seconds
            )
            
            install_result = {
                "success": result.returncode == 0,
                "manager": manager,
                "command": command,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "production": production
            }
            
            if install_result["success"]:
                logger.info(f"依赖安装成功: {manager}")
            else:
                logger.error(f"依赖安装失败: {manager}, 错误: {result.stderr}")
            
            return install_result
            
        except subprocess.TimeoutExpired:
            logger.error(f"依赖安装超时: {manager}")
            return {
                "success": False,
                "manager": manager,
                "command": command,
                "returncode": -1,
                "stdout": "",
                "stderr": "安装超时",
                "timeout": True
            }
        except Exception as e:
            logger.error(f"依赖安装异常: {manager}, 错误: {e}")
            return {
                "success": False,
                "manager": manager,
                "command": command,
                "returncode": -1,
                "stdout": "",
                "stderr": str(e)
            }


class PackageManagerConfigurator:
    """包管理器配置器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.detector = TypeScriptPackageManagerDetector(project_path)
    
    def configure_for_npm(self) -> bool:
        """配置npm项目"""
        try:
            package_json = self.project_path / "package.json"
            
            # 如果package.json不存在，创建基本配置
            if not package_json.exists():
                basic_config = {
                    "name": "typescript-project",
                    "version": "1.0.0",
                    "description": "TypeScript project for evaluation",
                    "main": "dist/index.js",
                    "scripts": {
                        "build": "tsc",
                        "test": "jest"
                    },
                    "devDependencies": {
                        "typescript": "^5.0.0",
                        "@types/node": "^20.0.0",
                        "jest": "^29.0.0",
                        "@types/jest": "^29.0.0",
                        "ts-jest": "^29.0.0"
                    }
                }
                
                package_json.write_text(json.dumps(basic_config, indent=2))
                logger.info(f"创建package.json: {package_json}")
            
            # 创建.gitignore如果不存在
            gitignore = self.project_path / ".gitignore"
            if not gitignore.exists():
                gitignore_content = """node_modules/
dist/
build/
coverage/
*.log
.DS_Store
.env
.env.local
.env.development.local
.env.test.local
.env.production.local
npm-debug.log*
yarn-debug.log*
yarn-error.log*
"""
                gitignore.write_text(gitignore_content)
                logger.info(f"创建.gitignore: {gitignore}")
            
            # 创建tsconfig.json如果不存在
            tsconfig = self.project_path / "tsconfig.json"
            if not tsconfig.exists():
                tsconfig_content = {
                    "compilerOptions": {
                        "target": "ES2022",
                        "module": "commonjs",
                        "lib": ["ES2022"],
                        "outDir": "./dist",
                        "rootDir": "./src",
                        "strict": True,
                        "esModuleInterop": True,
                        "skipLibCheck": True,
                        "forceConsistentCasingInFileNames": True,
                        "resolveJsonModule": True,
                        "declaration": True,
                        "declarationMap": True,
                        "sourceMap": True
                    },
                    "include": ["src/**/*"],
                    "exclude": ["node_modules", "dist", "**/*.test.ts", "**/*.spec.ts"]
                }
                
                tsconfig.write_text(json.dumps(tsconfig_content, indent=2))
                logger.info(f"创建tsconfig.json: {tsconfig}")
            
            return True
            
        except Exception as e:
            logger.error(f"配置npm项目失败: {e}")
            return False
    
    def configure_for_yarn(self) -> bool:
        """配置yarn项目"""
        try:
            # 首先配置npm基础
            if not self.configure_for_npm():
                return False
            
            # 创建yarn配置文件
            yarnrc = self.project_path / ".yarnrc.yml"
            if not yarnrc.exists():
                yarnrc_content = """nodeLinker: node-modules

yarnPath: .yarn/releases/yarn-berry.cjs
"""
                yarnrc.write_text(yarnrc_content)
                logger.info(f"创建.yarnrc.yml: {yarnrc}")
            
            return True
            
        except Exception as e:
            logger.error(f"配置yarn项目失败: {e}")
            return False
    
    def configure_for_pnpm(self) -> bool:
        """配置pnpm项目"""
        try:
            # 首先配置npm基础
            if not self.configure_for_npm():
                return False
            
            # 创建pnpm配置文件
            pnpmfile = self.project_path / ".pnpmfile.cjs"
            if not pnpmfile.exists():
                pnpmfile_content = """module.exports = {
  hooks: {
    readPackage(pkg) {
      return pkg;
    }
  }
};
"""
                pnpmfile.write_text(pnpmfile_content)
                logger.info(f"创建.pnpmfile.cjs: {pnpmfile}")
            
            return True
            
        except Exception as e:
            logger.error(f"配置pnpm项目失败: {e}")
            return False
    
    def get_configuration_report(self) -> Dict[str, Any]:
        """获取配置报告"""
        detector_info = self.detector.get_package_manager_info()
        
        report = {
            "project_path": str(self.project_path),
            "detected_managers": detector_info["package_managers"],
            "recommended_manager": detector_info["recommended_manager"],
            "configuration_files": self._list_configuration_files(),
            "recommendations": self._generate_recommendations(detector_info)
        }
        
        return report
    
    def _list_configuration_files(self) -> List[Dict[str, str]]:
        """列出配置文件"""
        config_files = []
        
        file_patterns = [
            "package.json",
            "package-lock.json",
            "yarn.lock",
            "pnpm-lock.yaml",
            "shrinkwrap.json",
            ".npmrc",
            ".yarnrc",
            ".yarnrc.yml",
            ".pnpmfile.cjs",
            "tsconfig.json",
            ".gitignore"
        ]
        
        for pattern in file_patterns:
            file_path = self.project_path / pattern
            if file_path.exists():
                config_files.append({
                    "name": pattern,
                    "path": str(file_path),
                    "exists": True
                })
        
        return config_files
    
    def _generate_recommendations(self, detector_info: Dict[str, Any]) -> List[str]:
        """生成建议"""
        recommendations = []
        
        # 检查package.json
        if not (self.project_path / "package.json").exists():
            recommendations.append("建议创建package.json文件")
        
        # 检查TypeScript配置
        if not (self.project_path / "tsconfig.json").exists():
            recommendations.append("建议创建tsconfig.json文件")
        
        # 检查锁文件
        has_lock_file = False
        for manager_info in detector_info["package_managers"].values():
            if manager_info.get("lock_file"):
                has_lock_file = True
                break
        
        if not has_lock_file:
            recommendations.append("建议添加包管理器锁文件以确保依赖一致性")
        
        return recommendations
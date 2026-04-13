"""TypeScript编译和构建系统

提供TypeScript项目的编译、构建和打包功能。
支持多种构建工具：TypeScript Compiler (tsc)、Webpack、Rollup、Vite等。
"""

import subprocess
import tempfile
import shutil
import json
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import time
import re

from ..core.logging import logger
from ..core.exceptions import BuildError
from ..core.config import config
from .typescript_package_manager import TypeScriptPackageManagerDetector


class TypeScriptBuilderSystem:
    """TypeScript编译和构建系统"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.package_manager_detector = TypeScriptPackageManagerDetector(project_path)
        self.build_tools = self._detect_build_tools()
        
        # 构建缓存目录
        self.cache_dir = Path(config.cache.repo_cache_path) / "typescript_build_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _detect_build_tools(self) -> Dict[str, Dict[str, Any]]:
        """检测项目中使用的构建工具"""
        tools = {}
        
        # 检查package.json
        package_json = self.project_path / "package.json"
        if not package_json.exists():
            return tools
        
        try:
            package_content = json.loads(package_json.read_text())
            dependencies = {**package_content.get("dependencies", {}), 
                          **package_content.get("devDependencies", {})}
            scripts = package_content.get("scripts", {})
            
            # 检测TypeScript Compiler
            if self._detect_typescript_compiler(dependencies, scripts):
                tools["tsc"] = {
                    "type": "typescript-compiler",
                    "available": True,
                    "version": dependencies.get("typescript"),
                    "config_file": self._find_tsconfig()
                }
            
            # 检测Webpack
            if self._detect_webpack(dependencies, scripts):
                tools["webpack"] = {
                    "type": "bundler",
                    "available": True,
                    "version": dependencies.get("webpack") or dependencies.get("webpack-cli"),
                    "config_files": self._find_webpack_configs()
                }
            
            # 检测Rollup
            if self._detect_rollup(dependencies, scripts):
                tools["rollup"] = {
                    "type": "bundler",
                    "available": True,
                    "version": dependencies.get("rollup"),
                    "config_files": self._find_rollup_configs()
                }
            
            # 检测Vite
            if self._detect_vite(dependencies, scripts):
                tools["vite"] = {
                    "type": "bundler-dev-server",
                    "available": True,
                    "version": dependencies.get("vite"),
                    "config_files": self._find_vite_configs()
                }
            
            # 检测ESBuild
            if self._detect_esbuild(dependencies, scripts):
                tools["esbuild"] = {
                    "type": "bundler",
                    "available": True,
                    "version": dependencies.get("esbuild"),
                    "config_files": self._find_esbuild_configs()
                }
            
            # 检测构建脚本
            build_scripts = self._detect_build_scripts(scripts)
            if build_scripts:
                tools["scripts"] = {
                    "type": "npm-scripts",
                    "available": True,
                    "scripts": build_scripts
                }
            
        except Exception as e:
            logger.warning(f"检测构建工具失败: {e}")
        
        return tools
    
    def _detect_typescript_compiler(self, dependencies: Dict[str, str], scripts: Dict[str, str]) -> bool:
        """检测TypeScript Compiler"""
        # 检查typescript依赖
        if "typescript" in dependencies:
            return True
        
        # 检查tsc脚本
        for script in scripts.values():
            if "tsc" in script:
                return True
        
        return False
    
    def _detect_webpack(self, dependencies: Dict[str, str], scripts: Dict[str, str]) -> bool:
        """检测Webpack"""
        # 检查webpack依赖
        webpack_deps = ["webpack", "webpack-cli", "@webpack/cli"]
        if any(dep in dependencies for dep in webpack_deps):
            return True
        
        # 检查webpack脚本
        for script in scripts.values():
            if "webpack" in script.lower():
                return True
        
        # 检查配置文件
        webpack_configs = ["webpack.config.js", "webpack.config.ts", "webpack.config.cjs"]
        for config_file in webpack_configs:
            if (self.project_path / config_file).exists():
                return True
        
        return False
    
    def _detect_rollup(self, dependencies: Dict[str, str], scripts: Dict[str, str]) -> bool:
        """检测Rollup"""
        # 检查rollup依赖
        if "rollup" in dependencies:
            return True
        
        # 检查rollup脚本
        for script in scripts.values():
            if "rollup" in script.lower():
                return True
        
        # 检查配置文件
        rollup_configs = ["rollup.config.js", "rollup.config.ts", "rollup.config.mjs"]
        for config_file in rollup_configs:
            if (self.project_path / config_file).exists():
                return True
        
        return False
    
    def _detect_vite(self, dependencies: Dict[str, str], scripts: Dict[str, str]) -> bool:
        """检测Vite"""
        # 检查vite依赖
        if "vite" in dependencies:
            return True
        
        # 检查vite脚本
        for script in scripts.values():
            if "vite" in script.lower():
                return True
        
        # 检查配置文件
        vite_configs = ["vite.config.js", "vite.config.ts", "vite.config.mjs"]
        for config_file in vite_configs:
            if (self.project_path / config_file).exists():
                return True
        
        return False
    
    def _detect_esbuild(self, dependencies: Dict[str, str], scripts: Dict[str, str]) -> bool:
        """检测ESBuild"""
        # 检查esbuild依赖
        if "esbuild" in dependencies:
            return True
        
        # 检查esbuild脚本
        for script in scripts.values():
            if "esbuild" in script.lower():
                return True
        
        return False
    
    def _detect_build_scripts(self, scripts: Dict[str, str]) -> Dict[str, str]:
        """检测构建脚本"""
        build_scripts = {}
        
        build_keywords = ["build", "compile", "bundle", "dist", "production"]
        
        for name, command in scripts.items():
            if any(keyword in name.lower() for keyword in build_keywords):
                build_scripts[name] = command
        
        return build_scripts
    
    def _find_tsconfig(self) -> Optional[str]:
        """查找TypeScript配置文件"""
        tsconfig_files = [
            "tsconfig.json",
            "tsconfig.build.json",
            "tsconfig.prod.json",
            "tsconfig.app.json",
            "tsconfig.lib.json"
        ]
        
        for tsconfig_file in tsconfig_files:
            tsconfig_path = self.project_path / tsconfig_file
            if tsconfig_path.exists():
                return tsconfig_file
        
        return None
    
    def _find_webpack_configs(self) -> List[str]:
        """查找Webpack配置文件"""
        webpack_configs = []
        config_files = [
            "webpack.config.js",
            "webpack.config.ts",
            "webpack.config.cjs",
            "webpack.config.mjs",
            "webpack.common.js",
            "webpack.dev.js",
            "webpack.prod.js"
        ]
        
        for config_file in config_files:
            config_path = self.project_path / config_file
            if config_path.exists():
                webpack_configs.append(config_file)
        
        return webpack_configs
    
    def _find_rollup_configs(self) -> List[str]:
        """查找Rollup配置文件"""
        rollup_configs = []
        config_files = [
            "rollup.config.js",
            "rollup.config.ts",
            "rollup.config.mjs",
            "rollup.config.cjs"
        ]
        
        for config_file in config_files:
            config_path = self.project_path / config_file
            if config_path.exists():
                rollup_configs.append(config_file)
        
        return rollup_configs
    
    def _find_vite_configs(self) -> List[str]:
        """查找Vite配置文件"""
        vite_configs = []
        config_files = [
            "vite.config.js",
            "vite.config.ts",
            "vite.config.mjs",
            "vite.config.cjs"
        ]
        
        for config_file in config_files:
            config_path = self.project_path / config_file
            if config_path.exists():
                vite_configs.append(config_file)
        
        return vite_configs
    
    def _find_esbuild_configs(self) -> List[str]:
        """查找ESBuild配置文件"""
        esbuild_configs = []
        config_files = [
            "esbuild.config.js",
            "esbuild.config.ts",
            "esbuild.config.mjs"
        ]
        
        for config_file in config_files:
            config_path = self.project_path / config_file
            if config_path.exists():
                esbuild_configs.append(config_file)
        
        return esbuild_configs
    
    def get_project_info(self) -> Dict[str, Any]:
        """获取项目信息"""
        pm_info = self.package_manager_detector.get_package_manager_info()
        
        info = {
            "project_path": str(self.project_path),
            "package_manager": pm_info["recommended_manager"],
            "build_tools": self.build_tools,
            "has_typescript": "tsc" in self.build_tools,
            "primary_build_tool": self._get_primary_build_tool(),
            "config_files": self._list_config_files()
        }
        
        # 添加TypeScript配置信息
        if "tsc" in self.build_tools:
            tsconfig = self._get_tsconfig_info()
            if tsconfig:
                info["tsconfig"] = tsconfig
        
        return info
    
    def _get_primary_build_tool(self) -> Optional[str]:
        """获取主要的构建工具"""
        if not self.build_tools:
            return None
        
        # 优先级：Vite > Webpack > Rollup > ESBuild > tsc > scripts
        tool_priority = ["vite", "webpack", "rollup", "esbuild", "tsc", "scripts"]
        
        for tool in tool_priority:
            if tool in self.build_tools:
                return tool
        
        # 返回第一个检测到的工具
        return list(self.build_tools.keys())[0]
    
    def _list_config_files(self) -> List[Dict[str, str]]:
        """列出配置文件"""
        config_files = []
        
        # TypeScript配置
        tsconfig = self._find_tsconfig()
        if tsconfig:
            config_files.append({
                "type": "typescript",
                "name": tsconfig,
                "path": str(self.project_path / tsconfig)
            })
        
        # 构建工具配置
        for tool_name, tool_info in self.build_tools.items():
            if tool_name == "webpack" and "config_files" in tool_info:
                for config_file in tool_info["config_files"]:
                    config_files.append({
                        "type": "webpack",
                        "name": config_file,
                        "path": str(self.project_path / config_file)
                    })
            elif tool_name == "rollup" and "config_files" in tool_info:
                for config_file in tool_info["config_files"]:
                    config_files.append({
                        "type": "rollup",
                        "name": config_file,
                        "path": str(self.project_path / config_file)
                    })
            elif tool_name == "vite" and "config_files" in tool_info:
                for config_file in tool_info["config_files"]:
                    config_files.append({
                        "type": "vite",
                        "name": config_file,
                        "path": str(self.project_path / config_file)
                    })
        
        return config_files
    
    def _get_tsconfig_info(self) -> Optional[Dict[str, Any]]:
        """获取TypeScript配置信息"""
        tsconfig_file = self._find_tsconfig()
        if not tsconfig_file:
            return None
        
        try:
            tsconfig_path = self.project_path / tsconfig_file
            tsconfig_content = json.loads(tsconfig_path.read_text())
            
            compiler_options = tsconfig_content.get("compilerOptions", {})
            
            info = {
                "config_file": tsconfig_file,
                "compiler_options": {
                    "target": compiler_options.get("target", "es5"),
                    "module": compiler_options.get("module", "commonjs"),
                    "outDir": compiler_options.get("outDir", "./dist"),
                    "rootDir": compiler_options.get("rootDir", "./src"),
                    "strict": compiler_options.get("strict", False)
                },
                "include": tsconfig_content.get("include", []),
                "exclude": tsconfig_content.get("exclude", [])
            }
            
            return info
            
        except Exception as e:
            logger.warning(f"解析tsconfig失败: {e}")
            return None
    
    def install_dependencies(self, production: bool = False) -> bool:
        """安装项目依赖"""
        logger.info(f"安装TypeScript项目依赖: {self.project_path}")
        
        try:
            result = self.package_manager_detector.install_dependencies(
                production=production
            )
            
            if result["success"]:
                logger.info("TypeScript依赖安装成功")
                return True
            else:
                logger.error(f"TypeScript依赖安装失败: {result.get('stderr', '未知错误')}")
                return False
                
        except Exception as e:
            logger.error(f"安装依赖过程中发生异常: {e}")
            return False
    
    def compile_typescript(self, clean: bool = True) -> Dict[str, Any]:
        """编译TypeScript代码"""
        logger.info(f"编译TypeScript项目: {self.project_path}")
        
        compile_info = {
            "success": False,
            "build_tool": "tsc",
            "clean_build": clean,
            "output": "",
            "errors": "",
            "duration": 0,
            "compiled_files": []
        }
        
        start_time = time.time()
        
        try:
            # 先安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续编译")
            
            # 清理输出目录
            if clean:
                self._clean_output_directories()
            
            # 执行编译
            command = self._get_compile_command()
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            compile_info.update(result)
            compile_info["duration"] = time.time() - start_time
            
            if compile_info["success"]:
                logger.info("TypeScript编译成功")
                
                # 收集编译产物
                compile_info["compiled_files"] = self._collect_compiled_files()
            else:
                logger.error(f"TypeScript编译失败: {compile_info.get('errors', '未知错误')}")
            
            return compile_info
            
        except Exception as e:
            compile_info["errors"] = str(e)
            compile_info["duration"] = time.time() - start_time
            logger.error(f"编译过程中发生异常: {e}")
            return compile_info
    
    def _get_compile_command(self) -> str:
        """获取编译命令"""
        # 首先检查package.json中的构建脚本
        package_json = self.project_path / "package.json"
        if package_json.exists():
            try:
                package_content = json.loads(package_json.read_text())
                scripts = package_content.get("scripts", {})
                
                # 查找编译脚本
                compile_scripts = ["build", "compile", "tsc", "build:tsc"]
                for script in compile_scripts:
                    if script in scripts:
                        return self.package_manager_detector.get_run_command(script)
            except Exception:
                pass
        
        # 默认使用tsc
        return "npx tsc"
    
    def _clean_output_directories(self):
        """清理输出目录"""
        # 获取可能的输出目录
        output_dirs = []
        
        # 从tsconfig获取输出目录
        tsconfig_info = self._get_tsconfig_info()
        if tsconfig_info and "outDir" in tsconfig_info["compiler_options"]:
            out_dir = tsconfig_info["compiler_options"]["outDir"]
            if out_dir:
                output_dirs.append(self.project_path / out_dir)
        
        # 常见的输出目录
        common_dirs = ["dist", "build", "out", "lib", "target"]
        for dir_name in common_dirs:
            dir_path = self.project_path / dir_name
            if dir_path.exists():
                output_dirs.append(dir_path)
        
        # 清理目录
        for output_dir in output_dirs:
            try:
                if output_dir.exists():
                    shutil.rmtree(output_dir)
                    logger.info(f"清理输出目录: {output_dir}")
            except Exception as e:
                logger.warning(f"清理输出目录失败 {output_dir}: {e}")
    
    def _collect_compiled_files(self) -> List[Dict[str, str]]:
        """收集编译产物"""
        compiled_files = []
        
        # 获取输出目录
        output_dirs = []
        tsconfig_info = self._get_tsconfig_info()
        if tsconfig_info and "outDir" in tsconfig_info["compiler_options"]:
            out_dir = tsconfig_info["compiler_options"]["outDir"]
            if out_dir:
                output_dirs.append(self.project_path / out_dir)
        
        # 添加常见输出目录
        common_dirs = ["dist", "build", "out"]
        for dir_name in common_dirs:
            dir_path = self.project_path / dir_name
            if dir_path.exists():
                output_dirs.append(dir_path)
        
        # 收集文件
        for output_dir in output_dirs:
            if output_dir.exists():
                # 查找JavaScript文件
                for js_file in output_dir.rglob("*.js"):
                    if not js_file.name.endswith(".test.js") and not js_file.name.endswith(".spec.js"):
                        compiled_files.append({
                            "type": "javascript",
                            "path": str(js_file),
                            "name": js_file.name,
                            "size": js_file.stat().st_size
                        })
                
                # 查找TypeScript声明文件
                for dts_file in output_dir.rglob("*.d.ts"):
                    compiled_files.append({
                        "type": "declaration",
                        "path": str(dts_file),
                        "name": dts_file.name,
                        "size": dts_file.stat().st_size
                    })
                
                # 查找source map文件
                for map_file in output_dir.rglob("*.map"):
                    compiled_files.append({
                        "type": "sourcemap",
                        "path": str(map_file),
                        "name": map_file.name,
                        "size": map_file.stat().st_size
                    })
        
        return compiled_files
    
    def build_project(self, mode: str = "production") -> Dict[str, Any]:
        """构建项目（使用检测到的主要构建工具）"""
        primary_tool = self._get_primary_build_tool()
        
        if not primary_tool:
            raise BuildError("未检测到可用的构建工具")
        
        logger.info(f"使用 {primary_tool} 构建TypeScript项目: {self.project_path}")
        
        if primary_tool == "tsc":
            return self.compile_typescript(clean=True)
        elif primary_tool == "webpack":
            return self._build_with_webpack(mode)
        elif primary_tool == "rollup":
            return self._build_with_rollup(mode)
        elif primary_tool == "vite":
            return self._build_with_vite(mode)
        elif primary_tool == "esbuild":
            return self._build_with_esbuild(mode)
        elif primary_tool == "scripts":
            return self._build_with_scripts()
        else:
            raise BuildError(f"不支持的构建工具: {primary_tool}")
    
    def _build_with_webpack(self, mode: str) -> Dict[str, Any]:
        """使用Webpack构建"""
        build_info = {
            "success": False,
            "build_tool": "webpack",
            "mode": mode,
            "output": "",
            "errors": "",
            "duration": 0,
            "bundles": []
        }
        
        start_time = time.time()
        
        try:
            # 安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 构建命令
            if mode == "production":
                command = "npx webpack --mode=production"
            else:
                command = "npx webpack --mode=development"
            
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                logger.info("Webpack构建成功")
                
                # 收集打包文件
                build_info["bundles"] = self._collect_bundle_files(["dist", "build"])
            else:
                logger.error(f"Webpack构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"Webpack构建过程中发生异常: {e}")
            return build_info
    
    def _build_with_rollup(self, mode: str) -> Dict[str, Any]:
        """使用Rollup构建"""
        build_info = {
            "success": False,
            "build_tool": "rollup",
            "mode": mode,
            "output": "",
            "errors": "",
            "duration": 0,
            "bundles": []
        }
        
        start_time = time.time()
        
        try:
            # 安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 构建命令
            command = "npx rollup -c"
            if mode == "production":
                command += " --environment NODE_ENV:production"
            
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                logger.info("Rollup构建成功")
                
                # 收集打包文件
                build_info["bundles"] = self._collect_bundle_files(["dist", "build"])
            else:
                logger.error(f"Rollup构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"Rollup构建过程中发生异常: {e}")
            return build_info
    
    def _build_with_vite(self, mode: str) -> Dict[str, Any]:
        """使用Vite构建"""
        build_info = {
            "success": False,
            "build_tool": "vite",
            "mode": mode,
            "output": "",
            "errors": "",
            "duration": 0,
            "bundles": []
        }
        
        start_time = time.time()
        
        try:
            # 安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 构建命令
            command = "npx vite build"
            if mode == "production":
                command += " --mode production"
            
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                logger.info("Vite构建成功")
                
                # 收集打包文件
                build_info["bundles"] = self._collect_bundle_files(["dist", "build"])
            else:
                logger.error(f"Vite构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"Vite构建过程中发生异常: {e}")
            return build_info
    
    def _build_with_esbuild(self, mode: str) -> Dict[str, Any]:
        """使用ESBuild构建"""
        build_info = {
            "success": False,
            "build_tool": "esbuild",
            "mode": mode,
            "output": "",
            "errors": "",
            "duration": 0,
            "bundles": []
        }
        
        start_time = time.time()
        
        try:
            # 安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 构建命令（简单示例，实际需要根据配置调整）
            command = "npx esbuild src/index.ts --bundle --outfile=dist/bundle.js"
            if mode == "production":
                command += " --minify"
            
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                logger.info("ESBuild构建成功")
                
                # 收集打包文件
                build_info["bundles"] = self._collect_bundle_files(["dist", "build"])
            else:
                logger.error(f"ESBuild构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"ESBuild构建过程中发生异常: {e}")
            return build_info
    
    def _build_with_scripts(self) -> Dict[str, Any]:
        """使用npm脚本构建"""
        build_info = {
            "success": False,
            "build_tool": "npm-scripts",
            "output": "",
            "errors": "",
            "duration": 0,
            "artifacts": []
        }
        
        start_time = time.time()
        
        try:
            # 安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 使用包管理器的构建命令
            command = self.package_manager_detector.get_build_command()
            
            result = self._execute_command(command, timeout=config.evaluation.timeout_seconds)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                logger.info("npm脚本构建成功")
                
                # 收集构建产物
                build_info["artifacts"] = self._collect_build_artifacts()
            else:
                logger.error(f"npm脚本构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"npm脚本构建过程中发生异常: {e}")
            return build_info
    
    def _collect_bundle_files(self, dir_names: List[str]) -> List[Dict[str, str]]:
        """收集打包文件"""
        bundles = []
        
        for dir_name in dir_names:
            bundle_dir = self.project_path / dir_name
            if bundle_dir.exists():
                # 查找常见的打包文件
                bundle_patterns = ["*.js", "*.css", "*.html", "*.json", "*.map"]
                
                for pattern in bundle_patterns:
                    for bundle_file in bundle_dir.rglob(pattern):
                        # 排除测试文件
                        if not any(exclude in bundle_file.name for exclude in [".test.", ".spec."]):
                            file_type = bundle_file.suffix[1:]  # 去掉点号
                            bundles.append({
                                "type": file_type,
                                "path": str(bundle_file),
                                "name": bundle_file.name,
                                "size": bundle_file.stat().st_size
                            })
        
        return bundles
    
    def _collect_build_artifacts(self) -> List[Dict[str, str]]:
        """收集构建产物"""
        artifacts = []
        
        # 检查常见的构建输出目录
        output_dirs = ["dist", "build", "out", "lib", "target"]
        
        for dir_name in output_dirs:
            output_dir = self.project_path / dir_name
            if output_dir.exists():
                for artifact_file in output_dir.rglob("*"):
                    if artifact_file.is_file():
                        file_type = artifact_file.suffix[1:] if artifact_file.suffix else "unknown"
                        artifacts.append({
                            "type": file_type,
                            "path": str(artifact_file),
                            "name": artifact_file.name,
                            "size": artifact_file.stat().st_size
                        })
        
        return artifacts
    
    def _execute_command(self, command: str, timeout: int = None) -> Dict[str, Any]:
        """执行命令并返回结果"""
        logger.debug(f"执行命令: {command}")
        logger.debug(f"工作目录: {self.project_path}")
        
        if timeout is None:
            timeout = config.evaluation.timeout_seconds
        
        try:
            # 创建临时文件用于捕获输出
            with tempfile.NamedTemporaryFile(mode='w+', suffix='.log', delete=False) as stdout_file, \
                 tempfile.NamedTemporaryFile(mode='w+', suffix='.log', delete=False) as stderr_file:
                
                stdout_path = stdout_file.name
                stderr_path = stderr_file.name
            
            # 执行命令
            start_time = time.time()
            process = subprocess.Popen(
                command,
                shell=True,
                cwd=self.project_path,
                stdout=open(stdout_path, 'w'),
                stderr=open(stderr_path, 'w'),
                text=True
            )
            
            try:
                returncode = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                returncode = -1
                logger.warning(f"命令执行超时: {command}")
            
            duration = time.time() - start_time
            
            # 读取输出
            with open(stdout_path, 'r') as f:
                stdout = f.read()
            with open(stderr_path, 'r') as f:
                stderr = f.read()
            
            # 清理临时文件
            Path(stdout_path).unlink(missing_ok=True)
            Path(stderr_path).unlink(missing_ok=True)
            
            result = {
                "success": returncode == 0,
                "returncode": returncode,
                "output": stdout,
                "errors": stderr,
                "duration": duration,
                "timeout": timeout,
                "timed_out": duration > timeout
            }
            
            logger.debug(f"命令执行完成，返回码: {returncode}, 耗时: {duration:.2f}s")
            
            if returncode != 0:
                logger.debug(f"命令错误输出: {stderr[:500]}")  # 只记录前500字符
            
            return result
            
        except Exception as e:
            logger.error(f"执行命令失败: {e}")
            return {
                "success": False,
                "returncode": -1,
                "output": "",
                "errors": str(e),
                "duration": 0,
                "timeout": timeout,
                "timed_out": False
            }
    
    def validate_build_environment(self) -> Dict[str, Any]:
        """验证构建环境"""
        validation = {
            "valid": False,
            "has_typescript": False,
            "build_tools": [],
            "package_manager_available": False,
            "config_files": [],
            "errors": [],
            "warnings": []
        }
        
        # 检查TypeScript
        if "tsc" in self.build_tools:
            validation["has_typescript"] = True
            validation["build_tools"].append("typescript")
        else:
            validation["errors"].append("未检测到TypeScript")
        
        # 检查构建工具
        if self.build_tools:
            validation["build_tools"].extend(list(self.build_tools.keys()))
        else:
            validation["warnings"].append("未检测到构建工具")
        
        # 检查包管理器
        pm_info = self.package_manager_detector.get_package_manager_info()
        if pm_info["recommended_manager"]:
            validation["package_manager_available"] = True
        else:
            validation["errors"].append("未检测到可用的包管理器")
        
        # 检查配置文件
        config_files = self._list_config_files()
        validation["config_files"] = [f["name"] for f in config_files]
        
        # 检查tsconfig
        if validation["has_typescript"]:
            tsconfig = self._find_tsconfig()
            if not tsconfig:
                validation["warnings"].append("未找到tsconfig.json文件")
        
        # 如果没有错误，标记为有效
        if not validation["errors"]:
            validation["valid"] = True
        
        return validation
    
    def cleanup(self):
        """清理构建缓存和临时文件"""
        logger.info(f"清理TypeScript构建系统: {self.project_path}")
        
        try:
            # 清理构建缓存
            if self.cache_dir.exists():
                # 只删除当前项目的缓存
                for cache_file in self.cache_dir.glob("*.done"):
                    if self.project_path.name in cache_file.name:
                        cache_file.unlink()
                
                logger.info(f"清理构建缓存: {self.cache_dir}")
            
            # 清理项目构建输出
            build_dirs = [
                self.project_path / "dist",
                self.project_path / "build",
                self.project_path / "out",
                self.project_path / "node_modules",
                self.project_path / ".cache"
            ]
            
            for build_dir in build_dirs:
                if build_dir.exists():
                    try:
                        shutil.rmtree(build_dir)
                        logger.info(f"清理构建目录: {build_dir}")
                    except Exception as e:
                        logger.warning(f"清理构建目录失败 {build_dir}: {e}")
            
        except Exception as e:
            logger.warning(f"清理构建系统失败: {e}")
import re
import json
from typing import Dict, Any, Optional, List, Union
from pathlib import Path

from ..core.logging import logger
from ..core.exceptions import BuildError


class GradleProjectDetector:
    """Gradle项目检测和配置器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.build_gradle_path = self.project_path / "build.gradle"
        self.build_gradle_kts_path = self.project_path / "build.gradle.kts"
        self.settings_gradle_path = self.project_path / "settings.gradle"
        self.settings_gradle_kts_path = self.project_path / "settings.gradle.kts"
        self.gradle_properties_path = self.project_path / "gradle.properties"
        
        self._build_script_content = None
        self._settings_script_content = None
        self._properties_content = None
    
    def detect(self) -> bool:
        """检测是否为Gradle项目"""
        # 检查是否存在Gradle构建文件
        has_build_file = (
            self.build_gradle_path.exists() or 
            self.build_gradle_kts_path.exists()
        )
        
        if not has_build_file:
            logger.debug(f"Gradle构建文件不存在: {self.project_path}")
            return False
        
        # 尝试读取构建文件以验证有效性
        try:
            self._load_build_script()
            logger.info(f"检测到Gradle项目: {self.project_path}")
            return True
        except Exception as e:
            logger.warning(f"Gradle构建文件读取失败，不是有效的Gradle项目: {e}")
            return False
    
    def _load_build_script(self):
        """加载Gradle构建脚本"""
        if self._build_script_content is None:
            if self.build_gradle_path.exists():
                self._build_script_content = self.build_gradle_path.read_text(encoding='utf-8', errors='ignore')
            elif self.build_gradle_kts_path.exists():
                self._build_script_content = self.build_gradle_kts_path.read_text(encoding='utf-8', errors='ignore')
            else:
                raise BuildError("未找到Gradle构建文件")
    
    def _load_settings_script(self):
        """加载Gradle设置脚本"""
        if self._settings_script_content is None:
            if self.settings_gradle_path.exists():
                self._settings_script_content = self.settings_gradle_path.read_text(encoding='utf-8', errors='ignore')
            elif self.settings_gradle_kts_path.exists():
                self._settings_script_content = self.settings_gradle_kts_path.read_text(encoding='utf-8', errors='ignore')
    
    def _load_properties(self):
        """加载Gradle属性文件"""
        if self._properties_content is None and self.gradle_properties_path.exists():
            self._properties_content = self.gradle_properties_path.read_text(encoding='utf-8', errors='ignore')
    
    def get_project_info(self) -> Dict[str, Any]:
        """获取Gradle项目信息"""
        if not self.detect():
            return {"is_gradle": False}
        
        try:
            self._load_build_script()
            self._load_settings_script()
            self._load_properties()
            
            info = {
                "is_gradle": True,
                "project_dir": str(self.project_path),
                "build_file": str(self.build_gradle_path if self.build_gradle_path.exists() else self.build_gradle_kts_path),
                "is_kotlin_dsl": self.build_gradle_kts_path.exists(),
                "has_settings_file": self.settings_gradle_path.exists() or self.settings_gradle_kts_path.exists(),
                "has_gradle_properties": self.gradle_properties_path.exists(),
                "plugins": self._extract_plugins(),
                "dependencies": self._extract_dependencies(),
                "repositories": self._extract_repositories(),
                "java_config": self._extract_java_config(),
                "android_config": self._extract_android_config(),
                "subprojects": self._extract_subprojects(),
                "properties": self._extract_properties(),
                "tasks": self._extract_tasks()
            }
            
            # 清理空值
            info = {k: v for k, v in info.items() if v is not None and v != "" and v != {} and v != []}
            
            return info
            
        except Exception as e:
            logger.error(f"获取Gradle项目信息失败: {e}")
            return {"is_gradle": True, "error": str(e)}
    
    def _extract_plugins(self) -> List[Dict[str, str]]:
        """提取Gradle插件"""
        plugins = []
        
        if not self._build_script_content:
            return plugins
        
        # 查找插件声明
        # 格式: plugins { id 'plugin-id' version 'version' }
        plugin_patterns = [
            r"plugins\s*\{([^}]+)\}",  # Groovy DSL
            r"plugins\s*\{([^}]+)\}",  # Kotlin DSL (相同模式)
        ]
        
        for pattern in plugin_patterns:
            matches = re.finditer(pattern, self._build_script_content, re.DOTALL)
            for match in matches:
                plugin_block = match.group(1)
                
                # 提取单个插件
                plugin_matches = re.finditer(r"id\s+['\"]([^'\"]+)['\"](\s+version\s+['\"]([^'\"]+)['\"])?", plugin_block)
                for plugin_match in plugin_matches:
                    plugin_id = plugin_match.group(1)
                    plugin_version = plugin_match.group(3) if plugin_match.group(3) else None
                    
                    plugins.append({
                        "id": plugin_id,
                        "version": plugin_version
                    })
        
        # 查找apply plugin声明 (旧格式)
        apply_pattern = r"apply\s+plugin:\s*['\"]([^'\"]+)['\"]"
        apply_matches = re.finditer(apply_pattern, self._build_script_content)
        for match in apply_matches:
            plugin_id = match.group(1)
            plugins.append({
                "id": plugin_id,
                "version": None,
                "legacy_format": True
            })
        
        return plugins
    
    def _extract_dependencies(self) -> Dict[str, List[Dict[str, str]]]:
        """提取项目依赖"""
        dependencies = {
            "implementation": [],
            "compileOnly": [],
            "runtimeOnly": [],
            "testImplementation": [],
            "testCompileOnly": [],
            "testRuntimeOnly": [],
            "annotationProcessor": [],
            "api": []
        }
        
        if not self._build_script_content:
            return dependencies
        
        # 依赖配置模式
        config_patterns = [
            r"(implementation|compileOnly|runtimeOnly|testImplementation|testCompileOnly|testRuntimeOnly|annotationProcessor|api)\s+['\"]([^'\"]+)['\"]",
            r"(implementation|compileOnly|runtimeOnly|testImplementation|testCompileOnly|testRuntimeOnly|annotationProcessor|api)\s*\(\s*['\"]([^'\"]+)['\"]\s*\)"
        ]
        
        for config_pattern in config_patterns:
            matches = re.finditer(config_pattern, self._build_script_content)
            for match in matches:
                config = match.group(1)
                dependency = match.group(2)
                
                # 解析依赖坐标
                dep_info = self._parse_dependency_coordinate(dependency)
                if dep_info:
                    dependencies[config].append(dep_info)
        
        # 清理空配置
        dependencies = {k: v for k, v in dependencies.items() if v}
        
        return dependencies
    
    def _parse_dependency_coordinate(self, coordinate: str) -> Optional[Dict[str, str]]:
        """解析依赖坐标"""
        # 格式: group:artifact:version 或 group:artifact:version:classifier@extension
        parts = coordinate.split(':')
        
        if len(parts) < 3:
            return None
        
        dep_info = {
            "group": parts[0],
            "artifact": parts[1],
            "version": parts[2] if len(parts) > 2 else None,
            "classifier": parts[3] if len(parts) > 3 else None,
            "extension": None
        }
        
        # 处理扩展名 (@jar, @aar等)
        if dep_info["version"] and '@' in dep_info["version"]:
            version_parts = dep_info["version"].split('@')
            dep_info["version"] = version_parts[0]
            dep_info["extension"] = version_parts[1]
        
        return dep_info
    
    def _extract_repositories(self) -> List[Dict[str, str]]:
        """提取仓库配置"""
        repositories = []
        
        if not self._build_script_content:
            return repositories
        
        # 查找仓库声明
        repo_pattern = r"repositories\s*\{([^}]+)\}"
        matches = re.finditer(repo_pattern, self._build_script_content, re.DOTALL)
        
        for match in matches:
            repo_block = match.group(1)
            
            # Maven Central
            if "mavenCentral()" in repo_block:
                repositories.append({"type": "maven", "name": "Maven Central", "url": "https://repo.maven.apache.org/maven2"})
            
            # JCenter (已废弃)
            if "jcenter()" in repo_block:
                repositories.append({"type": "maven", "name": "JCenter", "url": "https://jcenter.bintray.com", "deprecated": True})
            
            # Google Maven
            if "google()" in repo_block:
                repositories.append({"type": "maven", "name": "Google", "url": "https://dl.google.com/dl/android/maven2"})
            
            # 自定义Maven仓库
            maven_repo_pattern = r"maven\s*\{[^}]*url\s+['\"]([^'\"]+)['\"][^}]*\}"
            maven_matches = re.finditer(maven_repo_pattern, repo_block)
            for maven_match in maven_matches:
                url = maven_match.group(1)
                repositories.append({"type": "maven", "name": "Custom", "url": url})
        
        return repositories
    
    def _extract_java_config(self) -> Optional[Dict[str, Any]]:
        """提取Java配置"""
        java_config = {}
        
        if not self._build_script_content:
            return None
        
        # 查找Java插件配置
        java_patterns = [
            r"java\s*\{([^}]+(?:\{[^}]*\}[^}]*)*)\}",  # Java配置块
            r"sourceCompatibility\s*=\s*([^;\n]+)",    # sourceCompatibility
            r"targetCompatibility\s*=\s*([^;\n]+)"     # targetCompatibility
        ]
        
        for pattern in java_patterns:
            matches = re.finditer(pattern, self._build_script_content, re.DOTALL)
            for match in matches:
                if "sourceCompatibility" in pattern:
                    compatibility = match.group(1).strip()
                    java_config["source_compatibility"] = compatibility
                elif "targetCompatibility" in pattern:
                    compatibility = match.group(1).strip()
                    java_config["target_compatibility"] = compatibility
                else:
                    # Java配置块
                    java_block = match.group(1)
                    
                    # 在Java块中查找sourceCompatibility
                    source_patterns = [
                        r"sourceCompatibility\s*=\s*([^;\n]+)",
                        r"sourceCompatibility\s*=\s*JavaVersion\.VERSION_(\d+)",
                        r"sourceCompatibility\s*=\s*JavaVersion\.VERSION_(\d+_\d+)"
                    ]
                    
                    for source_pattern in source_patterns:
                        source_match = re.search(source_pattern, java_block, re.DOTALL)
                        if source_match:
                            source_value = source_match.group(1)
                            # 处理JavaVersion.VERSION_XX格式
                            if "JavaVersion.VERSION_" in java_block:
                                java_config["source_compatibility"] = f"JavaVersion.VERSION_{source_value}"
                            else:
                                java_config["source_compatibility"] = source_value.strip()
                            break
                    
                    # 在Java块中查找targetCompatibility
                    target_patterns = [
                        r"targetCompatibility\s*=\s*([^;\n]+)",
                        r"targetCompatibility\s*=\s*JavaVersion\.VERSION_(\d+)",
                        r"targetCompatibility\s*=\s*JavaVersion\.VERSION_(\d+_\d+)"
                    ]
                    
                    for target_pattern in target_patterns:
                        target_match = re.search(target_pattern, java_block, re.DOTALL)
                        if target_match:
                            target_value = target_match.group(1)
                            # 处理JavaVersion.VERSION_XX格式
                            if "JavaVersion.VERSION_" in java_block:
                                java_config["target_compatibility"] = f"JavaVersion.VERSION_{target_value}"
                            else:
                                java_config["target_compatibility"] = target_value.strip()
                            break
        
        return java_config if java_config else None
    
    def _extract_android_config(self) -> Optional[Dict[str, Any]]:
        """提取Android配置"""
        android_config = {}
        
        if not self._build_script_content:
            return None
        
        # 检查是否有Android插件
        has_android = any(
            plugin["id"] in ["com.android.application", "com.android.library", "com.android.feature", "com.android.instantapp"]
            for plugin in self._extract_plugins()
        )
        
        if not has_android:
            return None
        
        # 查找Android配置
        android_pattern = r"android\s*\{([^}]+(?:\{[^}]*\}[^}]*)*)\}"
        matches = re.finditer(android_pattern, self._build_script_content, re.DOTALL)
        
        for match in matches:
            android_block = match.group(1)
            
            # 编译SDK版本
            compile_sdk_match = re.search(r"compileSdk\s+(\d+)", android_block)
            if compile_sdk_match:
                android_config["compile_sdk"] = int(compile_sdk_match.group(1))
            
            # 构建工具版本
            build_tools_match = re.search(r"buildToolsVersion\s+['\"]([^'\"]+)['\"]", android_block)
            if build_tools_match:
                android_config["build_tools_version"] = build_tools_match.group(1)
            
            # 默认配置
            default_config_pattern = r"defaultConfig\s*\{([^}]+(?:\{[^}]*\}[^}]*)*)\}"
            default_matches = re.finditer(default_config_pattern, android_block, re.DOTALL)
            for default_match in default_matches:
                default_block = default_match.group(1)
                
                # 应用ID
                application_id_match = re.search(r"applicationId\s+['\"]([^'\"]+)['\"]", default_block)
                if application_id_match:
                    android_config["application_id"] = application_id_match.group(1)
                
                # 最小SDK版本
                min_sdk_match = re.search(r"minSdk\s+(\d+)", default_block)
                if min_sdk_match:
                    android_config["min_sdk"] = int(min_sdk_match.group(1))
                
                # 目标SDK版本
                target_sdk_match = re.search(r"targetSdk\s+(\d+)", default_block)
                if target_sdk_match:
                    android_config["target_sdk"] = int(target_sdk_match.group(1))
                
                # 版本代码
                version_code_match = re.search(r"versionCode\s+(\d+)", default_block)
                if version_code_match:
                    android_config["version_code"] = int(version_code_match.group(1))
                
                # 版本名称
                version_name_match = re.search(r"versionName\s+['\"]([^'\"]+)['\"]", default_block)
                if version_name_match:
                    android_config["version_name"] = version_name_match.group(1)
        
        return android_config if android_config else None
    
    def _extract_subprojects(self) -> List[str]:
        """提取子项目"""
        subprojects = []
        
        self._load_settings_script()
        
        if not self._settings_script_content:
            return subprojects
        
        # 查找include语句
        include_pattern = r"include\s*\(?\s*['\"]([^'\"]+)['\"]\s*\)?"
        matches = re.finditer(include_pattern, self._settings_script_content)
        
        for match in matches:
            project = match.group(1)
            subprojects.append(project)
        
        return subprojects
    
    def _extract_properties(self) -> Dict[str, str]:
        """提取Gradle属性"""
        properties = {}
        
        self._load_properties()
        
        if not self._properties_content:
            return properties
        
        # 解析属性文件
        lines = self._properties_content.split('\n')
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    properties[key.strip()] = value.strip()
        
        return properties
    
    def _extract_tasks(self) -> List[Dict[str, Any]]:
        """提取自定义任务"""
        tasks = []
        
        if not self._build_script_content:
            return tasks
        
        # 查找任务定义
        task_patterns = [
            r"task\s+(\w+)\s*\([^)]*\)\s*\{([^}]+)\}",  # Groovy DSL
            r"tasks\.register\s*\(\s*['\"](\w+)['\"][^)]*\)\s*\{([^}]+)\}",  # Kotlin DSL
        ]
        
        for pattern in task_patterns:
            matches = re.finditer(pattern, self._build_script_content, re.DOTALL)
            for match in matches:
                task_name = match.group(1)
                task_body = match.group(2)
                
                task_info = {
                    "name": task_name,
                    "type": "custom",
                    "description": None,
                    "group": None,
                    "depends_on": []
                }
                
                # 提取任务描述
                desc_match = re.search(r"description\s*=\s*['\"]([^'\"]+)['\"]", task_body)
                if desc_match:
                    task_info["description"] = desc_match.group(1)
                
                # 提取任务分组
                group_match = re.search(r"group\s*=\s*['\"]([^'\"]+)['\"]", task_body)
                if group_match:
                    task_info["group"] = group_match.group(1)
                
                # 提取依赖
                depends_match = re.search(r"dependsOn\s+([^;\n]+)", task_body)
                if depends_match:
                    depends_str = depends_match.group(1)
                    # 解析依赖列表
                    if ',' in depends_str:
                        deps = [d.strip().strip("'\"") for d in depends_str.split(',')]
                    else:
                        deps = [depends_str.strip().strip("'\"")]
                    task_info["depends_on"] = deps
                
                tasks.append(task_info)
        
        return tasks
    
    def generate_build_command(self, tasks: List[str] = None, options: Dict[str, str] = None) -> str:
        """生成Gradle构建命令"""
        if tasks is None:
            tasks = ["clean", "build"]
        
        if options is None:
            options = {}
        
        # 基础命令
        cmd_parts = ["./gradlew" if self._is_windows() else "./gradlew"]
        
        # 添加任务
        cmd_parts.extend(tasks)
        
        # 添加选项
        for key, value in options.items():
            if value is True:
                cmd_parts.append(f"--{key}")
            elif value is False:
                cmd_parts.append(f"--no-{key}")
            else:
                cmd_parts.append(f"-P{key}={value}")
        
        # 添加默认选项
        default_options = {
            "quiet": True,          # 安静模式
            "no-daemon": True,      # 不使用守护进程
            "offline": False,       # 在线模式（需要网络）
            "build-cache": True,    # 使用构建缓存
            "parallel": True        # 并行构建
        }
        
        for key, value in default_options.items():
            if key not in options:
                if value is True:
                    cmd_parts.append(f"--{key}")
                elif value is False and key != "quiet":  # --no-quiet不是有效选项
                    cmd_parts.append(f"--no-{key}")
        
        return " ".join(cmd_parts)
    
    def generate_test_command(self, test_class: str = None, test_method: str = None) -> str:
        """生成Gradle测试命令"""
        cmd_parts = ["./gradlew" if self._is_windows() else "./gradlew", "test"]
        
        # 添加测试过滤
        if test_class:
            if test_method:
                cmd_parts.append(f"--tests {test_class}.{test_method}")
            else:
                cmd_parts.append(f"--tests {test_class}")
        
        # 添加选项
        cmd_parts.extend([
            "--quiet",          # 安静模式
            "--no-daemon",      # 不使用守护进程
            "--info",           # 信息级别日志
            "--continue"        # 测试失败后继续
        ])
        
        return " ".join(cmd_parts)
    
    def _is_windows(self) -> bool:
        """检查是否为Windows系统"""
        import platform
        return platform.system() == "Windows"
    
    def validate_project(self) -> Dict[str, Any]:
        """验证Gradle项目配置"""
        validation = {
            "valid": False,
            "errors": [],
            "warnings": [],
            "recommendations": []
        }
        
        if not self.detect():
            validation["errors"].append("不是有效的Gradle项目")
            return validation
        
        try:
            info = self.get_project_info()
            
            # 检查Java配置
            java_config = info.get("java_config")
            if not java_config:
                validation["warnings"].append("未指定Java版本配置")
            else:
                if "source_compatibility" not in java_config:
                    validation["warnings"].append("未指定sourceCompatibility")
                if "target_compatibility" not in java_config:
                    validation["warnings"].append("未指定targetCompatibility")
            
            # 检查插件
            plugins = info.get("plugins", [])
            has_java_plugin = any(
                plugin["id"] in ["java", "java-library", "application"]
                for plugin in plugins
            )
            
            if not has_java_plugin:
                validation["warnings"].append("未检测到Java插件，可能无法正确构建")
            
            # 检查依赖
            dependencies = info.get("dependencies", {})
            if not any(dependencies.values()):
                validation["warnings"].append("未检测到任何依赖")
            
            # 检查仓库
            repositories = info.get("repositories", [])
            if not repositories:
                validation["warnings"].append("未配置任何仓库，依赖可能无法解析")
            
            # 检查Gradle包装器
            gradle_wrapper = self.project_path / "gradlew"
            if not gradle_wrapper.exists():
                validation["recommendations"].append("建议使用Gradle Wrapper以确保构建一致性")
            
            # 如果没有错误，标记为有效
            if not validation["errors"]:
                validation["valid"] = True
            
            return validation
            
        except Exception as e:
            validation["errors"].append(f"验证过程中发生错误: {e}")
            return validation
    
    def get_java_version(self) -> Optional[str]:
        """获取项目使用的Java版本"""
        if not self.detect():
            return None
        
        try:
            info = self.get_project_info()
            java_config = info.get("java_config", {})
            
            # 优先使用sourceCompatibility
            java_version = (
                java_config.get("source_compatibility") or
                java_config.get("target_compatibility")
            )
            
            # 处理Kotlin DSL中的JavaVersion.VERSION_XX格式
            if java_version and "JavaVersion.VERSION_" in java_version:
                # 提取版本号，如 "JavaVersion.VERSION_11" -> "11"
                version_match = re.search(r"VERSION_(\d+)", java_version)
                if version_match:
                    java_version = version_match.group(1)
            
            # 清理版本字符串
            if java_version:
                # 移除引号和空格
                java_version = java_version.strip().strip("'\"")
                # 提取数字版本
                version_match = re.search(r"(\d+)", java_version)
                if version_match:
                    java_version = version_match.group(1)
            
            return java_version
            
        except Exception as e:
            logger.warning(f"获取Java版本失败: {e}")
            return None
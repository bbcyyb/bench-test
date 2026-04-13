import xml.etree.ElementTree as ET
from typing import Dict, Any, Optional, List
from pathlib import Path
import re

from ..core.logging import logger
from ..core.exceptions import BuildError


class MavenProjectDetector:
    """Maven项目检测和配置器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.pom_path = self.project_path / "pom.xml"
        self._pom_tree = None
        self._pom_ns = None
    
    def detect(self) -> bool:
        """检测是否为Maven项目"""
        if not self.pom_path.exists():
            logger.debug(f"pom.xml不存在: {self.pom_path}")
            return False
        
        try:
            # 尝试解析pom.xml以验证有效性
            self._load_pom()
            logger.info(f"检测到Maven项目: {self.project_path}")
            return True
        except Exception as e:
            logger.warning(f"pom.xml解析失败，不是有效的Maven项目: {e}")
            return False
    
    def _load_pom(self):
        """加载并解析pom.xml"""
        if self._pom_tree is None:
            try:
                tree = ET.parse(self.pom_path)
                root = tree.getroot()
                
                # 提取命名空间
                self._pom_ns = self._extract_namespace(root)
                self._pom_tree = tree
                
            except ET.ParseError as e:
                raise BuildError(f"pom.xml解析失败: {e}")
            except Exception as e:
                raise BuildError(f"加载pom.xml失败: {e}")
    
    def _extract_namespace(self, root: ET.Element) -> Dict[str, str]:
        """提取XML命名空间"""
        ns = {}
        match = re.match(r'\{.*\}', root.tag)
        if match:
            ns['pom'] = match.group(0)[1:-1]  # 移除花括号
        else:
            ns['pom'] = ''  # 无命名空间
        return ns
    
    def _ns_tag(self, tag: str) -> str:
        """添加命名空间到标签"""
        if self._pom_ns['pom']:
            return f"{{{self._pom_ns['pom']}}}{tag}"
        return tag
    
    def get_project_info(self) -> Dict[str, Any]:
        """获取Maven项目信息"""
        if not self.detect():
            return {"is_maven": False}
        
        try:
            self._load_pom()
            root = self._pom_tree.getroot()
            
            info = {
                "is_maven": True,
                "pom_path": str(self.pom_path),
                "project_dir": str(self.project_path),
                "group_id": self._get_element_text(root, "groupId"),
                "artifact_id": self._get_element_text(root, "artifactId"),
                "version": self._get_element_text(root, "version"),
                "packaging": self._get_element_text(root, "packaging") or "jar",
                "name": self._get_element_text(root, "name"),
                "description": self._get_element_text(root, "description"),
                "parent": self._get_parent_info(root),
                "properties": self._get_properties(root),
                "dependencies": self._get_dependencies(root),
                "build_plugins": self._get_build_plugins(root),
                "profiles": self._get_profiles(root),
                "modules": self._get_modules(root)
            }
            
            # 清理空值
            info = {k: v for k, v in info.items() if v is not None and v != "" and v != {} and v != []}
            
            return info
            
        except Exception as e:
            logger.error(f"获取Maven项目信息失败: {e}")
            return {"is_maven": True, "error": str(e)}
    
    def _get_element_text(self, parent: ET.Element, tag: str) -> Optional[str]:
        """获取元素文本内容"""
        element = parent.find(self._ns_tag(tag))
        if element is not None and element.text:
            return element.text.strip()
        return None
    
    def _get_parent_info(self, root: ET.Element) -> Optional[Dict[str, str]]:
        """获取父项目信息"""
        parent = root.find(self._ns_tag("parent"))
        if parent is not None:
            return {
                "group_id": self._get_element_text(parent, "groupId"),
                "artifact_id": self._get_element_text(parent, "artifactId"),
                "version": self._get_element_text(parent, "version"),
                "relative_path": self._get_element_text(parent, "relativePath") or "../pom.xml"
            }
        return None
    
    def _get_properties(self, root: ET.Element) -> Dict[str, str]:
        """获取Maven属性"""
        properties = {}
        props_element = root.find(self._ns_tag("properties"))
        
        if props_element is not None:
            for child in props_element:
                tag = child.tag
                # 移除命名空间
                if '}' in tag:
                    tag = tag.split('}')[1]
                
                if child.text:
                    properties[tag] = child.text.strip()
        
        return properties
    
    def _get_dependencies(self, root: ET.Element) -> List[Dict[str, str]]:
        """获取项目依赖"""
        dependencies = []
        deps_element = root.find(self._ns_tag("dependencies"))
        
        if deps_element is not None:
            for dep in deps_element.findall(self._ns_tag("dependency")):
                dependency = {
                    "group_id": self._get_element_text(dep, "groupId"),
                    "artifact_id": self._get_element_text(dep, "artifactId"),
                    "version": self._get_element_text(dep, "version"),
                    "type": self._get_element_text(dep, "type") or "jar",
                    "scope": self._get_element_text(dep, "scope") or "compile",
                    "optional": self._get_element_text(dep, "optional") == "true"
                }
                
                # 清理空值
                dependency = {k: v for k, v in dependency.items() if v is not None}
                dependencies.append(dependency)
        
        return dependencies
    
    def _get_build_plugins(self, root: ET.Element) -> List[Dict[str, Any]]:
        """获取构建插件"""
        plugins = []
        build = root.find(self._ns_tag("build"))
        
        if build is not None:
            plugins_element = build.find(self._ns_tag("plugins"))
            if plugins_element is not None:
                for plugin in plugins_element.findall(self._ns_tag("plugin")):
                    plugin_info = {
                        "group_id": self._get_element_text(plugin, "groupId") or "org.apache.maven.plugins",
                        "artifact_id": self._get_element_text(plugin, "artifactId"),
                        "version": self._get_element_text(plugin, "version"),
                        "extensions": self._get_element_text(plugin, "extensions") == "true"
                    }
                    
                    # 获取配置
                    configuration = plugin.find(self._ns_tag("configuration"))
                    if configuration is not None:
                        plugin_info["configuration"] = self._element_to_dict(configuration)
                    
                    # 获取执行目标
                    executions = []
                    execs_element = plugin.find(self._ns_tag("executions"))
                    if execs_element is not None:
                        for execution in execs_element.findall(self._ns_tag("execution")):
                            exec_info = {
                                "id": self._get_element_text(execution, "id"),
                                "phase": self._get_element_text(execution, "phase"),
                                "goals": []
                            }
                            
                            goals = execution.find(self._ns_tag("goals"))
                            if goals is not None:
                                for goal in goals.findall(self._ns_tag("goal")):
                                    if goal.text:
                                        exec_info["goals"].append(goal.text.strip())
                            
                            executions.append(exec_info)
                    
                    if executions:
                        plugin_info["executions"] = executions
                    
                    plugins.append(plugin_info)
        
        return plugins
    
    def _get_profiles(self, root: ET.Element) -> List[Dict[str, Any]]:
        """获取Maven配置"""
        profiles = []
        profiles_element = root.find(self._ns_tag("profiles"))
        
        if profiles_element is not None:
            for profile in profiles_element.findall(self._ns_tag("profile")):
                profile_info = {
                    "id": self._get_element_text(profile, "id") or "default",
                    "activation": self._get_activation_info(profile),
                    "properties": self._get_properties(profile),
                    "dependencies": self._get_dependencies(profile),
                    "build_plugins": self._get_build_plugins(profile)
                }
                
                # 清理空值
                profile_info = {k: v for k, v in profile_info.items() if v}
                profiles.append(profile_info)
        
        return profiles
    
    def _get_activation_info(self, profile: ET.Element) -> Optional[Dict[str, Any]]:
        """获取配置激活信息"""
        activation = profile.find(self._ns_tag("activation"))
        if activation is None:
            return None
        
        activation_info = {}
        
        # 激活条件
        active_by_default = activation.find(self._ns_tag("activeByDefault"))
        if active_by_default is not None:
            activation_info["active_by_default"] = True
        
        # JDK版本
        jdk = activation.find(self._ns_tag("jdk"))
        if jdk is not None and jdk.text:
            activation_info["jdk"] = jdk.text.strip()
        
        # 操作系统
        os = activation.find(self._ns_tag("os"))
        if os is not None:
            os_info = {}
            for child in os:
                tag = child.tag.split('}')[1] if '}' in child.tag else child.tag
                if child.text:
                    os_info[tag] = child.text.strip()
            if os_info:
                activation_info["os"] = os_info
        
        # 属性
        property_elem = activation.find(self._ns_tag("property"))
        if property_elem is not None:
            prop_info = {}
            for child in property_elem:
                tag = child.tag.split('}')[1] if '}' in child.tag else child.tag
                if child.text:
                    prop_info[tag] = child.text.strip()
            if prop_info:
                activation_info["property"] = prop_info
        
        # 文件存在性
        file = activation.find(self._ns_tag("file"))
        if file is not None:
            file_info = {}
            for child in file:
                tag = child.tag.split('}')[1] if '}' in child.tag else child.tag
                if child.text:
                    file_info[tag] = child.text.strip()
            if file_info:
                activation_info["file"] = file_info
        
        return activation_info if activation_info else None
    
    def _get_modules(self, root: ET.Element) -> List[str]:
        """获取子模块列表"""
        modules = []
        modules_element = root.find(self._ns_tag("modules"))
        
        if modules_element is not None:
            for module in modules_element.findall(self._ns_tag("module")):
                if module.text:
                    modules.append(module.text.strip())
        
        return modules
    
    def _element_to_dict(self, element: ET.Element) -> Dict[str, Any]:
        """将XML元素转换为字典"""
        result = {}
        
        for child in element:
            tag = child.tag
            # 移除命名空间
            if '}' in tag:
                tag = tag.split('}')[1]
            
            if len(child) == 0:  # 叶子节点
                if child.text:
                    result[tag] = child.text.strip()
                else:
                    result[tag] = None
            else:  # 有子节点
                if child[0].tag == child[-1].tag:  # 可能是列表
                    # 检查所有子节点标签是否相同
                    child_tags = [c.tag.split('}')[1] if '}' in c.tag else c.tag for c in child]
                    if len(set(child_tags)) == 1:
                        # 是列表
                        result[tag] = [self._element_to_dict(c) if len(c) > 0 else (c.text.strip() if c.text else None) for c in child]
                    else:
                        # 不是列表，是字典
                        result[tag] = self._element_to_dict(child)
                else:
                    # 字典
                    result[tag] = self._element_to_dict(child)
        
        return result
    
    def generate_build_command(self, goals: List[str] = None, options: Dict[str, str] = None) -> str:
        """生成Maven构建命令"""
        if goals is None:
            goals = ["clean", "compile"]
        
        if options is None:
            options = {}
        
        # 基础命令
        cmd_parts = ["mvn"]
        
        # 添加目标
        cmd_parts.extend(goals)
        
        # 添加选项
        for key, value in options.items():
            if value is True:
                cmd_parts.append(f"-{key}")
            elif value is False:
                cmd_parts.append(f"-{key}=false")
            else:
                cmd_parts.append(f"-D{key}={value}")
        
        # 添加默认选项
        default_options = {
            "skipTests": True,  # 跳过测试，评估时单独运行
            "quiet": True,      # 安静模式
            "batch-mode": True  # 批处理模式
        }
        
        for key, value in default_options.items():
            if key not in options:
                if value is True:
                    cmd_parts.append(f"-{key}")
                else:
                    cmd_parts.append(f"-D{key}={value}")
        
        return " ".join(cmd_parts)
    
    def generate_test_command(self, test_class: str = None, test_method: str = None) -> str:
        """生成Maven测试命令"""
        cmd_parts = ["mvn", "test"]
        
        # 添加测试过滤
        if test_class:
            if test_method:
                cmd_parts.append(f"-Dtest={test_class}#{test_method}")
            else:
                cmd_parts.append(f"-Dtest={test_class}")
        
        # 添加选项
        cmd_parts.extend([
            "-DskipITs",        # 跳过集成测试
            "-DfailIfNoTests=false",  # 没有测试时不失败
            "-q",               # 安静模式
            "-B"                # 批处理模式
        ])
        
        return " ".join(cmd_parts)
    
    def validate_project(self) -> Dict[str, Any]:
        """验证Maven项目配置"""
        validation = {
            "valid": False,
            "errors": [],
            "warnings": [],
            "recommendations": []
        }
        
        if not self.detect():
            validation["errors"].append("不是有效的Maven项目")
            return validation
        
        try:
            info = self.get_project_info()
            
            # 检查必要字段
            if not info.get("group_id"):
                validation["warnings"].append("缺少groupId，使用父项目的groupId或默认值")
            
            if not info.get("artifact_id"):
                validation["errors"].append("缺少artifactId")
            
            if not info.get("version"):
                validation["warnings"].append("缺少version，使用父项目的version或默认值")
            
            # 检查构建插件
            has_compiler_plugin = any(
                p["artifact_id"] == "maven-compiler-plugin" 
                for p in info.get("build_plugins", [])
            )
            
            if not has_compiler_plugin:
                validation["recommendations"].append("建议添加maven-compiler-plugin以控制Java版本")
            
            # 检查Java版本
            java_version = info.get("properties", {}).get("maven.compiler.source")
            if not java_version:
                validation["warnings"].append("未指定Java版本，使用默认版本")
            
            # 检查依赖管理
            if info.get("parent"):
                validation["info"] = "使用父pom进行依赖管理"
            
            # 如果是多模块项目
            if info.get("modules"):
                validation["info"] = f"多模块项目，包含 {len(info['modules'])} 个子模块"
            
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
            
            # 从属性中获取Java版本
            properties = info.get("properties", {})
            
            # 尝试不同的属性名
            java_version = (
                properties.get("maven.compiler.release") or
                properties.get("maven.compiler.target") or
                properties.get("maven.compiler.source") or
                properties.get("java.version") or
                properties.get("jdk.version")
            )
            
            return java_version
            
        except Exception as e:
            logger.warning(f"获取Java版本失败: {e}")
            return None
"""Java测试框架支持模块

支持检测和配置Java测试框架，包括：
- JUnit 4/5
- TestNG
- Mockito
- AssertJ
- Hamcrest
"""

import re
from typing import Dict, Any, Optional, List, Set
from pathlib import Path
import xml.etree.ElementTree as ET

from ..core.logging import logger
from ..core.exceptions import TestFrameworkError


class JavaTestFrameworkDetector:
    """Java测试框架检测器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.frameworks = self._detect_frameworks()
    
    def _detect_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """检测项目中使用的测试框架"""
        frameworks = {}
        
        # 检测Maven项目
        if self._is_maven_project():
            frameworks.update(self._detect_maven_frameworks())
        
        # 检测Gradle项目
        if self._is_gradle_project():
            frameworks.update(self._detect_gradle_frameworks())
        
        # 检测源代码中的测试框架
        frameworks.update(self._detect_source_frameworks())
        
        return frameworks
    
    def _is_maven_project(self) -> bool:
        """检查是否为Maven项目"""
        pom_path = self.project_path / "pom.xml"
        return pom_path.exists()
    
    def _is_gradle_project(self) -> bool:
        """检查是否为Gradle项目"""
        gradle_files = [
            self.project_path / "build.gradle",
            self.project_path / "build.gradle.kts",
            self.project_path / "settings.gradle",
            self.project_path / "settings.gradle.kts"
        ]
        return any(f.exists() for f in gradle_files)
    
    def _detect_maven_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """检测Maven项目中的测试框架"""
        frameworks = {}
        pom_path = self.project_path / "pom.xml"
        
        if not pom_path.exists():
            return frameworks
        
        try:
            tree = ET.parse(pom_path)
            root = tree.getroot()
            
            # 解析依赖
            dependencies = self._parse_maven_dependencies(root)
            
            # 检测JUnit
            junit_versions = self._detect_junit_in_maven(dependencies)
            if junit_versions:
                frameworks["junit"] = {
                    "type": "junit",
                    "versions": junit_versions,
                    "detected_in": "pom.xml"
                }
            
            # 检测TestNG
            testng_versions = self._detect_testng_in_maven(dependencies)
            if testng_versions:
                frameworks["testng"] = {
                    "type": "testng",
                    "versions": testng_versions,
                    "detected_in": "pom.xml"
                }
            
            # 检测Mockito
            mockito_versions = self._detect_mockito_in_maven(dependencies)
            if mockito_versions:
                frameworks["mockito"] = {
                    "type": "mockito",
                    "versions": mockito_versions,
                    "detected_in": "pom.xml"
                }
            
            # 检测AssertJ
            assertj_versions = self._detect_assertj_in_maven(dependencies)
            if assertj_versions:
                frameworks["assertj"] = {
                    "type": "assertj",
                    "versions": assertj_versions,
                    "detected_in": "pom.xml"
                }
            
            # 检测Hamcrest
            hamcrest_versions = self._detect_hamcrest_in_maven(dependencies)
            if hamcrest_versions:
                frameworks["hamcrest"] = {
                    "type": "hamcrest",
                    "versions": hamcrest_versions,
                    "detected_in": "pom.xml"
                }
            
        except Exception as e:
            logger.warning(f"解析Maven POM文件失败: {e}")
        
        return frameworks
    
    def _parse_maven_dependencies(self, root: ET.Element) -> List[Dict[str, str]]:
        """解析Maven依赖"""
        dependencies = []
        
        # 查找dependencies元素
        ns = {'maven': 'http://maven.apache.org/POM/4.0.0'}
        
        # 尝试不同命名空间
        for prefix in ['', 'maven:']:
            deps_elem = root.find(f'.//{prefix}dependencies')
            if deps_elem is not None:
                for dep_elem in deps_elem.findall(f'{prefix}dependency'):
                    dep = {}
                    
                    group_elem = dep_elem.find(f'{prefix}groupId')
                    artifact_elem = dep_elem.find(f'{prefix}artifactId')
                    version_elem = dep_elem.find(f'{prefix}version')
                    scope_elem = dep_elem.find(f'{prefix}scope')
                    
                    if group_elem is not None and artifact_elem is not None:
                        dep['groupId'] = group_elem.text
                        dep['artifactId'] = artifact_elem.text
                        dep['version'] = version_elem.text if version_elem is not None else None
                        dep['scope'] = scope_elem.text if scope_elem is not None else 'compile'
                        dependencies.append(dep)
        
        return dependencies
    
    def _detect_junit_in_maven(self, dependencies: List[Dict[str, str]]) -> List[str]:
        """在Maven依赖中检测JUnit"""
        junit_versions = []
        junit_patterns = [
            ('junit', 'junit'),  # JUnit 4
            ('org.junit.jupiter', 'junit-jupiter'),  # JUnit 5
            ('org.junit.platform', 'junit-platform')  # JUnit Platform
        ]
        
        for dep in dependencies:
            for group_pattern, artifact_pattern in junit_patterns:
                if (group_pattern in dep.get('groupId', '') and 
                    artifact_pattern in dep.get('artifactId', '')):
                    version = dep.get('version')
                    if version:
                        junit_versions.append(version)
        
        return junit_versions
    
    def _detect_testng_in_maven(self, dependencies: List[Dict[str, str]]) -> List[str]:
        """在Maven依赖中检测TestNG"""
        testng_versions = []
        
        for dep in dependencies:
            if ('org.testng' in dep.get('groupId', '') and 
                'testng' in dep.get('artifactId', '').lower()):
                version = dep.get('version')
                if version:
                    testng_versions.append(version)
        
        return testng_versions
    
    def _detect_mockito_in_maven(self, dependencies: List[Dict[str, str]]) -> List[str]:
        """在Maven依赖中检测Mockito"""
        mockito_versions = []
        
        for dep in dependencies:
            if ('org.mockito' in dep.get('groupId', '') and 
                'mockito' in dep.get('artifactId', '').lower()):
                version = dep.get('version')
                if version:
                    mockito_versions.append(version)
        
        return mockito_versions
    
    def _detect_assertj_in_maven(self, dependencies: List[Dict[str, str]]) -> List[str]:
        """在Maven依赖中检测AssertJ"""
        assertj_versions = []
        
        for dep in dependencies:
            if ('org.assertj' in dep.get('groupId', '') and 
                'assertj' in dep.get('artifactId', '').lower()):
                version = dep.get('version')
                if version:
                    assertj_versions.append(version)
        
        return assertj_versions
    
    def _detect_hamcrest_in_maven(self, dependencies: List[Dict[str, str]]) -> List[str]:
        """在Maven依赖中检测Hamcrest"""
        hamcrest_versions = []
        
        for dep in dependencies:
            if ('org.hamcrest' in dep.get('groupId', '') and 
                'hamcrest' in dep.get('artifactId', '').lower()):
                version = dep.get('version')
                if version:
                    hamcrest_versions.append(version)
        
        return hamcrest_versions
    
    def _detect_gradle_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """检测Gradle项目中的测试框架"""
        frameworks = {}
        
        # 检查build.gradle文件
        gradle_files = [
            self.project_path / "build.gradle",
            self.project_path / "build.gradle.kts"
        ]
        
        for gradle_file in gradle_files:
            if gradle_file.exists():
                try:
                    content = gradle_file.read_text()
                    frameworks.update(self._parse_gradle_dependencies(content))
                except Exception as e:
                    logger.warning(f"解析Gradle文件失败 {gradle_file}: {e}")
        
        return frameworks
    
    def _parse_gradle_dependencies(self, content: str) -> Dict[str, Dict[str, Any]]:
        """解析Gradle依赖"""
        frameworks = {}
        
        # 检测JUnit
        junit_patterns = [
            r"testImplementation\s*['\"]junit:junit:([\d\.]+)['\"]",  # JUnit 4
            r"testImplementation\s*['\"]org\.junit\.jupiter:junit-jupiter:([\d\.]+)['\"]",  # JUnit 5
            r"testImplementation\s*['\"]org\.junit\.platform:junit-platform:([\d\.]+)['\"]"  # JUnit Platform
        ]
        
        for pattern in junit_patterns:
            matches = re.findall(pattern, content)
            if matches:
                if "junit" not in frameworks:
                    frameworks["junit"] = {
                        "type": "junit",
                        "versions": [],
                        "detected_in": "build.gradle"
                    }
                frameworks["junit"]["versions"].extend(matches)
        
        # 检测TestNG
        testng_pattern = r"testImplementation\s*['\"]org\.testng:testng:([\d\.]+)['\"]"
        testng_matches = re.findall(testng_pattern, content)
        if testng_matches:
            frameworks["testng"] = {
                "type": "testng",
                "versions": testng_matches,
                "detected_in": "build.gradle"
            }
        
        # 检测Mockito
        mockito_pattern = r"testImplementation\s*['\"]org\.mockito:mockito-(?:core|junit-jupiter):([\d\.]+)['\"]"
        mockito_matches = re.findall(mockito_pattern, content)
        if mockito_matches:
            frameworks["mockito"] = {
                "type": "mockito",
                "versions": mockito_matches,
                "detected_in": "build.gradle"
            }
        
        # 检测AssertJ
        assertj_pattern = r"testImplementation\s*['\"]org\.assertj:assertj-core:([\d\.]+)['\"]"
        assertj_matches = re.findall(assertj_pattern, content)
        if assertj_matches:
            frameworks["assertj"] = {
                "type": "assertj",
                "versions": assertj_matches,
                "detected_in": "build.gradle"
            }
        
        # 检测Hamcrest
        hamcrest_pattern = r"testImplementation\s*['\"]org\.hamcrest:hamcrest(?:-core)?:([\d\.]+)['\"]"
        hamcrest_matches = re.findall(hamcrest_pattern, content)
        if hamcrest_matches:
            frameworks["hamcrest"] = {
                "type": "hamcrest",
                "versions": hamcrest_matches,
                "detected_in": "build.gradle"
            }
        
        return frameworks
    
    def _detect_source_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """从源代码中检测测试框架"""
        frameworks = {}
        
        # 查找测试目录
        test_dirs = [
            self.project_path / "src/test",
            self.project_path / "test",
            self.project_path / "tests"
        ]
        
        for test_dir in test_dirs:
            if test_dir.exists():
                # 扫描Java文件
                java_files = list(test_dir.rglob("*.java"))
                for java_file in java_files[:10]:  # 只检查前10个文件
                    try:
                        content = java_file.read_text()
                        self._analyze_java_source(content, frameworks)
                    except Exception as e:
                        logger.debug(f"分析Java文件失败 {java_file}: {e}")
        
        return frameworks
    
    def _analyze_java_source(self, content: str, frameworks: Dict[str, Dict[str, Any]]):
        """分析Java源代码中的测试框架使用"""
        
        # 检测JUnit注解
        junit_annotations = [
            '@Test', '@Before', '@After', '@BeforeClass', '@AfterClass',
            '@BeforeEach', '@AfterEach', '@BeforeAll', '@AfterAll',
            '@ExtendWith', '@RunWith'
        ]
        
        for annotation in junit_annotations:
            if annotation in content:
                if "junit" not in frameworks:
                    frameworks["junit"] = {
                        "type": "junit",
                        "versions": ["unknown"],
                        "detected_in": "source_code"
                    }
                break
        
        # 检测TestNG注解
        testng_annotations = [
            '@org.testng.annotations.Test',
            '@Test',  # 可能被导入
            '@BeforeTest', '@AfterTest',
            '@BeforeMethod', '@AfterMethod',
            '@BeforeClass', '@AfterClass'
        ]
        
        for annotation in testng_annotations:
            if annotation in content:
                if "testng" not in frameworks:
                    frameworks["testng"] = {
                        "type": "testng",
                        "versions": ["unknown"],
                        "detected_in": "source_code"
                    }
                break
        
        # 检测Mockito使用
        mockito_patterns = [
            'Mockito.mock', 'mock(', '@Mock', '@InjectMocks',
            'when(', 'verify(', 'any()'
        ]
        
        for pattern in mockito_patterns:
            if pattern in content:
                if "mockito" not in frameworks:
                    frameworks["mockito"] = {
                        "type": "mockito",
                        "versions": ["unknown"],
                        "detected_in": "source_code"
                    }
                break
        
        # 检测AssertJ使用
        if 'assertThat(' in content and ('import org.assertj' in content or 'Assertions.assertThat' in content):
            if "assertj" not in frameworks:
                frameworks["assertj"] = {
                    "type": "assertj",
                    "versions": ["unknown"],
                    "detected_in": "source_code"
                }
        
        # 检测Hamcrest使用
        if 'Matchers.' in content or 'CoreMatchers.' in content or 'import org.hamcrest' in content:
            if "hamcrest" not in frameworks:
                frameworks["hamcrest"] = {
                    "type": "hamcrest",
                    "versions": ["unknown"],
                    "detected_in": "source_code"
                }
    
    def get_framework_info(self) -> Dict[str, Any]:
        """获取测试框架信息"""
        return {
            "project_path": str(self.project_path),
            "frameworks": self.frameworks,
            "primary_framework": self._get_primary_framework(),
            "has_test_framework": len(self.frameworks) > 0,
            "framework_count": len(self.frameworks)
        }
    
    def _get_primary_framework(self) -> Optional[str]:
        """获取主要的测试框架"""
        if not self.frameworks:
            return None
        
        # 优先级：JUnit > TestNG > 其他
        if "junit" in self.frameworks:
            return "junit"
        elif "testng" in self.frameworks:
            return "testng"
        else:
            # 返回第一个检测到的框架
            return list(self.frameworks.keys())[0]
    
    def generate_test_command(self, test_class: str = None, test_method: str = None) -> str:
        """生成测试命令"""
        primary_framework = self._get_primary_framework()
        
        if primary_framework == "junit":
            return self._generate_junit_command(test_class, test_method)
        elif primary_framework == "testng":
            return self._generate_testng_command(test_class, test_method)
        else:
            # 默认使用Maven/Gradle的测试命令
            return self._generate_default_test_command()
    
    def _generate_junit_command(self, test_class: str = None, test_method: str = None) -> str:
        """生成JUnit测试命令"""
        if self._is_maven_project():
            # Maven Surefire插件命令
            cmd = "mvn test"
            if test_class:
                cmd += f" -Dtest={test_class}"
                if test_method:
                    cmd += f"#{test_method}"
            return cmd
        elif self._is_gradle_project():
            # Gradle测试命令
            cmd = "gradle test"
            if test_class:
                cmd += f" --tests {test_class}"
                if test_method:
                    cmd += f".{test_method}"
            return cmd
        else:
            # 直接使用JUnit Runner
            if test_class:
                return f"java -cp .:target/test-classes:target/classes org.junit.runner.JUnitCore {test_class}"
            else:
                return "java -cp .:target/test-classes:target/classes org.junit.runner.JUnitCore"
    
    def _generate_testng_command(self, test_class: str = None, test_method: str = None) -> str:
        """生成TestNG测试命令"""
        if self._is_maven_project():
            # Maven Surefire插件命令
            cmd = "mvn test"
            if test_class:
                cmd += f" -Dtest={test_class}"
            return cmd
        elif self._is_gradle_project():
            # Gradle测试命令
            cmd = "gradle test"
            if test_class:
                cmd += f" --tests {test_class}"
            return cmd
        else:
            # 直接使用TestNG
            if test_class:
                return f"java -cp .:target/test-classes:target/classes org.testng.TestNG -testclass {test_class}"
            else:
                return "java -cp .:target/test-classes:target/classes org.testng.TestNG testng.xml"
    
    def _generate_default_test_command(self) -> str:
        """生成默认测试命令"""
        if self._is_maven_project():
            return "mvn test"
        elif self._is_gradle_project():
            return "gradle test"
        else:
            return "echo 'No test framework detected'"
    
    def validate_test_configuration(self) -> Dict[str, Any]:
        """验证测试配置"""
        validation = {
            "valid": False,
            "has_test_framework": False,
            "primary_framework": None,
            "frameworks": [],
            "errors": [],
            "warnings": []
        }
        
        if not self.frameworks:
            validation["errors"].append("未检测到测试框架")
            return validation
        
        validation["has_test_framework"] = True
        validation["primary_framework"] = self._get_primary_framework()
        validation["frameworks"] = list(self.frameworks.keys())
        
        # 检查测试目录是否存在
        test_dirs = [
            self.project_path / "src/test",
            self.project_path / "test",
            self.project_path / "tests"
        ]
        
        test_dir_exists = any(d.exists() for d in test_dirs)
        if not test_dir_exists:
            validation["warnings"].append("未找到测试目录")
        
        # 检查测试资源
        test_resources = [
            self.project_path / "src/test/resources",
            self.project_path / "test/resources"
        ]
        
        test_resources_exist = any(r.exists() for r in test_resources)
        if not test_resources_exist:
            validation["warnings"].append("未找到测试资源目录")
        
        # 如果没有错误，标记为有效
        if not validation["errors"]:
            validation["valid"] = True
        
        return validation


class TestFrameworkConfigurator:
    """测试框架配置器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.detector = JavaTestFrameworkDetector(project_path)
    
    def configure_for_junit(self, version: str = "5") -> bool:
        """配置JUnit测试框架"""
        try:
            info = self.detector.get_framework_info()
            
            if "junit" in info["frameworks"]:
                logger.info(f"项目已配置JUnit: {info['frameworks']['junit']}")
                return True
            
            # 根据项目类型添加JUnit依赖
            if self.detector._is_maven_project():
                return self._add_junit_to_maven(version)
            elif self.detector._is_gradle_project():
                return self._add_junit_to_gradle(version)
            else:
                logger.warning("无法识别的项目类型，无法配置JUnit")
                return False
                
        except Exception as e:
            logger.error(f"配置JUnit失败: {e}")
            return False
    
    def _add_junit_to_maven(self, version: str) -> bool:
        """向Maven项目添加JUnit依赖"""
        pom_path = self.project_path / "pom.xml"
        if not pom_path.exists():
            logger.error("找不到pom.xml文件")
            return False
        
        try:
            content = pom_path.read_text()
            
            # 查找dependencies部分
            if '<dependencies>' not in content:
                # 添加dependencies部分
                content = content.replace('</project>', 
                    '  <dependencies>\n'
                    '    <!-- JUnit dependencies -->\n'
                    '  </dependencies>\n'
                    '</project>')
            
            # 添加JUnit依赖
            junit_dependency = self._get_junit_maven_dependency(version)
            if junit_dependency:
                content = content.replace('<!-- JUnit dependencies -->', junit_dependency)
                pom_path.write_text(content)
                logger.info(f"已添加JUnit {version} 依赖到pom.xml")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新pom.xml失败: {e}")
            return False
    
    def _get_junit_maven_dependency(self, version: str) -> str:
        """获取JUnit Maven依赖配置"""
        if version == "5":
            return '''    <dependency>
      <groupId>org.junit.jupiter</groupId>
      <artifactId>junit-jupiter</artifactId>
      <version>5.9.3</version>
      <scope>test</scope>
    </dependency>'''
        elif version == "4":
            return '''    <dependency>
      <groupId>junit</groupId>
      <artifactId>junit</artifactId>
      <version>4.13.2</version>
      <scope>test</scope>
    </dependency>'''
        else:
            return None
    
    def _add_junit_to_gradle(self, version: str) -> bool:
        """向Gradle项目添加JUnit依赖"""
        gradle_files = [
            self.project_path / "build.gradle",
            self.project_path / "build.gradle.kts"
        ]
        
        gradle_file = None
        for f in gradle_files:
            if f.exists():
                gradle_file = f
                break
        
        if not gradle_file:
            # 创建build.gradle文件
            gradle_file = self.project_path / "build.gradle"
            basic_content = """plugins {
    id 'java'
}

repositories {
    mavenCentral()
}

dependencies {
    // JUnit dependencies will be added here
}

test {
    useJUnitPlatform()
}
"""
            gradle_file.write_text(basic_content)
        
        try:
            content = gradle_file.read_text()
            
            # 添加JUnit依赖
            junit_dependency = self._get_junit_gradle_dependency(version)
            if junit_dependency:
                if 'dependencies {' in content:
                    # 在dependencies块中添加
                    content = content.replace('dependencies {', 
                        f'dependencies {{\n    {junit_dependency}')
                
                # 确保使用JUnit Platform
                if 'useJUnitPlatform()' not in content and 'test {' in content:
                    content = content.replace('test {', 'test {\n    useJUnitPlatform()')
                
                gradle_file.write_text(content)
                logger.info(f"已添加JUnit {version} 依赖到 {gradle_file.name}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"更新Gradle文件失败: {e}")
            return False
    
    def _get_junit_gradle_dependency(self, version: str) -> str:
        """获取JUnit Gradle依赖配置"""
        if version == "5":
            return "testImplementation 'org.junit.jupiter:junit-jupiter:5.9.3'"
        elif version == "4":
            return "testImplementation 'junit:junit:4.13.2'"
        else:
            return None
    
    def create_test_structure(self) -> bool:
        """创建测试目录结构"""
        try:
            # 创建测试目录
            test_dir = self.project_path / "src/test/java"
            test_dir.mkdir(parents=True, exist_ok=True)
            
            # 创建测试资源目录
            resources_dir = self.project_path / "src/test/resources"
            resources_dir.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"已创建测试目录结构: {test_dir}")
            return True
            
        except Exception as e:
            logger.error(f"创建测试目录结构失败: {e}")
            return False
    
    def get_configuration_report(self) -> Dict[str, Any]:
        """获取配置报告"""
        detector_info = self.detector.get_framework_info()
        validation = self.detector.validate_test_configuration()
        
        return {
            "project_path": str(self.project_path),
            "detected_frameworks": detector_info["frameworks"],
            "primary_framework": detector_info["primary_framework"],
            "validation": validation,
            "recommendations": self._generate_recommendations(detector_info, validation)
        }
    
    def _generate_recommendations(self, detector_info: Dict[str, Any], validation: Dict[str, Any]) -> List[str]:
        """生成配置建议"""
        recommendations = []
        
        if not detector_info["has_test_framework"]:
            recommendations.append("建议添加JUnit 5作为测试框架")
        
        if validation.get("warnings"):
            for warning in validation["warnings"]:
                if "未找到测试目录" in warning:
                    recommendations.append("建议创建src/test/java目录")
                elif "未找到测试资源目录" in warning:
                    recommendations.append("建议创建src/test/resources目录")
        
        return recommendations
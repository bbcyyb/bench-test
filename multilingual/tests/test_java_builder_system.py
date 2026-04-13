"""Java构建系统测试"""

import pytest
from pathlib import Path
import tempfile
import shutil
from unittest.mock import Mock, patch

from src.swe_bench_multilingual.environment.java_builder_system import JavaBuildSystem


class TestJavaBuildSystem:
    """JavaBuildSystem测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-java-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_detect_build_type_maven(self):
        """测试检测Maven项目"""
        # 创建pom.xml
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        builder = JavaBuildSystem(self.project_path)
        assert builder.build_type == "maven"
    
    def test_detect_build_type_gradle(self):
        """测试检测Gradle项目"""
        # 创建build.gradle
        gradle_content = """plugins {
    id 'java'
}

group = 'com.example'
version = '1.0.0'"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        builder = JavaBuildSystem(self.project_path)
        assert builder.build_type == "gradle"
    
    def test_detect_build_type_unknown(self):
        """测试检测未知项目类型"""
        builder = JavaBuildSystem(self.project_path)
        assert builder.build_type == "unknown"
    
    def test_get_project_info_maven(self):
        """测试获取Maven项目信息"""
        # 创建pom.xml
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
    <properties>
        <maven.compiler.source>11</maven.compiler.source>
        <maven.compiler.target>11</maven.compiler.target>
    </properties>
    <dependencies>
        <dependency>
            <groupId>junit</groupId>
            <artifactId>junit</artifactId>
            <version>4.13.2</version>
            <scope>test</scope>
        </dependency>
    </dependencies>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        builder = JavaBuildSystem(self.project_path)
        info = builder.get_project_info()
        
        assert info["build_type"] == "maven"
        assert info["java_version"] == "11"
        assert len(info["dependencies"]) > 0
        assert len(info["build_commands"]) == 2
    
    def test_get_project_info_gradle(self):
        """测试获取Gradle项目信息"""
        # 创建build.gradle
        gradle_content = """plugins {
    id 'java'
}

group = 'com.example'
version = '1.0.0'

java {
    sourceCompatibility = JavaVersion.VERSION_11
    targetCompatibility = JavaVersion.VERSION_11
}

repositories {
    mavenCentral()
}

dependencies {
    implementation 'com.google.guava:guava:32.1.2-jre'
    testImplementation 'junit:junit:4.13.2'
}"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        builder = JavaBuildSystem(self.project_path)
        info = builder.get_project_info()
        
        assert info["build_type"] == "gradle"
        assert info["java_version"] == "11"
        assert len(info["dependencies"]) > 0
        assert len(info["build_commands"]) == 2
    
    @patch('subprocess.Popen')
    def test_install_dependencies_maven(self, mock_popen):
        """测试安装Maven依赖"""
        # 创建pom.xml
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        # 模拟命令执行成功
        mock_process = Mock()
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        builder = JavaBuildSystem(self.project_path)
        success = builder.install_dependencies()
        
        assert success is True
        mock_popen.assert_called()
    
    @patch('subprocess.Popen')
    def test_install_dependencies_gradle(self, mock_popen):
        """测试安装Gradle依赖"""
        # 创建build.gradle
        gradle_content = """plugins {
    id 'java'
}

group = 'com.example'
version = '1.0.0'"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        # 模拟命令执行成功
        mock_process = Mock()
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        builder = JavaBuildSystem(self.project_path)
        success = builder.install_dependencies()
        
        assert success is True
        mock_popen.assert_called()
    
    @patch('subprocess.Popen')
    def test_build_project_maven(self, mock_popen):
        """测试构建Maven项目"""
        # 创建pom.xml
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        # 模拟命令执行成功
        mock_process = Mock()
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        builder = JavaBuildSystem(self.project_path)
        result = builder.build_project()
        
        assert result["success"] is True
        assert result["build_type"] == "maven"
        mock_popen.assert_called()
    
    @patch('subprocess.Popen')
    def test_build_project_gradle(self, mock_popen):
        """测试构建Gradle项目"""
        # 创建build.gradle
        gradle_content = """plugins {
    id 'java'
}

group = 'com.example'
version = '1.0.0'"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        # 模拟命令执行成功
        mock_process = Mock()
        mock_process.wait.return_value = 0
        mock_popen.return_value = mock_process
        
        builder = JavaBuildSystem(self.project_path)
        result = builder.build_project()
        
        assert result["success"] is True
        assert result["build_type"] == "gradle"
        mock_popen.assert_called()
    
    def test_collect_build_artifacts(self):
        """测试收集构建产物"""
        # 创建模拟的target目录和JAR文件
        target_dir = self.project_path / "target"
        target_dir.mkdir(parents=True, exist_ok=True)
        
        jar_file = target_dir / "test-project-1.0.0.jar"
        jar_file.write_text("mock jar content")
        
        builder = JavaBuildSystem(self.project_path)
        artifacts = builder._collect_build_artifacts()
        
        assert len(artifacts) == 1
        assert artifacts[0]["type"] == "jar"
        assert artifacts[0]["name"] == "test-project-1.0.0.jar"
    
    def test_parse_maven_test_results(self):
        """测试解析Maven测试结果"""
        builder = JavaBuildSystem(self.project_path)
        
        # 模拟Maven测试输出
        output = """
[INFO] Running com.example.TestClass
[INFO] Tests run: 10, Failures: 1, Errors: 2, Skipped: 3
[INFO] Running com.example.AnotherTest
[INFO] Tests run: 5, Failures: 0, Errors: 0, Skipped: 1
"""
        
        results = builder._parse_maven_test_results(output)
        
        assert results["test_count"] == 15  # 10 + 5
        assert results["failed"] == 3  # 1 + 2 + 0 + 0
        assert results["skipped"] == 4  # 3 + 1
        assert results["passed"] == 8  # 15 - 3 - 4
    
    def test_parse_gradle_test_results(self):
        """测试解析Gradle测试结果"""
        builder = JavaBuildSystem(self.project_path)
        
        # 模拟Gradle测试输出
        output = """
BUILD SUCCESSFUL in 5s
10 tests completed, 7 passed, 2 failed, 1 skipped
"""
        
        results = builder._parse_gradle_test_results(output)
        
        assert results["test_count"] == 10
        assert results["passed"] == 7
        assert results["failed"] == 2
        assert results["skipped"] == 1
    
    def test_cleanup(self):
        """测试清理构建系统"""
        # 创建缓存文件
        cache_dir = self.project_path.parent / "build_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        
        cache_file = cache_dir / f"{self.project_path.name}_test.done"
        cache_file.touch()
        
        # 创建构建目录
        target_dir = self.project_path / "target"
        target_dir.mkdir(parents=True, exist_ok=True)
        
        builder = JavaBuildSystem(self.project_path)
        builder.cleanup()
        
        # 检查缓存文件是否被删除
        assert not cache_file.exists()
        # 检查构建目录是否被删除
        assert not target_dir.exists()
    
    def test_validate_environment(self):
        """测试验证构建环境"""
        builder = JavaBuildSystem(self.project_path)
        
        # 由于没有实际的Java环境，这个测试主要检查方法是否正常工作
        validation = builder.validate_environment()
        
        assert "valid" in validation
        assert "errors" in validation
        assert "warnings" in validation
        assert validation["build_type"] == "unknown"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
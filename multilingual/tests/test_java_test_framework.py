"""Java测试框架模块测试"""

import pytest
from pathlib import Path
import tempfile
import shutil

from src.swe_bench_multilingual.environment.java_test_framework import (
    JavaTestFrameworkDetector,
    TestFrameworkConfigurator
)


class TestJavaTestFrameworkDetector:
    """JavaTestFrameworkDetector测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-java-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_detect_maven_junit4(self):
        """测试检测Maven项目中的JUnit 4"""
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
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
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "junit" in info["frameworks"]
        assert info["primary_framework"] == "junit"
        assert info["has_test_framework"] is True
    
    def test_detect_maven_junit5(self):
        """测试检测Maven项目中的JUnit 5"""
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
    <dependencies>
        <dependency>
            <groupId>org.junit.jupiter</groupId>
            <artifactId>junit-jupiter</artifactId>
            <version>5.9.3</version>
            <scope>test</scope>
        </dependency>
    </dependencies>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "junit" in info["frameworks"]
        assert info["primary_framework"] == "junit"
    
    def test_detect_maven_testng(self):
        """测试检测Maven项目中的TestNG"""
        pom_content = """<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 
         http://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    <groupId>com.example</groupId>
    <artifactId>test-project</artifactId>
    <version>1.0.0</version>
    <dependencies>
        <dependency>
            <groupId>org.testng</groupId>
            <artifactId>testng</artifactId>
            <version>7.8.0</version>
            <scope>test</scope>
        </dependency>
    </dependencies>
</project>"""
        
        pom_file = self.project_path / "pom.xml"
        pom_file.write_text(pom_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "testng" in info["frameworks"]
        assert info["primary_framework"] == "testng"
    
    def test_detect_gradle_junit(self):
        """测试检测Gradle项目中的JUnit"""
        gradle_content = """plugins {
    id 'java'
}

dependencies {
    testImplementation 'junit:junit:4.13.2'
    testImplementation 'org.mockito:mockito-core:5.3.1'
}"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "junit" in info["frameworks"]
        assert "mockito" in info["frameworks"]
        assert info["primary_framework"] == "junit"
    
    def test_detect_source_junit(self):
        """测试从源代码中检测JUnit"""
        test_dir = self.project_path / "src/test/java/com/example"
        test_dir.mkdir(parents=True, exist_ok=True)
        
        test_file = test_dir / "ExampleTest.java"
        test_content = """package com.example;

import org.junit.Test;
import static org.junit.Assert.*;

public class ExampleTest {
    @Test
    public void testSomething() {
        assertTrue(true);
    }
}"""
        
        test_file.write_text(test_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "junit" in info["frameworks"]
        assert info["primary_framework"] == "junit"
    
    def test_detect_source_testng(self):
        """测试从源代码中检测TestNG"""
        test_dir = self.project_path / "src/test/java/com/example"
        test_dir.mkdir(parents=True, exist_ok=True)
        
        test_file = test_dir / "ExampleTest.java"
        test_content = """package com.example;

import org.testng.annotations.Test;
import static org.testng.Assert.*;

public class ExampleTest {
    @Test
    public void testSomething() {
        assertTrue(true);
    }
}"""
        
        test_file.write_text(test_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        info = detector.get_framework_info()
        
        assert "testng" in info["frameworks"]
        assert info["primary_framework"] == "testng"
    
    def test_generate_junit_command_maven(self):
        """测试生成Maven项目的JUnit测试命令"""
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
        
        detector = JavaTestFrameworkDetector(self.project_path)
        
        cmd = detector.generate_test_command()
        assert "mvn test" in cmd
        
        cmd_with_class = detector.generate_test_command("com.example.TestClass")
        assert "mvn test" in cmd_with_class
        assert "-Dtest=com.example.TestClass" in cmd_with_class
        
        cmd_with_method = detector.generate_test_command("com.example.TestClass", "testMethod")
        assert "mvn test" in cmd_with_method
        assert "-Dtest=com.example.TestClass#testMethod" in cmd_with_method
    
    def test_generate_junit_command_gradle(self):
        """测试生成Gradle项目的JUnit测试命令"""
        gradle_content = """plugins {
    id 'java'
}"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        detector = JavaTestFrameworkDetector(self.project_path)
        
        cmd = detector.generate_test_command()
        assert "gradle test" in cmd
        
        cmd_with_class = detector.generate_test_command("com.example.TestClass")
        assert "gradle test" in cmd_with_class
        assert "--tests com.example.TestClass" in cmd_with_class
    
    def test_validate_test_configuration(self):
        """测试验证测试配置"""
        detector = JavaTestFrameworkDetector(self.project_path)
        validation = detector.validate_test_configuration()
        
        assert "valid" in validation
        assert "has_test_framework" in validation
        assert "errors" in validation
        assert "warnings" in validation


class TestTestFrameworkConfigurator:
    """TestFrameworkConfigurator测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-java-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_configure_for_junit_maven(self):
        """测试为Maven项目配置JUnit"""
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
        
        configurator = TestFrameworkConfigurator(self.project_path)
        
        success = configurator.configure_for_junit("5")
        assert success is True
        
        updated_content = pom_file.read_text()
        assert "org.junit.jupiter" in updated_content
        assert "junit-jupiter" in updated_content
    
    def test_configure_for_junit_gradle(self):
        """测试为Gradle项目配置JUnit"""
        gradle_content = """plugins {
    id 'java'
}

repositories {
    mavenCentral()
}"""
        
        gradle_file = self.project_path / "build.gradle"
        gradle_file.write_text(gradle_content)
        
        configurator = TestFrameworkConfigurator(self.project_path)
        
        success = configurator.configure_for_junit("5")
        assert success is True
        
        updated_content = gradle_file.read_text()
        assert "org.junit.jupiter:junit-jupiter" in updated_content
        assert "useJUnitPlatform()" in updated_content
    
    def test_create_test_structure(self):
        """测试创建测试目录结构"""
        configurator = TestFrameworkConfigurator(self.project_path)
        
        success = configurator.create_test_structure()
        assert success is True
        
        test_dir = self.project_path / "src/test/java"
        assert test_dir.exists()
        
        resources_dir = self.project_path / "src/test/resources"
        assert resources_dir.exists()
    
    def test_get_configuration_report(self):
        """测试获取配置报告"""
        configurator = TestFrameworkConfigurator(self.project_path)
        
        report = configurator.get_configuration_report()
        
        assert "project_path" in report
        assert "detected_frameworks" in report
        assert "primary_framework" in report
        assert "validation" in report
        assert "recommendations" in report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
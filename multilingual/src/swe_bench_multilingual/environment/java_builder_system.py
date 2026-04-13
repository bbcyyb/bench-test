import subprocess
import tempfile
import shutil
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
import time

from ..core.logging import logger
from ..core.exceptions import BuildError
from ..core.config import config
from .maven_detector import MavenProjectDetector
from .gradle_detector import GradleProjectDetector


class JavaBuildSystem:
    """Java依赖安装和构建系统"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.maven_detector = MavenProjectDetector(project_path)
        self.gradle_detector = GradleProjectDetector(project_path)
        self.build_type = self._detect_build_type()
        
        # 构建缓存目录
        self.cache_dir = Path(config.cache.repo_cache_path) / "build_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _detect_build_type(self) -> str:
        """检测项目构建类型"""
        if self.maven_detector.detect():
            return "maven"
        elif self.gradle_detector.detect():
            return "gradle"
        else:
            return "unknown"
    
    def get_project_info(self) -> Dict[str, Any]:
        """获取项目信息"""
        info = {
            "path": str(self.project_path),
            "build_type": self.build_type,
            "java_version": None,
            "dependencies": [],
            "build_commands": []
        }
        
        if self.build_type == "maven":
            maven_info = self.maven_detector.get_project_info()
            info.update({
                "java_version": self.maven_detector.get_java_version(),
                "dependencies": maven_info.get("dependencies", []),
                "build_commands": [
                    self.maven_detector.generate_build_command(),
                    self.maven_detector.generate_test_command()
                ],
                "maven_info": maven_info
            })
        elif self.build_type == "gradle":
            gradle_info = self.gradle_detector.get_project_info()
            info.update({
                "java_version": self.gradle_detector.get_java_version(),
                "dependencies": self._extract_gradle_dependencies(gradle_info),
                "build_commands": [
                    self.gradle_detector.generate_build_command(),
                    self.gradle_detector.generate_test_command()
                ],
                "gradle_info": gradle_info
            })
        
        return info
    
    def _extract_gradle_dependencies(self, gradle_info: Dict[str, Any]) -> List[Dict[str, str]]:
        """从Gradle信息中提取依赖列表"""
        dependencies = []
        deps_dict = gradle_info.get("dependencies", {})
        
        for config_name, deps in deps_dict.items():
            for dep in deps:
                dep_info = {
                    "configuration": config_name,
                    "group": dep.get("group"),
                    "artifact": dep.get("artifact"),
                    "version": dep.get("version"),
                    "scope": self._map_gradle_scope(config_name)
                }
                dependencies.append(dep_info)
        
        return dependencies
    
    def _map_gradle_scope(self, config_name: str) -> str:
        """映射Gradle配置到Maven作用域"""
        scope_map = {
            "implementation": "compile",
            "compileOnly": "provided",
            "runtimeOnly": "runtime",
            "testImplementation": "test",
            "testCompileOnly": "test",
            "testRuntimeOnly": "test",
            "annotationProcessor": "compile",
            "api": "compile"
        }
        return scope_map.get(config_name, "compile")
    
    def install_dependencies(self, force: bool = False, offline: bool = False) -> bool:
        """安装项目依赖"""
        logger.info(f"安装 {self.build_type} 项目依赖: {self.project_path}")
        
        if self.build_type == "unknown":
            raise BuildError("无法识别的项目类型，无法安装依赖")
        
        # 检查缓存
        cache_key = self._get_cache_key("dependencies")
        cache_file = self.cache_dir / f"{cache_key}.done"
        
        if cache_file.exists() and not force:
            logger.info(f"依赖已缓存，跳过安装: {cache_key}")
            return True
        
        try:
            if self.build_type == "maven":
                success = self._install_maven_dependencies(offline)
            else:  # gradle
                success = self._install_gradle_dependencies(offline)
            
            if success:
                # 更新缓存
                cache_file.touch()
                logger.info(f"依赖安装完成并缓存: {cache_key}")
            else:
                logger.warning(f"依赖安装可能未完全成功: {self.project_path}")
            
            return success
            
        except Exception as e:
            raise BuildError(f"安装依赖失败: {e}")
    
    def _install_maven_dependencies(self, offline: bool = False) -> bool:
        """安装Maven依赖"""
        logger.info("安装Maven依赖")
        
        # 生成Maven命令
        goals = ["dependency:resolve"]
        options = {
            "skipTests": True,
            "quiet": True,
            "batch-mode": True
        }
        
        if offline:
            options["offline"] = True
        
        cmd = self.maven_detector.generate_build_command(goals, options)
        
        # 在项目目录中执行
        result = self._execute_command(cmd, self.project_path)
        
        if result["returncode"] == 0:
            logger.info("Maven依赖安装成功")
            return True
        else:
            logger.error(f"Maven依赖安装失败: {result['stderr']}")
            
            # 尝试使用更简单的命令
            logger.info("尝试使用 compile 目标安装依赖")
            simple_cmd = self.maven_detector.generate_build_command(["compile"], options)
            simple_result = self._execute_command(simple_cmd, self.project_path)
            
            return simple_result["returncode"] == 0
    
    def _install_gradle_dependencies(self, offline: bool = False) -> bool:
        """安装Gradle依赖"""
        logger.info("安装Gradle依赖")
        
        # 生成Gradle命令
        tasks = ["dependencies"]
        options = {
            "quiet": True,
            "no-daemon": True,
            "offline": offline,
            "info": True  # 显示详细信息
        }
        
        cmd = self.gradle_detector.generate_build_command(tasks, options)
        
        # 在项目目录中执行
        result = self._execute_command(cmd, self.project_path)
        
        if result["returncode"] == 0:
            logger.info("Gradle依赖安装成功")
            return True
        else:
            logger.error(f"Gradle依赖安装失败: {result['stderr']}")
            
            # 尝试使用 dependencies 任务
            logger.info("尝试使用 dependencies 任务")
            deps_cmd = self.gradle_detector.generate_build_command(["dependencies"], {"quiet": True})
            deps_result = self._execute_command(deps_cmd, self.project_path)
            
            return deps_result["returncode"] == 0
    
    def build_project(self, clean: bool = True, skip_tests: bool = True) -> Dict[str, Any]:
        """构建项目"""
        logger.info(f"构建 {self.build_type} 项目: {self.project_path}")
        
        if self.build_type == "unknown":
            raise BuildError("无法识别的项目类型，无法构建")
        
        # 检查缓存
        cache_key = self._get_cache_key("build")
        cache_file = self.cache_dir / f"{cache_key}.done"
        
        build_info = {
            "success": False,
            "build_type": self.build_type,
            "clean_build": clean,
            "tests_skipped": skip_tests,
            "output": "",
            "errors": "",
            "duration": 0,
            "artifacts": []
        }
        
        start_time = time.time()
        
        try:
            # 先安装依赖
            if not self.install_dependencies():
                logger.warning("依赖安装可能有问题，但继续构建")
            
            # 执行构建
            if self.build_type == "maven":
                result = self._build_maven_project(clean, skip_tests)
            else:  # gradle
                result = self._build_gradle_project(clean, skip_tests)
            
            build_info.update(result)
            build_info["duration"] = time.time() - start_time
            
            if build_info["success"]:
                # 更新缓存
                cache_file.touch()
                logger.info(f"构建成功并缓存: {cache_key}")
                
                # 收集构建产物
                build_info["artifacts"] = self._collect_build_artifacts()
            else:
                logger.error(f"构建失败: {build_info.get('errors', '未知错误')}")
            
            return build_info
            
        except Exception as e:
            build_info["errors"] = str(e)
            build_info["duration"] = time.time() - start_time
            logger.error(f"构建过程中发生异常: {e}")
            return build_info
    
    def _build_maven_project(self, clean: bool, skip_tests: bool) -> Dict[str, Any]:
        """构建Maven项目"""
        logger.info("执行Maven构建")
        
        # 构建目标
        goals = []
        if clean:
            goals.append("clean")
        goals.append("compile")
        
        if not skip_tests:
            goals.append("test")
        
        # 构建选项
        options = {
            "skipTests": skip_tests,
            "quiet": True,
            "batch-mode": True,
            "failAtEnd": True  # 所有模块构建完成后再失败
        }
        
        cmd = self.maven_detector.generate_build_command(goals, options)
        
        # 执行构建
        result = self._execute_command(cmd, self.project_path, timeout=config.evaluation.timeout_seconds)
        
        return {
            "success": result["returncode"] == 0,
            "output": result["stdout"],
            "errors": result["stderr"],
            "command": cmd
        }
    
    def _build_gradle_project(self, clean: bool, skip_tests: bool) -> Dict[str, Any]:
        """构建Gradle项目"""
        logger.info("执行Gradle构建")
        
        # 构建任务
        tasks = []
        if clean:
            tasks.append("clean")
        tasks.append("build")
        
        if skip_tests:
            tasks.append("-x test")  # 排除测试任务
        
        # 构建选项
        options = {
            "quiet": True,
            "no-daemon": True,
            "build-cache": True,
            "parallel": True,
            "continue": True  # 失败后继续
        }
        
        cmd = self.gradle_detector.generate_build_command(tasks, options)
        
        # 执行构建
        result = self._execute_command(cmd, self.project_path, timeout=config.evaluation.timeout_seconds)
        
        return {
            "success": result["returncode"] == 0,
            "output": result["stdout"],
            "errors": result["stderr"],
            "command": cmd
        }
    
    def _collect_build_artifacts(self) -> List[Dict[str, str]]:
        """收集构建产物"""
        artifacts = []
        
        # 查找常见的构建输出目录
        output_dirs = [
            self.project_path / "target",           # Maven
            self.project_path / "build",            # Gradle
            self.project_path / "out",              # 其他构建工具
            self.project_path / "dist",             # 分发目录
            self.project_path / "libs"              # 库目录
        ]
        
        for output_dir in output_dirs:
            if output_dir.exists():
                # 查找JAR文件
                for jar_file in output_dir.rglob("*.jar"):
                    if not jar_file.name.endswith("-sources.jar") and not jar_file.name.endswith("-javadoc.jar"):
                        artifacts.append({
                            "type": "jar",
                            "path": str(jar_file),
                            "name": jar_file.name,
                            "size": jar_file.stat().st_size
                        })
                
                # 查找WAR文件
                for war_file in output_dir.rglob("*.war"):
                    artifacts.append({
                        "type": "war",
                        "path": str(war_file),
                        "name": war_file.name,
                        "size": war_file.stat().st_size
                    })
        
        return artifacts
    
    def run_tests(self, test_class: str = None, test_method: str = None) -> Dict[str, Any]:
        """运行项目测试"""
        logger.info(f"运行 {self.build_type} 测试: {self.project_path}")
        
        if self.build_type == "unknown":
            raise BuildError("无法识别的项目类型，无法运行测试")
        
        test_info = {
            "success": False,
            "build_type": self.build_type,
            "test_class": test_class,
            "test_method": test_method,
            "output": "",
            "errors": "",
            "duration": 0,
            "test_count": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0
        }
        
        start_time = time.time()
        
        try:
            # 先构建项目（跳过测试）
            build_result = self.build_project(clean=False, skip_tests=True)
            if not build_result["success"]:
                test_info["errors"] = "构建失败，无法运行测试"
                test_info["duration"] = time.time() - start_time
                return test_info
            
            # 运行测试
            if self.build_type == "maven":
                result = self._run_maven_tests(test_class, test_method)
            else:  # gradle
                result = self._run_gradle_tests(test_class, test_method)
            
            test_info.update(result)
            test_info["duration"] = time.time() - start_time
            
            # 解析测试结果
            if self.build_type == "maven":
                test_info.update(self._parse_maven_test_results(test_info["output"]))
            else:  # gradle
                test_info.update(self._parse_gradle_test_results(test_info["output"]))
            
            return test_info
            
        except Exception as e:
            test_info["errors"] = str(e)
            test_info["duration"] = time.time() - start_time
            logger.error(f"运行测试过程中发生异常: {e}")
            return test_info
    
    def _run_maven_tests(self, test_class: str, test_method: str) -> Dict[str, Any]:
        """运行Maven测试"""
        logger.info("运行Maven测试")
        
        cmd = self.maven_detector.generate_test_command(test_class, test_method)
        
        # 执行测试
        result = self._execute_command(cmd, self.project_path, timeout=config.evaluation.timeout_seconds)
        
        return {
            "success": result["returncode"] == 0,
            "output": result["stdout"],
            "errors": result["stderr"],
            "command": cmd
        }
    
    def _run_gradle_tests(self, test_class: str, test_method: str) -> Dict[str, Any]:
        """运行Gradle测试"""
        logger.info("运行Gradle测试")
        
        cmd = self.gradle_detector.generate_test_command(test_class, test_method)
        
        # 执行测试
        result = self._execute_command(cmd, self.project_path, timeout=config.evaluation.timeout_seconds)
        
        return {
            "success": result["returncode"] == 0,
            "output": result["stdout"],
            "errors": result["stderr"],
            "command": cmd
        }
    
    def _parse_maven_test_results(self, output: str) -> Dict[str, int]:
        """解析Maven测试结果"""
        results = {
            "test_count": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0
        }
        
        # 查找测试统计信息
        import re
        
        # 匹配格式: Tests run: 10, Failures: 0, Errors: 0, Skipped: 0
        pattern = r"Tests run:\s*(\d+),\s*Failures:\s*(\d+),\s*Errors:\s*(\d+),\s*Skipped:\s*(\d+)"
        matches = re.findall(pattern, output)
        
        for match in matches:
            results["test_count"] += int(match[0])
            results["failed"] += int(match[1]) + int(match[2])  # Failures + Errors
            results["skipped"] += int(match[3])
        
        results["passed"] = results["test_count"] - results["failed"] - results["skipped"]
        
        return results
    
    def _parse_gradle_test_results(self, output: str) -> Dict[str, int]:
        """解析Gradle测试结果"""
        results = {
            "test_count": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0
        }
        
        # 查找测试统计信息
        import re
        
        # 匹配格式: 10 tests completed, 8 passed, 2 failed, 0 skipped
        pattern = r"(\d+)\s+tests?\s+completed,\s*(\d+)\s+passed,\s*(\d+)\s+failed,\s*(\d+)\s+skipped"
        matches = re.findall(pattern, output, re.IGNORECASE)
        
        for match in matches:
            results["test_count"] = int(match[0])
            results["passed"] = int(match[1])
            results["failed"] = int(match[2])
            results["skipped"] = int(match[3])
        
        return results
    
    def _get_cache_key(self, cache_type: str) -> str:
        """生成缓存键"""
        import hashlib
        
        # 基于项目路径和构建类型生成哈希
        key_data = f"{self.project_path}_{self.build_type}_{cache_type}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _execute_command(self, command: str, workdir: Path, timeout: int = None) -> Dict[str, Any]:
        """执行命令并返回结果"""
        logger.debug(f"执行命令: {command}")
        logger.debug(f"工作目录: {workdir}")
        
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
                cwd=workdir,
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
                "returncode": returncode,
                "stdout": stdout,
                "stderr": stderr,
                "duration": duration,
                "timeout": timeout
            }
            
            logger.debug(f"命令执行完成，返回码: {returncode}, 耗时: {duration:.2f}s")
            
            if returncode != 0:
                logger.debug(f"命令错误输出: {stderr[:500]}")  # 只记录前500字符
            
            return result
            
        except Exception as e:
            logger.error(f"执行命令失败: {e}")
            return {
                "returncode": -1,
                "stdout": "",
                "stderr": str(e),
                "duration": 0,
                "timeout": timeout
            }
    
    def cleanup(self):
        """清理构建缓存和临时文件"""
        logger.info(f"清理构建系统: {self.project_path}")
        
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
                self.project_path / "target",
                self.project_path / "build",
                self.project_path / "out"
            ]
            
            for build_dir in build_dirs:
                if build_dir.exists():
                    shutil.rmtree(build_dir)
                    logger.info(f"清理构建目录: {build_dir}")
            
        except Exception as e:
            logger.warning(f"清理构建系统失败: {e}")
    
    def validate_environment(self) -> Dict[str, Any]:
        """验证构建环境"""
        validation = {
            "valid": False,
            "build_type": self.build_type,
            "java_available": False,
            "build_tool_available": False,
            "dependencies_resolved": False,
            "errors": [],
            "warnings": []
        }
        
        try:
            # 检查Java是否可用
            java_result = self._execute_command("java -version", self.project_path)
            if java_result["returncode"] == 0:
                validation["java_available"] = True
            else:
                validation["errors"].append("Java不可用")
            
            # 检查构建工具是否可用
            if self.build_type == "maven":
                maven_result = self._execute_command("mvn --version", self.project_path)
                if maven_result["returncode"] == 0:
                    validation["build_tool_available"] = True
                else:
                    validation["errors"].append("Maven不可用")
            elif self.build_type == "gradle":
                gradle_result = self._execute_command("gradle --version", self.project_path)
                if gradle_result["returncode"] == 0:
                    validation["build_tool_available"] = True
                else:
                    validation["errors"].append("Gradle不可用")
            else:
                validation["errors"].append("无法识别的构建类型")
            
            # 尝试解析依赖
            if self.build_type != "unknown":
                try:
                    info = self.get_project_info()
                    if info.get("dependencies"):
                        validation["dependencies_resolved"] = True
                    else:
                        validation["warnings"].append("未检测到依赖")
                except Exception as e:
                    validation["warnings"].append(f"依赖解析失败: {e}")
            
            # 如果没有错误，标记为有效
            if not validation["errors"]:
                validation["valid"] = True
            
            return validation
            
        except Exception as e:
            validation["errors"].append(f"环境验证失败: {e}")
            return validation
import time
import docker
from typing import Dict, Any, List, Optional
from pathlib import Path

from ..core.logging import logger
from ..core.exceptions import TestError, TimeoutError
from ..core.config import config
from ..environment.manager import EnvironmentManager


class TestExecutor:
    def __init__(self, language: str, timeout_seconds: Optional[int] = None):
        self.language = language
        self.timeout_seconds = timeout_seconds or config.evaluation.timeout_seconds
        self.environment_manager = EnvironmentManager(language)
        self.client = docker.from_env()
    
    def run_tests(self, repo_path: Path, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"在 {repo_path} 运行测试")
        
        try:
            container = self._create_test_container(repo_path)
            
            try:
                container.start()
                
                test_results = {
                    "tests_run": 0,
                    "tests_passed": 0,
                    "tests_failed": 0,
                    "tests_skipped": 0,
                    "test_output": "",
                    "duration": 0
                }
                
                start_time = time.time()
                
                if self.language == "java":
                    results = self._run_java_tests(container, test_spec)
                elif self.language == "typescript":
                    results = self._run_typescript_tests(container, test_spec)
                else:
                    raise TestError(f"不支持的语言: {self.language}")
                
                test_results.update(results)
                test_results["duration"] = time.time() - start_time
                
                return test_results
            
            finally:
                self._cleanup_container(container)
        
        except Exception as e:
            raise TestError(f"运行测试失败: {e}")
    
    def _create_test_container(self, repo_path: Path) -> docker.models.containers.Container:
        try:
            container = self.environment_manager.create_container(
                volumes={
                    str(repo_path): {
                        "bind": "/workspace",
                        "mode": "rw"
                    }
                },
                working_dir="/workspace"
            )
            
            return container
        
        except Exception as e:
            raise TestError(f"创建测试容器失败: {e}")
    
    def _run_java_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        try:
            build_system = self._detect_java_build_system(container)
            logger.info(f"检测到Java构建系统: {build_system}")
            
            if build_system == "maven":
                return self._run_maven_tests(container, test_spec)
            elif build_system == "gradle":
                return self._run_gradle_tests(container, test_spec)
            else:
                return self._run_generic_java_tests(container, test_spec)
        
        except Exception as e:
            raise TestError(f"运行Java测试失败: {e}")
    
    def _run_typescript_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        try:
            package_manager = self._detect_typescript_package_manager(container)
            logger.info(f"检测到TypeScript包管理器: {package_manager}")
            
            test_framework = self._detect_typescript_test_framework(container)
            logger.info(f"检测到TypeScript测试框架: {test_framework}")
            
            if test_framework == "jest":
                return self._run_jest_tests(container, test_spec)
            elif test_framework == "mocha":
                return self._run_mocha_tests(container, test_spec)
            elif test_framework == "vitest":
                return self._run_vitest_tests(container, test_spec)
            else:
                return self._run_generic_typescript_tests(container, test_spec)
        
        except Exception as e:
            raise TestError(f"运行TypeScript测试失败: {e}")
    
    def _detect_java_build_system(self, container) -> str:
        exit_code, output = container.exec_run(
            "test -f pom.xml && echo maven || (test -f build.gradle && echo gradle || echo unknown)",
            workdir="/workspace"
        )
        
        return output.decode("utf-8").strip()
    
    def _detect_typescript_package_manager(self, container) -> str:
        exit_code, output = container.exec_run(
            "test -f yarn.lock && echo yarn || (test -f pnpm-lock.yaml && echo pnpm || echo npm)",
            workdir="/workspace"
        )
        
        return output.decode("utf-8").strip()
    
    def _detect_typescript_test_framework(self, container) -> str:
        exit_code, output = container.exec_run(
            "test -f jest.config.js && echo jest || "
            "(test -f mocha.opts && echo mocha || "
            "(test -f vitest.config.ts && echo vitest || echo unknown))",
            workdir="/workspace"
        )
        
        return output.decode("utf-8").strip()
    
    def _run_maven_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        exit_code, output = container.exec_run(
            "mvn test",
            workdir="/workspace",
            environment={"MAVEN_OPTS": "-Xmx2g"}
        )
        
        return self._parse_maven_test_results(output.decode("utf-8"))
    
    def _run_gradle_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        exit_code, output = container.exec_run(
            "./gradlew test",
            workdir="/workspace"
        )
        
        return self._parse_gradle_test_results(output.decode("utf-8"))
    
    def _run_jest_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        exit_code, output = container.exec_run(
            "npm test -- --passWithNoTests",
            workdir="/workspace"
        )
        
        return self._parse_jest_test_results(output.decode("utf-8"))
    
    def _parse_maven_test_results(self, output: str) -> Dict[str, Any]:
        import re
        
        tests_run = 0
        tests_failed = 0
        tests_skipped = 0
        
        run_match = re.search(r"Tests run: (\d+)", output)
        if run_match:
            tests_run = int(run_match.group(1))
        
        failed_match = re.search(r"Failures: (\d+)", output)
        if failed_match:
            tests_failed = int(failed_match.group(1))
        
        skipped_match = re.search(r"Skipped: (\d+)", output)
        if skipped_match:
            tests_skipped = int(skipped_match.group(1))
        
        tests_passed = tests_run - tests_failed - tests_skipped
        
        return {
            "tests_run": tests_run,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "tests_skipped": tests_skipped,
            "test_output": output[-5000:],
            "build_system": "maven"
        }
    
    def _parse_gradle_test_results(self, output: str) -> Dict[str, Any]:
        import re
        
        tests_run = 0
        tests_failed = 0
        
        run_match = re.search(r"(\d+) tests completed", output)
        if run_match:
            tests_run = int(run_match.group(1))
        
        failed_match = re.search(r"(\d+) tests failed", output)
        if failed_match:
            tests_failed = int(failed_match.group(1))
        
        tests_passed = tests_run - tests_failed
        
        return {
            "tests_run": tests_run,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "tests_skipped": 0,
            "test_output": output[-5000:],
            "build_system": "gradle"
        }
    
    def _parse_jest_test_results(self, output: str) -> Dict[str, Any]:
        import re
        
        tests_run = 0
        tests_passed = 0
        tests_failed = 0
        
        run_match = re.search(r"Tests:\s+(\d+) (?:passed|failed|total)", output)
        if run_match:
            tests_run = int(run_match.group(1))
        
        passed_match = re.search(r"(\d+) passed", output)
        if passed_match:
            tests_passed = int(passed_match.group(1))
        
        failed_match = re.search(r"(\d+) failed", output)
        if failed_match:
            tests_failed = int(failed_match.group(1))
        
        return {
            "tests_run": tests_run,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "tests_skipped": 0,
            "test_output": output[-5000:],
            "test_framework": "jest"
        }
    
    def _run_generic_java_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "tests_skipped": 0,
            "test_output": "未检测到支持的构建系统",
            "build_system": "unknown"
        }
    
    def _run_generic_typescript_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "tests_skipped": 0,
            "test_output": "未检测到支持的测试框架",
            "test_framework": "unknown"
        }
    
    def _run_mocha_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        exit_code, output = container.exec_run(
            "npm test",
            workdir="/workspace"
        )
        
        return self._parse_mocha_test_results(output.decode("utf-8"))
    
    def _run_vitest_tests(self, container, test_spec: Dict[str, Any]) -> Dict[str, Any]:
        exit_code, output = container.exec_run(
            "npx vitest run",
            workdir="/workspace"
        )
        
        return self._parse_vitest_test_results(output.decode("utf-8"))
    
    def _parse_mocha_test_results(self, output: str) -> Dict[str, Any]:
        import re
        
        tests_passed = 0
        tests_failed = 0
        
        passed_match = re.search(r"(\d+) passing", output)
        if passed_match:
            tests_passed = int(passed_match.group(1))
        
        failed_match = re.search(r"(\d+) failing", output)
        if failed_match:
            tests_failed = int(failed_match.group(1))
        
        tests_run = tests_passed + tests_failed
        
        return {
            "tests_run": tests_run,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "tests_skipped": 0,
            "test_output": output[-5000:],
            "test_framework": "mocha"
        }
    
    def _parse_vitest_test_results(self, output: str) -> Dict[str, Any]:
        import re
        
        tests_passed = 0
        tests_failed = 0
        
        passed_match = re.search(r"✓ (\d+) passed", output)
        if passed_match:
            tests_passed = int(passed_match.group(1))
        
        failed_match = re.search(r"× (\d+) failed", output)
        if failed_match:
            tests_failed = int(failed_match.group(1))
        
        tests_run = tests_passed + tests_failed
        
        return {
            "tests_run": tests_run,
            "tests_passed": tests_passed,
            "tests_failed": tests_failed,
            "tests_skipped": 0,
            "test_output": output[-5000:],
            "test_framework": "vitest"
        }
    
    def _cleanup_container(self, container):
        try:
            container.stop(timeout=5)
            container.remove(force=True)
        except Exception as e:
            logger.warning(f"清理容器失败: {e}")
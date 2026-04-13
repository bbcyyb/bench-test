"""Java环境管理模块测试"""

import pytest
from pathlib import Path
import tempfile
import shutil
from unittest.mock import Mock, patch, MagicMock

from src.swe_bench_multilingual.environment.java_environment_manager import (
    JavaEnvironmentManager,
    JavaEnvironmentCleaner
)


class TestJavaEnvironmentManager:
    """JavaEnvironmentManager测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-java-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    @patch('docker.from_env')
    def test_init_docker_client_success(self, mock_from_env):
        """测试初始化Docker客户端成功"""
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_from_env.return_value = mock_client
        
        manager = JavaEnvironmentManager()
        
        assert manager.docker_client is not None
        mock_from_env.assert_called_once()
        mock_client.ping.assert_called_once()
    
    @patch('docker.from_env')
    def test_init_docker_client_failure(self, mock_from_env):
        """测试初始化Docker客户端失败"""
        mock_from_env.side_effect = Exception("Docker not available")
        
        manager = JavaEnvironmentManager()
        
        assert manager.docker_client is None
    
    @patch('docker.from_env')
    def test_create_temp_directory(self, mock_from_env):
        """测试创建临时目录"""
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_from_env.return_value = mock_client
        
        manager = JavaEnvironmentManager()
        
        temp_dir = manager.create_temp_directory()
        
        assert temp_dir.exists()
        assert temp_dir in manager.temp_dirs
        
        # 清理
        shutil.rmtree(temp_dir)
    
    def test_cleanup_temp_directories(self):
        """测试清理临时目录"""
        manager = JavaEnvironmentManager()
        
        # 创建一些临时目录
        temp_dirs = []
        for i in range(3):
            temp_dir = Path(tempfile.mkdtemp(prefix=f"test_temp_{i}_"))
            manager.temp_dirs.append(temp_dir)
            temp_dirs.append(temp_dir)
        
        # 清理临时目录
        manager.cleanup_temp_directories()
        
        # 检查目录是否被删除
        for temp_dir in temp_dirs:
            assert not temp_dir.exists()
        
        assert len(manager.temp_dirs) == 0
    
    def test_cleanup_build_cache(self):
        """测试清理构建缓存"""
        manager = JavaEnvironmentManager()
        
        # 创建模拟的构建缓存目录
        cache_dirs = [
            self.project_path / "target",
            self.project_path / "build",
            self.project_path / ".gradle"
        ]
        
        for cache_dir in cache_dirs:
            cache_dir.mkdir(parents=True, exist_ok=True)
            test_file = cache_dir / "test.txt"
            test_file.write_text("test content")
        
        # 清理构建缓存
        manager.cleanup_build_cache(self.project_path, max_age_hours=0)
        
        # 检查目录是否被删除
        for cache_dir in cache_dirs:
            assert not cache_dir.exists()
    
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    @patch('psutil.disk_usage')
    @patch('psutil.net_io_counters')
    def test_check_system_resources(self, mock_net_io, mock_disk, mock_memory, mock_cpu):
        """测试检查系统资源"""
        # 模拟系统资源数据
        mock_cpu.return_value = 25.5
        mock_memory.return_value = Mock(
            total=8589934592,  # 8GB
            available=4294967296,  # 4GB
            percent=50.0,
            used=4294967296,
            free=4294967296
        )
        mock_disk.return_value = Mock(
            total=107374182400,  # 100GB
            used=53687091200,  # 50GB
            free=53687091200,
            percent=50.0
        )
        mock_net_io.return_value = Mock(
            bytes_sent=1024,
            bytes_recv=2048,
            packets_sent=10,
            packets_recv=20
        )
        
        manager = JavaEnvironmentManager()
        system_info = manager.check_system_resources()
        
        assert "cpu" in system_info
        assert "memory" in system_info
        assert "disk" in system_info
        assert "network" in system_info
        assert system_info["cpu"]["percent"] == 25.5
        assert system_info["memory"]["percent"] == 50.0
        assert system_info["disk"]["percent"] == 50.0
    
    def test_get_environment_status(self):
        """测试获取环境状态"""
        manager = JavaEnvironmentManager()
        
        status = manager.get_environment_status()
        
        assert "docker_available" in status
        assert "active_containers" in status
        assert "temp_dirs" in status
        assert "containers" in status
        assert "system_resources" in status
    
    @patch('docker.from_env')
    def test_validate_environment_with_docker(self, mock_from_env):
        """测试验证环境（有Docker）"""
        mock_client = Mock()
        mock_client.ping.return_value = True
        mock_client.info.return_value = {"ServerVersion": "20.10.0"}
        mock_from_env.return_value = mock_client
        
        manager = JavaEnvironmentManager()
        validation = manager.validate_environment()
        
        assert "valid" in validation
        assert "docker_available" in validation
        assert validation["docker_available"] is True
        assert validation["docker_version"] == "20.10.0"
    
    def test_validate_environment_without_docker(self):
        """测试验证环境（无Docker）"""
        manager = JavaEnvironmentManager()
        manager.docker_client = None
        
        validation = manager.validate_environment()
        
        assert validation["docker_available"] is False
        assert "errors" in validation
        assert len(validation["errors"]) > 0


class TestJavaEnvironmentCleaner:
    """JavaEnvironmentCleaner测试类"""
    
    def setup_method(self):
        """测试设置"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_path = self.test_dir / "test-java-project"
        self.project_path.mkdir(parents=True, exist_ok=True)
        
    def teardown_method(self):
        """测试清理"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)
    
    def test_cleanup_build_output(self):
        """测试清理构建输出"""
        cleaner = JavaEnvironmentCleaner(self.project_path)
        
        # 创建模拟的构建输出目录
        build_dirs = [
            self.project_path / "target",
            self.project_path / "build",
            self.project_path / "out"
        ]
        
        for build_dir in build_dirs:
            build_dir.mkdir(parents=True, exist_ok=True)
            test_file = build_dir / "test.txt"
            test_file.write_text("test content")
        
        # 清理构建输出
        cleaner._cleanup_build_output()
        
        # 检查目录是否被删除
        for build_dir in build_dirs:
            assert not build_dir.exists()
    
    def test_cleanup_dependency_cache(self):
        """测试清理依赖缓存"""
        cleaner = JavaEnvironmentCleaner(self.project_path)
        
        # 创建模拟的依赖缓存目录
        cache_dirs = [
            self.project_path / ".gradle",
            self.project_path / ".m2",
            self.project_path / "node_modules"
        ]
        
        for cache_dir in cache_dirs:
            cache_dir.mkdir(parents=True, exist_ok=True)
            test_file = cache_dir / "test.txt"
            test_file.write_text("test content")
        
        # 清理依赖缓存
        cleaner._cleanup_dependency_cache()
        
        # 检查目录是否被删除
        for cache_dir in cache_dirs:
            assert not cache_dir.exists()
    
    def test_cleanup_temp_files(self):
        """测试清理临时文件"""
        cleaner = JavaEnvironmentCleaner(self.project_path)
        
        # 创建模拟的临时文件
        temp_files = [
            self.project_path / "temp.tmp",
            self.project_path / "backup.bak",
            self.project_path / "log.log"
        ]
        
        for temp_file in temp_files:
            temp_file.write_text("temp content")
        
        # 清理临时文件
        cleaner._cleanup_temp_files()
        
        # 检查文件是否被删除
        for temp_file in temp_files:
            assert not temp_file.exists()
    
    def test_get_cleanup_report(self):
        """测试获取清理报告"""
        cleaner = JavaEnvironmentCleaner(self.project_path)
        
        # 创建一些可清理的目录
        target_dir = self.project_path / "target"
        target_dir.mkdir(parents=True, exist_ok=True)
        (target_dir / "test.jar").write_text("jar content")
        
        build_dir = self.project_path / "build"
        build_dir.mkdir(parents=True, exist_ok=True)
        
        report = cleaner.get_cleanup_report()
        
        assert "project_path" in report
        assert "cleanup_time" in report
        assert "directories_cleaned" in report
        assert "files_cleaned" in report
        assert "docker_resources_cleaned" in report
        
        # 检查报告中的目录信息
        dir_names = [d["name"] for d in report["directories_cleaned"]]
        assert "target" in dir_names
        assert "build" in dir_names
    
    def test_get_directory_size(self):
        """测试获取目录大小"""
        cleaner = JavaEnvironmentCleaner(self.project_path)
        
        # 创建测试目录和文件
        test_dir = self.project_path / "test_dir"
        test_dir.mkdir(parents=True, exist_ok=True)
        
        # 创建一些文件
        file1 = test_dir / "file1.txt"
        file1.write_text("x" * 1000)  # 1000字节
        
        file2 = test_dir / "file2.txt"
        file2.write_text("y" * 2000)  # 2000字节
        
        subdir = test_dir / "subdir"
        subdir.mkdir(parents=True, exist_ok=True)
        file3 = subdir / "file3.txt"
        file3.write_text("z" * 1500)  # 1500字节
        
        # 计算目录大小
        size = cleaner._get_directory_size(test_dir)
        
        # 应该是 1000 + 2000 + 1500 = 4500 字节
        assert size == 4500
        
        # 清理
        shutil.rmtree(test_dir)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
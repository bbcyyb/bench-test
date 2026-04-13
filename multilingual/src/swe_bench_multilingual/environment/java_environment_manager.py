"""Java环境资源清理和容器管理模块

提供Java评估环境的资源管理和清理功能，包括：
- Docker容器生命周期管理
- 构建缓存清理
- 临时文件清理
- 资源使用监控
"""

import docker
import shutil
import tempfile
import time
import psutil
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path
from datetime import datetime, timedelta

from ..core.logging import logger
from ..core.exceptions import EnvironmentError
from ..core.config import config


class JavaEnvironmentManager:
    """Java环境管理器"""
    
    def __init__(self):
        self.docker_client = None
        self._init_docker_client()
        
        # 环境状态跟踪
        self.active_containers = {}
        self.temp_dirs = []
        self.resource_usage = {}
    
    def _init_docker_client(self):
        """初始化Docker客户端"""
        try:
            self.docker_client = docker.from_env()
            # 测试连接
            self.docker_client.ping()
            logger.info("Docker客户端初始化成功")
        except Exception as e:
            logger.warning(f"Docker客户端初始化失败: {e}")
            self.docker_client = None
    
    def create_container(self, 
                        image_name: str, 
                        container_name: str = None,
                        environment: Dict[str, str] = None,
                        volumes: Dict[str, Dict[str, str]] = None,
                        network_mode: str = "bridge",
                        memory_limit: str = "4g",
                        cpu_limit: float = 2.0) -> Optional[str]:
        """创建Docker容器"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            # 生成容器名称
            if not container_name:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                container_name = f"java_env_{timestamp}"
            
            # 准备容器配置
            container_config = {
                "image": image_name,
                "name": container_name,
                "detach": True,
                "tty": True,
                "stdin_open": True
            }
            
            # 添加环境变量
            if environment:
                container_config["environment"] = environment
            
            # 添加卷映射
            if volumes:
                container_config["volumes"] = volumes
            
            # 添加网络配置
            container_config["network_mode"] = network_mode
            
            # 添加资源限制
            container_config["mem_limit"] = memory_limit
            container_config["cpu_quota"] = int(cpu_limit * 100000)  # 转换为微秒
            
            # 创建容器
            container = self.docker_client.containers.create(**container_config)
            container_id = container.id
            
            # 记录活动容器
            self.active_containers[container_id] = {
                "name": container_name,
                "image": image_name,
                "created_at": datetime.now(),
                "status": "created"
            }
            
            logger.info(f"创建容器成功: {container_name} ({container_id})")
            return container_id
            
        except Exception as e:
            logger.error(f"创建容器失败: {e}")
            raise EnvironmentError(f"创建容器失败: {e}")
    
    def start_container(self, container_id: str) -> bool:
        """启动容器"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            container.start()
            
            # 更新状态
            if container_id in self.active_containers:
                self.active_containers[container_id]["status"] = "running"
                self.active_containers[container_id]["started_at"] = datetime.now()
            
            logger.info(f"启动容器成功: {container_id}")
            return True
            
        except Exception as e:
            logger.error(f"启动容器失败: {e}")
            return False
    
    def stop_container(self, container_id: str, timeout: int = 10) -> bool:
        """停止容器"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            container.stop(timeout=timeout)
            
            # 更新状态
            if container_id in self.active_containers:
                self.active_containers[container_id]["status"] = "stopped"
                self.active_containers[container_id]["stopped_at"] = datetime.now()
            
            logger.info(f"停止容器成功: {container_id}")
            return True
            
        except Exception as e:
            logger.error(f"停止容器失败: {e}")
            return False
    
    def remove_container(self, container_id: str, force: bool = False) -> bool:
        """移除容器"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            container.remove(force=force)
            
            # 从活动容器中移除
            if container_id in self.active_containers:
                del self.active_containers[container_id]
            
            logger.info(f"移除容器成功: {container_id}")
            return True
            
        except Exception as e:
            logger.error(f"移除容器失败: {e}")
            return False
    
    def execute_in_container(self, 
                           container_id: str, 
                           command: str,
                           workdir: str = "/workspace",
                           timeout: int = 300) -> Dict[str, Any]:
        """在容器中执行命令"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            
            # 准备执行配置
            exec_config = {
                "cmd": ["/bin/sh", "-c", command],
                "workdir": workdir,
                "detach": False
            }
            
            # 执行命令
            start_time = time.time()
            exec_result = container.exec_run(**exec_config)
            
            duration = time.time() - start_time
            
            result = {
                "exit_code": exec_result.exit_code,
                "output": exec_result.output.decode('utf-8') if exec_result.output else "",
                "duration": duration,
                "timeout": timeout,
                "timed_out": duration > timeout
            }
            
            logger.debug(f"在容器 {container_id} 中执行命令: {command}")
            logger.debug(f"执行结果: 退出码={result['exit_code']}, 耗时={duration:.2f}s")
            
            return result
            
        except Exception as e:
            logger.error(f"在容器中执行命令失败: {e}")
            return {
                "exit_code": -1,
                "output": "",
                "duration": 0,
                "timeout": timeout,
                "timed_out": False,
                "error": str(e)
            }
    
    def copy_to_container(self, 
                         container_id: str, 
                         source_path: Path,
                         dest_path: str) -> bool:
        """复制文件到容器"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            
            # 确保源路径存在
            source_path = Path(source_path)
            if not source_path.exists():
                logger.error(f"源路径不存在: {source_path}")
                return False
            
            # 创建tar归档
            import tarfile
            import io
            
            tar_stream = io.BytesIO()
            with tarfile.open(fileobj=tar_stream, mode='w') as tar:
                if source_path.is_file():
                    tar.add(source_path, arcname=source_path.name)
                else:
                    for item in source_path.rglob("*"):
                        arcname = item.relative_to(source_path)
                        tar.add(item, arcname=str(arcname))
            
            tar_stream.seek(0)
            
            # 复制到容器
            container.put_archive(dest_path, tar_stream)
            
            logger.info(f"复制文件到容器成功: {source_path} -> {container_id}:{dest_path}")
            return True
            
        except Exception as e:
            logger.error(f"复制文件到容器失败: {e}")
            return False
    
    def copy_from_container(self, 
                          container_id: str, 
                          source_path: str,
                          dest_path: Path) -> bool:
        """从容器复制文件"""
        if not self.docker_client:
            raise EnvironmentError("Docker客户端未初始化")
        
        try:
            container = self.docker_client.containers.get(container_id)
            
            # 从容器获取文件
            stream, stat = container.get_archive(source_path)
            
            # 保存到目标路径
            dest_path = Path(dest_path)
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            
            import tarfile
            import io
            
            # 读取tar流
            tar_data = b''.join([chunk for chunk in stream])
            tar_stream = io.BytesIO(tar_data)
            
            # 提取文件
            with tarfile.open(fileobj=tar_stream, mode='r') as tar:
                tar.extractall(path=dest_path.parent)
            
            logger.info(f"从容器复制文件成功: {container_id}:{source_path} -> {dest_path}")
            return True
            
        except Exception as e:
            logger.error(f"从容器复制文件失败: {e}")
            return False
    
    def create_temp_directory(self, prefix: str = "java_env_") -> Path:
        """创建临时目录"""
        try:
            temp_dir = Path(tempfile.mkdtemp(prefix=prefix))
            self.temp_dirs.append(temp_dir)
            logger.debug(f"创建临时目录: {temp_dir}")
            return temp_dir
        except Exception as e:
            logger.error(f"创建临时目录失败: {e}")
            raise EnvironmentError(f"创建临时目录失败: {e}")
    
    def cleanup_temp_directories(self):
        """清理临时目录"""
        cleaned_count = 0
        for temp_dir in self.temp_dirs[:]:  # 使用副本进行迭代
            try:
                if temp_dir.exists():
                    shutil.rmtree(temp_dir)
                    cleaned_count += 1
                    logger.debug(f"清理临时目录: {temp_dir}")
            except Exception as e:
                logger.warning(f"清理临时目录失败 {temp_dir}: {e}")
        
        self.temp_dirs.clear()
        logger.info(f"清理了 {cleaned_count} 个临时目录")
    
    def cleanup_build_cache(self, project_path: Path, max_age_hours: int = 24):
        """清理构建缓存"""
        try:
            project_path = Path(project_path)
            
            # 常见的构建缓存目录
            cache_dirs = [
                project_path / "target",
                project_path / "build",
                project_path / ".gradle",
                project_path / ".m2",
                project_path / "node_modules",
                project_path / "out",
                project_path / "dist"
            ]
            
            cleaned_count = 0
            for cache_dir in cache_dirs:
                if cache_dir.exists():
                    # 检查目录年龄
                    dir_age = datetime.now() - datetime.fromtimestamp(cache_dir.stat().st_mtime)
                    if dir_age > timedelta(hours=max_age_hours):
                        shutil.rmtree(cache_dir)
                        cleaned_count += 1
                        logger.info(f"清理构建缓存: {cache_dir}")
            
            logger.info(f"清理了 {cleaned_count} 个构建缓存目录")
            
        except Exception as e:
            logger.warning(f"清理构建缓存失败: {e}")
    
    def monitor_resource_usage(self, container_id: str) -> Dict[str, Any]:
        """监控容器资源使用情况"""
        if not self.docker_client:
            return {"error": "Docker客户端未初始化"}
        
        try:
            container = self.docker_client.containers.get(container_id)
            stats = container.stats(stream=False)
            
            # 解析统计信息
            cpu_stats = stats.get("cpu_stats", {})
            memory_stats = stats.get("memory_stats", {})
            network_stats = stats.get("networks", {})
            
            resource_info = {
                "container_id": container_id,
                "timestamp": datetime.now().isoformat(),
                "cpu_usage": {
                    "total_usage": cpu_stats.get("cpu_usage", {}).get("total_usage", 0),
                    "system_cpu_usage": cpu_stats.get("system_cpu_usage", 0),
                    "online_cpus": cpu_stats.get("online_cpus", 0)
                },
                "memory_usage": {
                    "usage": memory_stats.get("usage", 0),
                    "limit": memory_stats.get("limit", 0),
                    "max_usage": memory_stats.get("max_usage", 0)
                },
                "network_usage": {},
                "pids": stats.get("pids_stats", {}).get("current", 0)
            }
            
            # 计算网络使用
            for iface, net_data in network_stats.items():
                resource_info["network_usage"][iface] = {
                    "rx_bytes": net_data.get("rx_bytes", 0),
                    "tx_bytes": net_data.get("tx_bytes", 0)
                }
            
            # 记录资源使用
            self.resource_usage[container_id] = resource_info
            
            return resource_info
            
        except Exception as e:
            logger.warning(f"监控资源使用失败: {e}")
            return {"error": str(e)}
    
    def check_system_resources(self) -> Dict[str, Any]:
        """检查系统资源"""
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # 内存使用
            memory = psutil.virtual_memory()
            
            # 磁盘使用
            disk = psutil.disk_usage("/")
            
            # 网络IO
            net_io = psutil.net_io_counters()
            
            system_info = {
                "timestamp": datetime.now().isoformat(),
                "cpu": {
                    "percent": cpu_percent,
                    "count": psutil.cpu_count(),
                    "count_logical": psutil.cpu_count(logical=True)
                },
                "memory": {
                    "total": memory.total,
                    "available": memory.available,
                    "percent": memory.percent,
                    "used": memory.used,
                    "free": memory.free
                },
                "disk": {
                    "total": disk.total,
                    "used": disk.used,
                    "free": disk.free,
                    "percent": disk.percent
                },
                "network": {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv
                }
            }
            
            return system_info
            
        except Exception as e:
            logger.warning(f"检查系统资源失败: {e}")
            return {"error": str(e)}
    
    def cleanup_all(self, force: bool = False):
        """清理所有资源"""
        logger.info("开始清理所有资源")
        
        # 停止并移除所有活动容器
        container_ids = list(self.active_containers.keys())
        for container_id in container_ids:
            try:
                if force:
                    self.remove_container(container_id, force=True)
                else:
                    self.stop_container(container_id)
                    self.remove_container(container_id)
            except Exception as e:
                logger.warning(f"清理容器失败 {container_id}: {e}")
        
        # 清理临时目录
        self.cleanup_temp_directories()
        
        # 清理构建缓存
        cache_path = Path(config.cache.repo_cache_path)
        if cache_path.exists():
            self.cleanup_build_cache(cache_path)
        
        logger.info("资源清理完成")
    
    def get_environment_status(self) -> Dict[str, Any]:
        """获取环境状态"""
        status = {
            "docker_available": self.docker_client is not None,
            "active_containers": len(self.active_containers),
            "temp_dirs": len(self.temp_dirs),
            "containers": {},
            "system_resources": self.check_system_resources()
        }
        
        # 收集容器详细信息
        for container_id, container_info in self.active_containers.items():
            status["containers"][container_id] = {
                "name": container_info["name"],
                "image": container_info["image"],
                "status": container_info["status"],
                "created_at": container_info["created_at"].isoformat() if "created_at" in container_info else None,
                "age_seconds": (datetime.now() - container_info["created_at"]).total_seconds() if "created_at" in container_info else 0
            }
        
        return status
    
    def validate_environment(self) -> Dict[str, Any]:
        """验证环境"""
        validation = {
            "valid": False,
            "docker_available": False,
            "docker_version": None,
            "system_resources": {},
            "errors": [],
            "warnings": []
        }
        
        # 检查Docker
        if self.docker_client:
            try:
                docker_info = self.docker_client.info()
                validation["docker_available"] = True
                validation["docker_version"] = docker_info.get("ServerVersion")
            except Exception as e:
                validation["errors"].append(f"Docker连接失败: {e}")
        else:
            validation["errors"].append("Docker客户端未初始化")
        
        # 检查系统资源
        try:
            system_resources = self.check_system_resources()
            validation["system_resources"] = system_resources
            
            # 检查内存
            memory_percent = system_resources.get("memory", {}).get("percent", 0)
            if memory_percent > 90:
                validation["warnings"].append(f"内存使用率过高: {memory_percent}%")
            
            # 检查磁盘
            disk_percent = system_resources.get("disk", {}).get("percent", 0)
            if disk_percent > 90:
                validation["warnings"].append(f"磁盘使用率过高: {disk_percent}%")
                
        except Exception as e:
            validation["warnings"].append(f"检查系统资源失败: {e}")
        
        # 如果没有错误，标记为有效
        if not validation["errors"]:
            validation["valid"] = True
        
        return validation


class JavaEnvironmentCleaner:
    """Java环境清理器"""
    
    def __init__(self, project_path: Path):
        self.project_path = Path(project_path)
        self.manager = JavaEnvironmentManager()
    
    def cleanup_project(self, include_cache: bool = True, include_docker: bool = True):
        """清理项目环境"""
        logger.info(f"开始清理项目环境: {self.project_path}")
        
        # 清理构建输出
        self._cleanup_build_output()
        
        # 清理依赖缓存
        if include_cache:
            self._cleanup_dependency_cache()
        
        # 清理Docker资源
        if include_docker:
            self._cleanup_docker_resources()
        
        # 清理临时文件
        self._cleanup_temp_files()
        
        logger.info("项目环境清理完成")
    
    def _cleanup_build_output(self):
        """清理构建输出"""
        build_dirs = [
            self.project_path / "target",
            self.project_path / "build",
            self.project_path / "out",
            self.project_path / "dist",
            self.project_path / "libs"
        ]
        
        for build_dir in build_dirs:
            if build_dir.exists():
                try:
                    shutil.rmtree(build_dir)
                    logger.info(f"清理构建目录: {build_dir}")
                except Exception as e:
                    logger.warning(f"清理构建目录失败 {build_dir}: {e}")
    
    def _cleanup_dependency_cache(self):
        """清理依赖缓存"""
        cache_dirs = [
            self.project_path / ".gradle",
            self.project_path / ".m2",
            self.project_path / "node_modules"
        ]
        
        for cache_dir in cache_dirs:
            if cache_dir.exists():
                try:
                    shutil.rmtree(cache_dir)
                    logger.info(f"清理依赖缓存: {cache_dir}")
                except Exception as e:
                    logger.warning(f"清理依赖缓存失败 {cache_dir}: {e}")
    
    def _cleanup_docker_resources(self):
        """清理Docker资源"""
        try:
            # 清理未使用的Docker镜像
            self.manager.cleanup_all(force=False)
        except Exception as e:
            logger.warning(f"清理Docker资源失败: {e}")
    
    def _cleanup_temp_files(self):
        """清理临时文件"""
        temp_patterns = [
            "*.tmp",
            "*.temp",
            "*.log",
            "*.bak",
            "*.backup"
        ]
        
        for pattern in temp_patterns:
            for temp_file in self.project_path.rglob(pattern):
                try:
                    temp_file.unlink()
                    logger.debug(f"清理临时文件: {temp_file}")
                except Exception as e:
                    logger.debug(f"清理临时文件失败 {temp_file}: {e}")
    
    def get_cleanup_report(self) -> Dict[str, Any]:
        """获取清理报告"""
        report = {
            "project_path": str(self.project_path),
            "cleanup_time": datetime.now().isoformat(),
            "directories_cleaned": [],
            "files_cleaned": [],
            "docker_resources_cleaned": False,
            "errors": [],
            "warnings": []
        }
        
        # 检查可清理的目录
        check_dirs = [
            ("target", "构建输出目录"),
            ("build", "构建目录"),
            (".gradle", "Gradle缓存"),
            (".m2", "Maven本地仓库"),
            ("node_modules", "Node.js依赖")
        ]
        
        for dir_name, description in check_dirs:
            dir_path = self.project_path / dir_name
            if dir_path.exists():
                report["directories_cleaned"].append({
                    "name": dir_name,
                    "path": str(dir_path),
                    "description": description,
                    "size": self._get_directory_size(dir_path)
                })
        
        # 检查Docker状态
        try:
            env_status = self.manager.get_environment_status()
            report["docker_status"] = env_status
            report["docker_resources_cleaned"] = len(env_status.get("active_containers", {})) == 0
        except Exception as e:
            report["warnings"].append(f"获取Docker状态失败: {e}")
        
        return report
    
    def _get_directory_size(self, directory: Path) -> int:
        """获取目录大小"""
        try:
            total_size = 0
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            return total_size
        except Exception:
            return 0
import docker
from typing import Dict, Any, Optional, List
from pathlib import Path

from ..core.logging import logger
from ..core.exceptions import DockerError
from ..core.config import config


class EnvironmentManager:
    def __init__(self, language: str, build_custom: bool = False):
        self.language = language.lower()
        self.client = docker.from_env()
        self.build_custom = build_custom
        
        # 获取基础镜像配置
        self.base_images = config.docker.base_images.get(self.language, [])
        
        if not self.base_images:
            raise DockerError(f"不支持的语言: {language}")
        
        # 如果需要构建自定义镜像，更新镜像列表
        if build_custom and language == "java":
            self._setup_custom_images()
    
    def _setup_custom_images(self):
        """设置自定义Java镜像"""
        try:
            from .java_builder import JavaDockerBuilder
            
            builder = JavaDockerBuilder()
            
            # 构建所有Java版本的镜像
            logger.info("开始构建自定义Java镜像...")
            results = builder.build_all_versions(build_tools=["maven", "gradle"])
            
            # 更新基础镜像列表为自定义镜像
            custom_images = []
            for version in builder.list_available_versions():
                tag = f"swe-bench-java:{version}"
                if version in results and "失败" not in results[version]:
                    custom_images.append(tag)
                    logger.info(f"添加自定义镜像: {tag}")
                else:
                    # 如果自定义镜像构建失败，使用原始基础镜像
                    original_image = next((img for img in self.base_images if f":{version}" in img), None)
                    if original_image:
                        custom_images.append(original_image)
                        logger.warning(f"自定义镜像构建失败，使用原始镜像: {original_image}")
            
            if custom_images:
                self.base_images = custom_images
                logger.info(f"自定义镜像设置完成: {custom_images}")
            else:
                logger.warning("无可用自定义镜像，使用原始配置")
                
        except Exception as e:
            logger.error(f"设置自定义镜像失败: {e}")
            logger.warning("使用原始基础镜像配置")
    
    def setup_environment(self, force: bool = False, build_if_missing: bool = True):
        """设置评估环境
        
        Args:
            force: 强制重新拉取/构建镜像
            build_if_missing: 如果镜像不存在则构建（仅适用于自定义镜像）
        """
        logger.info(f"设置 {self.language} 环境")
        
        try:
            for image in self.base_images:
                if self.build_custom and build_if_missing:
                    # 对于自定义镜像，检查是否存在，不存在则构建
                    self._ensure_image(image, force)
                else:
                    # 对于预定义镜像，直接拉取
                    self._pull_image(image, force)
            
            self._verify_environment()
            logger.info(f"{self.language} 环境设置完成")
        
        except Exception as e:
            raise DockerError(f"环境设置失败: {e}")
    
    def _ensure_image(self, image: str, force: bool = False):
        """确保镜像存在，如果不存在则构建（仅适用于自定义镜像）"""
        try:
            # 检查是否是自定义镜像
            if image.startswith("swe-bench-"):
                try:
                    self.client.images.get(image)
                    if force:
                        logger.info(f"强制重建自定义镜像: {image}")
                        self._build_custom_image(image)
                    else:
                        logger.info(f"自定义镜像已存在: {image}")
                except docker.errors.ImageNotFound:
                    logger.info(f"构建自定义镜像: {image}")
                    self._build_custom_image(image)
            else:
                # 非自定义镜像，使用普通拉取
                self._pull_image(image, force)
                
        except Exception as e:
            raise DockerError(f"确保镜像存在失败 {image}: {e}")
    
    def _build_custom_image(self, image_tag: str):
        """构建自定义镜像"""
        try:
            # 解析镜像标签获取Java版本
            if image_tag.startswith("swe-bench-java:"):
                java_version = image_tag.split(":")[1]
                
                from .java_builder import JavaDockerBuilder
                builder = JavaDockerBuilder()
                
                builder.build_image(
                    java_version=java_version,
                    build_tools=["maven", "gradle"],
                    tag=image_tag
                )
            else:
                raise DockerError(f"不支持的自定义镜像类型: {image_tag}")
                
        except Exception as e:
            raise DockerError(f"构建自定义镜像失败 {image_tag}: {e}")
    
    def _pull_image(self, image: str, force: bool = False):
        try:
            if force:
                logger.info(f"强制拉取镜像: {image}")
                self.client.images.pull(image)
                return
            
            try:
                self.client.images.get(image)
                logger.info(f"镜像已存在: {image}")
            except docker.errors.ImageNotFound:
                logger.info(f"拉取镜像: {image}")
                self.client.images.pull(image)
        
        except Exception as e:
            raise DockerError(f"拉取镜像失败 {image}: {e}")
    
    def _verify_environment(self):
        logger.info(f"验证 {self.language} 环境")
        
        for image in self.base_images:
            try:
                self.client.images.get(image)
                logger.info(f"✓ 镜像验证通过: {image}")
            except docker.errors.ImageNotFound:
                raise DockerError(f"镜像不存在: {image}")
    
    def check_status(self) -> Dict[str, Any]:
        try:
            images = []
            for image in self.base_images:
                try:
                    img = self.client.images.get(image)
                    images.append({
                        "name": image,
                        "id": img.short_id,
                        "created": img.attrs["Created"]
                    })
                except docker.errors.ImageNotFound:
                    images.append({"name": image, "status": "missing"})
            
            ready = all("status" not in img for img in images)
            
            return {
                "ready": ready,
                "images": len([img for img in images if "status" not in img]),
                "total_images": len(self.base_images),
                "message": "就绪" if ready else f"缺少 {len([img for img in images if 'status' in img])} 个镜像"
            }
        
        except Exception as e:
            return {
                "ready": False,
                "images": 0,
                "total_images": len(self.base_images),
                "message": f"检查失败: {e}"
            }
    
    def clean_images(self):
        logger.info(f"清理 {self.language} Docker镜像")
        
        try:
            for image in self.base_images:
                try:
                    img = self.client.images.get(image)
                    self.client.images.remove(img.id, force=True)
                    logger.info(f"已删除镜像: {image}")
                except docker.errors.ImageNotFound:
                    logger.info(f"镜像不存在: {image}")
                except Exception as e:
                    logger.warning(f"删除镜像失败 {image}: {e}")
        
        except Exception as e:
            raise DockerError(f"清理镜像失败: {e}")
    
    def clean_containers(self):
        logger.info(f"清理 {self.language} Docker容器")
        
        try:
            containers = self.client.containers.list(all=True)
            
            for container in containers:
                if any(image in container.image.tags for image in self.base_images):
                    try:
                        container.remove(force=True)
                        logger.info(f"已删除容器: {container.name}")
                    except Exception as e:
                        logger.warning(f"删除容器失败 {container.name}: {e}")
        
        except Exception as e:
            raise DockerError(f"清理容器失败: {e}")
    
    def clean_cache(self):
        logger.info(f"清理 {self.language} 缓存")
        
        try:
            cache_dirs = [
                Path(config.cache.docker_images_path) / self.language,
                Path(config.cache.repo_cache_path) / self.language,
            ]
            
            for cache_dir in cache_dirs:
                if cache_dir.exists():
                    import shutil
                    shutil.rmtree(cache_dir)
                    logger.info(f"已清理缓存目录: {cache_dir}")
        
        except Exception as e:
            raise DockerError(f"清理缓存失败: {e}")
    
    def create_container(self, **kwargs) -> docker.models.containers.Container:
        try:
            image = self.base_images[0]
            
            container_config = {
                "image": image,
                "command": "bash",
                "stdin_open": True,
                "tty": True,
                "detach": True,
                "network_mode": config.docker.network_mode,
                "mem_limit": config.docker.memory_limit,
                "cpu_period": 100000,
                "cpu_quota": int(100000 * config.docker.cpu_limit),
                "user": config.security.container_user,
                "read_only": config.security.read_only,
                "security_opt": config.security.security_options,
                "cap_drop": config.security.capabilities_drop,
                "cap_add": config.security.capabilities_add,
            }
            
            container_config.update(kwargs)
            
            container = self.client.containers.create(**container_config)
            logger.info(f"创建容器: {container.id[:12]}")
            
            return container
        
        except Exception as e:
            raise DockerError(f"创建容器失败: {e}")
import docker
from typing import Dict, Any, List, Optional
from pathlib import Path
import tempfile
import shutil

from ..core.logging import logger
from ..core.exceptions import DockerError
from ..core.config import config


class JavaDockerBuilder:
    """Java Docker基础镜像构建器"""
    
    def __init__(self):
        self.client = docker.from_env()
        self.base_images = config.docker.base_images.get("java", [])
        
        if not self.base_images:
            raise DockerError("配置中未找到Java基础镜像")
    
    def build_image(
        self,
        java_version: str = "11",
        build_tools: List[str] = None,
        extra_packages: List[str] = None,
        tag: str = None
    ) -> str:
        """构建Java Docker镜像
        
        Args:
            java_version: Java版本 (8, 11, 17, 21)
            build_tools: 构建工具列表 (maven, gradle, ant)
            extra_packages: 额外系统包
            tag: 镜像标签
            
        Returns:
            构建的镜像ID
        """
        logger.info(f"构建Java {java_version} Docker镜像")
        
        # 设置默认值
        if build_tools is None:
            build_tools = ["maven", "gradle"]
        
        if extra_packages is None:
            extra_packages = ["git", "curl", "wget", "unzip"]
        
        if tag is None:
            tag = f"swe-bench-java:{java_version}"
        
        # 创建临时目录用于Dockerfile
        temp_dir = tempfile.mkdtemp(prefix="java-docker-")
        
        try:
            # 生成Dockerfile
            dockerfile_content = self._generate_dockerfile(
                java_version=java_version,
                build_tools=build_tools,
                extra_packages=extra_packages
            )
            
            dockerfile_path = Path(temp_dir) / "Dockerfile"
            dockerfile_path.write_text(dockerfile_content)
            
            logger.debug(f"Dockerfile内容:\n{dockerfile_content}")
            
            # 构建镜像
            logger.info(f"开始构建镜像: {tag}")
            
            build_args = {
                "JAVA_VERSION": java_version
            }
            
            image, build_logs = self.client.images.build(
                path=temp_dir,
                tag=tag,
                buildargs=build_args,
                rm=True,
                forcerm=True
            )
            
            # 记录构建日志
            for chunk in build_logs:
                if "stream" in chunk:
                    line = chunk["stream"].strip()
                    if line:
                        logger.debug(f"Docker构建: {line}")
            
            logger.info(f"镜像构建成功: {tag} ({image.id[:12]})")
            return image.id
            
        except docker.errors.BuildError as e:
            logger.error(f"Docker构建失败: {e}")
            for chunk in e.build_log:
                if "stream" in chunk:
                    line = chunk["stream"].strip()
                    if line:
                        logger.error(f"构建错误: {line}")
            raise DockerError(f"Java Docker镜像构建失败: {e}")
        except Exception as e:
            raise DockerError(f"构建Java Docker镜像失败: {e}")
        finally:
            # 清理临时目录
            if Path(temp_dir).exists():
                shutil.rmtree(temp_dir)
    
    def _generate_dockerfile(
        self,
        java_version: str,
        build_tools: List[str],
        extra_packages: List[str]
    ) -> str:
        """生成Dockerfile内容"""
        
        # 基础镜像
        base_image = f"openjdk:{java_version}-jdk"
        
        # 构建工具安装命令
        install_commands = []
        
        # 系统包
        if extra_packages:
            install_commands.append(
                f"RUN apt-get update && apt-get install -y {' '.join(extra_packages)} && rm -rf /var/lib/apt/lists/*"
            )
        
        # Maven
        if "maven" in build_tools:
            install_commands.extend([
                "RUN wget -q https://archive.apache.org/dist/maven/maven-3/3.9.9/binaries/apache-maven-3.9.9-bin.tar.gz -O /tmp/maven.tar.gz",
                "RUN tar -xzf /tmp/maven.tar.gz -C /opt",
                "RUN ln -s /opt/apache-maven-3.9.9 /opt/maven",
                "ENV MAVEN_HOME=/opt/maven",
                "ENV PATH=$MAVEN_HOME/bin:$PATH",
                "RUN rm /tmp/maven.tar.gz"
            ])
        
        # Gradle
        if "gradle" in build_tools:
            install_commands.extend([
                "RUN wget -q https://services.gradle.org/distributions/gradle-8.10.2-bin.zip -O /tmp/gradle.zip",
                "RUN unzip -d /opt /tmp/gradle.zip",
                "RUN ln -s /opt/gradle-8.10.2 /opt/gradle",
                "ENV GRADLE_HOME=/opt/gradle",
                "ENV PATH=$GRADLE_HOME/bin:$PATH",
                "RUN rm /tmp/gradle.zip"
            ])
        
        # Ant
        if "ant" in build_tools:
            install_commands.extend([
                "RUN wget -q https://archive.apache.org/dist/ant/binaries/apache-ant-1.10.14-bin.tar.gz -O /tmp/ant.tar.gz",
                "RUN tar -xzf /tmp/ant.tar.gz -C /opt",
                "RUN ln -s /opt/apache-ant-1.10.14 /opt/ant",
                "ENV ANT_HOME=/opt/ant",
                "ENV PATH=$ANT_HOME/bin:$PATH",
                "RUN rm /tmp/ant.tar.gz"
            ])
        
        # 工作目录和用户设置
        install_commands.extend([
            "RUN mkdir -p /workspace",
            "WORKDIR /workspace",
            "RUN useradd -m -u 1000 -s /bin/bash developer",
            "RUN chown -R developer:developer /workspace",
            "USER developer"
        ])
        
        # 组合Dockerfile
        dockerfile_lines = [
            f"FROM {base_image}",
            "LABEL maintainer=\"SWE-bench Multilingual\"",
            "LABEL description=\"Java development environment for SWE-bench\"",
            "",
            "# 设置环境变量",
            "ENV DEBIAN_FRONTEND=noninteractive",
            "ENV LANG=C.UTF-8",
            "ENV LC_ALL=C.UTF-8",
            ""
        ]
        
        dockerfile_lines.extend(install_commands)
        
        return "\n".join(dockerfile_lines)
    
    def list_available_versions(self) -> List[str]:
        """获取可用的Java版本"""
        return ["8", "11", "17", "21"]
    
    def list_built_images(self) -> List[Dict[str, Any]]:
        """列出已构建的Java镜像"""
        try:
            images = []
            
            for image in self.client.images.list():
                for tag in image.tags:
                    if tag.startswith("swe-bench-java:"):
                        images.append({
                            "tag": tag,
                            "id": image.id[:12],
                            "created": image.attrs["Created"],
                            "size": image.attrs["Size"]
                        })
            
            return images
            
        except Exception as e:
            logger.error(f"列出Java镜像失败: {e}")
            return []
    
    def test_image(self, image_tag: str) -> bool:
        """测试Java镜像是否正常工作"""
        try:
            logger.info(f"测试Java镜像: {image_tag}")
            
            # 运行简单测试命令
            container = self.client.containers.run(
                image=image_tag,
                command="java -version",
                remove=True,
                stdout=True,
                stderr=True
            )
            
            output = container.decode("utf-8") if isinstance(container, bytes) else container
            
            if "openjdk version" in output.lower():
                logger.info(f"Java镜像测试通过: {image_tag}")
                return True
            else:
                logger.warning(f"Java镜像测试失败，输出: {output}")
                return False
                
        except Exception as e:
            logger.error(f"测试Java镜像失败: {e}")
            return False
    
    def build_all_versions(self, build_tools: List[str] = None) -> Dict[str, str]:
        """构建所有Java版本的镜像"""
        versions = self.list_available_versions()
        results = {}
        
        for version in versions:
            try:
                tag = f"swe-bench-java:{version}"
                image_id = self.build_image(
                    java_version=version,
                    build_tools=build_tools,
                    tag=tag
                )
                results[version] = image_id
                logger.info(f"Java {version} 镜像构建成功: {tag}")
            except Exception as e:
                logger.error(f"Java {version} 镜像构建失败: {e}")
                results[version] = f"失败: {e}"
        
        return results
    
    def cleanup_old_images(self, keep_latest: int = 3):
        """清理旧的Java镜像，只保留最新的几个"""
        try:
            images = self.list_built_images()
            
            if len(images) <= keep_latest:
                logger.info(f"只有 {len(images)} 个镜像，无需清理")
                return
            
            # 按创建时间排序
            images.sort(key=lambda x: x["created"], reverse=True)
            
            # 删除旧的镜像
            for image in images[keep_latest:]:
                try:
                    self.client.images.remove(image["tag"], force=True)
                    logger.info(f"已删除旧镜像: {image['tag']}")
                except Exception as e:
                    logger.warning(f"删除镜像失败 {image['tag']}: {e}")
            
            logger.info(f"清理完成，保留了 {keep_latest} 个最新镜像")
            
        except Exception as e:
            logger.error(f"清理旧镜像失败: {e}")
    
    def verify_environment(self, java_version: str = "11") -> Dict[str, Any]:
        """验证Java开发环境"""
        results = {
            "java": False,
            "maven": False,
            "gradle": False,
            "ant": False,
            "git": False
        }
        
        tag = f"swe-bench-java:{java_version}"
        
        try:
            # 检查镜像是否存在
            try:
                self.client.images.get(tag)
                results["image_exists"] = True
            except docker.errors.ImageNotFound:
                results["image_exists"] = False
                return results
            
            # 测试Java
            if self._run_test_command(tag, "java -version"):
                results["java"] = True
            
            # 测试Maven
            if self._run_test_command(tag, "mvn --version"):
                results["maven"] = True
            
            # 测试Gradle
            if self._run_test_command(tag, "gradle --version"):
                results["gradle"] = True
            
            # 测试Ant
            if self._run_test_command(tag, "ant -version"):
                results["ant"] = True
            
            # 测试Git
            if self._run_test_command(tag, "git --version"):
                results["git"] = True
            
            return results
            
        except Exception as e:
            logger.error(f"验证Java环境失败: {e}")
            return results
    
    def _run_test_command(self, image_tag: str, command: str) -> bool:
        """在容器中运行测试命令"""
        try:
            container = self.client.containers.run(
                image=image_tag,
                command=command,
                remove=True,
                stdout=True,
                stderr=True,
                detach=False
            )
            
            output = container.decode("utf-8") if isinstance(container, bytes) else container
            return bool(output.strip())
            
        except Exception:
            return False
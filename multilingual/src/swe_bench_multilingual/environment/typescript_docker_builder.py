"""TypeScript Docker基础镜像构建器

支持不同Node.js版本的TypeScript评估环境Docker镜像构建。
"""

import docker
import tempfile
import shutil
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime

from ..core.logging import logger
from ..core.exceptions import DockerBuildError
from ..core.config import config


class TypeScriptDockerBuilder:
    """TypeScript Docker基础镜像构建器"""
    
    # 支持的Node.js版本
    SUPPORTED_NODE_VERSIONS = ["18", "20", "22"]
    
    # 基础镜像映射
    BASE_IMAGE_MAP = {
        "18": "node:18-alpine",
        "20": "node:20-alpine",
        "22": "node:22-alpine"
    }
    
    def __init__(self):
        self.docker_client = None
        self._init_docker_client()
        
        # 镜像缓存
        self.built_images = {}
    
    def _init_docker_client(self):
        """初始化Docker客户端"""
        try:
            self.docker_client = docker.from_env()
            self.docker_client.ping()
            logger.info("TypeScript Docker构建器初始化成功")
        except Exception as e:
            logger.error(f"初始化Docker客户端失败: {e}")
            raise DockerBuildError(f"初始化Docker客户端失败: {e}")
    
    def build_base_image(self, 
                        node_version: str = "18",
                        image_tag: str = None,
                        rebuild: bool = False) -> str:
        """构建TypeScript基础镜像"""
        if node_version not in self.SUPPORTED_NODE_VERSIONS:
            raise DockerBuildError(f"不支持的Node.js版本: {node_version}")
        
        # 生成镜像标签
        if not image_tag:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_tag = f"typescript-node{node_version}:{timestamp}"
        
        # 检查镜像是否已存在
        if not rebuild:
            existing_image = self._check_image_exists(image_tag)
            if existing_image:
                logger.info(f"镜像已存在: {image_tag}")
                return image_tag
        
        try:
            # 创建临时构建目录
            build_dir = self._create_build_directory(node_version)
            
            # 构建Docker镜像
            logger.info(f"开始构建TypeScript基础镜像: {image_tag}")
            image_id = self._build_docker_image(build_dir, image_tag)
            
            # 清理临时目录
            shutil.rmtree(build_dir)
            
            # 记录构建的镜像
            self.built_images[image_tag] = {
                "node_version": node_version,
                "image_id": image_id,
                "built_at": datetime.now(),
                "size": self._get_image_size(image_id)
            }
            
            logger.info(f"TypeScript基础镜像构建成功: {image_tag} ({image_id})")
            return image_tag
            
        except Exception as e:
            logger.error(f"构建TypeScript基础镜像失败: {e}")
            raise DockerBuildError(f"构建TypeScript基础镜像失败: {e}")
    
    def _create_build_directory(self, node_version: str) -> Path:
        """创建Docker构建目录"""
        build_dir = Path(tempfile.mkdtemp(prefix="typescript_docker_"))
        
        # 基础镜像
        base_image = self.BASE_IMAGE_MAP[node_version]
        
        # 创建Dockerfile
        dockerfile_content = self._generate_dockerfile(base_image, node_version)
        dockerfile_path = build_dir / "Dockerfile"
        dockerfile_path.write_text(dockerfile_content)
        
        # 创建安装脚本
        install_script = self._generate_install_script(node_version)
        install_script_path = build_dir / "install.sh"
        install_script_path.write_text(install_script)
        install_script_path.chmod(0o755)  # 添加执行权限
        
        # 创建环境配置
        env_config = self._generate_env_config(node_version)
        env_config_path = build_dir / "environment.json"
        env_config_path.write_text(env_config)
        
        logger.debug(f"创建Docker构建目录: {build_dir}")
        return build_dir
    
    def _generate_dockerfile(self, base_image: str, node_version: str) -> str:
        """生成Dockerfile"""
        return f"""# TypeScript评估环境 - Node.js {node_version}
FROM {base_image}

# 设置工作目录
WORKDIR /workspace

# 安装系统依赖
RUN apk add --no-cache \\
    git \\
    curl \\
    wget \\
    bash \\
    python3 \\
    py3-pip \\
    make \\
    g++ \\
    gcc

# 设置环境变量
ENV NODE_ENV=development
ENV PATH=/workspace/node_modules/.bin:$PATH

# 安装全局工具
RUN npm install -g \\
    typescript@^5.0.0 \\
    ts-node@^10.9.0 \\
    @types/node@^20.0.0 \\
    npm@latest \\
    yarn@latest \\
    pnpm@latest

# 复制安装脚本
COPY install.sh /usr/local/bin/install-typescript-tools
RUN chmod +x /usr/local/bin/install-typescript-tools

# 复制环境配置
COPY environment.json /etc/typescript-environment.json

# 创建非root用户
RUN addgroup -g 1000 typescript && \\
    adduser -u 1000 -G typescript -D typescript && \\
    chown -R typescript:typescript /workspace

# 切换到非root用户
USER typescript

# 设置默认命令
CMD ["/bin/bash"]
"""
    
    def _generate_install_script(self, node_version: str) -> str:
        """生成安装脚本"""
        return f"""#!/bin/bash
# TypeScript工具安装脚本 - Node.js {node_version}

set -e

echo "安装TypeScript开发工具..."

# 更新npm
npm install -g npm@latest

# 安装TypeScript相关工具
npm install -g \\
    typescript@^5.0.0 \\
    ts-node@^10.9.0 \\
    @types/node@^20.0.0 \\
    tsx@^4.0.0 \\
    tsc-watch@^6.0.0

# 安装测试框架
npm install -g \\
    jest@^29.0.0 \\
    @types/jest@^29.0.0 \\
    ts-jest@^29.0.0 \\
    mocha@^10.0.0 \\
    @types/mocha@^10.0.0 \\
    chai@^5.0.0 \\
    @types/chai@^5.0.0 \\
    vitest@^1.0.0 \\
    @vitest/ui@^1.0.0

# 安装代码质量工具
npm install -g \\
    eslint@^8.0.0 \\
    @typescript-eslint/parser@^6.0.0 \\
    @typescript-eslint/eslint-plugin@^6.0.0 \\
    prettier@^3.0.0 \\
    @types/prettier@^3.0.0

# 安装构建工具
npm install -g \\
    webpack@^5.0.0 \\
    @types/webpack@^5.0.0 \\
    rollup@^4.0.0 \\
    @rollup/plugin-typescript@^11.0.0 \\
    vite@^5.0.0

echo "TypeScript工具安装完成"
echo "Node.js版本: $(node --version)"
echo "npm版本: $(npm --version)"
echo "TypeScript版本: $(tsc --version)"
"""
    
    def _generate_env_config(self, node_version: str) -> str:
        """生成环境配置"""
        import json
        
        config = {
            "node_version": node_version,
            "environment": "typescript-evaluation",
            "tools": {
                "typescript": "^5.0.0",
                "ts-node": "^10.9.0",
                "jest": "^29.0.0",
                "mocha": "^10.0.0",
                "vitest": "^1.0.0",
                "eslint": "^8.0.0",
                "prettier": "^3.0.0"
            },
            "created_at": datetime.now().isoformat()
        }
        
        return json.dumps(config, indent=2)
    
    def _build_docker_image(self, build_dir: Path, image_tag: str) -> str:
        """构建Docker镜像"""
        try:
            # 构建镜像
            image, build_logs = self.docker_client.images.build(
                path=str(build_dir),
                tag=image_tag,
                rm=True,  # 构建成功后删除中间容器
                forcerm=True,  # 总是删除中间容器
                pull=True,  # 总是拉取最新基础镜像
                timeout=config.docker.build_timeout_seconds
            )
            
            # 记录构建日志
            for chunk in build_logs:
                if "stream" in chunk:
                    log_line = chunk["stream"].strip()
                    if log_line:
                        logger.debug(f"Docker构建: {log_line}")
            
            return image.id
            
        except docker.errors.BuildError as e:
            # 提取构建错误信息
            error_msg = str(e)
            for chunk in e.build_log:
                if "error" in chunk:
                    error_msg += f"\n{chunk['error']}"
            raise DockerBuildError(f"Docker构建失败: {error_msg}")
        except Exception as e:
            raise DockerBuildError(f"Docker构建异常: {e}")
    
    def _check_image_exists(self, image_tag: str) -> bool:
        """检查镜像是否已存在"""
        try:
            self.docker_client.images.get(image_tag)
            return True
        except docker.errors.ImageNotFound:
            return False
        except Exception as e:
            logger.warning(f"检查镜像存在性失败: {e}")
            return False
    
    def _get_image_size(self, image_id: str) -> int:
        """获取镜像大小（字节）"""
        try:
            image = self.docker_client.images.get(image_id)
            return image.attrs["Size"]
        except Exception as e:
            logger.warning(f"获取镜像大小失败: {e}")
            return 0
    
    def build_all_versions(self) -> Dict[str, str]:
        """构建所有支持的Node.js版本镜像"""
        results = {}
        
        for node_version in self.SUPPORTED_NODE_VERSIONS:
            try:
                image_tag = self.build_base_image(node_version)
                results[node_version] = image_tag
                logger.info(f"Node.js {node_version} 镜像构建成功: {image_tag}")
            except Exception as e:
                logger.error(f"构建Node.js {node_version} 镜像失败: {e}")
                results[node_version] = f"失败: {str(e)}"
        
        return results
    
    def pull_base_images(self) -> Dict[str, bool]:
        """拉取基础镜像"""
        results = {}
        
        for node_version, base_image in self.BASE_IMAGE_MAP.items():
            try:
                logger.info(f"拉取基础镜像: {base_image}")
                self.docker_client.images.pull(base_image)
                results[node_version] = True
                logger.info(f"基础镜像拉取成功: {base_image}")
            except Exception as e:
                logger.error(f"拉取基础镜像失败 {base_image}: {e}")
                results[node_version] = False
        
        return results
    
    def cleanup_images(self, keep_latest: int = 3) -> Dict[str, int]:
        """清理旧镜像"""
        if not self.docker_client:
            return {"error": "Docker客户端未初始化"}
        
        try:
            # 获取所有TypeScript镜像
            all_images = self.docker_client.images.list()
            typescript_images = []
            
            for image in all_images:
                tags = image.tags
                for tag in tags:
                    if "typescript-node" in tag:
                        typescript_images.append({
                            "id": image.id,
                            "tags": tags,
                            "created": image.attrs["Created"]
                        })
            
            # 按创建时间排序
            typescript_images.sort(key=lambda x: x["created"], reverse=True)
            
            # 保留最新的几个镜像
            images_to_keep = typescript_images[:keep_latest]
            images_to_remove = typescript_images[keep_latest:]
            
            # 删除旧镜像
            removed_count = 0
            for image_info in images_to_remove:
                try:
                    self.docker_client.images.remove(image_info["id"], force=True)
                    removed_count += 1
                    logger.info(f"删除旧镜像: {image_info['tags']}")
                except Exception as e:
                    logger.warning(f"删除镜像失败 {image_info['id']}: {e}")
            
            result = {
                "total_found": len(typescript_images),
                "kept": len(images_to_keep),
                "removed": removed_count,
                "kept_images": [img["tags"] for img in images_to_keep]
            }
            
            logger.info(f"镜像清理完成: 保留 {result['kept']} 个，删除 {result['removed']} 个")
            return result
            
        except Exception as e:
            logger.error(f"清理镜像失败: {e}")
            return {"error": str(e)}
    
    def get_image_info(self, image_tag: str) -> Dict[str, Any]:
        """获取镜像信息"""
        if not self.docker_client:
            return {"error": "Docker客户端未初始化"}
        
        try:
            image = self.docker_client.images.get(image_tag)
            
            info = {
                "id": image.id,
                "tags": image.tags,
                "created": image.attrs["Created"],
                "size": image.attrs["Size"],
                "architecture": image.attrs["Architecture"],
                "os": image.attrs["Os"],
                "labels": image.labels,
                "env": image.attrs["Config"]["Env"]
            }
            
            return info
            
        except docker.errors.ImageNotFound:
            return {"error": f"镜像未找到: {image_tag}"}
        except Exception as e:
            return {"error": f"获取镜像信息失败: {e}"}
    
    def validate_environment(self) -> Dict[str, Any]:
        """验证TypeScript环境"""
        validation = {
            "valid": False,
            "docker_available": False,
            "node_versions_available": {},
            "base_images_available": {},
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
        
        # 检查基础镜像
        if validation["docker_available"]:
            for node_version, base_image in self.BASE_IMAGE_MAP.items():
                try:
                    self.docker_client.images.get(base_image)
                    validation["base_images_available"][node_version] = True
                except docker.errors.ImageNotFound:
                    validation["base_images_available"][node_version] = False
                    validation["warnings"].append(f"基础镜像未找到: {base_image}")
                except Exception as e:
                    validation["base_images_available"][node_version] = False
                    validation["warnings"].append(f"检查基础镜像失败 {base_image}: {e}")
        
        # 检查Node.js版本支持
        validation["supported_versions"] = self.SUPPORTED_NODE_VERSIONS
        
        # 如果没有错误，标记为有效
        if not validation["errors"]:
            validation["valid"] = True
        
        return validation
    
    def get_builder_status(self) -> Dict[str, Any]:
        """获取构建器状态"""
        status = {
            "docker_available": self.docker_client is not None,
            "supported_node_versions": self.SUPPORTED_NODE_VERSIONS,
            "built_images_count": len(self.built_images),
            "built_images": list(self.built_images.keys()),
            "base_images": self.BASE_IMAGE_MAP,
            "validation": self.validate_environment()
        }
        
        return status
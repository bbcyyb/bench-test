import git
import shutil
from pathlib import Path
from typing import Optional
from ..core.logging import logger
from ..core.exceptions import GitError
from ..core.config import config
from ..core.utils import ensure_directory


class RepositoryManager:
    def __init__(self):
        self.cache_dir = Path(config.cache.repo_cache_path)
        ensure_directory(self.cache_dir)
    
    def clone_repository(self, repo_url: str, force_clone: bool = False) -> Path:
        logger.info(f"克隆仓库: {repo_url}")
        
        try:
            repo_name = self._extract_repo_name(repo_url)
            repo_path = self.cache_dir / repo_name
            
            if repo_path.exists() and not force_clone:
                logger.info(f"使用缓存仓库: {repo_path}")
                return repo_path
            
            if repo_path.exists():
                shutil.rmtree(repo_path)
            
            logger.info(f"克隆到: {repo_path}")
            
            git.Repo.clone_from(
                repo_url,
                repo_path,
                depth=config.github.clone_depth,
                recursive=config.github.clone_recursive
            )
            
            logger.info(f"仓库克隆完成: {repo_path}")
            return repo_path
        
        except Exception as e:
            raise GitError(f"克隆仓库失败 {repo_url}: {e}")
    
    def _extract_repo_name(self, repo_url: str) -> str:
        import re
        
        if repo_url.endswith(".git"):
            repo_url = repo_url[:-4]
        
        match = re.search(r"/([^/]+/[^/]+)$", repo_url)
        if match:
            return match.group(1).replace("/", "__")
        
        raise GitError(f"无法从URL提取仓库名称: {repo_url}")
    
    def update_repository(self, repo_path: Path) -> bool:
        logger.info(f"更新仓库: {repo_path}")
        
        try:
            repo = git.Repo(repo_path)
            
            origin = repo.remotes.origin
            origin.pull()
            
            logger.info(f"仓库更新完成: {repo_path}")
            return True
        
        except Exception as e:
            logger.warning(f"更新仓库失败 {repo_path}: {e}")
            return False
    
    def checkout_commit(self, repo_path: Path, commit_hash: str) -> bool:
        logger.info(f"检出提交: {commit_hash} 在 {repo_path}")
        
        try:
            repo = git.Repo(repo_path)
            repo.git.checkout(commit_hash)
            
            logger.info(f"检出完成: {commit_hash}")
            return True
        
        except Exception as e:
            raise GitError(f"检出提交失败 {commit_hash}: {e}")
    
    def get_repo_info(self, repo_path: Path) -> dict:
        try:
            repo = git.Repo(repo_path)
            
            return {
                "path": str(repo_path),
                "url": next(repo.remotes.origin.urls) if repo.remotes else None,
                "branch": repo.active_branch.name if not repo.head.is_detached else "DETACHED",
                "commit": repo.head.commit.hexsha,
                "commit_message": repo.head.commit.message.strip(),
                "commit_author": str(repo.head.commit.author),
                "commit_date": repo.head.commit.committed_datetime.isoformat(),
                "is_dirty": repo.is_dirty(),
                "untracked_files": repo.untracked_files
            }
        
        except Exception as e:
            raise GitError(f"获取仓库信息失败 {repo_path}: {e}")
    
    def clean_repository(self, repo_path: Path) -> bool:
        logger.info(f"清理仓库: {repo_path}")
        
        try:
            repo = git.Repo(repo_path)
            
            repo.git.clean("-fd")
            repo.git.reset("--hard")
            
            logger.info(f"仓库清理完成: {repo_path}")
            return True
        
        except Exception as e:
            logger.warning(f"清理仓库失败 {repo_path}: {e}")
            return False
    
    def apply_patch_file(self, repo_path: Path, patch_file: Path) -> bool:
        logger.info(f"应用补丁文件: {patch_file} 到 {repo_path}")
        
        try:
            repo = git.Repo(repo_path)
            
            with open(patch_file, "r") as f:
                patch_content = f.read()
            
            repo.git.apply(patch_file)
            
            logger.info(f"补丁应用成功: {patch_file}")
            return True
        
        except Exception as e:
            logger.warning(f"应用补丁失败 {patch_file}: {e}")
            return False
    
    def create_branch(self, repo_path: Path, branch_name: str) -> bool:
        logger.info(f"创建分支: {branch_name} 在 {repo_path}")
        
        try:
            repo = git.Repo(repo_path)
            
            if branch_name in repo.heads:
                logger.info(f"分支已存在: {branch_name}")
                return True
            
            repo.git.checkout("-b", branch_name)
            
            logger.info(f"分支创建成功: {branch_name}")
            return True
        
        except Exception as e:
            raise GitError(f"创建分支失败 {branch_name}: {e}")
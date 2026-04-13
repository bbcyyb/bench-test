import subprocess
from pathlib import Path
from typing import Dict, Any
from ..core.logging import logger
from ..core.exceptions import PatchError
from ..core.utils import run_command


class PatchApplicator:
    def apply_patch(self, repo_path: Path, patch_content: str) -> Dict[str, Any]:
        logger.info(f"应用补丁到: {repo_path}")
        
        try:
            patch_file = repo_path / "temp.patch"
            patch_file.write_text(patch_content, encoding="utf-8")
            
            result = run_command(
                ["git", "apply", "--check", str(patch_file)],
                cwd=repo_path,
                check=False
            )
            
            if result.returncode != 0:
                return {
                    "success": False,
                    "error": f"补丁检查失败: {result.stderr}",
                    "can_apply": False
                }
            
            result = run_command(
                ["git", "apply", str(patch_file)],
                cwd=repo_path,
                check=False
            )
            
            patch_file.unlink()
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "can_apply": True,
                    "message": "补丁应用成功"
                }
            else:
                return {
                    "success": False,
                    "error": f"补丁应用失败: {result.stderr}",
                    "can_apply": True
                }
        
        except Exception as e:
            raise PatchError(f"应用补丁失败: {e}")
    
    def validate_patch(self, patch_content: str) -> Dict[str, Any]:
        try:
            import tempfile
            
            with tempfile.NamedTemporaryFile(mode="w", suffix=".patch", delete=False) as f:
                f.write(patch_content)
                temp_path = Path(f.name)
            
            try:
                result = run_command(
                    ["git", "apply", "--check", str(temp_path)],
                    check=False
                )
                
                temp_path.unlink()
                
                return {
                    "valid": result.returncode == 0,
                    "error": result.stderr if result.returncode != 0 else None
                }
            
            except Exception:
                temp_path.unlink(missing_ok=True)
                raise
        
        except Exception as e:
            raise PatchError(f"验证补丁失败: {e}")
    
    def create_patch(self, original_content: str, modified_content: str) -> str:
        try:
            import tempfile
            import difflib
            
            with tempfile.NamedTemporaryFile(mode="w", suffix=".orig", delete=False) as f1:
                f1.write(original_content)
                orig_path = Path(f1.name)
            
            with tempfile.NamedTemporaryFile(mode="w", suffix=".mod", delete=False) as f2:
                f2.write(modified_content)
                mod_path = Path(f2.name)
            
            try:
                result = run_command(
                    ["diff", "-u", str(orig_path), str(mod_path)],
                    capture_output=True,
                    text=True,
                    check=False
                )
                
                orig_path.unlink()
                mod_path.unlink()
                
                if result.returncode == 0:
                    return ""
                elif result.returncode == 1:
                    return result.stdout
                else:
                    raise PatchError(f"创建补丁失败: {result.stderr}")
            
            except Exception:
                orig_path.unlink(missing_ok=True)
                mod_path.unlink(missing_ok=True)
                raise
        
        except Exception as e:
            raise PatchError(f"创建补丁失败: {e}")
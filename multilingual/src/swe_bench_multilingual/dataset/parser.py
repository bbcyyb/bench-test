from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from pathlib import Path
import json

from ..core.logging import logger
from ..core.exceptions import DatasetError


@dataclass
class InstanceMetadata:
    """数据集实例元数据"""
    instance_id: str
    repo: str
    base_commit: str
    problem_statement: str
    patch: str
    language: str
    test_cases: List[str]
    hints: Optional[List[str]] = None
    difficulty: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "instance_id": self.instance_id,
            "repo": self.repo,
            "base_commit": self.base_commit,
            "problem_statement": self.problem_statement,
            "patch": self.patch,
            "language": self.language,
            "test_cases": self.test_cases,
            "hints": self.hints,
            "difficulty": self.difficulty,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InstanceMetadata":
        return cls(
            instance_id=data.get("instance_id", ""),
            repo=data.get("repo", ""),
            base_commit=data.get("base_commit", ""),
            problem_statement=data.get("problem_statement", ""),
            patch=data.get("patch", ""),
            language=data.get("language", ""),
            test_cases=data.get("test_cases", []),
            hints=data.get("hints"),
            difficulty=data.get("difficulty"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )


class DatasetParser:
    """数据集解析器"""
    
    def __init__(self):
        self.logger = logger
    
    def parse_instance(self, example: Dict[str, Any]) -> InstanceMetadata:
        """解析数据集实例"""
        try:
            metadata = InstanceMetadata.from_dict(example)
            self._validate_instance(metadata)
            return metadata
        except Exception as e:
            raise DatasetError(f"解析实例失败: {e}")
    
    def _validate_instance(self, instance: InstanceMetadata):
        """验证实例数据的完整性"""
        errors = []
        
        # 基本字段验证
        if not instance.instance_id:
            errors.append("缺少instance_id")
        elif not isinstance(instance.instance_id, str):
            errors.append("instance_id必须是字符串")
        
        if not instance.repo:
            errors.append("缺少repo")
        elif not isinstance(instance.repo, str):
            errors.append("repo必须是字符串")
        elif not self._is_valid_repo_url(instance.repo):
            errors.append("repo必须是有效的GitHub URL")
        
        if not instance.base_commit:
            errors.append("缺少base_commit")
        elif not isinstance(instance.base_commit, str):
            errors.append("base_commit必须是字符串")
        elif len(instance.base_commit) < 7:  # Git commit hash至少7位
            errors.append("base_commit太短")
        
        if not instance.problem_statement:
            errors.append("缺少problem_statement")
        elif not isinstance(instance.problem_statement, str):
            errors.append("problem_statement必须是字符串")
        elif len(instance.problem_statement.strip()) < 10:
            errors.append("problem_statement太短")
        
        if not instance.patch:
            errors.append("缺少patch")
        elif not isinstance(instance.patch, str):
            errors.append("patch必须是字符串")
        elif not self._is_valid_patch(instance.patch):
            errors.append("patch格式无效")
        
        if not instance.language:
            errors.append("缺少language")
        elif not isinstance(instance.language, str):
            errors.append("language必须是字符串")
        elif instance.language not in ["java", "typescript"]:
            errors.append(f"不支持的语言: {instance.language}")
        
        if not instance.test_cases:
            errors.append("缺少test_cases")
        elif not isinstance(instance.test_cases, list):
            errors.append("test_cases必须是列表")
        else:
            for i, test_case in enumerate(instance.test_cases):
                if not isinstance(test_case, str):
                    errors.append(f"test_cases[{i}]必须是字符串")
                elif not test_case.strip():
                    errors.append(f"test_cases[{i}]为空")
        
        # 可选字段验证
        if instance.hints is not None and not isinstance(instance.hints, list):
            errors.append("hints必须是列表或None")
        
        if instance.difficulty is not None and not isinstance(instance.difficulty, str):
            errors.append("difficulty必须是字符串或None")
        
        if instance.created_at is not None and not isinstance(instance.created_at, str):
            errors.append("created_at必须是字符串或None")
        
        if instance.updated_at is not None and not isinstance(instance.updated_at, str):
            errors.append("updated_at必须是字符串或None")
        
        if errors:
            raise DatasetError(f"实例验证失败 ({instance.instance_id}): {', '.join(errors)}")
    
    def _is_valid_repo_url(self, repo_url: str) -> bool:
        """验证仓库URL是否有效"""
        # 接受GitHub URL或owner/repo格式
        if repo_url.startswith("https://github.com/"):
            return True
        elif "/" in repo_url and " " not in repo_url:
            # 检查是否是owner/repo格式
            parts = repo_url.split("/")
            return len(parts) >= 2 and all(part.strip() for part in parts[:2])
        return False
    
    def _is_valid_patch(self, patch: str) -> bool:
        """验证补丁格式是否有效"""
        if not patch.strip():
            return False
        
        lines = patch.split("\n")
        if len(lines) < 3:  # 至少需要---, +++, @@行
            return False
        
        # 检查是否包含补丁标记
        has_minus = any(line.startswith("--- ") for line in lines)
        has_plus = any(line.startswith("+++ ") for line in lines)
        has_chunk = any(line.startswith("@@ ") for line in lines)
        
        return has_minus and has_plus and has_chunk
    
    def extract_repository_info(self, instance: InstanceMetadata) -> Dict[str, Any]:
        """提取仓库信息"""
        repo = instance.repo
        if repo.startswith("https://github.com/"):
            repo = repo.replace("https://github.com/", "")
        
        parts = repo.split("/")
        if len(parts) >= 2:
            owner, repo_name = parts[0], parts[1]
        else:
            owner, repo_name = "unknown", repo
        
        return {
            "full_name": repo,
            "owner": owner,
            "name": repo_name,
            "language": instance.language,
            "commit": instance.base_commit
        }
    
    def extract_patch_info(self, instance: InstanceMetadata) -> Dict[str, Any]:
        """提取补丁信息"""
        patch = instance.patch
        
        # 分析补丁内容
        lines = patch.split("\n")
        file_changes = []
        current_file = None
        
        for line in lines:
            if line.startswith("--- a/"):
                current_file = line[6:]  # 移除"--- a/"前缀
            elif line.startswith("+++ b/") and current_file:
                file_changes.append({
                    "file": current_file,
                    "changes": []
                })
            elif line.startswith("@@"):
                # 解析差异块
                pass
        
        return {
            "total_lines": len(lines),
            "file_count": len(file_changes),
            "language": instance.language,
            "files": file_changes
        }
    
    def extract_test_info(self, instance: InstanceMetadata) -> Dict[str, Any]:
        """提取测试信息"""
        test_cases = instance.test_cases
        
        # 分析测试用例
        test_types = {
            "unit": 0,
            "integration": 0,
            "e2e": 0
        }
        
        for test in test_cases:
            test_lower = test.lower()
            if "unit" in test_lower:
                test_types["unit"] += 1
            elif "integration" in test_lower or "integration" in test_lower:
                test_types["integration"] += 1
            elif "e2e" in test_lower or "end-to-end" in test_lower:
                test_types["e2e"] += 1
        
        return {
            "total_tests": len(test_cases),
            "test_types": test_types,
            "language": instance.language
        }
    
    def parse_batch(self, examples: List[Dict[str, Any]]) -> List[InstanceMetadata]:
        """批量解析实例"""
        parsed_instances = []
        errors = []
        
        for i, example in enumerate(examples):
            try:
                instance = self.parse_instance(example)
                parsed_instances.append(instance)
            except Exception as e:
                errors.append(f"实例 {i} 解析失败: {e}")
        
        if errors:
            self.logger.warning(f"批量解析中有 {len(errors)} 个错误: {errors[:5]}")
        
        return parsed_instances
    
    def save_metadata(self, instances: List[InstanceMetadata], output_path: Path):
        """保存元数据到文件"""
        try:
            data = [instance.to_dict() for instance in instances]
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_path, "w") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"元数据已保存到: {output_path}")
            
        except Exception as e:
            raise DatasetError(f"保存元数据失败: {e}")
    
    def load_metadata(self, input_path: Path) -> List[InstanceMetadata]:
        """从文件加载元数据"""
        try:
            with open(input_path, "r") as f:
                data = json.load(f)
            
            instances = [InstanceMetadata.from_dict(item) for item in data]
            self.logger.info(f"从 {input_path} 加载了 {len(instances)} 个实例")
            
            return instances
            
        except Exception as e:
            raise DatasetError(f"加载元数据失败: {e}")
    
    def generate_summary(self, instances: List[InstanceMetadata]) -> Dict[str, Any]:
        """生成数据集摘要"""
        if not instances:
            return {"total": 0, "languages": {}, "repositories": set()}
        
        summary = {
            "total_instances": len(instances),
            "languages": {},
            "repositories": set(),
            "test_cases_total": 0,
            "patch_sizes": []
        }
        
        for instance in instances:
            # 语言统计
            lang = instance.language
            summary["languages"][lang] = summary["languages"].get(lang, 0) + 1
            
            # 仓库统计
            summary["repositories"].add(instance.repo)
            
            # 测试用例统计
            summary["test_cases_total"] += len(instance.test_cases)
            
            # 补丁大小统计
            patch_lines = len(instance.patch.split("\n"))
            summary["patch_sizes"].append(patch_lines)
        
        summary["repositories"] = list(summary["repositories"])
        
        # 计算补丁大小统计
        if summary["patch_sizes"]:
            import statistics
            summary["patch_stats"] = {
                "min": min(summary["patch_sizes"]),
                "max": max(summary["patch_sizes"]),
                "mean": statistics.mean(summary["patch_sizes"]),
                "median": statistics.median(summary["patch_sizes"])
            }
        
        return summary
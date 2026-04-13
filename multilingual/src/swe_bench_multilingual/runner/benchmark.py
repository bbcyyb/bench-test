import time
from typing import List, Dict, Any, Optional
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

from ..core.logging import logger
from ..core.exceptions import EvaluationError
from ..core.config import config
from ..core.utils import ensure_directory
from ..dataset.loader import DatasetLoader
from ..environment.manager import EnvironmentManager
from ..patch.applicator import PatchApplicator
from ..test.executor import TestExecutor
from ..evaluation.metrics import MetricsCalculator


class BenchmarkRunner:
    def __init__(
        self,
        language: str,
        model_name: str = "gpt-4",
        parallel_workers: Optional[int] = None,
        timeout_seconds: Optional[int] = None
    ):
        self.language = language
        self.model_name = model_name
        self.parallel_workers = parallel_workers or config.evaluation.parallel_workers
        self.timeout_seconds = timeout_seconds or config.evaluation.timeout_seconds
        
        self.dataset_loader = DatasetLoader()
        self.environment_manager = EnvironmentManager(language)
        self.patch_applicator = PatchApplicator()
        self.test_executor = TestExecutor(
            language=language,
            timeout_seconds=self.timeout_seconds
        )
        self.metrics_calculator = MetricsCalculator()
    
    def evaluate(self, instances: int = 10) -> List[Dict[str, Any]]:
        logger.info(f"开始评估: {self.model_name} 在 {self.language} 项目上")
        logger.info(f"实例数量: {instances}, 并行度: {self.parallel_workers}")
        
        try:
            dataset = self.dataset_loader.load_dataset(
                language_filter=[self.language]
            )
            
            if instances > 0:
                dataset = dataset.take(instances)
            
            results = []
            
            if self.parallel_workers > 1:
                results = self._evaluate_parallel(dataset)
            else:
                results = self._evaluate_sequential(dataset)
            
            summary = self.metrics_calculator.calculate_summary(results)
            logger.info(f"评估完成: {summary}")
            
            return results
        
        except Exception as e:
            raise EvaluationError(f"评估失败: {e}")
    
    def _evaluate_sequential(self, dataset) -> List[Dict[str, Any]]:
        results = []
        
        for i, instance in enumerate(dataset):
            logger.info(f"处理实例 {i+1}")
            
            try:
                result = self._evaluate_instance(instance)
                results.append(result)
                
                logger.info(f"实例 {i+1} 完成: {result.get('status', 'unknown')}")
            
            except Exception as e:
                logger.error(f"实例 {i+1} 失败: {e}")
                results.append({
                    "instance_id": i,
                    "status": "failed",
                    "error": str(e)
                })
        
        return results
    
    def _evaluate_parallel(self, dataset) -> List[Dict[str, Any]]:
        results = []
        instances = list(enumerate(dataset))
        
        with ProcessPoolExecutor(max_workers=self.parallel_workers) as executor:
            future_to_instance = {
                executor.submit(self._evaluate_instance_worker, i, instance): (i, instance)
                for i, instance in instances
            }
            
            for future in as_completed(future_to_instance):
                i, instance = future_to_instance[future]
                
                try:
                    result = future.result()
                    results.append(result)
                    logger.info(f"实例 {i+1} 完成: {result.get('status', 'unknown')}")
                
                except Exception as e:
                    logger.error(f"实例 {i+1} 失败: {e}")
                    results.append({
                        "instance_id": i,
                        "status": "failed",
                        "error": str(e)
                    })
        
        results.sort(key=lambda x: x.get("instance_id", 0))
        return results
    
    def _evaluate_instance_worker(self, instance_id: int, instance: Dict[str, Any]) -> Dict[str, Any]:
        try:
            return self._evaluate_instance(instance, instance_id)
        except Exception as e:
            return {
                "instance_id": instance_id,
                "status": "failed",
                "error": str(e)
            }
    
    def _evaluate_instance(self, instance: Dict[str, Any], instance_id: Optional[int] = None) -> Dict[str, Any]:
        start_time = time.time()
        
        try:
            repo_url = instance.get("repo", "")
            problem_statement = instance.get("problem_statement", "")
            patch = instance.get("patch", "")
            test_spec = instance.get("test_spec", {})
            
            result = {
                "instance_id": instance_id or 0,
                "repo": repo_url,
                "language": self.language,
                "model": self.model_name,
                "start_time": start_time,
                "problem_statement": problem_statement[:200] + "..." if len(problem_statement) > 200 else problem_statement
            }
            
            repo_path = self._prepare_repository(repo_url)
            result["repo_path"] = str(repo_path)
            
            if patch:
                patch_result = self.patch_applicator.apply_patch(repo_path, patch)
                result["patch_applied"] = patch_result["success"]
                result["patch_error"] = patch_result.get("error")
                
                if not patch_result["success"]:
                    result["status"] = "patch_failed"
                    result["end_time"] = time.time()
                    result["duration"] = result["end_time"] - start_time
                    return result
            
            test_results = self.test_executor.run_tests(repo_path, test_spec)
            result.update(test_results)
            
            evaluation = self.metrics_calculator.evaluate_instance(test_results)
            result.update(evaluation)
            
            result["status"] = "completed"
            result["end_time"] = time.time()
            result["duration"] = result["end_time"] - start_time
            
            return result
        
        except Exception as e:
            return {
                "instance_id": instance_id or 0,
                "status": "failed",
                "error": str(e),
                "end_time": time.time(),
                "duration": time.time() - start_time
            }
    
    def _prepare_repository(self, repo_url: str) -> Path:
        from ..environment.repository import RepositoryManager
        
        repo_manager = RepositoryManager()
        repo_path = repo_manager.clone_repository(repo_url)
        
        return repo_path
    
    def save_results(self, results: List[Dict[str, Any]], output_dir: Path):
        ensure_directory(output_dir)
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"results_{self.language}_{self.model_name}_{timestamp}.json"
        output_path = output_dir / filename
        
        import json
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        logger.info(f"结果已保存: {output_path}")
        
        summary = self.metrics_calculator.calculate_summary(results)
        summary_path = output_dir / f"summary_{timestamp}.json"
        
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        
        logger.info(f"摘要已保存: {summary_path}")
        
        return output_path, summary_path
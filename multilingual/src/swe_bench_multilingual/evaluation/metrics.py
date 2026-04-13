from typing import Dict, Any, List
from ..core.logging import logger


class MetricsCalculator:
    def evaluate_instance(self, test_results: Dict[str, Any]) -> Dict[str, Any]:
        tests_passed = test_results.get("tests_passed", 0)
        tests_failed = test_results.get("tests_failed", 0)
        tests_run = test_results.get("tests_run", 0)
        
        if tests_run == 0:
            test_pass_rate = 0.0
        else:
            test_pass_rate = tests_passed / tests_run
        
        status = self._determine_status(test_results)
        
        return {
            "test_pass_rate": test_pass_rate,
            "status": status,
            "resolution": self._determine_resolution(status, test_pass_rate)
        }
    
    def _determine_status(self, test_results: Dict[str, Any]) -> str:
        tests_run = test_results.get("tests_run", 0)
        tests_passed = test_results.get("tests_passed", 0)
        tests_failed = test_results.get("tests_failed", 0)
        
        if tests_run == 0:
            return "no_tests"
        elif tests_failed == 0:
            return "all_passed"
        elif tests_passed > 0:
            return "partial_passed"
        else:
            return "all_failed"
    
    def _determine_resolution(self, status: str, test_pass_rate: float) -> str:
        if status == "all_passed":
            return "fully_resolved"
        elif status == "partial_passed" and test_pass_rate >= 0.5:
            return "partially_resolved"
        elif status == "partial_passed":
            return "minimally_resolved"
        else:
            return "not_resolved"
    
    def calculate_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not results:
            return {
                "total_instances": 0,
                "successful_instances": 0,
                "resolution_rate": 0.0,
                "average_test_pass_rate": 0.0,
                "status_distribution": {}
            }
        
        total_instances = len(results)
        successful_instances = 0
        total_test_pass_rate = 0.0
        status_distribution = {}
        resolution_distribution = {}
        
        for result in results:
            status = result.get("status", "unknown")
            resolution = result.get("resolution", "unknown")
            test_pass_rate = result.get("test_pass_rate", 0.0)
            
            status_distribution[status] = status_distribution.get(status, 0) + 1
            resolution_distribution[resolution] = resolution_distribution.get(resolution, 0) + 1
            
            if resolution in ["fully_resolved", "partially_resolved"]:
                successful_instances += 1
            
            total_test_pass_rate += test_pass_rate
        
        resolution_rate = successful_instances / total_instances if total_instances > 0 else 0.0
        average_test_pass_rate = total_test_pass_rate / total_instances if total_instances > 0 else 0.0
        
        return {
            "total_instances": total_instances,
            "successful_instances": successful_instances,
            "resolution_rate": resolution_rate,
            "average_test_pass_rate": average_test_pass_rate,
            "status_distribution": status_distribution,
            "resolution_distribution": resolution_distribution
        }
    
    def compare_results(self, results_a: List[Dict[str, Any]], results_b: List[Dict[str, Any]]) -> Dict[str, Any]:
        summary_a = self.calculate_summary(results_a)
        summary_b = self.calculate_summary(results_b)
        
        improvement = summary_b["resolution_rate"] - summary_a["resolution_rate"]
        test_pass_improvement = summary_b["average_test_pass_rate"] - summary_a["average_test_pass_rate"]
        
        return {
            "model_a_summary": summary_a,
            "model_b_summary": summary_b,
            "resolution_rate_improvement": improvement,
            "test_pass_rate_improvement": test_pass_improvement,
            "better_model": "B" if improvement > 0 else "A" if improvement < 0 else "tie"
        }
    
    def calculate_trends(self, results_over_time: List[List[Dict[str, Any]]]) -> Dict[str, Any]:
        trends = {
            "resolution_rates": [],
            "test_pass_rates": [],
            "timestamps": []
        }
        
        for i, results in enumerate(results_over_time):
            summary = self.calculate_summary(results)
            
            trends["resolution_rates"].append(summary["resolution_rate"])
            trends["test_pass_rates"].append(summary["average_test_pass_rate"])
            trends["timestamps"].append(i)
        
        if len(trends["resolution_rates"]) > 1:
            trends["resolution_trend"] = self._calculate_trend_line(trends["resolution_rates"])
            trends["test_pass_trend"] = self._calculate_trend_line(trends["test_pass_rates"])
        else:
            trends["resolution_trend"] = "stable"
            trends["test_pass_trend"] = "stable"
        
        return trends
    
    def _calculate_trend_line(self, values: List[float]) -> str:
        if len(values) < 2:
            return "insufficient_data"
        
        from statistics import mean
        
        x = list(range(len(values)))
        y = values
        
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(x[i] * y[i] for i in range(n))
        sum_x2 = sum(x_i * x_i for x_i in x)
        
        try:
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
        except ZeroDivisionError:
            return "stable"
        
        if slope > 0.01:
            return "improving"
        elif slope < -0.01:
            return "declining"
        else:
            return "stable"
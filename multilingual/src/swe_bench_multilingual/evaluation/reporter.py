import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from ..core.logging import logger
from ..core.utils import ensure_directory
from .metrics import MetricsCalculator


class ReportGenerator:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        ensure_directory(self.output_dir)
        self.metrics_calculator = MetricsCalculator()
    
    def generate_summary_report(self, results: Optional[List[Dict[str, Any]]] = None, 
                               format: str = "json") -> Path:
        logger.info("生成摘要报告")
        
        if results is None:
            results = self._load_latest_results()
        
        summary = self.metrics_calculator.calculate_summary(results)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "json":
            return self._save_json_report(summary, f"summary_{timestamp}.json")
        elif format == "csv":
            return self._save_csv_summary(summary, f"summary_{timestamp}.csv")
        elif format == "markdown":
            return self._save_markdown_summary(summary, f"summary_{timestamp}.md")
        else:
            raise ValueError(f"不支持的格式: {format}")
    
    def generate_detailed_report(self, results: Optional[List[Dict[str, Any]]] = None,
                                format: str = "json") -> Path:
        logger.info("生成详细报告")
        
        if results is None:
            results = self._load_latest_results()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "json":
            return self._save_json_report(results, f"detailed_{timestamp}.json")
        elif format == "csv":
            return self._save_csv_detailed(results, f"detailed_{timestamp}.csv")
        else:
            raise ValueError(f"不支持的详细报告格式: {format}")
    
    def generate_leaderboard(self, results_list: Optional[List[List[Dict[str, Any]]]] = None,
                           format: str = "json") -> Path:
        logger.info("生成排行榜")
        
        if results_list is None:
            results_list = [self._load_latest_results()]
        
        leaderboard = []
        
        for i, results in enumerate(results_list):
            summary = self.metrics_calculator.calculate_summary(results)
            
            model = results[0].get("model", f"model_{i}") if results else f"model_{i}"
            language = results[0].get("language", "unknown") if results else "unknown"
            
            leaderboard.append({
                "rank": i + 1,
                "model": model,
                "language": language,
                "resolution_rate": summary["resolution_rate"],
                "average_test_pass_rate": summary["average_test_pass_rate"],
                "total_instances": summary["total_instances"],
                "successful_instances": summary["successful_instances"],
                "status_distribution": summary["status_distribution"],
                "resolution_distribution": summary["resolution_distribution"]
            })
        
        leaderboard.sort(key=lambda x: x["resolution_rate"], reverse=True)
        
        for i, entry in enumerate(leaderboard):
            entry["rank"] = i + 1
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "json":
            return self._save_json_report(leaderboard, f"leaderboard_{timestamp}.json")
        elif format == "csv":
            return self._save_csv_leaderboard(leaderboard, f"leaderboard_{timestamp}.csv")
        elif format == "markdown":
            return self._save_markdown_leaderboard(leaderboard, f"leaderboard_{timestamp}.md")
        else:
            raise ValueError(f"不支持的排行榜格式: {format}")
    
    def _load_latest_results(self) -> List[Dict[str, Any]]:
        result_files = list(self.output_dir.glob("results_*.json"))
        
        if not result_files:
            return []
        
        latest_file = max(result_files, key=lambda f: f.stat().st_mtime)
        
        with open(latest_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def _save_json_report(self, data: Any, filename: str) -> Path:
        output_path = self.output_dir / filename
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"JSON报告已保存: {output_path}")
        return output_path
    
    def _save_csv_summary(self, summary: Dict[str, Any], filename: str) -> Path:
        output_path = self.output_dir / filename
        
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            
            writer.writerow(["指标", "值"])
            writer.writerow(["总实例数", summary["total_instances"]])
            writer.writerow(["成功实例数", summary["successful_instances"]])
            writer.writerow(["解决率", f"{summary['resolution_rate']:.2%}"])
            writer.writerow(["平均测试通过率", f"{summary['average_test_pass_rate']:.2%}"])
            
            writer.writerow([])
            writer.writerow(["状态分布"])
            for status, count in summary["status_distribution"].items():
                writer.writerow([status, count])
            
            writer.writerow([])
            writer.writerow(["解决分布"])
            for resolution, count in summary["resolution_distribution"].items():
                writer.writerow([resolution, count])
        
        logger.info(f"CSV摘要报告已保存: {output_path}")
        return output_path
    
    def _save_csv_detailed(self, results: List[Dict[str, Any]], filename: str) -> Path:
        output_path = self.output_dir / filename
        
        if not results:
            with open(output_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["无结果数据"])
            return output_path
        
        fieldnames = list(results[0].keys())
        
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
        
        logger.info(f"CSV详细报告已保存: {output_path}")
        return output_path
    
    def _save_csv_leaderboard(self, leaderboard: List[Dict[str, Any]], filename: str) -> Path:
        output_path = self.output_dir / filename
        
        fieldnames = ["rank", "model", "language", "resolution_rate", 
                     "average_test_pass_rate", "total_instances", "successful_instances"]
        
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            for entry in leaderboard:
                row = {field: entry.get(field) for field in fieldnames}
                row["resolution_rate"] = f"{row['resolution_rate']:.2%}"
                row["average_test_pass_rate"] = f"{row['average_test_pass_rate']:.2%}"
                writer.writerow(row)
        
        logger.info(f"CSV排行榜已保存: {output_path}")
        return output_path
    
    def _save_markdown_summary(self, summary: Dict[str, Any], filename: str) -> Path:
        output_path = self.output_dir / filename
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("# 评估摘要报告\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("## 总体指标\n\n")
            f.write(f"- **总实例数**: {summary['total_instances']}\n")
            f.write(f"- **成功实例数**: {summary['successful_instances']}\n")
            f.write(f"- **解决率**: {summary['resolution_rate']:.2%}\n")
            f.write(f"- **平均测试通过率**: {summary['average_test_pass_rate']:.2%}\n\n")
            
            f.write("## 状态分布\n\n")
            for status, count in summary["status_distribution"].items():
                percentage = count / summary["total_instances"] if summary["total_instances"] > 0 else 0
                f.write(f"- **{status}**: {count} ({percentage:.2%})\n")
            
            f.write("\n## 解决分布\n\n")
            for resolution, count in summary["resolution_distribution"].items():
                percentage = count / summary["total_instances"] if summary["total_instances"] > 0 else 0
                f.write(f"- **{resolution}**: {count} ({percentage:.2%})\n")
        
        logger.info(f"Markdown摘要报告已保存: {output_path}")
        return output_path
    
    def _save_markdown_leaderboard(self, leaderboard: List[Dict[str, Any]], filename: str) -> Path:
        output_path = self.output_dir / filename
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("# 模型排行榜\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            f.write("| 排名 | 模型 | 语言 | 解决率 | 平均测试通过率 | 总实例数 | 成功实例数 |\n")
            f.write("|------|------|------|--------|----------------|----------|------------|\n")
            
            for entry in leaderboard:
                f.write(f"| {entry['rank']} | {entry['model']} | {entry['language']} | ")
                f.write(f"{entry['resolution_rate']:.2%} | {entry['average_test_pass_rate']:.2%} | ")
                f.write(f"{entry['total_instances']} | {entry['successful_instances']} |\n")
            
            f.write("\n## 详细说明\n\n")
            f.write("1. **排名**: 按解决率从高到低排序\n")
            f.write("2. **解决率**: 成功解决的实例比例（完全解决 + 部分解决）\n")
            f.write("3. **平均测试通过率**: 所有实例的平均测试通过率\n")
            f.write("4. **总实例数**: 评估的实例总数\n")
            f.write("5. **成功实例数**: 成功解决的实例数\n")
        
        logger.info(f"Markdown排行榜已保存: {output_path}")
        return output_path
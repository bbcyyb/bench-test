from typing import Optional, List, Dict, Any, Iterator
from pathlib import Path
from ..core.logging import logger
from ..core.exceptions import DatasetError
from ..core.config import config


class DatasetLoader:
    def __init__(self, cache_enabled: bool = True, streaming: bool = True):
        self.cache_enabled = cache_enabled
        self.streaming = streaming
        self._dataset = None
        self._dataset_info = None
    
    def load_dataset(
        self, 
        split: str = "test",
        language_filter: Optional[List[str]] = None
    ):
        """加载Multi-SWE-bench数据集
        
        Args:
            split: 数据集分割 (train, validation, test)
            language_filter: 语言过滤列表 (java, typescript)
            
        Returns:
            加载的数据集
        """
        logger.info(f"加载数据集，分割: {split}, 语言过滤: {language_filter}")
        
        try:
            import datasets
            
            # 确保缓存目录存在
            cache_dir = None
            if self.cache_enabled:
                cache_dir = Path(config.dataset.cache_dir)
                cache_dir.mkdir(parents=True, exist_ok=True)
                logger.debug(f"使用缓存目录: {cache_dir}")
            
            # 加载数据集
            dataset = datasets.load_dataset(
                config.dataset.hf_dataset_id,
                split=split,
                streaming=self.streaming,
                cache_dir=str(cache_dir) if cache_dir else None
            )
            
            # 应用语言过滤
            if language_filter:
                dataset = self._filter_by_language(dataset, language_filter)
            
            self._dataset = dataset
            logger.info(f"数据集加载成功，分割: {split}")
            return dataset
        
        except ConnectionError as e:
            logger.warning(f"网络连接失败，尝试使用本地缓存: {e}")
            return self._load_from_cache(split, language_filter)
        except Exception as e:
            raise DatasetError(f"数据集加载失败: {e}")
    
    def _load_from_cache(self, split: str, language_filter: Optional[List[str]] = None):
        """从本地缓存加载数据集"""
        try:
            import datasets
            
            cache_dir = Path(config.dataset.cache_dir)
            if not cache_dir.exists():
                raise DatasetError(f"缓存目录不存在: {cache_dir}")
            
            logger.info(f"从缓存加载数据集: {cache_dir}")
            dataset = datasets.load_from_disk(str(cache_dir))
            
            # 选择正确的分割
            if split in dataset:
                dataset = dataset[split]
            else:
                logger.warning(f"分割 {split} 不在缓存中，使用第一个可用分割")
                dataset = dataset[list(dataset.keys())[0]]
            
            # 应用语言过滤
            if language_filter:
                dataset = self._filter_by_language(dataset, language_filter)
            
            self._dataset = dataset
            return dataset
            
        except Exception as e:
            raise DatasetError(f"从缓存加载数据集失败: {e}")
    
    def _filter_by_language(self, dataset, languages: List[str]):
        """按编程语言过滤数据集"""
        logger.info(f"按语言过滤: {languages}")
        
        def filter_fn(example):
            lang = example.get("language", "").lower()
            return lang in [l.lower() for l in languages]
        
        return dataset.filter(filter_fn)
    
    def get_dataset_info(self) -> Dict[str, Any]:
        """获取数据集信息"""
        if self._dataset_info is not None:
            return self._dataset_info
        
        try:
            import datasets
            
            # 尝试从缓存获取信息
            cache_dir = Path(config.dataset.cache_dir)
            if cache_dir.exists():
                try:
                    dataset = datasets.load_from_disk(str(cache_dir))
                    self._dataset_info = {
                        "name": config.dataset.hf_dataset_id,
                        "description": "Multi-SWE-bench dataset (cached)",
                        "splits": list(dataset.keys()),
                        "features": list(dataset[list(dataset.keys())[0]].features.keys()) if hasattr(dataset[list(dataset.keys())[0]], 'features') else [],
                        "stats": {split: len(dataset[split]) for split in dataset.keys()}
                    }
                    return self._dataset_info
                except:
                    pass
            
            # 从Hugging Face获取信息
            dataset_info = datasets.get_dataset_config_info(
                config.dataset.hf_dataset_id
            )
            
            self._dataset_info = {
                "name": dataset_info.dataset_name,
                "description": dataset_info.description,
                "splits": list(dataset_info.splits.keys()),
                "features": list(dataset_info.features.keys()) if dataset_info.features else [],
                "stats": {split: info.num_examples for split, info in dataset_info.splits.items()}
            }
            
            return self._dataset_info
        
        except Exception as e:
            logger.warning(f"获取数据集信息失败，返回默认信息: {e}")
            return {
                "name": config.dataset.hf_dataset_id,
                "description": "Multi-SWE-bench dataset",
                "splits": ["train", "validation", "test"],
                "features": ["instance_id", "repo", "base_commit", "problem_statement", "patch", "language", "test_cases"],
                "stats": {"train": 0, "validation": 0, "test": 0}
            }
    
    def get_example(self, index: int = 0):
        """获取指定索引的示例"""
        if self._dataset is None:
            self.load_dataset()
        
        if self.streaming:
            for i, example in enumerate(self._dataset):
                if i == index:
                    return example
                if i > index:
                    break
            return None
        else:
            return self._dataset[index] if index < len(self._dataset) else None
    
    def iterate_examples(self, batch_size: int = 1) -> Iterator[List[Dict[str, Any]]]:
        """迭代数据集示例（批处理）"""
        if self._dataset is None:
            self.load_dataset()
        
        batch = []
        for example in self._dataset:
            batch.append(example)
            if len(batch) >= batch_size:
                yield batch
                batch = []
        
        if batch:
            yield batch
    
    def save_to_cache(self):
        """将数据集保存到本地缓存"""
        if self._dataset is None:
            logger.warning("没有加载的数据集可保存")
            return
        
        try:
            import datasets
            
            cache_dir = Path(config.dataset.cache_dir)
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            logger.info(f"保存数据集到缓存: {cache_dir}")
            
            if self.streaming:
                # 对于流式数据集，需要先转换为常规数据集
                examples = []
                for example in self._dataset:
                    examples.append(example)
                
                # 创建数据集
                dataset_dict = {"cached": datasets.Dataset.from_list(examples)}
                datasets.DatasetDict(dataset_dict).save_to_disk(str(cache_dir))
            else:
                # 对于常规数据集，直接保存
                dataset_dict = {"cached": self._dataset}
                datasets.DatasetDict(dataset_dict).save_to_disk(str(cache_dir))
            
            logger.info("数据集缓存保存成功")
            
        except Exception as e:
            logger.error(f"保存数据集到缓存失败: {e}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取数据集统计信息"""
        if self._dataset is None:
            self.load_dataset()
        
        stats = {
            "total_examples": 0,
            "languages": {},
            "repositories": set(),
            "test_cases": 0
        }
        
        try:
            for example in self._dataset:
                stats["total_examples"] += 1
                
                # 语言统计
                lang = example.get("language", "unknown")
                stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
                
                # 仓库统计
                repo = example.get("repo", "")
                if repo:
                    stats["repositories"].add(repo)
                
                # 测试用例统计
                test_cases = example.get("test_cases", [])
                if isinstance(test_cases, list):
                    stats["test_cases"] += len(test_cases)
            
            stats["repositories"] = list(stats["repositories"])
            return stats
            
        except Exception as e:
            logger.error(f"获取数据集统计信息失败: {e}")
            return stats
import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv

load_dotenv()


class DockerConfig(BaseModel):
    memory_limit: str = Field(default="4g", description="Memory limit for containers")
    cpu_limit: int = Field(default=2, description="CPU limit (number of cores)")
    network_mode: str = Field(default="bridge", description="Network mode")
    socket_path: str = Field(default="/var/run/docker.sock", description="Docker socket path")
    
    base_images: Dict[str, list] = Field(
        default={
            "java": ["openjdk:11-jdk", "openjdk:17-jdk", "openjdk:21-jdk"],
            "typescript": ["node:18-alpine", "node:20-alpine", "node:22-alpine"]
        },
        description="Base Docker images for different languages"
    )


class EvaluationConfig(BaseModel):
    timeout_seconds: int = Field(default=300, description="Timeout for test execution")
    max_retries: int = Field(default=3, description="Maximum retries for flaky tests")
    parallel_workers: int = Field(default=4, description="Number of parallel workers")
    
    languages: list = Field(default=["java", "typescript"], description="Languages to evaluate")
    modes: list = Field(default=["f2p", "p2p"], description="Evaluation modes")
    
    model_api_endpoint: str = Field(default="http://localhost:8000", description="API endpoint for AI model")
    model_api_key: str = Field(default="", description="API key for AI model")
    model_name: str = Field(default="gpt-4", description="Model name")
    temperature: float = Field(default=0.2, description="Temperature for generation")
    
    @validator("model_api_key", pre=True, always=True)
    def validate_api_key(cls, v):
        return v or os.getenv("MODEL_API_KEY", "")


class DatasetConfig(BaseModel):
    hf_dataset_id: str = Field(
        default="princeton-nlp/Multi-SWE-bench",
        description="Hugging Face dataset ID"
    )
    cache_dir: str = Field(default="./cache/datasets", description="Cache directory for datasets")
    streaming: bool = Field(default=True, description="Streaming mode (load on-demand)")
    split: str = Field(default="test", description="Split to use")
    language_filter: list = Field(default=["java", "typescript"], description="Filter by language")


class CacheConfig(BaseModel):
    base_dir: str = Field(default="./cache", description="Base cache directory")
    dataset_path: str = Field(default="./cache/datasets", description="Dataset cache")
    docker_images_path: str = Field(default="./cache/images", description="Docker images cache")
    repo_cache_path: str = Field(default="./cache/repos", description="Repository cache")
    results_path: str = Field(default="./cache/results", description="Results cache")


class LoggingConfig(BaseModel):
    level: str = Field(default="INFO", description="Log level")
    file_path: str = Field(default="./logs/swe-bench-multilingual.log", description="Log file path")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format"
    )
    max_size_mb: int = Field(default=100, description="Max log file size (MB)")
    backup_count: int = Field(default=5, description="Number of backup files")


class OutputConfig(BaseModel):
    results_dir: str = Field(default="./results", description="Results directory")
    formats: list = Field(default=["json", "csv", "markdown"], description="Report formats")
    
    leaderboard_include_columns: list = Field(
        default=["model", "language", "resolution_rate", "test_pass_rate", "total_instances", "successful_instances"],
        description="Columns to include in leaderboard"
    )
    leaderboard_sort_by: str = Field(default="resolution_rate", description="Column to sort leaderboard by")
    leaderboard_sort_order: str = Field(default="desc", description="Sort order for leaderboard")


class GitHubConfig(BaseModel):
    token: str = Field(default="", description="GitHub token")
    rate_limit_max_retries: int = Field(default=5, description="Max retries for rate limiting")
    rate_limit_retry_delay_seconds: int = Field(default=60, description="Retry delay for rate limiting")
    clone_depth: int = Field(default=1, description="Clone depth")
    clone_recursive: bool = Field(default=True, description="Recursive clone")
    
    @validator("token", pre=True, always=True)
    def validate_github_token(cls, v):
        return v or os.getenv("GITHUB_TOKEN", "")


class SecurityConfig(BaseModel):
    container_user: str = Field(default="1000:1000", description="Run containers as non-root user")
    read_only: bool = Field(default=True, description="Read-only root filesystem")
    security_options: list = Field(default=["no-new-privileges:true"], description="Security options")
    capabilities_drop: list = Field(default=["ALL"], description="Capabilities to drop")
    capabilities_add: list = Field(default=["NET_BIND_SERVICE"], description="Capabilities to add")


class MonitoringConfig(BaseModel):
    enabled: bool = Field(default=True, description="Enable monitoring")
    collect_container_metrics: bool = Field(default=True, description="Collect container metrics")
    collect_system_metrics: bool = Field(default=True, description="Collect system metrics")
    collect_performance_metrics: bool = Field(default=True, description="Collect performance metrics")
    prometheus_enabled: bool = Field(default=False, description="Enable Prometheus endpoint")
    prometheus_port: int = Field(default=9090, description="Prometheus port")


class AppConfig(BaseModel):
    docker: DockerConfig = Field(default_factory=DockerConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)
    dataset: DatasetConfig = Field(default_factory=DatasetConfig)
    cache: CacheConfig = Field(default_factory=CacheConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    github: GitHubConfig = Field(default_factory=GitHubConfig)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)


class ConfigManager:
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or self._find_config_file()
        self.config = self._load_config()
    
    def _find_config_file(self) -> Path:
        possible_paths = [
            Path("config.yaml"),
            Path("config/config.yaml"),
            Path("~/.config/swe-bench-multilingual/config.yaml").expanduser(),
        ]
        
        for path in possible_paths:
            if path.exists():
                return path
        
        return Path("config.yaml")
    
    def _load_config(self) -> AppConfig:
        if self.config_path.exists():
            with open(self.config_path, "r") as f:
                config_data = yaml.safe_load(f) or {}
        else:
            config_data = {}
        
        return AppConfig(**config_data)
    
    def save_config(self, path: Optional[str] = None):
        save_path = Path(path) if path else self.config_path
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(save_path, "w") as f:
            yaml.dump(self.config.dict(), f, default_flow_style=False)
    
    def update_config(self, updates: Dict[str, Any]):
        for key, value in updates.items():
            keys = key.split(".")
            current = self.config.dict()
            
            for k in keys[:-1]:
                current = current.get(k, {})
            
            current[keys[-1]] = value
        
        self.config = AppConfig(**self.config.dict())
    
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split(".")
        current = self.config.dict()
        
        for k in keys:
            if isinstance(current, dict):
                current = current.get(k, {})
            else:
                return default
        
        return current if current != {} else default
    
    def create_directories(self):
        config_dict = self.config.dict()
        
        directories = [
            config_dict["cache"]["base_dir"],
            config_dict["cache"]["dataset_path"],
            config_dict["cache"]["docker_images_path"],
            config_dict["cache"]["repo_cache_path"],
            config_dict["cache"]["results_path"],
            config_dict["output"]["results_dir"],
            Path(config_dict["logging"]["file_path"]).parent,
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)


config_manager = ConfigManager()
config = config_manager.config
import os
import sys
import json
import yaml
import time
import hashlib
import tempfile
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Callable
from contextlib import contextmanager
from datetime import datetime, timedelta
from functools import wraps
import psutil

from .logging import logger
from .exceptions import SWEBenchError, ResourceError, TimeoutError


def ensure_directory(path: Union[str, Path]) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def ensure_file(path: Union[str, Path]) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def read_json(filepath: Union[str, Path]) -> Any:
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"JSON file not found: {filepath}")
    
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def write_json(data: Any, filepath: Union[str, Path], indent: int = 2) -> Path:
    filepath = ensure_file(filepath)
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent, ensure_ascii=False)
    
    return filepath


def read_yaml(filepath: Union[str, Path]) -> Any:
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"YAML file not found: {filepath}")
    
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def write_yaml(data: Any, filepath: Union[str, Path]) -> Path:
    filepath = ensure_file(filepath)
    
    with open(filepath, "w", encoding="utf-8") as f:
        yaml.dump(data, f, default_flow_style=False)
    
    return filepath


def calculate_md5(data: Union[str, bytes]) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    
    return hashlib.md5(data).hexdigest()


def calculate_file_md5(filepath: Union[str, Path]) -> str:
    filepath = Path(filepath)
    if not filepath.exists():
        raise FileNotFoundError(f"File not found: {filepath}")
    
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    
    return hash_md5.hexdigest()


@contextmanager
def temp_directory(prefix: str = "swe_bench_"):
    temp_dir = tempfile.mkdtemp(prefix=prefix)
    try:
        yield Path(temp_dir)
    finally:
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


@contextmanager
def temp_file(prefix: str = "swe_bench_", suffix: str = ""):
    with tempfile.NamedTemporaryFile(prefix=prefix, suffix=suffix, delete=False) as f:
        temp_path = Path(f.name)
    
    try:
        yield temp_path
    finally:
        temp_path.unlink(missing_ok=True)


def run_command(
    command: List[str],
    cwd: Optional[Union[str, Path]] = None,
    timeout: Optional[int] = None,
    env: Optional[Dict[str, str]] = None,
    capture_output: bool = True,
    check: bool = True
) -> subprocess.CompletedProcess:
    logger.debug(f"Running command: {' '.join(command)}")
    
    try:
        if capture_output:
            result = subprocess.run(
                command,
                cwd=cwd,
                timeout=timeout,
                env=env,
                capture_output=True,
                text=True,
                check=check
            )
        else:
            result = subprocess.run(
                command,
                cwd=cwd,
                timeout=timeout,
                env=env,
                check=check
            )
        
        return result
    except subprocess.TimeoutExpired as e:
        raise TimeoutError(f"Command timed out after {timeout} seconds: {' '.join(command)}")
    except subprocess.CalledProcessError as e:
        error_msg = f"Command failed with exit code {e.returncode}: {' '.join(command)}"
        if e.stderr:
            error_msg += f"\nStderr: {e.stderr}"
        raise SWEBenchError(error_msg)


def check_system_resources(
    min_memory_mb: int = 1024,
    min_disk_gb: int = 10,
    min_cpu_cores: int = 2
) -> Dict[str, Any]:
    resources = {
        "memory": {},
        "disk": {},
        "cpu": {}
    }
    
    try:
        memory = psutil.virtual_memory()
        resources["memory"] = {
            "total_mb": memory.total // (1024 * 1024),
            "available_mb": memory.available // (1024 * 1024),
            "percent_used": memory.percent
        }
        
        disk = psutil.disk_usage("/")
        resources["disk"] = {
            "total_gb": disk.total // (1024 * 1024 * 1024),
            "free_gb": disk.free // (1024 * 1024 * 1024),
            "percent_used": disk.percent
        }
        
        resources["cpu"] = {
            "cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "percent": psutil.cpu_percent(interval=1)
        }
        
        issues = []
        
        if resources["memory"]["available_mb"] < min_memory_mb:
            issues.append(f"Insufficient memory: {resources['memory']['available_mb']}MB available, {min_memory_mb}MB required")
        
        if resources["disk"]["free_gb"] < min_disk_gb:
            issues.append(f"Insufficient disk space: {resources['disk']['free_gb']}GB free, {min_disk_gb}GB required")
        
        if resources["cpu"]["cores"] < min_cpu_cores:
            issues.append(f"Insufficient CPU cores: {resources['cpu']['cores']} cores available, {min_cpu_cores} required")
        
        resources["issues"] = issues
        resources["ok"] = len(issues) == 0
        
        return resources
    
    except Exception as e:
        raise ResourceError(f"Failed to check system resources: {e}")


def retry(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    
                    if attempt == max_attempts:
                        break
                    
                    wait_time = delay * (backoff ** (attempt - 1))
                    logger.warning(
                        f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {e}. "
                        f"Retrying in {wait_time:.1f} seconds..."
                    )
                    
                    time.sleep(wait_time)
            
            raise last_exception
        
        return wrapper
    return decorator


def timeout(seconds: int):
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            import signal
            
            def timeout_handler(signum, frame):
                raise TimeoutError(f"Function {func.__name__} timed out after {seconds} seconds")
            
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(seconds)
            
            try:
                result = func(*args, **kwargs)
            finally:
                signal.alarm(0)
            
            return result
        
        return wrapper
    return decorator


def format_duration(seconds: float) -> str:
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        seconds_remainder = seconds % 60
        return f"{minutes}m {seconds_remainder:.0f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds_remainder = seconds % 60
        return f"{hours}h {minutes}m {seconds_remainder:.0f}s"


def human_readable_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f}PB"


def get_project_root() -> Path:
    current_file = Path(__file__).resolve()
    
    for parent in current_file.parents:
        if (parent / "pyproject.toml").exists() or (parent / "setup.py").exists():
            return parent
    
    return Path.cwd()


def validate_path(path: Union[str, Path], must_exist: bool = False) -> Path:
    path = Path(path)
    
    if must_exist and not path.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")
    
    return path


def sanitize_filename(filename: str) -> str:
    import re
    
    filename = re.sub(r'[<>:"/\\|?*]', "_", filename)
    filename = re.sub(r"\s+", "_", filename)
    filename = filename.strip("._")
    
    if not filename:
        filename = "unnamed"
    
    return filename[:255]
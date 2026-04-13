from typing import Optional, Dict, Any
from .logging import logger


class SWEBenchError(Exception):
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        self.cause = cause
        
        super().__init__(self.message)
    
    def __str__(self) -> str:
        if self.error_code:
            return f"[{self.error_code}] {self.message}"
        return self.message


class ConfigurationError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CONFIG_ERROR", details)


class DatasetError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "DATASET_ERROR", details)


class DockerError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "DOCKER_ERROR", details)


class GitError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "GIT_ERROR", details)


class PatchError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "PATCH_ERROR", details)


class TestError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TEST_ERROR", details)


class EvaluationError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "EVALUATION_ERROR", details)


class ResourceError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "RESOURCE_ERROR", details)


class TimeoutError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TIMEOUT_ERROR", details)


class ValidationError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR", details)


class BuildError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "BUILD_ERROR", details)


class TestFrameworkError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TEST_FRAMEWORK_ERROR", details)


class EnvironmentError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "ENVIRONMENT_ERROR", details)


class PackageManagerError(SWEBenchError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "PACKAGE_MANAGER_ERROR", details)


def handle_error(
    error: Exception,
    context: Optional[str] = None,
    raise_exception: bool = True,
    log_level: str = "error"
) -> Optional[SWEBenchError]:
    if isinstance(error, SWEBenchError):
        swe_error = error
    else:
        swe_error = SWEBenchError(
            str(error),
            details={"original_error_type": type(error).__name__},
            cause=error
        )
    
    log_message = f"{context + ': ' if context else ''}{swe_error}"
    if swe_error.details:
        log_message += f" | Details: {swe_error.details}"
    
    if swe_error.cause:
        log_message += f" | Cause: {swe_error.cause}"
    
    getattr(logger, log_level)(log_message)
    
    if raise_exception:
        raise swe_error
    
    return swe_error


def error_context(context: str, raise_exception: bool = True):
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                handle_error(e, context, raise_exception)
        return wrapper
    return decorator


class ErrorHandler:
    def __init__(self, context: str, raise_exception: bool = True):
        self.context = context
        self.raise_exception = raise_exception
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_val is not None:
            handle_error(exc_val, self.context, self.raise_exception)
            return not self.raise_exception
        return True
    
    def wrap(self, func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                handle_error(e, self.context, self.raise_exception)
        return wrapper
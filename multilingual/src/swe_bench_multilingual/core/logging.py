import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional
from .config import config


class LogFormatter(logging.Formatter):
    def format(self, record):
        if record.levelno >= logging.ERROR:
            record.levelname = f"\033[91m{record.levelname}\033[0m"
        elif record.levelno >= logging.WARNING:
            record.levelname = f"\033[93m{record.levelname}\033[0m"
        elif record.levelno >= logging.INFO:
            record.levelname = f"\033[92m{record.levelname}\033[0m"
        elif record.levelno >= logging.DEBUG:
            record.levelname = f"\033[94m{record.levelname}\033[0m"
        
        return super().format(record)


class Logger:
    def __init__(self, name: str = "swe-bench-multilingual"):
        self.name = name
        self.logger = logging.getLogger(name)
        self._setup_logger()
    
    def _setup_logger(self):
        self.logger.setLevel(getattr(logging, config.logging.level))
        
        if not self.logger.handlers:
            console_handler = self._create_console_handler()
            file_handler = self._create_file_handler()
            
            self.logger.addHandler(console_handler)
            self.logger.addHandler(file_handler)
    
    def _create_console_handler(self) -> logging.Handler:
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(getattr(logging, config.logging.level))
        
        formatter = LogFormatter(config.logging.format)
        handler.setFormatter(formatter)
        
        return handler
    
    def _create_file_handler(self) -> logging.Handler:
        log_file = Path(config.logging.file_path)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=config.logging.max_size_mb * 1024 * 1024,
            backupCount=config.logging.backup_count
        )
        handler.setLevel(getattr(logging, config.logging.level))
        
        formatter = logging.Formatter(config.logging.format)
        handler.setFormatter(formatter)
        
        return handler
    
    def debug(self, message: str, *args, **kwargs):
        self.logger.debug(message, *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        self.logger.info(message, *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        self.logger.warning(message, *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        self.logger.error(message, *args, **kwargs)
    
    def critical(self, message: str, *args, **kwargs):
        self.logger.critical(message, *args, **kwargs)
    
    def exception(self, message: str, *args, **kwargs):
        self.logger.exception(message, *args, **kwargs)
    
    def log(self, level: int, message: str, *args, **kwargs):
        self.logger.log(level, message, *args, **kwargs)
    
    def get_child(self, suffix: str) -> "Logger":
        child_name = f"{self.name}.{suffix}"
        return Logger(child_name)


logger = Logger()


class LogContext:
    def __init__(self, logger: Logger, context: str):
        self.logger = logger
        self.context = context
    
    def __enter__(self):
        self.logger.info(f"Starting: {self.context}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.logger.info(f"Completed: {self.context}")
        else:
            self.logger.error(f"Failed: {self.context} - {exc_val}")
    
    def debug(self, message: str, *args, **kwargs):
        self.logger.debug(f"[{self.context}] {message}", *args, **kwargs)
    
    def info(self, message: str, *args, **kwargs):
        self.logger.info(f"[{self.context}] {message}", *args, **kwargs)
    
    def warning(self, message: str, *args, **kwargs):
        self.logger.warning(f"[{self.context}] {message}", *args, **kwargs)
    
    def error(self, message: str, *args, **kwargs):
        self.logger.error(f"[{self.context}] {message}", *args, **kwargs)


def get_logger(name: Optional[str] = None) -> Logger:
    if name:
        return Logger(name)
    return logger


def log_context(context: str, logger: Optional[Logger] = None) -> LogContext:
    if logger is None:
        logger = get_logger()
    return LogContext(logger, context)
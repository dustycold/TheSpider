#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
统一异常处理模块

定义项目中使用的所有自定义异常类和错误处理工具
"""

from typing import Optional, Dict, Any
import traceback
import logging

logger = logging.getLogger(__name__)


class SpiderError(Exception):
    """
    爬虫基础异常类
    
    所有自定义爬虫异常都应继承此类
    """
    
    def __init__(self, message: str, error_code: int = 1000, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.error_code = error_code
        self.details = details or {}
        self.timestamp = None
        self.url = None
    
    def to_dict(self) -> Dict[str, Any]:
        """将异常转换为字典格式"""
        return {
            'error_code': self.error_code,
            'message': str(self),
            'details': self.details,
            'url': self.url
        }


class NetworkError(SpiderError):
    """网络相关异常"""
    
    def __init__(self, message: str, url: str = None, status_code: int = None):
        super().__init__(message, error_code=1001)
        self.url = url
        self.status_code = status_code
        self.details['url'] = url
        self.details['status_code'] = status_code


class SSLError(NetworkError):
    """SSL相关异常"""
    
    def __init__(self, message: str, url: str = None):
        super().__init__(message, url=url, status_code=None)
        self.error_code = 1002


class TimeoutError(NetworkError):
    """超时异常"""
    
    def __init__(self, message: str, url: str = None, timeout: float = None):
        super().__init__(message, url=url, status_code=None)
        self.error_code = 1003
        self.timeout = timeout
        self.details['timeout'] = timeout


class TooManyRedirectsError(NetworkError):
    """重定向过多异常"""
    
    def __init__(self, message: str, url: str = None):
        super().__init__(message, url=url, status_code=None)
        self.error_code = 1004


class ParseError(SpiderError):
    """解析相关异常"""
    
    def __init__(self, message: str, url: str = None, parser: str = None):
        super().__init__(message, error_code=2001)
        self.url = url
        self.parser = parser
        self.details['url'] = url
        self.details['parser'] = parser


class ValidationError(SpiderError):
    """验证相关异常"""
    
    def __init__(self, message: str, field: str = None, value: Any = None):
        super().__init__(message, error_code=3001)
        self.field = field
        self.value = value
        self.details['field'] = field
        self.details['value'] = value


class StorageError(SpiderError):
    """存储相关异常"""
    
    def __init__(self, message: str, filepath: str = None, operation: str = None):
        super().__init__(message, error_code=4001)
        self.filepath = filepath
        self.operation = operation
        self.details['filepath'] = filepath
        self.details['operation'] = operation


class ConfigurationError(SpiderError):
    """配置相关异常"""
    
    def __init__(self, message: str, config_key: str = None):
        super().__init__(message, error_code=5001)
        self.config_key = config_key
        self.details['config_key'] = config_key


class RateLimitError(NetworkError):
    """限流相关异常"""
    
    def __init__(self, message: str, url: str = None, retry_after: int = None):
        super().__init__(message, url=url, status_code=429)
        self.error_code = 1005
        self.retry_after = retry_after
        self.details['retry_after'] = retry_after


class AuthError(NetworkError):
    """认证相关异常"""
    
    def __init__(self, message: str, url: str = None):
        super().__init__(message, url=url, status_code=401)
        self.error_code = 1006


class PermissionError(NetworkError):
    """权限相关异常"""
    
    def __init__(self, message: str, url: str = None):
        super().__init__(message, url=url, status_code=403)
        self.error_code = 1007


def handle_exception(e: Exception, context: str = "unknown") -> Dict[str, Any]:
    """
    统一异常处理函数
    
    将异常转换为标准化的错误信息字典，并记录日志
    
    Args:
        e: 异常对象
        context: 上下文信息（用于日志记录）
    
    Returns:
        标准化的错误信息字典
    """
    error_info = {
        'type': type(e).__name__,
        'message': str(e),
        'context': context,
        'traceback': traceback.format_exc()
    }
    
    # 记录日志
    logger.error(f"Exception in {context}: {type(e).__name__} - {str(e)}")
    logger.debug(f"Traceback:\n{traceback.format_exc()}")
    
    # 如果是自定义异常，提取更多信息
    if isinstance(e, SpiderError):
        error_info.update(e.to_dict())
    
    return error_info


def log_error(error_info: Dict[str, Any], level: str = 'error') -> None:
    """
    记录错误日志
    
    Args:
        error_info: 错误信息字典
        level: 日志级别（error, warning, info, debug）
    """
    log_method = getattr(logger, level.lower(), logger.error)
    
    message = f"Error [{error_info.get('error_code', 'N/A')}]: {error_info.get('message', '')}"
    if 'url' in error_info:
        message += f" | URL: {error_info['url']}"
    if 'context' in error_info:
        message += f" | Context: {error_info['context']}"
    
    log_method(message)


def wrap_exception(func):
    """
    异常包装装饰器
    
    将函数中抛出的异常转换为统一的SpiderError
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except SpiderError:
            raise  # 已经是自定义异常，直接抛出
        except requests.exceptions.SSLError as e:
            raise SSLError(str(e), url=kwargs.get('url'))
        except requests.exceptions.Timeout as e:
            raise TimeoutError(str(e), url=kwargs.get('url'))
        except requests.exceptions.TooManyRedirects as e:
            raise TooManyRedirectsError(str(e), url=kwargs.get('url'))
        except requests.exceptions.HTTPError as e:
            status_code = None
            url = kwargs.get('url')
            if hasattr(e, 'response') and e.response:
                status_code = e.response.status_code
                url = e.response.url
            if status_code == 429:
                raise RateLimitError(str(e), url=url)
            elif status_code == 401:
                raise AuthError(str(e), url=url)
            elif status_code == 403:
                raise PermissionError(str(e), url=url)
            else:
                raise NetworkError(str(e), url=url, status_code=status_code)
        except requests.exceptions.RequestException as e:
            raise NetworkError(str(e), url=kwargs.get('url'))
        except ValueError as e:
            raise ValidationError(str(e))
        except Exception as e:
            raise SpiderError(f"Unexpected error: {str(e)}")
    
    return wrapper


def safe_execute(func, default=None, *args, **kwargs):
    """
    安全执行函数，捕获所有异常并返回默认值
    
    Args:
        func: 要执行的函数
        default: 异常时返回的默认值
        *args: 函数参数
        **kwargs: 函数关键字参数
    
    Returns:
        函数执行结果或默认值
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        logger.error(f"Safe execute failed for {func.__name__}: {str(e)}")
        return default


# 错误代码映射
ERROR_CODES = {
    1000: '通用爬虫错误',
    1001: '网络错误',
    1002: 'SSL错误',
    1003: '超时错误',
    1004: '重定向过多',
    1005: '限流错误',
    1006: '认证错误',
    1007: '权限错误',
    2001: '解析错误',
    3001: '验证错误',
    4001: '存储错误',
    5001: '配置错误'
}


def get_error_message(error_code: int) -> str:
    """
    根据错误代码获取错误消息
    
    Args:
        error_code: 错误代码
    
    Returns:
        错误消息
    """
    return ERROR_CODES.get(error_code, '未知错误')
import requests
from abc import ABC, abstractmethod
import traceback
import time
from urllib.parse import urlparse

try:
    import asyncio
    import aiohttp
    HAS_ASYNC = True
except ImportError:
    HAS_ASYNC = False

from typing import List, Dict, Any, Optional, Tuple, Callable
from bs4 import BeautifulSoup
from utils import get_logger, build_headers, random_delay, safe_get
from config import config
from exceptions import (
    SpiderError, NetworkError, SSLError, TimeoutError, 
    TooManyRedirectsError, ParseError, ValidationError,
    handle_exception, safe_execute
)


class BaseSpider(ABC):
    """
    爬虫基类 - 提供通用的爬虫功能
    
    功能特性：
    - 会话管理和连接池
    - SSL安全验证
    - 自动重试机制
    - 速率限制
    - 进度回调支持
    - 线程安全数据管理
    """
    
    def __init__(self, name: str):
        self.name = name
        self.logger = get_logger(name)
        self.session = None
        self.headers = build_headers()
        self.timeout = safe_get(config, 'request.timeout', 30)
        self.retry_count = safe_get(config, 'request.retry_count', 3)
        self.retry_delay = safe_get(config, 'request.retry_delay', 2)
        self.delay = safe_get(config, 'spider.delay', 1)
        self.data = []
        self._running = False
        self._last_request_time = 0
        self._progress_callback = None
        self._total_tasks = 0
        self._completed_tasks = 0
    
    def __enter__(self):
        self._init_session()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self._cleanup()
    
    def set_progress_callback(self, callback: Callable[[int, int, str], None]):
        """
        设置进度回调函数
        
        Args:
            callback: 回调函数，接收三个参数：已完成数、总数、消息
        """
        self._progress_callback = callback
    
    def _update_progress(self, completed: int = None, total: int = None, message: str = ""):
        """更新进度并调用回调"""
        if completed is not None:
            self._completed_tasks = completed
        if total is not None:
            self._total_tasks = total
        
        if self._progress_callback:
            try:
                self._progress_callback(self._completed_tasks, self._total_tasks, message)
            except Exception as e:
                self.logger.warning(f"Progress callback error: {e}")
    
    def _init_session(self):
        """
        初始化会话，添加安全配置和性能优化
        
        安全改进：
        - 始终启用SSL验证
        - 不允许降级验证
        - 配置安全的重试策略
        
        性能优化：
        - 配置连接池大小
        - 设置TCP连接超时
        - 启用HTTP Keep-Alive
        - 配置最大重试次数
        """
        try:
            if self.session:
                self.session.close()
            
            self.session = requests.Session()
            self.session.headers.update(self.headers)
            
            # 配置会话安全选项
            self.session.verify = True  # 始终启用SSL验证
            self.session.trust_env = False  # 禁用环境变量代理
            
            # 性能优化：配置连接池
            from requests.adapters import HTTPAdapter
            from requests.packages.urllib3.util.retry import Retry
            
            retry_strategy = Retry(
                total=0,  # 重试统一由 _request 的循环控制，避免两层重试叠加放大请求量
                backoff_factor=0,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["HEAD", "GET", "OPTIONS"],
                raise_on_status=False
            )
            
            # 配置连接池大小和超时
            adapter = HTTPAdapter(
                max_retries=retry_strategy,
                pool_connections=10,  # 最大并发连接数
                pool_maxsize=20,      # 连接池最大大小
                pool_block=False      # 连接池满时不阻塞
            )
            
            self.session.mount("https://", adapter)
            self.session.mount("http://", adapter)
            
            # 配置底层连接参数
            for scheme in ['http://', 'https://']:
                manager = self.session.adapters[scheme].manager
                manager.connection_pool_kw['timeout'] = self.timeout
            
            self.logger.debug("Session initialized successfully with connection pooling")
        except Exception as e:
            self.logger.error(f"Failed to initialize session: {str(e)}")
    
    def _cleanup(self):
        """安全清理资源"""
        try:
            if self.session:
                self.session.close()
                self.session = None
            self._running = False
            self.logger.debug("Resources cleaned up")
        except Exception as e:
            self.logger.error(f"Error during cleanup: {str(e)}")
    
    def _rate_limit(self):
        """速率限制，防止请求过快"""
        now = time.time()
        elapsed = now - self._last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request_time = time.time()
    
    def _validate_url(self, url: str) -> Tuple[bool, str]:
        """验证URL有效性"""
        try:
            parsed = urlparse(url)
            if not parsed.scheme or parsed.scheme not in ('http', 'https'):
                return False, "URL必须以http://或https://开头"
            if not parsed.netloc:
                return False, "URL域名无效"
            return True, ""
        except Exception as e:
            return False, f"URL解析失败: {str(e)}"
    
    def _request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """增强版请求方法，包含更多错误处理"""
        # 验证URL
        is_valid, msg = self._validate_url(url)
        if not is_valid:
            self.logger.error(f"Invalid URL: {msg}")
            return None
        
        # 速率限制
        self._rate_limit()
        
        # 未通过 with 使用（如直接 Spider(url).run()）时惰性创建会话，避免 session 为 None
        if self.session is None:
            self._init_session()
        if self.session is None:
            self.logger.error("Session unavailable, request aborted")
            return None
        
        for attempt in range(self.retry_count):
            try:
                self.logger.debug(f"Request attempt {attempt + 1}/{self.retry_count}: {url}")
                
                response = self.session.request(
                    method, 
                    url, 
                    timeout=self.timeout,
                    allow_redirects=True,
                    **kwargs
                )
                
                # 检查响应编码：requests 对无 charset 的 text/html 会按 ISO-8859-1 解码，
                # 中文站点会整体乱码，此处用响应体实际编码纠正
                declared = response.encoding
                if not declared or declared.lower() in ('iso-8859-1', 'latin-1', 'ascii'):
                    response.encoding = response.apparent_encoding or 'utf-8'
                
                response.raise_for_status()
                self.logger.debug(f"Request successful: {response.status_code}")
                return response
                
            except requests.exceptions.HTTPError as e:
                status_code = getattr(e.response, 'status_code', None)
                if status_code and 400 <= status_code < 500 and status_code != 429:
                    # 4xx 属客户端错误，重试无意义，直接失败
                    self.logger.warning(f"HTTP {status_code}, 不再重试: {url}")
                    break
                self.logger.warning(f"HTTP error (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                if attempt < self.retry_count - 1:
                    random_delay(self.retry_delay, self.retry_delay * 2)
                
            except requests.exceptions.SSLError as e:
                self.logger.warning(f"SSL error (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                # SSL错误不应该降级验证，而是记录错误并继续重试
                if attempt < self.retry_count - 1:
                    random_delay(self.retry_delay, self.retry_delay * 2)
                else:
                    self.logger.error("SSL verification failed after all retries. The site may have an invalid certificate.")
                    
            except requests.exceptions.Timeout as e:
                self.logger.warning(f"Timeout (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                if attempt < self.retry_count - 1:
                    random_delay(self.retry_delay * 2, self.retry_delay * 4)
                    
            except requests.exceptions.TooManyRedirects as e:
                self.logger.warning(f"Too many redirects (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                break  # 重定向过多通常无法通过重试解决
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                if attempt < self.retry_count - 1:
                    random_delay(self.retry_delay, self.retry_delay * 2)
                    
            except Exception as e:
                self.logger.error(f"Unexpected error (attempt {attempt + 1}/{self.retry_count}): {str(e)}")
                self.logger.debug(f"Traceback: {traceback.format_exc()}")
                if attempt < self.retry_count - 1:
                    random_delay(self.retry_delay, self.retry_delay * 2)
        
        self.logger.error(f"All {self.retry_count} attempts failed for: {url}")
        return None
    
    async def _async_request(self, url: str, session: 'aiohttp.ClientSession') -> Optional[str]:
        """
        异步请求方法 - 安全性增强版本
        
        安全改进：
        - 默认启用SSL验证
        - 添加URL验证
        - 增强错误处理
        """
        if not HAS_ASYNC:
            self.logger.error("Async support not available")
            return None
        
        # 验证URL
        is_valid, msg = self._validate_url(url)
        if not is_valid:
            self.logger.error(f"Invalid URL: {msg}")
            return None
        
        try:
            # 始终启用SSL验证，不允许降级
            async with session.get(url, timeout=self.timeout, ssl=True) as response:
                response.raise_for_status()
                return await response.text()
        except aiohttp.ClientSSLError as e:
            self.logger.error(f"SSL error in async request: {str(e)}")
        except asyncio.TimeoutError:
            self.logger.error(f"Async request timeout: {url}")
        except aiohttp.ClientResponseError as e:
            self.logger.error(f"HTTP error in async request: {e.status} - {str(e)}")
        except Exception as e:
            self.logger.error(f"Async request failed: {str(e)}")
        
        return None
    
    def get_soup(self, url: str, parser: str = 'lxml') -> Optional[BeautifulSoup]:
        """获取BeautifulSoup对象，增加异常处理"""
        try:
            response = self._request(url)
            if response:
                try:
                    return BeautifulSoup(response.text, parser)
                except Exception as e:
                    self.logger.error(f"Failed to parse HTML: {str(e)}")
                    # 尝试其他解析器
                    try:
                        return BeautifulSoup(response.text, 'html.parser')
                    except Exception as e2:
                        self.logger.error(f"Failed to parse HTML with fallback parser: {str(e2)}")
            return None
        except Exception as e:
            self.logger.error(f"Error in get_soup: {str(e)}")
            return None
    
    @abstractmethod
    def parse(self, html: str) -> List[Dict[str, Any]]:
        """
        解析HTML内容
        
        Args:
            html: HTML字符串
            
        Returns:
            解析后的数据列表
        """
        pass
    
    @abstractmethod
    def run(self) -> List[Dict[str, Any]]:
        """
        运行爬虫
        
        Returns:
            爬取的数据列表
        """
        pass
    
    def add_data(self, item: Dict[str, Any]) -> None:
        """线程安全的数据添加"""
        if isinstance(item, dict):
            self.data.append(item)
    
    def get_data(self) -> List[Dict[str, Any]]:
        """获取数据副本，防止外部修改"""
        return list(self.data)
    
    def clear_data(self) -> None:
        """清空数据"""
        self.data.clear()
        self._completed_tasks = 0
        self._total_tasks = 0
    
    def is_running(self) -> bool:
        """检查爬虫是否正在运行"""
        return self._running
    
    def stop(self):
        """停止爬虫"""
        self._running = False
        self.logger.info("Spider stopped")

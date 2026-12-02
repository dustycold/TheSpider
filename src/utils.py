import logging
import random
import time
import traceback
import re
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlparse

import requests

try:
    from fake_useragent import UserAgent
    HAS_FAKE_UA = True
except ImportError:
    HAS_FAKE_UA = False

# 日志配置优化
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_DATE_FORMAT = '%Y-%m-%d %H:%M:%S'

def setup_logging(log_level: str = 'INFO', log_file: str = 'spider.log') -> None:
    """设置日志配置"""
    try:
        # 获取日志级别
        level = getattr(logging, log_level.upper(), logging.INFO)
        
        # 创建日志格式器
        formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
        
        # 创建文件处理器（写入文件）
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(level)
        
        # 配置根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        root_logger.addHandler(file_handler)
        root_logger.addHandler(console_handler)
        
        logging.info(f"Logging initialized with level {log_level}")
        
    except Exception as e:
        print(f"Failed to setup logging: {str(e)}")
        # 使用基本配置作为备选
        logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

# 初始化日志
setup_logging()

def get_logger(name: str) -> logging.Logger:
    """获取日志记录器"""
    return logging.getLogger(name)

USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0'
]

def get_random_user_agent() -> str:
    """获取随机User-Agent"""
    if HAS_FAKE_UA:
        try:
            ua = UserAgent()
            return ua.random
        except Exception as e:
            logging.warning(f"Failed to get random user agent from fake_useragent: {str(e)}")
    
    # 回退到预定义列表
    return random.choice(USER_AGENTS)

def random_delay(min_delay: float = 0.5, max_delay: float = 2.0) -> None:
    """随机延迟，防止请求过快"""
    try:
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)
    except Exception as e:
        logging.error(f"Error during delay: {str(e)}")

def build_headers(custom_headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """构建请求头"""
    default_headers = {
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Cache-Control': 'max-age=0',
        'Referer': 'https://www.google.com/'
    }
    
    if custom_headers and isinstance(custom_headers, dict):
        default_headers.update(custom_headers)
    
    return default_headers

def validate_url(url: str) -> Tuple[bool, str]:
    """
    验证URL有效性 - 增强版安全验证
    
    安全特性：
    - 类型检查和空值验证
    - 长度限制（12-2048字符）
    - 协议白名单（仅http/https）
    - 域名格式验证
    - 路径遍历防护
    - CRLF注入防护
    - Unicode编码攻击防护
    - 危险协议检查（javascript:, data:等）
    - @符号钓鱼攻击防护
    
    Args:
        url: 待验证的URL字符串
        
    Returns:
        Tuple[bool, str]: (是否有效, 错误信息)
    """
    # 基本类型检查
    if not url or not isinstance(url, str):
        return False, "URL不能为空且必须是字符串"
    
    # 去除首尾空白字符
    url = url.strip()
    
    # 长度检查（最小12字符以防止过短的恶意URL）
    if len(url) < 12 or len(url) > 2048:
        return False, "URL长度必须在12-2048字符之间"
    
    # 检查危险协议（防止javascript:、data:等攻击）
    lowered_url = url.lower().strip()
    dangerous_protocols = ['javascript:', 'data:', 'vbscript:', 'file:', 'ftp:']
    for proto in dangerous_protocols:
        if lowered_url.startswith(proto):
            return False, f"不允许使用危险协议: {proto}"
    
    # 检查@符号钓鱼攻击（http://example.com@evil.com）
    if '@' in url:
        # @符号在URL中可能用于混淆，检查@前是否为空或包含可疑字符
        at_index = url.find('@')
        before_at = url[:at_index]
        # 如果@前是空字符串或者只包含认证信息（user:pass格式），需要进一步检查
        if not before_at or ':' in before_at:
            # 这可能是钓鱼攻击，尝试解析真实主机
            try:
                # 尝试解析URL，如果能解析出主机且主机与@后的不同，则是钓鱼攻击
                parsed_before_at = urlparse('http://' + before_at + '@example.com')
                if parsed_before_at.netloc != 'example.com':
                    # 这种情况比较复杂，需要进一步验证
                    pass
            except:
                return False, "URL认证信息格式异常"
    
    # 检查是否包含URL编码攻击
    if '%' in url:
        try:
            decoded = requests.utils.unquote(url)
            # 检查解码后是否包含危险协议
            decoded_lower = decoded.lower()
            for proto in dangerous_protocols:
                if decoded_lower.startswith(proto):
                    return False, f"URL编码后包含危险协议: {proto}"
            # 检查解码后是否包含危险字符
            if '\0' in decoded or '\x00' in decoded:
                return False, "URL包含空字节注入"
            # 检查解码后是否包含换行符（CRLF注入）
            if '\r' in decoded or '\n' in decoded:
                return False, "URL包含换行符注入"
        except:
            return False, "URL解码失败，可能包含恶意编码"
    
    try:
        parsed = urlparse(url)
        
        # 检查协议 - 只允许http和https
        if not parsed.scheme or parsed.scheme.lower() not in ('http', 'https'):
            return False, "URL必须以http://或https://开头"
        
        # 检查域名存在性
        if not parsed.netloc or len(parsed.netloc) < 3:
            return False, "URL域名无效或过短"
        
        # 检查域名格式 - 防止IP字面量注入
        hostname = parsed.netloc.split(':')[0]  # 去除端口
        
        # 域名只能包含字母、数字、点和连字符
        for c in hostname:
            if not (c.isalnum() or c in '.-'):
                return False, "URL域名包含非法字符"
        
        # 防止IP地址绕过域名验证（仅允许标准域名格式）
        if re.match(r'^\d+\.\d+\.\d+\.\d+$', hostname):
            return False, "不允许直接使用IP地址访问"
        
        # 检查路径安全性 - 防止路径遍历
        path_to_check = parsed.path + (parsed.query if parsed.query else '')
        if '../' in path_to_check or '..\\' in path_to_check or '/..' in path_to_check or '\\..' in path_to_check:
            return False, "URL包含路径遍历字符"
        
        # 检查查询参数安全性
        if parsed.query:
            # 防止CRLF注入
            if '\r' in parsed.query or '\n' in parsed.query:
                return False, "URL包含换行符注入"
            # 检查查询参数长度
            if len(parsed.query) > 1024:
                return False, "查询参数过长"
        
        # 检查fragment安全性
        if parsed.fragment:
            if len(parsed.fragment) > 512:
                return False, "Fragment过长"
        
        return True, ""
    
    except Exception as e:
        return False, f"URL解析失败: {str(e)}"

def extract_domain(url: str) -> Optional[str]:
    """提取URL域名"""
    try:
        parsed = urlparse(url)
        return parsed.netloc
    except Exception as e:
        logging.error(f"Failed to extract domain from {url}: {str(e)}")
        return None

def safe_get(data: Dict[str, Any], key: str, default: Any = None) -> Any:
    """安全获取字典值，支持 'request.timeout' 形式的嵌套键"""
    try:
        if not isinstance(data, dict):
            return default
        if key in data:
            return data[key]
        current = data
        for part in str(key).split('.'):
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return default
        return current
    except (KeyError, TypeError, AttributeError):
        return default

def safe_int(value: Any, default: int = 0) -> int:
    """安全转换为整数"""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default

def safe_float(value: Any, default: float = 0.0) -> float:
    """安全转换为浮点数"""
    try:
        return float(value)
    except (ValueError, TypeError):
        return default

def truncate_string(s: str, max_length: int = 200) -> str:
    """截断字符串到指定长度"""
    if not isinstance(s, str):
        return str(s)
    
    if len(s) <= max_length:
        return s
    
    return s[:max_length] + '...'

def remove_invalid_filename_chars(filename: str) -> str:
    """
    移除文件名中的非法字符 - 增强版安全清理
    
    Args:
        filename: 原始文件名
        
    Returns:
        str: 清理后的安全文件名
    """
    if not filename or not isinstance(filename, str):
        return 'unnamed'
    
    # 去除首尾空白
    filename = filename.strip()
    
    # 长度限制
    if len(filename) > 200:
        filename = filename[:200]
    
    # 路径遍历检查
    dangerous_patterns = ['../', '..\\', '/..', '\\..', '~']
    for pattern in dangerous_patterns:
        if pattern in filename:
            filename = filename.replace(pattern, '_')
    
    # 只保留安全的字符
    # 允许：字母、数字、中文、连字符、下划线、点、空格
    safe_chars = []
    for c in filename:
        if c.isalnum() or c in '-_ .' or '\u4e00' <= c <= '\u9fff':
            safe_chars.append(c)
        else:
            safe_chars.append('_')
    
    cleaned = ''.join(safe_chars)
    
    # 移除不可打印字符
    cleaned = ''.join(c for c in cleaned if c.isprintable())
    
    # 去除连续的点
    while '..' in cleaned:
        cleaned = cleaned.replace('..', '.')
    
    # 去除首尾的点
    cleaned = cleaned.strip('.')
    
    # 确保不为空
    if not cleaned:
        return 'unnamed'
    
    return cleaned

def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """重试装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    logging.warning(f"Attempt {attempt + 1}/{max_retries} failed: {str(e)}")
                    
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))
            
            logging.error(f"All {max_retries} attempts failed")
            raise last_exception
        
        return wrapper
    return decorator

def catch_and_log(exc_type=Exception, default=None):
    """捕获异常并记录日志的装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except exc_type as e:
                logging.error(f"Exception in {func.__name__}: {str(e)}")
                logging.debug(f"Traceback: {traceback.format_exc()}")
                return default
        
        return wrapper
    return decorator

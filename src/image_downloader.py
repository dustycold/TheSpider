"""
图片下载器模块 - 提供稳定、高效的图片爬取功能

功能特性：
- 支持单图片和批量图片下载
- 完善的网络请求处理（超时、重试、代理）
- 反爬机制应对（随机User-Agent、请求间隔、referer伪装）
- 图片格式验证和尺寸过滤
- 安全的文件路径处理
- 详细的日志记录和错误追踪
"""

import os
import re
import time
import random
import logging
from typing import List, Dict, Tuple, Optional, Union
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utils import get_random_user_agent, remove_invalid_filename_chars, validate_url

# 配置日志
logger = logging.getLogger(__name__)

# 支持的图片格式
SUPPORTED_FORMATS = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.svg')

# 图片MIME类型映射
IMAGE_MIME_TYPES = {
    'image/jpeg': '.jpg',
    'image/jpg': '.jpg',
    'image/png': '.png',
    'image/gif': '.gif',
    'image/webp': '.webp',
    'image/bmp': '.bmp',
    'image/tiff': '.tiff',
    'image/svg+xml': '.svg'
}


class ImageDownloader:
    """
    图片下载器类
    
    提供稳定、高效的图片爬取功能，包含完善的错误处理和反爬机制。
    """
    
    def __init__(self, 
                 save_dir: str = './downloaded_images',
                 timeout: int = 30,
                 max_retries: int = 3,
                 delay_range: Tuple[float, float] = (0.5, 2.0),
                 proxy: Optional[str] = None):
        """
        初始化图片下载器
        
        Args:
            save_dir: 图片保存目录
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            delay_range: 请求间隔范围（秒）
            proxy: 代理服务器地址
        """
        self.save_dir = save_dir
        self.timeout = timeout
        self.max_retries = max_retries
        self.delay_range = delay_range
        self.proxy = proxy
        
        # 创建请求会话
        self.session = self._create_session()
        
        # 统计信息
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0
        }
    
    def _create_session(self) -> requests.Session:
        """创建配置好的请求会话"""
        session = requests.Session()
        
        # 设置重试策略
        retry_strategy = Retry(
            total=self.max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        
        # 设置默认请求头
        session.headers.update({
            'User-Agent': get_random_user_agent(),
            'Accept': 'image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Referer': 'https://www.google.com/'
        })
        
        # 设置代理
        if self.proxy:
            session.proxies = {
                'http': self.proxy,
                'https': self.proxy
            }
        
        return session
    
    def _get_random_headers(self, referer: str = None) -> Dict[str, str]:
        """获取随机请求头"""
        headers = {
            'User-Agent': get_random_user_agent(),
            'Accept': 'image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        if referer:
            headers['Referer'] = referer
        else:
            headers['Referer'] = 'https://www.google.com/'
        
        return headers
    
    def _extract_filename(self, url: str, content_type: str = None) -> str:
        """
        从URL提取文件名 - 安全性增强版本
        
        Args:
            url: 图片URL
            content_type: 内容类型（可选）
        
        Returns:
            str: 安全的文件名
        """
        try:
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            
            # 如果URL路径中没有文件名或包含路径遍历风险，尝试从查询参数提取
            if not filename or '.' not in filename or '..' in parsed.path:
                if parsed.query:
                    # 查找可能的文件名参数
                    for param in parsed.query.split('&'):
                        if '=' in param:
                            key, value = param.split('=', 1)
                            if key.lower() in ['filename', 'name', 'file']:
                                # 提取文件名并移除路径
                                filename = os.path.basename(value)
                                break
            
            # 如果还是没有有效的文件名，生成一个
            if not filename or '.' not in filename:
                filename = f'image_{int(time.time())}_{random.randint(1000, 9999)}'
            
            # 防止路径遍历攻击 - 再次确保文件名不包含路径
            filename = os.path.basename(filename)
            
            # 根据content_type确定扩展名
            if content_type and content_type in IMAGE_MIME_TYPES:
                ext = IMAGE_MIME_TYPES[content_type]
                name_part = os.path.splitext(filename)[0]
                filename = name_part + ext if name_part else f'image_{int(time.time())}{ext}'
            
            # 清理文件名 - 使用工具函数
            safe_filename = remove_invalid_filename_chars(filename)
            
            # 确保文件名不为空
            if not safe_filename or safe_filename == 'unnamed':
                safe_filename = f'image_{int(time.time())}_{random.randint(1000, 9999)}.jpg'
            
            return safe_filename
        
        except Exception as e:
            logger.error(f"Failed to extract filename from {url}: {str(e)}")
            return f'image_{int(time.time())}_{random.randint(1000, 9999)}.jpg'
    
    def _validate_image_content(self, 
                               content: bytes, 
                               min_width: int = 0, 
                               min_height: int = 0) -> Tuple[bool, str, Optional[Tuple[int, int]]]:
        """
        验证图片内容
        
        Args:
            content: 图片字节数据
            min_width: 最小宽度
            min_height: 最小高度
        
        Returns:
            Tuple[bool, str, Optional[Tuple[int, int]]]: (是否有效, 错误信息, 尺寸)
        """
        try:
            from PIL import Image
            import io
            
            # 检查最小数据量（至少100字节才可能是有效图片）
            if len(content) < 100:
                return False, "图片数据过小", None
            
            # 尝试打开图片
            image = Image.open(io.BytesIO(content))
            width, height = image.size
            image.close()
            
            # 检查尺寸
            if min_width > 0 and width < min_width:
                return False, f"宽度不足: {width} < {min_width}", (width, height)
            
            if min_height > 0 and height < min_height:
                return False, f"高度不足: {height} < {min_height}", (width, height)
            
            return True, "", (width, height)
        
        except ImportError:
            # PIL未安装，跳过尺寸验证
            return True, "PIL未安装，跳过尺寸验证", None
        except Exception as e:
            return False, f"图片验证失败: {str(e)}", None
    
    def download_image(self, 
                       url: str, 
                       save_dir: Optional[str] = None,
                       min_width: int = 0, 
                       min_height: int = 0,
                       format_filter: str = '全部',
                       callback=None) -> Tuple[bool, str, Optional[str]]:
        """
        下载单张图片
        
        Args:
            url: 图片URL
            save_dir: 保存目录（默认为初始化时的目录）
            min_width: 最小宽度
            min_height: 最小高度
            format_filter: 格式过滤（全部/jpg/png/gif/webp/bmp）
            callback: 进度回调函数
            
        Returns:
            Tuple[bool, str, Optional[str]]: (是否成功, 消息, 保存路径)
        """
        # 使用默认保存目录
        if save_dir is None:
            save_dir = self.save_dir
        
        # 验证URL
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            return False, f"URL无效: {error_msg}", None
        
        # 随机延迟，避免请求过快
        time.sleep(random.uniform(*self.delay_range))
        
        try:
            # 更新请求头（每次请求使用不同的User-Agent）
            headers = self._get_random_headers(referer=url)
            
            # 发送请求
            response = self.session.get(
                url,
                headers=headers,
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()
            
            # 检查内容类型
            content_type = response.headers.get('content-type', '').lower()
            
            # 验证是否为图片
            if 'image' not in content_type:
                response.close()
                return False, f"非图片内容: {content_type}", None
            
            # 格式过滤
            if format_filter != '全部':
                if format_filter not in content_type:
                    response.close()
                    return False, f"格式不符: {content_type}", None
            
            # 读取图片数据
            image_data = response.content
            response.close()
            
            # 验证图片内容
            is_valid, valid_msg, size = self._validate_image_content(
                image_data, min_width, min_height
            )
            if not is_valid:
                return False, valid_msg, None            
            # 生成文件名
            filename = self._extract_filename(url, content_type)
            
            # 确保保存目录存在
            os.makedirs(save_dir, exist_ok=True)
            
            # 保存文件
            save_path = os.path.join(save_dir, filename)
            
            # 处理文件名冲突
            counter = 1
            original_path = save_path
            while os.path.exists(save_path):
                name, ext = os.path.splitext(original_path)
                save_path = f"{name}_{counter}{ext}"
                counter += 1
            
            with open(save_path, 'wb') as f:
                f.write(image_data)
            
            # 调用回调
            if callback:
                callback('success', url, save_path, size)
            
            logger.info(f"图片下载成功: {url} -> {save_path}")
            return True, f"下载成功: {filename}", save_path
        
        except requests.exceptions.RequestException as e:
            error_msg = f"网络请求失败: {str(e)}"
            logger.error(f"{error_msg} - URL: {url}")
            if callback:
                callback('failed', url, None, None)
            return False, error_msg, None
        except Exception as e:
            error_msg = f"下载失败: {str(e)}"
            logger.error(f"{error_msg} - URL: {url}")
            if callback:
                callback('failed', url, None, None)
            return False, error_msg, None
    
    def download_images(self, 
                       urls: List[str],
                       save_dir: Optional[str] = None,
                       min_width: int = 0,
                       min_height: int = 0,
                       format_filter: str = '全部',
                       progress_callback=None) -> Dict[str, Union[int, List[str]]]:
        """
        批量下载图片
        
        Args:
            urls: URL列表
            save_dir: 保存目录
            min_width: 最小宽度
            min_height: 最小高度
            format_filter: 格式过滤
            progress_callback: 进度回调函数
            
        Returns:
            Dict: 下载统计结果
        """
        results = {
            'total': len(urls),
            'success': 0,
            'failed': 0,
            'skipped': 0,
            'downloaded': [],
            'errors': []
        }
        
        # 使用默认保存目录
        if save_dir is None:
            save_dir = self.save_dir
        
        # 确保保存目录存在
        os.makedirs(save_dir, exist_ok=True)
        
        for idx, url in enumerate(urls):
            # 更新进度
            if progress_callback:
                progress = (idx / len(urls)) * 100
                progress_callback(progress, idx + 1, len(urls))
            
            # 下载图片
            success, message, save_path = self.download_image(
                url=url,
                save_dir=save_dir,
                min_width=min_width,
                min_height=min_height,
                format_filter=format_filter
            )
            
            if success:
                results['success'] += 1
                results['downloaded'].append(save_path)
            else:
                # 判断是失败还是跳过
                if any(keyword in message.lower() for keyword in ['格式不符', '尺寸不足', '非图片']):
                    results['skipped'] += 1
                else:
                    results['failed'] += 1
                results['errors'].append({'url': url, 'error': message})
        
        # 最终进度更新
        if progress_callback:
            progress_callback(100, len(urls), len(urls))
        
        logger.info(f"批量下载完成: {results['success']}成功, {results['failed']}失败, {results['skipped']}跳过")
        return results
    
    def close(self):
        """关闭会话"""
        try:
            self.session.close()
        except Exception as e:
            logger.warning(f"关闭会话时出错: {str(e)}")
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# 独立函数接口
def download_single_image(url: str, 
                         save_dir: str = './downloaded_images',
                         **kwargs) -> Tuple[bool, str, Optional[str]]:
    """
    下载单张图片（便捷函数）
    
    Args:
        url: 图片URL
        save_dir: 保存目录
        **kwargs: 其他参数传递给ImageDownloader
    
    Returns:
        Tuple[bool, str, Optional[str]]
    """
    with ImageDownloader(save_dir=save_dir, **kwargs) as downloader:
        return downloader.download_image(url)


def download_multiple_images(urls: List[str],
                            save_dir: str = './downloaded_images',
                            **kwargs) -> Dict:
    """
    批量下载图片（便捷函数）
    
    Args:
        urls: URL列表
        save_dir: 保存目录
        **kwargs: 其他参数传递给ImageDownloader
    
    Returns:
        Dict: 下载统计结果
    """
    with ImageDownloader(save_dir=save_dir, **kwargs) as downloader:
        return downloader.download_images(urls)

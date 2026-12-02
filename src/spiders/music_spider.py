from spider_base import BaseSpider
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional, Callable
import re
import os
import requests
import time
import hashlib


class MusicSpider(BaseSpider):
    """
    音乐爬虫 - 支持多个音乐网站的解析和下载
    
    功能特性：
    - 网站识别：自动识别酷我音乐、酷狗音乐、虾米音乐等网站
    - 通用解析：对未知网站提供通用解析支持
    - 进度回调：支持实时进度监控
    - 文件下载：支持音频文件的提取和下载
    - 异常处理：增强的网络中断、权限限制处理
    - 去重机制：避免重复爬取相同内容
    """
    
    def __init__(self, url: str, download_path: str = 'downloads/music'):
        super().__init__('MusicSpider')
        self.url = url
        self.download_path = download_path
        self._progress_callback = None
        self._downloaded_count = 0
        self._total_count = 0
        os.makedirs(download_path, exist_ok=True)
        self._content_hashes = set()
    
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
            self._downloaded_count = completed
        if total is not None:
            self._total_count = total
        
        if self._progress_callback:
            try:
                self._progress_callback(self._downloaded_count, self._total_count, message)
            except Exception as e:
                self.logger.warning(f"Progress callback error: {e}")
    
    def _get_content_hash(self, content: str) -> str:
        """生成内容哈希用于去重"""
        return hashlib.md5(content.encode()).hexdigest()
    
    def parse(self, html: str) -> List[Dict[str, Any]]:
        """
        解析HTML内容，根据不同网站采用不同的解析策略
        
        Args:
            html: HTML字符串
            
        Returns:
            解析后的数据列表，包含歌曲信息
        """
        soup = BeautifulSoup(html, 'lxml')
        items = []
        
        if 'kuwo.cn' in self.url:
            items = self._parse_kuwo(html)
        elif 'kugou.com' in self.url:
            items = self._parse_kugou(html)
        elif 'xiami.com' in self.url:
            items = self._parse_xiami(html)
        else:
            items = self._parse_generic_music(html)
        
        return items
    
    def _parse_kuwo(self, html: str) -> List[Dict[str, Any]]:
        """解析酷我音乐页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        song_list = soup.find_all('div', class_='songlist-item')
        self._total_count = len(song_list)
        
        for index, song in enumerate(song_list):
            try:
                title_tag = song.find('a', class_='songName')
                artist_tag = song.find('a', class_='artistName')
                album_tag = song.find('a', class_='albumName')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'artist': artist_tag.get_text(strip=True) if artist_tag else '',
                    'album': album_tag.get_text(strip=True) if album_tag else '',
                    'source': '酷我音乐',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 首歌曲")
                
            except Exception as e:
                self.logger.warning(f"解析酷我音乐歌曲失败: {str(e)}")
                continue
        
        return items
    
    def _parse_kugou(self, html: str) -> List[Dict[str, Any]]:
        """解析酷狗音乐页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        song_list = soup.find_all('li', class_='clearfix')
        self._total_count = len(song_list)
        
        for index, song in enumerate(song_list):
            try:
                title_tag = song.find('a', class_='song_name')
                artist_tag = song.find('a', class_='singer_name')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'artist': artist_tag.get_text(strip=True) if artist_tag else '',
                    'album': '',
                    'source': '酷狗音乐',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 首歌曲")
                
            except Exception as e:
                self.logger.warning(f"解析酷狗音乐歌曲失败: {str(e)}")
                continue
        
        return items
    
    def _parse_xiami(self, html: str) -> List[Dict[str, Any]]:
        """解析虾米音乐页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        song_list = soup.find_all('div', class_='song-item')
        self._total_count = len(song_list)
        
        for index, song in enumerate(song_list):
            try:
                title_tag = song.find('h3', class_='song-title')
                artist_tag = song.find('p', class_='artist')
                album_tag = song.find('p', class_='album')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'artist': artist_tag.get_text(strip=True) if artist_tag else '',
                    'album': album_tag.get_text(strip=True) if album_tag else '',
                    'source': '虾米音乐',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 首歌曲")
                
            except Exception as e:
                self.logger.warning(f"解析虾米音乐歌曲失败: {str(e)}")
                continue
        
        return items
    
    def _parse_generic_music(self, html: str) -> List[Dict[str, Any]]:
        """通用音乐页面解析"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        all_items = soup.find_all('div', re.compile(r'(song|music|track)'))
        self._total_count = len(all_items)
        
        for index, item in enumerate(all_items):
            try:
                title = ''
                artist = ''
                download_url = ''
                
                title_tag = item.find(['h3', 'h4', 'a'], href=True)
                if title_tag:
                    title = title_tag.get_text(strip=True)
                
                artist_tag = item.find(['span', 'p'], class_=re.compile(r'(artist|singer)'))
                if artist_tag:
                    artist = artist_tag.get_text(strip=True)
                
                # 尝试查找下载链接
                download_tag = item.find('a', href=True, text=re.compile(r'(下载|download|mp3)', re.IGNORECASE))
                if download_tag:
                    download_url = download_tag['href']
                    if not download_url.startswith('http'):
                        download_url = requests.compat.urljoin(self.url, download_url)
                
                if title:
                    item_dict = {
                        'title': title,
                        'artist': artist,
                        'album': '',
                        'source': '通用解析',
                        'url': self.url,
                        'download_url': download_url
                    }
                    
                    # 去重检查
                    content_hash = self._get_content_hash(str(item_dict))
                    if content_hash not in self._content_hashes:
                        self._content_hashes.add(content_hash)
                        items.append(item_dict)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 项")
                
            except Exception as e:
                self.logger.warning(f"通用解析失败: {str(e)}")
                continue
        
        return items
    
    def _extract_download_urls(self, html: str) -> List[Dict[str, str]]:
        """
        从HTML中提取所有下载链接
        
        Args:
            html: HTML字符串
            
        Returns:
            下载链接列表，包含URL和名称
        """
        download_urls = []
        soup = BeautifulSoup(html, 'lxml')
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True).lower()
            
            # 判断是否为下载链接
            is_download = any(keyword in text for keyword in ['下载', 'download', 'mp3', 'music', '音频']) or \
                         any(keyword in href.lower() for keyword in ['download', 'mp3', 'audio', '.mp3', '.flac', '.wav'])
            
            if is_download:
                if not href.startswith('http'):
                    href = requests.compat.urljoin(self.url, href)
                
                download_urls.append({
                    'url': href,
                    'name': text or os.path.basename(href)
                })
        
        return download_urls
    
    def download_file(self, url: str, filename: str = None) -> str:
        """
        下载单个文件
        
        Args:
            url: 文件URL
            filename: 保存的文件名（可选）
            
        Returns:
            下载成功返回文件路径，失败返回空字符串
        """
        try:
            response = self._request(url, stream=True)
            if response:
                if not filename:
                    filename = os.path.basename(url)
                
                # 清理文件名中的非法字符
                filename = re.sub(r'[\\/*?:"<>|]', '_', filename)
                
                filepath = os.path.join(self.download_path, filename)
                
                # 检查文件是否已存在
                if os.path.exists(filepath):
                    self.logger.info(f"文件已存在，跳过: {filepath}")
                    return filepath
                
                with open(filepath, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                self._downloaded_count += 1
                self.logger.info(f"下载完成: {filepath}")
                return filepath
        except Exception as e:
            self.logger.error(f"下载失败 {url}: {str(e)}")
        
        return ''
    
    def download_all(self, html: str) -> List[str]:
        """
        下载页面中所有可下载的文件
        
        Args:
            html: HTML字符串
            
        Returns:
            已下载文件路径列表
        """
        download_urls = self._extract_download_urls(html)
        downloaded_files = []
        self._total_count = len(download_urls)
        self._downloaded_count = 0
        
        for index, item in enumerate(download_urls):
            self._update_progress(index, self._total_count, f"正在下载: {item['name']}")
            filepath = self.download_file(item['url'], item['name'])
            if filepath:
                downloaded_files.append(filepath)
            time.sleep(0.5)  # 添加延迟避免过载
        
        self._update_progress(self._total_count, self._total_count, "下载完成")
        return downloaded_files
    
    def run(self, download_files: bool = False) -> List[Dict[str, Any]]:
        """
        运行爬虫
        
        Args:
            download_files: 是否下载文件（默认False）
            
        Returns:
            爬取的数据列表
        """
        self.logger.info(f"开始爬取音乐: {self.url}")
        self.clear_data()
        self._content_hashes.clear()
        
        try:
            response = self._request(self.url)
            if response:
                items = self.parse(response.text)
                
                # 如果启用下载功能，下载页面中的文件
                if download_files:
                    downloaded = self.download_all(response.text)
                    self.logger.info(f"已下载 {len(downloaded)} 个文件")
                
                for item in items:
                    self.add_data(item)
                
                self.logger.info(f"成功爬取 {len(items)} 首歌曲")
                self._update_progress(len(items), len(items), "爬取完成")
            else:
                self.logger.error("获取页面失败")
                self._update_progress(0, 0, "获取页面失败")
                
        except Exception as e:
            self.logger.error(f"爬取过程出错: {str(e)}")
            self._update_progress(0, 0, f"爬取失败: {str(e)}")
        
        return self.get_data()
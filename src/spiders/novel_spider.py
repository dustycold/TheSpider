from spider_base import BaseSpider
from bs4 import BeautifulSoup
from typing import List, Dict, Any, Optional, Callable
import re
import time
import hashlib


class NovelSpider(BaseSpider):
    """
    小说爬虫 - 支持多个小说网站的解析
    
    功能特性：
    - 网站识别：自动识别起点中文网、纵横中文网、17K小说网、小说阅读网等网站
    - 通用解析：对未知网站提供通用解析支持
    - 进度回调：支持实时进度监控
    - 异常处理：增强的网络中断、权限限制处理
    - 去重机制：避免重复爬取相同内容
    """
    
    def __init__(self, url: str):
        super().__init__('NovelSpider')
        self.url = url
        self._progress_callback = None
        self._downloaded_count = 0
        self._total_count = 0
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
            解析后的数据列表，包含小说信息
        """
        soup = BeautifulSoup(html, 'lxml')
        items = []
        
        if 'qidian.com' in self.url:
            items = self._parse_qidian(html)
        elif 'zongheng.com' in self.url:
            items = self._parse_zongheng(html)
        elif '17k.com' in self.url:
            items = self._parse_17k(html)
        elif 'xiaoshuo.com' in self.url:
            items = self._parse_xiaoshuo(html)
        else:
            items = self._parse_generic_novel(html)
        
        return items
    
    def _parse_qidian(self, html: str) -> List[Dict[str, Any]]:
        """解析起点中文网页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        book_list = soup.find_all('div', class_='book-item')
        self._total_count = len(book_list)
        
        for index, book in enumerate(book_list):
            try:
                title_tag = book.find('h4')
                author_tag = book.find('a', class_='name')
                desc_tag = book.find('p', class_='desc')
                tag_tag = book.find('span', class_='tag')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'author': author_tag.get_text(strip=True) if author_tag else '',
                    'description': desc_tag.get_text(strip=True) if desc_tag else '',
                    'tags': tag_tag.get_text(strip=True) if tag_tag else '',
                    'source': '起点中文网',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 本小说")
                
            except Exception as e:
                self.logger.warning(f"解析起点中文网小说失败: {str(e)}")
                continue
        
        return items
    
    def _parse_zongheng(self, html: str) -> List[Dict[str, Any]]:
        """解析纵横中文网页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        book_list = soup.find_all('div', class_='book-item')
        self._total_count = len(book_list)
        
        for index, book in enumerate(book_list):
            try:
                title_tag = book.find('h3')
                author_tag = book.find('span', class_='author')
                desc_tag = book.find('p', class_='intro')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'author': author_tag.get_text(strip=True) if author_tag else '',
                    'description': desc_tag.get_text(strip=True) if desc_tag else '',
                    'tags': '',
                    'source': '纵横中文网',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 本小说")
                
            except Exception as e:
                self.logger.warning(f"解析纵横中文网小说失败: {str(e)}")
                continue
        
        return items
    
    def _parse_17k(self, html: str) -> List[Dict[str, Any]]:
        """解析17K小说网页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        book_list = soup.find_all('dl', class_='booklist')
        self._total_count = len(book_list)
        
        for index, book in enumerate(book_list):
            try:
                title_tag = book.find('dt').find('a') if book.find('dt') else None
                author_tag = book.find('dd', class_='author')
                desc_tag = book.find('dd', class_='intro')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'author': author_tag.get_text(strip=True) if author_tag else '',
                    'description': desc_tag.get_text(strip=True) if desc_tag else '',
                    'tags': '',
                    'source': '17K小说网',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 本小说")
                
            except Exception as e:
                self.logger.warning(f"解析17K小说网小说失败: {str(e)}")
                continue
        
        return items
    
    def _parse_xiaoshuo(self, html: str) -> List[Dict[str, Any]]:
        """解析小说阅读网页面"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        book_list = soup.find_all('div', class_='novel-item')
        self._total_count = len(book_list)
        
        for index, book in enumerate(book_list):
            try:
                title_tag = book.find('h2')
                author_tag = book.find('span', class_='writer')
                desc_tag = book.find('p', class_='summary')
                
                item = {
                    'title': title_tag.get_text(strip=True) if title_tag else '',
                    'author': author_tag.get_text(strip=True) if author_tag else '',
                    'description': desc_tag.get_text(strip=True) if desc_tag else '',
                    'tags': '',
                    'source': '小说阅读网',
                    'url': self.url
                }
                
                # 去重检查
                content_hash = self._get_content_hash(str(item))
                if content_hash not in self._content_hashes:
                    self._content_hashes.add(content_hash)
                    items.append(item)
                
                self._update_progress(index + 1, self._total_count, f"解析第 {index + 1} 本小说")
                
            except Exception as e:
                self.logger.warning(f"解析小说阅读网小说失败: {str(e)}")
                continue
        
        return items
    
    def _parse_generic_novel(self, html: str) -> List[Dict[str, Any]]:
        """通用小说页面解析"""
        items = []
        soup = BeautifulSoup(html, 'lxml')
        
        all_items = soup.find_all('div', re.compile(r'(novel|book|story)'))
        self._total_count = len(all_items)
        
        for index, item in enumerate(all_items):
            try:
                title = ''
                author = ''
                
                title_tag = item.find(['h2', 'h3', 'h4'], href=False)
                if title_tag:
                    title = title_tag.get_text(strip=True)
                
                author_tag = item.find(['span', 'a'], class_=re.compile(r'(author|writer)'))
                if author_tag:
                    author = author_tag.get_text(strip=True)
                
                if title:
                    item_dict = {
                        'title': title,
                        'author': author,
                        'description': '',
                        'tags': '',
                        'source': '通用解析',
                        'url': self.url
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
    
    def run(self) -> List[Dict[str, Any]]:
        """
        运行爬虫
        
        Returns:
            爬取的数据列表
        """
        self.logger.info(f"开始爬取小说: {self.url}")
        self.clear_data()
        self._content_hashes.clear()
        
        try:
            response = self._request(self.url)
            if response:
                items = self.parse(response.text)
                for item in items:
                    self.add_data(item)
                
                self.logger.info(f"成功爬取 {len(items)} 本小说")
                self._update_progress(len(items), len(items), "爬取完成")
            else:
                self.logger.error("获取页面失败")
                self._update_progress(0, 0, "获取页面失败")
                
        except Exception as e:
            self.logger.error(f"爬取过程出错: {str(e)}")
            self._update_progress(0, 0, f"爬取失败: {str(e)}")
        
        return self.get_data()
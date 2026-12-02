#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
增强版通用爬虫 - 支持深度爬取、断点续爬、进度监控
"""

import os
import json
import time
import hashlib
import threading
from typing import List, Dict, Any, Set, Callable, Optional
from urllib.parse import urljoin, urlparse
from collections import deque
from datetime import datetime

from spider_base import BaseSpider
from config import DATA_DIR
from bs4 import BeautifulSoup


class EnhancedGenericSpider(BaseSpider):
    """
    增强版通用爬虫
    
    功能特性：
    - 深度爬取：支持递归爬取链接，可设置最大深度
    - 断点续爬：保存爬取状态，支持从中断位置继续
    - 进度监控：实时进度回调，显示爬取进度
    - 异常处理：增强的网络中断、权限限制处理
    - 资源管理：连接池、内存管理优化
    - 去重机制：避免重复爬取相同URL
    - 完整性检查：确保数据完整性
    """
    
    def __init__(
        self,
        url: str,
        parse_options: List[str] = None,
        max_depth: int = 1,
        max_pages: int = 100,
        follow_links: bool = True,
        resume: bool = True,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ):
        super().__init__('EnhancedGenericSpider')
        self.url = url
        self.parse_options = parse_options or ['title', 'paragraphs', 'links']
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.follow_links = follow_links
        self.resume = resume
        self.progress_callback = progress_callback
        
        # 爬取状态管理
        self.visited_urls: Set[str] = set()
        self.pending_urls: deque = deque()
        self.queued_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()
        self.crawled_count = 0
        self.total_count = 0
        self.start_time = None
        
        # 断点续爬文件：放在应用数据目录，打包后 __file__ 可能位于只读或临时解压目录
        try:
            state_dir = os.path.join(DATA_DIR, 'cache')
            os.makedirs(state_dir, exist_ok=True)
        except OSError:
            state_dir = DATA_DIR
        self.state_file = os.path.join(
            state_dir,
            f"spider_state_{self._get_url_hash(url)}.json"
        )
        
        # 去重缓存
        self.content_hashes: Set[str] = set()
        
        # 线程安全锁
        self.lock = threading.Lock()
    
    def _get_url_hash(self, url: str) -> str:
        """生成URL的哈希值用于缓存文件名"""
        # 安全处理：确保URL不为空且是字符串
        if not url or not isinstance(url, str):
            return 'empty'
        return hashlib.md5(url.strip().encode()).hexdigest()
    
    def _normalize_url(self, url: str, base_url: str) -> str:
        """标准化URL"""
        try:
            # 处理相对URL
            absolute_url = urljoin(base_url, url)
            parsed = urlparse(absolute_url)
            
            # 只保留http和https协议
            if parsed.scheme not in ('http', 'https'):
                return None
            
            # 移除fragment和部分查询参数
            cleaned_url = parsed._replace(fragment='').geturl()
            
            return cleaned_url
        except Exception:
            return None
    
    def _is_same_domain(self, url1: str, url2: str) -> bool:
        """检查两个URL是否属于同一域名"""
        try:
            domain1 = urlparse(url1).netloc
            domain2 = urlparse(url2).netloc
            return domain1 == domain2
        except Exception:
            return False
    
    def _get_content_hash(self, content: str) -> str:
        """生成内容哈希用于去重"""
        return hashlib.md5(content.encode()).hexdigest()
    
    def _save_state(self):
        """保存爬取状态用于断点续爬"""
        try:
            state = {
                'visited_urls': list(self.visited_urls),
                'pending_urls': list(self.pending_urls),
                'failed_urls': list(self.failed_urls),
                'crawled_count': self.crawled_count,
                'total_count': self.total_count,
                'content_hashes': list(self.content_hashes),
                'timestamp': datetime.now().isoformat()
            }
            
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            self.logger.warning(f"保存状态失败: {e}")
    
    def _load_state(self) -> bool:
        """加载爬取状态用于断点续爬"""
        try:
            if not os.path.exists(self.state_file):
                return False
            
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state = json.load(f)
            
            self.visited_urls = set(state.get('visited_urls', []))
            self.pending_urls = deque(state.get('pending_urls', []))
            self.queued_urls = set(u for u, _ in self.pending_urls)
            self.failed_urls = set(state.get('failed_urls', []))
            # 已爬页数不恢复：否则上次跑到 max_pages 后本轮会直接空转
            self.crawled_count = 0
            self.total_count = state.get('total_count', 0)
            self.content_hashes = set(state.get('content_hashes', []))
            
            self.logger.info(f"已加载爬取状态: 已访问 {len(self.visited_urls)} 个URL")
            return True
            
        except Exception as e:
            self.logger.warning(f"加载状态失败: {e}")
            return False
    
    def _clear_state(self):
        """清除爬取状态"""
        try:
            if os.path.exists(self.state_file):
                os.remove(self.state_file)
        except Exception as e:
            self.logger.warning(f"清除状态失败: {e}")
    
    def _update_progress(self, message: str = ""):
        """更新进度"""
        if self.progress_callback:
            self.progress_callback(
                self.crawled_count,
                self.total_count,
                message
            )
    
    def _extract_links(self, html: str, base_url: str) -> List[str]:
        """从HTML中提取链接"""
        links = []
        try:
            soup = BeautifulSoup(html, 'lxml')
            for a_tag in soup.find_all('a', href=True):
                href = a_tag['href'].strip()
                normalized_url = self._normalize_url(href, base_url)
                
                if normalized_url and self._is_same_domain(normalized_url, base_url):
                    links.append(normalized_url)
        except Exception as e:
            self.logger.warning(f"提取链接失败: {e}")
        
        return links
    
    def parse(self, html: str, url: str) -> List[Dict[str, Any]]:
        """解析HTML内容"""
        soup = BeautifulSoup(html, 'lxml')
        result = {
            'source': url,
            'crawled_at': datetime.now().isoformat()
        }
        
        if 'title' in self.parse_options:
            title_tag = soup.find('title')
            result['title'] = title_tag.get_text(strip=True) if title_tag else ''
            
            h1_tag = soup.find('h1')
            result['h1'] = h1_tag.get_text(strip=True) if h1_tag else ''
        
        if 'paragraphs' in self.parse_options:
            paragraph_tags = soup.find_all('p')
            result['paragraphs'] = '\n'.join([p.get_text(strip=True) for p in paragraph_tags])
        
        if 'links' in self.parse_options:
            links = []
            for a_tag in soup.find_all('a', href=True):
                links.append({
                    'text': a_tag.get_text(strip=True),
                    'href': a_tag['href']
                })
            result['links'] = links
        
        if 'images' in self.parse_options:
            images = []
            for img_tag in soup.find_all('img', src=True):
                images.append({
                    'src': img_tag['src'],
                    'alt': img_tag.get('alt', '')
                })
            result['images'] = images
        
        if 'meta' in self.parse_options:
            meta_info = {}
            for meta_tag in soup.find_all('meta'):
                name = meta_tag.get('name', '')
                content = meta_tag.get('content', '')
                if name:
                    meta_info[name] = content
            result['meta'] = meta_info
        
        if 'headings' in self.parse_options:
            headings = {}
            for level in range(1, 7):
                heading_tags = soup.find_all(f'h{level}')
                headings[f'h{level}'] = [h.get_text(strip=True) for h in heading_tags]
            result['headings'] = headings
        
        return [result]
    
    def _crawl_page(self, url: str, depth: int) -> Optional[List[Dict[str, Any]]]:
        """爬取单个页面"""
        try:
            # 检查是否已访问
            if url in self.visited_urls:
                return None
            
            # 检查深度限制
            if depth > self.max_depth:
                self.logger.debug(f"达到最大深度限制: {depth}")
                return None
            
            # 检查页面数量限制
            if self.crawled_count >= self.max_pages:
                self.logger.info(f"达到最大页面数量限制: {self.max_pages}")
                return None
            
            # 发送请求
            response = self._request(url)
            if not response:
                with self.lock:
                    self.failed_urls.add(url)
                return None
            
            # 检查内容去重
            content_hash = self._get_content_hash(response.text)
            if content_hash in self.content_hashes:
                self.logger.debug(f"内容已存在，跳过: {url}")
                with self.lock:
                    # 仍需标记为已访问，否则本页链接会被重复入队、反复请求
                    self.visited_urls.add(url)
                return None
            
            # 解析页面
            items = self.parse(response.text, url)
            
            # 更新状态
            with self.lock:
                self.visited_urls.add(url)
                self.content_hashes.add(content_hash)
                self.crawled_count += 1
            
            # 提取链接（深度爬取）
            if self.follow_links and depth < self.max_depth:
                links = self._extract_links(response.text, url)
                with self.lock:
                    for link in links:
                        # pending_urls 存的是 (url, depth) 元组，判重必须用 queued_urls
                        if link not in self.visited_urls and link not in self.queued_urls:
                            self.queued_urls.add(link)
                            self.pending_urls.append((link, depth + 1))
                            self.total_count += 1
            
            # 更新进度
            self._update_progress(f"已爬取: {url}")
            
            return items
            
        except Exception as e:
            self.logger.error(f"爬取页面失败 {url}: {e}")
            with self.lock:
                self.failed_urls.add(url)
            return None
    
    def run(self) -> List[Dict[str, Any]]:
        """运行爬虫"""
        self.logger.info(f"开始爬取: {self.url}")
        self.logger.info(f"最大深度: {self.max_depth}, 最大页面数: {self.max_pages}")
        self.logger.info(f"解析选项: {', '.join(self.parse_options)}")
        
        self.clear_data()
        self.start_time = time.time()
        
        # 加载断点续爬状态
        if self.resume and self._load_state():
            self.logger.info("从上次中断位置继续爬取")
        else:
            # 初始化待爬取队列
            self.pending_urls.append((self.url, 0))
            self.queued_urls.add(self.url)
            self.total_count = 1
        
        # 开始爬取
        while self.pending_urls and self.crawled_count < self.max_pages:
            try:
                # 从队列中获取URL
                with self.lock:
                    if not self.pending_urls:
                        break
                    url, depth = self.pending_urls.popleft()
                
                # 爬取页面
                items = self._crawl_page(url, depth)
                if items:
                    for item in items:
                        self.add_data(item)
                
                # 定期保存状态
                if self.crawled_count > 0 and self.crawled_count % 10 == 0:
                    self._save_state()
                
                # 添加延迟避免过载
                time.sleep(0.5)
                
            except KeyboardInterrupt:
                self.logger.info("用户中断爬取")
                self._save_state()
                break
            except Exception as e:
                self.logger.error(f"爬取过程出错: {e}")
                continue
        
        # 最终保存状态
        self._save_state()
        
        # 计算统计信息
        elapsed_time = time.time() - self.start_time
        success_rate = (self.crawled_count / max(1, self.crawled_count + len(self.failed_urls))) * 100
        
        self.logger.info(f"爬取完成!")
        self.logger.info(f"  成功爬取: {self.crawled_count} 个页面")
        self.logger.info(f"  失败页面: {len(self.failed_urls)} 个")
        self.logger.info(f"  成功率: {success_rate:.1f}%")
        self.logger.info(f"  耗时: {elapsed_time:.1f} 秒")
        
        # 清除状态文件
        if not self.failed_urls:  # 只有全部成功才清除状态
            self._clear_state()
        
        # 最终进度更新
        self._update_progress("爬取完成")
        
        return self.get_data()


if __name__ == '__main__':
    import sys
    
    def progress_callback(crawled: int, total: int, message: str):
        """进度回调示例"""
        percentage = (crawled / max(1, total)) * 100
        print(f"[{percentage:.1f}%] {crawled}/{total} - {message}")
    
    url = sys.argv[1] if len(sys.argv) > 1 else 'https://example.com'
    
    with EnhancedGenericSpider(
        url=url,
        parse_options=['title', 'paragraphs', 'links'],
        max_depth=2,
        max_pages=50,
        follow_links=True,
        resume=True,
        progress_callback=progress_callback
    ) as spider:
        data = spider.run()
        print(f"\n总共爬取 {len(data)} 条数据")
from spider_base import BaseSpider
from bs4 import BeautifulSoup
from typing import List, Dict, Any

class GenericSpider(BaseSpider):
    def __init__(self, url: str, parse_options: List[str] = None):
        super().__init__('GenericSpider')
        self.url = url
        self.parse_options = parse_options or ['title', 'paragraphs', 'links']
    
    def parse(self, html: str) -> List[Dict[str, Any]]:
        soup = BeautifulSoup(html, 'lxml')
        items = []
        result = {'source': self.url}
        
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
        
        items.append(result)
        return items
    
    def run(self) -> List[Dict[str, Any]]:
        self.logger.info(f"Starting {self.name} for URL: {self.url}")
        self.clear_data()
        
        try:
            response = self._request(self.url)
            if response:
                items = self.parse(response.text)
                for item in items:
                    self.add_data(item)
                self.logger.info(f"Successfully scraped {len(items)} items")
            else:
                self.logger.error("Failed to fetch the page")
        except Exception as e:
            self.logger.error(f"Error during scraping: {str(e)}")
        
        return self.get_data()

if __name__ == '__main__':
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else 'https://example.com'
    with GenericSpider(url) as spider:
        data = spider.run()
        print(data)

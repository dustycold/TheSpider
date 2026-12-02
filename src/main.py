import argparse
from storage import DataStorage
from spiders.generic_spider import GenericSpider

def main():
    parser = argparse.ArgumentParser(description='Spider Project')
    parser.add_argument('--spider', type=str, default='generic', help='Spider name to run')
    parser.add_argument('--url', type=str, default='https://example.com', help='URL to scrape')
    parser.add_argument('--output', type=str, default='json', choices=['json', 'csv'], help='Output format')
    parser.add_argument('--filename', type=str, default='output', help='Output filename')
    
    args = parser.parse_args()
    
    print(f"Running {args.spider} spider...")
    
    if args.spider == 'generic':
        with GenericSpider(args.url) as spider:
            data = spider.run()
            
            if data:
                if args.output == 'json':
                    DataStorage.save_to_json(data, args.filename)
                else:
                    DataStorage.save_to_csv(data, args.filename)
                print(f"Successfully saved {len(data)} items")
            else:
                print("No data was scraped")
    elif args.spider == 'builtin':
        # 显示内置爬虫列表
        print("Available built-in spiders:")
        print("  - generic: Generic web scraper")
        print("  - music: Music website scraper")
        print("  - movie: Movie website scraper")
        print("  - novel: Novel website scraper")
    else:
        print(f"Unknown spider: {args.spider}")

if __name__ == '__main__':
    main()

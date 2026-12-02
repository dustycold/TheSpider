import os
import csv
import json
import shutil
import traceback
from datetime import datetime
from typing import List, Dict, Any, Union, Optional
from pathlib import Path

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False
    pd = None

try:
    import xml.etree.ElementTree as ET
    HAS_XML = True
except ImportError:
    HAS_XML = False

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

from config import OUTPUT_DIR
from utils import get_logger, remove_invalid_filename_chars

logger = get_logger('storage')

# 最大文件大小限制（字节）- 50MB
MAX_FILE_SIZE = 50 * 1024 * 1024

# 预览数据的最大条数
PREVIEW_LIMIT = 10

class DataStorage:
    # 支持的文件格式及其对应的扩展名
    SUPPORTED_FORMATS = {
        'csv': {'ext': '.csv', 'name': 'CSV', 'desc': '逗号分隔值文件', 'requires_pandas': True},
        'json': {'ext': '.json', 'name': 'JSON', 'desc': 'JSON格式文件', 'requires_pandas': False},
        'txt': {'ext': '.txt', 'name': 'TXT', 'desc': '纯文本文件', 'requires_pandas': False},
        'xlsx': {'ext': '.xlsx', 'name': 'Excel', 'desc': 'Excel电子表格', 'requires_pandas': True},
        'xml': {'ext': '.xml', 'name': 'XML', 'desc': 'XML格式文件', 'requires_pandas': False},
        'md': {'ext': '.md', 'name': 'Markdown', 'desc': 'Markdown文档', 'requires_pandas': False},
        'jsonl': {'ext': '.jsonl', 'name': 'JSON Lines', 'desc': '每行一个JSON对象', 'requires_pandas': False},
        'html': {'ext': '.html', 'name': 'HTML', 'desc': 'HTML表格格式', 'requires_pandas': False},
        'yaml': {'ext': '.yaml', 'name': 'YAML', 'desc': 'YAML格式文件', 'requires_pandas': False},
        'tsv': {'ext': '.tsv', 'name': 'TSV', 'desc': '制表符分隔值文件', 'requires_pandas': True}
    }
    
    # 不同数据类型推荐的输出格式
    FORMAT_BY_DATA_TYPE = {
        'music': ['csv', 'json', 'xlsx', 'txt'],
        'movie': ['csv', 'json', 'xlsx', 'md'],
        'novel': ['txt', 'md', 'json', 'html'],
        'default': ['csv', 'json', 'xlsx', 'jsonl']
    }
    
    @staticmethod
    def _validate_filename(filename: str) -> str:
        r"""
        验证并清理文件名，移除非法字符 - 增强版安全验证
        
        安全特性：
        - 空值检查
        - 路径遍历防护（../, ..\ 等）
        - 非法字符过滤
        - 长度限制
        - Unicode字符处理
        - 不可打印字符过滤
        """
        if not filename or not isinstance(filename, str):
            raise ValueError("文件名不能为空且必须是字符串")
        
        # 去除首尾空白
        cleaned = filename.strip()
        
        if not cleaned:
            raise ValueError("文件名不能为空")
        
        # 路径遍历攻击防护
        dangerous_patterns = ['../', '..\\', '/..', '\\..', '~', '\\\\', '//']
        for pattern in dangerous_patterns:
            if pattern in cleaned:
                raise ValueError("文件名包含非法路径遍历字符")
        
        # 移除非法字符（保留字母、数字、中文、连字符、下划线、点、空格）
        safe_chars = []
        for c in cleaned:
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
        
        # 去除首尾的点和空格
        cleaned = cleaned.strip('. ')
        
        if not cleaned:
            raise ValueError("文件名处理后为空")
        
        # 限制文件名长度（200字符）
        if len(cleaned) > 200:
            cleaned = cleaned[:200]
        
        return cleaned
    
    @staticmethod
    def _validate_data(data: List[Dict[str, Any]]) -> None:
        """
        验证数据有效性 - 增强版验证
        
        验证内容：
        - 数据类型检查
        - 空数据检查
        - 字典项类型检查
        - 嵌套数据结构验证
        - 不可序列化内容检查
        - 特殊值检查（None, NaN等）
        """
        if not isinstance(data, list):
            raise TypeError("数据必须是列表类型")
        
        if len(data) == 0:
            logger.warning("数据为空列表")
            return
        
        for i, item in enumerate(data):
            if not isinstance(item, dict):
                raise TypeError(f"数据项 {i} 必须是字典类型")
            
            # 检查字典值是否可序列化，并验证嵌套结构
            try:
                # 递归验证字典中的所有值
                DataStorage._validate_dict_values(item, i)
            except (TypeError, ValueError) as e:
                raise ValueError(f"数据项 {i} 包含无效内容: {str(e)}")
    
    @staticmethod
    def _validate_dict_values(d: Dict[str, Any], item_index: int, key_path: str = "") -> None:
        """
        递归验证字典中的所有值
        
        Args:
            d: 要验证的字典
            item_index: 数据项索引（用于错误信息）
            key_path: 键路径（用于嵌套错误信息）
        """
        for key, value in d.items():
            current_path = f"{key_path}.{key}" if key_path else key
            
            # 检查键的类型
            if not isinstance(key, str):
                raise TypeError(f"数据项 {item_index} 的键必须是字符串类型: {current_path}")
            
            # 检查值的类型
            if value is None:
                # None 是合法的，但需要确保能序列化
                continue
            elif isinstance(value, (str, int, float, bool)):
                # 基本类型都是合法的
                continue
            elif isinstance(value, list):
                # 验证列表中的元素
                DataStorage._validate_list_values(value, item_index, current_path)
            elif isinstance(value, dict):
                # 递归验证嵌套字典
                DataStorage._validate_dict_values(value, item_index, current_path)
            elif isinstance(value, (set, tuple)):
                # 集合和元组需要转换为可序列化类型
                raise TypeError(f"数据项 {item_index} 包含不可直接序列化的类型 {type(value).__name__}: {current_path}")
            else:
                # 检查是否可以被JSON序列化
                try:
                    json.dumps(value)
                except TypeError:
                    raise TypeError(f"数据项 {item_index} 包含不可序列化的类型 {type(value).__name__}: {current_path}")
    
    @staticmethod
    def _validate_list_values(lst: list, item_index: int, key_path: str) -> None:
        """
        递归验证列表中的所有值
        
        Args:
            lst: 要验证的列表
            item_index: 数据项索引（用于错误信息）
            key_path: 键路径（用于嵌套错误信息）
        """
        for idx, value in enumerate(lst):
            current_path = f"{key_path}[{idx}]"
            
            if value is None:
                continue
            elif isinstance(value, (str, int, float, bool)):
                continue
            elif isinstance(value, list):
                DataStorage._validate_list_values(value, item_index, current_path)
            elif isinstance(value, dict):
                DataStorage._validate_dict_values(value, item_index, current_path)
            else:
                try:
                    json.dumps(value)
                except TypeError:
                    raise TypeError(f"数据项 {item_index} 包含不可序列化的类型 {type(value).__name__}: {current_path}")
    
    @staticmethod
    def _ensure_dir(path: str) -> None:
        """确保目录存在，不存在则创建"""
        try:
            os.makedirs(path, exist_ok=True)
        except Exception as e:
            logger.error(f"Failed to create directory {path}: {str(e)}")
            raise
    
    @staticmethod
    def _backup_file(filepath: str) -> Optional[str]:
        """备份已存在的文件"""
        if os.path.exists(filepath):
            try:
                backup_path = f"{filepath}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(filepath, backup_path)
                logger.info(f"Backed up existing file to {backup_path}")
                return backup_path
            except Exception as e:
                logger.warning(f"Failed to backup file {filepath}: {str(e)}")
        
        return None
    
    @staticmethod
    def _check_file_size(data: List[Dict[str, Any]], format_type: str) -> bool:
        """检查数据大小是否超出限制（预估）"""
        # 简单估算：每条记录约1KB
        estimated_size = len(data) * 1024
        
        if estimated_size > MAX_FILE_SIZE:
            logger.warning(f"Data size exceeds {MAX_FILE_SIZE / (1024*1024):.1f}MB limit")
            return False
        
        return True
    @staticmethod
    def save_to_csv(data: List[Dict[str, Any]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为CSV格式 - 性能优化版本
        
        优化点：
        - 安全文件名处理
        - 添加数据验证
        - 使用pandas优化内存使用
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.csv')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            
            # 使用pandas DataFrame
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, encoding=encoding)
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save CSV: {str(e)}")
            raise
    
    @staticmethod
    def save_to_json(data: List[Dict[str, Any]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为JSON格式 - 性能优化版本
        
        优化点：
        - 安全文件名处理
        - 添加数据类型验证
        - 优化大数据集的写入性能
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.json')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            
            # 对于大数据集，使用流式写入
            with open(filepath, 'w', encoding=encoding) as f:
                # 使用compact模式减少文件大小
                json.dump(data, f, ensure_ascii=False, indent=None)
            
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save JSON: {str(e)}")
            raise
    
    @staticmethod
    def save_to_txt(data: Union[List[str], List[Dict[str, Any]]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为TXT格式 - 性能优化版本
        
        优化点：
        - 使用批量写入减少IO操作
        - 添加内存-efficient的处理
        - 增强安全性验证
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.txt')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 使用批量写入提高性能
            lines = []
            if isinstance(data, list) and len(data) > 0:
                if isinstance(data[0], dict):
                    # 如果是字典列表，按行输出键值对
                    for item in data:
                        if isinstance(item, dict):
                            line = ' | '.join(f"{k}: {v}" for k, v in item.items())
                            lines.append(line + '\n')
                else:
                    for line in data:
                        lines.append(str(line) + '\n')
            
            # 批量写入文件
            with open(filepath, 'w', encoding=encoding) as f:
                f.writelines(lines)
            
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save TXT: {str(e)}")
            raise
    
    @staticmethod
    def save_to_xlsx(data: List[Dict[str, Any]], filename: str) -> str:
        """
        保存为XLSX格式 - 性能优化版本
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.xlsx')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            
            df = pd.DataFrame(data)
            df.to_excel(filepath, index=False)
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save XLSX: {str(e)}")
            raise
    
    @staticmethod
    def save_to_xml(data: List[Dict[str, Any]], filename: str, root_name: str = 'data', item_name: str = 'item') -> str:
        """
        保存为XML格式 - 安全性增强版本
        
        安全改进：
        - 添加XML注入防护
        - 转义特殊字符
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        # 安全清理XML元素名称
        safe_root_name = remove_invalid_filename_chars(root_name) or 'data'
        safe_item_name = remove_invalid_filename_chars(item_name) or 'item'
        
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.xml')
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 清理XML标签名，防止XML注入
            import re
            safe_root_name = re.sub(r'[^a-zA-Z0-9_]', '', safe_root_name)
            safe_item_name = re.sub(r'[^a-zA-Z0-9_]', '', safe_item_name)
            
            root = ET.Element(safe_root_name)
            for item in data:
                item_elem = ET.SubElement(root, safe_item_name)
                for key, value in item.items():
                    # 清理XML标签名
                    safe_key = re.sub(r'[^a-zA-Z0-9_]', '', str(key)) or 'field'
                    child = ET.SubElement(item_elem, safe_key)
                    # 转义XML特殊字符；0/False 等假值必须保留
                    child.text = '' if value is None else str(value)
            
            tree = ET.ElementTree(root)
            tree.write(filepath, encoding='utf-8', xml_declaration=True)
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save XML: {str(e)}")
            raise
    
    @staticmethod
    def save_to_md(data: List[Dict[str, Any]], filename: str, title: str = 'Data') -> str:
        """
        保存为Markdown格式 - 安全性增强版本
        
        安全改进：
        - 转义Markdown特殊字符
        - 防止Markdown注入
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.md')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 使用列表收集所有行，最后一次性写入
            lines = []
            
            # 安全处理标题
            safe_title = str(title).replace('|', '\\|').replace('#', '\\#') if title else 'Data'
            lines.append(f"# {safe_title}\n\n")
            lines.append(f"数据条数: {len(data)}\n\n")
            
            if data and isinstance(data, list) and len(data) > 0:
                # 生成Markdown表格
                headers = list(data[0].keys()) if isinstance(data[0], dict) else []
                if headers:
                    lines.append('| ' + ' | '.join(headers) + ' |\n')
                    lines.append('| ' + ' | '.join(['---'] * len(headers)) + ' |\n')
                    
                    for item in data:
                        if isinstance(item, dict):
                            row = []
                            for header in headers:
                                value = item.get(header, '')
                                # 转义Markdown特殊字符
                                safe_value = str(value).replace('|', '\\|').replace('\n', ' ')
                                row.append(safe_value)
                            lines.append('| ' + ' | '.join(row) + ' |\n')
            
            # 一次性写入文件
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save MD: {str(e)}")
            raise
    
    @staticmethod
    def save_to_jsonl(data: List[Dict[str, Any]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为JSON Lines格式 - 性能优化版本
        
        优化点：
        - 批量写入提高性能
        - 添加数据类型验证
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.jsonl')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            
            # 批量写入提高性能
            with open(filepath, 'w', encoding=encoding) as f:
                for item in data:
                    if isinstance(item, dict):
                        f.write(json.dumps(item, ensure_ascii=False) + '\n')
            
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save JSONL: {str(e)}")
            raise
    
    @staticmethod
    def save_to_html(data: List[Dict[str, Any]], filename: str, title: str = 'Data') -> str:
        """
        保存为HTML格式 - 安全性增强版本
        
        安全改进：
        - HTML转义防止XSS
        - 清理文件名和标题
        - 使用安全的HTML结构
        """
        import html
        
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.html')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 安全处理标题
            safe_title = html.escape(str(title)) if title else 'Data'
            
            # 使用列表收集所有行，最后一次性写入
            lines = []
            lines.append('<!DOCTYPE html>\n')
            lines.append('<html lang="zh-CN">\n')
            lines.append('<head>\n')
            lines.append('<meta charset="UTF-8">\n')
            lines.append('<meta http-equiv="X-UA-Compatible" content="IE=edge">\n')
            lines.append('<meta name="viewport" content="width=device-width, initial-scale=1.0">\n')
            lines.append(f'<title>{safe_title}</title>\n')
            lines.append('<style>\n')
            lines.append('body { font-family: Arial, sans-serif; margin: 20px; background: #1a1a2e; color: #fff; }\n')
            lines.append('table { border-collapse: collapse; width: 100%; margin-top: 20px; }\n')
            lines.append('th, td { border: 1px solid #00ffdd; padding: 12px; text-align: left; }\n')
            lines.append('th { background: #222240; color: #00ffdd; }\n')
            lines.append('tr:nth-child(even) { background: #252540; }\n')
            lines.append('tr:hover { background: #2d2d4a; }\n')
            lines.append('</style>\n')
            lines.append('</head>\n')
            lines.append('<body>\n')
            lines.append(f'<h1 style="color: #00ffdd;">{safe_title}</h1>\n')
            lines.append(f'<p>数据条数: {len(data)}</p>\n')
            
            if data and isinstance(data, list) and len(data) > 0:
                headers = list(data[0].keys()) if isinstance(data[0], dict) else []
                if headers:
                    lines.append('<table>\n')
                    lines.append('<thead><tr>')
                    for header in headers:
                        # HTML转义防止XSS
                        safe_header = html.escape(str(header))
                        lines.append(f'<th>{safe_header}</th>')
                    lines.append('</tr></thead>\n')
                    lines.append('<tbody>\n')
                    for item in data:
                        if isinstance(item, dict):
                            lines.append('<tr>')
                            for header in headers:
                                # HTML转义防止XSS
                                value = item.get(header, '')
                                safe_value = html.escape(str(value))
                                lines.append(f'<td>{safe_value}</td>')
                            lines.append('</tr>\n')
                    lines.append('</tbody></table>\n')
            
            lines.append('</body>\n')
            lines.append('</html>\n')
            
            # 一次性写入文件
            with open(filepath, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save HTML: {str(e)}")
            raise
    
    @staticmethod
    def save_to_yaml(data: List[Dict[str, Any]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为YAML格式 - 安全性增强版本
        
        安全改进：
        - 添加数据类型验证
        - 清理文件名
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.yaml')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            if not HAS_YAML:
                raise ImportError("未安装 PyYAML，无法导出 yaml 格式")
            
            with open(filepath, 'w', encoding=encoding) as f:
                yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save YAML: {str(e)}")
            raise
    
    @staticmethod
    def save_to_tsv(data: List[Dict[str, Any]], filename: str, encoding: str = 'utf-8') -> str:
        """
        保存为TSV格式 - 安全性增强版本
        
        安全改进：
        - 添加数据类型验证
        - 清理文件名
        """
        # 安全清理文件名
        safe_filename = remove_invalid_filename_chars(filename)
        filepath = os.path.join(OUTPUT_DIR, f'{safe_filename}.tsv')
        
        if not data:
            logger.warning("No data to save")
            return filepath
        
        try:
            # 验证数据类型
            if not isinstance(data, list):
                raise TypeError("数据必须是列表类型")
            
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, encoding=encoding, sep='\t')
            logger.info(f"Data saved to {filepath}")
            return filepath
        except Exception as e:
            logger.error(f"Failed to save TSV: {str(e)}")
            raise
    
    @staticmethod
    def preview_data(data: List[Dict[str, Any]], limit: int = PREVIEW_LIMIT) -> Dict[str, Any]:
        """
        预览数据，返回数据摘要和前N条记录
        
        :param data: 数据列表
        :param limit: 预览条数限制
        :return: 包含摘要信息和预览数据的字典
        """
        result = {
            'total_count': len(data),
            'preview_count': min(len(data), limit),
            'has_more': len(data) > limit,
            'columns': list(data[0].keys()) if data else [],
            'preview_data': data[:limit]
        }
        
        # 添加统计信息
        if data and isinstance(data[0], dict):
            stats = {}
            for key in result['columns']:
                values = [item.get(key) for item in data if item.get(key) is not None]
                if values:
                    if all(isinstance(v, (int, float)) for v in values if v is not None):
                        numeric_vals = [v for v in values if isinstance(v, (int, float))]
                        if numeric_vals:
                            stats[key] = {
                                'min': min(numeric_vals),
                                'max': max(numeric_vals),
                                'avg': sum(numeric_vals) / len(numeric_vals)
                            }
                    else:
                        stats[key] = {
                            'unique_count': len(set(values))
                        }
            result['statistics'] = stats
        
        return result
    
    @staticmethod
    def get_file_info(filepath: str) -> Optional[Dict[str, Any]]:
        """
        获取文件信息
        
        :param filepath: 文件路径
        :return: 文件信息字典
        """
        if not os.path.exists(filepath):
            return None
        
        try:
            stat = os.stat(filepath)
            return {
                'filename': os.path.basename(filepath),
                'size': stat.st_size,
                'size_human': DataStorage._format_size(stat.st_size),
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
            }
        except Exception as e:
            logger.error(f"Failed to get file info: {str(e)}")
            return None
    
    @staticmethod
    def _format_size(bytes_size: int) -> str:
        """格式化文件大小为人类可读格式"""
        if bytes_size < 1024:
            return f"{bytes_size} B"
        elif bytes_size < 1024 * 1024:
            return f"{bytes_size / 1024:.2f} KB"
        elif bytes_size < 1024 * 1024 * 1024:
            return f"{bytes_size / (1024 * 1024):.2f} MB"
        else:
            return f"{bytes_size / (1024 * 1024 * 1024):.2f} GB"
    
    @staticmethod
    def save(data: List[Dict[str, Any]], filename: str, format_type: str = 'csv', backup: bool = True, **kwargs) -> str:
        """
        统一保存方法，根据格式类型选择对应的保存方法
        
        :param data: 要保存的数据
        :param filename: 文件名（不含扩展名）
        :param format_type: 保存格式
        :param backup: 是否备份已存在的文件
        :param kwargs: 其他参数
        :return: 保存的文件路径
        """
        # 验证格式类型
        if format_type not in DataStorage.SUPPORTED_FORMATS:
            raise ValueError(f"不支持的格式: {format_type}。支持的格式: {list(DataStorage.SUPPORTED_FORMATS.keys())}")
        
        # 验证文件名
        filename = DataStorage._validate_filename(filename)
        
        # 验证数据
        DataStorage._validate_data(data)
        
        # 检查文件大小限制
        DataStorage._check_file_size(data, format_type)
        
        # 确保输出目录存在
        DataStorage._ensure_dir(OUTPUT_DIR)
        
        save_methods = {
            'csv': DataStorage.save_to_csv,
            'json': DataStorage.save_to_json,
            'txt': DataStorage.save_to_txt,
            'xlsx': DataStorage.save_to_xlsx,
            'xml': DataStorage.save_to_xml,
            'md': DataStorage.save_to_md,
            'jsonl': DataStorage.save_to_jsonl,
            'html': DataStorage.save_to_html,
            'yaml': DataStorage.save_to_yaml,
            'tsv': DataStorage.save_to_tsv
        }
        
        # 检查格式是否需要特定依赖
        format_info = DataStorage.SUPPORTED_FORMATS[format_type]
        if format_info.get('requires_pandas', False) and not HAS_PANDAS:
            logger.error(f"保存 {format_type} 格式需要安装 pandas 库")
            raise ImportError(f"保存 {format_type} 格式需要 pandas 库，请先安装: pip install pandas")
        
        try:
            filepath = os.path.join(OUTPUT_DIR, f'{filename}{format_info["ext"]}')
            
            # 备份已存在的文件
            if backup:
                DataStorage._backup_file(filepath)
            
            # 调用对应的保存方法
            result = save_methods[format_type](data, filename, **kwargs)
            logger.info(f"数据成功保存到: {result}")
            return result
            
        except Exception as e:
            logger.error(f"保存数据失败: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            raise
    
    @staticmethod
    def load_from_csv(filepath: str, encoding: str = 'utf-8') -> List[Dict[str, Any]]:
        try:
            df = pd.read_csv(filepath, encoding=encoding)
            return df.to_dict('records')
        except Exception as e:
            logger.error(f"Failed to load CSV: {str(e)}")
            raise
    
    @staticmethod
    def load_from_json(filepath: str, encoding: str = 'utf-8') -> List[Dict[str, Any]]:
        try:
            with open(filepath, 'r', encoding=encoding) as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load JSON: {str(e)}")
            raise

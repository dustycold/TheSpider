#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
赛博爬虫系统测试脚本
用于测试优化后的赛博朋克风格GUI界面
"""

import tkinter as tk
from tkinter import messagebox
import sys
import os

# 添加spider目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_gui():
    """测试GUI启动"""
    try:
        from gui import SpiderGUI
        
        # 创建主窗口
        root = tk.Tk()
        root.title('CYBER SPIDER - 赛博爬虫系统测试')
        
        # 创建GUI实例
        app = SpiderGUI(root)
        
        # 显示启动成功消息
        messagebox.showinfo('系统启动', '🚀 CYBER SPIDER 赛博爬虫系统启动成功！\n\n界面已采用赛博朋克风格设计：\n✨ 霓虹青色主题\n⚡ 深色背景\n🎨 现代化布局')
        
        # 启动主循环
        root.mainloop()
        
        return True
        
    except ImportError as e:
        messagebox.showerror('导入错误', f'无法导入GUI模块：{e}')
        return False
    except Exception as e:
        messagebox.showerror('启动错误', f'GUI启动失败：{e}')
        return False

if __name__ == '__main__':
    print("=" * 50)
    print("CYBER SPIDER - 赛博爬虫系统测试")
    print("=" * 50)
    print("赛博朋克风格界面特性：")
    print("   • 霓虹青色 (#00f3ff) 主色调")
    print("   • 深色背景 (#0a0a12)")
    print("   • 霓虹洋红 (#ff00ff) 强调色")
    print("   • 现代化扁平设计")
    print("   • 等宽字体科技感")
    print("=" * 50)
    
    success = test_gui()
    
    if success:
        print("测试完成！GUI界面运行正常。")
    else:
        print("测试失败！请检查错误信息。")
    
    sys.exit(0 if success else 1)
#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
简单的GUI测试脚本
"""

import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加spider目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'spider'))

def simple_test():
    """简单的GUI测试"""
    try:
        # 创建测试窗口
        root = tk.Tk()
        root.title('GUI测试')
        root.geometry('400x300')
        
        # 设置深色背景
        root.configure(bg='#0a0a12')
        
        # 添加标题
        title = tk.Label(
            root,
            text='CYBER SPIDER',
            font=('Microsoft YaHei UI', 20, 'bold'),
            fg='#00f3ff',
            bg='#0a0a12'
        )
        title.pack(pady=20)
        
        # 添加测试按钮
        def test_button():
            tk.Label(
                root,
                text='测试成功！',
                font=('Microsoft YaHei UI', 12),
                fg='#00ff88',
                bg='#0a0a12'
            ).pack(pady=10)
        
        btn = tk.Button(
            root,
            text='点击测试',
            command=test_button,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg='#00f3ff',
            fg='#0a0a12',
            relief='flat',
            padx=20,
            pady=8
        )
        btn.pack(pady=20)
        
        # 添加状态信息
        status = tk.Label(
            root,
            text='系统状态: 就绪',
            font=('Microsoft YaHei UI', 10),
            fg='#a0a0b0',
            bg='#0a0a12'
        )
        status.pack(pady=20)
        
        root.mainloop()
        return True
        
    except Exception as e:
        print(f"测试失败: {e}")
        return False

if __name__ == '__main__':
    print("开始GUI测试...")
    success = simple_test()
    if success:
        print("测试完成！")
    else:
        print("测试失败！")
    sys.exit(0 if success else 1)
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import json
import os
import time

# from spiders.example_spider import ExampleSpider  # 已移除
from spiders.generic_spider import GenericSpider
from spiders.music_spider import MusicSpider
from spiders.movie_spider import MovieSpider
from spiders.novel_spider import NovelSpider
from storage import DataStorage
from config import BASE_DIR

class SpiderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title('CY83R SP1D3R // 爬虫管理系统')
        
        # 获取屏幕尺寸，计算合适的窗口大小（占屏幕的70%）
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = int(screen_width * 0.75)
        window_height = int(screen_height * 0.75)
        
        # 设置初始窗口尺寸，确保不超过屏幕大小
        window_width = max(1000, min(window_width, screen_width - 100))
        window_height = max(700, min(window_height, screen_height - 100))
        self.root.geometry(f'{window_width}x{window_height}')
        self.root.resizable(True, True)
        
        # 绑定窗口大小变化事件
        self.root.bind('<Configure>', self.on_window_resize)
        
        # 初始化管理器
        self.task_history = TaskHistoryManager()
        self.proxy_manager = ProxyManager()
        
        # 动画控制标志 - 用于优雅停止动画
        self._animation_running = True
        
        self.setup_styles()
        self.create_widgets()
        
        self.spider_thread = None
        self.is_running = False
        
        # 窗口最小尺寸限制 - 确保所有组件都能正常显示
        self.root.minsize(950, 650)
        
        # 记录初始尺寸用于重置
        self.initial_width = window_width
        self.initial_height = window_height
        
        # 绑定快捷键
        self.bind_shortcuts()
    
    def bind_shortcuts(self):
        """绑定全局快捷键"""
        # Ctrl+Q 退出程序
        self.root.bind('<Control-q>', lambda e: self.on_closing())
        self.root.bind('<Control-Q>', lambda e: self.on_closing())
        
        # Ctrl+R 刷新历史记录
        self.root.bind('<Control-r>', lambda e: self.refresh_history())
        self.root.bind('<Control-R>', lambda e: self.refresh_history())
        
        # Ctrl+S 开始爬取（如果有运行按钮）
        self.root.bind('<Control-s>', self.on_run_spider_shortcut)
        self.root.bind('<Control-S>', self.on_run_spider_shortcut)
        
        # Ctrl+F 聚焦搜索框
        self.root.bind('<Control-f>', self.focus_search)
        self.root.bind('<Control-F>', self.focus_search)
        
        # Ctrl+Tab 切换标签页
        self.root.bind('<Control-Tab>', self.switch_tab_next)
        self.root.bind('<Control-Shift-Tab>', self.switch_tab_prev)
    
    def setup_styles(self):
        """初始化样式和颜色配置"""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 统一颜色配置
        self.colors = self._get_cyberpunk_colors()
        
        # 应用TTK样式配置
        self._configure_ttk_styles()
        
        # 配置主窗口背景
        self.root.configure(bg=self.colors['bg_primary'])
    
    def _get_cyberpunk_colors(self):
        """
        获取赛博朋克2077风格配色方案
        
        Returns:
            dict: 包含所有颜色定义的字典
        """
        return {
            # 霓虹主色调 - 夜之城标志性青色
            'primary': '#00ffdd',
            'primary_light': '#80ffee',
            'primary_dark': '#00ddaa',
            # 霓虹洋红
            'secondary': '#ff3399',
            'secondary_light': '#ff77bb',
            'secondary_dark': '#ee2288',
            # 赛博紫色
            'accent': '#bb44ff',
            'accent_light': '#dd88ff',
            'accent_dark': '#9933dd',
            # 霓虹绿色
            'success': '#66ff44',
            'success_light': '#99ff77',
            'success_hover': '#55ee33',
            # 赛博红色
            'danger': '#ff4444',
            'danger_light': '#ff8888',
            'danger_hover': '#ee3333',
            # 警告色
            'warning': '#ffcc22',
            'warning_light': '#ffdd66',
            # 信息色
            'info': '#22ddff',
            'info_light': '#88eeff',
            # 故障效果颜色
            'glitch_cyan': '#66ffff',
            'glitch_magenta': '#ff66ff',
            'glitch_red': '#ff6666',
            'glitch_yellow': '#ffff66',
            # 背景色 - 夜之城
            'bg_primary': '#1a1a2e',
            'bg_secondary': '#252540',
            'bg_tertiary': '#2d2d4a',
            'bg_card': '#222240',
            'bg_panel': '#1f1f38',
            # 文本颜色
            'text_primary': '#ffffff',
            'text_secondary': '#ccccff',
            'text_dim': '#8888aa',
            'text_hologram': '#00ffdd',
            # 边框颜色
            'border': '#3a3a6a',
            'border_glow': '#00ffdd',
            'border_magenta': '#ff3399',
            # 网格颜色
            'grid': '#2a5a5a',
            'grid_alpha': '#1a3a4a',
            'grid_cyan': '#1a4a4a',
            'grid_magenta': '#4a2a4a'
        }
    
    def _configure_ttk_styles(self):
        """配置TTK组件样式"""
        colors = self.colors
        
        self.style.configure('Title.TLabel', 
            font=('Microsoft YaHei UI', 22, 'bold'), 
            foreground=colors['primary'],
            padding=15,
            background=colors['bg_primary']
        )
        
        self.style.configure('Header.TLabel', 
            font=('Microsoft YaHei UI', 12, 'bold'), 
            foreground=colors['text_primary'],
            background=colors['bg_secondary']
        )
        
        self.style.configure('Status.TLabel', 
            font=('Consolas', 10), 
            foreground=colors['text_secondary'],
            background=colors['bg_primary']
        )
        
        # 赛博朋克风格按钮样式 - 带霓虹发光效果
        self.style.configure('Success.TButton', 
            font=('Microsoft YaHei UI', 11, 'bold'),
            padding=12,
            relief='flat',
            borderwidth=2
        )
        self.style.map('Success.TButton',
            foreground=[('pressed', colors['bg_primary']), ('active', colors['bg_primary']), ('!active', colors['bg_primary'])],
            background=[
                ('pressed', colors['primary_dark']), 
                ('active', colors['primary_light']), 
                ('!active', colors['primary'])
            ],
            relief=[('pressed', 'flat'), ('!pressed', 'flat')],
            bordercolor=[('!active', colors['primary']), ('active', colors['primary_light'])],
            lightcolor=[('active', colors['primary'])],
            darkcolor=[('active', colors['primary'])]
        )
        
        self.style.configure('Stop.TButton', 
            font=('Microsoft YaHei UI', 11, 'bold'),
            padding=12,
            relief='flat',
            borderwidth=2
        )
        self.style.map('Stop.TButton',
            foreground=[('pressed', 'white'), ('active', 'white'), ('!active', 'white')],
            background=[
                ('pressed', colors['danger_hover']), 
                ('active', colors['danger_light']), 
                ('!active', colors['danger'])
            ],
            relief=[('pressed', 'flat'), ('!pressed', 'flat')],
            bordercolor=[('!active', colors['danger']), ('active', colors['danger_light'])],
            lightcolor=[('active', colors['danger'])],
            darkcolor=[('active', colors['danger'])]
        )
        
        # 赛博朋克风格框架和卡片 - 带发光边框
        self.style.configure('Card.TFrame',
            background=colors['bg_card'],
            relief='solid',
            borderwidth=2,
            bordercolor=colors['border']
        )
        
        self.style.configure('Tab.TNotebook',
            background=colors['bg_primary'],
            padding=8,
            borderwidth=0
        )
        
        self.style.configure('Tab.TNotebook.Tab',
            font=('Microsoft YaHei UI', 10, 'bold'),
            padding=[20, 12],
            background=colors['bg_tertiary'],
            foreground=colors['text_secondary'],
            borderwidth=0,
            relief='flat'
        )
        self.style.map('Tab.TNotebook.Tab',
            background=[
                ('selected', colors['bg_card']), 
                ('!selected', colors['bg_tertiary'])
            ],
            foreground=[
                ('selected', colors['primary']), 
                ('!selected', colors['text_secondary'])
            ],
            bordercolor=[
                ('selected', colors['primary']),
                ('!selected', colors['border'])
            ],
            lightcolor=[('selected', colors['primary'])],
            darkcolor=[('selected', colors['primary'])]
        )
        
        # 赛博朋克风格标签框和输入组件
        self.style.configure('TLabelframe',
            background=colors['bg_primary'],
            bordercolor=colors['border'],
            borderwidth=2,
            relief='solid'
        )
        
        self.style.configure('TLabelframe.Label',
            font=('Microsoft YaHei UI', 11, 'bold'),
            foreground=colors['secondary'],
            background=colors['bg_primary'],
            padding=8
        )
        
        self.style.configure('TEntry',
            font=('Consolas', 10),
            padding=10,
            relief='solid',
            borderwidth=2,
            fieldbackground=colors['bg_card'],
            foreground=colors['text_primary'],
            insertcolor=colors['primary']
        )
        self.style.map('TEntry',
            bordercolor=[('focus', colors['primary']), ('!focus', colors['border'])],
            lightcolor=[('focus', colors['primary'])],
            darkcolor=[('focus', colors['primary'])]
        )
        
        self.style.configure('TCombobox',
            font=('Consolas', 10),
            padding=10,
            fieldbackground=colors['bg_card'],
            foreground=colors['text_primary'],
            background=colors['bg_card'],
            borderwidth=2,
            relief='solid'
        )
        self.style.map('TCombobox',
            bordercolor=[('focus', colors['primary']), ('!focus', colors['border'])],
            selectbackground=[('focus', colors['primary'])],
            selectforeground=[('focus', colors['bg_primary'])],
            lightcolor=[('focus', colors['primary'])],
            darkcolor=[('focus', colors['primary'])]
        )
        
        # 霓虹发光进度条
        self.style.configure('TProgressbar',
            background=colors['primary'],
            troughcolor=colors['bg_card'],
            borderwidth=1,
            bordercolor=colors['primary'],
            relief='solid',
            thickness=10
        )
        
        self.style.configure('TCheckbutton',
            font=('Microsoft YaHei UI', 10),
            background=colors['bg_secondary'],
            foreground=colors['text_primary'],
            padding=5
        )
        self.style.map('TCheckbutton',
            background=[('active', colors['bg_secondary'])],
            foreground=[('active', colors['primary'])],
            bordercolor=[('active', colors['primary'])]
        )
    
    def create_scrollable_frame(self, parent):
        """
        创建支持垂直滚动的容器框架
        
        Args:
            parent: 父容器
        
        Returns:
            ScrollableFrame: 支持滚动的容器对象，包含 inner_frame 属性用于放置内容
        
        特性：
        - 支持鼠标滚轮滚动
        - 支持触摸设备滑动操作
        - 自动显示/隐藏滚动条
        - 流畅的滚动体验
        """
        # 保存颜色配置供内部类使用（通过闭包传递）
        colors = self.colors
        bg_color = colors['bg_card']
        bg_tertiary = colors['bg_tertiary']
        primary_color = colors['primary']
        
        class ScrollableFrame(tk.Frame):
            def __init__(self, master, **kwargs):
                super().__init__(master, **kwargs)
                
                # 创建垂直滚动条 - 赛博朋克风格
                self.scrollbar = tk.Scrollbar(self, orient=tk.VERTICAL, 
                                             bg=bg_tertiary,
                                             troughcolor=bg_color,
                                             activebackground=primary_color)
                self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                
                # 创建 Canvas 作为滚动区域
                self.canvas = tk.Canvas(self, yscrollcommand=self.scrollbar.set,
                                       bg=bg_color,
                                       highlightthickness=0)
                self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
                
                # 绑定滚动条
                self.scrollbar.config(command=self.canvas.yview)
                
                # 创建内部框架用于放置内容
                self.inner_frame = tk.Frame(self.canvas, bg=bg_color)
                self.inner_frame_id = self.canvas.create_window((0, 0), window=self.inner_frame, anchor=tk.NW)
                
                # 绑定事件
                self.inner_frame.bind('<Configure>', self._on_frame_configure)
                self.canvas.bind('<MouseWheel>', self._on_mouse_wheel)
                self.canvas.bind('<Button-4>', self._on_mouse_wheel_linux)
                self.canvas.bind('<Button-5>', self._on_mouse_wheel_linux)
                
                # 确保内部框架正确显示
                self.inner_frame.bind('<Map>', self._on_frame_map)
            
            def _on_frame_configure(self, event):
                """当内部框架大小变化时更新滚动区域"""
                self.canvas.configure(scrollregion=self.canvas.bbox('all'))
                
                # 根据内容高度决定是否显示滚动条
                canvas_height = self.canvas.winfo_height()
                frame_height = self.inner_frame.winfo_height()
                
                if frame_height > canvas_height:
                    self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                else:
                    self.scrollbar.pack_forget()
            
            def _on_mouse_wheel(self, event):
                """处理鼠标滚轮事件（Windows 和 macOS）"""
                # Windows: event.delta 为正向上滚动，负向下滚动
                # macOS: event.delta 为负向上滚动，正向下滚动
                delta = event.delta
                if delta != 0:
                    self.canvas.yview_scroll(int(-delta / 120), 'units')
                return 'break'
            
            def _on_mouse_wheel_linux(self, event):
                """处理鼠标滚轮事件（Linux）"""
                if event.num == 4:  # 向上滚动
                    self.canvas.yview_scroll(-3, 'units')
                elif event.num == 5:  # 向下滚动
                    self.canvas.yview_scroll(3, 'units')
                return 'break'
            
            def _on_frame_map(self, event):
                """当框架被映射时更新滚动区域"""
                self.canvas.configure(scrollregion=self.canvas.bbox('all'))
            
            def scroll_to_top(self):
                """滚动到顶部"""
                self.canvas.yview_moveto(0)
            
            def scroll_to_bottom(self):
                """滚动到底部"""
                self.canvas.yview_moveto(1)
        
        return ScrollableFrame(parent, bg=self.colors['bg_card'])
    
    def create_widgets(self):
        """
        创建所有界面组件的主入口函数
        
        布局结构：
        - 背景层：三层Canvas实现赛博朋克风格背景效果
        - 主框架：带霓虹发光边框的主容器
        - 头部区域：标题、时间显示、版本信息
        - 标签页区域：7个功能标签页（内置爬虫、自定义爬取、音乐/电影/小说爬取、任务历史、代理设置）
        - 状态栏：系统状态、爬取状态、资源使用情况
        """
        # 主背景框架 - 带网格纹理
        bg_frame = tk.Frame(self.root, bg=self.colors['bg_primary'])
        bg_frame.pack(fill=tk.BOTH, expand=True)
        
        # 添加网格背景效果
        self.create_grid_background(bg_frame)
        
        # 赛博朋克风格主框架 - 带玻璃效果
        main_frame = tk.Frame(bg_frame, bg=self.colors['bg_secondary'], bd=1, relief='solid')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        main_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        
        # 创建霓虹灯效果的头部
        header_frame = tk.Frame(main_frame, bg=self.colors['bg_secondary'], height=90)
        header_frame.pack(fill=tk.X, padx=20, pady=(20, 10))
        header_frame.pack_propagate(False)
        
        # 赛博朋克风格标题 - 带故障效果
        title_container = tk.Frame(header_frame, bg=self.colors['bg_secondary'])
        title_container.pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # 主标题 - 赛博涂鸦风格 - 更加符合赛博朋克2077夜之城街头涂鸦
        # 创建标题Canvas实现更复杂的涂鸦效果
        title_canvas = tk.Canvas(title_container, width=400, height=80, 
                                bg=self.colors['bg_secondary'], highlightthickness=0)
        title_canvas.pack(anchor=tk.W)
        
        # 主标题文字 - 赛博朋克涂鸦风格
        # 使用多个重叠文字创建霓虹发光效果
        title_text = 'CY83R_5P1D3R'
        
        # 外层发光效果
        title_canvas.create_text(200, 45, text=title_text, 
                                font=('Impact', 44, 'bold'),
                                fill=self.colors['secondary'],
                                anchor='center')
        title_canvas.create_text(202, 47, text=title_text, 
                                font=('Impact', 44, 'bold'),
                                fill=self.colors['secondary'],
                                anchor='center')
        # 内层主文字 - 青色霓虹
        title_canvas.create_text(200, 45, text=title_text, 
                                font=('Impact', 44, 'bold'),
                                fill=self.colors['primary'],
                                anchor='center')
        
        # 添加涂鸦装饰元素
        # 左上角装饰
        title_canvas.create_line(10, 20, 50, 10, fill=self.colors['accent'], width=2)
        title_canvas.create_line(10, 30, 40, 25, fill=self.colors['warning'], width=2)
        # 右下角装饰
        title_canvas.create_line(350, 60, 390, 70, fill=self.colors['primary'], width=2)
        title_canvas.create_line(360, 50, 390, 55, fill=self.colors['success'], width=2)
        # 故障条纹装饰
        title_canvas.create_line(150, 10, 150, 80, fill=self.colors['danger'], width=1, dash=(4,4))
        title_canvas.create_line(250, 10, 250, 80, fill=self.colors['secondary'], width=1, dash=(4,4))
        
        # 保存标题标签引用用于故障效果
        self.title_label = title_canvas
        
        # 副标题 - 更具涂鸦风格
        subtitle_label = tk.Label(
            title_container, 
            text='>_ EDGERUNNER_DATA_COLLECTION // NIGHT_CITY_v2.077',
            font=('Consolas', 11, 'bold'),
            fg=self.colors['accent_light'],
            bg=self.colors['bg_secondary']
        )
        subtitle_label.pack(anchor=tk.W, pady=(5, 0))
        
        # 右侧状态信息
        status_right = tk.Frame(header_frame, bg=self.colors['bg_secondary'])
        status_right.pack(side=tk.RIGHT, padx=10, fill=tk.Y)
        
        # 系统时间
        self.time_label = tk.Label(
            status_right,
            text=self.get_current_time(),
            font=('Consolas', 11),
            fg=self.colors['success'],
            bg=self.colors['bg_secondary']
        )
        self.time_label.pack(anchor=tk.E)
        
        # 系统版本
        version_label = tk.Label(
            status_right,
            text='v2.0 // EDGERUNNER EDITION',
            font=('Consolas', 9),
            fg=self.colors['secondary'],
            bg=self.colors['bg_secondary']
        )
        version_label.pack(anchor=tk.E, pady=(2, 0))
        
        # 添加双层装饰线条
        decor_line_top = tk.Frame(main_frame, bg=self.colors['secondary'], height=1)
        decor_line_top.pack(fill=tk.X, padx=20, pady=(0, 2))
        
        decor_line_main = tk.Frame(main_frame, bg=self.colors['primary'], height=2)
        decor_line_main.pack(fill=tk.X, padx=20, pady=(0, 10))
        
        decor_line_bottom = tk.Frame(main_frame, bg=self.colors['secondary'], height=1)
        decor_line_bottom.pack(fill=tk.X, padx=20, pady=(0, 10))
        
        # 内容区域
        content_frame = tk.Frame(main_frame, bg=self.colors['bg_secondary'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # 赛博朋克风格标签页
        notebook = ttk.Notebook(content_frame, style='Tab.TNotebook')
        self.notebook = notebook
        notebook.pack(fill=tk.BOTH, expand=True)
        
        # 创建各个标签页 - 带发光边框和滚动功能
        self.builtin_scroll_container = self.create_scrollable_frame(notebook)
        self.builtin_frame = self.builtin_scroll_container.inner_frame
        
        self.custom_scroll_container = self.create_scrollable_frame(notebook)
        self.custom_frame = self.custom_scroll_container.inner_frame
        
        self.music_scroll_container = self.create_scrollable_frame(notebook)
        self.music_frame = self.music_scroll_container.inner_frame
        
        self.movie_scroll_container = self.create_scrollable_frame(notebook)
        self.movie_frame = self.movie_scroll_container.inner_frame
        
        self.novel_scroll_container = self.create_scrollable_frame(notebook)
        self.novel_frame = self.novel_scroll_container.inner_frame
        
        self.history_scroll_container = self.create_scrollable_frame(notebook)
        self.history_frame = self.history_scroll_container.inner_frame
        
        self.proxy_scroll_container = self.create_scrollable_frame(notebook)
        self.proxy_frame = self.proxy_scroll_container.inner_frame
        
        self.image_scroll_container = self.create_scrollable_frame(notebook)
        self.image_frame = self.image_scroll_container.inner_frame
        
        notebook.add(self.builtin_scroll_container, text='[⚡] 内置爬虫')
        notebook.add(self.custom_scroll_container, text='[🔧] 自定义爬取')
        notebook.add(self.music_scroll_container, text='[🎵] 音乐爬取')
        notebook.add(self.movie_scroll_container, text='[🎬] 电影爬取')
        notebook.add(self.novel_scroll_container, text='[📚] 小说爬取')
        notebook.add(self.image_scroll_container, text='[🖼️] 图片爬取')
        notebook.add(self.history_scroll_container, text='[📋] 任务历史')
        notebook.add(self.proxy_scroll_container, text='[🔌] 代理设置')
        
        self.create_builtin_tab()
        self.create_custom_tab()
        self.create_music_tab()
        self.create_movie_tab()
        self.create_novel_tab()
        self.create_image_tab()
        self.create_history_tab()
        self.create_proxy_tab()
        
        # 赛博朋克风格状态栏 - 带发光效果
        status_frame = tk.Frame(main_frame, bg=self.colors['bg_card'], height=40)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM, padx=20, pady=(10, 20))
        status_frame.pack_propagate(False)
        status_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        
        # 状态指示灯 - 带闪烁效果
        self.status_indicator = tk.Label(
            status_frame,
            text='◉',
            font=('Arial', 14),
            fg=self.colors['success'],
            bg=self.colors['bg_card']
        )
        self.status_indicator.pack(side=tk.LEFT, padx=15)
        
        # 状态文本
        self.status_text = tk.Label(
            status_frame,
            text='> SYSTEM READY // AWAITING COMMANDS',
            font=('Consolas', 10),
            fg=self.colors['text_secondary'],
            bg=self.colors['bg_card']
        )
        self.status_text.pack(side=tk.LEFT, padx=5)
        
        # 爬取状态显示（新增）
        self.status_bar = tk.Label(
            status_frame,
            text='● IDLE',
            font=('Consolas', 10, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card']
        )
        self.status_bar.pack(side=tk.LEFT, padx=15)
        
        # CPU/内存状态模拟
        resource_label = tk.Label(
            status_frame,
            text='CPU: 23% | MEM: 456MB',
            font=('Consolas', 9),
            fg=self.colors['info'],
            bg=self.colors['bg_card']
        )
        resource_label.pack(side=tk.RIGHT, padx=15)
        
        # 启动故障效果动画和时间更新
        self.start_glitch_effect()
        self.update_time()
        
    def create_grid_background(self, parent):
        """创建赛博朋克2077风格的动态网格背景"""
        # 创建多层Canvas实现叠加效果
        # 底层：渐变背景（增加亮度）
        self.bg_canvas = tk.Canvas(parent, bg='#1a1a2e', highlightthickness=0)
        self.bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # 中层：网格层 - 使用中等亮度背景
        self.grid_canvas = tk.Canvas(parent, bg='#1a1a2e', highlightthickness=0)
        self.grid_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # 顶层：扫描线和光晕效果 - 使用中等亮度背景
        self.overlay_canvas = tk.Canvas(parent, bg='#1a1a2e', highlightthickness=0)
        self.overlay_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        
        # 绘制背景
        self.draw_cyber_background()
        
        # 开始动态效果
        self.scanline_offset = 0
        self.animate_scanlines()
        self.pulse_animation()
        
    def draw_cyber_background(self):
        """绘制赛博朋克2077风格背景（增加亮度版本）"""
        if not hasattr(self, 'bg_canvas') or not hasattr(self, 'grid_canvas'):
            return
            
        try:
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            
            if width < 100 or height < 100:
                return
            
            # 清空画布
            self.bg_canvas.delete('all')
            self.grid_canvas.delete('all')
            
            # 绘制渐变背景（赛博朋克2077紫蓝色调 - 增加亮度）
            gradient_steps = 40
            for i in range(gradient_steps):
                ratio = i / gradient_steps
                # 从亮紫蓝到亮蓝再到亮紫粉（增加亮度）
                if ratio < 0.5:
                    r = int(26 + ratio * 20)
                    g = int(26 + ratio * 20)
                    b = int(46 + ratio * 40)
                else:
                    r = int(36 + (ratio - 0.5) * 30)
                    g = int(26 + (ratio - 0.5) * 10)
                    b = int(66 + (ratio - 0.5) * 30)
                color = f'#{r:02x}{g:02x}{b:02x}'
                self.bg_canvas.create_rectangle(0, i * (height // gradient_steps), 
                                               width, (i + 1) * (height // gradient_steps),
                                               fill=color, outline='')
            
            # 绘制城市天际线剪影
            self.draw_city_skyline(width, height)
            
            # 绘制动态网格
            self.draw_cyber_grid(width, height)
            
            # 绘制全息投影效果
            self.draw_holographic_effects(width, height)
        except Exception:
            pass  # 静默处理绘制错误，保持稳定性
    
    def draw_city_skyline(self, width, height):
        """绘制赛博朋克城市天际线"""
        try:
            skyline_height = max(50, height // 6)
            building_widths = [60, 40, 80, 50, 70, 45, 90, 55, 65, 75]
            building_heights = []
            
            for _ in building_widths:
                base_height = skyline_height // 2
                variation = int((skyline_height // 2) * (0.6 + 0.4 * (hash(str(_)) % 100) / 100))
                building_heights.append(base_height + variation)
            
            x = 0
            for i, w in enumerate(building_widths):
                h = building_heights[i]
                # 绘制建筑主体（增加亮度）
                self.bg_canvas.create_rectangle(
                    x, height - h, x + w, height,
                    fill='#1a1a3a', outline='#2a2a5a'
                )
                
                # 添加窗户灯光效果
                window_rows = 4
                window_cols = max(1, w // 15)
                for row in range(window_rows):
                    for col in range(window_cols):
                        if hash(f'{i}{row}{col}') % 3 == 0:  # 随机点亮窗户
                            wx = x + 5 + col * 12
                            wy = height - h + 10 + row * 15
                            if wx + 8 < x + w and wy + 8 < height:
                                # 随机颜色窗户（增加亮度）
                                colors = ['#00ffdd', '#ff3399', '#66ff44', '#ff4444', '#ffcc22']
                                self.bg_canvas.create_rectangle(
                                    wx, wy, wx + 6, wy + 6,
                                    fill=colors[hash(f'{i}{row}{col}') % len(colors)],
                                    outline=''
                                )
                
                x += w
            
            # 添加浮空车光迹（增加亮度）
            for _ in range(3):
                y_pos = height - skyline_height + (hash(str(_)) % (skyline_height // 2))
                start_x = (hash(str(_ * 10)) % width) - 100
                end_x = start_x + 200
                self.bg_canvas.create_line(
                    start_x, y_pos, end_x, y_pos - 30,
                    fill='#00ffdd', width=2,
                    stipple='gray50'
                )
        except Exception:
            pass
    
    def draw_cyber_grid(self, width, height):
        """绘制赛博朋克风格动态网格（增加亮度版本）"""
        try:
            # 主网格线 - 青色（增加亮度）
            grid_size = 60
            for x in range(0, width, grid_size):
                self.grid_canvas.create_line(x, 0, x, height, 
                    fill='#004455', 
                    width=1,
                    tag='grid'
                )
            
            for y in range(0, height, grid_size):
                self.grid_canvas.create_line(0, y, width, y, 
                    fill='#004455', 
                    width=1,
                    tag='grid'
                )
            
            # 次级网格线 - 紫色（增加亮度）
            small_grid = 30
            for x in range(0, width, small_grid):
                self.grid_canvas.create_line(x, 0, x, height, 
                    fill='#3a2a5a', 
                    width=0.5,
                    tag='grid'
                )
            
            for y in range(0, height, small_grid):
                self.grid_canvas.create_line(0, y, width, y, 
                    fill='#3a2a5a', 
                    width=0.5,
                    tag='grid'
                )
            
            # 添加网格交点发光效果（增加亮度）
            for x in range(0, width, grid_size):
                for y in range(0, height, grid_size):
                    glow_size = 3
                    self.grid_canvas.create_oval(
                        x - glow_size, y - glow_size,
                        x + glow_size, y + glow_size,
                        fill='#00ffdd',
                        outline='',
                        tag='grid'
                    )
        except Exception:
            pass
    
    def draw_holographic_effects(self, width, height):
        """绘制全息投影效果（增加亮度版本）"""
        import math
        
        try:
            # 添加随机全息碎片（增加亮度）
            for _ in range(8):
                x = hash(str(_ * 7)) % width
                y = hash(str(_ * 13)) % height
                size = 20 + hash(str(_)) % 30
                
                # 绘制六边形全息碎片
                points = []
                for i in range(6):
                    angle = (i * 60) * math.pi / 180
                    px = x + size * math.cos(angle)
                    py = y + size * math.sin(angle)
                    points.extend([px, py])
                
                # 使用更亮的颜色
                colors = ['#00ffdd', '#ff3399', '#bb44ff', '#66ff44']
                self.grid_canvas.create_polygon(
                    points,
                    fill='',
                    outline=colors[_ % len(colors)],
                    width=2
                )
                
                self.grid_canvas.create_polygon(
                    *points,
                    fill='',
                    outline='#00ffdd',
                    width=1,
                    stipple='gray50',
                    tag='grid'
                )
        except Exception:
            pass
    
    def animate_scanlines(self):
        """动画扫描线效果（优化稳定性）"""
        if not hasattr(self, 'overlay_canvas') or not self._animation_running:
            return
        
        try:
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            
            if width < 10 or height < 10:
                return
            if not self._animation_running:
                return
            
            self.overlay_canvas.delete('scanline')
            
            # 绘制动态扫描线
            scanline_y = self.scanline_offset % height
            
            # 主扫描线（增加亮度）
            self.overlay_canvas.create_line(0, scanline_y, width, scanline_y,
                fill='#00ffdd',
                width=1,
                tag='scanline'
            )
            
            # 扫描线光晕效果 - 使用不同亮度的青色（增加亮度）
            gradient_height = 15
            colors = ['#00ffdd', '#00ddbb', '#00bb99', '#009977', '#006655']
            for i in range(gradient_height):
                y = scanline_y - i
                if y >= 0:
                    color_index = min(i // 3, len(colors) - 1)
                    self.overlay_canvas.create_line(0, y, width, y,
                        fill=colors[color_index],
                        width=1,
                        tag='scanline'
                    )
            
            self.scanline_offset += 2
            if self._animation_running:
                self.root.after(50, self.animate_scanlines)
        except Exception:
            pass
    
    def pulse_animation(self):
        """脉冲发光动画效果（优化稳定性）"""
        if not hasattr(self, 'grid_canvas') or not self._animation_running:
            return
        
        try:
            width = self.root.winfo_width()
            height = self.root.winfo_height()
            
            if width < 10 or height < 10:
                return
            if not self._animation_running:
                return
            
            # 更新网格交点发光效果
            self.grid_canvas.delete('pulse')
            
            import time
            pulse_phase = (time.time() * 2) % (3.14159 * 2)
            pulse_intensity = (1 + pulse_phase) / 2
            
            # 根据脉冲强度选择颜色（增加亮度）
            if pulse_intensity > 0.7:
                glow_color = '#00ffdd'
            elif pulse_intensity > 0.4:
                glow_color = '#00ddaa'
            else:
                glow_color = '#00aa88'
            
            grid_size = 60
            glow_size = 2 + int(pulse_intensity * 2)
            
            for x in range(0, width, grid_size):
                for y in range(0, height, grid_size):
                    self.grid_canvas.create_oval(
                        x - glow_size, y - glow_size,
                        x + glow_size, y + glow_size,
                        fill=glow_color,
                        outline='',
                        tag='pulse'
                    )
            
            if self._animation_running:
                self.root.after(100, self.pulse_animation)
        except Exception:
            pass
    
    def get_current_time(self):
        """获取当前时间的赛博朋克风格格式"""
        return time.strftime('%Y.%m.%d // %H:%M:%S')
    
    def update_time(self):
        """更新时间显示"""
        try:
            if not self._animation_running:
                return
            self.time_label.config(text=self.get_current_time())
            if self._animation_running:
                self.time_label.after(1000, self.update_time)
        except Exception:
            pass
    
    def start_glitch_effect(self):
        """启动标题故障效果动画"""
        self.glitch_active = False
        self.glitch_interval = 5000  # 每5秒可能触发一次故障
        self.trigger_glitch_check()
    
    def trigger_glitch_check(self):
        """检查是否触发故障效果"""
        if not self._animation_running:
            return
        import random
        if random.random() < 0.15:  # 15%概率触发
            self.activate_glitch()
        if self._animation_running:
            self.root.after(self.glitch_interval, self.trigger_glitch_check)
    
    def activate_glitch(self):
        """激活故障效果 - 随机生成故障帧（适用于Canvas标题）"""
        if self.glitch_active:
            return
        
        self.glitch_active = True
        original_text = 'CY83R_5P1D3R'
        
        import random
        
        # 赛博涂鸦风格字符替换映射 - 更复杂的故障字符
        cyber_chars = {
            'C': ['¢', '<', '©', 'C', '⊂', '⊃'],
            'Y': ['¥', 'Y', 'Ψ', 'λ', 'γ'],
            '8': ['B', '8', '∞', '⊗', '*'],
            '3': ['E', '3', 'ε', 'Σ', 'ξ'],
            'R': ['®', 'R', 'Я', '℞', '↻'],
            '_': ['_', '-', '=', '~', '|'],
            '5': ['S', '$', '5', '§', '∑'],
            'P': ['P', '|°', 'ρ', 'π', 'þ'],
            '1': ['I', '!', '|', '1', 'ℓ'],
            'D': ['D', '|)', 'ð', 'Ð', '⊓']
        }
        
        def generate_glitch_frame(text):
            """随机生成故障帧"""
            result = []
            for char in text:
                if char.upper() in cyber_chars and random.random() > 0.5:
                    result.append(random.choice(cyber_chars[char.upper()]))
                else:
                    result.append(char)
            return ''.join(result)
        
        # 赛博朋克故障颜色
        glitch_colors = [
            self.colors['primary'], 
            self.colors['secondary'], 
            self.colors['danger'], 
            self.colors['accent'],
            self.colors['warning'],
            self.colors['info']
        ]
        
        def animate(frame_count=0):
            if frame_count < 10:  # 10帧随机故障效果
                glitch_text = generate_glitch_frame(original_text)
                # 清空画布并重新绘制故障文字
                self.title_label.delete('all')
                
                # 添加故障偏移效果
                offset_x = random.randint(-3, 3)
                offset_y = random.randint(-2, 2)
                
                # 绘制多层故障文字
                for i in range(3):
                    layer_offset = random.randint(-2, 2)
                    layer_color = random.choice(glitch_colors)
                    self.title_label.create_text(
                        200 + offset_x + layer_offset, 
                        45 + offset_y, 
                        text=glitch_text, 
                        font=('Impact', 44, 'bold'),
                        fill=layer_color,
                        anchor='center'
                    )
                
                # 添加随机故障条纹
                if random.random() > 0.6:
                    line_y = random.randint(10, 70)
                    line_color = random.choice([self.colors['danger'], self.colors['secondary']])
                    self.title_label.create_line(
                        0, line_y, 400, line_y, 
                        fill=line_color, 
                        width=2 + random.randint(0, 2)
                    )
                
                # 随机延迟增强随机性
                delay = random.randint(20, 60)
                self.root.after(delay, animate, frame_count + 1)
            else:
                # 恢复正常标题
                self.title_label.delete('all')
                self.title_label.create_text(200, 45, text=original_text, 
                                          font=('Impact', 44, 'bold'),
                                          fill=self.colors['secondary'],
                                          anchor='center')
                self.title_label.create_text(202, 47, text=original_text, 
                                          font=('Impact', 44, 'bold'),
                                          fill=self.colors['secondary'],
                                          anchor='center')
                self.title_label.create_text(200, 45, text=original_text, 
                                          font=('Impact', 44, 'bold'),
                                          fill=self.colors['primary'],
                                          anchor='center')
                # 重新添加装饰元素
                self.title_label.create_line(10, 20, 50, 10, fill=self.colors['accent'], width=2)
                self.title_label.create_line(10, 30, 40, 25, fill=self.colors['warning'], width=2)
                self.title_label.create_line(350, 60, 390, 70, fill=self.colors['primary'], width=2)
                self.title_label.create_line(360, 50, 390, 55, fill=self.colors['success'], width=2)
                self.title_label.create_line(150, 10, 150, 80, fill=self.colors['danger'], width=1, dash=(4,4))
                self.title_label.create_line(250, 10, 250, 80, fill=self.colors['secondary'], width=1, dash=(4,4))
                self.glitch_active = False
        
        animate()
    
    def toggle_music_batch_mode(self):
        """切换音乐批量模式"""
        if self.music_batch_var.get():
            self.music_batch_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        else:
            self.music_batch_frame.pack_forget()
    
    def toggle_movie_batch_mode(self):
        """切换电影批量模式"""
        if self.movie_batch_var.get():
            self.movie_batch_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        else:
            self.movie_batch_frame.pack_forget()
    
    def parse_batch_urls(self, text_widget):
        """解析批量URL列表"""
        urls = []
        content = text_widget.get('1.0', tk.END).strip()
        for line in content.split('\n'):
            line = line.strip()
            # 跳过注释和空行
            if line and not line.startswith('#'):
                urls.append(line)
        return urls
    
    def create_history_tab(self):
        """创建任务历史标签页（优化版本）"""
        # 控制按钮区域
        btn_frame = tk.Frame(self.history_frame, bg=self.colors['bg_card'])
        btn_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        self.history_clear_btn = tk.Button(
            btn_frame, 
            text='[🗑️] 清空历史',
            command=self.clear_history,
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white'
        )
        self.history_clear_btn.pack(side=tk.RIGHT)
        
        self.history_refresh_btn = tk.Button(
            btn_frame, 
            text='[🔄] 刷新',
            command=self.refresh_history,
            font=('Microsoft YaHei UI', 10, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=20,
            pady=8,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary']
        )
        self.history_refresh_btn.pack(side=tk.RIGHT, padx=(0, 10))
        
        # 搜索过滤区域
        search_frame = tk.Frame(self.history_frame, bg=self.colors['bg_card'])
        search_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        
        # 搜索框
        tk.Label(search_frame, text='🔍', font=('Consolas', 11), fg=self.colors['primary'], bg=self.colors['bg_card']).pack(side=tk.LEFT, padx=(0, 5))
        self.history_search_entry = ttk.Entry(search_frame)
        self.history_search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.history_search_entry.insert(0, '搜索任务...')
        
        # 类型过滤
        self.history_type_var = tk.StringVar(value='all')
        type_combo = ttk.Combobox(search_frame, textvariable=self.history_type_var, state='readonly', width=12)
        type_combo['values'] = ('all', 'builtin', 'custom', 'music', 'movie', 'novel')
        type_combo.pack(side=tk.LEFT, padx=(10, 5))
        
        # 状态过滤
        self.history_status_var = tk.StringVar(value='all')
        status_combo = ttk.Combobox(search_frame, textvariable=self.history_status_var, state='readonly', width=12)
        status_combo['values'] = ('all', 'success', 'failed')
        status_combo.pack(side=tk.LEFT, padx=(0, 10))
        
        # 搜索按钮
        self.history_search_btn = tk.Button(
            search_frame,
            text='[🔍] 搜索',
            command=self.search_history,
            font=('Microsoft YaHei UI', 9, 'bold'),
            bg=self.colors['accent'],
            fg='white',
            relief='flat',
            padx=15,
            pady=5,
            cursor='hand2'
        )
        self.history_search_btn.pack(side=tk.LEFT)
        
        # 统计面板
        stats_frame = tk.LabelFrame(
            self.history_frame, 
            text='[📊] 统计概览',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        stats_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        stats_frame.pack(fill=tk.X, padx=15, pady=(0, 10))
        
        stats_grid = tk.Frame(stats_frame, bg=self.colors['bg_card'])
        stats_grid.pack(fill=tk.X, padx=15, pady=10)
        
        # 统计数据
        try:
            history = self.task_history.get_history()
            total = len(history) if history else 0
            success = sum(1 for t in history if t.get('status') == 'success')
            failed = sum(1 for t in history if t.get('status') == 'failed')
        except Exception:
            total, success, failed = 0, 0, 0
        
        tk.Label(stats_grid, text=f'> 总任务数:', font=('Consolas', 10), fg=self.colors['text_secondary'], bg=self.colors['bg_card']).grid(row=0, column=0, sticky=tk.W, padx=20)
        tk.Label(stats_grid, text=f'{total}', font=('Consolas', 12, 'bold'), fg=self.colors['primary'], bg=self.colors['bg_card']).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        tk.Label(stats_grid, text=f'> 成功:', font=('Consolas', 10), fg=self.colors['text_secondary'], bg=self.colors['bg_card']).grid(row=0, column=2, sticky=tk.W, padx=30)
        tk.Label(stats_grid, text=f'{success}', font=('Consolas', 12, 'bold'), fg=self.colors['success'], bg=self.colors['bg_card']).grid(row=0, column=3, sticky=tk.W, padx=5)
        
        tk.Label(stats_grid, text=f'> 失败:', font=('Consolas', 10), fg=self.colors['text_secondary'], bg=self.colors['bg_card']).grid(row=0, column=4, sticky=tk.W, padx=30)
        tk.Label(stats_grid, text=f'{failed}', font=('Consolas', 12, 'bold'), fg=self.colors['danger'], bg=self.colors['bg_card']).grid(row=0, column=5, sticky=tk.W, padx=5)
        
        # 历史记录表格
        table_frame = tk.LabelFrame(
            self.history_frame, 
            text='[📋] 任务列表',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        table_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        self.history_tree = ttk.Treeview(table_frame, show='headings')
        self.history_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 定义列
        self.history_tree['columns'] = ('id', 'type', 'url', 'status', 'count', 'time')
        self.history_tree.heading('id', text='ID')
        self.history_tree.heading('type', text='类型')
        self.history_tree.heading('url', text='目标URL')
        self.history_tree.heading('status', text='状态')
        self.history_tree.heading('count', text='数据量')
        self.history_tree.heading('time', text='时间')
        
        # 设置列宽 - 使用最小宽度并允许拉伸
        self.history_tree.column('id', minwidth=50, width=60, stretch=tk.YES, anchor=tk.CENTER)
        self.history_tree.column('type', minwidth=70, width=90, stretch=tk.YES, anchor=tk.CENTER)
        self.history_tree.column('url', minwidth=200, width=300, stretch=tk.YES, anchor=tk.W)
        self.history_tree.column('status', minwidth=60, width=80, stretch=tk.YES, anchor=tk.CENTER)
        self.history_tree.column('count', minwidth=50, width=70, stretch=tk.YES, anchor=tk.CENTER)
        self.history_tree.column('time', minwidth=100, width=120, stretch=tk.YES, anchor=tk.CENTER)
        
        # 填充数据
        self.refresh_history()
    
    def refresh_history(self):
        """刷新历史记录"""
        try:
            for i in self.history_tree.get_children():
                self.history_tree.delete(i)
            
            history = self.task_history.get_history()
            for task in history:
                if not isinstance(task, dict):
                    continue
                status_icon = '✓' if task.get('status') == 'success' else '✗'
                
                # 根据任务类型设置图标
                type_icons = {
                    'builtin': '[⚡]',
                    'custom': '[🔧]',
                    'music': '[🎵]',
                    'movie': '[🎬]',
                    'novel': '[📚]'
                }
                task_type = type_icons.get(task.get('type', ''), '[🔹]')
                url = task.get('url', '')
                
                self.history_tree.insert('', tk.END, values=(
                    task.get('id', ''),
                    task_type,
                    url[:50] + '...' if len(url) > 50 else url,
                    status_icon,
                    task.get('data_count', 0),
                    task.get('time', '')
                ))
        except Exception:
            pass  # 静默处理错误，保持稳定性
    
    def search_history(self):
        """搜索历史记录"""
        try:
            keyword = self.history_search_entry.get()
            task_type = self.history_type_var.get()
            status = self.history_status_var.get()
            
            # 清空表格
            for i in self.history_tree.get_children():
                self.history_tree.delete(i)
            
            # 搜索
            results = self.task_history.search_history(keyword, task_type, status)
            
            # 根据任务类型设置图标
            type_icons = {
                'builtin': '[⚡]',
                'custom': '[🔧]',
                'music': '[🎵]',
                'movie': '[🎬]',
                'novel': '[📚]'
            }
            
            for task in results:
                if not isinstance(task, dict):
                    continue
                status_icon = '✓' if task.get('status') == 'success' else '✗'
                task_type = type_icons.get(task.get('type', ''), '[🔹]')
                url = task.get('url', '')
                
                self.history_tree.insert('', tk.END, values=(
                    task.get('id', ''),
                    task_type,
                    url[:50] + '...' if len(url) > 50 else url,
                    status_icon,
                    task.get('data_count', 0),
                    task.get('time', '')
                ))
        except Exception:
            pass
    
    def clear_history(self):
        """清空历史记录"""
        try:
            if messagebox.askyesno('确认清空', '确定要清空所有任务历史吗？'):
                self.task_history.clear_history()
                self.refresh_history()
        except Exception:
            pass
    
    def create_proxy_tab(self):
        """创建代理设置标签页"""
        # 代理配置区域
        config_frame = tk.LabelFrame(
            self.proxy_frame, 
            text='[🔌] 代理服务器配置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        config_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        config_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        config_grid = tk.Frame(config_frame, bg=self.colors['bg_card'])
        config_grid.pack(fill=tk.X, padx=15, pady=15)
        
        # 启用代理
        self.proxy_enabled_var = tk.BooleanVar(value=self.proxy_manager.proxy_config['enabled'])
        proxy_check = tk.Checkbutton(
            config_grid,
            text='> 启用代理',
            variable=self.proxy_enabled_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['primary']
        )
        proxy_check.grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=8)
        
        # 协议选择
        tk.Label(config_grid, text='> 协议:', font=('Microsoft YaHei UI', 10, 'bold'), fg=self.colors['text_primary'], bg=self.colors['bg_card']).grid(row=1, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        self.proxy_protocol_var = tk.StringVar(value=self.proxy_manager.proxy_config['protocol'])
        protocol_combo = ttk.Combobox(
            config_grid, 
            textvariable=self.proxy_protocol_var, 
            state='readonly', 
            width=10
        )
        protocol_combo['values'] = ('http', 'https', 'socks5')
        protocol_combo.grid(row=1, column=1, sticky=tk.W, pady=8)
        
        # 主机地址
        tk.Label(config_grid, text='> 主机:', font=('Microsoft YaHei UI', 10, 'bold'), fg=self.colors['text_primary'], bg=self.colors['bg_card']).grid(row=2, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        self.proxy_host_entry = ttk.Entry(config_grid, width=30)
        self.proxy_host_entry.insert(0, self.proxy_manager.proxy_config['host'])
        self.proxy_host_entry.grid(row=2, column=1, sticky=tk.W, pady=8)
        
        # 端口
        tk.Label(config_grid, text='> 端口:', font=('Microsoft YaHei UI', 10, 'bold'), fg=self.colors['text_primary'], bg=self.colors['bg_card']).grid(row=3, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        self.proxy_port_entry = ttk.Entry(config_grid, width=15)
        self.proxy_port_entry.insert(0, self.proxy_manager.proxy_config['port'])
        self.proxy_port_entry.grid(row=3, column=1, sticky=tk.W, pady=8)
        
        # 用户名（可选）
        tk.Label(config_grid, text='> 用户名:', font=('Microsoft YaHei UI', 10, 'bold'), fg=self.colors['text_primary'], bg=self.colors['bg_card']).grid(row=4, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        self.proxy_user_entry = ttk.Entry(config_grid, width=30)
        self.proxy_user_entry.insert(0, self.proxy_manager.proxy_config['username'])
        self.proxy_user_entry.grid(row=4, column=1, sticky=tk.W, pady=8)
        
        # 密码（可选）
        tk.Label(config_grid, text='> 密码:', font=('Microsoft YaHei UI', 10, 'bold'), fg=self.colors['text_primary'], bg=self.colors['bg_card']).grid(row=5, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        self.proxy_pass_entry = ttk.Entry(config_grid, width=30, show='*')
        self.proxy_pass_entry.insert(0, self.proxy_manager.proxy_config['password'])
        self.proxy_pass_entry.grid(row=5, column=1, sticky=tk.W, pady=8)
        
        # 按钮区域
        button_frame = tk.Frame(config_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(15, 10), padx=15)
        
        self.proxy_save_btn = tk.Button(
            button_frame, 
            text='[💾] 保存配置',
            command=self.save_proxy_config,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary']
        )
        self.proxy_save_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.proxy_test_btn = tk.Button(
            button_frame, 
            text='[🔍] 测试连接',
            command=self.test_proxy_connection,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['accent'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['accent_light'],
            activeforeground='white'
        )
        self.proxy_test_btn.pack(side=tk.LEFT)
        
        # 当前代理状态
        status_frame = tk.LabelFrame(
            self.proxy_frame, 
            text='[📡] 当前状态',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        status_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        status_frame.pack(fill=tk.X, padx=15, pady=10)
        
        self.proxy_status_label = tk.Label(
            status_frame,
            text='> 代理状态: ' + ('已启用' if self.proxy_manager.proxy_config['enabled'] else '已禁用'),
            font=('Consolas', 10),
            fg=self.colors['success'] if self.proxy_manager.proxy_config['enabled'] else self.colors['text_dim'],
            bg=self.colors['bg_card']
        )
        self.proxy_status_label.pack(anchor=tk.W, padx=15, pady=10)
        
        proxy_url = self.proxy_manager.get_proxy_url()
        self.proxy_url_label = tk.Label(
            status_frame,
            text='> 代理地址: ' + (proxy_url if proxy_url else '未配置'),
            font=('Consolas', 9),
            fg=self.colors['info'],
            bg=self.colors['bg_card']
        )
        self.proxy_url_label.pack(anchor=tk.W, padx=15, pady=5)
    
    def save_proxy_config(self):
        """保存代理配置"""
        self.proxy_manager.proxy_config['enabled'] = self.proxy_enabled_var.get()
        self.proxy_manager.proxy_config['protocol'] = self.proxy_protocol_var.get()
        self.proxy_manager.proxy_config['host'] = self.proxy_host_entry.get()
        self.proxy_manager.proxy_config['port'] = self.proxy_port_entry.get()
        self.proxy_manager.proxy_config['username'] = self.proxy_user_entry.get()
        self.proxy_manager.proxy_config['password'] = self.proxy_pass_entry.get()
        self.proxy_manager.save_config()
        
        # 更新状态显示
        self.proxy_status_label.config(
            text='> 代理状态: ' + ('已启用' if self.proxy_manager.proxy_config['enabled'] else '已禁用'),
            fg=self.colors['success'] if self.proxy_manager.proxy_config['enabled'] else self.colors['text_dim']
        )
        proxy_url = self.proxy_manager.get_proxy_url()
        self.proxy_url_label.config(text='> 代理地址: ' + (proxy_url if proxy_url else '未配置'))
        
        messagebox.showinfo('保存成功', '代理配置已保存！')
    
    def test_proxy_connection(self):
        """测试代理连接"""
        proxy_url = self.proxy_manager.get_proxy_url()
        if not proxy_url:
            messagebox.showwarning('警告', '请先配置代理服务器！')
            return
        
        try:
            import requests
            response = requests.get('https://www.google.com', proxies={'http': proxy_url, 'https': proxy_url}, timeout=10)
            if response.status_code == 200:
                messagebox.showinfo('测试成功', '代理连接正常！')
            else:
                messagebox.showerror('测试失败', f'连接失败，状态码: {response.status_code}')
        except Exception as e:
            messagebox.showerror('测试失败', f'连接错误: {str(e)}')
    
    def log_task(self, task_type, url, status, data_count=0, error_msg=''):
        """记录任务到历史"""
        self.task_history.add_task(task_type, url, status, data_count, error_msg)
    
    def create_builtin_tab(self):
        # 赛博朋克风格配置区域
        config_frame = tk.LabelFrame(
            self.builtin_frame, 
            text='[⚙️] 爬虫配置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        config_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        config_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        config_grid = tk.Frame(config_frame, bg=self.colors['bg_card'])
        config_grid.pack(fill=tk.X, padx=15, pady=15)
        
        # 爬虫选择
        tk.Label(
            config_grid, 
            text='> 选择爬虫:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.builtin_spider_var = tk.StringVar()
        self.builtin_spider_combo = ttk.Combobox(
            config_grid, 
            textvariable=self.builtin_spider_var, 
            state='readonly', 
            width=25
        )
        self.builtin_spider_combo['values'] = ('example',)
        self.builtin_spider_combo.current(0)
        self.builtin_spider_combo.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        # 输出格式
        tk.Label(
            config_grid, 
            text='> 输出格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=1, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.builtin_format_var = tk.StringVar()
        self.builtin_format_combo = ttk.Combobox(
            config_grid, 
            textvariable=self.builtin_format_var, 
            state='readonly', 
            width=25
        )
        self.builtin_format_combo['values'] = ('csv', 'json', 'xlsx', 'txt', 'xml', 'md', 'jsonl', 'html')
        self.builtin_format_combo.current(0)
        self.builtin_format_combo.grid(row=1, column=1, sticky=tk.W, pady=8)
        
        # 输出文件名
        tk.Label(
            config_grid, 
            text='> 输出文件名:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=2, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.builtin_filename_entry = ttk.Entry(config_grid, width=35)
        self.builtin_filename_entry.insert(0, 'output_builtin')
        self.builtin_filename_entry.grid(row=2, column=1, sticky=tk.W, pady=8)
        
        # 按钮区域
        button_frame = tk.Frame(config_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        # 霓虹发光按钮
        self.builtin_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始爬取',
            command=self.start_builtin_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.builtin_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.builtin_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止爬取',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.builtin_stop_btn.pack(side=tk.LEFT)
        
        # 进度条区域
        progress_frame = tk.Frame(self.builtin_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 系统状态:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.builtin_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.builtin_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.builtin_progress_bar['value'] = 0
        
        # 赛博朋克风格数据面板
        paned_window = tk.PanedWindow(self.builtin_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 日志信息',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.builtin_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.builtin_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.builtin_log_text.insert(tk.END, '[SYSTEM] 内置爬虫模块已就绪\n')
        self.builtin_log_text.config(state=tk.DISABLED)
        
        # 数据预览区域
        data_frame = tk.LabelFrame(
            paned_window, 
            text='[📊] 数据预览',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        data_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(data_frame, minsize=300)
        
        self.builtin_data_tree = ttk.Treeview(data_frame, show='headings')
        self.builtin_data_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 设置数据表格样式
        self.builtin_data_tree.heading('#0', text='ID')
        self.builtin_data_tree.column('#0', width=50, anchor=tk.CENTER)
        self.builtin_data_tree.tag_configure('heading', font=('Microsoft YaHei UI', 10, 'bold'))
    
    def create_custom_tab(self):
        # URL输入区域
        url_frame = tk.LabelFrame(
            self.custom_frame, 
            text='[🌐] 目标网址',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        url_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        url_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        url_container = tk.Frame(url_frame, bg=self.colors['bg_card'])
        url_container.pack(fill=tk.X, padx=15, pady=15)
        
        self.custom_url_entry = ttk.Entry(url_container)
        self.custom_url_entry.insert(0, 'https://example.com')
        self.custom_url_entry.pack(fill=tk.X, ipady=6, padx=5)
        
        # 解析选项区域
        options_frame = tk.LabelFrame(
            self.custom_frame, 
            text='[⚙️] 解析选项',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        options_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        options_frame.pack(fill=tk.X, padx=15, pady=10)
        
        options_grid = tk.Frame(options_frame, bg=self.colors['bg_card'])
        options_grid.pack(fill=tk.X, padx=15, pady=15)
        
        self.parse_options = {
            'title': tk.BooleanVar(value=True),
            'paragraphs': tk.BooleanVar(value=True),
            'links': tk.BooleanVar(value=False),
            'images': tk.BooleanVar(value=False),
            'meta': tk.BooleanVar(value=False),
            'headings': tk.BooleanVar(value=False)
        }
        
        option_labels = {
            'title': '📄 标题 (Title/H1)',
            'paragraphs': '📝 段落内容',
            'links': '🔗 链接列表',
            'images': '🖼️ 图片信息',
            'meta': '📋 元数据',
            'headings': '📌 所有标题'
        }
        
        row, col = 0, 0
        for key, var in self.parse_options.items():
            chk = tk.Checkbutton(
                options_grid, 
                text=option_labels[key], 
                variable=var,
                font=('Microsoft YaHei UI', 10),
                fg=self.colors['text_primary'],
                bg=self.colors['bg_card'],
                selectcolor=self.colors['bg_tertiary'],
                activebackground=self.colors['bg_card'],
                activeforeground=self.colors['primary'],
                cursor='hand2'
            )
            chk.grid(row=row, column=col, sticky=tk.W, padx=20, pady=6)
            col += 1
            if col > 2:
                col = 0
                row += 1
        
        # 高级选项区域
        advanced_frame = tk.LabelFrame(
            self.custom_frame, 
            text='[🔧] 高级选项',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        advanced_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        advanced_frame.pack(fill=tk.X, padx=15, pady=10)
        
        advanced_grid = tk.Frame(advanced_frame, bg=self.colors['bg_card'])
        advanced_grid.pack(fill=tk.X, padx=15, pady=15)
        
        # 深度爬取选项
        self.custom_depth_var = tk.BooleanVar(value=False)
        depth_chk = tk.Checkbutton(
            advanced_grid,
            text='🔗 启用深度爬取',
            variable=self.custom_depth_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            selectcolor=self.colors['bg_tertiary'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['primary'],
            cursor='hand2',
            command=self.toggle_depth_options
        )
        depth_chk.grid(row=0, column=0, sticky=tk.W, padx=10, pady=8)
        
        # 最大深度
        tk.Label(
            advanced_grid,
            text='最大深度:',
            font=('Microsoft YaHei UI', 10),
            fg=self.colors['text_secondary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=1, sticky=tk.W, padx=(20, 5), pady=8)
        
        self.custom_max_depth_var = tk.IntVar(value=2)
        self.custom_max_depth_spin = tk.Spinbox(
            advanced_grid,
            from_=1,
            to=10,
            textvariable=self.custom_max_depth_var,
            width=5,
            state=tk.DISABLED,
            font=('Consolas', 10),
            bg=self.colors['bg_tertiary'],
            fg=self.colors['text_primary']
        )
        self.custom_max_depth_spin.grid(row=0, column=2, sticky=tk.W, padx=5, pady=8)
        
        # 最大页面数
        tk.Label(
            advanced_grid,
            text='最大页面数:',
            font=('Microsoft YaHei UI', 10),
            fg=self.colors['text_secondary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=3, sticky=tk.W, padx=(30, 5), pady=8)
        
        self.custom_max_pages_var = tk.IntVar(value=50)
        self.custom_max_pages_spin = tk.Spinbox(
            advanced_grid,
            from_=1,
            to=1000,
            textvariable=self.custom_max_pages_var,
            width=5,
            state=tk.DISABLED,
            font=('Consolas', 10),
            bg=self.colors['bg_tertiary'],
            fg=self.colors['text_primary']
        )
        self.custom_max_pages_spin.grid(row=0, column=4, sticky=tk.W, padx=5, pady=8)
        
        # 断点续爬选项
        self.custom_resume_var = tk.BooleanVar(value=True)
        resume_chk = tk.Checkbutton(
            advanced_grid,
            text='🔄 启用断点续爬',
            variable=self.custom_resume_var,
            font=('Microsoft YaHei UI', 10),
            fg=self.colors['success'],
            bg=self.colors['bg_card'],
            selectcolor=self.colors['bg_tertiary'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['success'],
            cursor='hand2'
        )
        resume_chk.grid(row=0, column=5, sticky=tk.W, padx=(30, 10), pady=8)
        
        # 输出设置区域
        output_frame = tk.LabelFrame(
            self.custom_frame, 
            text='[💾] 输出设置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        output_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        output_frame.pack(fill=tk.X, padx=15, pady=10)
        
        output_grid = tk.Frame(output_frame, bg=self.colors['bg_card'])
        output_grid.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            output_grid, 
            text='> 输出格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.custom_format_var = tk.StringVar()
        self.custom_format_combo = ttk.Combobox(
            output_grid, 
            textvariable=self.custom_format_var, 
            state='readonly', 
            width=25
        )
        self.custom_format_combo['values'] = ('csv', 'json', 'xlsx', 'txt', 'xml', 'md', 'jsonl', 'html')
        self.custom_format_combo.current(0)
        self.custom_format_combo.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        tk.Label(
            output_grid, 
            text='> 输出文件名:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=2, sticky=tk.W, padx=(30, 15), pady=8)
        
        self.custom_filename_entry = ttk.Entry(output_grid, width=28)
        self.custom_filename_entry.insert(0, 'output_custom')
        self.custom_filename_entry.grid(row=0, column=3, sticky=tk.W, pady=8)
        
        # 按钮区域
        button_frame = tk.Frame(output_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        self.custom_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始爬取',
            command=self.start_custom_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.custom_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.custom_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止爬取',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.custom_stop_btn.pack(side=tk.LEFT)
        
        # 进度条
        progress_frame = tk.Frame(self.custom_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 系统状态:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.custom_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.custom_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.custom_progress_bar['value'] = 0
        
        # 数据面板
        paned_window = tk.PanedWindow(self.custom_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 日志信息',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.custom_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.custom_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.custom_log_text.insert(tk.END, '[SYSTEM] 自定义爬虫模块已就绪\n')
        self.custom_log_text.config(state=tk.DISABLED)
        
        # 数据预览区域
        data_frame = tk.LabelFrame(
            paned_window, 
            text='[📊] 数据预览',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        data_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(data_frame, minsize=300)
        
        self.custom_data_tree = ttk.Treeview(data_frame, show='headings')
        self.custom_data_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 快捷链接区域
        quick_links_frame = tk.LabelFrame(
            self.custom_frame, 
            text='[🔗] 快捷链接',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        quick_links_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        quick_links_frame.pack(fill=tk.X, padx=15, pady=(10, 15))
        
        quick_links = [
            ('示例网站', 'https://example.com'),
            ('百度', 'https://www.baidu.com'),
            ('GitHub', 'https://github.com')
        ]
        
        link_frame = tk.Frame(quick_links_frame, bg=self.colors['bg_card'])
        link_frame.pack(fill=tk.X, padx=15, pady=10)
        
        for name, url in quick_links:
            btn = tk.Button(
                link_frame, 
                text=f'[🌐] {name}',
                command=lambda u=url: self.set_url(u),
                font=('Microsoft YaHei UI', 10),
                bg=self.colors['bg_tertiary'],
                fg=self.colors['primary'],
                relief='flat',
                padx=18,
                pady=8,
                cursor='hand2',
                activebackground=self.colors['primary'],
                activeforeground=self.colors['bg_primary'],
                bd=1,
                highlightbackground=self.colors['primary'],
                highlightcolor=self.colors['primary'],
                highlightthickness=0
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def create_music_tab(self):
        # URL输入区域
        url_frame = tk.LabelFrame(
            self.music_frame, 
            text='[🎵] 音乐网站地址',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        url_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        url_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        url_container = tk.Frame(url_frame, bg=self.colors['bg_card'])
        url_container.pack(fill=tk.X, padx=15, pady=15)
        
        self.music_url_entry = ttk.Entry(url_container, width=90)
        self.music_url_entry.insert(0, 'https://www.kuwo.cn/')
        self.music_url_entry.pack(fill=tk.X, ipady=6)
        
        # 输出设置区域
        output_frame = tk.LabelFrame(
            self.music_frame, 
            text='[💾] 输出设置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        output_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        output_frame.pack(fill=tk.X, padx=15, pady=10)
        
        output_grid = tk.Frame(output_frame, bg=self.colors['bg_card'])
        output_grid.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            output_grid, 
            text='> 输出格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.music_format_var = tk.StringVar()
        self.music_format_combo = ttk.Combobox(
            output_grid, 
            textvariable=self.music_format_var, 
            state='readonly', 
            width=25
        )
        # 音乐数据支持的格式（全部8种）
        self.music_format_combo['values'] = ('csv', 'json', 'xlsx', 'txt', 'xml', 'md', 'jsonl', 'html')
        self.music_format_combo.current(0)
        self.music_format_combo.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        tk.Label(
            output_grid, 
            text='> 输出文件名:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=2, sticky=tk.W, padx=(30, 15), pady=8)
        
        self.music_filename_entry = ttk.Entry(output_grid, width=28)
        self.music_filename_entry.insert(0, 'music_output')
        self.music_filename_entry.grid(row=0, column=3, sticky=tk.W, pady=8)
        
        # 批量模式切换
        self.music_batch_var = tk.BooleanVar(value=False)
        self.music_batch_check = tk.Checkbutton(
            output_grid,
            text='> 批量模式',
            variable=self.music_batch_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['accent'],
            command=self.toggle_music_batch_mode
        )
        self.music_batch_check.grid(row=0, column=4, sticky=tk.W, padx=(30, 0), pady=8)
        
        # 下载文件选项
        self.music_download_var = tk.BooleanVar(value=False)
        self.music_download_check = tk.Checkbutton(
            output_grid,
            text='> 下载文件',
            variable=self.music_download_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['success'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['success']
        )
        self.music_download_check.grid(row=0, column=5, sticky=tk.W, padx=(20, 0), pady=8)
        
        # 批量URL输入区域（默认隐藏）
        self.music_batch_frame = tk.Frame(self.music_frame, bg=self.colors['bg_card'])
        
        batch_label = tk.Label(
            self.music_batch_frame,
            text='[📋] 批量URL列表（每行一个URL）:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card']
        )
        batch_label.pack(anchor=tk.W, pady=(10, 5))
        
        self.music_batch_text = tk.Text(self.music_batch_frame, height=6, width=80,
                                       bg=self.colors['bg_primary'], fg=self.colors['text_primary'],
                                       insertbackground=self.colors['primary'])
        self.music_batch_text.pack(fill=tk.X, padx=5)
        self.music_batch_text.insert(tk.END, '# 在此输入多个URL，每行一个\n# 示例:\n# https://music.example.com/playlist1\n# https://music.example.com/playlist2')
        
        # 按钮区域
        button_frame = tk.Frame(output_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        self.music_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始爬取',
            command=self.start_music_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.music_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.music_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止爬取',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.music_stop_btn.pack(side=tk.LEFT)
        
        # 进度条
        progress_frame = tk.Frame(self.music_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 系统状态:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.music_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.music_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.music_progress_bar['value'] = 0
        
        # 数据面板
        paned_window = tk.PanedWindow(self.music_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 日志信息',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.music_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.music_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.music_log_text.insert(tk.END, '[SYSTEM] 音乐爬虫模块已就绪\n')
        self.music_log_text.config(state=tk.DISABLED)
        
        # 数据预览区域
        data_frame = tk.LabelFrame(
            paned_window, 
            text='[🎶] 歌曲列表',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        data_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(data_frame, minsize=300)
        
        self.music_data_tree = ttk.Treeview(data_frame, show='headings')
        self.music_data_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 快捷链接区域
        quick_links_frame = tk.LabelFrame(
            self.music_frame, 
            text='[🎧] 常用音乐网站',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        quick_links_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        quick_links_frame.pack(fill=tk.X, padx=15, pady=(10, 15))
        
        quick_links = [
            ('酷我音乐', 'https://www.kuwo.cn/'),
            ('酷狗音乐', 'https://www.kugou.com/'),
            ('虾米音乐', 'https://www.xiami.com/')
        ]
        
        link_frame = tk.Frame(quick_links_frame, bg=self.colors['bg_card'])
        link_frame.pack(fill=tk.X, padx=15, pady=10)
        
        for name, url in quick_links:
            btn = tk.Button(
                link_frame, 
                text=f'[🎵] {name}',
                command=lambda u=url: self.set_music_url(u),
                font=('Microsoft YaHei UI', 10),
                bg=self.colors['bg_tertiary'],
                fg=self.colors['primary'],
                relief='flat',
                padx=18,
                pady=8,
                cursor='hand2',
                activebackground=self.colors['primary'],
                activeforeground=self.colors['bg_primary'],
                bd=1,
                highlightbackground=self.colors['primary'],
                highlightcolor=self.colors['primary'],
                highlightthickness=0
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def create_movie_tab(self):
        # URL输入区域
        url_frame = tk.LabelFrame(
            self.movie_frame, 
            text='[🎬] 电影网站地址',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        url_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        url_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        url_container = tk.Frame(url_frame, bg=self.colors['bg_card'])
        url_container.pack(fill=tk.X, padx=15, pady=15)
        
        self.movie_url_entry = ttk.Entry(url_container, width=90)
        self.movie_url_entry.insert(0, 'https://movie.douban.com/chart')
        self.movie_url_entry.pack(fill=tk.X, ipady=6)
        
        # 输出设置区域
        output_frame = tk.LabelFrame(
            self.movie_frame, 
            text='[💾] 输出设置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        output_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        output_frame.pack(fill=tk.X, padx=15, pady=10)
        
        output_grid = tk.Frame(output_frame, bg=self.colors['bg_card'])
        output_grid.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            output_grid, 
            text='> 输出格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.movie_format_var = tk.StringVar()
        self.movie_format_combo = ttk.Combobox(
            output_grid, 
            textvariable=self.movie_format_var, 
            state='readonly', 
            width=25
        )
        # 电影数据支持的格式（全部8种）
        self.movie_format_combo['values'] = ('csv', 'json', 'xlsx', 'md', 'txt', 'xml', 'jsonl', 'html')
        self.movie_format_combo.current(0)
        self.movie_format_combo.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        tk.Label(
            output_grid, 
            text='> 输出文件名:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=2, sticky=tk.W, padx=(30, 15), pady=8)
        
        self.movie_filename_entry = ttk.Entry(output_grid, width=28)
        self.movie_filename_entry.insert(0, 'movie_output')
        self.movie_filename_entry.grid(row=0, column=3, sticky=tk.W, pady=8)
        
        # 批量模式切换
        self.movie_batch_var = tk.BooleanVar(value=False)
        self.movie_batch_check = tk.Checkbutton(
            output_grid,
            text='> 批量模式',
            variable=self.movie_batch_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['accent'],
            command=self.toggle_movie_batch_mode
        )
        self.movie_batch_check.grid(row=0, column=4, sticky=tk.W, padx=(30, 0), pady=8)
        
        # 下载文件选项
        self.movie_download_var = tk.BooleanVar(value=False)
        self.movie_download_check = tk.Checkbutton(
            output_grid,
            text='> 下载文件',
            variable=self.movie_download_var,
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['success'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            activeforeground=self.colors['success']
        )
        self.movie_download_check.grid(row=0, column=5, sticky=tk.W, padx=(20, 0), pady=8)
        
        # 批量URL输入区域（默认隐藏）
        self.movie_batch_frame = tk.Frame(self.movie_frame, bg=self.colors['bg_card'])
        
        batch_label = tk.Label(
            self.movie_batch_frame,
            text='[📋] 批量URL列表（每行一个URL）:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card']
        )
        batch_label.pack(anchor=tk.W, pady=(10, 5))
        
        self.movie_batch_text = tk.Text(self.movie_batch_frame, height=6, width=80,
                                       bg=self.colors['bg_primary'], fg=self.colors['text_primary'],
                                       insertbackground=self.colors['primary'])
        self.movie_batch_text.pack(fill=tk.X, padx=5)
        self.movie_batch_text.insert(tk.END, '# 在此输入多个URL，每行一个\n# 示例:\n# https://movie.example.com/page1\n# https://movie.example.com/page2')
        
        # 按钮区域
        button_frame = tk.Frame(output_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        self.movie_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始爬取',
            command=self.start_movie_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.movie_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.movie_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止爬取',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.movie_stop_btn.pack(side=tk.LEFT)
        
        # 进度条
        progress_frame = tk.Frame(self.movie_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 系统状态:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.movie_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.movie_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.movie_progress_bar['value'] = 0
        
        # 数据面板
        paned_window = tk.PanedWindow(self.movie_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 日志信息',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.movie_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.movie_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.movie_log_text.insert(tk.END, '[SYSTEM] 电影爬虫模块已就绪\n')
        self.movie_log_text.config(state=tk.DISABLED)
        
        # 数据预览区域
        data_frame = tk.LabelFrame(
            paned_window, 
            text='[🎬] 电影列表',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        data_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(data_frame, minsize=300)
        
        self.movie_data_tree = ttk.Treeview(data_frame, show='headings')
        self.movie_data_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 快捷链接区域
        quick_links_frame = tk.LabelFrame(
            self.movie_frame, 
            text='[🎬] 常用电影网站',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        quick_links_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        quick_links_frame.pack(fill=tk.X, padx=15, pady=(10, 15))
        
        quick_links = [
            ('豆瓣电影', 'https://movie.douban.com/chart'),
            ('猫眼电影', 'https://maoyan.com/'),
            ('时光网', 'https://www.mtime.com/')
        ]
        
        link_frame = tk.Frame(quick_links_frame, bg=self.colors['bg_card'])
        link_frame.pack(fill=tk.X, padx=15, pady=10)
        
        for name, url in quick_links:
            btn = tk.Button(
                link_frame, 
                text=f'[🎬] {name}',
                command=lambda u=url: self.set_movie_url(u),
                font=('Microsoft YaHei UI', 10),
                bg=self.colors['bg_tertiary'],
                fg=self.colors['primary'],
                relief='flat',
                padx=18,
                pady=8,
                cursor='hand2',
                activebackground=self.colors['primary'],
                activeforeground=self.colors['bg_primary'],
                bd=1,
                highlightbackground=self.colors['primary'],
                highlightcolor=self.colors['primary'],
                highlightthickness=0
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def create_novel_tab(self):
        # URL输入区域
        url_frame = tk.LabelFrame(
            self.novel_frame, 
            text='[📚] 小说网站地址',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        url_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        url_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        url_container = tk.Frame(url_frame, bg=self.colors['bg_card'])
        url_container.pack(fill=tk.X, padx=15, pady=15)
        
        self.novel_url_entry = ttk.Entry(url_container, width=90)
        self.novel_url_entry.insert(0, 'https://www.qidian.com/')
        self.novel_url_entry.pack(fill=tk.X, ipady=6)
        
        # 输出设置区域
        output_frame = tk.LabelFrame(
            self.novel_frame, 
            text='[💾] 输出设置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        output_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        output_frame.pack(fill=tk.X, padx=15, pady=10)
        
        output_grid = tk.Frame(output_frame, bg=self.colors['bg_card'])
        output_grid.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            output_grid, 
            text='> 输出格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.novel_format_var = tk.StringVar()
        self.novel_format_combo = ttk.Combobox(
            output_grid, 
            textvariable=self.novel_format_var, 
            state='readonly', 
            width=25
        )
        # 小说数据推荐格式：txt, md, json, html
        self.novel_format_combo['values'] = ('txt', 'md', 'json', 'html', 'csv', 'xml')
        self.novel_format_combo.current(0)
        self.novel_format_combo.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        tk.Label(
            output_grid, 
            text='> 输出文件名:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=2, sticky=tk.W, padx=(30, 15), pady=8)
        
        self.novel_filename_entry = ttk.Entry(output_grid, width=28)
        self.novel_filename_entry.insert(0, 'novel_output')
        self.novel_filename_entry.grid(row=0, column=3, sticky=tk.W, pady=8)
        
        # 按钮区域
        button_frame = tk.Frame(output_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        self.novel_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始爬取',
            command=self.start_novel_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.novel_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.novel_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止爬取',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.novel_stop_btn.pack(side=tk.LEFT)
        
        # 进度条
        progress_frame = tk.Frame(self.novel_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 系统状态:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.novel_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.novel_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.novel_progress_bar['value'] = 0
        
        # 数据面板
        paned_window = tk.PanedWindow(self.novel_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 日志信息',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.novel_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.novel_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.novel_log_text.insert(tk.END, '[SYSTEM] 小说爬虫模块已就绪\n')
        self.novel_log_text.config(state=tk.DISABLED)
        
        # 数据预览区域
        data_frame = tk.LabelFrame(
            paned_window, 
            text='[📚] 小说列表',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        data_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(data_frame, minsize=300)
        
        self.novel_data_tree = ttk.Treeview(data_frame, show='headings')
        self.novel_data_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 快捷链接区域
        quick_links_frame = tk.LabelFrame(
            self.novel_frame, 
            text='[📕] 常用小说网站',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        quick_links_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        quick_links_frame.pack(fill=tk.X, padx=15, pady=(10, 15))
        
        quick_links = [
            ('起点中文网', 'https://www.qidian.com/'),
            ('纵横中文网', 'https://www.zongheng.com/'),
            ('17K小说网', 'https://www.17k.com/')
        ]
        
        link_frame = tk.Frame(quick_links_frame, bg=self.colors['bg_card'])
        link_frame.pack(fill=tk.X, padx=15, pady=10)
        
        for name, url in quick_links:
            btn = tk.Button(
                link_frame, 
                text=f'[📚] {name}',
                command=lambda u=url: self.set_novel_url(u),
                font=('Microsoft YaHei UI', 10),
                bg=self.colors['bg_tertiary'],
                fg=self.colors['primary'],
                relief='flat',
                padx=18,
                pady=8,
                cursor='hand2',
                activebackground=self.colors['primary'],
                activeforeground=self.colors['bg_primary'],
                bd=1,
                highlightbackground=self.colors['primary'],
                highlightcolor=self.colors['primary'],
                highlightthickness=0
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def update_status(self, status, status_type='info'):
        """更新状态栏显示（worker 线程调用时转发到主线程）"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.update_status(status, status_type))
            return
        self.status_text.config(text=f'> {status}')
        
        # 根据状态类型改变指示灯颜色
        if status_type == 'success':
            self.status_indicator.config(fg=self.colors['success'])
        elif status_type == 'warning':
            self.status_indicator.config(fg=self.colors['warning'])
        elif status_type == 'error':
            self.status_indicator.config(fg=self.colors['danger'])
        elif status_type == 'running':
            self.status_indicator.config(fg=self.colors['primary'])
        else:
            self.status_indicator.config(fg=self.colors['success'])
    
    def add_log_message(self, log_text, message, message_type='info'):
        """添加日志消息（worker 线程调用时转发到主线程）"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.add_log_message(log_text, message, message_type))
            return
        log_text.config(state=tk.NORMAL)
        
        # 根据消息类型设置颜色
        if message_type == 'info':
            color = self.colors['primary']
        elif message_type == 'success':
            color = self.colors['success']
        elif message_type == 'warning':
            color = self.colors['warning']
        elif message_type == 'error':
            color = self.colors['danger']
        else:
            color = self.colors['success']
        
        log_text.insert(tk.END, f'[{message_type.upper()}] {message}\n')
        log_text.see(tk.END)
        log_text.config(state=tk.DISABLED)
    
    def create_image_tab(self):
        """
        创建图片爬取选项卡
        
        功能：
        - 支持从指定URL下载图片
        - URL输入框和批量下载支持
        - 进度指示器和下载状态显示
        - 图片预览区域
        - 错误处理机制
        """
        # URL输入区域
        url_frame = tk.LabelFrame(
            self.image_frame, 
            text='[🖼️] 图片来源地址',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        url_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        url_frame.pack(fill=tk.X, padx=15, pady=(15, 10))
        
        url_container = tk.Frame(url_frame, bg=self.colors['bg_card'])
        url_container.pack(fill=tk.X, padx=15, pady=15)
        
        tk.Label(
            url_container,
            text='> 目标URL:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W, pady=(0, 5))
        
        self.image_url_entry = ttk.Entry(url_container)
        self.image_url_entry.insert(0, 'https://')
        self.image_url_entry.pack(fill=tk.X, ipady=6)
        
        # 批量下载选项
        self.image_batch_var = tk.BooleanVar(value=False)
        self.image_batch_check = tk.Checkbutton(
            url_container,
            text='批量模式（每行一个URL）',
            variable=self.image_batch_var,
            command=self.toggle_image_batch_mode,
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card'],
            activebackground=self.colors['bg_card'],
            selectcolor=self.colors['bg_primary'],
            cursor='hand2'
        )
        self.image_batch_check.pack(anchor=tk.W, pady=(10, 5))
        
        # 批量URL文本框
        self.image_batch_text = scrolledtext.ScrolledText(
            url_container,
            height=4,
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['text_primary'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.image_batch_text.pack(fill=tk.X, pady=(5, 0))
        self.image_batch_text.insert(tk.END, 'https://example.com/image1.jpg\nhttps://example.com/image2.jpg')
        self.image_batch_text.pack_forget()  # 默认隐藏
        
        # 下载设置区域
        settings_frame = tk.LabelFrame(
            self.image_frame, 
            text='[⚙️] 下载设置',
            font=('Microsoft YaHei UI', 12, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        settings_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        settings_frame.pack(fill=tk.X, padx=15, pady=10)
        
        settings_grid = tk.Frame(settings_frame, bg=self.colors['bg_card'])
        settings_grid.pack(fill=tk.X, padx=15, pady=15)
        
        # 保存目录
        tk.Label(
            settings_grid, 
            text='> 保存目录:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=0, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.image_save_dir = ttk.Entry(settings_grid, width=40)
        self.image_save_dir.insert(0, './downloaded_images')
        self.image_save_dir.grid(row=0, column=1, sticky=tk.W, pady=8)
        
        browse_btn = tk.Button(
            settings_grid,
            text='[📁] 浏览',
            command=self.browse_image_save_dir,
            font=('Microsoft YaHei UI', 9),
            bg=self.colors['secondary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=15,
            pady=5,
            cursor='hand2',
            bd=1,
            highlightbackground=self.colors['secondary'],
            highlightcolor=self.colors['secondary'],
            highlightthickness=1
        )
        browse_btn.grid(row=0, column=2, sticky=tk.W, padx=(10, 0), pady=8)
        
        # 图片尺寸限制
        tk.Label(
            settings_grid, 
            text='> 最小尺寸:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=1, column=0, sticky=tk.W, padx=(0, 15), pady=8)
        
        self.image_min_width = ttk.Entry(settings_grid, width=10)
        self.image_min_width.insert(0, '0')
        self.image_min_width.grid(row=1, column=1, sticky=tk.W, pady=8)
        
        tk.Label(
            settings_grid, 
            text='x',
            font=('Microsoft YaHei UI', 10),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=1, column=1, sticky=tk.W, padx=(110, 5), pady=8)
        
        self.image_min_height = ttk.Entry(settings_grid, width=10)
        self.image_min_height.insert(0, '0')
        self.image_min_height.grid(row=1, column=1, sticky=tk.W, padx=(125, 0), pady=8)
        
        # 文件格式过滤
        tk.Label(
            settings_grid, 
            text='> 文件格式:',
            font=('Microsoft YaHei UI', 10, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        ).grid(row=1, column=2, sticky=tk.W, padx=(30, 15), pady=8)
        
        self.image_format_var = tk.StringVar()
        self.image_format_combo = ttk.Combobox(
            settings_grid, 
            textvariable=self.image_format_var, 
            state='readonly', 
            width=15
        )
        self.image_format_combo['values'] = ('全部', 'jpg', 'png', 'gif', 'webp', 'bmp')
        self.image_format_combo.current(0)
        self.image_format_combo.grid(row=1, column=3, sticky=tk.W, pady=8)
        
        # 按钮区域
        button_frame = tk.Frame(settings_frame, bg=self.colors['bg_card'])
        button_frame.pack(pady=(10, 15), padx=15)
        
        self.image_start_btn = tk.Button(
            button_frame, 
            text='[⚡] 开始下载',
            command=self.start_image_spider,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['primary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['primary_light'],
            activeforeground=self.colors['bg_primary'],
            bd=2,
            highlightbackground=self.colors['primary'],
            highlightcolor=self.colors['primary'],
            highlightthickness=1
        )
        self.image_start_btn.pack(side=tk.LEFT, padx=(0, 15))
        
        self.image_stop_btn = tk.Button(
            button_frame, 
            text='[⛔] 停止下载',
            command=self.stop_spider,
            state=tk.DISABLED,
            font=('Microsoft YaHei UI', 11, 'bold'),
            bg=self.colors['danger'],
            fg='white',
            relief='flat',
            padx=25,
            pady=10,
            cursor='hand2',
            activebackground=self.colors['danger_light'],
            activeforeground='white',
            bd=2,
            highlightbackground=self.colors['danger'],
            highlightcolor=self.colors['danger'],
            highlightthickness=1
        )
        self.image_stop_btn.pack(side=tk.LEFT)
        
        # 进度条
        progress_frame = tk.Frame(self.image_frame, bg=self.colors['bg_card'])
        progress_frame.pack(fill=tk.X, padx=15, pady=10)
        
        tk.Label(
            progress_frame,
            text='> 下载进度:',
            font=('Microsoft YaHei UI', 9),
            fg=self.colors['accent'],
            bg=self.colors['bg_card']
        ).pack(anchor=tk.W)
        
        self.image_progress_bar = ttk.Progressbar(
            progress_frame, 
            orient=tk.HORIZONTAL, 
            length=100, 
            mode='determinate'
        )
        self.image_progress_bar.pack(fill=tk.X, pady=(5, 0))
        self.image_progress_bar['value'] = 0
        
        # 数据面板
        paned_window = tk.PanedWindow(self.image_frame, orient=tk.HORIZONTAL, bg=self.colors['bg_card'], sashwidth=4)
        paned_window.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        # 日志区域
        log_frame = tk.LabelFrame(
            paned_window, 
            text='[📝] 下载日志',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['primary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        log_frame.config(borderwidth=1, highlightbackground=self.colors['primary'], highlightcolor=self.colors['primary'], highlightthickness=1)
        paned_window.add(log_frame, minsize=300)
        
        self.image_log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=('Consolas', 9),
            bg=self.colors['bg_primary'],
            fg=self.colors['success'],
            insertbackground=self.colors['primary'],
            relief='flat',
            bd=0
        )
        self.image_log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.image_log_text.insert(tk.END, '[SYSTEM] 图片下载模块已就绪\n')
        self.image_log_text.config(state=tk.DISABLED)
        
        # 图片预览区域
        preview_frame = tk.LabelFrame(
            paned_window, 
            text='[🖼️] 图片预览',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['accent'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        preview_frame.config(borderwidth=1, highlightbackground=self.colors['accent'], highlightcolor=self.colors['accent'], highlightthickness=1)
        paned_window.add(preview_frame, minsize=300)
        
        # 预览控制按钮
        preview_controls = tk.Frame(preview_frame, bg=self.colors['bg_card'])
        preview_controls.pack(fill=tk.X, padx=10, pady=(10, 5))
        
        tk.Button(
            preview_controls,
            text='[◀] 上一张',
            command=lambda: self.show_prev_image(),
            font=('Microsoft YaHei UI', 9),
            bg=self.colors['secondary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=15,
            pady=5,
            cursor='hand2',
            bd=1,
            highlightbackground=self.colors['secondary'],
            highlightcolor=self.colors['secondary'],
            highlightthickness=1
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        self.image_preview_label = tk.Label(
            preview_controls,
            text='0 / 0',
            font=('Microsoft YaHei UI', 9, 'bold'),
            fg=self.colors['text_primary'],
            bg=self.colors['bg_card']
        )
        self.image_preview_label.pack(side=tk.LEFT, padx=10)
        
        tk.Button(
            preview_controls,
            text='[▶] 下一张',
            command=lambda: self.show_next_image(),
            font=('Microsoft YaHei UI', 9),
            bg=self.colors['secondary'],
            fg=self.colors['bg_primary'],
            relief='flat',
            padx=15,
            pady=5,
            cursor='hand2',
            bd=1,
            highlightbackground=self.colors['secondary'],
            highlightcolor=self.colors['secondary'],
            highlightthickness=1
        ).pack(side=tk.LEFT, padx=(5, 0))
        
        # 图片显示画布
        self.image_preview_canvas = tk.Canvas(
            preview_frame,
            bg=self.colors['bg_primary'],
            highlightthickness=0
        )
        self.image_preview_canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))
        
        # 初始化图片列表
        self.downloaded_images = []
        self.current_image_index = 0
        
        # 快捷链接区域
        quick_links_frame = tk.LabelFrame(
            self.image_frame, 
            text='[🔗] 常用图片网站',
            font=('Microsoft YaHei UI', 11, 'bold'),
            fg=self.colors['secondary'],
            bg=self.colors['bg_card'],
            bd=2,
            relief='solid'
        )
        quick_links_frame.config(borderwidth=1, highlightbackground=self.colors['secondary'], highlightcolor=self.colors['secondary'], highlightthickness=1)
        quick_links_frame.pack(fill=tk.X, padx=15, pady=(10, 15))
        
        links_container = tk.Frame(quick_links_frame, bg=self.colors['bg_card'])
        links_container.pack(fill=tk.X, padx=15, pady=10)
        
        quick_links = [
            ('Unsplash', 'https://unsplash.com'),
            ('Pexels', 'https://pexels.com'),
            ('Pixabay', 'https://pixabay.com'),
            ('Flickr', 'https://flickr.com')
        ]
        
        for name, url in quick_links:
            btn = tk.Button(
                links_container,
                text=f'[{name}]',
                command=lambda u=url: self.set_image_url(u),
                font=('Microsoft YaHei UI', 9),
                bg=self.colors['bg_primary'],
                fg=self.colors['primary'],
                relief='flat',
                padx=15,
                pady=6,
                cursor='hand2',
                bd=1,
                highlightbackground=self.colors['primary'],
                highlightcolor=self.colors['primary'],
                highlightthickness=0
            )
            btn.pack(side=tk.LEFT, padx=(0, 10))
    
    def set_url(self, url):
        """设置自定义爬虫的URL（带安全验证）"""
        from utils import validate_url
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            messagebox.showerror('URL验证失败', error_msg)
            return
        self.custom_url_entry.delete(0, tk.END)
        self.custom_url_entry.insert(0, url)
        self.update_status(f'已设置目标网址', 'info')
    
    def set_music_url(self, url):
        """设置音乐爬虫的URL（带安全验证）"""
        from utils import validate_url
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            messagebox.showerror('URL验证失败', error_msg)
            return
        self.music_url_entry.delete(0, tk.END)
        self.music_url_entry.insert(0, url)
        self.update_status(f'已设置音乐网站', 'info')
    
    def set_movie_url(self, url):
        """设置电影爬虫的URL（带安全验证）"""
        from utils import validate_url
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            messagebox.showerror('URL验证失败', error_msg)
            return
        self.movie_url_entry.delete(0, tk.END)
        self.movie_url_entry.insert(0, url)
        self.update_status(f'已设置电影网站', 'info')
    
    def set_novel_url(self, url):
        """设置小说爬虫的URL（带安全验证）"""
        from utils import validate_url
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            messagebox.showerror('URL验证失败', error_msg)
            return
        self.novel_url_entry.delete(0, tk.END)
        self.novel_url_entry.insert(0, url)
        self.update_status(f'已设置小说网站', 'info')
    
    def set_image_url(self, url):
        """设置图片爬取的URL（带安全验证）"""
        from utils import validate_url
        is_valid, error_msg = validate_url(url)
        if not is_valid:
            messagebox.showerror('URL验证失败', error_msg)
            return
        self.image_url_entry.delete(0, tk.END)
        self.image_url_entry.insert(0, url)
        self.update_status(f'已设置图片来源地址', 'info')
    
    def toggle_image_batch_mode(self):
        """切换图片批量下载模式"""
        if self.image_batch_var.get():
            self.image_batch_text.pack(fill=tk.X, pady=(5, 0))
            self.image_url_entry.config(state=tk.DISABLED)
        else:
            self.image_batch_text.pack_forget()
            self.image_url_entry.config(state=tk.NORMAL)
    
    def browse_image_save_dir(self):
        """浏览并选择图片保存目录"""
        from tkinter import filedialog
        directory = filedialog.askdirectory(title='选择图片保存目录')
        if directory:
            self.image_save_dir.delete(0, tk.END)
            self.image_save_dir.insert(0, directory)
            self.update_status(f'已选择保存目录: {directory}', 'info')
    
    def show_prev_image(self):
        """显示上一张图片"""
        if not self.downloaded_images:
            return
        
        self.current_image_index = (self.current_image_index - 1) % len(self.downloaded_images)
        self.display_image(self.current_image_index)
    
    def show_next_image(self):
        """显示下一张图片"""
        if not self.downloaded_images:
            return
        
        self.current_image_index = (self.current_image_index + 1) % len(self.downloaded_images)
        self.display_image(self.current_image_index)
    
    def display_image(self, index):
        """在预览画布上显示指定索引的图片"""
        if not self.downloaded_images or index < 0 or index >= len(self.downloaded_images):
            return
        
        image_path = self.downloaded_images[index]
        
        try:
            from PIL import Image, ImageTk
            
            # 清除画布
            self.image_preview_canvas.delete('all')
            
            # 加载图片
            image = Image.open(image_path)
            
            # 获取画布尺寸
            canvas_width = self.image_preview_canvas.winfo_width()
            canvas_height = self.image_preview_canvas.winfo_height()
            
            # 处理画布尺寸为0的情况（初始化时可能发生）
            if canvas_width <= 0 or canvas_height <= 0:
                image.close()
                return
            
            # 缩放图片以适应画布
            img_width, img_height = image.size
            scale = min(canvas_width / img_width, canvas_height / img_height, 1)
            
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            
            # 处理缩放后尺寸为0的情况
            if new_width <= 0 or new_height <= 0:
                image.close()
                return
            
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(image)
            
            # 居中显示图片
            x = (canvas_width - new_width) // 2
            y = (canvas_height - new_height) // 2
            
            self.image_preview_canvas.create_image(x, y, anchor=tk.NW, image=photo)
            self.image_preview_canvas.image = photo  # 保持引用
            
            # 更新预览标签
            self.image_preview_label.config(text=f'{index + 1} / {len(self.downloaded_images)}')
            
            image.close()  # 关闭原始图片对象
            
        except Exception as e:
            self.add_log_message(self.image_log_text, f'预览图片失败: {str(e)}', 'error')
    
    def start_image_spider(self):
        """启动图片下载任务"""
        import os
        import threading
        from functools import partial
        
        # 获取设置
        save_dir = self.image_save_dir.get().strip()
        min_width = self.image_min_width.get().strip()
        min_height = self.image_min_height.get().strip()
        format_filter = self.image_format_var.get()
        
        # 验证设置
        if not save_dir:
            messagebox.showerror('错误', '请输入保存目录')
            return
        
        try:
            min_width = int(min_width) if min_width else 0
            min_height = int(min_height) if min_height else 0
        except ValueError:
            messagebox.showerror('错误', '最小尺寸必须是数字')
            return
        
        # 获取URL列表
        urls = []
        if self.image_batch_var.get():
            urls = self.parse_batch_urls(self.image_batch_text)
            if not urls:
                messagebox.showerror('错误', '批量模式下请输入至少一个URL')
                return
        else:
            url = self.image_url_entry.get().strip()
            if not url:
                messagebox.showerror('错误', '请输入目标URL')
                return
            urls = [url]
        
        # 更新UI状态
        self.image_start_btn.config(state=tk.DISABLED)
        self.image_stop_btn.config(state=tk.NORMAL)
        self.image_progress_bar['value'] = 0
        self.downloaded_images = []
        self.current_image_index = 0
        self.image_preview_label.config(text='0 / 0')
        self.image_preview_canvas.delete('all')
        
        # 清空日志
        self.image_log_text.config(state=tk.NORMAL)
        self.image_log_text.delete(1.0, tk.END)
        self.image_log_text.insert(tk.END, '[SYSTEM] 开始图片下载任务\n')
        self.image_log_text.config(state=tk.DISABLED)
        
        # 定义下载函数
        def download_images():
            try:
                # 导入图片下载器
                from image_downloader import ImageDownloader
                
                # 创建下载器实例
                downloader = ImageDownloader(
                    save_dir=save_dir,
                    timeout=30,
                    max_retries=3,
                    delay_range=(0.5, 2.0)
                )
                
                # 进度回调
                def progress_callback(progress, current, total):
                    if self.is_spider_running:
                        update_progress = partial(self.image_progress_bar.configure, value=progress)
                        self.root.after(0, update_progress)
                        self.add_log_message(self.image_log_text, f'进度: {current}/{total} ({int(progress)}%)', 'info')
                
                # 执行下载
                results = downloader.download_images(
                    urls=urls,
                    save_dir=save_dir,
                    min_width=min_width,
                    min_height=min_height,
                    format_filter=format_filter,
                    progress_callback=progress_callback
                )
                
                # 更新下载列表
                self.downloaded_images = results.get('downloaded', [])
                
                # 记录结果
                self.add_log_message(self.image_log_text, 
                                f'下载完成！成功: {results["success"]}, 失败: {results["failed"]}, 跳过: {results["skipped"]}', 
                                'success')
                
                # 显示错误详情
                if results['errors']:
                    self.add_log_message(self.image_log_text, '=== 错误详情 ===', 'warning')
                    for error in results['errors'][:5]:  # 只显示前5个错误
                        self.add_log_message(self.image_log_text, f"  {error['url']}: {error['error']}", 'error')
                
                # 更新预览
                if self.downloaded_images:
                    self.root.after(0, lambda: self.display_image(0))
                    self.root.after(0, lambda: self.image_preview_label.config(text=f'1 / {len(self.downloaded_images)}'))
                
                # 关闭下载器
                downloader.close()
                
            except ImportError as e:
                self.add_log_message(self.image_log_text, f'无法导入图片下载器: {str(e)}', 'error')
                messagebox_msg = '图片下载器模块未找到'
                self.root.after(0, lambda: messagebox.showerror('错误', messagebox_msg))
            except Exception as e:
                self.add_log_message(self.image_log_text, f'下载任务出错: {str(e)}', 'error')
                import traceback
                self.add_log_message(self.image_log_text, f'堆栈信息: {traceback.format_exc()}', 'error')
            finally:
                # 恢复UI状态
                self.root.after(0, lambda: self.image_progress_bar.configure(value=100))
                self.root.after(0, lambda: self.image_start_btn.config(state=tk.NORMAL))
                self.root.after(0, lambda: self.image_stop_btn.config(state=tk.DISABLED))
                self.is_spider_running = False
        
        # 在新线程中执行下载
        self.is_spider_running = True
        download_thread = threading.Thread(target=download_images, daemon=True)
        download_thread.start()
        
        self.update_status('图片下载任务已启动', 'info')
    
    def toggle_depth_options(self):
        """切换深度爬取选项的启用状态"""
        if self.custom_depth_var.get():
            self.custom_max_depth_spin.config(state=tk.NORMAL)
            self.custom_max_pages_spin.config(state=tk.NORMAL)
        else:
            self.custom_max_depth_spin.config(state=tk.DISABLED)
            self.custom_max_pages_spin.config(state=tk.DISABLED)
    
    def add_log(self, log_text_widget, text):
        """追加日志。worker 线程调用时转发到主线程，避免跨线程操作 tkinter 控件"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.add_log(log_text_widget, text))
            return
        log_text_widget.config(state=tk.NORMAL)
        log_text_widget.insert(tk.END, text + '\n')
        log_text_widget.see(tk.END)
        log_text_widget.config(state=tk.DISABLED)
    
    def update_progress(self, progress_bar, value):
        """更新进度条。worker 线程调用时转发到主线程，禁止在子线程调用 update_idletasks"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.update_progress(progress_bar, value))
            return
        progress_bar['value'] = value
        self.root.update_idletasks()
    
    def set_status_text(self, text):
        """更新状态栏文本。worker 线程调用时转发到主线程"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.set_status_text(text))
            return
        try:
            self.status_bar.config(text=text)
        except tk.TclError:
            # 窗口已销毁，忽略迟到的状态更新
            pass
    
    def start_builtin_spider(self):
        spider_name = self.builtin_spider_var.get()
        output_format = self.builtin_format_var.get()
        filename = self.builtin_filename_entry.get().strip()
        
        if not filename:
            messagebox.showerror('错误', '请输入输出文件名')
            return
        
        self.builtin_start_btn.config(state=tk.DISABLED)
        self.builtin_stop_btn.config(state=tk.NORMAL)
        self.is_running = True
        self.update_progress(self.builtin_progress_bar, 0)
        self.set_status_text('🔄 爬取中...')
        
        self.spider_thread = threading.Thread(
            target=self.run_builtin_spider,
            args=(spider_name, output_format, filename)
        )
        self.spider_thread.daemon = True
        self.spider_thread.start()
    
    def run_builtin_spider(self, spider_name, output_format, filename):
        log_widget = self.builtin_log_text
        progress_bar = self.builtin_progress_bar
        data_tree = self.builtin_data_tree
        task_status = 'success'
        task_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 正在启动 {spider_name} 爬虫...')
            
            if spider_name == 'example':
                # 使用 GenericSpider 作为示例爬虫
                with GenericSpider('https://example.com') as spider:
                    data = spider.run()
                    
                    if data:
                        # 使用统一保存方法，支持多种格式
                        filepath = DataStorage.save(data, filename, output_format)
                        self.add_log(log_widget, f'[SUCCESS] 数据已保存到: {filepath}')
                        self.display_data(data_tree, data)
                        task_count = len(data)
                    else:
                        self.add_log(log_widget, '[WARNING] 未抓取到数据')
            
            self.update_progress(progress_bar, 100)
            self.set_status_text('✓ 完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] {str(e)}')
            self.set_status_text('❌ 出错')
            task_status = 'failed'
        
        finally:
            self.builtin_start_btn.config(state=tk.NORMAL)
            self.builtin_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
            # 记录任务历史
            self.log_task('builtin', spider_name, task_status, task_count)
    
    def start_custom_spider(self):
        url = self.custom_url_entry.get().strip()
        output_format = self.custom_format_var.get()
        filename = self.custom_filename_entry.get().strip()
        
        if not url:
            messagebox.showerror('错误', '请输入目标网址')
            return
        
        if not url.startswith('http://') and not url.startswith('https://'):
            messagebox.showerror('错误', '请输入有效的网址（以 http:// 或 https:// 开头）')
            return
        
        if not filename:
            messagebox.showerror('错误', '请输入输出文件名')
            return
        
        selected_options = [key for key, var in self.parse_options.items() if var.get()]
        
        if not selected_options:
            messagebox.showerror('错误', '请至少选择一个解析选项')
            return
        
        self.custom_start_btn.config(state=tk.DISABLED)
        self.custom_stop_btn.config(state=tk.NORMAL)
        self.is_running = True
        self.update_progress(self.custom_progress_bar, 0)
        self.set_status_text('🔄 爬取中...')
        
        self.spider_thread = threading.Thread(
            target=self.run_custom_spider,
            args=(url, selected_options, output_format, filename)
        )
        self.spider_thread.daemon = True
        self.spider_thread.start()
    
    def run_custom_spider(self, url, parse_options, output_format, filename):
        """运行自定义爬虫（增强版）"""
        log_widget = self.custom_log_text
        progress_bar = self.custom_progress_bar
        data_tree = self.custom_data_tree
        task_status = 'success'
        task_count = 0
        
        try:
            # 导入与参数读取放进 try，确保任何异常都能走到 finally 复位按钮状态
            from spiders.enhanced_generic_spider import EnhancedGenericSpider
            
            # 获取高级选项
            use_depth = self.custom_depth_var.get()
            max_depth = self.custom_max_depth_var.get() if use_depth else 1
            max_pages = self.custom_max_pages_var.get() if use_depth else 1
            use_resume = self.custom_resume_var.get()
            
            self.add_log(log_widget, f'[INFO] 正在爬取: {url}')
            self.add_log(log_widget, f'[INFO] 解析选项: {", ".join(parse_options)}')
            
            if use_depth:
                self.add_log(log_widget, f'[INFO] 深度爬取模式 - 最大深度: {max_depth}, 最大页面数: {max_pages}')
            else:
                self.add_log(log_widget, f'[INFO] 单页面爬取模式')
            
            if use_resume:
                self.add_log(log_widget, f'[INFO] 断点续爬已启用')
            
            # 进度回调函数
            def progress_callback(crawled: int, total: int, message: str):
                """实时更新进度"""
                percentage = (crawled / max(1, total)) * 100
                self.update_progress(progress_bar, percentage)
                self.set_status_text(f'🔄 {crawled}/{total} ({percentage:.1f}%)')
                
                # 定期更新日志
                if crawled % 5 == 0 or message == "爬取完成":
                    self.add_log(log_widget, f'[PROGRESS] {message}')
            
            # 使用增强爬虫
            with EnhancedGenericSpider(
                url=url,
                parse_options=parse_options,
                max_depth=max_depth,
                max_pages=max_pages,
                follow_links=use_depth,
                resume=use_resume,
                progress_callback=progress_callback
            ) as spider:
                data = spider.run()
                
                if data:
                    # 使用统一保存方法，支持多种格式
                    filepath = DataStorage.save(data, filename, output_format)
                    self.add_log(log_widget, f'[SUCCESS] 数据已保存到: {filepath}')
                    self.display_data(data_tree, data)
                    task_count = len(data) if isinstance(data, list) else 1
                    self.add_log(log_widget, f'[INFO] 总共爬取 {task_count} 条数据')
                else:
                    self.add_log(log_widget, '[WARNING] 未抓取到数据')
            
            self.update_progress(progress_bar, 100)
            self.set_status_text('✓ 完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] {str(e)}')
            self.set_status_text('❌ 出错')
            task_status = 'failed'
        
        finally:
            self.custom_start_btn.config(state=tk.NORMAL)
            self.custom_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
            # 记录任务历史
            self.log_task('custom', url, task_status, task_count)
    
    def start_music_spider(self):
        output_format = self.music_format_var.get()
        filename = self.music_filename_entry.get().strip()
        
        if not filename:
            messagebox.showerror('错误', '请输入输出文件名')
            return
        
        if self.music_batch_var.get():
            # 批量模式
            urls = self.parse_batch_urls(self.music_batch_text)
            if not urls:
                messagebox.showerror('错误', '批量模式下请输入至少一个URL')
                return
            
            # 验证所有URL
            for url in urls:
                if not url.startswith('http://') and not url.startswith('https://'):
                    messagebox.showerror('错误', f'无效的网址: {url}')
                    return
            
            self.music_start_btn.config(state=tk.DISABLED)
            self.music_stop_btn.config(state=tk.NORMAL)
            self.is_running = True
            self.update_progress(self.music_progress_bar, 0)
            self.set_status_text('🔄 批量爬取中...')
            
            self.spider_thread = threading.Thread(
                target=self.run_music_batch_spider,
                args=(urls, output_format, filename)
            )
            self.spider_thread.daemon = True
            self.spider_thread.start()
        else:
            # 单URL模式
            url = self.music_url_entry.get().strip()
            if not url:
                messagebox.showerror('错误', '请输入音乐网站地址')
                return
            
            if not url.startswith('http://') and not url.startswith('https://'):
                messagebox.showerror('错误', '请输入有效的网址（以 http:// 或 https:// 开头）')
                return
            
            self.music_start_btn.config(state=tk.DISABLED)
            self.music_stop_btn.config(state=tk.NORMAL)
            self.is_running = True
            self.update_progress(self.music_progress_bar, 0)
            self.set_status_text('🔄 爬取中...')
            
            self.spider_thread = threading.Thread(
                target=self.run_music_spider,
                args=(url, output_format, filename)
            )
            self.spider_thread.daemon = True
            self.spider_thread.start()
    
    def run_music_spider(self, url, output_format, filename):
        log_widget = self.music_log_text
        progress_bar = self.music_progress_bar
        data_tree = self.music_data_tree
        task_status = 'success'
        task_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 正在爬取音乐: {url}')
            
            download_files = self.music_download_var.get()
            with MusicSpider(url) as spider:
                data = spider.run(download_files=download_files)
                
                if data:
                    # 使用统一保存方法，支持多种格式
                    filepath = DataStorage.save(data, filename, output_format)
                    self.add_log(log_widget, f'[SUCCESS] 成功抓取 {len(data)} 首歌曲，已保存到: {filepath}')
                    if download_files:
                        self.add_log(log_widget, '[INFO] 文件已下载到 downloads/music/ 目录')
                    self.display_data(data_tree, data)
                    task_count = len(data)
                else:
                    self.add_log(log_widget, '[WARNING] 未抓取到歌曲')
            
            self.update_progress(progress_bar, 100)
            self.set_status_text('✓ 完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] {str(e)}')
            self.set_status_text('❌ 出错')
            task_status = 'failed'
        
        finally:
            self.music_start_btn.config(state=tk.NORMAL)
            self.music_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
            # 记录任务历史
            self.log_task('music', url, task_status, task_count)
    
    def run_music_batch_spider(self, urls, output_format, base_filename):
        """批量运行音乐爬虫"""
        log_widget = self.music_log_text
        progress_bar = self.music_progress_bar
        total_urls = len(urls)
        total_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 开始批量爬取音乐，共 {total_urls} 个任务')
            
            for idx, url in enumerate(urls):
                if not self.is_running:
                    self.add_log(log_widget, '[WARNING] 批量爬取已停止')
                    break
                
                self.add_log(log_widget, f'[INFO] [{idx+1}/{total_urls}] 正在爬取: {url}')
                
                download_files = self.music_download_var.get()
                try:
                    with MusicSpider(url) as spider:
                        data = spider.run(download_files=download_files)
                        
                        if data:
                            # 为每个URL生成独立的文件名
                            file_idx = f'_{idx+1}' if total_urls > 1 else ''
                            filename = f'{base_filename}{file_idx}'
                            filepath = DataStorage.save(data, filename, output_format)
                            self.add_log(log_widget, f'[SUCCESS] 成功抓取 {len(data)} 首歌曲，已保存到: {filepath}')
                            if download_files:
                                self.add_log(log_widget, '[INFO] 文件已下载到 downloads/music/ 目录')
                            total_count += len(data)
                            self.log_task('music', url, 'success', len(data))
                        else:
                            self.add_log(log_widget, '[WARNING] 未抓取到歌曲')
                            self.log_task('music', url, 'failed', 0)
                
                except Exception as e:
                    self.add_log(log_widget, f'[ERROR] 爬取失败: {str(e)}')
                    self.log_task('music', url, 'failed', 0)
                
                # 更新进度
                progress = ((idx + 1) / total_urls) * 100
                self.update_progress(progress_bar, progress)
            
            self.add_log(log_widget, f'[INFO] 批量爬取完成，共抓取 {total_count} 首歌曲')
            self.set_status_text('✓ 批量完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] 批量爬取异常: {str(e)}')
            self.set_status_text('❌ 出错')
        
        finally:
            self.music_start_btn.config(state=tk.NORMAL)
            self.music_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
    
    def start_movie_spider(self):
        output_format = self.movie_format_var.get()
        filename = self.movie_filename_entry.get().strip()
        
        if not filename:
            messagebox.showerror('错误', '请输入输出文件名')
            return
        
        if self.movie_batch_var.get():
            # 批量模式
            urls = self.parse_batch_urls(self.movie_batch_text)
            if not urls:
                messagebox.showerror('错误', '批量模式下请输入至少一个URL')
                return
            
            # 验证所有URL
            for url in urls:
                if not url.startswith('http://') and not url.startswith('https://'):
                    messagebox.showerror('错误', f'无效的网址: {url}')
                    return
            
            self.movie_start_btn.config(state=tk.DISABLED)
            self.movie_stop_btn.config(state=tk.NORMAL)
            self.is_running = True
            self.update_progress(self.movie_progress_bar, 0)
            self.set_status_text('🔄 批量爬取中...')
            
            self.spider_thread = threading.Thread(
                target=self.run_movie_batch_spider,
                args=(urls, output_format, filename)
            )
            self.spider_thread.daemon = True
            self.spider_thread.start()
        else:
            # 单URL模式
            url = self.movie_url_entry.get().strip()
            if not url:
                messagebox.showerror('错误', '请输入电影网站地址')
                return
            
            if not url.startswith('http://') and not url.startswith('https://'):
                messagebox.showerror('错误', '请输入有效的网址（以 http:// 或 https:// 开头）')
                return
            
            self.movie_start_btn.config(state=tk.DISABLED)
            self.movie_stop_btn.config(state=tk.NORMAL)
            self.is_running = True
            self.update_progress(self.movie_progress_bar, 0)
            self.set_status_text('🔄 爬取中...')
            
            self.spider_thread = threading.Thread(
                target=self.run_movie_spider,
                args=(url, output_format, filename)
            )
            self.spider_thread.daemon = True
            self.spider_thread.start()
    
    def run_movie_spider(self, url, output_format, filename):
        log_widget = self.movie_log_text
        progress_bar = self.movie_progress_bar
        data_tree = self.movie_data_tree
        task_status = 'success'
        task_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 正在爬取电影: {url}')
            
            download_files = self.movie_download_var.get()
            with MovieSpider(url) as spider:
                data = spider.run(download_files=download_files)
                
                if data:
                    # 使用统一保存方法，支持多种格式
                    filepath = DataStorage.save(data, filename, output_format)
                    self.add_log(log_widget, f'[SUCCESS] 成功抓取 {len(data)} 部电影，已保存到: {filepath}')
                    if download_files:
                        self.add_log(log_widget, '[INFO] 文件已下载到 downloads/movies/ 目录')
                    self.display_data(data_tree, data)
                    task_count = len(data)
                else:
                    self.add_log(log_widget, '[WARNING] 未抓取到电影')
            
            self.update_progress(progress_bar, 100)
            self.set_status_text('✓ 完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] {str(e)}')
            self.set_status_text('❌ 出错')
            task_status = 'failed'
        
        finally:
            self.movie_start_btn.config(state=tk.NORMAL)
            self.movie_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
            # 记录任务历史
            self.log_task('movie', url, task_status, task_count)
    
    def run_movie_batch_spider(self, urls, output_format, base_filename):
        """批量运行电影爬虫"""
        log_widget = self.movie_log_text
        progress_bar = self.movie_progress_bar
        data_tree = self.movie_data_tree
        total_urls = len(urls)
        total_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 开始批量爬取电影，共 {total_urls} 个任务')
            
            for idx, url in enumerate(urls):
                if not self.is_running:
                    self.add_log(log_widget, '[WARNING] 批量爬取已停止')
                    break
                
                self.add_log(log_widget, f'[INFO] [{idx+1}/{total_urls}] 正在爬取: {url}')
                
                download_files = self.movie_download_var.get()
                try:
                    with MovieSpider(url) as spider:
                        data = spider.run(download_files=download_files)
                        
                        if data:
                            # 为每个URL生成独立的文件名
                            file_idx = f'_{idx+1}' if total_urls > 1 else ''
                            filename = f'{base_filename}{file_idx}'
                            filepath = DataStorage.save(data, filename, output_format)
                            self.add_log(log_widget, f'[SUCCESS] 成功抓取 {len(data)} 部电影，已保存到: {filepath}')
                            if download_files:
                                self.add_log(log_widget, '[INFO] 文件已下载到 downloads/movies/ 目录')
                            total_count += len(data)
                            self.log_task('movie', url, 'success', len(data))
                        else:
                            self.add_log(log_widget, '[WARNING] 未抓取到电影')
                            self.log_task('movie', url, 'failed', 0)
                
                except Exception as e:
                    self.add_log(log_widget, f'[ERROR] 爬取失败: {str(e)}')
                    self.log_task('movie', url, 'failed', 0)
                
                # 更新进度
                progress = ((idx + 1) / total_urls) * 100
                self.update_progress(progress_bar, progress)
            
            self.add_log(log_widget, f'[INFO] 批量爬取完成，共抓取 {total_count} 部电影')
            self.set_status_text('✓ 批量完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] 批量爬取异常: {str(e)}')
            self.set_status_text('❌ 出错')
        
        finally:
            self.movie_start_btn.config(state=tk.NORMAL)
            self.movie_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
    
    def start_novel_spider(self):
        url = self.novel_url_entry.get().strip()
        output_format = self.novel_format_var.get()
        filename = self.novel_filename_entry.get().strip()
        
        if not url:
            messagebox.showerror('错误', '请输入小说网站地址')
            return
        
        if not url.startswith('http://') and not url.startswith('https://'):
            messagebox.showerror('错误', '请输入有效的网址（以 http:// 或 https:// 开头）')
            return
        
        if not filename:
            messagebox.showerror('错误', '请输入输出文件名')
            return
        
        self.novel_start_btn.config(state=tk.DISABLED)
        self.novel_stop_btn.config(state=tk.NORMAL)
        self.is_running = True
        self.update_progress(self.novel_progress_bar, 0)
        self.set_status_text('🔄 爬取中...')
        
        self.spider_thread = threading.Thread(
            target=self.run_novel_spider,
            args=(url, output_format, filename)
        )
        self.spider_thread.daemon = True
        self.spider_thread.start()
    
    def run_novel_spider(self, url, output_format, filename):
        log_widget = self.novel_log_text
        progress_bar = self.novel_progress_bar
        data_tree = self.novel_data_tree
        task_status = 'success'
        task_count = 0
        
        try:
            self.add_log(log_widget, f'[INFO] 正在爬取小说: {url}')
            
            with NovelSpider(url) as spider:
                data = spider.run()
                
                if data:
                    # 使用统一保存方法，支持多种格式
                    filepath = DataStorage.save(data, filename, output_format)
                    self.add_log(log_widget, f'[SUCCESS] 成功抓取 {len(data)} 本小说，已保存到: {filepath}')
                    self.display_data(data_tree, data)
                    task_count = len(data)
                else:
                    self.add_log(log_widget, '[WARNING] 未抓取到小说')
            
            self.update_progress(progress_bar, 100)
            self.set_status_text('✓ 完成')
            
        except Exception as e:
            self.add_log(log_widget, f'[ERROR] {str(e)}')
            self.set_status_text('❌ 出错')
            task_status = 'failed'
        
        finally:
            self.novel_start_btn.config(state=tk.NORMAL)
            self.novel_stop_btn.config(state=tk.DISABLED)
            self.is_running = False
            # 记录任务历史
            self.log_task('novel', url, task_status, task_count)
    
    def stop_spider(self):
        self.is_running = False
        # 图片下载线程看的是 is_spider_running，必须一起复位，否则停止按钮无效
        self.is_spider_running = False
        self.set_status_text('⏹️ 已停止')
        self.builtin_start_btn.config(state=tk.NORMAL)
        self.builtin_stop_btn.config(state=tk.DISABLED)
        self.custom_start_btn.config(state=tk.NORMAL)
        self.custom_stop_btn.config(state=tk.DISABLED)
        self.music_start_btn.config(state=tk.NORMAL)
        self.music_stop_btn.config(state=tk.DISABLED)
        self.movie_start_btn.config(state=tk.NORMAL)
        self.movie_stop_btn.config(state=tk.DISABLED)
        self.novel_start_btn.config(state=tk.NORMAL)
        self.novel_stop_btn.config(state=tk.DISABLED)
        self.image_start_btn.config(state=tk.NORMAL)
        self.image_stop_btn.config(state=tk.DISABLED)
    
    def display_data(self, data_tree, data):
        """在表格中展示数据。worker 线程调用时转发到主线程"""
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda: self.display_data(data_tree, data))
            return
        for i in data_tree.get_children():
            data_tree.delete(i)
        
        if not data:
            return
        
        headers = []
        for key in data[0].keys():
            if isinstance(data[0][key], (list, dict)):
                headers.append(f"{key} (预览)")
            else:
                headers.append(key)
        
        data_tree['columns'] = headers
        
        for col in headers:
            data_tree.heading(col, text=col)
            data_tree.column(col, width=100, anchor=tk.W)
        
        for row in data:
            values = []
            for key, val in row.items():
                if isinstance(val, list):
                    values.append(f"共 {len(val)} 项")
                elif isinstance(val, dict):
                    values.append(f"共 {len(val)} 个字段")
                else:
                    text = str(val)
                    if len(text) > 50:
                        text = text[:50] + '...'
                    values.append(text)
            data_tree.insert('', tk.END, values=values)
    
    def on_run_spider_shortcut(self, event):
        """Ctrl+S 快捷键开始爬取"""
        try:
            current_tab = self.notebook.index(self.notebook.select())
            buttons = {
                0: 'builtin_start_btn',
                1: 'custom_start_btn',
                2: 'music_start_btn',
                3: 'movie_start_btn',
                4: 'novel_start_btn',
                5: 'image_start_btn',
            }
            name = buttons.get(current_tab)
            if name and hasattr(self, name):
                getattr(self, name).invoke()
        except Exception:
            pass
    
    def focus_search(self, event):
        """Ctrl+F 聚焦搜索框"""
        try:
            current_tab = self.notebook.index(self.notebook.select())
            if current_tab == 6:  # History tab
                if hasattr(self, 'history_search_entry'):
                    self.history_search_entry.focus_set()
                    self.history_search_entry.select_range(0, tk.END)
        except Exception:
            pass
    
    def switch_tab_next(self, event):
        """Ctrl+Tab 切换到下一个标签页"""
        try:
            current_tab = self.notebook.index(self.notebook.select())
            num_tabs = len(self.notebook.tabs())
            next_tab = (current_tab + 1) % num_tabs
            self.notebook.select(next_tab)
        except Exception:
            pass
    
    def switch_tab_prev(self, event):
        """Ctrl+Shift+Tab 切换到上一个标签页"""
        try:
            current_tab = self.notebook.index(self.notebook.select())
            num_tabs = len(self.notebook.tabs())
            prev_tab = (current_tab - 1) % num_tabs
            self.notebook.select(prev_tab)
        except Exception:
            pass
    
    def on_window_resize(self, event):
        """窗口大小变化时重新绘制背景并调整布局"""
        try:
            # 避免在窗口初始化时触发（此时尺寸可能为1x1）
            if event.width < 100 or event.height < 100:
                return
            
            # 重新绘制赛博朋克背景
            self.draw_cyber_background()
            
            # 调整标题画布大小以适应窗口宽度
            if hasattr(self, 'title_canvas'):
                new_width = min(450, event.width // 3)
                self.title_canvas.config(width=new_width)
                
            # 动态调整日志文本框高度
            self._adjust_log_text_height(event.height)
            
        except Exception:
            pass  # 静默处理错误，保持稳定性
    
    def _adjust_log_text_height(self, window_height):
        """根据窗口高度调整日志文本框的显示区域"""
        # 计算可用高度（减去标题、状态栏和其他固定元素）
        available_height = window_height - 250  # 减去标题区域和底部状态栏
        
        # 设置最小高度
        if available_height < 200:
            available_height = 200
        
        # 日志文本框应该占剩余空间的大部分
        log_height = max(15, int((available_height / 2) / 15))  # 按行数计算
        
        # 可以在这里添加更多的动态调整逻辑
        pass
    
    def apply_neon_glow(self, widget, color):
        """为控件添加霓虹发光效果"""
        widget.config(
            highlightbackground=color,
            highlightcolor=color,
            highlightthickness=2,
            bd=0
        )
    
    def add_hover_effect(self, button, normal_bg, hover_bg, normal_fg, hover_fg):
        """为按钮添加悬停效果"""
        def on_enter(e):
            button.config(bg=hover_bg, fg=hover_fg)
        
        def on_leave(e):
            button.config(bg=normal_bg, fg=normal_fg)
        
        button.bind('<Enter>', on_enter)
        button.bind('<Leave>', on_leave)
    
    def on_closing(self):
        # 停止所有动画
        self._animation_running = False
        self.is_running = False
        
        try:
            if self.spider_thread and self.spider_thread.is_alive():
                self.spider_thread.join(timeout=2)
        except Exception:
            pass
        
        try:
            self.root.destroy()
        except tk.TclError:
            pass

class TaskHistoryManager:
    """任务历史记录管理器"""
    def __init__(self):
        # 固定写入应用目录 data\，避免随启动工作目录漂移（打包后 CWD 不可控）
        data_dir = os.path.join(BASE_DIR, 'data')
        os.makedirs(data_dir, exist_ok=True)
        self.history_file = os.path.join(data_dir, 'spider_history.json')
        self.history = self.load_history()
        max_id = 0
        for item in self.history:
            if isinstance(item, dict) and isinstance(item.get('id'), int):
                max_id = max(max_id, item['id'])
        self._next_id = max_id + 1
    
    def load_history(self):
        """加载历史记录"""
        try:
            if os.path.exists(self.history_file):
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        return []
    
    def save_history(self):
        """保存历史记录（先写临时文件再原子替换，避免并发写损坏文件）"""
        tmp_file = self.history_file + '.tmp'
        try:
            with open(tmp_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
            os.replace(tmp_file, self.history_file)
        except Exception:
            try:
                if os.path.exists(tmp_file):
                    os.remove(tmp_file)
            except Exception:
                pass
    
    def add_task(self, task_type, url, status, data_count=0, error_msg=''):
        """添加任务记录"""
        task = {
            'id': self._next_id,
            'type': task_type,
            'url': url,
            'status': status,
            'data_count': data_count,
            'error_msg': error_msg,
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'date': time.strftime('%Y.%m.%d'),
            'time': time.strftime('%H:%M:%S')
        }
        self._next_id += 1
        self.history.insert(0, task)
        # 保留最近50条记录
        if len(self.history) > 50:
            self.history = self.history[:50]
        self.save_history()
        return task
    
    def get_history(self):
        """获取历史记录"""
        return self.history
    
    def clear_history(self):
        """清空历史记录"""
        self.history = []
        self.save_history()
    
    def search_history(self, keyword, task_type=None, status=None):
        """搜索历史记录"""
        results = self.history
        if keyword:
            keyword = keyword.lower()
            results = [t for t in results if keyword in str(t.get('url', '')).lower() or keyword in str(t.get('type', '')).lower()]
        if task_type and task_type != 'all':
            results = [t for t in results if t.get('type') == task_type]
        if status and status != 'all':
            results = [t for t in results if t.get('status') == status]
        return results


class ProxyManager:
    """代理设置管理器"""
    def __init__(self):
        data_dir = os.path.join(BASE_DIR, 'data')
        os.makedirs(data_dir, exist_ok=True)
        self.proxy_file = os.path.join(data_dir, 'proxy_config.json')
        self.proxy_config = self.load_config()
    
    def load_config(self):
        """加载代理配置"""
        defaults = {
            'enabled': False,
            'protocol': 'http',
            'host': '',
            'port': '',
            'username': '',
            'password': ''
        }
        try:
            if os.path.exists(self.proxy_file):
                with open(self.proxy_file, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    defaults.update(loaded)
        except Exception:
            pass
        return defaults
    
    def save_config(self):
        """保存代理配置（原子写入）"""
        tmp_file = self.proxy_file + '.tmp'
        try:
            with open(tmp_file, 'w', encoding='utf-8') as f:
                json.dump(self.proxy_config, f, ensure_ascii=False, indent=2)
            os.replace(tmp_file, self.proxy_file)
        except Exception:
            try:
                if os.path.exists(tmp_file):
                    os.remove(tmp_file)
            except Exception:
                pass
    
    def get_proxy_url(self):
        """获取代理URL"""
        if not self.proxy_config.get('enabled'):
            return None
        
        protocol = self.proxy_config.get('protocol', 'http')
        host = self.proxy_config.get('host', '')
        port = self.proxy_config.get('port', '')
        username = self.proxy_config.get('username', '')
        password = self.proxy_config.get('password', '')
        
        if username and password:
            return f"{protocol}://{username}:{password}@{host}:{port}"
        else:
            return f"{protocol}://{host}:{port}"


if __name__ == '__main__':
    root = tk.Tk()
    app = SpiderGUI(root)
    root.protocol('WM_DELETE_WINDOW', app.on_closing)
    root.mainloop()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片文字替换系统 - GUI界面

使用方法:
    python gui.py
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

# 添加项目根目录到路径
# PyInstaller 打包后获取正确的根目录
if getattr(sys, 'frozen', False):
    # 打包后的exe运行环境
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # 开发环境
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from src.config_loader import ConfigLoader
from src.excel_reader import ExcelReader
from src.image_generator import ImageGenerator

try:
    from ttkthemes import ThemedTk, ThemedStyle
    THEMES_AVAILABLE = True
except ImportError:
    THEMES_AVAILABLE = False

try:
    from tkinter_tooltip import ToolTip
    TOOLTIP_AVAILABLE = True
except ImportError:
    TOOLTIP_AVAILABLE = False


class LogHandler:
    """日志处理器 - 将日志输出到GUI"""
    
    def __init__(self, log_queue: queue.Queue):
        self.log_queue = log_queue
    
    def write(self, message: str, level: str = "normal"):
        """
        写入日志消息
        
        Args:
            message: 日志消息
            level: 日志级别 ("normal", "error", "warning", "success", "info")
        """
        if message.strip():
            self.log_queue.put(('log', message.strip(), level))
    
    def flush(self):
        """刷新缓冲区"""
        pass


class ProgressCallback:
    """进度回调处理器"""
    
    def __init__(self, progress_queue: queue.Queue):
        self.progress_queue = progress_queue
    
    def __call__(self, current: int, total: int, path: str):
        """进度回调函数"""
        percent = current / total * 100
        message = f"[{current}/{total}] ({percent:.1f}%) 已生成: {os.path.basename(path)}"
        self.progress_queue.put(('progress', current, total, message))


class ImageGeneratorGUI:
    """图片生成器GUI主类"""

    # GUI配置文件路径
    GUI_CONFIG_FILE = os.path.join(BASE_DIR, 'config', 'gui_config.json')

    def __init__(self):
        # 创建主窗口
        if THEMES_AVAILABLE:
            self.root = ThemedTk(theme="arc")
        else:
            self.root = tk.Tk()
        
        self.root.title("图片文字替换系统 v1.0")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)
        
        # 应用主题
        if THEMES_AVAILABLE:
            self.style = ThemedStyle(self.root)
            self.style.set_theme("arc")
        else:
            self.style = ttk.Style()
        
        # 初始化变量
        self.excel_path = tk.StringVar()
        self.output_dir = tk.StringVar(value="output")
        self.template_dir = tk.StringVar(value="input")
        self.start_row = tk.IntVar(value=0)
        self.preview_mode = tk.BooleanVar(value=False)
        
        # 工作状态
        self.is_running = tk.BooleanVar(value=False)
        self.selected_sheets = []
        
        # 队列用于线程间通信
        self.log_queue = queue.Queue()
        self.progress_queue = queue.Queue()
        
        # 创建界面
        self.create_widgets()
        self.setup_layout()
        
        # 启动队列监听
        self.check_queues()
        
        # 加载默认配置
        self.load_default_config()
    
    def create_widgets(self):
        """创建所有界面组件"""
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 1. 文件选择区域
        file_frame = ttk.LabelFrame(main_frame, text="文件选择", padding="10")
        file_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        # Excel文件选择
        ttk.Label(file_frame, text="Excel文件:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        excel_entry = ttk.Entry(file_frame, textvariable=self.excel_path, width=50)
        excel_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(0, 10))
        excel_btn = ttk.Button(file_frame, text="浏览", command=self.browse_excel_file)
        excel_btn.grid(row=0, column=2, sticky=tk.W)
        
        # 输出目录选择
        ttk.Label(file_frame, text="输出目录:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        output_entry = ttk.Entry(file_frame, textvariable=self.output_dir, width=50)
        output_entry.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(0, 10), pady=(10, 0))
        output_btn = ttk.Button(file_frame, text="浏览", command=self.browse_output_dir)
        output_btn.grid(row=1, column=2, sticky=tk.W, pady=(10, 0))
        
        # 模板目录选择
        ttk.Label(file_frame, text="模板目录:").grid(row=2, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        template_entry = ttk.Entry(file_frame, textvariable=self.template_dir, width=50)
        template_entry.grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(0, 10), pady=(10, 0))
        template_btn = ttk.Button(file_frame, text="浏览", command=self.browse_template_dir)
        template_btn.grid(row=2, column=2, sticky=tk.W, pady=(10, 0))
        
        # 2. 配置区域
        config_frame = ttk.LabelFrame(main_frame, text="配置选项", padding="10")
        config_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # 起始行设置
        ttk.Label(config_frame, text="起始行:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        start_row_spin = ttk.Spinbox(config_frame, from_=0, to=100, textvariable=self.start_row, width=10)
        start_row_spin.grid(row=0, column=1, sticky=tk.W)
        
        # 预览模式
        preview_check = ttk.Checkbutton(config_frame, text="预览模式 (仅处理前5条)", variable=self.preview_mode)
        preview_check.grid(row=0, column=2, sticky=tk.W, padx=(20, 0))
        
        # 刷新工作簿按钮
        refresh_btn = ttk.Button(config_frame, text="刷新工作簿", command=self.refresh_sheets)
        refresh_btn.grid(row=0, column=3, sticky=tk.W, padx=(20, 0))
        
        # 3. 工作簿选择区域
        sheets_frame = ttk.LabelFrame(main_frame, text="工作簿选择", padding="10")
        sheets_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        sheets_frame.columnconfigure(0, weight=1)
        
        # 工作簿列表框
        sheets_list_frame = ttk.Frame(sheets_frame)
        sheets_list_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        sheets_list_frame.columnconfigure(0, weight=1)
        
        self.sheets_listbox = tk.Listbox(sheets_list_frame, selectmode=tk.MULTIPLE, height=4)
        self.sheets_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        sheets_scrollbar = ttk.Scrollbar(sheets_list_frame, orient=tk.VERTICAL, command=self.sheets_listbox.yview)
        sheets_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.sheets_listbox.configure(yscrollcommand=sheets_scrollbar.set)
        
        # 4. 运行控制区域
        control_frame = ttk.LabelFrame(main_frame, text="运行控制", padding="10")
        control_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        control_frame.columnconfigure(1, weight=1)
        
        # 开始/停止按钮
        self.start_btn = ttk.Button(control_frame, text="开始生成", command=self.start_generation)
        self.start_btn.grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        self.stop_btn = ttk.Button(control_frame, text="停止", command=self.stop_generation, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=1, sticky=tk.W, padx=(0, 10))
        
        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(control_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=0, column=2, sticky=(tk.W, tk.E), padx=(20, 10))
        
        # 状态标签
        self.status_label = ttk.Label(control_frame, text="就绪")
        self.status_label.grid(row=0, column=3, sticky=tk.W)
        
        # 5. 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置日志文本的颜色标签
        self.log_text.tag_configure("error", foreground="red", font=("TkDefaultFont", 9, "bold"))
        self.log_text.tag_configure("warning", foreground="orange", font=("TkDefaultFont", 9, "bold"))
        self.log_text.tag_configure("success", foreground="green", font=("TkDefaultFont", 9, "bold"))
        self.log_text.tag_configure("info", foreground="blue")
        
        # 清空日志按钮
        clear_log_btn = ttk.Button(log_frame, text="清空日志", command=self.clear_log)
        clear_log_btn.grid(row=1, column=0, sticky=tk.W, pady=(10, 0))
        
        # 添加工具提示
        if TOOLTIP_AVAILABLE:
            ToolTip(excel_entry, msg="选择包含客户数据的Excel文件")
            ToolTip(output_entry, msg="选择生成图片的保存目录")
            ToolTip(template_entry, msg="选择模板图片所在目录")
            ToolTip(start_row_spin, msg="Excel数据开始行号（0为第一行）")
            ToolTip(preview_check, msg="开启后仅处理每个工作簿的前5条数据")
    
    def setup_layout(self):
        """设置布局"""
        pass  # 布局已在create_widgets中完成
    
    def load_default_config(self):
        """加载默认配置"""
        try:
            # 先尝试加载用户保存的GUI配置
            user_config = self.load_user_config()

            # 如果用户配置存在，优先使用用户配置
            if user_config:
                if user_config.get('excel_path'):
                    self.excel_path.set(user_config['excel_path'])
                if user_config.get('output_dir'):
                    self.output_dir.set(user_config['output_dir'])
                if user_config.get('template_dir'):
                    self.template_dir.set(user_config['template_dir'])
                if user_config.get('start_row') is not None:
                    self.start_row.set(user_config['start_row'])

                self.log_message("已加载用户配置", "success")
                return

            # 如果没有用户配置，则使用settings.yaml的默认配置
            config = ConfigLoader(BASE_DIR)
            settings, _ = config.load_all()

            # 设置默认路径 - 支持绝对路径和相对路径
            if hasattr(settings, 'excel_file') and settings.excel_file:
                if os.path.isabs(settings.excel_file):
                    # 绝对路径直接使用
                    excel_path = settings.excel_file
                else:
                    # 相对路径拼接项目根目录
                    excel_path = os.path.join(BASE_DIR, settings.excel_file)

                if os.path.exists(excel_path):
                    self.excel_path.set(excel_path)

            # 输出目录处理
            if hasattr(settings, 'output_dir') and settings.output_dir:
                if os.path.isabs(settings.output_dir):
                    # 绝对路径直接使用
                    self.output_dir.set(settings.output_dir)
                else:
                    # 相对路径拼接项目根目录
                    self.output_dir.set(os.path.join(BASE_DIR, settings.output_dir))

            # 模板目录处理 - 从配置文件读取，不再从Excel路径推导
            if hasattr(settings, 'template_dir') and settings.template_dir:
                if os.path.isabs(settings.template_dir):
                    # 绝对路径直接使用
                    self.template_dir.set(settings.template_dir)
                else:
                    # 相对路径拼接项目根目录
                    self.template_dir.set(os.path.join(BASE_DIR, settings.template_dir))

            self.start_row.set(getattr(settings, 'start_row', 0))

            self.log_message("已加载默认配置", "success")

        except Exception as e:
            self.log_message(f"加载默认配置失败: {e}", "error")
    
    def browse_excel_file(self):
        """浏览Excel文件"""
        filename = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel文件", "*.xlsx *.xls"), ("所有文件", "*.*")]
        )
        if filename:
            self.excel_path.set(filename)
            self.log_message(f"已选择Excel文件: {filename}", "success")
            # 保存用户配置
            self.save_user_config()
            # 自动刷新工作簿列表
            self.refresh_sheets()

    def browse_output_dir(self):
        """浏览输出目录"""
        dirname = filedialog.askdirectory(title="选择输出目录")
        if dirname:
            self.output_dir.set(dirname)
            self.log_message(f"已选择输出目录: {dirname}", "success")
            # 保存用户配置
            self.save_user_config()

    def browse_template_dir(self):
        """浏览模板目录"""
        dirname = filedialog.askdirectory(title="选择模板目录")
        if dirname:
            self.template_dir.set(dirname)
            self.log_message(f"已选择模板目录: {dirname}", "success")
            # 保存用户配置
            self.save_user_config()
    
    def refresh_sheets(self):
        """刷新工作簿列表"""
        excel_file = self.excel_path.get()
        if not excel_file or not os.path.exists(excel_file):
            self.log_message("请先选择有效的Excel文件", "warning")
            return
        
        try:
            sheet_names = ExcelReader.get_all_sheet_names(excel_file)
            
            # 清空列表
            self.sheets_listbox.delete(0, tk.END)
            
            # 添加工作簿
            for sheet_name in sheet_names:
                self.sheets_listbox.insert(tk.END, sheet_name)
            
            # 默认全选
            for i in range(len(sheet_names)):
                self.sheets_listbox.selection_set(i)
            
            self.log_message(f"发现 {len(sheet_names)} 个工作簿: {sheet_names}", "success")
            
        except Exception as e:
            self.log_message(f"读取工作簿失败: {e}", "error")
            messagebox.showerror("错误", f"读取工作簿失败: {e}")
    
    def get_selected_sheets(self) -> List[str]:
        """获取选中的工作簿"""
        selected_indices = self.sheets_listbox.curselection()
        selected_sheets = []
        for i in selected_indices:
            selected_sheets.append(self.sheets_listbox.get(i))
        return selected_sheets
    
    def validate_inputs(self) -> bool:
        """验证输入参数"""
        if not self.excel_path.get():
            messagebox.showerror("错误", "请选择Excel文件")
            return False
        
        if not os.path.exists(self.excel_path.get()):
            messagebox.showerror("错误", "Excel文件不存在")
            return False
        
        if not self.output_dir.get():
            messagebox.showerror("错误", "请选择输出目录")
            return False
        
        if not self.template_dir.get():
            messagebox.showerror("错误", "请选择模板目录")
            return False
        
        if not os.path.exists(self.template_dir.get()):
            messagebox.showerror("错误", "模板目录不存在")
            return False
        
        selected_sheets = self.get_selected_sheets()
        if not selected_sheets:
            messagebox.showerror("错误", "请至少选择一个工作簿")
            return False
        
        return True
    
    def start_generation(self):
        """开始生成图片"""
        if not self.validate_inputs():
            return
        
        # 更新UI状态
        self.is_running.set(True)
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.progress_var.set(0)
        self.status_label.config(text="正在生成...")
        
        # 获取参数
        excel_file = self.excel_path.get()
        output_dir = self.output_dir.get()
        template_dir = self.template_dir.get()
        start_row = self.start_row.get()
        preview_mode = self.preview_mode.get()
        selected_sheets = self.get_selected_sheets()
        
        # 在新线程中运行生成任务
        self.generation_thread = threading.Thread(
            target=self.run_generation,
            args=(excel_file, output_dir, template_dir, start_row, preview_mode, selected_sheets),
            daemon=True
        )
        self.generation_thread.start()
    
    def stop_generation(self):
        """停止生成"""
        self.is_running.set(False)
        self.log_message("正在停止...", "warning")
    
    def run_generation(self, excel_file: str, output_dir: str, template_dir: str, 
                      start_row: int, preview_mode: bool, selected_sheets: List[str]):
        """在后台线程中运行生成任务"""
        try:
            # 重定向日志输出
            log_handler = LogHandler(self.log_queue)
            
            self.log_queue.put(('log', "=" * 50, "info"))
            self.log_queue.put(('log', "开始生成图片", "info"))
            self.log_queue.put(('log', "=" * 50, "info"))
            
            # 加载配置
            self.log_queue.put(('log', "正在加载配置...", "info"))
            config = ConfigLoader(BASE_DIR)
            settings, fields = config.load_all()
            
            # 更新设置
            settings.excel_file = excel_file
            settings.output_dir = output_dir
            settings.start_row = start_row
            
            # 统计
            start_time = datetime.now()
            total_success = 0
            total_fail = 0
            total_sheets = len(selected_sheets)
            
            # 处理每个工作簿
            for sheet_idx, sheet_name in enumerate(selected_sheets):
                if not self.is_running.get():
                    self.log_queue.put(('log', "用户取消操作", "warning"))
                    break
                
                self.log_queue.put(('log', f"\n{'='*50}", "info"))
                self.log_queue.put(('log', f"处理工作簿 [{sheet_idx+1}/{total_sheets}]: {sheet_name}", "info"))
                self.log_queue.put(('log', '='*50, "info"))
                
                # 查找对应的模板图片
                template_path = os.path.join(template_dir, f"{sheet_name}.png")
                if not os.path.exists(template_path):
                    self.log_queue.put(('log', f"[跳过] 模板图片不存在: {template_path}", "warning"))
                    continue
                
                # 设置输出目录
                sheet_output_dir = os.path.join(output_dir, sheet_name)
                
                # 读取数据
                try:
                    reader = ExcelReader(excel_file, sheet_name, start_row)
                    data_list = reader.to_dict_list()
                except Exception as e:
                    self.log_queue.put(('log', f"[错误] 读取数据失败: {e}", "error"))
                    continue
                
                if not data_list:
                    self.log_queue.put(('log', f"[跳过] 工作簿无数据", "warning"))
                    continue
                
                self.log_queue.put(('log', f"- 共读取 {len(data_list)} 条数据", "success"))
                self.log_queue.put(('log', f"- 模板: {template_path}", "normal"))
                self.log_queue.put(('log', f"- 输出目录: {sheet_output_dir}", "normal"))
                
                # 预览模式
                if preview_mode:
                    data_list = data_list[:5]
                    self.log_queue.put(('log', f"[预览模式] 仅处理前 {len(data_list)} 条数据", "info"))
                
                # 生成图片
                try:
                    generator = ImageGenerator(settings, fields, config, template_path, sheet_output_dir)
                    progress_callback = ProgressCallback(self.progress_queue)
                    output_paths = generator.generate_batch(data_list, progress_callback, sheet_name)
                    
                    success_count = len(output_paths)
                    fail_count = len(data_list) - success_count
                    total_success += success_count
                    total_fail += fail_count
                    
                    if fail_count > 0:
                        self.log_queue.put(('log', f"工作簿 {sheet_name} 完成: 成功 {success_count}, 失败 {fail_count}", "warning"))
                    else:
                        self.log_queue.put(('log', f"工作簿 {sheet_name} 完成: 成功 {success_count}, 失败 {fail_count}", "success"))
                    
                except Exception as e:
                    self.log_queue.put(('log', f"[错误] 图片生成失败: {e}", "error"))
                    total_fail += len(data_list)
            
            # 统计结果
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            self.log_queue.put(('log', "\n" + "=" * 50, "info"))
            if total_fail > 0:
                self.log_queue.put(('log', "全部完成! (有失败项目)", "warning"))
                self.log_queue.put(('log', f"- 成功: {total_success} 张", "success"))
                self.log_queue.put(('log', f"- 失败: {total_fail} 张", "error"))
            else:
                self.log_queue.put(('log', "全部完成!", "success"))
                self.log_queue.put(('log', f"- 成功: {total_success} 张", "success"))
                self.log_queue.put(('log', f"- 失败: {total_fail} 张", "normal"))
            
            self.log_queue.put(('log', f"- 耗时: {duration:.2f} 秒", "info"))
            self.log_queue.put(('log', f"- 输出目录: {output_dir}", "info"))
            self.log_queue.put(('log', "=" * 50, "info"))
            
            # 更新状态
            self.progress_queue.put(('complete', total_success, total_fail))
            
        except Exception as e:
            self.log_queue.put(('log', f"生成过程出错: {e}", "error"))
            self.progress_queue.put(('error', str(e)))
        
        finally:
            # 重置UI状态
            self.progress_queue.put(('finished',))
    
    def check_queues(self):
        """检查队列中的消息"""
        # 检查日志队列
        try:
            while True:
                msg_data = self.log_queue.get_nowait()
                if len(msg_data) == 2:
                    # 兼容旧格式
                    msg_type, message = msg_data
                    level = "normal"
                else:
                    # 新格式包含级别
                    msg_type, message, level = msg_data
                
                if msg_type == 'log':
                    # 根据消息内容自动判断级别
                    if level == "normal":
                        if any(keyword in message.lower() for keyword in ['错误', 'error', '失败', 'failed', '异常', 'exception']):
                            level = "error"
                        elif any(keyword in message.lower() for keyword in ['警告', 'warning', '跳过', 'skip']):
                            level = "warning"
                        elif any(keyword in message.lower() for keyword in ['成功', 'success', '完成', 'complete', '已生成']):
                            level = "success"
                        elif any(keyword in message.lower() for keyword in ['正在', 'loading', '开始', 'start']):
                            level = "info"
                    
                    # 插入日志
                    start_pos = self.log_text.index(tk.END)
                    self.log_text.insert(tk.END, message + '\n')
                    
                    # 应用颜色标签
                    if level != "normal":
                        # 获取刚插入行的位置
                        current_line = int(start_pos.split('.')[0])
                        line_start = f"{current_line}.0"
                        line_end = f"{current_line}.end"
                        self.log_text.tag_add(level, line_start, line_end)
                    
                    self.log_text.see(tk.END)
        except queue.Empty:
            pass
        
        # 检查进度队列
        try:
            while True:
                msg_type, *args = self.progress_queue.get_nowait()
                if msg_type == 'progress':
                    current, total, message = args
                    percent = current / total * 100
                    self.progress_var.set(percent)
                    self.status_label.config(text=message)
                elif msg_type == 'complete':
                    success, fail = args
                    if fail > 0:
                        self.status_label.config(text=f"完成! 成功: {success}, 失败: {fail}", foreground="red")
                        # 显示完成弹框（有失败）
                        self.show_completion_dialog(success, fail, has_errors=True)
                    else:
                        self.status_label.config(text=f"完成! 成功: {success}, 失败: {fail}", foreground="green")
                        # 显示完成弹框（全部成功）
                        self.show_completion_dialog(success, fail, has_errors=False)
                elif msg_type == 'error':
                    error_msg = args[0]
                    self.status_label.config(text=f"错误: {error_msg}", foreground="red")
                    # 显示错误弹框
                    messagebox.showerror("生成失败", f"生成过程中发生错误:\n{error_msg}")
                elif msg_type == 'finished':
                    self.finish_generation()
        except queue.Empty:
            pass
        
        # 继续检查
        self.root.after(100, self.check_queues)
    
    def show_completion_dialog(self, success_count: int, fail_count: int, has_errors: bool):
        """
        显示完成对话框
        
        Args:
            success_count: 成功数量
            fail_count: 失败数量
            has_errors: 是否有错误
        """
        total_count = success_count + fail_count
        
        if has_errors:
            # 有失败的情况
            title = "生成完成 - 部分失败"
            icon = "warning"
            message = f"图片生成完成!\n\n总计: {total_count} 张\n✅ 成功: {success_count} 张\n❌ 失败: {fail_count} 张\n\n请查看日志了解失败原因。"
        else:
            # 全部成功
            title = "生成完成"
            icon = "info"
            message = f"图片生成完成!\n\n总计: {total_count} 张\n✅ 全部成功生成\n\n输出目录: {self.output_dir.get()}"
        
        # 显示对话框
        if icon == "warning":
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)
    
    def finish_generation(self):
        """完成生成任务"""
        self.is_running.set(False)
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)
        self.progress_var.set(100)
    
    def log_message(self, message: str, level: str = "normal"):
        """
        添加日志消息
        
        Args:
            message: 日志消息
            level: 日志级别 ("normal", "error", "warning", "success", "info")
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}"
        
        # 插入消息
        start_pos = self.log_text.index(tk.END)
        self.log_text.insert(tk.END, full_message + '\n')
        
        # 应用颜色标签
        if level != "normal":
            line_start = f"{start_pos.split('.')[0]}.0"
            line_end = f"{start_pos.split('.')[0]}.end"
            self.log_text.tag_add(level, line_start, line_end)
        
        self.log_text.see(tk.END)
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)

    def load_user_config(self) -> Optional[Dict[str, Any]]:
        """
        加载用户保存的GUI配置

        Returns:
            用户配置字典，如果不存在则返回None
        """
        if not os.path.exists(self.GUI_CONFIG_FILE):
            return None

        try:
            with open(self.GUI_CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
            return config
        except Exception as e:
            print(f"加载用户配置失败: {e}")
            return None

    def save_user_config(self):
        """
        保存用户的GUI配置
        """
        config = {
            'excel_path': self.excel_path.get(),
            'output_dir': self.output_dir.get(),
            'template_dir': self.template_dir.get(),
            'start_row': self.start_row.get()
        }

        try:
            # 确保config目录存在
            config_dir = os.path.dirname(self.GUI_CONFIG_FILE)
            if not os.path.exists(config_dir):
                os.makedirs(config_dir)

            with open(self.GUI_CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

        except Exception as e:
            print(f"保存用户配置失败: {e}")
    
    def run(self):
        """运行GUI"""
        self.root.mainloop()


def main():
    """主函数"""
    app = ImageGeneratorGUI()
    app.run()


if __name__ == '__main__':
    main()
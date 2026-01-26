#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片文字替换系统 - 启动脚本

使用方法:
    python run.py          # 启动GUI界面
    python run.py --cli    # 使用命令行界面
    python run.py --gui    # 启动GUI界面（默认）
"""

import sys
import argparse

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图片文字替换系统启动器')
    parser.add_argument('--cli', action='store_true', help='使用命令行界面')
    parser.add_argument('--gui', action='store_true', help='使用GUI界面（默认）')
    
    args = parser.parse_args()
    
    if args.cli:
        # 启动命令行界面
        print("启动命令行界面...")
        from main import main as cli_main
        cli_main()
    else:
        # 启动GUI界面（默认）
        print("启动GUI界面...")
        try:
            from gui import main as gui_main
            gui_main()
        except ImportError as e:
            print(f"GUI依赖缺失: {e}")
            print("请安装依赖: pip install -r requirements.txt")
            print("或使用命令行界面: python run.py --cli")
            sys.exit(1)

if __name__ == '__main__':
    main()
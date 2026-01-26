#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片文字替换系统 - 主入口

使用方法:
    python main.py              # 使用默认配置运行
    python main.py --preview    # 预览模式，只处理前5条数据
    python main.py --validate   # 仅验证配置，不生成图片
"""

import os
import sys
import argparse
from datetime import datetime

# 添加项目根目录到路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from src.config_loader import ConfigLoader
from src.excel_reader import ExcelReader
from src.image_generator import ImageGenerator


def print_banner():
    """打印启动横幅"""
    print("=" * 50)
    print("  图片文字替换系统 v1.0")
    print("=" * 50)


def print_progress(current: int, total: int, path: str):
    """打印进度信息"""
    percent = current / total * 100
    print(f"[{current}/{total}] ({percent:.1f}%) 已生成: {os.path.basename(path)}")


def validate_config(config: ConfigLoader) -> bool:
    """
    验证配置是否正确

    Args:
        config: 配置加载器

    Returns:
        是否验证通过
    """
    settings = config.settings
    fields = config.fields

    errors = []

    # 检查模板图片
    if not os.path.exists(settings.template_image):
        errors.append(f"模板图片不存在: {settings.template_image}")

    # 检查Excel文件
    if not os.path.exists(settings.excel_file):
        errors.append(f"Excel文件不存在: {settings.excel_file}")

    # 检查字体文件
    if not os.path.exists(settings.default_font):
        errors.append(f"字体文件不存在: {settings.default_font}")

    # 检查字段配置
    if not fields:
        errors.append("未配置任何字段映射")

    if errors:
        print("\n配置验证失败:")
        for err in errors:
            print(f"  - {err}")
        return False

    print("\n配置验证通过!")
    print(f"  - 模板图片: {settings.template_image}")
    print(f"  - Excel文件: {settings.excel_file}")
    print(f"  - 输出目录: {settings.output_dir}")
    print(f"  - 字段数量: {len(fields)}")

    return True


def run(preview: bool = False, validate_only: bool = False):
    """
    运行图片生成

    Args:
        preview: 是否预览模式（只处理前5条）
        validate_only: 是否仅验证配置
    """
    print_banner()

    # 加载配置
    print("\n正在加载配置...")
    config = ConfigLoader(BASE_DIR)

    try:
        settings, fields = config.load_all()
    except Exception as e:
        print(f"配置加载失败: {e}")
        sys.exit(1)

    # 获取所有工作簿名称
    print("\n正在读取Excel工作簿...")
    try:
        sheet_names = ExcelReader.get_all_sheet_names(settings.excel_file)
        print(f"  - 发现 {len(sheet_names)} 个工作簿: {sheet_names}")
    except Exception as e:
        print(f"读取工作簿失败: {e}")
        sys.exit(1)

    if validate_only:
        # 验证每个工作簿对应的模板图片是否存在
        input_dir = os.path.dirname(settings.excel_file)
        all_valid = True
        for sheet_name in sheet_names:
            template_path = os.path.join(input_dir, f"{sheet_name}.png")
            if os.path.exists(template_path):
                print(f"  - [OK] {sheet_name} -> {template_path}")
            else:
                print(f"  - [缺失] {sheet_name} -> {template_path}")
                all_valid = False
        if not all_valid:
            print("\n部分模板图片缺失!")
            sys.exit(1)
        print("\n配置验证通过!")
        return

    # 统计
    start_time = datetime.now()
    total_success = 0
    total_fail = 0

    # 遍历每个工作簿
    input_dir = os.path.dirname(settings.excel_file)

    for sheet_name in sheet_names:
        print(f"\n{'='*50}")
        print(f"处理工作簿: {sheet_name}")
        print('='*50)

        # 查找对应的模板图片
        template_path = os.path.join(input_dir, f"{sheet_name}.png")
        if not os.path.exists(template_path):
            print(f"  [跳过] 模板图片不存在: {template_path}")
            continue

        # 设置输出目录为 output/工作簿名称
        sheet_output_dir = os.path.join(settings.output_dir, sheet_name)

        # 读取该工作簿的数据
        try:
            reader = ExcelReader(
                settings.excel_file,
                sheet_name,
                settings.start_row
            )
            data_list = reader.to_dict_list()
        except Exception as e:
            print(f"  [错误] 读取数据失败: {e}")
            continue

        if not data_list:
            print(f"  [跳过] 工作簿无数据")
            continue

        print(f"  - 共读取 {len(data_list)} 条数据")
        print(f"  - 模板: {template_path}")
        print(f"  - 输出目录: {sheet_output_dir}")

        # 预览模式只处理前5条
        if preview:
            data_list = data_list[:5]
            print(f"  [预览模式] 仅处理前 {len(data_list)} 条数据")

        # 生成图片
        try:
            generator = ImageGenerator(settings, fields, config, template_path, sheet_output_dir)
            output_paths = generator.generate_batch(data_list, print_progress, sheet_name)
            total_success += len(output_paths)
            total_fail += len(data_list) - len(output_paths)
        except Exception as e:
            print(f"  [错误] 图片生成失败: {e}")
            total_fail += len(data_list)

    # 统计结果
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    print("\n" + "=" * 50)
    print("全部完成!")
    print(f"  - 成功: {total_success} 张")
    print(f"  - 失败: {total_fail} 张")
    print(f"  - 耗时: {duration:.2f} 秒")
    print(f"  - 输出目录: {settings.output_dir}")
    print("=" * 50)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='图片文字替换系统')
    parser.add_argument('--preview', '-p', action='store_true',
                        help='预览模式，仅处理前5条数据')
    parser.add_argument('--validate', '-v', action='store_true',
                        help='仅验证配置，不生成图片')

    args = parser.parse_args()

    run(preview=args.preview, validate_only=args.validate)


if __name__ == '__main__':
    main()

# src/image_generator.py
"""
图片生成模块 - 负责在模板图片上渲染文字
"""

import os
import re
from PIL import Image, ImageDraw, ImageFont
from typing import Dict, Any, Optional, List, Tuple
from .config_loader import FieldConfig, Settings


class FontManager:
    """字体管理器 - 缓存已加载的字体"""

    def __init__(self, default_font_path: str, font_dir: str = None):
        """
        初始化字体管理器

        Args:
            default_font_path: 默认字体路径
            font_dir: 字体目录（可选）
        """
        self.default_font_path = default_font_path
        self.font_dir = font_dir
        self._font_cache: Dict[str, ImageFont.FreeTypeFont] = {}

    def get_font(self, size: int, bold: bool = False, font_name: str = None) -> ImageFont.FreeTypeFont:
        """
        获取指定大小的字体

        Args:
            size: 字号
            bold: 是否粗体（目前通过stroke模拟）
            font_name: 字体文件名（可选，如果不指定则使用默认字体）

        Returns:
            PIL字体对象
        """
        # 确定字体路径
        if font_name and self.font_dir:
            font_path = os.path.join(self.font_dir, font_name)
            if not os.path.exists(font_path):
                # 如果指定的字体不存在，使用默认字体
                font_path = self.default_font_path
        else:
            font_path = self.default_font_path

        cache_key = f"{font_path}_{size}"

        if cache_key not in self._font_cache:
            try:
                font = ImageFont.truetype(font_path, size)
                self._font_cache[cache_key] = font
            except Exception as e:
                raise RuntimeError(f"字体加载失败: {font_path}, 错误: {e}")

        return self._font_cache[cache_key]


class TextRenderer:
    """文字渲染器"""

    def __init__(self, font_manager: FontManager, settings: Settings = None):
        """
        初始化文字渲染器

        Args:
            font_manager: 字体管理器
            settings: 全局设置（用于获取粗体字体）
        """
        self.font_manager = font_manager
        self.settings = settings

    def wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> List[str]:
        """
        文字自动换行

        Args:
            text: 原始文字
            font: 字体
            max_width: 最大宽度

        Returns:
            换行后的文字列表
        """
        if max_width <= 0:
            return text.split('\n')

        lines = []
        for paragraph in text.split('\n'):
            if not paragraph:
                lines.append('')
                continue

            current_line = ''
            for char in paragraph:
                test_line = current_line + char
                bbox = font.getbbox(test_line)
                if bbox[2] - bbox[0] <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                    current_line = char

            if current_line:
                lines.append(current_line)

        return lines

    def parse_label_content(self, text: str, separator: str) -> List[Tuple[str, str]]:
        """
        解析标签:内容格式的文本

        Args:
            text: 原始文本，如 "安全：xxx┋智能：xxx"
            separator: 标签与内容的分隔符

        Returns:
            [(标签, 内容), ...] 列表
        """
        items = text.split('┋')
        result = []
        
        # 构建分隔符模式，支持全角半角以及前后空格
        separators = [
            separator,  # 原始分隔符
            '：' if separator == ':' else ':',  # 全角半角互换
            '：' if separator != '：' else ':'  # 确保两种都支持
        ]
        
        for item in items:
            item = item.strip()
            if not item:
                continue
                
            # 尝试找到分隔符
            found_separator = None
            split_pos = -1
            
            for sep in separators:
                # 使用正则表达式匹配分隔符，允许前后有空格
                pattern = r'\s*' + re.escape(sep) + r'\s*'
                match = re.search(pattern, item)
                if match:
                    found_separator = sep
                    split_pos = match.start()
                    break
            
            if found_separator and split_pos >= 0:
                # 找到分隔符，分割标签和内容
                label = item[:split_pos].strip()
                # 找到分隔符结束位置
                match = re.search(r'\s*' + re.escape(found_separator) + r'\s*', item)
                content_start = match.end()
                content = item[content_start:].strip() if content_start < len(item) else ''
                result.append((label, content))
            else:
                # 没有分隔符，整个作为内容
                result.append(('', item))
        return result

    def render_label_style(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        field_config: FieldConfig
    ) -> None:
        """
        渲染标签样式文字（标签加粗，内容不加粗）

        Args:
            draw: PIL绘图对象
            text: 要渲染的文字
            field_config: 字段配置
        """
        if not text:
            return

        # 解析标签和内容
        items = self.parse_label_content(text, field_config.label_separator)
        if not items:
            return

        # 获取字体
        normal_font = self.font_manager.get_font(
            field_config.font_size,
            False,
            field_config.font_name
        )

        # 标签字体（粗体）
        label_font_name = field_config.label_font_name
        if not label_font_name and self.settings:
            label_font_name = self.settings.bold_font
        if not label_font_name:
            label_font_name = field_config.font_name

        label_font = self.font_manager.get_font(
            field_config.font_size,
            field_config.label_bold,
            label_font_name
        )

        x, y = field_config.x, field_config.y
        label_stroke = 1 if field_config.label_bold else 0

        # 确定显示用的分隔符
        display_separator = field_config.label_separator_display if field_config.label_separator_display else field_config.label_separator

        for i, (label, content) in enumerate(items):
            line_y = y + i * (field_config.font_size + field_config.line_spacing)

            current_x = x
            current_y = line_y
            
            # 绘制标签（加粗）
            if label:
                label_text = label + display_separator
                draw.text(
                    (current_x, current_y),
                    label_text,
                    font=label_font,
                    fill=field_config.color,
                    stroke_width=label_stroke
                )
                
                # 如果需要在分隔符后换行
                if field_config.label_newline_after_separator:
                    # 换行显示内容
                    current_y += field_config.font_size + field_config.line_spacing
                    current_x = x  # 重置x坐标到起始位置
                else:
                    # 计算标签宽度，内容跟在后面
                    bbox = label_font.getbbox(label_text)
                    current_x += bbox[2] - bbox[0]

            # 绘制内容（不加粗）
            if content:
                # 如果内容需要换行处理
                if field_config.multiline or field_config.max_width > 0:
                    content_lines = self.wrap_text(content, normal_font, field_config.max_width)
                    for j, content_line in enumerate(content_lines):
                        content_line_y = current_y + j * (field_config.font_size + field_config.line_spacing)
                        draw.text(
                            (current_x, content_line_y),
                            content_line,
                            font=normal_font,
                            fill=field_config.color,
                            stroke_width=0
                        )
                else:
                    draw.text(
                        (current_x, current_y),
                        content,
                        font=normal_font,
                        fill=field_config.color,
                        stroke_width=0
                    )

    def render(
        self,
        draw: ImageDraw.ImageDraw,
        text: str,
        field_config: FieldConfig
    ) -> None:
        """
        在图片上渲染文字

        Args:
            draw: PIL绘图对象
            text: 要渲染的文字
            field_config: 字段配置
        """
        if not text:
            return

        # 如果启用了标签样式，使用特殊渲染
        if field_config.label_style:
            self.render_label_style(draw, text, field_config)
            return

        font = self.font_manager.get_font(field_config.font_size, field_config.bold, field_config.font_name)

        # 处理换行
        if field_config.multiline or field_config.max_width > 0:
            lines = self.wrap_text(text, font, field_config.max_width)
        else:
            lines = [text]

        # 计算粗体效果
        stroke_width = 1 if field_config.bold else 0

        # 绘制文字
        x, y = field_config.x, field_config.y

        # 根据anchor调整y坐标（如果是多行的话）
        if field_config.anchor.startswith('l') and field_config.anchor.endswith('m'):
            # 左中对齐时，需要调整起始y坐标
            total_height = len(lines) * (field_config.font_size + field_config.line_spacing) - field_config.line_spacing
            y = y - total_height // 2

        for i, line in enumerate(lines):
            line_y = y + i * (field_config.font_size + field_config.line_spacing)

            # 根据anchor选择合适的绘制方式
            if len(lines) == 1:
                # 单行使用anchor
                draw.text(
                    (x, field_config.y),
                    line,
                    font=font,
                    fill=field_config.color,
                    stroke_width=stroke_width,
                    anchor=field_config.anchor
                )
            else:
                # 多行逐行绘制
                draw.text(
                    (x, line_y),
                    line,
                    font=font,
                    fill=field_config.color,
                    stroke_width=stroke_width
                )


class ImageGenerator:
    """图片生成器"""

    def __init__(self, settings: Settings, fields: Dict[str, FieldConfig],
                 config_loader: 'ConfigLoader' = None,
                 template_image: str = None, output_dir: str = None):
        """
        初始化图片生成器

        Args:
            settings: 全局设置
            fields: 字段配置字典
            config_loader: 配置加载器（用于获取策略数据）
            template_image: 模板图片路径（可选，覆盖settings中的配置）
            output_dir: 输出目录（可选，覆盖settings中的配置）
        """
        self.settings = settings
        self.fields = fields
        self.config_loader = config_loader

        # 使用传入的模板图片或settings中的配置
        self.template_image = template_image if template_image else settings.template_image
        self.output_dir = output_dir if output_dir else settings.output_dir

        # 验证模板图片存在
        if not os.path.exists(self.template_image):
            raise FileNotFoundError(f"模板图片不存在: {self.template_image}")

        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)

        # 初始化字体管理器和渲染器
        self.font_manager = FontManager(settings.default_font, settings.font_dir)
        self.renderer = TextRenderer(self.font_manager, settings)

    def get_audience_type_from_template(self) -> str:
        """
        从模板图片文件名推断人群类型
        
        Returns:
            人群类型，如"预算有限安全型"
        """
        template_name = os.path.basename(self.template_image)
        
        # 根据文件名匹配人群类型
        if "预算有限安全型" in template_name:
            return "预算有限安全型"
        elif "中端实用舒适型" in template_name:
            return "中端实用舒适型"
        elif "高端感知智能型" in template_name:
            return "高端感知智能型"
        elif "高端品质康养型" in template_name:
            return "高端品质康养型"
        else:
            raise ValueError(f"无法从模板文件名推断人群类型: {template_name}")

    def get_strategy_data(self, data: Dict[str, Any]) -> Dict[str, str]:
        """
        根据数据获取策略字段值
        
        Args:
            data: Excel数据行
            
        Returns:
            策略字段值字典
        """
        if not self.config_loader:
            return {}
        
        # 从数据中获取板块类型
        district_type = data.get('板块类型', '')
        if not district_type:
            return {}
        
        # 从模板文件名获取人群类型
        try:
            audience_type = self.get_audience_type_from_template()
        except ValueError:
            return {}
        
        # 获取策略键
        try:
            strategy_key = self.config_loader.get_strategy_key(district_type, audience_type)
            return self.config_loader.get_strategy_values(strategy_key)
        except ValueError as e:
            print(f"获取策略数据失败: {e}")
            return {}

    def generate(self, data: Dict[str, Any], sheet_name: str = "") -> str:
        """
        根据数据生成一张图片

        Args:
            data: 包含各字段值的字典
            sheet_name: 工作表名称（用于动态颜色）

        Returns:
            生成的图片路径
        """
        # 打开模板图片
        image = Image.open(self.template_image)
        draw = ImageDraw.Draw(image)

        # 获取策略数据
        strategy_data = self.get_strategy_data(data)

        # 遍历所有字段配置并渲染
        for field_name, field_config in self.fields.items():
            text_content = ""
            
            if field_config.source_type == "strategy":
                # 从策略数据获取值
                text_content = strategy_data.get(field_config.strategy_field, '')
            else:
                # 从Excel数据获取值
                text_content = data.get(field_config.excel_column, '')
            
            if text_content:
                # 创建字段配置副本以处理动态颜色
                render_config = field_config
                if self.config_loader and field_config.color == "dynamic":
                    # 解析动态颜色
                    dynamic_color = self.config_loader.get_dynamic_color(field_config, sheet_name)
                    # 创建新的配置对象，只修改颜色
                    from dataclasses import replace
                    render_config = replace(field_config, color=dynamic_color)
                
                self.renderer.render(draw, str(text_content), render_config)

        # 生成输出文件名
        id_value = data.get(self.settings.id_field, 'unknown')
        filename = self.settings.filename_pattern.format(id=id_value, **data)
        output_path = os.path.join(self.output_dir, filename)

        # 保存图片
        image.save(output_path)

        return output_path

    def generate_batch(
        self,
        data_list: List[Dict[str, Any]],
        progress_callback: callable = None,
        sheet_name: str = ""
    ) -> List[str]:
        """
        批量生成图片

        Args:
            data_list: 数据字典列表
            progress_callback: 进度回调函数 callback(current, total, path)
            sheet_name: 工作表名称（用于动态颜色）

        Returns:
            生成的图片路径列表
        """
        output_paths = []
        total = len(data_list)

        for i, data in enumerate(data_list, 1):
            try:
                path = self.generate(data, sheet_name)
                output_paths.append(path)

                if progress_callback:
                    progress_callback(i, total, path)

            except Exception as e:
                print(f"生成失败 [{i}/{total}]: {e}")
                # 继续处理下一条

        return output_paths

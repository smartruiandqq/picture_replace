# src/config_loader.py
"""
配置加载模块 - 负责加载和验证YAML配置文件
"""

import os
import yaml
from typing import Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class FieldConfig:
    """单个字段的配置"""
    excel_column: str
    x: int
    y: int
    font_size: int = 30
    font_name: str = ""  # 字体文件名，为空则使用默认字体
    color: str = "#000000"
    bold: bool = False
    multiline: bool = False
    line_spacing: int = 10
    anchor: str = "lm"
    max_width: int = 0
    # 标签样式：用于"安全：xxx┋智能：xxx"这类格式，标签加粗，内容不加粗
    label_style: bool = False  # 是否启用标签样式
    label_separator: str = "："  # 标签与内容的分隔符，支持全角半角混合（"：" 和 ":"），以及前后空格
    label_separator_display: str = ""  # 显示时的分隔符替换（为空则使用原分隔符）
    label_newline_after_separator: bool = False  # 是否在分隔符后换行
    label_bold: bool = True  # 标签是否加粗
    label_font_name: str = ""  # 标签使用的字体（为空则使用bold字体）


@dataclass
class Settings:
    """全局设置"""
    template_image: str
    excel_file: str
    output_dir: str
    font_dir: str
    default_font: str
    bold_font: str
    filename_pattern: str
    id_field: str
    sheet_name: str
    start_row: int


class ConfigLoader:
    """配置加载器"""

    def __init__(self, base_dir: str = None):
        """
        初始化配置加载器

        Args:
            base_dir: 项目根目录，默认为当前文件所在目录的上级
        """
        if base_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.base_dir = base_dir
        self.config_dir = os.path.join(base_dir, 'config')

        self._settings: Optional[Settings] = None
        self._fields: Dict[str, FieldConfig] = {}
        self._colors: Dict[str, str] = {}

    def load_settings(self) -> Settings:
        """加载全局设置"""
        settings_path = os.path.join(self.config_dir, 'settings.yaml')

        if not os.path.exists(settings_path):
            raise FileNotFoundError(f"配置文件不存在: {settings_path}")

        with open(settings_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        paths = data.get('paths', {})
        font = data.get('font', {})
        output = data.get('output', {})
        excel = data.get('excel', {})

        # 转换相对路径为绝对路径
        def to_abs_path(path: str) -> str:
            if not path:
                return ""
            if os.path.isabs(path):
                return path
            return os.path.join(self.base_dir, path)

        self._settings = Settings(
            template_image=to_abs_path(paths.get('template_image', 'input/template.png')),
            excel_file=to_abs_path(paths.get('excel_file', 'input/data.xlsx')),
            output_dir=to_abs_path(paths.get('output_dir', 'output')),
            font_dir=to_abs_path(paths.get('font_dir', 'fonts')),
            default_font=font.get('default', ''),
            bold_font=font.get('bold', ''),
            filename_pattern=output.get('filename_pattern', 'img_{id}.png'),
            id_field=output.get('id_field', 'id'),
            sheet_name=excel.get('sheet_name', ''),
            start_row=excel.get('start_row', 0)
        )

        return self._settings

    def load_fields(self) -> Dict[str, FieldConfig]:
        """加载字段映射配置"""
        fields_path = os.path.join(self.config_dir, 'fields.yaml')

        if not os.path.exists(fields_path):
            raise FileNotFoundError(f"字段配置文件不存在: {fields_path}")

        with open(fields_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)

        # 加载预定义颜色
        self._colors = data.get('colors', {})

        # 加载字段配置
        fields_data = data.get('fields', {})

        for field_name, field_info in fields_data.items():
            # 处理颜色引用
            color = field_info.get('color', '#000000')
            if color in self._colors:
                color = self._colors[color]

            self._fields[field_name] = FieldConfig(
                excel_column=field_info.get('excel_column', field_name),
                x=field_info.get('x', 0),
                y=field_info.get('y', 0),
                font_size=field_info.get('font_size', 30),
                font_name=field_info.get('font_name', ''),
                color=color,
                bold=field_info.get('bold', False),
                multiline=field_info.get('multiline', False),
                line_spacing=field_info.get('line_spacing', 10),
                anchor=field_info.get('anchor', 'lm'),
                max_width=field_info.get('max_width', 0),
                label_style=field_info.get('label_style', False),
                label_separator=field_info.get('label_separator', '：'),
                label_separator_display=field_info.get('label_separator_display', ''),
                label_newline_after_separator=field_info.get('label_newline_after_separator', False),
                label_bold=field_info.get('label_bold', True),
                label_font_name=field_info.get('label_font_name', '')
            )

        return self._fields

    def load_all(self) -> tuple[Settings, Dict[str, FieldConfig]]:
        """加载所有配置"""
        settings = self.load_settings()
        fields = self.load_fields()
        return settings, fields

    @property
    def settings(self) -> Settings:
        """获取设置（如果未加载则自动加载）"""
        if self._settings is None:
            self.load_settings()
        return self._settings

    @property
    def fields(self) -> Dict[str, FieldConfig]:
        """获取字段配置（如果未加载则自动加载）"""
        if not self._fields:
            self.load_fields()
        return self._fields

    @property
    def colors(self) -> Dict[str, str]:
        """获取预定义颜色"""
        if not self._colors:
            self.load_fields()  # 颜色在fields.yaml中定义
        return self._colors


def get_config(base_dir: str = None) -> ConfigLoader:
    """获取配置加载器实例（便捷函数）"""
    return ConfigLoader(base_dir)

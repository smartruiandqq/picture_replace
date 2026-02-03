# src/config_loader.py
"""
配置加载模块 - 负责加载和验证YAML配置文件
"""

import os
import yaml
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from .utils import get_base_dir


@dataclass
class FieldConfig:
    """单个字段的配置"""
    excel_column: str = ""  # Excel列名，如果source_type为strategy则可为空
    x: int = 0
    y: int = 0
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
    # 策略字段支持
    source_type: str = "excel"  # 数据源类型：excel 或 strategy
    strategy_field: str = ""  # 当source_type为strategy时，对应strategies.json中的字段名
    # 动态颜色支持
    color_source: str = ""  # 颜色来源：type_colors 等


@dataclass
class Settings:
    """全局设置"""
    template_image: str
    template_dir: str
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
            base_dir = get_base_dir()
        self.base_dir = base_dir
        self.config_dir = os.path.join(base_dir, 'config')

        self._settings: Optional[Settings] = None
        self._fields: Dict[str, FieldConfig] = {}
        self._colors: Dict[str, str] = {}
        self._type_colors: Dict[str, str] = {}
        self._strategies: Dict[str, Dict[str, str]] = {}
        self._strategy_mapping: Dict[str, Any] = {}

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
            template_dir=to_abs_path(paths.get('template_dir', 'input')),
            excel_file=to_abs_path(paths.get('excel_file', 'input/data.xlsx')),
            output_dir=to_abs_path(paths.get('output_dir', 'output')),
            font_dir=to_abs_path(paths.get('font_dir', 'fonts')),
            default_font=to_abs_path(font.get('default', '')),
            bold_font=to_abs_path(font.get('bold', '')),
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
        
        # 加载类型颜色映射
        self._type_colors = data.get('type_colors', {})

        # 加载字段配置
        fields_data = data.get('fields', {})

        for field_name, field_info in fields_data.items():
            # 处理颜色引用
            color = field_info.get('color', '#000000')
            if color in self._colors:
                color = self._colors[color]
            
            # 处理动态颜色
            color_source = field_info.get('color_source', '')

            self._fields[field_name] = FieldConfig(
                excel_column=field_info.get('excel_column', field_name if field_info.get('source_type', 'excel') == 'excel' else ''),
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
                label_font_name=field_info.get('label_font_name', ''),
                source_type=field_info.get('source_type', 'excel'),
                strategy_field=field_info.get('strategy_field', ''),
                color_source=color_source
            )

        return self._fields

    def load_strategies(self) -> Dict[str, Dict[str, str]]:
        """加载策略配置"""
        strategies_path = os.path.join(self.config_dir, 'strategies.json')
        
        if not os.path.exists(strategies_path):
            raise FileNotFoundError(f"策略配置文件不存在: {strategies_path}")
        
        import json
        with open(strategies_path, 'r', encoding='utf-8') as f:
            self._strategies = json.load(f)
        
        return self._strategies

    def load_strategy_mapping(self) -> Dict[str, Any]:
        """加载策略映射配置"""
        mapping_path = os.path.join(self.config_dir, 'strategy_mapping.yaml')
        
        if not os.path.exists(mapping_path):
            raise FileNotFoundError(f"策略映射配置文件不存在: {mapping_path}")
        
        with open(mapping_path, 'r', encoding='utf-8') as f:
            self._strategy_mapping = yaml.safe_load(f)
        
        return self._strategy_mapping

    def get_strategy_key(self, district_type: str, audience_type: str) -> str:
        """
        根据板块类型和人群类型获取策略键
        
        Args:
            district_type: 板块类型，如"核心老旧板块"
            audience_type: 人群类型，如"预算有限安全型"
        
        Returns:
            策略键，如"A1"
        """
        if not self._strategy_mapping:
            self.load_strategy_mapping()
        
        district_mapping = self._strategy_mapping.get('district_mapping', {})
        audience_mapping = self._strategy_mapping.get('audience_mapping', {})
        
        district_code = district_mapping.get(district_type, '')
        audience_code = audience_mapping.get(audience_type, '')
        
        if not district_code or not audience_code:
            raise ValueError(f"无法找到策略映射: 板块类型='{district_type}', 人群类型='{audience_type}'")
        
        return district_code + audience_code

    def get_strategy_values(self, strategy_key: str) -> Dict[str, str]:
        """
        根据策略键获取策略值
        
        Args:
            strategy_key: 策略键，如"A1"
        
        Returns:
            策略值字典
        """
        if not self._strategies:
            self.load_strategies()
        
        if strategy_key not in self._strategies:
            raise ValueError(f"策略键不存在: {strategy_key}")
        
        return self._strategies[strategy_key]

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

    @property
    def strategies(self) -> Dict[str, Dict[str, str]]:
        """获取策略配置"""
        if not self._strategies:
            self.load_strategies()
        return self._strategies

    @property
    def type_colors(self) -> Dict[str, str]:
        """获取类型颜色映射"""
        if not self._type_colors:
            self.load_fields()  # 类型颜色在fields.yaml中定义
        return self._type_colors

    def get_dynamic_color(self, field_config: FieldConfig, sheet_name: str = "") -> str:
        """
        获取动态颜色
        
        Args:
            field_config: 字段配置
            sheet_name: 工作表名称（用于确定类型）
        
        Returns:
            解析后的颜色值
        """
        if field_config.color != "dynamic" or not field_config.color_source:
            return field_config.color
        
        if field_config.color_source == "type_colors":
            # 根据sheet_name从type_colors映射获取颜色
            type_colors = self.type_colors
            return type_colors.get(sheet_name, field_config.color)
        
        return field_config.color


    @property
    def strategy_mapping(self) -> Dict[str, Any]:
        """获取策略映射配置"""
        if not self._strategy_mapping:
            self.load_strategy_mapping()
        return self._strategy_mapping


def get_config(base_dir: str = None) -> ConfigLoader:
    """获取配置加载器实例（便捷函数）"""
    return ConfigLoader(base_dir)

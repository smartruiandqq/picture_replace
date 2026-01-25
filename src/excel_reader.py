# src/excel_reader.py
"""
Excel读取模块 - 负责从Excel文件读取数据
"""

import os
import pandas as pd
from typing import List, Dict, Any, Optional


class ExcelReader:
    """Excel数据读取器"""

    def __init__(self, file_path: str, sheet_name: str = None, start_row: int = 0):
        """
        初始化Excel读取器

        Args:
            file_path: Excel文件路径
            sheet_name: 要读取的sheet名称，None则读取第一个sheet
            start_row: 数据起始行（0为表头行）
        """
        self.file_path = file_path
        self.sheet_name = sheet_name if sheet_name else 0  # pandas用0表示第一个sheet
        self.start_row = start_row
        self._data: Optional[pd.DataFrame] = None

    def validate(self) -> bool:
        """验证Excel文件是否存在且可读"""
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Excel文件不存在: {self.file_path}")

        ext = os.path.splitext(self.file_path)[1].lower()
        if ext not in ['.xlsx', '.xls', '.csv']:
            raise ValueError(f"不支持的文件格式: {ext}")

        return True

    def read(self) -> pd.DataFrame:
        """读取Excel文件"""
        self.validate()

        ext = os.path.splitext(self.file_path)[1].lower()

        if ext == '.csv':
            self._data = pd.read_csv(self.file_path, skiprows=self.start_row)
        else:
            self._data = pd.read_excel(
                self.file_path,
                sheet_name=self.sheet_name,
                skiprows=self.start_row if self.start_row > 0 else None
            )

        return self._data

    def to_dict_list(self) -> List[Dict[str, Any]]:
        """
        将数据转换为字典列表，方便遍历

        Returns:
            包含每行数据的字典列表
        """
        if self._data is None:
            self.read()

        # 将NaN转换为空字符串
        df = self._data.fillna('')

        # 将所有值转换为字符串
        records = []
        for _, row in df.iterrows():
            record = {}
            for col in df.columns:
                value = row[col]
                # 处理数值类型，避免出现 "40.0" 这样的情况
                if isinstance(value, float) and value == int(value):
                    value = int(value)
                record[col] = str(value) if value != '' else ''
            records.append(record)

        return records

    def get_columns(self) -> List[str]:
        """获取所有列名"""
        if self._data is None:
            self.read()
        return list(self._data.columns)

    def get_row_count(self) -> int:
        """获取数据行数"""
        if self._data is None:
            self.read()
        return len(self._data)

    def preview(self, rows: int = 5) -> pd.DataFrame:
        """预览前N行数据"""
        if self._data is None:
            self.read()
        return self._data.head(rows)

    def get_unique_values(self, column: str) -> List[Any]:
        """获取某列的唯一值"""
        if self._data is None:
            self.read()
        if column not in self._data.columns:
            raise ValueError(f"列不存在: {column}")
        return self._data[column].unique().tolist()

    @staticmethod
    def get_all_sheet_names(file_path: str) -> List[str]:
        """
        获取Excel文件中所有工作簿名称

        Args:
            file_path: Excel文件路径

        Returns:
            工作簿名称列表
        """
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.csv':
            return ['Sheet1']  # CSV只有一个sheet

        xlsx = pd.ExcelFile(file_path)
        return xlsx.sheet_names


def read_excel(file_path: str, sheet_name: str = None, start_row: int = 0) -> List[Dict[str, Any]]:
    """
    便捷函数：读取Excel并返回字典列表

    Args:
        file_path: Excel文件路径
        sheet_name: sheet名称
        start_row: 起始行

    Returns:
        字典列表
    """
    reader = ExcelReader(file_path, sheet_name, start_row)
    return reader.to_dict_list()

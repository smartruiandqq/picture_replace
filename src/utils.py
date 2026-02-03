# src/utils.py
import os
import sys

def get_base_dir():
    """
    获取项目的基准目录。
    开发环境下为项目根目录，
    打包环境下为可执行文件所在的目录。
    """
    if getattr(sys, 'frozen', False):
        # 打包后的运行环境，sys.executable 是 exe 的路径
        return os.path.dirname(sys.executable)
    
    # 开发环境，使用当前文件的位置推导项目根目录
    # 假设 utils.py 位于 src 目录下
    current_file = os.path.abspath(__file__)
    src_dir = os.path.dirname(current_file)
    return os.path.dirname(src_dir)

def get_resource_path(relative_path):
    """
    获取资源的绝对路径。
    如果资源被打包进了可执行文件（使用 --add-data），则从 _MEIPASS 中读取；
    否则，从 get_base_dir() 相对路径读取。
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        # 尝试从 PyInstaller 的临时资源目录读取
        meipass_path = os.path.join(sys._MEIPASS, relative_path)
        if os.path.exists(meipass_path):
            return meipass_path
            
    # 否则从外部目录读取
    return os.path.join(get_base_dir(), relative_path)

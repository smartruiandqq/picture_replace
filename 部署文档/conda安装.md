

***

# Conda 环境配置与使用指南

本文档旨在帮助开发者快速搭建 Python 开发环境，包括 Conda 的安装、国内镜像源配置以及虚拟环境的基本操作。

## 1. Conda 安装

Conda 分为 **Anaconda** (包含大量预装数据科学包，体积大) 和 **Miniconda** (仅包含 Conda 和 Python，轻量级)。对于大多数项目开发，推荐使用 **Miniconda**。

### 下载地址

*   **Miniconda (推荐)**: [https://docs.conda.io/en/latest/miniconda.html](https://docs.conda.io/en/latest/miniconda.html)
*   Anaconda: [https://www.anaconda.com/products/distribution](https://www.anaconda.com/products/distribution)
*  地址：[https://repo.anaconda.com/miniconda/](https://repo.anaconda.com/miniconda/  )


### 安装步骤 (以 Windows 为例)

1.  下载对应的安装包（`.exe`）。
2.  运行安装程序，建议勾选 **"Add Anaconda/Miniconda to my PATH environment variable"** (虽然安装程序会报红字警告，但这样可以在 cmd/PowerShell 中直接使用 conda 命令；如果不勾选，则需使用 "Anaconda Prompt" 终端)。
3.  安装完成后，打开终端（Terminal 或 CMD），输入以下命令检查是否安装成功：

```bash
conda --version
```

## 2. 配置清华大学镜像源

由于官方源在国外，下载速度较慢，建议切换为清华大学（TUNA）镜像源。

请在终端中依次执行以下命令：

```bash
# 生成 .condarc 配置文件（如果已存在可跳过）
conda config --set show_channel_urls yes

# 添加清华源的主要频道
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/main/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/free/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/r/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/pkgs/pro/
conda config --add channels https://mirrors.tuna.tsinghua.edu.cn/anaconda/cloud/conda-forge/

# 设置搜索时显示通道地址
conda config --set show_channel_urls yes
```

> **提示**：如果需要恢复默认源，可以使用命令 `conda config --remove-key channels`。

### (可选) 配置 Pip 镜像源
通常在 Conda 环境中也会使用 pip，建议一并修改 pip 源：

```bash
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
```

## 3. 虚拟环境管理

### 3.1 创建虚拟环境

使用 `conda create` 命令创建环境。
*   `-n`: 指定环境名称 (例如 `my_project`)
*   `python=`: 指定 Python 版本

```bash
# 创建一个名为 my_project 的环境，Python 版本为 3.10
conda create -n my_project python=3.12.2
```

*在安装过程中，终端会询问是否继续，输入 `y` 并回车即可。*

### 3.2 激活虚拟环境

环境创建成功后，需要激活才能使用。

```bash
# Windows / macOS / Linux
conda activate my_project
```

激活成功后，你的命令行前缀会变成 `(my_project)`。

### 3.3 退出虚拟环境

如果想回到基础环境或退出当前环境：

```bash
conda deactivate
```

### 3.4 查看所有环境

查看当前计算机上已创建的所有 Conda 环境：

```bash
conda env list
# 或者
conda info --envs
```

### 3.5 删除虚拟环境

如果不再需要某个环境，可以将其删除：

```bash
conda remove -n my_project --all
```

## 4. 依赖包管理

在激活虚拟环境后，你可以安装项目所需的依赖包。

### 安装包

```bash
# 使用 conda 安装
conda install numpy pandas

# 或者使用 pip 安装 (推荐在 conda 环境中优先用 pip 安装非核心科学计算包)
pip install django flask
```

### 导出环境配置

为了让协作者能配置相同的环境，通常需要导出依赖列表。

**方式一：导出 YAML 文件 (Conda 标准，包含所有细节)**

```bash
conda env export > environment.yaml
```
*他人可以通过 `conda env create -f environment.yaml` 复制环境。*

**方式二：导出 requirements.txt (Pip 标准，更通用)**

```bash
pip freeze > requirements.txt
```
*他人可以通过 `pip install -r requirements.txt` 安装依赖。*

---


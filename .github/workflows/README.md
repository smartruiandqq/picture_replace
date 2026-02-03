# 如何使用 GitHub Actions 为 Windows 打包程序

## 🎯 使用步骤

### 1. 推送代码到 GitHub
```bash
git add .github/workflows/build.yml
git commit -m "添加 GitHub Actions 自动打包配置"
git push origin main
```

### 2. 查看打包进度
1. 打开你的 GitHub 仓库
2. 点击 **Actions** 标签
3. 查看 "Build Windows Executable" 工作流运行状态

### 3. 下载打包好的程序
打包完成后(约3-5分钟):
1. 进入对应的工作流运行记录
2. 在 **Artifacts** 区域找到 `windows-executable`
3. 下载 `图片文字替换系统-Windows.zip`

### 4. 交付给客户
解压 zip 文件后包含:
- `图片文字替换系统.exe` - 主程序(双击运行)
- `config/` - 配置文件目录
- `fonts/` - 字体目录
- `input/` - 模板图片目录
- `output/` - 输出目录
- `使用说明.txt` - 使用说明

## 🔄 手动触发打包
如果你想随时打包而不是等推送代码:
1. 进入 GitHub 仓库的 **Actions** 页面
2. 选择 "Build Windows Executable"
3. 点击 **Run workflow** 按钮
4. 选择分支后点击绿色的 **Run workflow** 确认

## 📦 创建正式发布版本
如果要创建带版本号的正式发布:
```bash
git tag v1.0.0
git push origin v1.0.0
```
这样会自动在 GitHub Releases 页面创建发布版本,客户可以直接下载。

## ⚙️ 配置说明
- 当前配置会在每次推送到 main 分支时自动打包
- 打包文件保留 30 天
- 使用 Python 3.11 和 PyInstaller 打包
- 打包为单个 exe 文件(--onefile)
- 无控制台窗口(--windowed)

## 🛠️ 如果打包失败
1. 查看 Actions 日志中的错误信息
2. 常见问题:
   - 缺少依赖:在 requirements.txt 中添加
   - 缺少数据文件:在 build.yml 的 --add-data 中添加
   - 隐藏导入:在 --hidden-import 中添加

## 💡 提示
- 首次打包可能需要等待几分钟
- 如果仓库是私有的,客户需要你分享 zip 文件
- 如果仓库是公开的,客户可以直接从 Releases 页面下载

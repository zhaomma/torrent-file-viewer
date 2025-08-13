# 种子文件查看器 (Torrent File Viewer)

这是一个用于查看种子文件(.torrent)内容并将其转换为HTML格式的工具，可以方便地查看种子中的文件结构和详细信息。

## 功能特点

- 解析种子文件，提取元数据和文件结构
- 支持单文件和多文件种子
- 以HTML格式可视化显示种子内容
- 自动在默认浏览器中打开生成的HTML报告
- 两种使用方式：拖放模式和路径输入模式
- 支持中文路径和文件名

## 使用方法

### 方式1：使用拖放模式 (torrent_to_html_01.py)
1. 运行程序：`python torrent_to_html_01.py`
2. 将种子文件拖入命令窗口
3. 程序会自动解析种子并生成HTML报告

### 方式2：使用路径输入模式 (torrent_to_html_input.py)
1. 运行程序：`python torrent_to_html_input.py`
2. 输入种子文件的完整路径
3. 程序会解析种子并生成HTML报告

### 方式3：命令行参数指定 (仅适用于torrent_to_html_01.py)
```
python torrent_to_html_01.py <种子文件路径>
```

## 技术栈

- Python 3.x
- bencodepy 库 (用于解析torrent文件)
- pathlib (用于路径处理)
- webbrowser (用于打开HTML报告)

## 依赖安装

使用前请安装必要的依赖：
```
pip install bencodepy
```

## 项目结构

- `torrent_to_html_01.py`: 支持拖放和命令行参数的主程序
- `torrent_to_html_input.py`: 支持路径输入的主程序
- `README.md`: 项目说明文档

## 输出示例

生成的HTML报告包含以下信息：
- 种子名称
- 创建时间
- 评论
- Tracker列表
- 文件结构树状图
- 文件大小和数量统计

## 注意事项

1. 确保种子文件路径不包含特殊字符
2. 对于大型种子文件，解析可能需要几秒钟时间
3. 程序会在当前目录生成临时HTML文件，并自动在浏览器中打开
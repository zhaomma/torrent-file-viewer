import bencodepy
import sys
import os
import webbrowser
from collections import defaultdict
import time
from pathlib import Path

class TorrentToHtml:
    def __init__(self):
        self.torrent_file = None
        self.torrent_data = None
        self.file_structure = defaultdict(dict)
        self.root = None
        self.html_output = ""

    def wait_for_torrent_file(self):
        try:
            print("欢迎使用种子文件查看器")
            print("====================================")
            print("使用方法:")
            print("1. 直接拖入种子文件到窗口，然后按Enter键")
            print("2. 输入种子文件路径，然后按Enter键")
            print("3. 也可以通过命令行参数指定种子文件: python torrent_to_html.py <种子文件路径>")
            print("====================================")

            # 检查命令行参数
            if len(sys.argv) > 1:
                # 处理可能的引号
                self.torrent_file = sys.argv[1].strip('"').strip("'")
                # 确保路径编码正确
                self.torrent_file = self.torrent_file.encode('utf-8').decode('utf-8')
                # 使用pathlib处理路径
                torrent_path = Path(self.torrent_file)
                if torrent_path.exists() and torrent_path.suffix.lower() == '.torrent':
                    print(f"已通过命令行检测到种子文件: {self.torrent_file}")
                    return True
                else:
                    print(f"错误: 命令行参数 '{self.torrent_file}' 不是有效的种子文件")

            # 检测拖入的种子文件，无需确认直接处理
            print("请拖入种子文件到窗口...")
            while True:
                try:
                        # 检测拖入的文件，无需回车确认
                    import msvcrt
                    import time
                    print("等待拖入文件...")
                    user_input = ''
                    last_char_time = time.time()
                    while True:
                        if msvcrt.kbhit():
                            # 使用getwch()支持宽字符，确保正确处理中文
                            char = msvcrt.getwch()
                            if char == '\r':  # 处理用户可能按下的回车
                                break
                            user_input += char
                            last_char_time = time.time()
                        elif user_input and time.time() - last_char_time > 1:  # 1秒无输入则认为输入完成
                            break
                    user_input = user_input.strip().strip('"').strip("'")
                    if user_input:
                        # 确保路径编码正确
                        self.torrent_file = user_input.encode('utf-8').decode('utf-8')
                        # 使用pathlib处理路径
                        torrent_path = Path(self.torrent_file)
                    else:
                        continue

                    if torrent_path.exists() and torrent_path.suffix.lower() == '.torrent':
                        print(f"已检测到种子文件: {self.torrent_file}")
                        break
                    else:
                        print(f"错误: 文件 '{self.torrent_file}' 不存在或不是种子文件")
                except Exception as e:
                    print(f"输入错误: {e}")
            return True
        except KeyboardInterrupt:
            print("程序已取消")
            return False

    def parse_torrent(self):
        try:
            # 使用pathlib打开文件，更好地支持中文路径
            with Path(self.torrent_file).open('rb') as f:
                self.torrent_data = bencodepy.decode(f.read())
            return True
        except Exception as e:
            print(f"解析错误: {e}")
            return False

    def build_file_structure(self):
        if b'info' not in self.torrent_data:
            print("错误: 种子文件格式无效")
            return False

        info = self.torrent_data[b'info']

        # 重置文件结构
        self.file_structure = {}

        # 处理单文件种子
        if b'length' in info:
            self.root = 'root'
            file_name = info.get(b'name', b'unnamed').decode('utf-8', errors='replace')
            self.file_structure[self.root] = {
                file_name: {
                    'type': 'file',
                    'size': info[b'length'],
                    'path': file_name
                },
                'file_count': 1
            }
        # 处理多文件种子
        elif b'files' in info:
            self.root = info.get(b'name', b'unnamed').decode('utf-8', errors='replace')
            self.file_structure[self.root] = {'file_count': 0}

            for file in info[b'files']:
                path_parts = [p.decode('utf-8', errors='replace') for p in file[b'path']]
                current_dir = self.root
                # 创建目录结构
                for part in path_parts[:-1]:
                    if part not in self.file_structure[current_dir]:
                        self.file_structure[current_dir][part] = {
                            'type': 'dir',
                            'size': 0,
                            'path': os.path.join(current_dir, part),
                            'file_count': 0
                        }
                    current_dir = os.path.join(current_dir, part)
                # 添加文件
                file_name = path_parts[-1]
                file_size = file[b'length']

                # 确保当前目录存在
                if current_dir not in self.file_structure:
                    self.file_structure[current_dir] = {'file_count': 0}

                self.file_structure[current_dir][file_name] = {
                    'type': 'file',
                    'size': file_size,
                    'path': os.path.join(current_dir, file_name)
                }
                # 更新当前目录的文件计数
                self.file_structure[current_dir]['file_count'] = self.file_structure[current_dir].get('file_count', 0) + 1

                # 更新所有父目录的大小和文件计数
                temp_dir = current_dir
                while temp_dir != self.root:
                    parent_dir = os.path.dirname(temp_dir)
                    if not parent_dir:
                        parent_dir = self.root
                    dir_name = os.path.basename(temp_dir)
                    if dir_name not in self.file_structure[parent_dir]:
                        # 获取当前目录的文件计数
                        current_dir_count = self.file_structure[temp_dir].get('file_count', 0)
                        self.file_structure[parent_dir][dir_name] = {
                            'type': 'dir',
                            'size': 0,
                            'path': temp_dir,
                            'file_count': current_dir_count
                        }
                    self.file_structure[parent_dir][dir_name]['size'] += file_size
                    # 父目录的文件计数不需要增加，因为它包含的是子目录，而不是文件
                    temp_dir = parent_dir
            # 根目录的文件计数应该是其直接包含的文件数量，而不是所有文件的总数
            self.file_structure[self.root]['file_count'] = sum(1 for k, v in self.file_structure[self.root].items() if isinstance(v, dict) and v['type'] == 'file')
                # 已在父目录循环中更新了所有计数，无需重复更新根目录
            pass
        return True

    def format_size(self, size_bytes):
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"

    def count_files_in_folder(self, node):
        """获取文件夹内的文件数量（从已计算的缓存中获取）"""
        if node == self.root:
            return self.file_structure[node].get('file_count', 0)
        elif node in self.file_structure:
            return self.file_structure[node].get('file_count', 0)
        return 0

    def build_html_file_structure(self):
        """直接构建文件结构HTML，避免根节点重复"""
        html = ""
        root = self.root
        node_info = {'type': 'dir', 'size': sum(item['size'] for item in self.file_structure[root].values() if isinstance(item, dict))}
        file_count = self.count_files_in_folder(root)
        html += f'<ul class="file-structure">\n'
        html += f'  <li class="folder-item">\n'
        html += f'    <div class="folder-header">\n'
        html += f'      <span class="folder-icon"></span>\n'
        html += f'      <span class="folder-name"><strong>{root}</strong> <span class="file-count">({file_count}个文件)</span></span>\n'
        html += f'      <span class="folder-size">{self.format_size(node_info['size'])}</span>\n'
        html += f'    </div>\n'
        html += f'    <ul class="folder-children" style="display: none; max-height: 0;">\n'
        # 递归添加子节点
        if root in self.file_structure:
            # 先分离文件夹和文件
            folders = []
            files = []
            for k, v in self.file_structure[root].items():
                if isinstance(v, dict):
                    if v['type'] == 'dir':
                        folders.append(k)
                    else:
                        files.append(k)
            # 先添加文件夹，再添加文件
            for child in sorted(folders):
                child_path = os.path.join(root, child)
                html += self._build_html_node(child_path, 1)
            for child in sorted(files):
                child_path = os.path.join(root, child)
                html += self._build_html_node(child_path, 1)
        html += f'    </ul>\n'
        html += f'  </li>\n'
        html += f'</ul>\n'
        return html

    def _build_html_node(self, node, level=1):
        """构建单个节点的HTML"""
        html = ""
        node_name = os.path.basename(node)
        node_dir = os.path.dirname(node)
        node_info = self.file_structure[node_dir][node_name]

        if node_info['type'] == 'dir':
            file_count = self.count_files_in_folder(node)
            html += f'<li class="folder-item">\n'
            html += f'  <div class="folder-header">\n'
            html += f'    <span class="folder-icon"></span>\n'
            html += f'    <span class="folder-name">{node_name} <span class="file-count">({file_count}个文件)</span></span>\n'
            html += f'    <span class="folder-size">{self.format_size(node_info['size'])}</span>\n'
            html += f'  </div>\n'
            html += f'  <ul class="folder-children" style="display: none; max-height: 0;">\n'
            # 递归添加子节点
            if node in self.file_structure:
                # 先分离文件夹和文件
                folders = []
                files = []
                for k, v in self.file_structure[node].items():
                    if isinstance(v, dict):
                        if v['type'] == 'dir':
                            folders.append(k)
                        else:
                            files.append(k)
                # 先添加文件夹，再添加文件
                for child in sorted(folders):
                    child_path = os.path.join(node, child)
                    html += self._build_html_node(child_path, level + 1)
                for child in sorted(files):
                    child_path = os.path.join(node, child)
                    html += self._build_html_node(child_path, level + 1)
            html += f'  </ul>\n'
            html += f'</li>\n'
        else:
            html += f'<li class="file-item">\n'
            html += f'  <span class="file-icon"></span>\n'
            html += f'  <span class="file-name">{node_name}</span>\n'
            html += f'  <span class="file-size">{self.format_size(node_info['size'])}</span>\n'
            html += f'</li>\n'
        return html



    def calculate_info_hash(self):
        # 计算BTIH (BitTorrent Info Hash)
        info = self.torrent_data[b'info']
        # 重新编码info字典以获取正确的哈希值
        encoded_info = bencodepy.encode(info)
        import hashlib
        info_hash = hashlib.sha1(encoded_info).hexdigest()
        return info_hash

    def generate_html(self):
        # 获取种子信息
        info = self.torrent_data[b'info']
        torrent_name = info.get(b'name', '未命名种子'.encode('utf-8')).decode('utf-8', errors='replace')
        creation_date = self.torrent_data.get(b'creation date', None)
        if creation_date:
            creation_date = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(creation_date))
        else:
            creation_date = '未知'
        comment = self.torrent_data.get(b'comment', b'').decode('utf-8', errors='replace') or 'n/a'
        created_by = self.torrent_data.get(b'created by', b'').decode('utf-8', errors='replace') or 'n/a'
        publisher = self.torrent_data.get(b'publisher', b'').decode('utf-8', errors='replace') or 'n/a'
        publisher_url = self.torrent_data.get(b'publisher-url', b'').decode('utf-8', errors='replace') or 'n/a'

        # 获取Tracker服务器地址
        announce_list = []
        if b'announce' in self.torrent_data:
            announce_list.append(self.torrent_data[b'announce'].decode('utf-8', errors='replace'))
        if b'announce-list' in self.torrent_data:
            for tier in self.torrent_data[b'announce-list']:
                for url in tier:
                    announce_list.append(url.decode('utf-8', errors='replace'))
        # 去重
        announce_list = list(set(announce_list))

        # 计算总大小
        total_size = 0
        if b'length' in info:
            total_size = info[b'length']
        elif b'files' in info:
            for file in info[b'files']:
                total_size += file[b'length']

        # 计算BTIH
        info_hash = self.calculate_info_hash()
        # 确保info_hash不为空
        if not info_hash:
            info_hash = '获取失败'

        # 构建HTML
        # 使用字符串格式化而不是f-string来避免与JavaScript大括号的冲突
        html_template = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>种子文件信息 - {torrent_name}</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background-color: #fff;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            padding: 20px;
            margin-bottom: 20px;
        }
        h1, h2 {
            color: #2c3e50;
        }
        h1 {
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }
        .info-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        .info-table th, .info-table td {
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        .info-table th {
            background-color: #f2f2f2;
            font-weight: 600;
        }
        .collapsible-header {
            background-color: #f2f2f2;
            cursor: pointer;
            padding: 10px;
            width: 100%;
            border: none;
            text-align: left;
            outline: none;
            font-size: 16px;
            transition: 0.3s;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .collapsible-header:hover {
            background-color: #e2e2e2;
        }
        .collapsible-header:after {
            content: '+';
            font-weight: bold;
            float: right;
            margin-left: 5px;
        }
        .collapsible-header.active:after {
            content: "-";
        }
        .collapsible-content {
            padding: 0 18px;
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.2s ease-out;
            background-color: #f9f9f9;
        }
        .tracker-list {
            list-style-type: none;
            padding-left: 0;
        }
        .tracker-list li {
            padding: 5px 0;
            border-bottom: 1px solid #eee;
        }
        .file-tree {
            list-style-type: none;
            padding-left: 0;
        }
        .folder-item, .file-item {
            padding: 5px 0;
            list-style-type: none;
        }
        .folder-header {
            display: flex;
            align-items: center;
            cursor: pointer;
            padding: 5px;
            border-radius: 4px;
            transition: background-color 0.2s;
        }
        .folder-header:hover {
            background-color: #f9f9f9;
        }
        .folder-icon, .file-icon {
            display: inline-block;
            width: 20px;
            height: 20px;
            margin-right: 10px;
            vertical-align: middle;
        }
        .folder-icon {
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%2350a5f1'%3E%3Cpath d='M20 6h-8l-2-2H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm0 12H4V8h16v10z'/%3E%3C/svg%3E");
            background-size: contain;
            background-repeat: no-repeat;
        }
        .file-icon {
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23a0a0a0'%3E%3Cpath d='M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z'/%3E%3C/svg%3E");
            background-size: contain;
            background-repeat: no-repeat;
        }
        .folder-name, .file-name {
            flex-grow: 1;
        }
        .folder-size, .file-size {
            color: #777;
            font-size: 0.9em;
            white-space: nowrap;
        }
        .folder-children {
            list-style-type: none;
            padding-left: 30px;
            margin-top: 5px;
            max-height: 600px;
            overflow-y: auto;
        }
        .footer {
            text-align: center;
            color: #777;
            margin-top: 30px;
            font-size: 0.9em;
            padding: 10px 0;
            background-color: #fff;
            position: relative;
            z-index: 100;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>种子文件信息</h1>
        <table class="info-table">
            <tr>
                <th>名称</th>
                <td>{torrent_name}</td>
            </tr>
            <tr>
                <th>总大小</th>
                <td>{total_size_str}</td>
            </tr>
            <tr>
                <th>创建日期</th>
                <td>{creation_date}</td>
            </tr>
            <tr>
                <th>BitTorrent Info Hash</th>
                <td>{info_hash}</td>
            </tr>
        </table>

        <button class="collapsible-header">Tracker服务器地址 ({announce_count})</button>
        <div class="collapsible-content">
            <ul class="tracker-list">
                {tracker_list_html}
            </ul>
        </div>

        <button class="collapsible-header">其他信息</button>
        <div class="collapsible-content">
            <table class="info-table">
                <tr>
                    <th>注释</th>
                    <td>{comment}</td>
                </tr>
                <tr>
                    <th>创建者</th>
                    <td>{created_by}</td>
                </tr>
                <tr>
                    <th>发布者</th>
                    <td>{publisher}</td>
                </tr>
                <tr>
                    <th>发布者网址</th>
                    <td>{publisher_url}</td>
                </tr>
            </table>
        </div>

        <h2>文件结构</h2>
        <ul class="file-tree">
            {file_structure_html}
        </ul>
    </div>
    <div class="footer">
        种子文件查看器 - 生成时间: {current_time}
    </div>

    <script>
        // 添加折叠功能
        var coll = document.getElementsByClassName("collapsible-header");
        var i;

        for (i = 0; i < coll.length; i++) {
            coll[i].addEventListener("click", function() {
                this.classList.toggle("active");
                var content = this.nextElementSibling;
                if (content.style.maxHeight) {
                    content.style.maxHeight = null;
                } else {
                    content.style.maxHeight = content.scrollHeight + "px";
                }
            });
        }

        // 添加文件夹展开/折叠功能
        document.querySelectorAll('.folder-header').forEach(header => {
            header.addEventListener('click', function() {
                const children = this.nextElementSibling;
                const isExpanded = this.classList.contains('active');
                
                // 切换active类
                this.classList.toggle('active');
                
                if (isExpanded) {
                    // 折叠逻辑
                    children.style.maxHeight = null;
                    setTimeout(() => {
                        children.style.display = 'none';
                    }, 1);
                } else {
                    // 展开逻辑
                    children.style.display = 'block';
                    // 强制重排
                    void children.offsetWidth;
                    children.style.maxHeight = children.scrollHeight + 'px';
                }
            });
        });

        // 添加文件数量样式
        const style = document.createElement('style');
        style.textContent = `
            .file-count {
                color: #777;
                font-size: 0.8em;
                font-weight: normal;
            }
        `;
        document.head.appendChild(style);
    </script>
</body>
</html>'''        # 格式化总大小
        total_size_str = self.format_size(total_size)
        # 获取当前时间
        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        # 构建文件结构HTML
        file_structure_html = self.build_html_file_structure()
        # 构建Tracker列表HTML
        tracker_list_html = ''
        for tracker in announce_list:
            tracker_list_html += f'<li>{tracker}</li>\n'
        # 填充模板
        # 转义模板中的花括号
        html_template = html_template.replace('{', '{{').replace('}', '}}')
        # 恢复需要替换的变量的花括号
        html_template = html_template.replace('{{torrent_name}}', '{torrent_name}')
        html_template = html_template.replace('{{total_size_str}}', '{total_size_str}')
        html_template = html_template.replace('{{creation_date}}', '{creation_date}')
        html_template = html_template.replace('{{info_hash}}', '{info_hash}')
        html_template = html_template.replace('{{announce_count}}', '{announce_count}')
        html_template = html_template.replace('{{tracker_list_html}}', '{tracker_list_html}')
        html_template = html_template.replace('{{comment}}', '{comment}')
        html_template = html_template.replace('{{created_by}}', '{created_by}')
        html_template = html_template.replace('{{publisher}}', '{publisher}')
        html_template = html_template.replace('{{publisher_url}}', '{publisher_url}')
        html_template = html_template.replace('{{file_structure_html}}', '{file_structure_html}')
        html_template = html_template.replace('{{current_time}}', '{current_time}')

        # 填充模板
        self.html_output = html_template.format(
            torrent_name=torrent_name,
            total_size_str=total_size_str,
            creation_date=creation_date,
            info_hash=info_hash,
            announce_count=len(announce_list),
            tracker_list_html=tracker_list_html,
            comment=comment,
            created_by=created_by,
            publisher=publisher,
            publisher_url=publisher_url,
            file_structure_html=file_structure_html,
            current_time=current_time
        )
        return True

    def save_html(self):
        # 生成HTML文件名 - 保留完整的原种子文件名（包括扩展名）
        torrent_basename = os.path.basename(self.torrent_file)
        html_file = os.path.join(os.path.dirname(self.torrent_file), f"{torrent_basename}.html")
        print(f"准备保存网页到: {html_file}")

        try:
            # 检查self.html_output是否存在且不为空
            if not hasattr(self, 'html_output') or not self.html_output:
                print("错误: html_output为空或未定义")
                return None

            with open(html_file, 'w', encoding='utf-8') as f:
                f.write(self.html_output)
            print(f"网页文件已保存到: {html_file}")
            return html_file
        except Exception as e:
            print(f"保存网页文件失败: {e}")
            return None

    def open_html(self, html_file):
        try:
            webbrowser.open('file://' + os.path.realpath(html_file))
            print("正在打开网页文件...")
            return True
        except Exception as e:
            print(f"打开网页文件失败: {e}")
            return False

    def run(self):
        if not self.wait_for_torrent_file():
            return

        if not self.parse_torrent():
            return

        if not self.build_file_structure():
            return

        if not self.generate_html():
            return

        html_file = self.save_html()
        if html_file:
            self.open_html(html_file)

if __name__ == '__main__':
    print("种子文件查看器 - 支持重复处理多个种子文件")
    print("====================================")
    print("按Ctrl+C退出程序")
    print("====================================")
    while True:
        converter = TorrentToHtml()
        converter.run()
        print("处理完成，准备处理下一个种子文件...")
        print("====================================")
        print("是否继续处理下一个种子文件? (y/n)")
        import msvcrt
        while True:
            if msvcrt.kbhit():
                choice = msvcrt.getwch().lower()
                if choice in ['y', 'n']:
                    break
        if choice == 'n':
            print("程序已退出")
            break
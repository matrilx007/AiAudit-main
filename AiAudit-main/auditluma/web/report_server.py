"""
Flask Web服务器入口文件 - 重定向到新的app.py
"""

from .app import create_app, main

# 为了向后兼容，保持原有的启动方式
if __name__ == '__main__':
    main() 
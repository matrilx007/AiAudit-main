"""
AuditLuma Web应用主文件
整合所有API模块和前端服务
"""

import os
from pathlib import Path
from flask import Flask, render_template, send_from_directory, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO
from loguru import logger

from auditluma.api import command_api, reports_api, register_socketio_events


def create_app(config=None):
    """创建Flask应用实例"""
    app = Flask(__name__)

    # 基本配置
    app.config['SECRET_KEY'] = 'auditluma-web-app'

    if config:
        app.config.update(config)

    # 启用CORS支持
    CORS(app, origins=['http://localhost:3000', 'http://localhost:5000', 'http://localhost:5173'])

    # 初始化WebSocket支持
    socketio = SocketIO(app, cors_allowed_origins=['http://localhost:3000', 'http://localhost:5000', 'http://localhost:5173'])

    # 将socketio实例存储到app中，供API使用
    app._socketio = socketio

    # 注册API蓝图
    app.register_blueprint(command_api)
    app.register_blueprint(reports_api)

    # 注册WebSocket事件
    register_socketio_events(socketio)

    # 设置模板目录（支持旧版模板）
    template_dir = os.path.join(os.path.dirname(__file__), 'templates')
    if os.path.exists(template_dir):
        app.template_folder = template_dir

    # 设置静态文件目录
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    if os.path.exists(static_dir):
        app.static_folder = static_dir

    # 路由定义
    @app.route('/')
    def index():
        """主页 - 重定向到前端应用或显示简单页面"""
        # 检查是否有前端构建文件
        frontend_build = Path(__file__).parent.parent.parent / 'web' / 'dist' / 'index.html'
        if frontend_build.exists():
            return send_from_directory(frontend_build.parent, 'index.html')

        # 否则显示简单的API信息页面
        return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>AuditLuma API Server</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; }
                .container { max-width: 800px; margin: 0 auto; }
                .api-endpoint { background: #f5f5f5; padding: 10px; margin: 10px 0; border-radius: 5px; }
                .method { font-weight: bold; color: #007bff; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>AuditLuma API Server</h1>
                <p>服务器正在运行。以下是可用的API端点：</p>

                <h2>命令执行API</h2>
                <div class="api-endpoint">
                    <span class="method">POST</span> /api/command/audit - 启动代码审计任务
                </div>
                <div class="api-endpoint">
                    <span class="method">GET</span> /api/command/tasks - 获取任务列表
                </div>
                <div class="api-endpoint">
                    <span class="method">GET</span> /api/command/tasks/{task_id} - 获取任务状态
                </div>
                <div class="api-endpoint">
                    <span class="method">GET</span> /api/command/tasks/{task_id}/logs - 获取任务日志
                </div>

                <h2>报告API</h2>
                <div class="api-endpoint">
                    <span class="method">GET</span> /api/reports/history - 获取历史数据
                </div>
                <div class="api-endpoint">
                    <span class="method">GET</span> /api/reports/analysis-data/{filename} - 获取分析详情
                </div>
                <div class="api-endpoint">
                    <span class="method">POST</span> /api/reports/generate-report - 生成报告
                </div>

                <h2>测试页面</h2>
                <div class="api-endpoint">
                    <a href="/command-test">命令执行测试页面</a>
                </div>

                <h2>WebSocket</h2>
                <p>WebSocket端点：ws://localhost:5000 - 实时日志和状态更新</p>
            </div>
        </body>
        </html>
        """)

    @app.route('/command-test')
    def command_test():
        """命令执行测试页面"""
        template_path = os.path.join(os.path.dirname(__file__), 'templates', 'command_test.html')
        if os.path.exists(template_path):
            return render_template('command_test.html')
        else:
            return "测试页面未找到", 404

    @app.route('/health')
    def health_check():
        """健康检查端点"""
        return jsonify({
            "status": "healthy",
            "service": "auditluma-api",
            "version": "2.0.0"
        })

    # 静态文件服务（用于前端构建文件）
    @app.route('/static/<path:filename>')
    def serve_static(filename):
        """服务静态文件"""
        frontend_static = Path(__file__).parent.parent.parent / 'web' / 'dist'
        if frontend_static.exists():
            return send_from_directory(frontend_static, filename)
        return "File not found", 404

    return app, socketio


def render_template_string(template_string, **context):
    """简单的模板渲染函数"""
    from flask import render_template_string as flask_render
    return flask_render(template_string, **context)


def main():
    """主函数 - 启动Web服务器"""
    print("=" * 60)
    print("AuditLuma Web API Server 启动中...")
    print("=" * 60)
    print("功能说明:")
    print("- 命令执行API：/api/command/")
    print("- 报告管理API：/api/reports/")
    print("- WebSocket支持：ws://localhost:5000")
    print("- 健康检查：/health")
    print("- API文档：http://localhost:5000")
    print("=" * 60)

    # 创建应用和socketio实例
    app, socketio = create_app()

    # 启动服务器
    try:
        socketio.run(app, debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        print("\n服务器已停止")
    except Exception as e:
        logger.error(f"服务器启动失败: {e}")


if __name__ == '__main__':
    main()
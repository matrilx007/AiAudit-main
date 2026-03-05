"""
WebSocket支持 - 实时任务状态推送和系统事件通知
"""

import json
import asyncio
from typing import Dict, List, Set
from datetime import datetime

from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger

from .api_server import app

# WebSocket连接管理
class ConnectionManager:
    """WebSocket连接管理器"""

    def __init__(self):
        # 任务订阅连接 {task_id: [websockets]}
        self.task_connections: Dict[str, List[WebSocket]] = {}
        # 系统事件连接
        self.system_connections: Set[WebSocket] = set()
        # 所有活跃连接
        self.active_connections: Set[WebSocket] = set()

    async def connect_task(self, websocket: WebSocket, task_id: str):
        """连接到特定任务的更新推送"""
        await websocket.accept()

        if task_id not in self.task_connections:
            self.task_connections[task_id] = []

        self.task_connections[task_id].append(websocket)
        self.active_connections.add(websocket)

        logger.info(f"WebSocket连接已建立，订阅任务: {task_id}")

        # 发送欢迎消息
        await self.send_to_task(task_id, {
            "type": "connection_established",
            "task_id": task_id,
            "message": "已连接到任务更新推送",
            "timestamp": datetime.now().isoformat()
        })

    async def connect_system(self, websocket: WebSocket):
        """连接到系统事件推送"""
        await websocket.accept()

        self.system_connections.add(websocket)
        self.active_connections.add(websocket)

        logger.info("WebSocket连接已建立，订阅系统事件")

        # 发送欢迎消息
        await self.send_to_system({
            "type": "connection_established",
            "message": "已连接到系统事件推送",
            "timestamp": datetime.now().isoformat()
        })

    async def disconnect(self, websocket: WebSocket):
        """断开连接"""
        # 从任务连接中移除
        for task_id, connections in self.task_connections.items():
            if websocket in connections:
                connections.remove(websocket)
                if not connections:
                    del self.task_connections[task_id]
                logger.info(f"WebSocket连接已断开，取消订阅任务: {task_id}")

        # 从系统连接中移除
        if websocket in self.system_connections:
            self.system_connections.remove(websocket)
            logger.info("WebSocket连接已断开，取消订阅系统事件")

        # 从活跃连接中移除
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def send_to_task(self, task_id: str, message: dict):
        """向特定任务的订阅者发送消息"""
        if task_id not in self.task_connections:
            return

        disconnected = []
        for websocket in self.task_connections[task_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.warning(f"发送WebSocket消息失败: {e}")
                disconnected.append(websocket)

        # 清理断开的连接
        for ws in disconnected:
            await self.disconnect(ws)

    async def send_to_system(self, message: dict):
        """向系统事件订阅者发送消息"""
        disconnected = []
        for websocket in self.system_connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.warning(f"发送系统WebSocket消息失败: {e}")
                disconnected.append(websocket)

        # 清理断开的连接
        for ws in disconnected:
            await self.disconnect(ws)

    async def broadcast_to_all(self, message: dict):
        """向所有连接广播消息"""
        disconnected = []
        for websocket in self.active_connections:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.warning(f"广播WebSocket消息失败: {e}")
                disconnected.append(websocket)

        # 清理断开的连接
        for ws in disconnected:
            await self.disconnect(ws)

    def get_connection_stats(self) -> dict:
        """获取连接统计信息"""
        return {
            "total_connections": len(self.active_connections),
            "task_subscriptions": len(self.task_connections),
            "system_subscriptions": len(self.system_connections),
            "task_details": {
                task_id: len(connections)
                for task_id, connections in self.task_connections.items()
            }
        }

# 全局连接管理器
connection_manager = ConnectionManager()

# WebSocket端点
@app.websocket("/ws/tasks/{task_id}")
async def websocket_task_endpoint(websocket: WebSocket, task_id: str):
    """任务状态更新WebSocket端点"""
    await connection_manager.connect_task(websocket, task_id)

    try:
        while True:
            # 等待客户端消息（心跳包等）
            try:
                data = await websocket.receive_text()
                message = json.loads(data)

                # 处理心跳包
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })

                # 处理客户端请求任务状态
                elif message.get("type") == "request_status":
                    from .api_server import running_tasks, task_results

                    if task_id in running_tasks:
                        task = running_tasks[task_id]
                        status_message = {
                            "type": "status_response",
                            "task_id": task_id,
                            "status": task.status,
                            "progress": 50 if task.status == "running" else 100,
                            "started_at": task.started_at.isoformat(),
                            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                            "timestamp": datetime.now().isoformat()
                        }

                        # 如果任务完成，添加结果摘要
                        if task.status == "completed" and task_id in task_results:
                            result_data = task_results[task_id]
                            vulnerabilities = result_data["result"].get("vulnerabilities", [])
                            status_message["result_summary"] = {
                                "vulnerabilities_count": len(vulnerabilities),
                                "project_name": result_data.get("project_name", "Unknown")
                            }

                        await websocket.send_json(status_message)
                    else:
                        await websocket.send_json({
                            "type": "error",
                            "message": f"任务不存在: {task_id}",
                            "timestamp": datetime.now().isoformat()
                        })

            except asyncio.TimeoutError:
                # 超时，发送心跳
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": datetime.now().isoformat()
                })

    except WebSocketDisconnect:
        await connection_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket任务端点错误: {e}")
        await connection_manager.disconnect(websocket)

@app.websocket("/ws/events")
async def websocket_system_endpoint(websocket: WebSocket):
    """系统事件WebSocket端点"""
    await connection_manager.connect_system(websocket)

    try:
        while True:
            # 等待客户端消息
            try:
                data = await websocket.receive_text()
                message = json.loads(data)

                # 处理心跳包
                if message.get("type") == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.now().isoformat()
                    })

                # 处理客户端请求系统状态
                elif message.get("type") == "request_system_status":
                    from .api_server import running_tasks

                    system_status = {
                        "type": "system_status",
                        "active_tasks": len([t for t in running_tasks.values() if t.status == "running"]),
                        "total_tasks": len(running_tasks),
                        "system_health": "healthy",
                        "timestamp": datetime.now().isoformat()
                    }

                    await websocket.send_json(system_status)

            except asyncio.TimeoutError:
                # 发送心跳
                await websocket.send_json({
                    "type": "heartbeat",
                    "timestamp": datetime.now().isoformat()
                })

    except WebSocketDisconnect:
        await connection_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket系统端点错误: {e}")
        await connection_manager.disconnect(websocket)

@app.websocket("/ws/admin")
async def websocket_admin_endpoint(websocket: WebSocket):
    """管理员WebSocket端点，用于监控所有连接和系统状态"""
    await websocket.accept()

    try:
        while True:
            # 定期发送连接统计
            stats = connection_manager.get_connection_stats()

            admin_message = {
                "type": "admin_stats",
                "connection_stats": stats,
                "timestamp": datetime.now().isoformat()
            }

            await websocket.send_json(admin_message)

            # 等待5秒后发送下一次统计
            await asyncio.sleep(5)

    except WebSocketDisconnect:
        logger.info("管理员WebSocket连接断开")
    except Exception as e:
        logger.error(f"管理员WebSocket端点错误: {e}")

# 任务状态广播函数
async def broadcast_task_update(task_id: str, update_data: dict):
    """广播任务状态更新（从主API服务器调用）"""
    message = {
        "type": "task_update",
        "task_id": task_id,
        **update_data,
        "timestamp": datetime.now().isoformat()
    }

    await connection_manager.send_to_task(task_id, message)

    # 同时向系统事件订阅者发送
    system_message = {
        "type": "task_event",
        "event": "task_update",
        "task_id": task_id,
        "data": update_data,
        "timestamp": datetime.now().isoformat()
    }

    await connection_manager.send_to_system(system_message)

# 系统事件广播函数
async def broadcast_system_event(event_type: str, event_data: dict):
    """广播系统事件"""
    message = {
        "type": "system_event",
        "event": event_type,
        "data": event_data,
        "timestamp": datetime.now().isoformat()
    }

    await connection_manager.send_to_system(message)

# 任务生命周期事件处理
async def on_task_started(task_id: str, project_name: str):
    """任务启动事件"""
    await broadcast_task_update(task_id, {
        "status": "running",
        "progress": 0,
        "current_step": "初始化",
        "project_name": project_name
    })

    await broadcast_system_event("task_started", {
        "task_id": task_id,
        "project_name": project_name
    })

async def on_task_progress(task_id: str, progress: int, current_step: str):
    """任务进度更新事件"""
    await broadcast_task_update(task_id, {
        "status": "running",
        "progress": progress,
        "current_step": current_step
    })

async def on_task_completed(task_id: str, result_summary: dict):
    """任务完成事件"""
    await broadcast_task_update(task_id, {
        "status": "completed",
        "progress": 100,
        "current_step": "已完成",
        "result_summary": result_summary
    })

    await broadcast_system_event("task_completed", {
        "task_id": task_id,
        **result_summary
    })

async def on_task_failed(task_id: str, error_message: str):
    """任务失败事件"""
    await broadcast_task_update(task_id, {
        "status": "failed",
        "error": error_message
    })

    await broadcast_system_event("task_failed", {
        "task_id": task_id,
        "error": error_message
    })

# WebSocket状态查询端点
@app.get("/api/v1/websocket/stats")
async def get_websocket_stats():
    """获取WebSocket连接统计"""
    try:
        stats = connection_manager.get_connection_stats()

        return {
            "success": True,
            "data": stats,
            "message": "WebSocket统计获取成功",
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取WebSocket统计失败: {e}")
        return {
            "success": False,
            "error": {"code": "WEBSOCKET_STATS_FAILED", "message": str(e)},
            "timestamp": datetime.now().isoformat()
        }

# 修改原API服务器中的广播函数调用
# 在api_server.py中更新run_analysis_task函数
async def enhanced_run_analysis_task(task_id: str, analysis_params: Dict[str, Any], project_name: str):
    """增强的分析任务执行函数，包含WebSocket更新"""
    try:
        logger.info(f"开始执行分析任务: {task_id}")

        # 发送任务启动事件
        await on_task_started(task_id, project_name)

        # 更新任务状态 - 初始化
        from .api_server import running_tasks
        if task_id in running_tasks:
            running_tasks[task_id].status = "running"
            await on_task_progress(task_id, 10, "初始化分析器")

        # 文件扫描阶段
        await asyncio.sleep(1)  # 模拟处理时间
        await on_task_progress(task_id, 25, "扫描代码文件")

        # 代码解析阶段
        await asyncio.sleep(1)
        await on_task_progress(task_id, 40, "解析代码结构")

        # 安全分析阶段
        await asyncio.sleep(2)
        await on_task_progress(task_id, 70, "执行安全分析")

        # 执行实际的分析
        from auditluma import main as audit_main
        result = await audit_main.run_analysis(**analysis_params)

        # 生成报告阶段
        await on_task_progress(task_id, 90, "生成分析报告")

        # 保存分析结果
        data_path = audit_main.save_analysis_data(result)

        # 更新任务状态为完成
        if task_id in running_tasks:
            running_tasks[task_id].status = "completed"
            running_tasks[task_id].completed_at = datetime.now()

            # 存储结果
            from .api_server import task_results
            task_results[task_id] = {
                "result": result,
                "data_path": data_path,
                "project_name": project_name
            }

            # 准备结果摘要
            vulnerabilities = result.get("vulnerabilities", [])
            result_summary = {
                "project_name": project_name,
                "vulnerabilities_count": len(vulnerabilities),
                "scanned_files": result.get("scan_info", {}).get("scanned_files", 0),
                "scan_duration": result.get("scan_info", {}).get("scan_duration", "N/A")
            }

            await on_task_completed(task_id, result_summary)

        logger.info(f"分析任务完成: {task_id}")

    except Exception as e:
        logger.error(f"分析任务执行失败 {task_id}: {e}")

        # 更新任务状态为失败
        if task_id in running_tasks:
            running_tasks[task_id].status = "failed"
            running_tasks[task_id].error = str(e)
            running_tasks[task_id].completed_at = datetime.now()

            await on_task_failed(task_id, str(e))

# 导出WebSocket功能供其他模块使用
__all__ = [
    'connection_manager',
    'broadcast_task_update',
    'broadcast_system_event',
    'on_task_started',
    'on_task_progress',
    'on_task_completed',
    'on_task_failed',
    'enhanced_run_analysis_task'
]
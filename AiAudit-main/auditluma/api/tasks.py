"""
任务管理模块 - 处理任务状态、日志和生命周期管理
"""

import asyncio
import json
import logging
import os
import sys
import time
import uuid
import threading
import queue
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum

from loguru import logger
from flask_socketio import SocketIO


class TaskStatus(Enum):
    """任务状态枚举"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskInfo:
    """任务信息数据类"""
    task_id: str
    status: TaskStatus
    command: str
    args: Dict[str, Any]
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: float = 0.0
    message: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式，用于API响应"""
        return {
            "task_id": self.task_id,
            "status": self.status.value,
            "command": self.command,
            "args": self.args,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "progress": self.progress,
            "message": self.message,
            "result": self.result,
            "error": self.error
        }


class TaskManager:
    """任务管理器"""

    def __init__(self):
        self.tasks: Dict[str, TaskInfo] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        self.task_logs: Dict[str, List[str]] = {}
        self._lock = threading.Lock()

        # 确保任务存储目录存在
        self.tasks_dir = Path("tasks")
        self.details_dir = self.tasks_dir / "details"
        self.logs_dir = self.tasks_dir / "logs"

        for dir_path in [self.tasks_dir, self.details_dir, self.logs_dir]:
            dir_path.mkdir(exist_ok=True)

        # 启动时加载已存在的任务
        self._load_existing_tasks()

    def _load_existing_tasks(self):
        """启动时加载已存在的任务文件"""
        try:
            for task_file in self.details_dir.glob("*.json"):
                with open(task_file, 'r', encoding='utf-8') as f:
                    task_data = json.load(f)

                # 重建TaskInfo对象
                task_info = TaskInfo(
                    task_id=task_data['task_id'],
                    status=TaskStatus(task_data['status']),
                    command=task_data['command'],
                    args=task_data['args'],
                    created_at=datetime.fromisoformat(task_data['created_at']),
                    started_at=datetime.fromisoformat(task_data['started_at']) if task_data.get('started_at') else None,
                    completed_at=datetime.fromisoformat(task_data['completed_at']) if task_data.get('completed_at') else None,
                    progress=task_data.get('progress', 0.0),
                    message=task_data.get('message', ''),
                    result=task_data.get('result'),
                    error=task_data.get('error')
                )

                self.tasks[task_info.task_id] = task_info

                # 加载对应的日志文件
                log_file = self.logs_dir / f"{task_info.task_id}.log"
                if log_file.exists():
                    with open(log_file, 'r', encoding='utf-8') as f:
                        self.task_logs[task_info.task_id] = [line.strip() for line in f.readlines()]
                else:
                    self.task_logs[task_info.task_id] = []

            logger.info(f"加载了 {len(self.tasks)} 个已存在的任务")
        except Exception as e:
            logger.error(f"加载任务文件时出错: {e}")

    def _save_task_to_file(self, task_info: TaskInfo):
        """保存任务信息到文件"""
        try:
            task_file = self.details_dir / f"{task_info.task_id}.json"
            task_data = task_info.to_dict()

            with open(task_file, 'w', encoding='utf-8') as f:
                json.dump(task_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"保存任务文件失败: {e}")

    def _save_task_logs_to_file(self, task_id: str):
        """保存任务日志到文件"""
        try:
            if task_id in self.task_logs:
                log_file = self.logs_dir / f"{task_id}.log"
                with open(log_file, 'w', encoding='utf-8') as f:
                    for log_line in self.task_logs[task_id]:
                        f.write(f"{log_line}\n")
        except Exception as e:
            logger.error(f"保存任务日志失败: {e}")

    def create_task(self, command: str, args: Dict[str, Any]) -> str:
        """创建新任务"""
        task_id = str(uuid.uuid4())
        task_info = TaskInfo(
            task_id=task_id,
            status=TaskStatus.PENDING,
            command=command,
            args=args,
            created_at=datetime.now()
        )

        with self._lock:
            self.tasks[task_id] = task_info
            self.task_logs[task_id] = []

        # 保存到文件
        self._save_task_to_file(task_info)
        logger.info(f"创建任务: {task_id}, 命令: {command}")
        return task_id

    def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""
        return self.tasks.get(task_id)

    def update_task_status(self, task_id: str, status: TaskStatus,
                          message: str = "", progress: float = None):
        """更新任务状态"""
        with self._lock:
            if task_id in self.tasks:
                task = self.tasks[task_id]
                task.status = status
                task.message = message
                if progress is not None:
                    task.progress = progress

                # 更新时间戳
                if status == TaskStatus.RUNNING and not task.started_at:
                    task.started_at = datetime.now()
                elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                    task.completed_at = datetime.now()

                # 保存更新到文件
                self._save_task_to_file(task)

    def add_task_log(self, task_id: str, log_line: str):
        """添加任务日志"""
        with self._lock:
            if task_id in self.task_logs:
                self.task_logs[task_id].append(log_line)
                # 限制日志条数，避免内存过大
                if len(self.task_logs[task_id]) > 1000:
                    self.task_logs[task_id] = self.task_logs[task_id][-800:]

        # 实时保存日志到文件（异步执行避免阻塞）
        threading.Thread(target=self._save_task_logs_to_file, args=(task_id,), daemon=True).start()

    def get_task_logs(self, task_id: str, since_line: int = 0) -> List[str]:
        """获取任务日志"""
        with self._lock:
            logs = self.task_logs.get(task_id, [])
            return logs[since_line:] if since_line < len(logs) else []

    def get_all_tasks(self) -> List[TaskInfo]:
        """获取所有任务"""
        with self._lock:
            return list(self.tasks.values())

    def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        with self._lock:
            if task_id in self.running_tasks:
                asyncio_task = self.running_tasks[task_id]
                asyncio_task.cancel()
                del self.running_tasks[task_id]
                self.update_task_status(task_id, TaskStatus.CANCELLED, "任务已取消")
                return True
            return False

    def get_task_result_filename(self, task_id: str) -> Optional[str]:
        """获取任务生成的结果文件名"""
        task = self.get_task(task_id)
        if task and task.result and task.status == TaskStatus.COMPLETED:
            return task.result.get('data_file')
        return None


class LogCapture:
    """日志捕获器，用于捕获任务执行过程中的日志"""

    def __init__(self, task_id: str, task_manager: TaskManager, socketio: Optional[SocketIO] = None):
        self.task_id = task_id
        self.task_manager = task_manager
        self.socketio = socketio
        self.log_queue = queue.Queue()
        self._original_handlers = []
        self._setup_logger_capture()

    def _setup_logger_capture(self):
        """设置loguru日志捕获"""
        # 添加自定义处理器来捕获日志
        def log_handler(record):
            try:
                message = record["message"]
                level = record["level"].name
                timestamp = record["time"].strftime("%H:%M:%S")

                formatted_message = f"[{timestamp}] [{level}] {message}"

                # 添加到任务日志
                self.task_manager.add_task_log(self.task_id, formatted_message)

                # 通过WebSocket实时发送（安全方式）
                if self.socketio:
                    try:
                        self.socketio.emit('task_log', {
                            'task_id': self.task_id,
                            'log': formatted_message,
                            'level': level.lower(),
                            'timestamp': timestamp
                        })
                    except Exception as e:
                        # 如果WebSocket发送失败，不影响主流程
                        pass
            except Exception as e:
                # 避免日志处理中的错误影响主流程
                pass

        # 添加处理器ID，用于后续移除
        handler_id = logger.add(log_handler, level="DEBUG")
        self._original_handlers.append(handler_id)

    def write(self, message: str):
        """写入日志消息"""
        if message.strip():
            timestamp = datetime.now().strftime("%H:%M:%S")
            log_line = f"[{timestamp}] {message.strip()}"

            # 添加到任务日志
            self.task_manager.add_task_log(self.task_id, log_line)

            # 通过WebSocket实时发送（安全方式）
            if self.socketio:
                try:
                    self.socketio.emit('task_log', {
                        'task_id': self.task_id,
                        'log': log_line,
                        'level': 'info',
                        'timestamp': timestamp
                    })
                except Exception as e:
                    # 如果WebSocket发送失败，只记录到控制台，不影响主流程
                    print(f"WebSocket发送失败: {e}")

    def cleanup(self):
        """清理日志处理器"""
        for handler_id in self._original_handlers:
            try:
                logger.remove(handler_id)
            except:
                pass

    def flush(self):
        """刷新缓冲区"""
        pass


# 全局任务管理器实例
task_manager = TaskManager()


def register_socketio_events(socketio: SocketIO):
    """注册WebSocket事件处理器"""

    @socketio.on('join_task')
    def on_join_task(data):
        """客户端加入任务监听"""
        task_id = data.get('task_id')
        if task_id:
            logger.info(f"客户端加入任务监听: {task_id}")
            # 可以加入特定的房间来接收任务更新
            # join_room(task_id)

    @socketio.on('disconnect')
    def on_disconnect():
        """客户端断开连接"""
        logger.info("客户端断开WebSocket连接")
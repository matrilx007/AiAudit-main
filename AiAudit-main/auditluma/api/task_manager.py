"""
任务管理系统 - 集成Celery实现后台任务处理
"""

import os
import uuid
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, List
from pathlib import Path

from celery import Celery
from celery.result import AsyncResult
from loguru import logger

from .database import get_database_manager, TaskCreate
from .websocket import (
    on_task_started, on_task_progress, on_task_completed, on_task_failed
)

# Celery配置
REDIS_URL = os.getenv('AUDITLUMA_REDIS_URL', 'redis://localhost:6379/0')
BROKER_URL = os.getenv('AUDITLUMA_BROKER_URL', REDIS_URL)

# 创建Celery应用
celery_app = Celery(
    'auditluma_tasks',
    broker=BROKER_URL,
    backend=REDIS_URL,
    include=['auditluma.api.tasks']
)

# Celery配置
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟超时
    task_soft_time_limit=25 * 60,  # 25分钟软超时
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=50,
    result_expires=3600,  # 结果保存1小时
)

class TaskManager:
    """任务管理器"""

    def __init__(self):
        self.db_manager = get_database_manager()
        self.active_tasks: Dict[str, AsyncResult] = {}

    async def create_analysis_task(
        self,
        project_path: str,
        project_name: str,
        options: Dict[str, Any] = None,
        filters: Dict[str, Any] = None
    ) -> str:
        """创建分析任务"""
        try:
            # 验证项目路径
            if not Path(project_path).exists():
                raise ValueError(f"项目路径不存在: {project_path}")

            # 创建任务记录
            task_data = TaskCreate(
                project_name=project_name,
                project_path=project_path,
                options=options or {},
                filters=filters or {}
            )

            db_task = self.db_manager.create_task(task_data)
            task_id = db_task.task_id

            # 准备分析参数
            analysis_params = {
                "target_dir": project_path,
                "output_dir": "./reports",
                "workers": options.get("workers", 10),
                "skip_deps": options.get("skip_deps", False),
                "skip_remediation": options.get("skip_remediation", False),
                "skip_cross_file": options.get("skip_cross_file", False),
                "enhanced_analysis": options.get("enhanced_analysis", False),
                "architecture_mode": options.get("architecture", "auto"),
                "enable_performance_comparison": options.get("enable_performance_comparison", False),
                "dry_run": options.get("dry_run", False)
            }

            # 提交Celery任务
            celery_result = run_code_analysis.delay(
                task_id=task_id,
                project_name=project_name,
                analysis_params=analysis_params
            )

            # 保存Celery任务引用
            self.active_tasks[task_id] = celery_result

            # 更新数据库状态
            self.db_manager.update_task_status(task_id, "running")

            logger.info(f"分析任务已创建并提交: {task_id}")
            return task_id

        except Exception as e:
            logger.error(f"创建分析任务失败: {e}")
            if 'task_id' in locals():
                self.db_manager.update_task_status(task_id, "failed", error_message=str(e))
            raise

    async def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """获取任务状态"""
        try:
            # 从数据库获取任务信息
            db_task = self.db_manager.get_task(task_id)
            if not db_task:
                raise ValueError(f"任务不存在: {task_id}")

            # 从Celery获取实时状态
            celery_result = None
            if task_id in self.active_tasks:
                celery_result = self.active_tasks[task_id]
            else:
                # 尝试重新连接Celery任务
                # 这里需要实现从数据库获取Celery任务ID的逻辑
                pass

            # 构建状态响应
            status_data = {
                "task_id": task_id,
                "status": db_task.status,
                "project_name": db_task.project_name,
                "created_at": db_task.created_at.isoformat(),
                "started_at": db_task.started_at.isoformat() if db_task.started_at else None,
                "completed_at": db_task.completed_at.isoformat() if db_task.completed_at else None,
                "progress": db_task.progress,
                "current_step": db_task.current_step,
                "error_message": db_task.error_message,
                "duration_seconds": db_task.duration_seconds,
                "vulnerabilities_count": db_task.vulnerabilities_count,
                "scanned_files": db_task.scanned_files,
                "scanned_lines": db_task.scanned_lines
            }

            # 如果有Celery结果，添加实时信息
            if celery_result:
                try:
                    celery_info = celery_result.info
                    if isinstance(celery_info, dict):
                        status_data.update({
                            "celery_status": celery_result.status,
                            "celery_info": celery_info
                        })
                except Exception:
                    pass

            return status_data

        except Exception as e:
            logger.error(f"获取任务状态失败: {e}")
            raise

    async def cancel_task(self, task_id: str) -> bool:
        """取消任务"""
        try:
            # 撤销Celery任务
            if task_id in self.active_tasks:
                celery_result = self.active_tasks[task_id]
                celery_result.revoke(terminate=True)
                del self.active_tasks[task_id]

            # 更新数据库状态
            success = self.db_manager.update_task_status(
                task_id, "cancelled",
                completed_at=datetime.utcnow()
            )

            if success:
                logger.info(f"任务已取消: {task_id}")
                await on_task_failed(task_id, "任务被用户取消")

            return success

        except Exception as e:
            logger.error(f"取消任务失败: {e}")
            return False

    async def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        try:
            # 先取消任务（如果正在运行）
            await self.cancel_task(task_id)

            # 从数据库删除
            success = self.db_manager.delete_task(task_id)

            if success:
                logger.info(f"任务已删除: {task_id}")

            return success

        except Exception as e:
            logger.error(f"删除任务失败: {e}")
            return False

    async def get_task_list(
        self,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """获取任务列表"""
        try:
            db_tasks = self.db_manager.get_tasks(status, limit, offset)

            tasks_data = []
            for db_task in db_tasks:
                task_data = {
                    "task_id": db_task.task_id,
                    "project_name": db_task.project_name,
                    "status": db_task.status,
                    "created_at": db_task.created_at.isoformat(),
                    "completed_at": db_task.completed_at.isoformat() if db_task.completed_at else None,
                    "duration_seconds": db_task.duration_seconds,
                    "vulnerabilities_count": db_task.vulnerabilities_count,
                    "scanned_files": db_task.scanned_files,
                    "progress": db_task.progress
                }
                tasks_data.append(task_data)

            return tasks_data

        except Exception as e:
            logger.error(f"获取任务列表失败: {e}")
            raise

    async def cleanup_old_tasks(self, days: int = 7) -> int:
        """清理旧任务"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)

            # 获取旧任务
            all_tasks = self.db_manager.get_tasks(limit=1000)
            old_tasks = [
                task for task in all_tasks
                if task.completed_at and task.completed_at < cutoff_date
            ]

            cleaned_count = 0
            for task in old_tasks:
                if self.db_manager.delete_task(task.task_id):
                    cleaned_count += 1

            logger.info(f"清理了 {cleaned_count} 个旧任务")
            return cleaned_count

        except Exception as e:
            logger.error(f"清理旧任务失败: {e}")
            return 0

# 全局任务管理器实例
task_manager = TaskManager()

# Celery任务定义
@celery_app.task(bind=True, name='auditluma.run_code_analysis')
def run_code_analysis(self, task_id: str, project_name: str, analysis_params: Dict[str, Any]):
    """Celery任务：运行代码分析"""
    try:
        logger.info(f"开始执行Celery分析任务: {task_id}")

        # 更新任务状态为运行中
        db_manager = get_database_manager()
        db_manager.update_task_status(
            task_id, "running",
            started_at=datetime.utcnow(),
            progress=0,
            current_step="初始化分析器"
        )

        # 发送WebSocket事件（需要在事件循环中运行）
        asyncio.run(on_task_started(task_id, project_name))

        # 更新进度 - 文件扫描
        self.update_state(
            state='PROGRESS',
            meta={'current_step': '扫描代码文件', 'progress': 25}
        )
        db_manager.update_task_status(task_id, "running", progress=25, current_step="扫描代码文件")
        asyncio.run(on_task_progress(task_id, 25, "扫描代码文件"))

        # 更新进度 - 代码解析
        self.update_state(
            state='PROGRESS',
            meta={'current_step': '解析代码结构', 'progress': 40}
        )
        db_manager.update_task_status(task_id, "running", progress=40, current_step="解析代码结构")
        asyncio.run(on_task_progress(task_id, 40, "解析代码结构"))

        # 执行实际的分析
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

        from auditluma import main as audit_main

        # 更新进度 - 安全分析
        self.update_state(
            state='PROGRESS',
            meta={'current_step': '执行安全分析', 'progress': 70}
        )
        db_manager.update_task_status(task_id, "running", progress=70, current_step="执行安全分析")
        asyncio.run(on_task_progress(task_id, 70, "执行安全分析"))

        # 运行分析（这里需要同步执行）
        result = asyncio.run(audit_main.run_analysis(**analysis_params))

        # 更新进度 - 生成报告
        self.update_state(
            state='PROGRESS',
            meta={'current_step': '生成分析报告', 'progress': 90}
        )
        db_manager.update_task_status(task_id, "running", progress=90, current_step="生成分析报告")
        asyncio.run(on_task_progress(task_id, 90, "生成分析报告"))

        # 保存分析结果
        data_path = audit_main.save_analysis_data(result)

        # 提取结果统计
        vulnerabilities = result.get("vulnerabilities", [])
        scan_info = result.get("scan_info", {})

        # 保存漏洞到数据库
        vulnerabilities_data = []
        for vuln in vulnerabilities:
            vuln_dict = {
                "id": getattr(vuln, 'id', str(uuid.uuid4())),
                "type": getattr(vuln, 'vulnerability_type', "Unknown"),
                "severity": str(getattr(vuln, 'severity', 'medium')),
                "confidence": float(getattr(vuln, 'confidence', 1.0)),
                "file_path": str(getattr(vuln, 'file_path', 'unknown')),
                "line_start": int(getattr(vuln, 'start_line', 1)),
                "line_end": int(getattr(vuln, 'end_line', 1)),
                "description": str(getattr(vuln, 'description', '')),
                "recommendation": getattr(vuln, 'recommendation', ''),
                "snippet": getattr(vuln, 'snippet', ''),
                "cvss4_score": float(getattr(vuln, 'cvss4_score', 0)) if getattr(vuln, 'cvss4_score') else None,
                "cvss4_vector": getattr(vuln, 'cvss4_vector', ''),
                "cvss4_severity": getattr(vuln, 'cvss4_severity', ''),
                "metadata": getattr(vuln, 'metadata', {})
            }
            vulnerabilities_data.append(vuln_dict)

        db_manager.save_vulnerabilities(task_id, vulnerabilities_data)

        # 更新任务状态为完成
        db_manager.update_task_status(
            task_id, "completed",
            completed_at=datetime.utcnow(),
            progress=100,
            current_step="分析完成",
            vulnerabilities_count=len(vulnerabilities),
            scanned_files=scan_info.get("scanned_files", 0),
            scanned_lines=scan_info.get("scanned_lines", 0),
            result_data_path=data_path
        )

        # 准备结果摘要
        result_summary = {
            "project_name": project_name,
            "vulnerabilities_count": len(vulnerabilities),
            "scanned_files": scan_info.get("scanned_files", 0),
            "scanned_lines": scan_info.get("scanned_lines", 0),
            "scan_duration": scan_info.get("scan_duration", "N/A"),
            "architecture": scan_info.get("actual_architecture", "unknown")
        }

        # 发送完成事件
        asyncio.run(on_task_completed(task_id, result_summary))

        logger.info(f"Celery分析任务完成: {task_id}")

        return {
            "task_id": task_id,
            "status": "completed",
            "result_summary": result_summary,
            "data_path": data_path
        }

    except Exception as e:
        logger.error(f"Celery分析任务失败 {task_id}: {e}")

        # 更新数据库状态
        db_manager = get_database_manager()
        db_manager.update_task_status(
            task_id, "failed",
            completed_at=datetime.utcnow(),
            error_message=str(e)
        )

        # 发送失败事件
        asyncio.run(on_task_failed(task_id, str(e)))

        # 重新抛出异常，让Celery知道任务失败
        raise

@celery_app.task(name='auditluma.cleanup_old_tasks')
def cleanup_old_tasks_periodic():
    """定期清理旧任务的Celery任务"""
    try:
        cleaned_count = asyncio.run(task_manager.cleanup_old_tasks(days=7))
        logger.info(f"定期清理完成，清理了 {cleaned_count} 个旧任务")
        return cleaned_count
    except Exception as e:
        logger.error(f"定期清理任务失败: {e}")
        raise

@celery_app.task(name='auditluma.health_check')
def health_check_task():
    """健康检查任务"""
    try:
        # 检查数据库连接
        db_manager = get_database_manager()
        test_tasks = db_manager.get_tasks(limit=1)

        # 检查文件系统
        reports_dir = Path("./reports")
        history_dir = Path("./history")

        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "database": "healthy",
            "file_system": {
                "reports_dir": reports_dir.exists(),
                "history_dir": history_dir.exists()
            },
            "task_count": len(test_tasks)
        }

        return health_data

    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        raise

# Celery周期性任务配置
from celery.schedules import crontab

celery_app.conf.beat_schedule = {
    'cleanup-old-tasks': {
        'task': 'auditluma.cleanup_old_tasks',
        'schedule': crontab(hour=2, minute=0),  # 每天凌晨2点执行
    },
    'health-check': {
        'task': 'auditluma.health_check',
        'schedule': 300.0,  # 每5分钟执行一次
    },
}

# 获取任务管理器实例的函数
def get_task_manager() -> TaskManager:
    """获取任务管理器实例"""
    return task_manager

# 启动Celery worker的命令行工具
def start_celery_worker():
    """启动Celery worker"""
    celery_app.start(['worker', '--loglevel=info', '--concurrency=4'])

def start_celery_beat():
    """启动Celery beat调度器"""
    celery_app.start(['beat', '--loglevel=info'])

# 导出
__all__ = [
    'task_manager',
    'celery_app',
    'get_task_manager',
    'run_code_analysis',
    'cleanup_old_tasks_periodic',
    'health_check_task',
    'start_celery_worker',
    'start_celery_beat'
]
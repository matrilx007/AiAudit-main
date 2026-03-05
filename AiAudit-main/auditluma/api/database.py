"""
数据模型和数据库管理
支持SQLite数据库存储任务状态、历史记录等
"""

import os
import json
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path
from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text, Boolean, Float, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from loguru import logger

# SQLAlchemy 基础配置
Base = declarative_base()

# 数据库模型定义
class AnalysisTask(Base):
    """分析任务表"""
    __tablename__ = "analysis_tasks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, unique=True, nullable=False, index=True)
    project_name = Column(String, nullable=False)
    project_path = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending, running, completed, failed, cancelled
    options = Column(JSON)  # 分析选项
    filters = Column(JSON)  # 过滤器设置

    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 进度和结果
    progress = Column(Integer, default=0)  # 进度百分比
    current_step = Column(String)
    error_message = Column(Text)

    # 结果统计
    vulnerabilities_count = Column(Integer, default=0)
    scanned_files = Column(Integer, default=0)
    scanned_lines = Column(Integer, default=0)
    duration_seconds = Column(Integer)

    # 结果文件路径
    result_data_path = Column(String)  # history文件路径

    # 资源使用
    max_memory_mb = Column(Float)
    avg_cpu_percent = Column(Float)
    workers_used = Column(Integer)

class AnalysisResult(Base):
    """分析结果表"""
    __tablename__ = "analysis_results"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, nullable=False, index=True)  # 关联到AnalysisTask

    # 漏洞信息
    vulnerability_id = Column(String, nullable=False)
    vulnerability_type = Column(String, nullable=False)
    severity = Column(String, nullable=False)
    confidence = Column(Float, default=1.0)

    # 位置信息
    file_path = Column(String, nullable=False)
    line_start = Column(Integer)
    line_end = Column(Integer)

    # 描述和建议
    description = Column(Text)
    recommendation = Column(Text)
    code_snippet = Column(Text)

    # CVSS评分
    cvss4_score = Column(Float)
    cvss4_vector = Column(String)
    cvss4_severity = Column(String)

    # 元数据
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

class GeneratedReport(Base):
    """生成的报告表"""
    __tablename__ = "generated_reports"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    report_id = Column(String, unique=True, nullable=False, index=True)
    task_id = Column(String, index=True)  # 可选，可能基于历史数据生成
    history_id = Column(String, index=True)  # 历史数据ID

    # 报告信息
    project_name = Column(String, nullable=False)
    format = Column(String, nullable=False)  # html, pdf, json, excel, word
    file_path = Column(String, nullable=False)
    file_size = Column(Integer)

    # 生成选项
    options = Column(JSON)
    template_used = Column(String)

    # 时间戳
    generated_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)  # 可选的过期时间

class SystemConfig(Base):
    """系统配置表"""
    __tablename__ = "system_config"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    key = Column(String, unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=False)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    updated_by = Column(String)

class SystemMetrics(Base):
    """系统指标表"""
    __tablename__ = "system_metrics"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # 系统指标
    cpu_usage = Column(Float)
    memory_usage = Column(Float)
    disk_usage = Column(Float)

    # 应用指标
    active_tasks = Column(Integer, default=0)
    completed_tasks_today = Column(Integer, default=0)
    average_task_duration = Column(Float)
    cache_hit_rate = Column(Float)

    # 性能指标
    avg_response_time = Column(Float)
    requests_per_minute = Column(Float)
    error_rate = Column(Float)

# Pydantic 模型（用于API）
class TaskCreate(BaseModel):
    """创建任务请求模型"""
    project_name: str
    project_path: str
    options: Optional[Dict[str, Any]] = {}
    filters: Optional[Dict[str, Any]] = {}

class TaskResponse(BaseModel):
    """任务响应模型"""
    task_id: str
    project_name: str
    status: str
    created_at: datetime
    progress: int = 0
    current_step: Optional[str] = None
    vulnerabilities_count: int = 0
    scanned_files: int = 0

class VulnerabilityResponse(BaseModel):
    """漏洞响应模型"""
    vulnerability_id: str
    type: str
    severity: str
    confidence: float
    file_path: str
    line_start: Optional[int]
    line_end: Optional[int]
    description: str
    recommendation: Optional[str]
    cvss4_score: Optional[float]

class ReportResponse(BaseModel):
    """报告响应模型"""
    report_id: str
    project_name: str
    format: str
    file_size: int
    generated_at: datetime
    download_url: str

# 数据库管理类
class DatabaseManager:
    """数据库管理器"""

    def __init__(self, database_url: str = "sqlite:///auditluma.db"):
        """初始化数据库连接"""
        self.database_url = database_url
        self.engine = create_engine(database_url, echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        # 创建表
        self.create_tables()

        logger.info(f"数据库初始化完成: {database_url}")

    def create_tables(self):
        """创建数据库表"""
        Base.metadata.create_all(bind=self.engine)

    def get_db(self) -> Session:
        """获取数据库会话"""
        db = self.SessionLocal()
        try:
            return db
        except Exception:
            db.close()
            raise

    def close_db(self, db: Session):
        """关闭数据库会话"""
        db.close()

    # 任务管理方法
    def create_task(self, task_data: TaskCreate) -> AnalysisTask:
        """创建新任务"""
        db = self.get_db()
        try:
            task = AnalysisTask(
                task_id=f"task_{uuid.uuid4()}",
                project_name=task_data.project_name,
                project_path=task_data.project_path,
                options=task_data.options,
                filters=task_data.filters,
                status="pending"
            )
            db.add(task)
            db.commit()
            db.refresh(task)
            return task
        finally:
            self.close_db(db)

    def get_task(self, task_id: str) -> Optional[AnalysisTask]:
        """获取任务"""
        db = self.get_db()
        try:
            return db.query(AnalysisTask).filter(AnalysisTask.task_id == task_id).first()
        finally:
            self.close_db(db)

    def update_task_status(self, task_id: str, status: str, **kwargs) -> bool:
        """更新任务状态"""
        db = self.get_db()
        try:
            task = db.query(AnalysisTask).filter(AnalysisTask.task_id == task_id).first()
            if not task:
                return False

            task.status = status
            task.updated_at = datetime.utcnow()

            # 更新其他字段
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)

            if status == "running" and not task.started_at:
                task.started_at = datetime.utcnow()
            elif status in ["completed", "failed", "cancelled"] and not task.completed_at:
                task.completed_at = datetime.utcnow()
                if task.started_at:
                    task.duration_seconds = int((task.completed_at - task.started_at).total_seconds())

            db.commit()
            return True
        except Exception as e:
            logger.error(f"更新任务状态失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

    def get_tasks(self, status: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[AnalysisTask]:
        """获取任务列表"""
        db = self.get_db()
        try:
            query = db.query(AnalysisTask)
            if status:
                query = query.filter(AnalysisTask.status == status)

            return query.order_by(AnalysisTask.created_at.desc()).offset(offset).limit(limit).all()
        finally:
            self.close_db(db)

    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        db = self.get_db()
        try:
            task = db.query(AnalysisTask).filter(AnalysisTask.task_id == task_id).first()
            if not task:
                return False

            # 同时删除相关的分析结果
            db.query(AnalysisResult).filter(AnalysisResult.task_id == task_id).delete()
            db.delete(task)
            db.commit()
            return True
        except Exception as e:
            logger.error(f"删除任务失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

    # 分析结果管理方法
    def save_vulnerabilities(self, task_id: str, vulnerabilities: List[Dict[str, Any]]) -> bool:
        """保存漏洞结果"""
        db = self.get_db()
        try:
            # 先删除现有结果
            db.query(AnalysisResult).filter(AnalysisResult.task_id == task_id).delete()

            # 保存新结果
            for vuln_data in vulnerabilities:
                result = AnalysisResult(
                    task_id=task_id,
                    vulnerability_id=vuln_data.get("id", str(uuid.uuid4())),
                    vulnerability_type=vuln_data.get("type", "Unknown"),
                    severity=vuln_data.get("severity", "medium"),
                    confidence=vuln_data.get("confidence", 1.0),
                    file_path=vuln_data.get("file_path", "unknown"),
                    line_start=vuln_data.get("line_start"),
                    line_end=vuln_data.get("line_end"),
                    description=vuln_data.get("description", ""),
                    recommendation=vuln_data.get("recommendation", ""),
                    code_snippet=vuln_data.get("snippet", ""),
                    cvss4_score=vuln_data.get("cvss4_score"),
                    cvss4_vector=vuln_data.get("cvss4_vector", ""),
                    cvss4_severity=vuln_data.get("cvss4_severity", ""),
                    metadata=vuln_data.get("metadata", {})
                )
                db.add(result)

            db.commit()
            return True
        except Exception as e:
            logger.error(f"保存漏洞结果失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

    def get_vulnerabilities(self, task_id: str) -> List[AnalysisResult]:
        """获取任务的漏洞结果"""
        db = self.get_db()
        try:
            return db.query(AnalysisResult).filter(AnalysisResult.task_id == task_id).all()
        finally:
            self.close_db(db)

    # 报告管理方法
    def create_report(self, report_data: Dict[str, Any]) -> GeneratedReport:
        """创建报告记录"""
        db = self.get_db()
        try:
            report = GeneratedReport(
                report_id=f"report_{uuid.uuid4()}",
                task_id=report_data.get("task_id"),
                history_id=report_data.get("history_id"),
                project_name=report_data["project_name"],
                format=report_data["format"],
                file_path=report_data["file_path"],
                file_size=report_data.get("file_size", 0),
                options=report_data.get("options", {}),
                template_used=report_data.get("template", "default"),
                expires_at=datetime.utcnow() + timedelta(days=30)  # 30天后过期
            )
            db.add(report)
            db.commit()
            db.refresh(report)
            return report
        finally:
            self.close_db(db)

    def get_reports(self, format_filter: Optional[str] = None, limit: int = 50, offset: int = 0) -> List[GeneratedReport]:
        """获取报告列表"""
        db = self.get_db()
        try:
            query = db.query(GeneratedReport)
            if format_filter:
                query = query.filter(GeneratedReport.format == format_filter)

            return query.order_by(GeneratedReport.generated_at.desc()).offset(offset).limit(limit).all()
        finally:
            self.close_db(db)

    def get_report(self, report_id: str) -> Optional[GeneratedReport]:
        """获取单个报告"""
        db = self.get_db()
        try:
            return db.query(GeneratedReport).filter(GeneratedReport.report_id == report_id).first()
        finally:
            self.close_db(db)

    # 系统配置管理
    def get_config(self, key: str) -> Optional[Any]:
        """获取配置"""
        db = self.get_db()
        try:
            config = db.query(SystemConfig).filter(SystemConfig.key == key).first()
            return config.value if config else None
        finally:
            self.close_db(db)

    def set_config(self, key: str, value: Any, description: str = None, updated_by: str = None) -> bool:
        """设置配置"""
        db = self.get_db()
        try:
            config = db.query(SystemConfig).filter(SystemConfig.key == key).first()
            if config:
                config.value = value
                config.description = description or config.description
                config.updated_by = updated_by or config.updated_by
                config.updated_at = datetime.utcnow()
            else:
                config = SystemConfig(
                    key=key,
                    value=value,
                    description=description,
                    updated_by=updated_by
                )
                db.add(config)

            db.commit()
            return True
        except Exception as e:
            logger.error(f"设置配置失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

    # 系统指标管理
    def record_metrics(self, metrics_data: Dict[str, Any]) -> bool:
        """记录系统指标"""
        db = self.get_db()
        try:
            metrics = SystemMetrics(**metrics_data)
            db.add(metrics)
            db.commit()
            return True
        except Exception as e:
            logger.error(f"记录系统指标失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

    def get_latest_metrics(self) -> Optional[SystemMetrics]:
        """获取最新指标"""
        db = self.get_db()
        try:
            return db.query(SystemMetrics).order_by(SystemMetrics.timestamp.desc()).first()
        finally:
            self.close_db(db)

    def cleanup_old_data(self, days: int = 30) -> bool:
        """清理旧数据"""
        db = self.get_db()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)

            # 清理旧的系统指标
            db.query(SystemMetrics).filter(SystemMetrics.timestamp < cutoff_date).delete()

            # 清理过期的报告
            expired_reports = db.query(GeneratedReport).filter(
                GeneratedReport.expires_at < datetime.utcnow()
            ).all()

            for report in expired_reports:
                # 删除实际文件
                if os.path.exists(report.file_path):
                    os.remove(report.file_path)
                # 删除数据库记录
                db.delete(report)

            db.commit()
            logger.info(f"清理了 {len(expired_reports)} 个过期报告")
            return True
        except Exception as e:
            logger.error(f"清理旧数据失败: {e}")
            db.rollback()
            return False
        finally:
            self.close_db(db)

# 全局数据库管理器实例
db_manager = None

def get_database_manager(database_url: str = "sqlite:///auditluma.db") -> DatabaseManager:
    """获取数据库管理器实例"""
    global db_manager
    if db_manager is None:
        db_manager = DatabaseManager(database_url)
    return db_manager

def init_database(database_url: str = "sqlite:///auditluma.db"):
    """初始化数据库"""
    global db_manager
    db_manager = DatabaseManager(database_url)
    logger.info("数据库初始化完成")

# 依赖注入函数
def get_db_session():
    """FastAPI依赖注入：获取数据库会话"""
    db_manager = get_database_manager()
    db = db_manager.get_db()
    try:
        yield db
    finally:
        db_manager.close_db(db)
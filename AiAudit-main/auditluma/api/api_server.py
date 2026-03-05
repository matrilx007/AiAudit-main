"""
AuditLuma API 服务器
基于FastAPI的后端API服务
"""

import os
import asyncio
import uuid
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Union
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, WebSocket, WebSocketDisconnect, Query, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
import uvicorn
from loguru import logger

# 导入现有的AuditLuma组件
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from auditluma.config import Config, load_config
from auditluma import main as audit_main
from auditluma.web.report_server import get_history_files
from auditluma.visualizer.multi_format_generator import MultiFormatReportGenerator

# 配置日志
logger.add("logs/api_server.log", rotation="1 day", retention="7 days", level="INFO")

# 创建FastAPI应用
app = FastAPI(
    title="AuditLuma API",
    description="高级代码安全审计系统API服务",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局变量
running_tasks = {}  # 存储运行中的任务
task_results = {}   # 存储任务结果
websocket_connections = {}  # WebSocket连接管理
report_generator = MultiFormatReportGenerator()

# 安全配置
security = HTTPBearer(auto_error=False)

# Pydantic模型定义
class ResponseModel(BaseModel):
    """统一响应模型"""
    success: bool
    data: Optional[Any] = None
    message: Optional[str] = None
    error: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.now)

class AnalysisRequest(BaseModel):
    """分析请求模型"""
    project_path: str = Field(..., description="项目路径")
    project_name: Optional[str] = Field(None, description="项目名称")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="分析选项")
    filters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="过滤器")

class AnalysisOptions(BaseModel):
    """分析选项模型"""
    architecture: str = Field("auto", description="架构模式")
    haystack_orchestrator: str = Field("ai", description="Haystack编排器类型")
    workers: int = Field(10, description="工作线程数")
    skip_deps: bool = Field(False, description="跳过依赖分析")
    skip_remediation: bool = Field(False, description="跳过修复建议")
    skip_cross_file: bool = Field(False, description="跳过跨文件分析")
    enhanced_analysis: bool = Field(False, description="启用增强分析")
    enable_performance_comparison: bool = Field(False, description="启用性能对比")
    dry_run: bool = Field(False, description="试运行模式")

class TaskStatus(BaseModel):
    """任务状态模型"""
    task_id: str
    status: str  # running, completed, failed, cancelled
    progress: Optional[Dict[str, Any]] = None
    started_at: datetime
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    error: Optional[str] = None

class ReportRequest(BaseModel):
    """报告生成请求模型"""
    data_source: str = Field(..., description="数据源（任务ID或历史记录ID）")
    source_type: str = Field("task_id", description="源类型：task_id 或 history_id")
    format: str = Field("html", description="报告格式")
    options: Optional[Dict[str, Any]] = Field(default_factory=dict, description="报告选项")

# 辅助函数
async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """验证API令牌（可选）"""
    if credentials is None:
        return None
    # 这里可以添加实际的令牌验证逻辑
    return credentials.credentials

def create_response(success: bool = True, data: Any = None, message: str = None, error: Any = None) -> ResponseModel:
    """创建统一响应"""
    return ResponseModel(
        success=success,
        data=data,
        message=message,
        error=error if error and not success else None
    )

async def broadcast_task_update(task_id: str, update_data: Dict[str, Any]):
    """广播任务更新到WebSocket客户端"""
    if task_id in websocket_connections:
        message = {
            "type": "task_update",
            "task_id": task_id,
            **update_data,
            "timestamp": datetime.now().isoformat()
        }

        # 向所有订阅此任务的WebSocket连接发送更新
        disconnected = []
        for websocket in websocket_connections[task_id]:
            try:
                await websocket.send_json(message)
            except:
                disconnected.append(websocket)

        # 清理断开的连接
        for ws in disconnected:
            websocket_connections[task_id].remove(ws)

# API端点实现

@app.get("/", response_model=ResponseModel)
async def root():
    """根路径"""
    return create_response(
        data={"message": "AuditLuma API Server", "version": "1.0.0"},
        message="API服务正常运行"
    )

# 1. 系统信息端点
@app.get("/api/v1/health", response_model=ResponseModel)
async def health_check():
    """健康检查"""
    try:
        # 检查各组件状态
        components_status = {
            "storage": "online" if Path("history").exists() else "offline",
            "config": "online" if hasattr(Config, 'project') else "offline",
            "cache": "online",  # 简化实现
            "orchestrator": "online"
        }

        health_data = {
            "status": "healthy" if all(status == "online" for status in components_status.values()) else "degraded",
            "version": "2.0.0",
            "uptime": "running",  # 可以计算实际运行时间
            "components": components_status
        }

        return create_response(data=health_data, message="系统健康")

    except Exception as e:
        logger.error(f"健康检查失败: {e}")
        return create_response(
            success=False,
            error={"code": "HEALTH_CHECK_FAILED", "message": str(e)}
        )

@app.get("/api/v1/info", response_model=ResponseModel)
async def get_system_info():
    """获取系统信息"""
    try:
        info_data = {
            "architecture_modes": ["traditional", "hierarchical", "auto"],
            "supported_languages": [
                "python", "javascript", "typescript", "java", "c", "cpp",
                "csharp", "go", "php", "ruby", "rust", "swift", "kotlin"
            ],
            "available_models": {
                "openai": ["gpt-4", "gpt-3.5-turbo"],
                "deepseek": ["deepseek-chat"],
                "qwen": ["qwen-turbo", "qwen-max"],
                "ollama": ["deepseek-r1:1.5b"]
            },
            "max_file_size": getattr(Config.project, 'max_file_size', 1000000),
            "max_workers": getattr(Config.project, 'max_batch_size', 20),
            "supported_formats": ["html", "pdf", "json", "excel", "word", "txt"]
        }

        return create_response(data=info_data, message="系统信息获取成功")

    except Exception as e:
        logger.error(f"获取系统信息失败: {e}")
        return create_response(
            success=False,
            error={"code": "INFO_FETCH_FAILED", "message": str(e)}
        )

@app.get("/api/v1/architecture-info", response_model=ResponseModel)
async def get_architecture_info():
    """获取架构信息"""
    try:
        # 获取当前架构配置
        hierarchical_config = getattr(Config, 'hierarchical_rag_models', {})

        if hierarchical_config:
            architecture_data = {
                "current_mode": "hierarchical",
                "layers": {
                    "haystack": {
                        "enabled": True,
                        "orchestrator_type": hierarchical_config.get("haystack", {}).get("orchestrator_type", "ai"),
                        "status": "healthy"
                    },
                    "txtai": {"enabled": True, "status": "healthy"},
                    "r2r": {"enabled": True, "status": "healthy"},
                    "self_rag": {"enabled": True, "status": "healthy"}
                },
                "performance_metrics": {
                    "avg_response_time": "N/A",
                    "cache_hit_rate": "N/A"
                }
            }
        else:
            architecture_data = {
                "current_mode": "traditional",
                "layers": {},
                "performance_metrics": {}
            }

        return create_response(data=architecture_data, message="架构信息获取成功")

    except Exception as e:
        logger.error(f"获取架构信息失败: {e}")
        return create_response(
            success=False,
            error={"code": "ARCHITECTURE_INFO_FAILED", "message": str(e)}
        )

# 2. 分析任务管理端点
@app.post("/api/v1/analysis/start", response_model=ResponseModel)
async def start_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    token: Optional[str] = Depends(verify_token)
):
    """启动新的代码分析任务"""
    try:
        # 生成任务ID
        task_id = f"task_{uuid.uuid4()}"

        # 验证项目路径
        project_path = Path(request.project_path)
        if not project_path.exists():
            return create_response(
                success=False,
                error={"code": "INVALID_PATH", "message": f"项目路径不存在: {request.project_path}"}
            )

        # 创建任务状态
        task_status = TaskStatus(
            task_id=task_id,
            status="running",
            started_at=datetime.now(),
            estimated_completion=datetime.now() + timedelta(minutes=5)  # 估算时间
        )

        running_tasks[task_id] = task_status

        # 准备分析参数
        options = request.options or {}
        analysis_params = {
            "target_dir": str(project_path),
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

        # 添加后台任务
        background_tasks.add_task(
            run_analysis_task,
            task_id,
            analysis_params,
            request.project_name or project_path.name
        )

        # 构建响应数据
        response_data = {
            "task_id": task_id,
            "status": "running",
            "created_at": task_status.started_at.isoformat(),
            "estimated_duration": "300s",
            "project_info": {
                "name": request.project_name or project_path.name,
                "path": str(project_path),
                "files_count": len(list(project_path.rglob("*.*"))),
                "hash": f"hash_{task_id[:8]}"  # 简化实现
            }
        }

        logger.info(f"启动分析任务: {task_id}")
        return create_response(data=response_data, message="分析任务已启动")

    except Exception as e:
        logger.error(f"启动分析任务失败: {e}")
        return create_response(
            success=False,
            error={"code": "TASK_START_FAILED", "message": str(e)}
        )

async def run_analysis_task(task_id: str, analysis_params: Dict[str, Any], project_name: str):
    """运行分析任务的后台函数"""
    try:
        logger.info(f"开始执行分析任务: {task_id}")

        # 更新任务状态
        if task_id in running_tasks:
            running_tasks[task_id].status = "running"
            await broadcast_task_update(task_id, {
                "status": "running",
                "progress": 10,
                "current_step": "初始化分析器"
            })

        # 执行实际的分析
        result = await audit_main.run_analysis(**analysis_params)

        # 保存分析结果
        data_path = audit_main.save_analysis_data(result)

        # 更新任务状态为完成
        if task_id in running_tasks:
            running_tasks[task_id].status = "completed"
            running_tasks[task_id].completed_at = datetime.now()

            # 存储结果
            task_results[task_id] = {
                "result": result,
                "data_path": data_path,
                "project_name": project_name
            }

            await broadcast_task_update(task_id, {
                "status": "completed",
                "progress": 100,
                "current_step": "分析完成",
                "vulnerabilities_count": len(result.get("vulnerabilities", []))
            })

        logger.info(f"分析任务完成: {task_id}")

    except Exception as e:
        logger.error(f"分析任务执行失败 {task_id}: {e}")

        # 更新任务状态为失败
        if task_id in running_tasks:
            running_tasks[task_id].status = "failed"
            running_tasks[task_id].error = str(e)
            running_tasks[task_id].completed_at = datetime.now()

            await broadcast_task_update(task_id, {
                "status": "failed",
                "error": str(e)
            })

@app.get("/api/v1/analysis/{task_id}/status", response_model=ResponseModel)
async def get_task_status(task_id: str):
    """获取分析任务状态"""
    try:
        if task_id not in running_tasks:
            return create_response(
                success=False,
                error={"code": "TASK_NOT_FOUND", "message": f"任务不存在: {task_id}"}
            )

        task = running_tasks[task_id]

        # 构建进度信息
        progress_info = {
            "current_step": "运行中",
            "completed_steps": [],
            "remaining_steps": [],
            "percentage": 50 if task.status == "running" else (100 if task.status == "completed" else 0)
        }

        if task.status == "completed":
            progress_info.update({
                "current_step": "已完成",
                "completed_steps": ["文件扫描", "代码解析", "安全分析", "报告生成"],
                "remaining_steps": [],
                "percentage": 100
            })

        status_data = {
            "task_id": task_id,
            "status": task.status,
            "progress": progress_info,
            "started_at": task.started_at.isoformat(),
            "estimated_completion": task.estimated_completion.isoformat() if task.estimated_completion else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "error": task.error,
            "resource_usage": {
                "cpu_percent": 45.5,
                "memory_mb": 512,
                "active_workers": 8
            }
        }

        return create_response(data=status_data, message="任务状态获取成功")

    except Exception as e:
        logger.error(f"获取任务状态失败: {e}")
        return create_response(
            success=False,
            error={"code": "STATUS_FETCH_FAILED", "message": str(e)}
        )

@app.get("/api/v1/analysis/{task_id}/result", response_model=ResponseModel)
async def get_task_result(
    task_id: str,
    format: str = Query("json", description="响应格式"),
    include_raw: bool = Query(False, description="是否包含原始数据")
):
    """获取分析结果"""
    try:
        if task_id not in running_tasks:
            return create_response(
                success=False,
                error={"code": "TASK_NOT_FOUND", "message": f"任务不存在: {task_id}"}
            )

        task = running_tasks[task_id]

        if task.status != "completed":
            return create_response(
                success=False,
                error={"code": "TASK_NOT_COMPLETED", "message": "任务尚未完成"}
            )

        if task_id not in task_results:
            return create_response(
                success=False,
                error={"code": "RESULT_NOT_FOUND", "message": "分析结果不存在"}
            )

        result_data = task_results[task_id]
        analysis_result = result_data["result"]

        # 处理漏洞数据
        vulnerabilities = []
        for vuln in analysis_result.get("vulnerabilities", []):
            vuln_dict = {
                "id": getattr(vuln, 'id', f"vuln_{len(vulnerabilities)}"),
                "type": getattr(vuln, 'vulnerability_type', "Unknown"),
                "severity": str(getattr(vuln, 'severity', 'medium')),
                "confidence": float(getattr(vuln, 'confidence', 1.0)),
                "file_path": str(getattr(vuln, 'file_path', 'unknown')),
                "line_start": int(getattr(vuln, 'start_line', 1)),
                "line_end": int(getattr(vuln, 'end_line', 1)),
                "description": str(getattr(vuln, 'description', '')),
                "cvss4_score": float(getattr(vuln, 'cvss4_score', 0)) if getattr(vuln, 'cvss4_score') else None,
                "remediation": {
                    "suggestion": getattr(vuln, 'recommendation', ''),
                    "code_example": ""
                }
            }
            vulnerabilities.append(vuln_dict)

        # 统计信息
        severity_counts = {}
        type_counts = {}
        for vuln in vulnerabilities:
            severity = vuln["severity"].lower()
            vuln_type = vuln["type"]
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
            type_counts[vuln_type] = type_counts.get(vuln_type, 0) + 1

        scan_info = analysis_result.get("scan_info", {})

        response_data = {
            "task_id": task_id,
            "status": task.status,
            "completed_at": task.completed_at.isoformat(),
            "duration": f"{(task.completed_at - task.started_at).total_seconds():.0f}s",
            "results": {
                "vulnerabilities": vulnerabilities if include_raw else vulnerabilities[:10],  # 限制返回数量
                "statistics": {
                    "total_vulnerabilities": len(vulnerabilities),
                    "by_severity": severity_counts,
                    "by_type": dict(list(type_counts.items())[:5])  # 只返回前5种类型
                },
                "scan_info": scan_info
            }
        }

        return create_response(data=response_data, message="分析结果获取成功")

    except Exception as e:
        logger.error(f"获取分析结果失败: {e}")
        return create_response(
            success=False,
            error={"code": "RESULT_FETCH_FAILED", "message": str(e)}
        )

if __name__ == "__main__":
    # 确保必要的目录存在
    Path("logs").mkdir(exist_ok=True)
    Path("history").mkdir(exist_ok=True)
    Path("reports").mkdir(exist_ok=True)

    # 加载配置
    config_path = Path(__file__).parent.parent / "config" / "config.yaml"
    if config_path.exists():
        load_config(str(config_path))
        logger.info(f"已加载配置文件: {config_path}")

    logger.info("启动AuditLuma API服务器...")
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
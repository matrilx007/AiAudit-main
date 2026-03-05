"""
命令执行API模块 - 处理代码审计任务的执行
"""

import asyncio
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

from flask import Blueprint, request, jsonify, current_app
from loguru import logger

from .tasks import task_manager, TaskStatus, LogCapture


# 创建Blueprint
command_api = Blueprint('command_api', __name__, url_prefix='/api/command')


def save_analysis_data(analysis_results: Dict[str, Any]) -> str:
    """保存分析数据到history目录

    Args:
        analysis_results: 分析结果

    Returns:
        保存的数据文件路径
    """
    import json
    from pathlib import Path

    # 生成文件名 - 包含项目名称
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # 获取项目名称并进行清理
    project_name = analysis_results.get("scan_info", {}).get("project_name", "未知项目")
    # 清理项目名称，移除不适合文件名的字符
    safe_project_name = "".join(c for c in project_name if c.isalnum() or c in "._-").rstrip()
    if not safe_project_name:
        safe_project_name = "未知项目"

    data_filename = f"Data_{safe_project_name}_{timestamp}.json"
    data_path = Path("history") / data_filename

    # 确保history目录存在
    data_path.parent.mkdir(exist_ok=True)

    # 准备要保存的数据
    scan_info = analysis_results.get("scan_info", {})
    save_data = {
        "analysis_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "scan_info": scan_info,
        "vulnerabilities_count": len(analysis_results.get("vulnerabilities", [])),
        "vulnerabilities": [],
        "dependency_info": {
            "has_dependency_graph": analysis_results.get("dependency_graph") is not None,
            "dependency_summary": "依赖关系图已生成" if analysis_results.get("dependency_graph") else "未生成依赖关系图"
        },
        "remediation_info": {
            "has_remediation": analysis_results.get("remediation_data") is not None,
            "remediation_count": analysis_results.get("remediation_data", {}).get("remediation_count", 0) if analysis_results.get("remediation_data") else 0
        },
        "architecture_info": {
            "requested_mode": scan_info.get("architecture_mode", "unknown"),
            "actual_mode": scan_info.get("actual_architecture", "unknown"),
            "performance_comparison_enabled": scan_info.get("enable_performance_comparison", False),
            "architecture_details": scan_info.get("architecture_info", {}),
            "performance_summary": scan_info.get("performance_summary", {})
        }
    }

    # 处理漏洞数据（序列化VulnerabilityResult对象）
    for vuln in analysis_results.get("vulnerabilities", []):
        try:
            # 标准化数据类型确保一致性
            vuln_dict = {
                "id": str(vuln.id) if getattr(vuln, 'id', None) else f"vuln_{len(save_data['vulnerabilities'])}",
                "title": getattr(vuln, 'title', getattr(vuln, 'vulnerability_type', "Unknown Vulnerability")),
                "vulnerability_type": str(getattr(vuln, 'vulnerability_type', "Unknown")),
                "severity": str(getattr(vuln, 'severity').value) if hasattr(getattr(vuln, 'severity', None), 'value') else str(getattr(vuln, 'severity', 'medium')),
                "description": str(getattr(vuln, 'description', "")),
                "file_path": str(getattr(vuln, 'file_path', "unknown")),
                "start_line": int(getattr(vuln, 'start_line', 1)),
                "end_line": int(getattr(vuln, 'end_line', 1)),
                "snippet": str(getattr(vuln, 'snippet', "")),
                "metadata": dict(getattr(vuln, 'metadata', {})),
                "cwe_id": getattr(vuln, 'cwe_id', None),
                "owasp_category": getattr(vuln, 'owasp_category', None),
                "confidence": float(getattr(vuln, 'confidence', 1.0)),
                "recommendation": str(getattr(vuln, 'recommendation', "")),
                "references": list(getattr(vuln, 'references', [])),
                "cvss4_score": float(getattr(vuln, 'cvss4_score')) if getattr(vuln, 'cvss4_score', None) is not None else None,
                "cvss4_vector": str(getattr(vuln, 'cvss4_vector', "")),
                "cvss4_severity": str(getattr(vuln, 'cvss4_severity', ""))
            }
            save_data["vulnerabilities"].append(vuln_dict)
        except Exception as e:
            logger.error(f"序列化漏洞数据时出错: {e}")
            logger.debug(f"问题漏洞对象: {vuln}")
            # 添加最小化的漏洞信息以保持数据完整性
            fallback_vuln = {
                "id": f"error_vuln_{len(save_data['vulnerabilities'])}",
                "title": "数据序列化错误",
                "vulnerability_type": "Serialization Error",
                "severity": "medium",
                "description": f"漏洞数据序列化失败: {str(e)}",
                "file_path": "unknown",
                "start_line": 1,
                "end_line": 1,
                "snippet": "",
                "metadata": {},
                "cvss4_score": None,
                "cvss4_vector": "",
                "cvss4_severity": ""
            }
            save_data["vulnerabilities"].append(fallback_vuln)

    # 保存完整的分析结果（用于后续报告生成）
    save_data["full_analysis_results"] = {
        "vulnerabilities_serialized": save_data["vulnerabilities"],  # 已序列化的漏洞数据
        "scan_info": analysis_results.get("scan_info", {}),
        "remediation_data": analysis_results.get("remediation_data"),  # 保存修复建议数据
        "dependency_available": analysis_results.get("dependency_graph") is not None,
        "code_structure": analysis_results.get("code_structure", {})
    }

    # 写入文件
    with open(data_path, 'w', encoding='utf-8') as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)

    logger.info(f"分析数据已保存到：{data_path}")
    return str(data_path)


async def execute_audit_command(task_id: str, args: Dict[str, Any],
                               socketio=None) -> Dict[str, Any]:
    """执行代码审计命令"""
    log_capture = None
    try:
        # 更新任务状态
        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "开始执行代码审计", 0.0)

        # 设置日志捕获
        log_capture = LogCapture(task_id, task_manager, socketio)

        # 解析参数
        target_dir = args.get('directory', './goalfile')
        output_dir = args.get('output', './reports')
        workers = args.get('workers', 4)
        architecture = args.get('architecture', 'auto')
        skip_deps = args.get('skip_deps', False)
        skip_remediation = args.get('skip_remediation', False)
        skip_cross_file = args.get('skip_cross_file', False)
        enhanced_analysis = args.get('enhanced_analysis', False)

        log_capture.write(f"🚀 开始AuditLuma分析：{target_dir}")
        log_capture.write(f"📁 输出目录：{output_dir}")
        log_capture.write(f"🏗️ 架构模式：{architecture}")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "扫描源文件", 10.0)

        # 确保目标目录为绝对路径
        target_dir_path = Path(target_dir)
        if not target_dir_path.is_absolute():
            target_dir_path = Path.cwd() / target_dir_path

        if not target_dir_path.exists():
            raise FileNotFoundError(f"目标目录不存在: {target_dir_path}")

        # 导入所需模块
        from auditluma.scanner import CodeScanner
        from auditluma.utils import calculate_project_hash

        # 计算项目哈希值
        project_hash = calculate_project_hash(str(target_dir_path))
        log_capture.write(f"项目哈希值：{project_hash}")

        # 初始化代码扫描器
        scanner = CodeScanner(str(target_dir_path))
        source_files = await scanner.scan_async()

        total_files = len(source_files)
        total_lines = sum(len(sf.content.splitlines()) for sf in source_files)
        log_capture.write(f"找到{total_files}个源文件，共{total_lines}行代码")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "初始化分析引擎", 20.0)

        # 初始化编排器（使用简化的方法）
        orchestrator = None
        try:
            # 尝试使用统一编排器
            from auditluma.orchestrator.compatibility import create_unified_orchestrator
            orchestrator = create_unified_orchestrator(
                workers=workers,
                architecture_mode=architecture,
                enable_performance_comparison=False,
                auto_switch_threshold=100,
                compatibility_mode=True
            )
            await orchestrator.initialize_orchestrators()
            log_capture.write(f"🎯 统一编排器初始化完成")
        except Exception as e:
            log_capture.write(f"⚠️ 统一编排器不可用，使用传统编排器: {e}")
            # 使用传统编排器
            import importlib.util
            import os
            orchestrator_path = os.path.join(os.path.dirname(__file__), '..', 'orchestrator.py')
            if os.path.exists(orchestrator_path):
                spec = importlib.util.spec_from_file_location("auditluma.orchestrator_module", orchestrator_path)
                orchestrator_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(orchestrator_module)
                AgentOrchestrator = orchestrator_module.AgentOrchestrator
                orchestrator = AgentOrchestrator(workers=workers)
                await orchestrator.initialize_agents()
            else:
                raise ImportError("无法找到编排器模块")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "执行安全分析", 30.0)

        # 运行安全分析
        log_capture.write("开始安全漏洞分析...")
        vulnerabilities = await orchestrator.run_security_analysis(
            source_files,
            skip_cross_file=skip_cross_file,
            enhanced_analysis=enhanced_analysis
        )
        log_capture.write(f"安全分析完成：发现{len(vulnerabilities)}个潜在漏洞")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "分析代码结构", 60.0)

        # 运行代码依赖分析
        dependency_graph = None
        code_structure = {}
        if not skip_deps:
            log_capture.write("开始代码依赖分析...")
            code_units = await orchestrator.extract_code_units(source_files)
            code_structure = await orchestrator.run_code_structure_analysis(code_units)
            dependency_graph = orchestrator.get_dependency_graph()
            log_capture.write(f"代码结构分析完成：分析了{len(code_units)}个代码单元")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "生成修复建议", 80.0)

        # 生成修复建议
        remediation_data = None
        if not skip_remediation and vulnerabilities:
            log_capture.write("开始生成修复建议...")
            remediation_data = await orchestrator.generate_remediations(vulnerabilities)
            log_capture.write(f"生成了{remediation_data.get('remediation_count', 0)}个修复建议")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "保存分析结果", 90.0)

        # 收集扫描信息
        scan_info = {
            "project_name": "AuditLuma项目",
            "scan_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "scanned_files": total_files,
            "scanned_lines": total_lines,
            "project_hash": project_hash,
            "architecture_mode": architecture,
            "actual_architecture": orchestrator.current_mode.value if hasattr(orchestrator, 'current_mode') and orchestrator.current_mode else "traditional",
        }

        # 准备分析结果
        analysis_results = {
            "vulnerabilities": vulnerabilities,
            "dependency_graph": dependency_graph,
            "code_structure": code_structure,
            "remediation_data": remediation_data,
            "scan_info": scan_info
        }

        # 保存分析数据
        data_path = save_analysis_data(analysis_results)
        log_capture.write(f"分析数据已保存到：{data_path}")

        task_manager.update_task_status(task_id, TaskStatus.RUNNING, "分析完成", 100.0)

        # 统计漏洞严重程度
        severity_counts = {}
        for vuln in vulnerabilities:
            severity = getattr(vuln, 'severity', 'unknown')
            if hasattr(severity, 'lower'):
                severity = severity.lower()
            severity_counts[severity] = severity_counts.get(severity, 0) + 1

        result = {
            "analysis_summary": {
                "scanned_files": total_files,
                "scanned_lines": total_lines,
                "vulnerabilities_found": len(vulnerabilities),
                "severity_distribution": severity_counts,
                "architecture_used": scan_info["actual_architecture"]
            },
            "data_file": Path(data_path).name,
            "output_directory": output_dir
        }

        log_capture.write("✅ 代码审计任务完成！")
        task_manager.update_task_status(task_id, TaskStatus.COMPLETED, "任务完成", 100.0)

        return result

    except Exception as e:
        error_msg = f"执行代码审计时出错: {str(e)}"
        if log_capture:
            log_capture.write(f"❌ {error_msg}")
        task_manager.update_task_status(task_id, TaskStatus.FAILED, error_msg)
        raise
    finally:
        # 清理日志处理器
        if log_capture:
            log_capture.cleanup()


@command_api.route('/audit', methods=['POST'])
def start_audit_command():
    """启动代码审计命令API"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"success": False, "error": "缺少请求数据"}), 400

        # 验证必要参数
        required_fields = ['directory']
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "error": f"缺少必要参数: {field}"}), 400

        # 验证目录是否存在
        target_dir = data.get('directory')
        if not Path(target_dir).exists():
            return jsonify({"success": False, "error": f"目标目录不存在: {target_dir}"}), 400

        # 创建任务
        task_id = task_manager.create_task('audit', data)

        # 在请求上下文中获取app和socketio实例
        app_instance = current_app._get_current_object()
        socketio_instance = getattr(app_instance, '_socketio', None)

        # 在后台执行任务
        def run_async_task():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                logger.info(f"开始执行任务: {task_id}")
                result = loop.run_until_complete(execute_audit_command(task_id, data, socketio_instance))
                # 更新任务结果
                with task_manager._lock:
                    if task_id in task_manager.tasks:
                        task_manager.tasks[task_id].result = result
                        logger.info(f"任务执行完成: {task_id}")
            except Exception as e:
                logger.error(f"任务执行失败: {e}")
                import traceback
                logger.error(traceback.format_exc())

                # 更新任务状态为失败
                task_manager.update_task_status(task_id, TaskStatus.FAILED, f"执行失败: {str(e)}")
            finally:
                loop.close()

        # 启动后台线程
        thread = threading.Thread(target=run_async_task)
        thread.daemon = True
        thread.start()

        return jsonify({
            "success": True,
            "task_id": task_id,
            "message": "代码审计任务已启动"
        })

    except Exception as e:
        logger.error(f"启动审计命令失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@command_api.route('/tasks', methods=['GET'])
def get_tasks():
    """获取所有任务列表"""
    try:
        tasks = task_manager.get_all_tasks()
        return jsonify({
            "success": True,
            "tasks": [task.to_dict() for task in tasks]
        })
    except Exception as e:
        logger.error(f"获取任务列表失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@command_api.route('/tasks/<task_id>', methods=['GET'])
def get_task_status(task_id: str):
    """获取特定任务的状态"""
    try:
        task = task_manager.get_task(task_id)
        if not task:
            return jsonify({"success": False, "error": "任务不存在"}), 404

        return jsonify({
            "success": True,
            "task": task.to_dict()
        })
    except Exception as e:
        logger.error(f"获取任务状态失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@command_api.route('/tasks/<task_id>/logs', methods=['GET'])
def get_task_logs(task_id: str):
    """获取任务日志"""
    try:
        since_line = request.args.get('since', '0')
        try:
            since_line = int(since_line)
        except ValueError:
            since_line = 0

        logs = task_manager.get_task_logs(task_id, since_line)
        return jsonify({
            "success": True,
            "logs": logs,
            "next_line": since_line + len(logs)
        })
    except Exception as e:
        logger.error(f"获取任务日志失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@command_api.route('/tasks/<task_id>/cancel', methods=['POST'])
def cancel_task(task_id: str):
    """取消任务"""
    try:
        success = task_manager.cancel_task(task_id)
        if success:
            return jsonify({"success": True, "message": "任务已取消"})
        else:
            return jsonify({"success": False, "error": "无法取消任务（任务可能已完成或不存在）"}), 400
    except Exception as e:
        logger.error(f"取消任务失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@command_api.route('/tasks/<task_id>/report', methods=['GET'])
def get_task_report_filename(task_id: str):
    """获取任务生成的报告文件名"""
    try:
        filename = task_manager.get_task_result_filename(task_id)
        if filename:
            return jsonify({
                "success": True,
                "filename": filename,
                "has_report": True
            })
        else:
            return jsonify({
                "success": True,
                "filename": None,
                "has_report": False
            })
    except Exception as e:
        logger.error(f"获取任务报告文件名失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
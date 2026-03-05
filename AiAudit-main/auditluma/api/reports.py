"""
报告API模块 - 处理报告生成、历史数据查询等功能
"""

import os
import json
from pathlib import Path
from flask import Blueprint, render_template, jsonify, request
from loguru import logger

from auditluma.visualizer.multi_format_generator import MultiFormatReportGenerator


# 创建Blueprint
reports_api = Blueprint('reports_api', __name__, url_prefix='/api/reports')

# 初始化报告生成器
report_generator = MultiFormatReportGenerator()


def get_history_files():
    """获取history目录中的所有分析数据文件"""
    history_dir = Path("history")
    if not history_dir.exists():
        return []

    files = []
    # 同时搜索 .txt 和 .json 文件
    for pattern in ["Data_*.txt", "Data_*.json"]:
        for file_path in history_dir.glob(pattern):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                # 改进显示名称生成
                stem = file_path.stem
                if stem.startswith("Data_"):
                    # 判断是新格式还是旧格式
                    # 旧格式: Data_YYYYMMDD_HHMMSS (纯数字时间戳)
                    # 新格式: Data_项目名_YYYYMMDD_HHMMSS

                    parts = stem.split("_")
                    if len(parts) >= 3:
                        # 检查最后两部分是否为时间戳格式 (YYYYMMDD_HHMMSS)
                        last_two = "_".join(parts[-2:])
                        if len(parts[-2]) == 8 and parts[-2].isdigit() and len(parts[-1]) == 6 and parts[-1].isdigit():
                            # 新格式：Data_项目名_时间戳
                            project_parts = parts[1:-2]  # 除去"Data"和最后两个时间戳部分
                            if project_parts:
                                project_name = "_".join(project_parts)
                                display_name = f"{project_name} ({last_two})"
                            else:
                                display_name = f"项目 ({last_two})"
                        else:
                            # 项目名中包含下划线的情况，保持原逻辑
                            project_part = "_".join(parts[1:-2]) if len(parts) > 3 else parts[1]
                            time_part = "_".join(parts[-2:])
                            display_name = f"{project_part} ({time_part})"
                    elif len(parts) == 3 and parts[1].isdigit() and len(parts[1]) == 8:
                        # 旧格式: Data_YYYYMMDD_HHMMSS
                        display_name = stem.replace("Data_", "分析数据_")
                    else:
                        # 其他格式
                        display_name = stem.replace("Data_", "")
                else:
                    display_name = stem

                files.append({
                    "filename": file_path.name,
                    "filepath": str(file_path),
                    "display_name": display_name,
                    "analysis_time": data.get("analysis_time", "未知时间"),
                    "vulnerabilities_count": data.get("vulnerabilities_count", 0),
                    "scanned_files": data.get("scan_info", {}).get("scanned_files", 0),
                    "project_name": data.get("scan_info", {}).get("project_name", "未知项目")
                })
            except Exception as e:
                logger.warning(f"读取文件 {file_path} 失败: {e}")

    # 按时间排序，最新的在前
    files.sort(key=lambda x: x["filename"], reverse=True)
    return files


def prepare_report_data(data):
    """准备前端报告渲染所需的数据"""
    try:
        # 检查数据是否为None
        if data is None:
            logger.error("prepare_report_data: 输入数据为None")
            raise ValueError("输入数据为None")

        # 基本信息
        scan_info = data.get("scan_info", {})
        vulnerabilities = data.get("vulnerabilities", [])

        # 从 full_analysis_results 中提取 remediation_data
        full_analysis_results = data.get("full_analysis_results", {})
        remediation_data = full_analysis_results.get("remediation_data")
        if remediation_data is None:
            remediation_data = {}
        remediations = remediation_data.get("remediations", [])

        # 创建修复建议映射 (vulnerability_id -> remediation info)
        remediation_map = {}
        for remediation in remediations:
            vuln_id = remediation.get("vulnerability_id")
            if vuln_id:
                remediation_info = {
                    "specific_remediation": remediation.get("specific_remediation", ""),
                    "general_advice": remediation.get("general_advice", {}),
                    "line_range": remediation.get("line_range", ""),
                    "remediation_file_path": remediation.get("file_path", ""),
                    "remediation_severity": remediation.get("severity", ""),
                    "remediation_type": remediation.get("vulnerability_type", "")
                }
                remediation_map[vuln_id] = remediation_info

        # 统计信息
        severity_stats = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "info": 0
        }

        # 漏洞类型统计
        vuln_type_stats = {}

        # 处理漏洞数据
        processed_vulnerabilities = []
        for vuln in vulnerabilities:
            # 统计严重等级
            severity = vuln.get("severity", "low").lower()
            if severity in severity_stats:
                severity_stats[severity] += 1

            # 统计漏洞类型
            vuln_type = vuln.get("vulnerability_type", "Unknown")
            vuln_type_stats[vuln_type] = vuln_type_stats.get(vuln_type, 0) + 1

            # 处理代码片段
            snippet = vuln.get("snippet", "")
            if isinstance(snippet, list):
                snippet = "\n".join(snippet)

            # 获取漏洞ID并查找对应的修复建议
            vuln_id = vuln.get("id", "")
            remediation_info = remediation_map.get(vuln_id, {})

            processed_vuln = {
                "id": vuln_id,
                "title": vuln.get("title", "未知漏洞"),
                "vulnerability_type": vuln_type,
                "severity": severity,
                "description": vuln.get("description", ""),
                "file_path": vuln.get("file_path", ""),
                "start_line": vuln.get("start_line", 1),
                "end_line": vuln.get("end_line", 1),
                "snippet": snippet,
                "cvss4_score": vuln.get("cvss4_score"),
                "cvss4_vector": vuln.get("cvss4_vector", ""),
                "cvss4_severity": vuln.get("cvss4_severity", ""),
                "cwe_id": vuln.get("cwe_id", ""),
                "owasp_category": vuln.get("owasp_category", ""),
                "confidence": vuln.get("confidence", 0),
                "recommendation": vuln.get("recommendation", ""),
                "specific_remediation": remediation_info.get("specific_remediation", ""),
                "general_advice": remediation_info.get("general_advice", {}),
                "remediation_line_range": remediation_info.get("line_range", ""),
                "remediation_file_path": remediation_info.get("remediation_file_path", ""),
                "references": vuln.get("references", []),
                "metadata": vuln.get("metadata", {})
            }
            processed_vulnerabilities.append(processed_vuln)

        # 按严重程度排序
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        processed_vulnerabilities.sort(key=lambda x: severity_order.get(x["severity"], 5))

        # 返回完整的报告数据
        report_data = {
            "scan_info": {
                "project_name": scan_info.get("project_name", "未知项目"),
                "scan_date": data.get("analysis_time", "未知时间"),
                "scanned_files": scan_info.get("scanned_files", 0),
                "scanned_lines": scan_info.get("scanned_lines", 0),
                "scan_duration": scan_info.get("scan_duration", "未知"),
                "project_hash": scan_info.get("project_hash", ""),
                "architecture_mode": scan_info.get("architecture_mode", ""),
                "actual_architecture": scan_info.get("actual_architecture", "")
            },
            "statistics": {
                "total_vulnerabilities": len(vulnerabilities),
                "severity_distribution": severity_stats,
                "vulnerability_types": vuln_type_stats
            },
            "vulnerabilities": processed_vulnerabilities,
            "dependency_info": data.get("dependency_info", {}),
            "remediation_info": data.get("remediation_info", {}),
            "architecture_info": data.get("architecture_info", {}),
            "full_analysis_results": data.get("full_analysis_results", {}),
            "performance_summary": scan_info.get("performance_summary", {})
        }

        return report_data
    except Exception as e:
        logger.error(f"准备报告数据失败: {e}")
        raise


@reports_api.route('/history')
def get_history():
    """API - 获取历史分析数据列表"""
    try:
        files = get_history_files()
        return jsonify(files)
    except Exception as e:
        logger.error(f"获取历史数据失败: {e}")
        return jsonify({"error": str(e)}), 500


@reports_api.route('/analysis-data')
def get_analysis_data():
    """API - 获取分析数据列表（兼容旧版本）"""
    try:
        files = get_history_files()
        return jsonify({"success": True, "files": files})
    except Exception as e:
        logger.error(f"获取分析数据失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@reports_api.route('/analysis-data/<filename>')
def get_analysis_detail(filename):
    """API - 获取指定分析数据的详细信息"""
    try:
        # 构建完整的文件路径
        data_file_path = Path("history") / filename
        if not data_file_path.exists():
            return jsonify({"error": "数据文件不存在"}), 404

        # 加载分析数据
        with open(data_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return jsonify(data)
    except Exception as e:
        logger.error(f"获取分析详情失败: {e}")
        return jsonify({"error": str(e)}), 500


@reports_api.route('/render-report/<filename>')
def render_report(filename):
    """API - 渲染HTML报告数据，返回前端可直接使用的报告数据"""
    try:
        # URL解码文件名
        from urllib.parse import unquote
        decoded_filename = unquote(filename)
        logger.info(f"尝试渲染报告: {filename} -> {decoded_filename}")

        # 构建完整的文件路径
        data_file_path = Path("history") / decoded_filename
        if not data_file_path.exists():
            logger.error(f"数据文件不存在: {data_file_path}")
            return jsonify({"error": "数据文件不存在"}), 404

        logger.info(f"开始加载文件: {data_file_path}")

        # 加载分析数据
        try:
            with open(data_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if data is None:
                logger.error(f"JSON文件解析结果为None: {decoded_filename}")
                return jsonify({"error": "文件内容为空或解析失败"}), 400

            logger.info(f"文件加载成功，数据类型: {type(data)}, 键: {list(data.keys()) if isinstance(data, dict) else 'not dict'}")

        except json.JSONDecodeError as je:
            logger.error(f"JSON解析失败: {decoded_filename}, 错误: {je}")
            return jsonify({"error": f"JSON格式错误: {str(je)}"}), 400
        except Exception as fe:
            logger.error(f"文件读取失败: {decoded_filename}, 错误: {fe}")
            return jsonify({"error": f"文件读取失败: {str(fe)}"}), 500

        # 处理和标准化数据以便前端渲染
        report_data = prepare_report_data(data)

        return jsonify(report_data)
    except Exception as e:
        logger.error(f"渲染报告数据失败: {e}")
        import traceback
        logger.error(f"详细错误信息: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500


@reports_api.route('/generate-report', methods=['POST'])
def generate_report():
    """API - 生成指定格式的报告"""
    try:
        data = request.get_json()
        data_file = data.get('data_file')
        report_format = data.get('format')

        if not data_file or not report_format:
            return jsonify({"success": False, "error": "缺少必要参数"}), 400

        # 构建完整的文件路径
        data_file_path = Path("history") / data_file
        if not data_file_path.exists():
            return jsonify({"success": False, "error": "数据文件不存在"}), 404

        # 根据格式生成报告
        if report_format == 'txt':
            report_path = report_generator.generate_txt_report(str(data_file_path))
        elif report_format == 'json':
            report_path = report_generator.generate_json_report(str(data_file_path))
        elif report_format == 'excel':
            report_path = report_generator.generate_excel_report(str(data_file_path))
        elif report_format == 'html':
            report_path = report_generator.generate_html_report(str(data_file_path))
        elif report_format == 'word':
            report_path = report_generator.generate_word_report(str(data_file_path))
        else:
            return jsonify({"success": False, "error": f"不支持的格式: {report_format}"}), 400

        return jsonify({
            "success": True,
            "report_path": report_path,
            "message": f"{report_format.upper()}报告生成成功"
        })

    except Exception as e:
        logger.error(f"生成报告失败: {e}")
        return jsonify({"success": False, "error": str(e)}), 500
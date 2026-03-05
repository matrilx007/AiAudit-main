#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
AuditLuma 命令执行API测试脚本
"""

import asyncio
import json
import time
import requests
from pathlib import Path


def test_command_api():
    """测试命令执行API"""
    base_url = "http://localhost:5000"

    print("🧪 开始测试AuditLuma命令执行API")
    print("=" * 50)

    # 测试数据
    test_data = {
        "directory": "./auditluma",  # 使用项目自身目录进行测试
        "output": "./test_reports",
        "workers": 2,
        "architecture": "traditional",  # 使用传统架构减少复杂性
        "skip_deps": True,  # 跳过依赖分析以加快测试
        "skip_remediation": True,  # 跳过修复建议以加快测试
        "skip_cross_file": True,  # 跳过跨文件分析以加快测试
        "enhanced_analysis": False
    }

    try:
        # 1. 测试启动审计任务
        print("1. 🚀 测试启动审计任务...")
        response = requests.post(
            f"{base_url}/api/command/audit",
            json=test_data,
            timeout=30
        )

        if response.status_code != 200:
            print(f"❌ 启动任务失败: HTTP {response.status_code}")
            print(response.text)
            return False

        result = response.json()
        if not result.get("success"):
            print(f"❌ 启动任务失败: {result.get('error')}")
            return False

        task_id = result.get("task_id")
        print(f"✅ 任务已创建，ID: {task_id}")

        # 2. 测试获取任务状态
        print("2. 📊 监控任务状态...")
        max_wait_time = 300  # 最大等待5分钟
        start_time = time.time()

        while time.time() - start_time < max_wait_time:
            # 获取任务状态
            status_response = requests.get(f"{base_url}/api/command/tasks/{task_id}")
            if status_response.status_code == 200:
                status_data = status_response.json()
                if status_data.get("success"):
                    task = status_data.get("task")
                    status = task.get("status")
                    progress = task.get("progress", 0)
                    message = task.get("message", "")

                    print(f"   状态: {status} | 进度: {progress:.1f}% | 消息: {message}")

                    # 获取任务日志
                    logs_response = requests.get(f"{base_url}/api/command/tasks/{task_id}/logs")
                    if logs_response.status_code == 200:
                        logs_data = logs_response.json()
                        if logs_data.get("success"):
                            logs = logs_data.get("logs", [])
                            if logs:
                                print(f"   最新日志: {logs[-1]}")

                    # 检查是否完成
                    if status in ["completed", "failed", "cancelled"]:
                        if status == "completed":
                            print("✅ 任务完成！")

                            # 显示结果摘要
                            result_data = task.get("result")
                            if result_data:
                                summary = result_data.get("analysis_summary", {})
                                print(f"   📁 扫描文件: {summary.get('scanned_files', 0)}")
                                print(f"   📝 代码行数: {summary.get('scanned_lines', 0)}")
                                print(f"   🔍 发现漏洞: {summary.get('vulnerabilities_found', 0)}")
                                print(f"   🏗️ 使用架构: {summary.get('architecture_used', 'unknown')}")
                                print(f"   💾 数据文件: {result_data.get('data_file', 'N/A')}")

                            return True
                        else:
                            print(f"❌ 任务失败，状态: {status}")
                            error = task.get("error")
                            if error:
                                print(f"   错误信息: {error}")
                            return False

            time.sleep(5)  # 每5秒检查一次

        print("⏰ 任务执行超时")
        return False

    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求失败: {e}")
        print("请确保AuditLuma Web服务器正在运行 (python -m auditluma.web.report_server)")
        return False
    except Exception as e:
        print(f"❌ 测试过程中出错: {e}")
        return False


def test_task_management():
    """测试任务管理功能"""
    base_url = "http://localhost:5000"

    print("\n📋 测试任务管理功能...")

    try:
        # 获取所有任务
        response = requests.get(f"{base_url}/api/command/tasks")
        if response.status_code == 200:
            result = response.json()
            if result.get("success"):
                tasks = result.get("tasks", [])
                print(f"✅ 获取到 {len(tasks)} 个任务记录")

                for task in tasks[-3:]:  # 显示最近3个任务
                    print(f"   任务 {task['task_id'][:8]}... | {task['status']} | {task['created_at']}")

                return True
            else:
                print(f"❌ 获取任务失败: {result.get('error')}")
        else:
            print(f"❌ 获取任务失败: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ 测试任务管理时出错: {e}")

    return False


def main():
    """主测试函数"""
    print("🔍 AuditLuma API 功能测试")
    print("=" * 60)

    # 检查目标目录是否存在
    target_dir = Path("./auditluma")
    if not target_dir.exists():
        print(f"❌ 测试目录不存在: {target_dir}")
        print("请在AuditLuma项目根目录下运行此测试脚本")
        return

    success_count = 0
    total_tests = 2

    # 测试命令执行API
    if test_command_api():
        success_count += 1

    # 测试任务管理
    if test_task_management():
        success_count += 1

    # 输出测试结果
    print("\n" + "=" * 60)
    print(f"📊 测试完成: {success_count}/{total_tests} 项测试通过")

    if success_count == total_tests:
        print("🎉 所有测试通过！命令执行功能正常工作")
    else:
        print("⚠️ 部分测试失败，请检查服务器状态和配置")

    print("\n💡 提示:")
    print("- 访问 http://localhost:5000/command-test 查看Web界面测试")
    print("- 使用WebSocket连接可获得实时日志更新")
    print("- 检查 ./test_reports 目录查看生成的报告")


if __name__ == "__main__":
    main()
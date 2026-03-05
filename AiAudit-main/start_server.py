#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
AuditLuma Web API服务器启动脚本
新版本使用模块化架构，支持命令执行和报告生成
"""

from auditluma.web.app import main

if __name__ == '__main__':
    main()
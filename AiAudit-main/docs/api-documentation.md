# AuditLuma API 文档

## 概述

AuditLuma API 提供了一套完整的RESTful接口，用于管理代码安全审计任务、获取分析结果和历史记录。API基于FastAPI构建，提供异步处理能力和完整的OpenAPI文档。

## 基础信息

- **基础URL**: `http://localhost:8000`
- **API版本**: `v1`
- **认证方式**: API Key (可选)
- **数据格式**: JSON
- **字符编码**: UTF-8

## 响应格式

### 成功响应
```json
{
  "success": true,
  "data": {},
  "message": "操作成功",
  "timestamp": "2024-01-01T00:00:00Z"
}
```

### 错误响应
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": {}
  },
  "timestamp": "2024-01-01T00:00:00Z"
}
```

## API 端点

### 1. 系统信息

#### GET /api/v1/health
健康检查接口

**响应示例:**
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "version": "2.0.0",
    "uptime": "123456789",
    "components": {
      "orchestrator": "online",
      "cache": "online",
      "storage": "online"
    }
  }
}
```

#### GET /api/v1/info
获取系统配置信息

**响应示例:**
```json
{
  "success": true,
  "data": {
    "architecture_modes": ["traditional", "hierarchical", "auto"],
    "supported_languages": ["python", "javascript", "java", "go", "c++"],
    "available_models": {
      "openai": ["gpt-4", "gpt-3.5-turbo"],
      "deepseek": ["deepseek-chat"],
      "ollama": ["deepseek-r1:1.5b"]
    },
    "max_file_size": 1000000,
    "max_workers": 20
  }
}
```

#### GET /api/v1/architecture-info
获取架构信息

**响应示例:**
```json
{
  "success": true,
  "data": {
    "current_mode": "hierarchical",
    "layers": {
      "haystack": {
        "enabled": true,
        "orchestrator_type": "ai",
        "status": "healthy"
      },
      "txtai": {"enabled": true, "status": "healthy"},
      "r2r": {"enabled": true, "status": "healthy"},
      "self_rag": {"enabled": true, "status": "healthy"}
    },
    "performance_metrics": {
      "avg_response_time": "2.5s",
      "cache_hit_rate": "85%"
    }
  }
}
```

### 2. 分析任务管理

#### POST /api/v1/analysis/start
启动新的代码分析任务

**请求体:**
```json
{
  "project_path": "/path/to/project",
  "project_name": "MyProject",
  "options": {
    "architecture": "hierarchical",
    "haystack_orchestrator": "ai",
    "workers": 10,
    "skip_deps": false,
    "skip_remediation": false,
    "skip_cross_file": false,
    "enhanced_analysis": true,
    "enable_performance_comparison": false,
    "dry_run": false
  },
  "filters": {
    "include_files": ["*.py", "*.js"],
    "exclude_directories": ["node_modules", "__pycache__"]
  }
}
```

**响应示例:**
```json
{
  "success": true,
  "data": {
    "task_id": "task_12345678-1234-1234-1234-123456789abc",
    "status": "running",
    "created_at": "2024-01-01T10:00:00Z",
    "estimated_duration": "300s",
    "project_info": {
      "name": "MyProject",
      "files_count": 150,
      "lines_count": 15000,
      "hash": "abc123def456"
    }
  }
}
```

#### GET /api/v1/analysis/{task_id}/status
获取分析任务状态

**路径参数:**
- `task_id`: 任务ID

**响应示例:**
```json
{
  "success": true,
  "data": {
    "task_id": "task_12345678-1234-1234-1234-123456789abc",
    "status": "running",
    "progress": {
      "current_step": "security_analysis",
      "completed_steps": ["file_scanning", "code_parsing"],
      "remaining_steps": ["dependency_analysis", "remediation"],
      "percentage": 60
    },
    "started_at": "2024-01-01T10:00:00Z",
    "estimated_completion": "2024-01-01T10:05:00Z",
    "resource_usage": {
      "cpu_percent": 45.5,
      "memory_mb": 512,
      "active_workers": 8
    }
  }
}
```

#### GET /api/v1/analysis/{task_id}/result
获取分析结果

**路径参数:**
- `task_id`: 任务ID

**查询参数:**
- `format`: 响应格式 (json, summary) - 可选，默认为json
- `include_raw`: 是否包含原始数据 - 可选，默认为false

**响应示例:**
```json
{
  "success": true,
  "data": {
    "task_id": "task_12345678-1234-1234-1234-123456789abc",
    "status": "completed",
    "completed_at": "2024-01-01T10:05:30Z",
    "duration": "330s",
    "results": {
      "vulnerabilities": [
        {
          "id": "vuln_001",
          "type": "SQL Injection",
          "severity": "high",
          "confidence": 0.95,
          "file_path": "/src/main.py",
          "line_start": 45,
          "line_end": 47,
          "description": "SQL注入漏洞检测",
          "cvss4_score": 8.5,
          "remediation": {
            "suggestion": "使用参数化查询",
            "code_example": "cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))"
          }
        }
      ],
      "statistics": {
        "total_vulnerabilities": 5,
        "by_severity": {
          "critical": 1,
          "high": 2,
          "medium": 1,
          "low": 1
        },
        "by_type": {
          "SQL Injection": 2,
          "XSS": 1,
          "Path Traversal": 2
        }
      },
      "scan_info": {
        "scanned_files": 150,
        "scanned_lines": 15000,
        "architecture_used": "hierarchical",
        "project_hash": "abc123def456"
      }
    }
  }
}
```

#### DELETE /api/v1/analysis/{task_id}
取消或删除分析任务

**路径参数:**
- `task_id`: 任务ID

**响应示例:**
```json
{
  "success": true,
  "data": {
    "task_id": "task_12345678-1234-1234-1234-123456789abc",
    "status": "cancelled",
    "cancelled_at": "2024-01-01T10:02:30Z"
  }
}
```

#### GET /api/v1/analysis/tasks
获取分析任务列表

**查询参数:**
- `status`: 过滤状态 (running, completed, failed, cancelled) - 可选
- `limit`: 返回数量限制 - 可选，默认为50，最大100
- `offset`: 偏移量 - 可选，默认为0
- `sort`: 排序方式 (created_at, completed_at) - 可选，默认为created_at
- `order`: 排序顺序 (asc, desc) - 可选，默认为desc

**响应示例:**
```json
{
  "success": true,
  "data": {
    "tasks": [
      {
        "task_id": "task_12345678-1234-1234-1234-123456789abc",
        "project_name": "MyProject",
        "status": "completed",
        "created_at": "2024-01-01T10:00:00Z",
        "completed_at": "2024-01-01T10:05:30Z",
        "duration": "330s",
        "vulnerabilities_count": 5,
        "files_count": 150
      }
    ],
    "total": 25,
    "limit": 50,
    "offset": 0
  }
}
```

### 3. 历史记录管理

#### GET /api/v1/history
获取历史分析记录

**查询参数:**
- `project_name`: 项目名称过滤 - 可选
- `start_date`: 开始日期 (YYYY-MM-DD) - 可选
- `end_date`: 结束日期 (YYYY-MM-DD) - 可选
- `limit`: 返回数量限制 - 可选，默认为50
- `offset`: 偏移量 - 可选，默认为0

**响应示例:**
```json
{
  "success": true,
  "data": {
    "records": [
      {
        "id": "hist_001",
        "filename": "Data_MyProject_20240101_100530.txt",
        "project_name": "MyProject",
        "analysis_time": "2024-01-01T10:05:30Z",
        "vulnerabilities_count": 5,
        "scanned_files": 150,
        "scanned_lines": 15000,
        "duration": "330s",
        "architecture": "hierarchical",
        "file_size": 1024576
      }
    ],
    "total": 10,
    "limit": 50,
    "offset": 0
  }
}
```

#### GET /api/v1/history/{record_id}
获取特定历史记录详情

**路径参数:**
- `record_id`: 历史记录ID

**响应示例:**
```json
{
  "success": true,
  "data": {
    "id": "hist_001",
    "filename": "Data_MyProject_20240101_100530.txt",
    "project_name": "MyProject",
    "analysis_time": "2024-01-01T10:05:30Z",
    "scan_info": {
      "scanned_files": 150,
      "scanned_lines": 15000,
      "duration": "330s",
      "architecture": "hierarchical"
    },
    "vulnerabilities": [
      {
        "id": "vuln_001",
        "type": "SQL Injection",
        "severity": "high",
        "file_path": "/src/main.py",
        "description": "SQL注入漏洞检测"
      }
    ],
    "statistics": {
      "total_vulnerabilities": 5,
      "by_severity": {
        "critical": 1,
        "high": 2,
        "medium": 1,
        "low": 1
      }
    }
  }
}
```

#### DELETE /api/v1/history/{record_id}
删除历史记录

**路径参数:**
- `record_id`: 历史记录ID

**响应示例:**
```json
{
  "success": true,
  "data": {
    "id": "hist_001",
    "deleted_at": "2024-01-01T11:00:00Z"
  }
}
```

### 4. 报告生成

#### POST /api/v1/reports/generate
生成报告

**请求体:**
```json
{
  "data_source": "task_12345678-1234-1234-1234-123456789abc",
  "source_type": "task_id",
  "format": "html",
  "options": {
    "include_remediation": true,
    "include_dependency_graph": true,
    "include_charts": true,
    "template": "default"
  }
}
```

**响应示例:**
```json
{
  "success": true,
  "data": {
    "report_id": "report_87654321-4321-4321-4321-987654321abc",
    "format": "html",
    "file_path": "/reports/MyProject_20240101_100530.html",
    "file_size": 2048576,
    "generated_at": "2024-01-01T10:10:00Z",
    "download_url": "/api/v1/reports/report_87654321-4321-4321-4321-987654321abc/download"
  }
}
```

#### GET /api/v1/reports/{report_id}/download
下载报告

**路径参数:**
- `report_id`: 报告ID

**响应**: 文件下载流

#### GET /api/v1/reports
获取报告列表

**查询参数:**
- `format`: 报告格式过滤 - 可选
- `limit`: 返回数量限制 - 可选，默认为50
- `offset`: 偏移量 - 可选，默认为0

**响应示例:**
```json
{
  "success": true,
  "data": {
    "reports": [
      {
        "report_id": "report_87654321-4321-4321-4321-987654321abc",
        "project_name": "MyProject",
        "format": "html",
        "file_size": 2048576,
        "generated_at": "2024-01-01T10:10:00Z",
        "download_url": "/api/v1/reports/report_87654321-4321-4321-4321-987654321abc/download"
      }
    ],
    "total": 15,
    "limit": 50,
    "offset": 0
  }
}
```

### 5. 配置管理

#### GET /api/v1/config
获取当前配置

**响应示例:**
```json
{
  "success": true,
  "data": {
    "global": {
      "language": "zh-CN",
      "default_architecture": "hierarchical"
    },
    "hierarchical_rag_models": {
      "enabled": true,
      "haystack": {
        "orchestrator_type": "ai",
        "default_model": "gpt-4@openai"
      }
    },
    "project": {
      "max_file_size": 1000000,
      "max_batch_size": 20
    }
  }
}
```

#### PUT /api/v1/config
更新配置

**请求体:**
```json
{
  "global": {
    "default_architecture": "hierarchical"
  },
  "hierarchical_rag_models": {
    "haystack": {
      "orchestrator_type": "ai"
    }
  }
}
```

**响应示例:**
```json
{
  "success": true,
  "data": {
    "updated_fields": ["global.default_architecture", "hierarchical_rag_models.haystack.orchestrator_type"],
    "updated_at": "2024-01-01T10:15:00Z"
  }
}
```

#### POST /api/v1/config/migrate
配置迁移

**响应示例:**
```json
{
  "success": true,
  "data": {
    "migration_result": {
      "backup_path": "/config/config.yaml.backup.20240101_101500",
      "changes": ["Added hierarchical_rag_models section", "Updated model specifications"],
      "warnings": ["Some deprecated options removed"]
    }
  }
}
```

### 6. 监控和统计

#### GET /api/v1/metrics
获取系统指标

**响应示例:**
```json
{
  "success": true,
  "data": {
    "system": {
      "cpu_usage": 45.5,
      "memory_usage": 65.2,
      "disk_usage": 78.1
    },
    "application": {
      "active_tasks": 3,
      "completed_tasks_today": 25,
      "average_task_duration": "245s",
      "cache_hit_rate": 85.5
    },
    "performance": {
      "avg_response_time": "2.5s",
      "requests_per_minute": 12.5,
      "error_rate": 0.01
    }
  }
}
```

#### GET /api/v1/statistics
获取使用统计

**查询参数:**
- `period`: 统计周期 (day, week, month) - 可选，默认为week

**响应示例:**
```json
{
  "success": true,
  "data": {
    "period": "week",
    "start_date": "2023-12-25",
    "end_date": "2024-01-01",
    "tasks": {
      "total": 45,
      "completed": 42,
      "failed": 2,
      "cancelled": 1
    },
    "vulnerabilities": {
      "total_found": 156,
      "by_severity": {
        "critical": 12,
        "high": 35,
        "medium": 78,
        "low": 31
      },
      "most_common_types": [
        {"type": "SQL Injection", "count": 25},
        {"type": "XSS", "count": 18},
        {"type": "Path Traversal", "count": 15}
      ]
    },
    "projects": {
      "total_analyzed": 25,
      "average_files_per_project": 245,
      "average_duration": "180s"
    }
  }
}
```

## WebSocket 接口

### 实时任务状态更新

**连接URL**: `ws://localhost:8000/ws/tasks/{task_id}`

**消息格式:**
```json
{
  "type": "status_update",
  "task_id": "task_12345678-1234-1234-1234-123456789abc",
  "status": "running",
  "progress": 65,
  "current_step": "dependency_analysis",
  "timestamp": "2024-01-01T10:03:15Z"
}
```

### 系统事件推送

**连接URL**: `ws://localhost:8000/ws/events`

**消息格式:**
```json
{
  "type": "system_event",
  "event": "task_completed",
  "data": {
    "task_id": "task_12345678-1234-1234-1234-123456789abc",
    "project_name": "MyProject",
    "vulnerabilities_count": 5
  },
  "timestamp": "2024-01-01T10:05:30Z"
}
```

## 错误代码

| 代码 | 描述 |
|------|------|
| `INVALID_REQUEST` | 请求参数无效 |
| `UNAUTHORIZED` | 未授权访问 |
| `FORBIDDEN` | 访问被拒绝 |
| `NOT_FOUND` | 资源不存在 |
| `CONFLICT` | 资源冲突 |
| `VALIDATION_ERROR` | 数据验证失败 |
| `PROCESSING_ERROR` | 处理过程出错 |
| `STORAGE_ERROR` | 存储操作失败 |
| `CONFIG_ERROR` | 配置错误 |
| `RATE_LIMIT_EXCEEDED` | 请求频率超限 |
| `INTERNAL_ERROR` | 内部服务器错误 |

## 认证

### API Key 认证

在请求头中包含API Key：

```http
Authorization: Bearer your-api-key-here
```

### 获取API Key

通过配置文件或管理员接口获取API Key。

## 限流

- 每个API Key每分钟最多100次请求
- 分析任务启动每小时最多10次
- WebSocket连接每个客户端最多5个并发连接

## SDK 和工具

### Python SDK 示例

```python
import asyncio
from auditluma_client import AuditLumaClient

async def main():
    client = AuditLumaClient(
        base_url="http://localhost:8000",
        api_key="your-api-key"
    )

    # 启动分析
    task = await client.start_analysis(
        project_path="/path/to/project",
        options={
            "architecture": "hierarchical",
            "enhanced_analysis": True
        }
    )

    # 等待完成
    result = await client.wait_for_completion(task.task_id)

    # 生成报告
    report = await client.generate_report(
        task.task_id,
        format="html"
    )

    print(f"分析完成，发现 {len(result.vulnerabilities)} 个漏洞")
    print(f"报告已生成：{report.download_url}")

asyncio.run(main())
```

## 部署说明

### 生产环境配置

1. **环境变量配置**
```bash
export AUDITLUMA_ENV=production
export AUDITLUMA_API_KEY=your-secret-key
export AUDITLUMA_DB_URL=sqlite:///auditluma.db
export AUDITLUMA_REDIS_URL=redis://localhost:6379
```

2. **Docker 部署**
```bash
docker run -d \
  --name auditluma-api \
  -p 8000:8000 \
  -v /path/to/config:/app/config \
  -v /path/to/data:/app/data \
  auditluma:latest
```

3. **负载均衡配置**
```nginx
upstream auditluma_backend {
    server 127.0.0.1:8000;
    server 127.0.0.1:8001;
}

server {
    listen 80;
    server_name api.auditluma.com;

    location / {
        proxy_pass http://auditluma_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 更新日志

### v1.0.0 (2024-01-01)
- 初始API版本发布
- 支持基础分析功能
- 提供历史记录管理
- 实现报告生成功能

### 计划功能 (v1.1.0)
- 批量分析支持
- 分析结果对比功能
- 自定义规则配置
- 高级过滤和搜索
- 团队协作功能
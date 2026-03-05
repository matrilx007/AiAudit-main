# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

AuditLuma is an advanced AI-powered code security audit system built in Python. It uses a hierarchical RAG (Retrieval-Augmented Generation) architecture with four layers: Haystack orchestration, txtai knowledge retrieval, R2R context enhancement, and Self-RAG validation. The system provides comprehensive code analysis, vulnerability detection, and automated remediation suggestions.

## Development Commands

### Basic Usage
```bash
# Install dependencies
pip install -r requirements.txt

# Run analysis on a project (most common usage)
python main.py -d ./target-project -o ./reports

# Use hierarchical RAG architecture (recommended for larger projects)
python main.py --architecture hierarchical --haystack-orchestrator ai -d ./target-project

# Run tests (install pytest first: pip install pytest)
python -m pytest tests/ -v

# For web component linting (if working on web interface)
cd web && npm run lint

# Start web interface for report generation and command execution
python -m auditluma.web.app
# OR use the simplified launcher
python start_server.py

# Test command execution API functionality
python test_command_api.py

# Check architecture information
python main.py --show-architecture-info

# Migrate configuration to new format
python main.py --config-migrate
```

### Development and Testing
```bash
# Dry run mode (validate without executing analysis)
python main.py --dry-run -d ./target-project

# Enable verbose logging for debugging
python main.py --verbose -d ./target-project

# Performance comparison between architectures
python main.py --enable-performance-comparison -d ./target-project

# Traditional architecture (for smaller projects)
python main.py --architecture traditional -d ./target-project
```

## Architecture Overview

### Hierarchical RAG Architecture (Recommended)
The system uses a four-layer intelligent architecture:

1. **Haystack Orchestration Layer** - Intelligent task decomposition and result integration
   - Haystack-AI Orchestrator (AI-driven, recommended)
   - Traditional Orchestrator (rule-based fallback)

2. **txtai Knowledge Retrieval Layer** - Semantic search and knowledge graph construction

3. **R2R Context Enhancement Layer** - Dynamic context expansion and dependency tracking

4. **Self-RAG Validation Layer** - Multi-model cross-validation and false positive filtering

### Key Components

- **Agent Orchestrator** (`auditluma/orchestrator.py`) - Main workflow coordinator
- **Multi-Agent System** (`auditluma/agents/`) - Specialized agents for different analysis tasks
- **Code Analyzers** (`auditluma/analyzers/`) - Cross-file and dataflow analysis components
- **RAG Systems** (`auditluma/rag/`) - Knowledge retrieval and validation systems
- **Configuration Manager** (`auditluma/config.py`) - Centralized configuration handling
- **Web Interface** (`auditluma/web/`) - Report generation and visualization

## Configuration

### Primary Configuration
- Main config: `config/config.yaml`
- Hierarchical RAG config: `config/hierarchical_rag_config.yaml`
- Additional configs in `config/` directory

### Model Configuration
The system supports multiple LLM providers with automatic provider detection:
- OpenAI (including compatible APIs)
- DeepSeek
- Qwen (Alibaba)
- Zhipu AI
- Ollama (local models)

Model specification format: `model@provider` (e.g., `gpt-4@openai`, `deepseek-chat@deepseek`)

### Architecture Selection
- `--architecture auto` - Automatic selection based on project size (default)
- `--architecture hierarchical` - Use hierarchical RAG (recommended for >100 files)
- `--architecture traditional` - Use traditional RAG (suitable for smaller projects)

## Code Structure

### Core Modules
- `auditluma/agents/` - Multi-agent system components
- `auditluma/analyzers/` - Code analysis engines
- `auditluma/rag/` - RAG implementation layers
- `auditluma/orchestrator/` - Workflow orchestration
- `auditluma/models/` - Data models and CVSS scoring
- `auditluma/components/` - Shared components and utilities
- `auditluma/monitoring/` - Performance and quality monitoring
- `auditluma/api/` - REST API modules (command, reports, tasks)
- `auditluma/web/` - Web application and server
- `web/` - Frontend React application

### Entry Points
- `main.py` - Primary CLI interface
- `auditluma/web/app.py` - Main web application server
- `start_server.py` - Simplified server launcher
- `auditluma/scanner.py` - Code scanning functionality
- `test_command_api.py` - API testing script

## Development Guidelines

### Working with the Codebase
1. **Configuration Changes**: Always validate configuration changes with `--show-architecture-info`
2. **Testing Changes**: Use `--dry-run` mode to test without executing full analysis
3. **Performance**: Enable `--enable-performance-comparison` when optimizing
4. **Debugging**: Use `--verbose` for detailed logging
5. **Development Dependencies**: Install development tools with `pip install pytest black flake8 mypy` (see commented lines in requirements.txt)

### Adding New Features
- Follow the multi-agent pattern in `auditluma/agents/`
- Implement proper async/await patterns for performance
- Add configuration options to `config/config.yaml`
- Update model specifications in hierarchical RAG config as needed

### Common Patterns
- **LLM Integration**: Use `auditluma.utils.init_llm_client()` with model specs
- **Async Processing**: Most analysis operations are async for performance
- **Error Handling**: Implement graceful fallbacks between architectures
- **Caching**: Utilize hierarchical caching for performance optimization

## File Analysis Support

The system analyzes code in the following languages:
- Python (.py)
- JavaScript/TypeScript (.js, .jsx, .ts, .tsx)
- Java (.java)
- C/C++ (.c, .cpp, .h, .hpp)
- C# (.cs)
- Go (.go)
- PHP (.php)
- Ruby (.rb)
- And many others

## Web Interface and Command Execution

### Web Services
The system provides both report generation and command execution through a unified web interface:

- **Report Generation**: Browse and generate reports from historical analysis data
- **Command Execution API**: Execute code audits through REST API with real-time logging
- **WebSocket Support**: Real-time task monitoring and log streaming

### API Endpoints
- `POST /api/command/audit` - Start a new code audit task
- `GET /api/command/tasks` - List all tasks
- `GET /api/command/tasks/{task_id}` - Get task status
- `GET /api/command/tasks/{task_id}/logs` - Get task logs
- `POST /api/command/tasks/{task_id}/cancel` - Cancel a running task
- `GET /api/reports/history` - Get historical analysis data
- `GET /api/reports/analysis-data/{filename}` - Get analysis details
- `POST /api/reports/generate-report` - Generate reports in various formats

### Web Interface Access
- **Main Interface**: http://localhost:5000 (report generation)
- **Command Test Page**: http://localhost:5000/command-test (API testing)
- **WebSocket Endpoint**: ws://localhost:5000 (real-time updates)

### Testing Command Execution
Use the provided test script to validate API functionality:
```bash
# Ensure web server is running first
python -m auditluma.web.app
# OR use the simplified launcher
python start_server.py

# In another terminal, run the test
python test_command_api.py
```

### Frontend Development
The frontend is a React TypeScript application located in the `web/` directory:
```bash
# Install frontend dependencies
cd web && npm install

# Start frontend development server
cd web && npm run dev

# Build frontend for production
cd web && npm run build

# Lint frontend code
cd web && npm run lint
```

### Report Generation
- Reports saved to `./reports/` by default (configurable with `-o`)
- Historical data stored in `./history/` directory
- Multiple formats: HTML, PDF, JSON
- Web interface available via `python -m auditluma.web.report_server`

### Data Persistence
- Analysis results automatically saved to `history/` directory
- Project hashes used for caching and deduplication
- Dependency graphs and visualizations generated when enabled

## Performance Considerations

### Architecture Selection Guidelines
- **Small projects (<100 files)**: Use traditional architecture
- **Medium projects (100-1000 files)**: Use hierarchical architecture
- **Large projects (>1000 files)**: Use hierarchical with all optimizations

### Optimization Options
- `--disable-caching` - Disable caching for testing
- `--disable-monitoring` - Disable performance monitoring
- `--workers N` - Adjust parallel processing threads
- `--auto-switch-threshold N` - Configure auto architecture switching

## Common Issues

### Architecture Problems
- If Haystack-AI orchestrator fails, system automatically falls back to traditional orchestrator
- Use `--haystack-orchestrator traditional` to force traditional orchestration
- Check API keys and network connectivity for AI orchestrator issues

### Performance Issues
- Reduce `--workers` count for memory-constrained environments
- Enable caching for repeated analysis of same codebase
- Use traditional architecture for simple projects

### Configuration Issues
- Run `--config-migrate` to upgrade from older config formats
- Validate configuration with `--show-architecture-info`
- Check model specifications follow `model@provider` format

## Security Considerations

This is a defensive security tool designed for:
- Code vulnerability detection
- Security audit reporting
- Remediation recommendations
- Compliance checking

The system does NOT assist with offensive security tasks or malicious code development.
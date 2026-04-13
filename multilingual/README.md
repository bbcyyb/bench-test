# SWE-bench 多语言版

一个用于评估AI模型在Java和TypeScript项目上代码修复能力的多语言AI编码基准测试系统。

## 概述

SWE-bench 多语言版扩展了原始的SWE-bench框架，支持Java和TypeScript项目。它提供了一个标准化的评估流水线，用于评估AI模型在多种编程语言上的代码修复能力。

## 特性

- **多语言支持**：Java和TypeScript项目评估
- **数据集集成**：从Hugging Face加载Multi-SWE-bench数据集
- **Docker化环境**：为每个项目提供隔离的测试环境
- **自动化补丁应用**：将AI生成的补丁应用到目标代码库
- **测试执行**：在受控环境中运行项目测试
- **评估指标**：计算解决率、测试通过率等指标
- **并行执行**：支持并发评估多个实例
- **标准化输出**：JSON、CSV和排行榜格式导出

## 安装

### 先决条件

- Python 3.8+
- Docker
- Git

### 从源码安装

```bash
git clone https://github.com/swe-bench/swe-bench-multilingual.git
cd swe-bench-multilingual
pip install -e .
```

### 使用pip安装

```bash
pip install swe-bench-multilingual
```

## 快速开始

### 快速功能测试
运行快速测试脚本验证系统核心功能：
```bash
python quick_test.py
```

### 完整使用流程
1. **加载数据集**：
```bash
swe-bench-multilingual dataset load --language java
```

2. **运行评估**：
```bash
swe-bench-multilingual evaluate --model gpt-4 --language java --instances 10
```

3. **生成报告**：
```bash
swe-bench-multilingual report generate --format json
```

## 使用方法

### 命令行界面

主要入口点是 `swe-bench-multilingual` 命令：

```bash
swe-bench-multilingual --help
```

可用子命令：
- `dataset`：数据集加载和管理
- `evaluate`：运行基准测试评估
- `report`：生成评估报告
- `environment`：管理Docker环境
- `config`：配置管理

### Python API

```python
from swe_bench_multilingual import BenchmarkRunner

# 创建基准测试运行器
runner = BenchmarkRunner(language="java")

# 加载数据集
dataset = runner.load_dataset()

# 运行评估
results = runner.evaluate(model="gpt-4", instances=10)

# 生成报告
report = runner.generate_report(results)
```

## 配置

配置可以通过以下方式提供：
- 环境变量
- 配置文件 (`config.yaml`)
- 命令行参数

示例配置文件：
```yaml
docker:
  memory_limit: "4g"
  cpu_limit: 2
  network_mode: "bridge"

evaluation:
  timeout_seconds: 300
  max_retries: 3
  parallel_workers: 4

cache:
  dataset_path: "./cache/datasets"
  docker_images_path: "./cache/images"
```

## 数据集

系统使用来自Hugging Face的Multi-SWE-bench数据集，包含：
- 来自GitHub的Java和TypeScript项目
- 真实世界的问题和补丁
- 测试规范（F2P和P2P测试）

## 架构

系统采用模块化架构：

1. **数据集加载器**：加载和过滤Multi-SWE-bench数据集
2. **环境管理器**：为Java/TypeScript创建Docker环境
3. **补丁应用器**：将补丁应用到目标代码库
4. **测试执行器**：在隔离环境中运行测试
5. **指标计算器**：计算评估指标
6. **报告生成器**：创建评估报告

## 开发

### 设置开发环境

```bash
git clone https://github.com/swe-bench/swe-bench-multilingual.git
cd swe-bench-multilingual
python -m venv venv
source venv/bin/activate
pip install -e ".[dev]"
```

### 运行测试

```bash
pytest tests/ -v
```

### 代码质量

```bash
black src/
isort src/
mypy src/
ruff check src/
```

### 项目结构
了解项目组织方式，请参考 [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md)。

## 贡献

请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解我们的行为准则和提交拉取请求的流程。

### 中文贡献指南
我们提供了中文版本的贡献指南：[CONTRIBUTING_CN.md](CONTRIBUTING_CN.md)，包含详细的中文说明和开发指南。

### 测试指南
在进行贡献之前，请参考我们的详细测试指南：[TESTING_GUIDE.md](TESTING_GUIDE.md)，了解如何测试Java和TypeScript评估环境。

## 许可证

本项目采用MIT许可证 - 详见 [LICENSE](LICENSE) 文件。

## 引用

如果您在研究中使用了SWE-bench多语言版，请引用：

```bibtex
@software{swe_bench_multilingual,
  title = {SWE-bench多语言版：多语言AI编码基准测试},
  author = {SWE-bench团队},
  year = {2024},
  url = {https://github.com/swe-bench/swe-bench-multilingual}
}
```

## 致谢

- 原始SWE-bench团队的基础工作
- Hugging Face提供数据集托管
- 所有项目的贡献者和用户
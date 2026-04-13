# 项目结构说明

## 目录结构

```
swe-bench-multilingual/
├── src/                          # 源代码目录
│   └── swe_bench_multilingual/   # 主包
│       ├── core/                 # 核心工具模块
│       │   ├── __init__.py
│       │   ├── config.py         # 配置管理
│       │   ├── logging.py        # 日志系统
│       │   ├── exceptions.py     # 异常处理
│       │   └── utils.py          # 工具函数
│       ├── dataset/              # 数据集模块
│       │   ├── __init__.py
│       │   └── loader.py         # 数据集加载器
│       ├── environment/          # 评估环境模块
│       │   ├── __init__.py
│       │   ├── java_builder_system.py      # Java构建系统
│       │   ├── java_test_framework.py      # Java测试框架
│       │   ├── java_environment_manager.py # Java环境管理器
│       │   ├── typescript_package_manager.py # TypeScript包管理器
│       │   ├── typescript_builder_system.py # TypeScript构建系统
│       │   ├── maven_detector.py           # Maven项目检测器
│       │   ├── gradle_detector.py          # Gradle项目检测器
│       │   └── repository.py               # Git仓库管理
│       └── cli.py               # 命令行接口
├── tests/                       # 测试文件
│   ├── __init__.py
│   ├── test_java_builder_system.py
│   ├── test_java_test_framework.py
│   ├── test_java_environment_manager.py
│   ├── test_typescript_package_manager.py
│   ├── unit/                   # 单元测试
│   ├── integration/            # 集成测试
│   └── e2e/                    # 端到端测试
├── cache/                      # 缓存目录（自动创建）
│   ├── datasets/              # 数据集缓存
│   ├── images/                # Docker镜像缓存
│   ├── repos/                 # Git仓库缓存
│   └── results/               # 结果缓存
├── docs/                       # 文档目录
├── scripts/                    # 脚本目录
├── pyproject.toml             # 项目配置
├── README.md                  # 项目说明（中文）
├── README_EN.md               # 英文说明（可选）
├── CONTRIBUTING.md            # 贡献指南（英文）
├── CONTRIBUTING_CN.md         # 贡献指南（中文）
├── TESTING_GUIDE.md           # 详细测试指南
├── PROJECT_STRUCTURE.md       # 项目结构说明（本文档）
├── quick_test.py              # 快速测试脚本
├── run_full_test.py           # 完整测试套件
└── LICENSE                    # 许可证文件
```

## 核心模块说明

### 1. 核心工具模块 (`core/`)
- **config.py**: 配置管理，支持YAML配置文件和环境变量
- **logging.py**: 日志系统，支持控制台和文件输出
- **exceptions.py**: 异常处理，定义项目特定的错误类
- **utils.py**: 工具函数，提供通用功能

### 2. 数据集模块 (`dataset/`)
- **loader.py**: 数据集加载器，从Hugging Face加载Multi-SWE-bench数据集
  - 支持流式加载和缓存
  - 支持按语言过滤
  - 支持离线模式

### 3. 评估环境模块 (`environment/`)
#### Java相关模块
- **java_builder_system.py**: Java构建系统，支持Maven和Gradle
- **java_test_framework.py**: Java测试框架检测器，支持JUnit、TestNG等
- **java_environment_manager.py**: Java环境管理器，协调整个评估流程
- **maven_detector.py**: Maven项目检测器
- **gradle_detector.py**: Gradle项目检测器

#### TypeScript相关模块
- **typescript_package_manager.py**: TypeScript包管理器检测器，支持npm、yarn、pnpm
- **typescript_builder_system.py**: TypeScript构建系统

#### 通用模块
- **repository.py**: Git仓库管理器，提供克隆、检出、应用补丁等功能

### 4. 命令行接口 (`cli.py`)
基于Click框架的命令行接口，提供以下子命令：
- `dataset`: 数据集加载和管理
- `evaluate`: 运行基准测试评估
- `report`: 生成评估报告
- `environment`: 管理Docker环境
- `config`: 配置管理

## 测试文件说明

### 1. 单元测试 (`tests/unit/`)
测试单个模块的功能

### 2. 集成测试 (`tests/integration/`)
测试模块之间的集成

### 3. 端到端测试 (`tests/e2e/`)
测试完整的工作流程

### 4. 特定模块测试
- `test_java_builder_system.py`: Java构建系统测试
- `test_java_test_framework.py`: Java测试框架测试
- `test_java_environment_manager.py`: Java环境管理器测试
- `test_typescript_package_manager.py`: TypeScript包管理器测试

## 配置文件说明

### `pyproject.toml`
项目的主要配置文件，包含：
- 项目元数据（名称、版本、描述）
- 依赖项列表
- 开发依赖项
- 工具配置（Black、isort、mypy、ruff、pytest）

### 环境变量
系统支持以下环境变量：
- `MODEL_API_KEY`: AI模型的API密钥
- `GITHUB_TOKEN`: GitHub访问令牌
- `HTTP_PROXY`/`HTTPS_PROXY`: 代理设置

## 缓存目录说明

### `cache/datasets/`
存储从Hugging Face下载的数据集缓存

### `cache/images/`
存储Docker镜像缓存

### `cache/repos/`
存储克隆的Git仓库

### `cache/results/`
存储评估结果

## 文档文件说明

### `README.md`
项目的主要说明文档（中文）

### `CONTRIBUTING.md` / `CONTRIBUTING_CN.md`
贡献指南（英文/中文）

### `TESTING_GUIDE.md`
详细的测试指南，包含逐步测试说明

### `PROJECT_STRUCTURE.md`
项目结构说明（本文档）

## 使用流程

### 开发流程
1. 设置开发环境
2. 运行快速测试：`python quick_test.py`
3. 运行完整测试：`python run_full_test.py`
4. 参考测试指南进行详细测试

### 评估流程
1. 加载数据集
2. 设置评估环境
3. 运行评估
4. 生成报告

## 扩展指南

### 添加新语言支持
1. 在`environment/`目录下创建新的语言模块
2. 实现相应的构建系统和测试框架
3. 更新配置文件和命令行接口
4. 添加测试

### 添加新功能
1. 遵循现有的代码风格
2. 添加适当的测试
3. 更新相关文档
4. 确保向后兼容性

## 维护说明

### 代码质量
- 使用Black进行代码格式化
- 使用isort进行导入排序
- 使用mypy进行类型检查
- 使用ruff进行代码检查

### 版本管理
- 使用语义化版本控制
- 维护CHANGELOG
- 定期更新依赖项

### 文档维护
- 保持文档与代码同步
- 提供中文和英文文档
- 定期更新示例和指南
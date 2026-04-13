# 贡献指南 - SWE-bench 多语言版

我们欢迎您的贡献！我们希望让贡献SWE-bench多语言版尽可能简单和透明，无论是：

- 报告错误
- 讨论代码的当前状态
- 提交修复
- 提出新功能
- 成为维护者

## 我们使用GitHub进行开发
我们使用GitHub来托管代码、跟踪问题和功能请求，以及接受拉取请求。

## 我们使用 [GitHub Flow](https://guides.github.com/introduction/flow/index.html)
拉取请求是向代码库提出更改的最佳方式。我们积极欢迎您的拉取请求：

1. 分叉仓库并从 `main` 分支创建您的分支。
2. 如果您添加了应该测试的代码，请添加测试。
3. 如果您更改了API，请更新文档。
4. 确保测试套件通过。
5. 确保您的代码通过代码检查。
6. 提交拉取请求！

## 您的所有贡献都将遵循MIT软件许可证
当您提交代码更改时，您的提交将被理解为遵循与项目相同的[MIT许可证](LICENSE)。如果有任何疑问，请随时联系维护者。

## 使用GitHub的[问题跟踪器](https://github.com/swe-bench/swe-bench-multilingual/issues)报告错误
我们使用GitHub问题来跟踪公共错误。通过[打开新问题](https://github.com/swe-bench/swe-bench-multilingual/issues/new)报告错误；就这么简单！

## 编写详细、有背景信息和示例代码的错误报告

**优秀的错误报告**通常包含：

- 快速摘要和/或背景信息
- 重现步骤
  - 要具体！
  - 如果可能，提供示例代码。
- 您期望会发生什么
- 实际发生了什么
- 备注（可能包括您认为这可能发生的原因，或您尝试过但无效的方法）

## 使用一致的编码风格

* 我们使用 [Black](https://github.com/psf/black) 进行代码格式化
* 我们使用 [isort](https://github.com/PyCQA/isort) 进行导入排序
* 我们使用 [mypy](https://github.com/python/mypy) 进行类型检查
* 我们使用 [ruff](https://github.com/astral-sh/ruff) 进行代码检查

您可以使用以下命令运行格式化和代码检查工具：
```bash
black src/
isort src/
mypy src/
ruff check src/
```

## 开发环境设置

### 1. 克隆仓库
```bash
git clone https://github.com/swe-bench/swe-bench-multilingual.git
cd swe-bench-multilingual
```

### 2. 创建虚拟环境
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows
```

### 3. 安装依赖
```bash
pip install -e ".[dev]"
```

### 4. 运行测试
```bash
pytest tests/ -v
```

### 5. 运行代码检查
```bash
black src/
isort src/
mypy src/
ruff check src/
```

## 代码结构

```
swe-bench-multilingual/
├── src/
│   └── swe_bench_multilingual/
│       ├── core/           # 核心工具模块
│       ├── dataset/        # 数据集加载和解析
│       ├── environment/    # 评估环境模块
│       └── cli.py          # 命令行接口
├── tests/                  # 测试文件
├── pyproject.toml         # 项目配置
├── README.md              # 项目说明
└── CONTRIBUTING.md        # 贡献指南
```

## 添加新功能

### 1. 创建功能分支
```bash
git checkout -b feature/your-feature-name
```

### 2. 实现功能
- 遵循现有的代码风格
- 添加适当的测试
- 更新相关文档

### 3. 运行测试和代码检查
```bash
pytest tests/ -v
black src/
isort src/
mypy src/
ruff check src/
```

### 4. 提交更改
```bash
git add .
git commit -m "feat: 添加新功能描述"
```

### 5. 推送并创建拉取请求
```bash
git push origin feature/your-feature-name
```

## 提交消息规范

我们使用约定式提交消息格式：

- `feat:` 新功能
- `fix:` 错误修复
- `docs:` 文档更新
- `style:` 代码格式调整（不影响功能）
- `refactor:` 代码重构
- `test:` 添加或修改测试
- `chore:` 构建过程或辅助工具的变动

示例：
```
feat: 添加Java Docker构建器支持
fix: 修复数据集加载时的网络超时问题
docs: 更新测试指南文档
```

## 测试指南

在提交代码之前，请确保：

1. **运行现有测试**：`pytest tests/ -v`
2. **添加新测试**：为新功能添加相应的测试
3. **测试覆盖率**：确保测试覆盖关键路径
4. **集成测试**：测试与其他模块的集成

详细的测试指南请参考 [TESTING_GUIDE.md](TESTING_GUIDE.md)。

## 文档指南

### 代码文档
- 为公共API添加文档字符串
- 使用类型注解
- 为复杂算法添加注释

### 用户文档
- 更新README.md中的使用说明
- 为CLI命令添加帮助文档
- 提供示例代码

## 行为准则

### 我们的承诺
作为项目贡献者和维护者，我们承诺为每个人提供友好、尊重和包容的体验，无论年龄、体型、残疾、种族、性别认同和表达、经验水平、国籍、个人外貌、种族、宗教或性取向如何。

### 我们的标准
有助于创造积极环境的行为包括：

- 使用友好和包容的语言
- 尊重不同的观点和经验
- 优雅地接受建设性批评
- 关注对社区最有利的事情
- 对其他社区成员表示同理心

不可接受的行为包括：

- 使用性暗示语言或图像，以及不受欢迎的性关注或挑逗
- 挑衅、侮辱/贬损评论，以及个人或政治攻击
- 公开或私下骚扰
- 未经明确许可发布他人的私人信息，如物理或电子地址
- 在专业环境中可能被认为不适当的其他行为

### 执行责任
项目维护者有责任澄清可接受行为的标准，并应对任何不可接受行为采取适当和公平的纠正措施。

## 联系维护者

如果您有任何问题或需要帮助：

1. 查看 [README.md](README.md) 中的文档
2. 在GitHub上[创建问题](https://github.com/swe-bench/swe-bench-multilingual/issues/new)
3. 联系项目维护者（在README中列出）

## 许可证
通过贡献，您同意您的贡献将根据其MIT许可证进行许可。

## 参考
本文档改编自[Facebook's Draft](https://github.com/facebook/draft-js/blob/a9316a723f9e918afde44dea68b5f9f39b7d9b00/CONTRIBUTING.md)的开源贡献指南。
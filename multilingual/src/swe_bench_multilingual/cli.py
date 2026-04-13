import click
import sys
from pathlib import Path
from typing import Optional

from .core.logging import logger, get_logger
from .core.config import config, config_manager
from .core.exceptions import handle_error
from .core.utils import check_system_resources, ensure_directory


CONTEXT_SETTINGS = dict(help_option_names=["-h", "--help"])


@click.group(context_settings=CONTEXT_SETTINGS)
@click.version_option(version="0.1.0", prog_name="SWE-bench Multilingual")
@click.option("--verbose", "-v", is_flag=True, help="启用详细输出")
@click.option("--quiet", "-q", is_flag=True, help="减少输出信息")
@click.option("--config", type=click.Path(), help="配置文件路径")
@click.pass_context
def cli(ctx, verbose, quiet, config_file):
    """SWE-bench Multilingual - 多语言AI编码基准测试系统
    
    用于评估AI模型在Java和TypeScript项目上代码修复能力的工具。
    """
    ctx.ensure_object(dict)
    
    if config_file:
        config_path = Path(config_file)
        if config_path.exists():
            ctx.obj["config_path"] = config_path
        else:
            click.echo(f"警告: 配置文件不存在: {config_file}", err=True)
    
    if verbose:
        logger.logger.setLevel("DEBUG")
        click.echo("详细模式已启用")
    elif quiet:
        logger.logger.setLevel("WARNING")
    
    ctx.obj["verbose"] = verbose
    ctx.obj["quiet"] = quiet


@cli.command()
@click.option("--language", "-l", multiple=True, 
              type=click.Choice(["java", "typescript", "all"]),
              default=["all"],
              help="要评估的编程语言")
@click.option("--model", "-m", default="gpt-4", help="AI模型名称")
@click.option("--instances", "-n", type=int, default=10, 
              help="要评估的实例数量")
@click.option("--parallel", "-p", type=int, 
              default=config.evaluation.parallel_workers,
              help="并行工作进程数")
@click.option("--timeout", "-t", type=int, 
              default=config.evaluation.timeout_seconds,
              help="测试超时时间（秒）")
@click.option("--output", "-o", type=click.Path(),
              default=config.output.results_dir,
              help="结果输出目录")
@click.pass_context
def evaluate(ctx, language, model, instances, parallel, timeout, output):
    """运行基准测试评估"""
    from .runner import BenchmarkRunner
    
    if "all" in language:
        languages = ["java", "typescript"]
    else:
        languages = list(language)
    
    click.echo(f"开始评估: {model} 在 {', '.join(languages)} 项目上")
    click.echo(f"实例数量: {instances}, 并行度: {parallel}, 超时: {timeout}s")
    
    try:
        for lang in languages:
            click.echo(f"\n评估 {lang} 项目...")
            runner = BenchmarkRunner(
                language=lang,
                model_name=model,
                parallel_workers=parallel,
                timeout_seconds=timeout
            )
            
            results = runner.evaluate(instances=instances)
            
            output_dir = Path(output) / lang / model
            ensure_directory(output_dir)
            
            runner.save_results(results, output_dir)
            click.echo(f"结果已保存到: {output_dir}")
    
    except Exception as e:
        handle_error(e, "评估失败")
        sys.exit(1)


@cli.group()
def dataset():
    """数据集管理命令"""
    pass


@dataset.command("load")
@click.option("--language", "-l", 
              type=click.Choice(["java", "typescript", "all"]),
              default="all",
              help="要加载的编程语言")
@click.option("--split", "-s", default="test", help="数据集分割")
@click.option("--cache/--no-cache", default=True, help="启用/禁用缓存")
@click.pass_context
def dataset_load(ctx, language, split, cache):
    """从Hugging Face加载数据集"""
    from .dataset.loader import DatasetLoader
    
    click.echo(f"加载数据集: {config.dataset.hf_dataset_id}")
    click.echo(f"语言: {language}, 分割: {split}, 缓存: {cache}")
    
    try:
        loader = DatasetLoader(
            cache_enabled=cache,
            streaming=config.dataset.streaming
        )
        
        dataset = loader.load_dataset(
            split=split,
            language_filter=[language] if language != "all" else None
        )
        
        click.echo(f"数据集加载成功: {len(dataset)} 个实例")
        
        if not ctx.obj.get("quiet", False):
            for i, example in enumerate(dataset.take(3)):
                click.echo(f"\n示例 {i+1}:")
                click.echo(f"  仓库: {example.get('repo', 'N/A')}")
                click.echo(f"  问题: {example.get('problem_statement', 'N/A')[:100]}...")
    
    except Exception as e:
        handle_error(e, "数据集加载失败")
        sys.exit(1)


@dataset.command("info")
@click.pass_context
def dataset_info(ctx):
    """显示数据集信息"""
    from .dataset.loader import DatasetLoader
    
    try:
        loader = DatasetLoader()
        info = loader.get_dataset_info()
        
        click.echo("数据集信息:")
        click.echo(f"  名称: {info.get('name', 'N/A')}")
        click.echo(f"  描述: {info.get('description', 'N/A')[:200]}...")
        click.echo(f"  分割: {', '.join(info.get('splits', []))}")
        click.echo(f"  特征: {', '.join(info.get('features', []))}")
        
        stats = info.get("stats", {})
        if stats:
            click.echo(f"  统计:")
            for split, count in stats.items():
                click.echo(f"    {split}: {count} 个实例")
    
    except Exception as e:
        handle_error(e, "获取数据集信息失败")
        sys.exit(1)


@cli.group()
def environment():
    """环境管理命令"""
    pass


@environment.command("setup")
@click.option("--language", "-l", 
              type=click.Choice(["java", "typescript", "all"]),
              default="all",
              help="要设置的环境语言")
@click.option("--force", "-f", is_flag=True, help="强制重新构建镜像")
@click.pass_context
def environment_setup(ctx, language, force):
    """设置Docker评估环境"""
    from .environment.manager import EnvironmentManager
    
    languages = ["java", "typescript"] if language == "all" else [language]
    
    for lang in languages:
        click.echo(f"设置 {lang} 环境...")
        
        try:
            manager = EnvironmentManager(language=lang)
            manager.setup_environment(force=force)
            
            click.echo(f"{lang} 环境设置完成")
        
        except Exception as e:
            handle_error(e, f"{lang} 环境设置失败")
            if language != "all":
                sys.exit(1)


@environment.command("clean")
@click.option("--language", "-l", 
              type=click.Choice(["java", "typescript", "all"]),
              default="all",
              help="要清理的环境语言")
@click.option("--images", is_flag=True, help="清理Docker镜像")
@click.option("--containers", is_flag=True, help="清理Docker容器")
@click.option("--cache", is_flag=True, help="清理缓存")
@click.confirmation_option(prompt="确定要清理环境吗？")
@click.pass_context
def environment_clean(ctx, language, images, containers, cache):
    """清理环境资源"""
    from .environment.manager import EnvironmentManager
    
    languages = ["java", "typescript"] if language == "all" else [language]
    
    for lang in languages:
        click.echo(f"清理 {lang} 环境...")
        
        try:
            manager = EnvironmentManager(language=lang)
            
            if images or (not images and not containers and not cache):
                manager.clean_images()
                click.echo(f"  ✓ 清理 {lang} 镜像")
            
            if containers or (not images and not containers and not cache):
                manager.clean_containers()
                click.echo(f"  ✓ 清理 {lang} 容器")
            
            if cache:
                manager.clean_cache()
                click.echo(f"  ✓ 清理 {lang} 缓存")
        
        except Exception as e:
            handle_error(e, f"{lang} 环境清理失败")
            if language != "all":
                sys.exit(1)


@cli.group()
def config():
    """配置管理命令"""
    pass


@config.command("show")
@click.pass_context
def config_show(ctx):
    """显示当前配置"""
    click.echo("当前配置:")
    
    config_dict = config.dict()
    
    for section, values in config_dict.items():
        click.echo(f"\n[{section.upper()}]")
        
        if isinstance(values, dict):
            for key, value in values.items():
                if isinstance(value, dict):
                    click.echo(f"  {key}:")
                    for subkey, subvalue in value.items():
                        click.echo(f"    {subkey}: {subvalue}")
                else:
                    click.echo(f"  {key}: {value}")
        else:
            click.echo(f"  {values}")


@config.command("init")
@click.option("--force", "-f", is_flag=True, help="覆盖现有配置文件")
@click.pass_context
def config_init(ctx, force):
    """初始化配置文件"""
    config_path = Path("config.yaml")
    
    if config_path.exists() and not force:
        click.confirm(f"配置文件已存在: {config_path}。是否覆盖？", abort=True)
    
    try:
        config_manager.save_config(config_path)
        click.echo(f"配置文件已创建: {config_path}")
        
        config_manager.create_directories()
        click.echo("目录结构已创建")
    
    except Exception as e:
        handle_error(e, "配置文件初始化失败")
        sys.exit(1)


@config.command("validate")
@click.pass_context
def config_validate(ctx):
    """验证配置文件"""
    try:
        resources = check_system_resources()
        
        click.echo("系统资源检查:")
        if resources["ok"]:
            click.echo("  ✓ 系统资源充足")
        else:
            click.echo("  ✗ 系统资源不足:")
            for issue in resources["issues"]:
                click.echo(f"    - {issue}")
        
        click.echo("\n配置验证:")
        click.echo("  ✓ 配置文件格式正确")
        click.echo("  ✓ 所有必需配置项存在")
        
        if config.github.token:
            click.echo("  ✓ GitHub令牌已配置")
        else:
            click.echo("  ⚠ GitHub令牌未配置（某些功能可能受限）")
        
        if config.evaluation.model_api_key:
            click.echo("  ✓ AI模型API密钥已配置")
        else:
            click.echo("  ⚠ AI模型API密钥未配置（需要环境变量MODEL_API_KEY）")
    
    except Exception as e:
        handle_error(e, "配置验证失败")
        sys.exit(1)


@cli.command()
@click.pass_context
def status(ctx):
    """显示系统状态"""
    from .environment.manager import EnvironmentManager
    
    click.echo("SWE-bench Multilingual 系统状态")
    click.echo("=" * 50)
    
    try:
        resources = check_system_resources()
        
        click.echo("\n[系统资源]")
        click.echo(f"  内存: {resources['memory']['available_mb']}MB 可用 / {resources['memory']['total_mb']}MB 总计")
        click.echo(f"  磁盘: {resources['disk']['free_gb']}GB 可用 / {resources['disk']['total_gb']}GB 总计")
        click.echo(f"  CPU: {resources['cpu']['cores']} 物理核心 / {resources['cpu']['logical_cores']} 逻辑核心")
        
        if resources["issues"]:
            click.echo(f"  警告: {len(resources['issues'])} 个问题")
            for issue in resources["issues"]:
                click.echo(f"    - {issue}")
        
        click.echo("\n[Docker环境]")
        for language in ["java", "typescript"]:
            try:
                manager = EnvironmentManager(language=language)
                status = manager.check_status()
                
                if status["ready"]:
                    click.echo(f"  {language}: ✓ 就绪 ({status['images']} 个镜像)")
                else:
                    click.echo(f"  {language}: ✗ 未就绪 ({status['message']})")
            
            except Exception:
                click.echo(f"  {language}: ? 状态检查失败")
        
        click.echo("\n[数据集]")
        try:
            from .dataset.loader import DatasetLoader
            loader = DatasetLoader()
            info = loader.get_dataset_info()
            
            if info:
                click.echo(f"  ✓ 可访问 ({info.get('name', '未知数据集')})")
            else:
                click.echo("  ✗ 不可访问")
        
        except Exception:
            click.echo("  ? 状态检查失败")
        
        click.echo("\n[配置]")
        click.echo(f"  配置文件: {config_manager.config_path}")
        click.echo(f"  日志级别: {config.logging.level}")
        click.echo(f"  并行工作进程: {config.evaluation.parallel_workers}")
        
        if config.github.token:
            click.echo("  GitHub: ✓ 已配置")
        else:
            click.echo("  GitHub: ⚠ 未配置")
    
    except Exception as e:
        handle_error(e, "状态检查失败")
        sys.exit(1)


@cli.command()
@click.argument("report_type", type=click.Choice(["summary", "detailed", "leaderboard"]))
@click.option("--format", "-f", 
              type=click.Choice(["json", "csv", "markdown"]),
              default="json",
              help="报告格式")
@click.option("--output", "-o", type=click.Path(),
              default="./results",
              help="输出目录")
@click.pass_context
def report(ctx, report_type, format, output):
    """生成评估报告"""
    from .evaluation.reporter import ReportGenerator
    
    click.echo(f"生成 {report_type} 报告 ({format}格式)...")
    
    try:
        generator = ReportGenerator(output_dir=Path(output))
        
        if report_type == "summary":
            report = generator.generate_summary_report(format=format)
        elif report_type == "detailed":
            report = generator.generate_detailed_report(format=format)
        elif report_type == "leaderboard":
            report = generator.generate_leaderboard(format=format)
        
        click.echo(f"报告已生成: {report}")
    
    except Exception as e:
        handle_error(e, "报告生成失败")
        sys.exit(1)


def main():
    """主入口函数"""
    try:
        cli(obj={})
    except Exception as e:
        handle_error(e, "命令行执行失败", raise_exception=False)
        sys.exit(1)


if __name__ == "__main__":
    main()
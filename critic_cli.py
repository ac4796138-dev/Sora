#!/usr/bin/env python3
"""
Sora视频提示词质量评估CLI工具
Command Line Interface for Sora Video Critic
"""

import os
import sys
import json
import argparse
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from services.video_critic import SoraVideoCritic


def evaluate_single_prompt(critic, prompt_text):
    """评估单个提示词"""
    result = critic.evaluate_prompt(prompt_text)

    print("=" * 60)
    print("📊 视频提示词质量评估结果")
    print("=" * 60)
    print(f"🎯 主体主导性: {result['subject_score']}/5")
    print(f"🎬 电影风格:   {result['style_score']}/5")
    print(f"✨ 质量评分:   {result['quality_score']}/5")
    print(f"🔍 清晰度:     {result['clarity_score']}/5")
    print(f"💫 情感调性:   {result['emotion_score']}/5")
    print("-" * 60)
    print(f"🏆 总体评分:   {result['overall_score']}/5")

    if result['issues']:
        print("\n⚠️  发现的问题:")
        for i, issue in enumerate(result['issues'], 1):
            print(f"  {i}. {issue}")

    if result['suggestions']:
        print("\n💡 改进建议:")
        for i, suggestion in enumerate(result['suggestions'], 1):
            print(f"  {i}. {suggestion}")

    return result


def evaluate_file(critic, file_path, output_json=False):
    """评估文件中的提示词"""
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        return None

    result = critic.evaluate_file(file_path)

    if 'error' in result:
        print(f"❌ 处理文件时出错: {result['error']}")
        return None

    print("=" * 60)
    print(f"📁 文件评估结果: {os.path.basename(file_path)}")
    print("=" * 60)
    print(f"📝 提示词数量: {result['total_prompts']}")

    if result['averages']:
        avg = result['averages']
        print(f"🎯 平均主体主导性: {avg['subject_avg']:.2f}/5")
        print(f"🎬 平均电影风格:   {avg['style_avg']:.2f}/5")
        print(f"✨ 平均质量评分:   {avg['quality_avg']:.2f}/5")
        print(f"🔍 平均清晰度:     {avg['clarity_avg']:.2f}/5")
        print(f"💫 平均情感调性:   {avg['emotion_avg']:.2f}/5")
        print("-" * 60)
        print(f"🏆 整体平均评分:   {avg['overall_avg']:.2f}/5")

    # 显示每个提示词的详细结果
    for i, prompt_result in enumerate(result['individual_results'], 1):
        print(f"\n📌 提示词 {i} 评分:")
        print(f"   主体: {prompt_result['subject_score']}, "
              f"风格: {prompt_result['style_score']}, "
              f"质量: {prompt_result['quality_score']}, "
              f"清晰: {prompt_result['clarity_score']}, "
              f"情感: {prompt_result['emotion_score']} "
              f"-> 总分: {prompt_result['overall_score']}")

        if prompt_result['issues']:
            print(f"   ⚠️  问题: {'; '.join(prompt_result['issues'])}")

    if output_json:
        json_file = f"{file_path}_evaluation.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        print(f"\n💾 详细结果已保存到: {json_file}")

    return result


def batch_evaluate_directory(critic, directory_path, pattern="sora_prompts*.txt"):
    """批量评估目录中的文件"""
    dir_path = Path(directory_path)
    if not dir_path.exists():
        print(f"❌ 目录不存在: {directory_path}")
        return

    # 查找匹配的文件
    files = list(dir_path.glob(pattern))
    if not files:
        print(f"❌ 未找到匹配的文件: {pattern}")
        return

    print(f"📂 批量评估目录: {directory_path}")
    print(f"🔍 匹配模式: {pattern}")
    print(f"📄 找到文件: {len(files)}个")
    print("=" * 60)

    results = []
    for file_path in files:
        print(f"\n处理文件: {file_path.name}")
        result = evaluate_file(critic, str(file_path))
        if result:
            results.append({
                'file': file_path.name,
                'result': result
            })

    # 生成批量报告
    if results:
        print("\n" + "=" * 60)
        print("📊 批量评估汇总报告")
        print("=" * 60)

        total_prompts = sum(r['result']['total_prompts'] for r in results)
        avg_overall_scores = [r['result']['averages'].get('overall_avg', 0)
                             for r in results if r['result']['averages']]

        if avg_overall_scores:
            batch_avg = sum(avg_overall_scores) / len(avg_overall_scores)
            print(f"📈 批次平均评分: {batch_avg:.2f}/5")

        print(f"📝 总提示词数量: {total_prompts}")
        print(f"📁 评估文件数量: {len(results)}")

        # 显示各文件评分排名
        if avg_overall_scores:
            file_scores = [(r['file'], r['result']['averages'].get('overall_avg', 0))
                          for r in results if r['result']['averages']]
            file_scores.sort(key=lambda x: x[1], reverse=True)

            print("\n🏆 文件质量排名:")
            for i, (filename, score) in enumerate(file_scores, 1):
                print(f"  {i}. {filename}: {score:.2f}/5")


def main():
    parser = argparse.ArgumentParser(
        description='Sora视频提示词质量评估工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 评估单个提示词
  python critic_cli.py -p "Wide shot of Tokyo Tower at sunset"

  # 评估单个文件
  python critic_cli.py -f output/2026-02-28/sora_prompts.txt

  # 评估文件并输出JSON
  python critic_cli.py -f output/2026-02-28/sora_prompts.txt -j

  # 批量评估目录
  python critic_cli.py -d output/2026-02-28/ -pattern "sora_prompts*.txt"

  # 评估所有日期的文件
  python critic_cli.py -d output/ -pattern "*/sora_prompts.txt"
        """
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('-p', '--prompt', help='单个提示词文本')
    group.add_argument('-f', '--file', help='要评估的文件路径')
    group.add_argument('-d', '--directory', help='要批量评估的目录路径')

    parser.add_argument('-j', '--json', action='store_true',
                       help='输出详细JSON结果文件')
    parser.add_argument('-pattern', '--pattern', default='sora_prompts*.txt',
                       help='批量评估时的文件匹配模式 (默认: sora_prompts*.txt)')

    args = parser.parse_args()

    # 初始化评估器
    critic = SoraVideoCritic()

    try:
        if args.prompt:
            # 评估单个提示词
            evaluate_single_prompt(critic, args.prompt)

        elif args.file:
            # 评估单个文件
            evaluate_file(critic, args.file, args.json)

        elif args.directory:
            # 批量评估目录
            batch_evaluate_directory(critic, args.directory, args.pattern)

    except KeyboardInterrupt:
        print("\n👋 评估已取消")
    except Exception as e:
        print(f"❌ 执行过程中出错: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
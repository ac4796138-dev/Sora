#!/usr/bin/env python3
"""
AI短视频内容生成工作流主程序
使用Claude生成主题、字幕脚本和Sora提示词
"""
import sys
import os
import argparse
from dotenv import load_dotenv

# 添加当前目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.topic_picker import TopicPicker
from services.claude import ClaudeService
from services.writer import ContentWriter


def setup_environment():
    """设置环境变量"""
    # 加载.env文件
    load_dotenv()
    
    # 检查必需的环境变量
    required_vars = ['AWS_REGION', 'ANTHROPIC_MODEL']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ 缺少必需的环境变量: {', '.join(missing_vars)}")
        print("请检查.env文件配置")
        return False
    
    return True


def parse_arguments():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description='AI短视频内容生成工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python generate.py "分手后的清醒"     # 使用指定主题
  python generate.py                    # 随机生成主题
  python generate.py --category "自我成长"  # 从指定分类随机选择主题
        """
    )
    
    parser.add_argument(
        'theme',
        nargs='?',
        help='视频主题（可选，不提供则随机生成）'
    )
    
    parser.add_argument(
        '--category',
        choices=['关系与情感', '自我成长', '孤独情绪', '现实压力', '自尊边界', '错过遗憾'],
        help='主题分类（仅在不提供主题时有效）'
    )
    
    parser.add_argument(
        '--output-dir',
        default='output',
        help='输出目录（默认: output）'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='显示详细信息'
    )
    
    return parser.parse_args()


def get_topic_info(args):
    """获取主题信息"""
    picker = TopicPicker()
    
    if args.theme:
        # 使用用户提供的主题
        # 尝试从主题推断分类
        topic_info = {
            'theme': args.theme,
            'category': '用户自定义',
            'keywords': []
        }
        
        # 简单的关键词提取（基于主题内容）
        theme_lower = args.theme.lower()
        if any(word in theme_lower for word in ['分手', '恋爱', '感情', '暧昧']):
            topic_info['category'] = '关系与情感'
            topic_info['keywords'] = ['感情', '情绪', '治愈']
        elif any(word in theme_lower for word in ['成长', '清醒', '独立', '自尊']):
            topic_info['category'] = '自我成长'
            topic_info['keywords'] = ['成长', '清醒', '治愈']
        elif any(word in theme_lower for word in ['孤独', 'emo', '内耗', '深夜']):
            topic_info['category'] = '孤独情绪'
            topic_info['keywords'] = ['孤独', '情绪', 'emo']
        elif any(word in theme_lower for word in ['工作', '焦虑', '压力', '疲惫']):
            topic_info['category'] = '现实压力'
            topic_info['keywords'] = ['压力', '现实', '治愈']
        elif any(word in theme_lower for word in ['边界', '自爱', '不讨好', '拒绝']):
            topic_info['category'] = '自尊边界'
            topic_info['keywords'] = ['自爱', '边界', '成长']
        elif any(word in theme_lower for word in ['遗憾', '错过', '后悔', '明白']):
            topic_info['category'] = '错过遗憾'
            topic_info['keywords'] = ['遗憾', '成长', '感悟']
        else:
            topic_info['keywords'] = ['情感', '治愈', '成长']
        
        return topic_info
    else:
        # 随机生成主题
        if args.category:
            return picker.get_topic_by_category(args.category)
        else:
            return picker.pick_random_topic()


def main():
    """主函数"""
    print("🎬 AI短视频内容生成工具启动中...")
    
    # 解析命令行参数
    args = parse_arguments()
    
    # 设置环境
    if not setup_environment():
        sys.exit(1)
    
    try:
        # 1. 获取主题信息
        print("\n📝 获取主题信息...")
        topic_info = get_topic_info(args)
        
        print(f"✓ 主题: {topic_info['theme']}")
        print(f"✓ 分类: {topic_info['category']}")
        print(f"✓ 关键词: {', '.join(topic_info['keywords'])}")
        
        # 2. 初始化Claude服务
        print("\n🤖 初始化Claude服务...")
        claude_service = ClaudeService()
        print("✓ Claude服务初始化完成")
        
        # 3. 生成内容
        print("\n🎨 生成视频内容中...")
        print("   这可能需要几十秒时间，请耐心等待...")
        
        content = claude_service.generate_content(
            theme=topic_info['theme'],
            category=topic_info['category'],
            keywords=topic_info['keywords']
        )
        
        print("✓ 内容生成完成")
        
        if args.verbose:
            print(f"   - 日语字幕: {len(content.get('jp_lines', []))} 行")
            print(f"   - 中文字幕: {len(content.get('zh_lines', []))} 行")
            print(f"   - Sora提示词: 4 条（2分镜×2层）")
            print(f"   - 发布文案: 抖音+小红书")
            print(f"   - 标签: {len(content.get('tags_list', []))} 个")
        
        # 4. 写入文件
        print("\n📁 写入输出文件...")
        writer = ContentWriter(output_dir=args.output_dir)
        file_paths = writer.write_all_files(content)
        
        # 5. 显示结果摘要
        summary = writer.get_output_summary(file_paths)
        print(summary)
        
        print("🎉 生成完成！所有文件已准备就绪，可直接用于视频制作。")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 生成失败: {str(e)}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def show_help():
    """显示帮助信息"""
    help_text = """
🎬 AI短视频内容生成工具

这个工具可以帮你生成完整的短视频制作素材，包括：
- 主题和字幕脚本（日语+中文）
- Sora视频生成提示词（2分镜×2层细化）
- 社交平台发布文案（抖音+小红书）
- 标签和话题
- TTS语音文本

使用方法：
1. 指定主题生成：
   python generate.py "分手后的清醒"

2. 随机主题生成：
   python generate.py

3. 指定分类随机生成：
   python generate.py --category "自我成长"

4. 查看详细信息：
   python generate.py "主题" --verbose

输出文件：
- output/YYYY-MM-DD/script_package.txt  # 主题+字幕脚本包
- output/YYYY-MM-DD/sora_prompts.txt    # Sora提示词
- output/YYYY-MM-DD/social_copy.txt     # 发布文案
- output/YYYY-MM-DD/tags.txt            # 标签列表
- output/YYYY-MM-DD/tts_text.txt        # 日语语音文本
- output/script.json                    # 完整JSON数据

环境要求：
- Python 3.10+
- AWS凭证配置（用于调用Claude）
- .env文件配置正确

更多信息请查看README.md
"""
    print(help_text)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help', 'help']:
        show_help()
    else:
        main()
import argparse
import sys
from datetime import datetime
from typing import List
import os

from models import Member, ClubAnalysis
from analyzer import ClubAnalyzer
from test_data import TestDataGenerator
from report_generator import ReportGenerator


def print_banner():
    banner = """
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║     🏫  社团招新与成员留存分析工具 v1.0                                      ║
║                                                                              ║
║     功能: 分析社团招新质量、成员活跃度、流失风险、招新渠道效果              ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def parse_args():
    parser = argparse.ArgumentParser(
        description='社团招新与成员留存分析工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例:
  python main.py --generate --output analysis_report.txt
  python main.py --input members.csv --output result.html --format html
  python main.py --generate --sample-size 500 --output report.html --format html
        '''
    )
    
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--generate', '-g',
        action='store_true',
        help='生成测试数据进行分析'
    )
    input_group.add_argument(
        '--input', '-i',
        type=str,
        help='输入CSV文件路径，包含成员数据'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='输出报告文件路径（不含格式后缀，会根据--format自动添加）'
    )
    
    parser.add_argument(
        '--format', '-f',
        type=str,
        choices=['txt', 'html', 'both'],
        default='txt',
        help='输出报告格式：txt（文本）、html（网页）、both（两者），默认txt'
    )
    
    parser.add_argument(
        '--sample-size', '-s',
        type=int,
        default=300,
        help='生成测试数据的样本数量，默认300'
    )
    
    parser.add_argument(
        '--seed',
        type=int,
        default=42,
        help='随机数种子，用于生成可复现的测试数据'
    )
    
    parser.add_argument(
        '--club', '-c',
        type=str,
        help='指定只分析某个社团的名称'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='静默模式，不在控制台输出报告内容'
    )
    
    parser.add_argument(
        '--export-data', '-e',
        action='store_true',
        help='导出使用的成员数据到CSV文件（与--generate配合使用）'
    )
    
    return parser.parse_args()


def load_or_generate_data(args) -> List[Member]:
    if args.generate:
        print(f"📊 正在生成 {args.sample_size} 条测试数据...")
        generator = TestDataGenerator(seed=args.seed)
        members = generator.generate_members(count=args.sample_size)
        
        if args.export_data:
            data_filename = f"member_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            generator.export_to_csv(members, data_filename)
            print(f"📁 成员数据已导出到: {data_filename}")
        
        print(f"✅ 成功生成 {len(members)} 条成员数据")
        return members
    else:
        if not os.path.exists(args.input):
            print(f"❌ 错误: 输入文件 '{args.input}' 不存在")
            sys.exit(1)
        
        print(f"📂 正在从文件加载数据: {args.input}")
        generator = TestDataGenerator()
        members = generator.import_from_csv(args.input)
        print(f"✅ 成功加载 {len(members)} 条成员数据")
        return members


def analyze_data(members: List[Member], args) -> List[ClubAnalysis]:
    print("\n🔍 开始进行数据分析...")
    
    analyzer = ClubAnalyzer()
    
    if args.club:
        club_names = set(m.club_name for m in members)
        if args.club not in club_names:
            print(f"❌ 错误: 未找到社团 '{args.club}'，可用社团: {', '.join(club_names)}")
            sys.exit(1)
        
        print(f"📍 只分析社团: {args.club}")
        analysis = analyzer.analyze_club(members, args.club)
        analyses = [analysis]
    else:
        analyses = analyzer.analyze_all_clubs(members)
    
    print(f"✅ 分析完成，共分析 {len(analyses)} 个社团")
    return analyses


def generate_reports(analyses: List[ClubAnalysis], args):
    print("\n📋 正在生成分析报告...")
    
    generator = ReportGenerator()
    output_files = []
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    base_output = args.output
    if base_output is None:
        base_output = f"club_analysis_{timestamp}"
    
    if args.format in ['txt', 'both']:
        txt_file = f"{base_output}.txt" if not base_output.endswith('.txt') else base_output
        report_content = generator.generate_text_report(analyses, txt_file)
        output_files.append(txt_file)
        
        if not args.quiet:
            print("\n" + "=" * 80)
            print(report_content)
            print("=" * 80)
    
    if args.format in ['html', 'both']:
        html_file = f"{base_output}.html" if not base_output.endswith('.html') else base_output
        generator.generate_html_report(analyses, html_file)
        output_files.append(html_file)
    
    print(f"\n🎉 报告生成完成！")
    for f in output_files:
        print(f"   📄 {f}")
    
    if args.format in ['html', 'both']:
        html_file = next(f for f in output_files if f.endswith('.html'))
        print(f"\n💡 提示: 可以在浏览器中打开 {html_file} 查看可视化报告")


def main():
    print_banner()
    
    args = parse_args()
    
    try:
        members = load_or_generate_data(args)
        
        if not members:
            print("❌ 错误: 没有有效的成员数据")
            sys.exit(1)
        
        analyses = analyze_data(members, args)
        
        if not analyses:
            print("❌ 错误: 未能生成有效的分析结果")
            sys.exit(1)
        
        generate_reports(analyses, args)
        
        print("\n✅ 分析任务完成！")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

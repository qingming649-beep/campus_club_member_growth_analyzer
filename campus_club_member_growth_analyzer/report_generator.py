from datetime import datetime
from typing import List, Dict, Any
import os

from models import ClubAnalysis, MemberTier, RiskLevel


class ReportGenerator:
    def __init__(self):
        self.report_time = datetime.now()
    
    def generate_text_report(self, analyses: List[ClubAnalysis], output_file: str = None) -> str:
        lines = []
        
        lines.append(self._generate_header())
        lines.append(self._generate_overview(analyses))
        lines.append("\n" + "=" * 80 + "\n")
        
        sorted_analyses = sorted(
            analyses,
            key=lambda x: x.activity_score,
            reverse=True
        )
        
        for analysis in sorted_analyses:
            lines.append(self._generate_club_report(analysis))
            lines.append("\n" + "-" * 80 + "\n")
        
        lines.append(self._generate_summary(analyses))
        lines.append(self._generate_footer())
        
        report_content = "\n".join(lines)
        
        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
        
        return report_content
    
    def generate_html_report(self, analyses: List[ClubAnalysis], output_file: str) -> None:
        html_content = self._generate_html_content(analyses)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
    
    def _generate_header(self) -> str:
        return f"""
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║                    社团招新与成员留存分析报告                                ║
║                                                                              ║
║  报告生成时间: {self.report_time.strftime('%Y-%m-%d %H:%M:%S')}                                    ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════╝
"""
    
    def _generate_overview(self, analyses: List[ClubAnalysis]) -> str:
        total_members = sum(a.total_members for a in analyses)
        total_active = sum(a.active_members for a in analyses)
        total_left = sum(a.left_members for a in analyses)
        
        avg_activity = sum(a.activity_score for a in analyses) / len(analyses) if analyses else 0
        
        high_risk_clubs = [a for a in analyses if a.retention_risk == RiskLevel.HIGH]
        medium_risk_clubs = [a for a in analyses if a.retention_risk == RiskLevel.MEDIUM]
        
        return f"""
【一、整体概览】

  分析社团数量: {len(analyses)} 个
  成员总数: {total_members} 人
  活跃成员: {total_active} 人 ({(total_active/total_members*100) if total_members > 0 else 0:.1f}%)
  已退社: {total_left} 人 ({(total_left/total_members*100) if total_members > 0 else 0:.1f}%)
  
  平均活跃度评分: {avg_activity:.2f} 分
  
  风险分布:
    - 高风险社团: {len(high_risk_clubs)} 个
    - 中风险社团: {len(medium_risk_clubs)} 个
    - 低风险社团: {len(analyses) - len(high_risk_clubs) - len(medium_risk_clubs)} 个
"""
    
    def _generate_club_report(self, analysis: ClubAnalysis) -> str:
        lines = []
        
        risk_color = self._get_risk_color(analysis.retention_risk)
        
        lines.append(f"\n【{analysis.club_name}】\n")
        
        lines.append("  基本情况:")
        lines.append(f"    总成员数: {analysis.total_members} 人")
        lines.append(f"    活跃成员: {analysis.active_members} 人")
        lines.append(f"    不活跃成员: {analysis.inactive_members} 人")
        lines.append(f"    已退社: {analysis.left_members} 人")
        lines.append(f"    干事比例: {analysis.leader_ratio}%")
        lines.append("")
        
        lines.append("  核心指标:")
        lines.append(f"    活跃度评分: {analysis.activity_score:.2f} 分  {'⭐' * self._get_star_rating(analysis.activity_score)}")
        lines.append(f"    流失风险: {analysis.retention_risk.value} ({analysis.risk_score:.2f}分) {risk_color}")
        lines.append("")
        
        lines.append("  年级结构:")
        for grade, count in sorted(analysis.grade_distribution.items()):
            lines.append(f"    {grade}年级: {count} 人")
        lines.append("")
        
        lines.append("  成员分层:")
        total = sum(analysis.member_tiers.values())
        for tier in MemberTier:
            count = analysis.member_tiers.get(tier, 0)
            percentage = (count / total * 100) if total > 0 else 0
            lines.append(f"    {tier.value}: {count} 人 ({percentage:.1f}%)")
        lines.append("")
        
        lines.append("  招新渠道质量:")
        sorted_channels = sorted(
            analysis.channel_quality.items(),
            key=lambda x: x[1]['quality_score'],
            reverse=True
        )
        for channel, metrics in sorted_channels:
            lines.append(f"    - {channel}:")
            lines.append(f"        质量评分: {metrics['quality_score']} 分 ({metrics['quality_rating']})")
            lines.append(f"        成员数: {metrics['total_members']} 人 (活跃: {metrics['active_members']})")
            lines.append(f"        留存率: {metrics['retention_rate']}%")
            lines.append(f"        活跃度: {metrics['avg_activity_score']} 分")
            lines.append(f"        干事比例: {metrics['leader_ratio']}%")
        lines.append("")
        
        lines.append("  兴趣分析:")
        lines.append(f"    兴趣多样性: {analysis.interest_diversity:.2f} (0-1，越高越多样)")
        if analysis.top_interests:
            lines.append(f"    热门兴趣: {', '.join(analysis.top_interests)}")
        
        if analysis.interest_match_metrics:
            lines.append("")
            lines.append("  兴趣匹配度分析:")
            lines.append(f"    平均匹配分: {analysis.interest_match_metrics.get('avg_match_score', 'N/A')} 分")
            lines.append(f"    高匹配成员: {analysis.interest_match_metrics.get('high_match_count', 0)} 人 ({analysis.interest_match_metrics.get('high_match_ratio', 0)}%)")
            lines.append(f"    低匹配成员: {analysis.interest_match_metrics.get('low_match_count', 0)} 人 ({analysis.interest_match_metrics.get('low_match_ratio', 0)}%)")
            
            primary_tags = analysis.interest_match_metrics.get('club_primary_tags', [])
            if primary_tags:
                lines.append(f"    社团核心标签: {', '.join(primary_tags)}")
        lines.append("")
        
        lines.append("  绩点分布:")
        for gpa_range, count in analysis.gpa_distribution.items():
            lines.append(f"    {gpa_range}: {count} 人")
        lines.append("")
        
        lines.append("  改进建议:")
        for i, recommendation in enumerate(analysis.recommendations, 1):
            lines.append(f"    {i}. {recommendation}")
        
        if analysis.detailed_metrics:
            lines.append("")
            lines.append("  详细指标:")
            for key, value in analysis.detailed_metrics.items():
                if key == 'churn_rate':
                    lines.append(f"    流失率: {value}%")
                elif key == 'avg_membership_days':
                    lines.append(f"    平均在社天数: {value} 天")
                elif key == 'avg_activity_count':
                    lines.append(f"    平均活动次数: {value} 次")
                elif key == 'avg_days_since_last_activity':
                    lines.append(f"    平均距上次活动天数: {value} 天")
        
        return "\n".join(lines)
    
    def _generate_summary(self, analyses: List[ClubAnalysis]) -> str:
        if not analyses:
            return ""
        
        lines = ["\n【二、综合分析与建议】\n"]
        
        best_club = max(analyses, key=lambda x: x.activity_score)
        worst_club = min(analyses, key=lambda x: x.activity_score)
        
        lines.append("  最佳实践参考:")
        lines.append(f"    活跃度最高的社团: {best_club.club_name} ({best_club.activity_score:.2f}分)")
        if best_club.recommendations:
            lines.append(f"    可借鉴之处: 该社团在活动组织和成员 engagement 方面表现出色")
        lines.append("")
        
        high_risk_clubs = [a for a in analyses if a.retention_risk == RiskLevel.HIGH]
        if high_risk_clubs:
            lines.append("  ⚠️  需要重点关注的高风险社团:")
            for club in high_risk_clubs:
                lines.append(f"    - {club.club_name} (风险评分: {club.risk_score:.2f}分)")
                lines.append(f"      主要问题: 流失风险高，建议立即开展成员关怀活动")
            lines.append("")
        
        all_channels = {}
        for analysis in analyses:
            for channel, metrics in analysis.channel_quality.items():
                if channel not in all_channels:
                    all_channels[channel] = {'total': 0, 'quality_sum': 0, 'count': 0}
                all_channels[channel]['total'] += metrics['total_members']
                all_channels[channel]['quality_sum'] += metrics['quality_score']
                all_channels[channel]['count'] += 1
        
        if all_channels:
            avg_channel_quality = {
                ch: data['quality_sum'] / data['count']
                for ch, data in all_channels.items()
            }
            sorted_channels = sorted(avg_channel_quality.items(), key=lambda x: x[1], reverse=True)
            
            lines.append("  招新渠道综合评估:")
            lines.append(f"    最佳渠道: {sorted_channels[0][0]} (平均质量: {sorted_channels[0][1]:.2f}分)")
            if len(sorted_channels) > 1:
                lines.append(f"    待优化渠道: {sorted_channels[-1][0]} (平均质量: {sorted_channels[-1][1]:.2f}分)")
        
        return "\n".join(lines)
    
    def _generate_footer(self) -> str:
        return f"""
══════════════════════════════════════════════════════════════════════════

  报告说明:
  - 活跃度评分: 综合考虑活动次数、最近参与度、参与频率、干事身份等因素
  - 流失风险: 基于流失率、不活跃比例、高年级占比、干事比例等多维度评估
  - 渠道质量: 综合留存率、活跃度、干事产出率等指标评估
  
  提示: 建议定期运行此分析，跟踪社团发展趋势，及时发现并解决问题。

══════════════════════════════════════════════════════════════════════════
"""
    
    def _get_risk_color(self, risk_level: RiskLevel) -> str:
        if risk_level == RiskLevel.LOW:
            return "🟢"
        elif risk_level == RiskLevel.MEDIUM:
            return "🟡"
        else:
            return "🔴"
    
    def _get_star_rating(self, score: float) -> int:
        if score >= 80:
            return 5
        elif score >= 65:
            return 4
        elif score >= 50:
            return 3
        elif score >= 35:
            return 2
        else:
            return 1
    
    def _generate_html_content(self, analyses: List[ClubAnalysis]) -> str:
        sorted_analyses = sorted(
            analyses,
            key=lambda x: x.activity_score,
            reverse=True
        )
        
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>社团招新与成员留存分析报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Microsoft YaHei', 'Segoe UI', Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
        }}
        .header .subtitle {{
            font-size: 1.1em;
            opacity: 0.9;
        }}
        .content {{
            padding: 40px;
        }}
        .section {{
            margin-bottom: 40px;
        }}
        .section-title {{
            font-size: 1.5em;
            color: #667eea;
            border-bottom: 3px solid #667eea;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }}
        .overview-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background: #f8f9fa;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            border-left: 4px solid #667eea;
        }}
        .stat-card .value {{
            font-size: 2.5em;
            font-weight: bold;
            color: #667eea;
        }}
        .stat-card .label {{
            color: #666;
            margin-top: 5px;
        }}
        .club-card {{
            background: white;
            border: 1px solid #e0e0e0;
            border-radius: 10px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }}
        .club-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 2px solid #f0f0f0;
        }}
        .club-name {{
            font-size: 1.8em;
            color: #333;
        }}
        .risk-badge {{
            padding: 8px 20px;
            border-radius: 20px;
            font-weight: bold;
            color: white;
        }}
        .risk-low {{ background: #10b981; }}
        .risk-medium {{ background: #f59e0b; }}
        .risk-high {{ background: #ef4444; }}
        .metrics-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-bottom: 25px;
        }}
        .metric {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }}
        .metric .m-value {{
            font-size: 1.5em;
            font-weight: bold;
            color: #667eea;
        }}
        .metric .m-label {{
            font-size: 0.9em;
            color: #666;
        }}
        .two-column {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
            margin-bottom: 25px;
        }}
        @media (max-width: 768px) {{
            .two-column {{ grid-template-columns: 1fr; }}
        }}
        .subsection {{
            margin-bottom: 20px;
        }}
        .subsection-title {{
            font-weight: bold;
            color: #555;
            margin-bottom: 10px;
            padding-left: 10px;
            border-left: 3px solid #667eea;
        }}
        .list-group {{
            list-style: none;
        }}
        .list-group li {{
            padding: 8px 0;
            border-bottom: 1px solid #f0f0f0;
        }}
        .list-group li:last-child {{
            border-bottom: none;
        }}
        .channel-item {{
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 10px;
        }}
        .channel-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }}
        .channel-name {{
            font-weight: bold;
        }}
        .channel-score {{
            background: #667eea;
            color: white;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 0.9em;
        }}
        .recommendations {{
            background: #fff3cd;
            border: 1px solid #ffc107;
            border-radius: 8px;
            padding: 20px;
            margin-top: 20px;
        }}
        .recommendations .title {{
            font-weight: bold;
            color: #856404;
            margin-bottom: 10px;
        }}
        .recommendations ol {{
            margin-left: 20px;
        }}
        .recommendations li {{
            margin-bottom: 8px;
        }}
        .footer {{
            text-align: center;
            padding: 30px;
            background: #f8f9fa;
            color: #666;
            font-size: 0.9em;
        }}
        .progress-bar {{
            height: 8px;
            background: #e0e0e0;
            border-radius: 4px;
            overflow: hidden;
            margin-top: 5px;
        }}
        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            border-radius: 4px;
        }}
        .stars {{
            color: #ffc107;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 社团招新与成员留存分析报告</h1>
            <div class="subtitle">生成时间: {self.report_time.strftime('%Y-%m-%d %H:%M:%S')}</div>
        </div>
        
        <div class="content">
"""
        
        total_members = sum(a.total_members for a in analyses)
        total_active = sum(a.active_members for a in analyses)
        avg_activity = sum(a.activity_score for a in analyses) / len(analyses) if analyses else 0
        high_risk = len([a for a in analyses if a.retention_risk == RiskLevel.HIGH])
        
        html += f"""
            <div class="section">
                <h2 class="section-title">📈 整体概览</h2>
                <div class="overview-grid">
                    <div class="stat-card">
                        <div class="value">{len(analyses)}</div>
                        <div class="label">分析社团数</div>
                    </div>
                    <div class="stat-card">
                        <div class="value">{total_members}</div>
                        <div class="label">成员总数</div>
                    </div>
                    <div class="stat-card">
                        <div class="value">{total_active}</div>
                        <div class="label">活跃成员</div>
                    </div>
                    <div class="stat-card">
                        <div class="value">{avg_activity:.1f}</div>
                        <div class="label">平均活跃度</div>
                    </div>
                    <div class="stat-card">
                        <div class="value">{high_risk}</div>
                        <div class="label">高风险社团</div>
                    </div>
                </div>
            </div>
"""
        
        for analysis in sorted_analyses:
            risk_class = "risk-low"
            if analysis.retention_risk == RiskLevel.MEDIUM:
                risk_class = "risk-medium"
            elif analysis.retention_risk == RiskLevel.HIGH:
                risk_class = "risk-high"
            
            stars = "⭐" * self._get_star_rating(analysis.activity_score)
            
            html += f"""
            <div class="section">
                <div class="club-card">
                    <div class="club-header">
                        <h3 class="club-name">{analysis.club_name} <span class="stars">{stars}</span></h3>
                        <span class="risk-badge {risk_class}">风险: {analysis.retention_risk.value}</span>
                    </div>
                    
                    <div class="metrics-grid">
                        <div class="metric">
                            <div class="m-value">{analysis.total_members}</div>
                            <div class="m-label">总成员数</div>
                        </div>
                        <div class="metric">
                            <div class="m-value">{analysis.active_members}</div>
                            <div class="m-label">活跃成员</div>
                        </div>
                        <div class="metric">
                            <div class="m-value">{analysis.activity_score:.1f}</div>
                            <div class="m-label">活跃度评分</div>
                        </div>
                        <div class="metric">
                            <div class="m-value">{analysis.leader_ratio}%</div>
                            <div class="m-label">干事比例</div>
                        </div>
                    </div>
                    
                    <div class="two-column">
                        <div>
                            <div class="subsection">
                                <div class="subsection-title">📚 年级结构</div>
                                <ul class="list-group">
"""
            for grade, count in sorted(analysis.grade_distribution.items()):
                html += f"<li>{grade}年级: {count} 人</li>"
            
            html += f"""
                                </ul>
                            </div>
                            
                            <div class="subsection">
                                <div class="subsection-title">👥 成员分层</div>
                                <ul class="list-group">
"""
            total = sum(analysis.member_tiers.values())
            for tier in MemberTier:
                count = analysis.member_tiers.get(tier, 0)
                percentage = (count / total * 100) if total > 0 else 0
                html += f"""
                                    <li>
                                        {tier.value}: {count} 人 ({percentage:.1f}%)
                                        <div class="progress-bar">
                                            <div class="progress-fill" style="width: {percentage}%"></div>
                                        </div>
                                    </li>
"""
            
            html += f"""
                                </ul>
                            </div>
                        </div>
                        
                        <div>
                            <div class="subsection">
                                <div class="subsection-title">🎯 招新渠道质量</div>
"""
            
            sorted_channels = sorted(
                analysis.channel_quality.items(),
                key=lambda x: x[1]['quality_score'],
                reverse=True
            )
            
            for channel, metrics in sorted_channels:
                html += f"""
                                <div class="channel-item">
                                    <div class="channel-header">
                                        <span class="channel-name">{channel}</span>
                                        <span class="channel-score">{metrics['quality_score']}分 ({metrics['quality_rating']})</span>
                                    </div>
                                    <div style="font-size: 0.9em; color: #666;">
                                        成员: {metrics['total_members']} 人 | 留存: {metrics['retention_rate']}% | 活跃度: {metrics['avg_activity_score']}分
                                    </div>
                                </div>
"""
            
            html += f"""
                            </div>
                            
                            <div class="subsection">
                                <div class="subsection-title">🏷️ 兴趣分析</div>
                                <div style="margin-bottom: 10px;">
                                    <strong>多样性:</strong> {analysis.interest_diversity:.2f}
                                </div>
"""
            if analysis.top_interests:
                html += f"""
                                <div>
                                    <strong>热门兴趣:</strong>
                                    {', '.join(analysis.top_interests)}
                                </div>
"""
            
            html += f"""
                            </div>
                        </div>
                    </div>
"""
            
            if analysis.recommendations:
                html += f"""
                    <div class="recommendations">
                        <div class="title">💡 改进建议</div>
                        <ol>
"""
                for rec in analysis.recommendations:
                    html += f"<li>{rec}</li>"
                
                html += f"""
                        </ol>
                    </div>
"""
            
            html += f"""
                </div>
            </div>
"""
        
        html += f"""
        </div>
        
        <div class="footer">
            <p>📋 报告说明: 活跃度评分综合考虑活动次数、参与频率、最近活跃情况等因素；</p>
            <p>流失风险基于流失率、不活跃比例、年级结构等多维度评估。</p>
            <p style="margin-top: 15px;">社团招新与成员留存分析工具 | {self.report_time.strftime('%Y-%m-%d')}</p>
        </div>
    </div>
</body>
</html>
"""
        
        return html

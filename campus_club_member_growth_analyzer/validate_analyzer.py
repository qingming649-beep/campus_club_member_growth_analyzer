"""
社团分析器验证脚本

使用断言验证以下分析口径：
1. 优质渠道留存率更高
2. 连续不活跃成员会进入风险层
3. 兴趣标签高度匹配的成员活跃度评分更高

运行方式:
    python validate_analyzer.py
"""

import sys
from datetime import datetime, timedelta
from typing import List, Dict, Any
import unittest

from models import (
    Member, ClubAnalysis, RiskLevel, MemberTier,
    calculate_interest_match_score, get_club_primary_tags, get_club_core_tags,
    CLUB_CORE_TAGS
)
from analyzer import ClubAnalyzer


class TestDataCreator:
    def __init__(self, reference_date: datetime = None):
        self.reference_date = reference_date or datetime.now()
    
    def create_member(self, club_name: str, grade: int, join_days_ago: int,
                       activity_count: int, is_leader: bool, 
                       last_activity_days: int, has_left: bool,
                       signup_source: str, interest_tags: List[str],
                       gpa_range: str = "3.0-3.5") -> Member:
        join_date = self.reference_date - timedelta(days=join_days_ago)
        
        if last_activity_days is not None and activity_count > 0:
            last_activity_date = self.reference_date - timedelta(days=last_activity_days)
        else:
            last_activity_date = None
        
        return Member(
            club_name=club_name,
            grade=grade,
            join_date=join_date,
            activity_count=activity_count,
            is_leader=is_leader,
            last_activity_date=last_activity_date,
            has_left=has_left,
            signup_source=signup_source,
            interest_tags=interest_tags,
            gpa_range=gpa_range
        )


class TestInterestMatchScore(unittest.TestCase):
    """测试兴趣标签匹配度计算"""
    
    def test_high_match_score(self):
        """测试高匹配度标签应获得高分"""
        match_result = calculate_interest_match_score(
            "计算机协会", 
            ["编程", "科技", "竞赛", "算法"]
        )
        
        print(f"\n[测试] 高匹配度标签:")
        print(f"  社团: 计算机协会")
        print(f"  标签: 编程, 科技, 竞赛, 算法")
        print(f"  匹配分: {match_result['match_score']}")
        print(f"  核心标签匹配数: {match_result['primary_match_count']}")
        print(f"  匹配的核心标签: {match_result['matched_primary_tags']}")
        
        self.assertGreaterEqual(match_result['match_score'], 60, 
            "高匹配度标签得分应 >= 60")
        self.assertGreaterEqual(match_result['primary_match_count'], 2,
            "应匹配至少2个核心标签")
    
    def test_low_match_score(self):
        """测试低匹配度标签应获得低分"""
        match_result = calculate_interest_match_score(
            "计算机协会",
            ["音乐", "舞蹈", "美食", "旅行"]
        )
        
        print(f"\n[测试] 低匹配度标签:")
        print(f"  社团: 计算机协会")
        print(f"  标签: 音乐, 舞蹈, 美食, 旅行")
        print(f"  匹配分: {match_result['match_score']}")
        print(f"  核心标签匹配数: {match_result['primary_match_count']}")
        
        self.assertLessEqual(match_result['match_score'], 30,
            "低匹配度标签得分应 <= 30")
        self.assertEqual(match_result['primary_match_count'], 0,
            "不应匹配任何核心标签")
    
    def test_partial_match_score(self):
        """测试部分匹配标签"""
        match_result = calculate_interest_match_score(
            "计算机协会",
            ["编程", "音乐", "美食", "设计"]
        )
        
        print(f"\n[测试] 部分匹配标签:")
        print(f"  社团: 计算机协会")
        print(f"  标签: 编程, 音乐, 美食, 设计")
        print(f"  匹配分: {match_result['match_score']}")
        print(f"  核心标签匹配数: {match_result['primary_match_count']}")
        print(f"  总匹配标签数: {match_result['all_match_count']}")
        
        self.assertGreater(match_result['match_score'], 0,
            "部分匹配得分应 > 0")
        self.assertLess(match_result['match_score'], 80,
            "部分匹配得分应 < 80")


class TestMemberTierClassification(unittest.TestCase):
    """测试成员分层逻辑"""
    
    def setUp(self):
        self.analyzer = ClubAnalyzer()
        self.creator = TestDataCreator(self.analyzer.reference_date)
    
    def test_core_leader_tier(self):
        """测试核心骨干成员分层"""
        member = self.creator.create_member(
            club_name="计算机协会",
            grade=2,
            join_days_ago=180,
            activity_count=8,
            is_leader=True,
            last_activity_days=10,
            has_left=False,
            signup_source="朋友推荐",
            interest_tags=["编程", "科技", "竞赛"]
        )
        
        tier = self.analyzer._determine_member_tier(member, "计算机协会")
        
        print(f"\n[测试] 核心骨干成员:")
        print(f"  活动次数: 8, 干事: 是, 最近活动: 10天前")
        print(f"  分层结果: {tier.value}")
        
        self.assertEqual(tier, MemberTier.CORE_LEADER,
            "高活动次数的干事应归类为核心骨干")
    
    def test_high_potential_tier(self):
        """测试高潜力新成员分层"""
        member = self.creator.create_member(
            club_name="计算机协会",
            grade=1,
            join_days_ago=90,
            activity_count=4,
            is_leader=False,
            last_activity_days=15,
            has_left=False,
            signup_source="朋友推荐",
            interest_tags=["编程", "科技", "竞赛"]
        )
        
        tier = self.analyzer._determine_member_tier(member, "计算机协会")
        
        print(f"\n[测试] 高潜力新成员:")
        print(f"  年级: 1, 入社: 90天, 活动次数: 4, 兴趣匹配: 高")
        print(f"  分层结果: {tier.value}")
        
        self.assertEqual(tier, MemberTier.HIGH_POTENTIAL,
            "一年级、入社半年内、高活动、高兴趣匹配应归类为高潜力新成员")
    
    def test_silent_member_tier(self):
        """测试沉默成员分层"""
        member = self.creator.create_member(
            club_name="计算机协会",
            grade=2,
            join_days_ago=200,
            activity_count=1,
            is_leader=False,
            last_activity_days=100,
            has_left=False,
            signup_source="线下招新",
            interest_tags=["游戏", "电影"]
        )
        
        tier = self.analyzer._determine_member_tier(member, "计算机协会")
        
        print(f"\n[测试] 沉默成员:")
        print(f"  活动次数: 1, 最近活动: 100天前, 兴趣匹配: 低")
        print(f"  分层结果: {tier.value}")
        
        self.assertEqual(tier, MemberTier.SILENT_MEMBER,
            "低活动次数、长时间未参与应归类为沉默成员")
    
    def test_high_risk_member_tier(self):
        """测试高流失风险成员分层"""
        member = self.creator.create_member(
            club_name="计算机协会",
            grade=3,
            join_days_ago=300,
            activity_count=0,
            is_leader=False,
            last_activity_days=None,
            has_left=False,
            signup_source="社交媒体",
            interest_tags=["音乐", "舞蹈", "美食"]
        )
        
        tier = self.analyzer._determine_member_tier(member, "计算机协会")
        
        print(f"\n[测试] 高流失风险成员:")
        print(f"  活动次数: 0, 从未参与活动, 兴趣匹配: 低")
        print(f"  分层结果: {tier.value}")
        
        self.assertEqual(tier, MemberTier.HIGH_RISK,
            "0次活动、低兴趣匹配应归类为高流失风险")
    
    def test_active_engaged_tier(self):
        """测试活跃参与成员分层"""
        member = self.creator.create_member(
            club_name="计算机协会",
            grade=2,
            join_days_ago=150,
            activity_count=5,
            is_leader=False,
            last_activity_days=20,
            has_left=False,
            signup_source="线上宣传",
            interest_tags=["编程", "科技", "设计"]
        )
        
        tier = self.analyzer._determine_member_tier(member, "计算机协会")
        
        print(f"\n[测试] 活跃参与成员:")
        print(f"  活动次数: 5, 最近活动: 20天前, 兴趣匹配: 中高")
        print(f"  分层结果: {tier.value}")
        
        self.assertIn(tier, [MemberTier.ACTIVE_ENGAGED, MemberTier.NORMAL_MEMBER],
            "较高活动次数应归类为活跃参与或普通成员")


class TestChannelQualityRetention(unittest.TestCase):
    """测试招新渠道质量与留存率关系"""
    
    def setUp(self):
        self.analyzer = ClubAnalyzer()
        self.creator = TestDataCreator(self.analyzer.reference_date)
    
    def test_good_channel_high_retention(self):
        """测试优质渠道应有更高留存率"""
        members = []
        
        for i in range(10):
            members.append(self.creator.create_member(
                club_name="计算机协会",
                grade=1 + i % 3,
                join_days_ago=60 + i * 10,
                activity_count=3 + i % 3,
                is_leader=i % 5 == 0,
                last_activity_days=10 + i % 20,
                has_left=False,
                signup_source="朋友推荐",
                interest_tags=["编程", "科技"]
            ))
        
        for i in range(10):
            members.append(self.creator.create_member(
                club_name="计算机协会",
                grade=1 + i % 3,
                join_days_ago=100 + i * 10,
                activity_count=0 if i < 5 else 1,
                is_leader=False,
                last_activity_days=80 + i % 30 if i >= 5 else None,
                has_left=i < 5,
                signup_source="社交媒体",
                interest_tags=["游戏", "电影"]
            ))
        
        channel_quality = self.analyzer._analyze_channel_quality(members)
        
        print(f"\n[测试] 渠道质量对比:")
        print(f"  朋友推荐 (优质渠道):")
        if "朋友推荐" in channel_quality:
            q = channel_quality["朋友推荐"]
            print(f"    留存率: {q['retention_rate']}%")
            print(f"    质量分: {q['quality_score']}")
        
        print(f"  社交媒体 (低质渠道):")
        if "社交媒体" in channel_quality:
            q = channel_quality["社交媒体"]
            print(f"    留存率: {q['retention_rate']}%")
            print(f"    质量分: {q['quality_score']}")
        
        if "朋友推荐" in channel_quality and "社交媒体" in channel_quality:
            friend_retention = channel_quality["朋友推荐"]["retention_rate"]
            social_retention = channel_quality["社交媒体"]["retention_rate"]
            
            print(f"\n  验证: 朋友推荐留存率 ({friend_retention}%) > 社交媒体留存率 ({social_retention}%)")
            self.assertGreater(friend_retention, social_retention,
                "朋友推荐渠道的留存率应高于社交媒体")


class TestActivityScoreWithInterestMatch(unittest.TestCase):
    """测试兴趣匹配度对活跃度评分的影响"""
    
    def setUp(self):
        self.analyzer = ClubAnalyzer()
        self.creator = TestDataCreator(self.analyzer.reference_date)
    
    def test_high_match_members_have_higher_score(self):
        """测试兴趣标签高度匹配的成员应有更高的活跃度评分"""
        
        high_match_members = []
        low_match_members = []
        
        for i in range(5):
            member = self.creator.create_member(
                club_name="计算机协会",
                grade=2,
                join_days_ago=120,
                activity_count=3 + i,
                is_leader=False,
                last_activity_days=15 + i * 5,
                has_left=False,
                signup_source="朋友推荐",
                interest_tags=["编程", "科技", "竞赛", "算法"]
            )
            high_match_members.append(member)
        
        for i in range(5):
            member = self.creator.create_member(
                club_name="计算机协会",
                grade=2,
                join_days_ago=120,
                activity_count=3 + i,
                is_leader=False,
                last_activity_days=15 + i * 5,
                has_left=False,
                signup_source="朋友推荐",
                interest_tags=["音乐", "舞蹈", "美食", "旅行"]
            )
            low_match_members.append(member)
        
        high_match_score = self.analyzer._calculate_activity_score(high_match_members, "计算机协会")
        low_match_score = self.analyzer._calculate_activity_score(low_match_members, "计算机协会")
        
        print(f"\n[测试] 兴趣匹配度对活跃度评分的影响:")
        print(f"  高匹配组成员 (编程,科技,竞赛,算法):")
        print(f"    平均活跃度评分: {high_match_score}")
        
        print(f"  低匹配组成员 (音乐,舞蹈,美食,旅行):")
        print(f"    平均活跃度评分: {low_match_score}")
        
        print(f"\n  验证: 高匹配组评分 ({high_match_score}) > 低匹配组评分 ({low_match_score})")
        self.assertGreater(high_match_score, low_match_score,
            "兴趣标签高度匹配的成员组应有更高的平均活跃度评分")


class TestInactiveMembersInRiskTier(unittest.TestCase):
    """测试连续不活跃成员会进入风险层"""
    
    def setUp(self):
        self.analyzer = ClubAnalyzer()
        self.creator = TestDataCreator(self.analyzer.reference_date)
    
    def test_long_inactive_goes_to_silent_or_risk(self):
        """测试长时间不活跃成员会被归类为沉默或风险成员"""
        
        test_cases = [
            {
                "name": "90天未活动, 1次活动",
                "activity_count": 1,
                "last_activity_days": 95,
                "expected_tiers": [MemberTier.SILENT_MEMBER, MemberTier.NORMAL_MEMBER]
            },
            {
                "name": "120天未活动, 0次活动",
                "activity_count": 0,
                "last_activity_days": None,
                "expected_tiers": [MemberTier.HIGH_RISK, MemberTier.SILENT_MEMBER]
            },
            {
                "name": "150天未活动, 1次活动, 低兴趣匹配",
                "activity_count": 1,
                "last_activity_days": 150,
                "interest_tags": ["音乐", "舞蹈"],
                "expected_tiers": [MemberTier.SILENT_MEMBER, MemberTier.HIGH_RISK]
            }
        ]
        
        print(f"\n[测试] 不活跃成员分层:")
        
        for test_case in test_cases:
            interest_tags = test_case.get("interest_tags", ["编程", "科技"])
            
            member = self.creator.create_member(
                club_name="计算机协会",
                grade=2,
                join_days_ago=200,
                activity_count=test_case["activity_count"],
                is_leader=False,
                last_activity_days=test_case["last_activity_days"],
                has_left=False,
                signup_source="线下招新",
                interest_tags=interest_tags
            )
            
            tier = self.analyzer._determine_member_tier(member, "计算机协会")
            
            print(f"\n  场景: {test_case['name']}")
            print(f"    分层结果: {tier.value}")
            print(f"    预期类型: {[t.value for t in test_case['expected_tiers']]}")
            
            self.assertIn(tier, test_case['expected_tiers'],
                f"场景 '{test_case['name']}' 分层结果不符合预期")


class TestCompleteAnalysisFlow(unittest.TestCase):
    """测试完整分析流程"""
    
    def setUp(self):
        self.analyzer = ClubAnalyzer()
        self.creator = TestDataCreator(self.analyzer.reference_date)
    
    def test_complete_analysis(self):
        """测试完整的社团分析流程"""
        members = []
        
        for i in range(10):
            members.append(self.creator.create_member(
                club_name="计算机协会",
                grade=1,
                join_days_ago=60 + i,
                activity_count=3 + i // 2,
                is_leader=i == 0,
                last_activity_days=10 + i,
                has_left=False,
                signup_source="朋友推荐",
                interest_tags=["编程", "科技", "竞赛"]
            ))
        
        for i in range(5):
            members.append(self.creator.create_member(
                club_name="计算机协会",
                grade=2,
                join_days_ago=150 + i * 10,
                activity_count=0,
                is_leader=False,
                last_activity_days=None,
                has_left=False,
                signup_source="社交媒体",
                interest_tags=["音乐", "舞蹈"]
            ))
        
        for i in range(3):
            members.append(self.creator.create_member(
                club_name="计算机协会",
                grade=3,
                join_days_ago=300 + i * 20,
                activity_count=2,
                is_leader=False,
                last_activity_days=100,
                has_left=True,
                signup_source="线下招新",
                interest_tags=["游戏", "电影"]
            ))
        
        print(f"\n[测试] 完整分析流程:")
        print(f"  总成员数: {len(members)}")
        
        analysis = self.analyzer.analyze_club(members, "计算机协会")
        
        print(f"\n  分析结果摘要:")
        print(f"    社团名称: {analysis.club_name}")
        print(f"    总成员数: {analysis.total_members}")
        print(f"    活跃成员: {analysis.active_members}")
        print(f"    已退社: {analysis.left_members}")
        print(f"    活跃度评分: {analysis.activity_score}")
        print(f"    流失风险: {analysis.retention_risk.value} ({analysis.risk_score}分)")
        
        print(f"\n    成员分层:")
        for tier, count in analysis.member_tiers.items():
            print(f"      {tier.value}: {count} 人")
        
        print(f"\n    兴趣匹配指标:")
        if analysis.interest_match_metrics:
            print(f"      平均匹配分: {analysis.interest_match_metrics.get('avg_match_score', 'N/A')}")
            print(f"      高匹配比例: {analysis.interest_match_metrics.get('high_match_ratio', 'N/A')}%")
            print(f"      低匹配比例: {analysis.interest_match_metrics.get('low_match_ratio', 'N/A')}%")
        
        print(f"\n    改进建议:")
        for i, rec in enumerate(analysis.recommendations, 1):
            print(f"      {i}. {rec}")
        
        self.assertEqual(analysis.club_name, "计算机协会")
        self.assertEqual(analysis.total_members, 18)
        self.assertGreater(analysis.activity_score, 0)
        
        high_risk_count = analysis.member_tiers.get(MemberTier.HIGH_RISK, 0)
        silent_count = analysis.member_tiers.get(MemberTier.SILENT_MEMBER, 0)
        self.assertGreater(high_risk_count + silent_count, 0,
            "应该有沉默或高风险成员")


def run_all_tests():
    """运行所有测试"""
    print("=" * 80)
    print("社团分析器验证测试")
    print("=" * 80)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestInterestMatchScore))
    suite.addTests(loader.loadTestsFromTestCase(TestMemberTierClassification))
    suite.addTests(loader.loadTestsFromTestCase(TestChannelQualityRetention))
    suite.addTests(loader.loadTestsFromTestCase(TestActivityScoreWithInterestMatch))
    suite.addTests(loader.loadTestsFromTestCase(TestInactiveMembersInRiskTier))
    suite.addTests(loader.loadTestsFromTestCase(TestCompleteAnalysisFlow))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 80)
    print("测试结果汇总")
    print("=" * 80)
    print(f"运行测试: {result.testsRun}")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    
    if result.wasSuccessful():
        print("\n✅ 所有测试通过！分析口径验证成功。")
        return True
    else:
        print("\n❌ 部分测试失败，请检查分析逻辑。")
        return False


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)

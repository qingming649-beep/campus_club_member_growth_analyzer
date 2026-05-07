from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional, Any, Set
from enum import Enum


class RiskLevel(Enum):
    LOW = "低"
    MEDIUM = "中"
    HIGH = "高"


class MemberTier(Enum):
    CORE_LEADER = "核心骨干"
    HIGH_POTENTIAL = "高潜力新成员"
    ACTIVE_ENGAGED = "活跃参与成员"
    NORMAL_MEMBER = "普通成员"
    SILENT_MEMBER = "沉默成员"
    HIGH_RISK = "高流失风险成员"


CLUB_CORE_TAGS: Dict[str, Dict[str, Any]] = {
    "计算机协会": {
        "primary_tags": {"编程", "科技", "竞赛", "算法", "开发", "AI", "人工智能"},
        "secondary_tags": {"设计", "创业", "学术"},
        "description": "技术类社团，核心关注编程开发相关"
    },
    "音乐社": {
        "primary_tags": {"音乐", "演奏", "歌唱", "创作", "编曲"},
        "secondary_tags": {"表演", "艺术", "社交"},
        "description": "艺术类社团，核心关注音乐相关"
    },
    "篮球协会": {
        "primary_tags": {"运动", "篮球", "健身", "竞赛"},
        "secondary_tags": {"社交", "团队", "竞技"},
        "description": "体育类社团，核心关注篮球运动"
    },
    "文学社": {
        "primary_tags": {"文学", "写作", "阅读", "创作", "诗词"},
        "secondary_tags": {"旅行", "艺术", "学术"},
        "description": "文学类社团，核心关注文学创作"
    },
    "科技创新协会": {
        "primary_tags": {"科技", "创新", "发明", "竞赛", "创业", "机器人"},
        "secondary_tags": {"编程", "学术", "设计"},
        "description": "科创类社团，核心关注科技创新"
    },
    "志愿者协会": {
        "primary_tags": {"志愿", "公益", "服务", "奉献", "爱心"},
        "secondary_tags": {"社交", "团队", "旅行"},
        "description": "公益类社团，核心关注志愿服务"
    },
    "舞蹈社": {
        "primary_tags": {"舞蹈", "表演", "艺术", "编舞"},
        "secondary_tags": {"音乐", "社交", "健身"},
        "description": "艺术类社团，核心关注舞蹈表演"
    },
    "摄影协会": {
        "primary_tags": {"摄影", "艺术", "设计", "旅行", "美学"},
        "secondary_tags": {"社交", "创作"},
        "description": "艺术类社团，核心关注摄影创作"
    }
}


def get_club_core_tags(club_name: str) -> Set[str]:
    """获取指定社团的核心标签集合"""
    club_config = CLUB_CORE_TAGS.get(club_name)
    if club_config:
        return club_config["primary_tags"].union(club_config["secondary_tags"])
    return set()


def get_club_primary_tags(club_name: str) -> Set[str]:
    """获取指定社团的核心标签（主要）"""
    club_config = CLUB_CORE_TAGS.get(club_name)
    if club_config:
        return club_config["primary_tags"]
    return set()


def calculate_interest_match_score(club_name: str, member_tags: List[str]) -> Dict[str, Any]:
    """
    计算成员兴趣标签与社团核心标签的匹配度
    
    返回:
    - match_score: 综合匹配分 (0-100)
    - primary_match_count: 匹配的核心标签数量
    - primary_match_ratio: 核心标签匹配比例
    - has_primary_match: 是否有核心标签匹配
    - match_details: 详细匹配信息
    """
    member_tag_set = set(member_tags)
    primary_tags = get_club_primary_tags(club_name)
    all_core_tags = get_club_core_tags(club_name)
    
    primary_matches = member_tag_set.intersection(primary_tags)
    all_matches = member_tag_set.intersection(all_core_tags)
    
    primary_match_count = len(primary_matches)
    all_match_count = len(all_matches)
    
    primary_match_ratio = 0.0
    if primary_tags:
        primary_match_ratio = primary_match_count / len(primary_tags)
    
    member_coverage_ratio = 0.0
    if member_tag_set:
        member_coverage_ratio = all_match_count / len(member_tag_set)
    
    base_score = 0.0
    
    base_score += primary_match_count * 20.0
    
    base_score += (all_match_count - primary_match_count) * 10.0
    
    base_score += primary_match_ratio * 30.0
    
    match_score = min(100.0, base_score)
    
    return {
        "match_score": round(match_score, 2),
        "primary_match_count": primary_match_count,
        "all_match_count": all_match_count,
        "primary_match_ratio": round(primary_match_ratio, 2),
        "member_coverage_ratio": round(member_coverage_ratio, 2),
        "has_primary_match": len(primary_matches) > 0,
        "matched_tags": list(all_matches),
        "matched_primary_tags": list(primary_matches)
    }


@dataclass
class Member:
    club_name: str
    grade: int
    join_date: datetime
    activity_count: int
    is_leader: bool
    last_activity_date: Optional[datetime]
    has_left: bool
    signup_source: str
    interest_tags: List[str]
    gpa_range: str
    
    def days_since_join(self, reference_date: datetime = None) -> int:
        if reference_date is None:
            reference_date = datetime.now()
        return (reference_date - self.join_date).days
    
    def days_since_last_activity(self, reference_date: datetime = None) -> Optional[int]:
        if self.last_activity_date is None:
            return None
        if reference_date is None:
            reference_date = datetime.now()
        return (reference_date - self.last_activity_date).days
    
    def activity_frequency(self, reference_date: datetime = None) -> float:
        days = self.days_since_join(reference_date)
        if days == 0:
            return 0.0
        return self.activity_count / max(days / 30, 1)


@dataclass
class ClubAnalysis:
    club_name: str
    total_members: int
    active_members: int
    inactive_members: int
    left_members: int
    
    activity_score: float
    retention_risk: RiskLevel
    risk_score: float
    
    channel_quality: Dict[str, Dict[str, Any]]
    
    member_tiers: Dict[MemberTier, int]
    grade_distribution: Dict[int, int]
    leader_ratio: float
    
    interest_diversity: float
    top_interests: List[str]
    gpa_distribution: Dict[str, int]
    
    recommendations: List[str]
    
    member_tier_details: Dict[MemberTier, List[Dict[str, Any]]] = field(default_factory=dict)
    interest_match_metrics: Dict[str, Any] = field(default_factory=dict)
    detailed_metrics: Dict[str, Any] = field(default_factory=dict)

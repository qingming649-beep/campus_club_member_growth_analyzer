from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
import math

from models import (
    Member, ClubAnalysis, RiskLevel, MemberTier,
    calculate_interest_match_score, get_club_primary_tags, get_club_core_tags
)


class ClubAnalyzer:
    def __init__(self, reference_date: Optional[datetime] = None):
        self.reference_date = reference_date or datetime.now()
    
    def analyze_club(self, members: List[Member], club_name: str) -> ClubAnalysis:
        club_members = [m for m in members if m.club_name == club_name]
        if not club_members:
            raise ValueError(f"社团 {club_name} 没有成员数据")
        
        active_members = [m for m in club_members if not m.has_left]
        left_members = [m for m in club_members if m.has_left]
        
        activity_score = self._calculate_activity_score(active_members, club_name)
        risk_score, risk_level = self._calculate_retention_risk(club_members, active_members)
        channel_quality = self._analyze_channel_quality(club_members)
        
        member_tiers, member_tier_details = self._classify_member_tiers(active_members, club_name)
        
        grade_dist = self._analyze_grade_distribution(club_members)
        leader_ratio = self._calculate_leader_ratio(active_members)
        interest_diversity, top_interests = self._analyze_interests(club_members)
        interest_match_metrics = self._analyze_interest_match(active_members, club_name)
        
        gpa_dist = self._analyze_gpa_distribution(club_members)
        
        recommendations = self._generate_recommendations(
            activity_score, risk_level, channel_quality, 
            member_tiers, grade_dist, leader_ratio,
            interest_diversity, top_interests, interest_match_metrics,
            club_name
        )
        
        detailed_metrics = self._collect_detailed_metrics(
            club_members, active_members, activity_score, risk_score
        )
        
        return ClubAnalysis(
            club_name=club_name,
            total_members=len(club_members),
            active_members=len(active_members),
            inactive_members=len([m for m in active_members if self._is_inactive(m)]),
            left_members=len(left_members),
            activity_score=activity_score,
            retention_risk=risk_level,
            risk_score=risk_score,
            channel_quality=channel_quality,
            member_tiers=member_tiers,
            grade_distribution=grade_dist,
            leader_ratio=leader_ratio,
            interest_diversity=interest_diversity,
            top_interests=top_interests,
            gpa_distribution=gpa_dist,
            recommendations=recommendations,
            member_tier_details=member_tier_details,
            interest_match_metrics=interest_match_metrics,
            detailed_metrics=detailed_metrics
        )
    
    def analyze_all_clubs(self, members: List[Member]) -> List[ClubAnalysis]:
        club_names = set(m.club_name for m in members)
        return [self.analyze_club(members, name) for name in club_names]
    
    def _calculate_activity_score(self, active_members: List[Member], club_name: str) -> float:
        if not active_members:
            return 0.0
        
        scores = []
        weights = {
            'activity_count': 0.25,
            'recency': 0.20,
            'frequency': 0.15,
            'leader': 0.15,
            'interest_match': 0.25
        }
        
        for member in active_members:
            member_score = 0.0
            
            count_score = min(member.activity_count / 10.0, 1.0)
            member_score += count_score * weights['activity_count']
            
            days_since = member.days_since_last_activity(self.reference_date)
            if days_since is None:
                recency_score = 0.0
            else:
                recency_score = max(0, 1 - days_since / 90.0)
            member_score += recency_score * weights['recency']
            
            freq = member.activity_frequency(self.reference_date)
            freq_score = min(freq / 2.0, 1.0)
            member_score += freq_score * weights['frequency']
            
            leader_score = 1.0 if member.is_leader else 0.3
            member_score += leader_score * weights['leader']
            
            interest_match = calculate_interest_match_score(club_name, member.interest_tags)
            match_score = interest_match['match_score'] / 100.0
            member_score += match_score * weights['interest_match']
            
            scores.append(member_score)
        
        avg_score = sum(scores) / len(scores) if scores else 0.0
        return round(avg_score * 100, 2)
    
    def _calculate_retention_risk(self, all_members: List[Member], 
                                  active_members: List[Member]) -> Tuple[float, RiskLevel]:
        if not all_members:
            return 0.0, RiskLevel.LOW
        
        risk_score = 0.0
        risk_factors = []
        
        left_count = len([m for m in all_members if m.has_left])
        total_count = len(all_members)
        churn_rate = left_count / total_count if total_count > 0 else 0.0
        risk_factors.append(churn_rate * 0.3)
        
        if active_members:
            inactive_count = len([m for m in active_members if self._is_inactive(m)])
            inactive_ratio = inactive_count / len(active_members)
            risk_factors.append(inactive_ratio * 0.25)
            
            long_inactive = [
                m for m in active_members 
                if m.days_since_last_activity(self.reference_date) 
                and m.days_since_last_activity(self.reference_date) > 90
            ]
            long_inactive_ratio = len(long_inactive) / len(active_members)
            risk_factors.append(long_inactive_ratio * 0.2)
        
        if active_members:
            grade_counts = Counter(m.grade for m in active_members)
            senior_ratio = (grade_counts.get(4, 0)) / len(active_members)
            risk_factors.append(senior_ratio * 0.15)
        
        if active_members:
            low_interest_match = [
                m for m in active_members
                if calculate_interest_match_score(m.club_name, m.interest_tags)['match_score'] < 30
            ]
            low_match_ratio = len(low_interest_match) / len(active_members)
            risk_factors.append(low_match_ratio * 0.1)
        
        risk_score = sum(risk_factors)
        risk_score = min(1.0, max(0.0, risk_score))
        
        if risk_score < 0.2:
            risk_level = RiskLevel.LOW
        elif risk_score < 0.5:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.HIGH
        
        return round(risk_score * 100, 2), risk_level
    
    def _analyze_channel_quality(self, members: List[Member]) -> Dict[str, Dict[str, Any]]:
        channel_members: Dict[str, List[Member]] = {}
        for member in members:
            if member.signup_source not in channel_members:
                channel_members[member.signup_source] = []
            channel_members[member.signup_source].append(member)
        
        channel_quality = {}
        
        for channel, channel_list in channel_members.items():
            channel_active = [m for m in channel_list if not m.has_left]
            channel_left = [m for m in channel_list if m.has_left]
            
            total_in_channel = len(channel_list)
            active_in_channel = len(channel_active)
            
            if total_in_channel == 0:
                continue
            
            retention_rate = active_in_channel / total_in_channel if total_in_channel > 0 else 0.0
            
            avg_activity = 0.0
            if channel_active:
                activity_scores = []
                for m in channel_active:
                    count_score = min(m.activity_count / 5.0, 1.0)
                    days_since = m.days_since_last_activity(self.reference_date)
                    recency_score = 1.0 if days_since and days_since <= 30 else 0.5 if days_since and days_since <= 60 else 0.0
                    activity_scores.append((count_score + recency_score) / 2)
                avg_activity = sum(activity_scores) / len(activity_scores)
            
            leader_count = len([m for m in channel_active if m.is_leader])
            leader_ratio = leader_count / active_in_channel if active_in_channel > 0 else 0.0
            
            avg_interest_match = 0.0
            if channel_active:
                match_scores = [
                    calculate_interest_match_score(m.club_name, m.interest_tags)['match_score']
                    for m in channel_active
                ]
                avg_interest_match = sum(match_scores) / len(match_scores) if match_scores else 0.0
            
            quality_score = (
                retention_rate * 0.4 +
                avg_activity * 0.3 +
                leader_ratio * 0.2 +
                (avg_interest_match / 100.0) * 0.1
            )
            
            channel_quality[channel] = {
                'total_members': total_in_channel,
                'active_members': active_in_channel,
                'left_members': len(channel_left),
                'retention_rate': round(retention_rate * 100, 2),
                'avg_activity_score': round(avg_activity * 100, 2),
                'leader_ratio': round(leader_ratio * 100, 2),
                'avg_interest_match': round(avg_interest_match, 2),
                'quality_score': round(quality_score * 100, 2),
                'quality_rating': self._get_quality_rating(quality_score)
            }
        
        return channel_quality
    
    def _classify_member_tiers(self, active_members: List[Member], club_name: str) -> Tuple[Dict[MemberTier, int], Dict[MemberTier, List[Dict]]]:
        tiers: Dict[MemberTier, int] = {
            MemberTier.CORE_LEADER: 0,
            MemberTier.HIGH_POTENTIAL: 0,
            MemberTier.ACTIVE_ENGAGED: 0,
            MemberTier.NORMAL_MEMBER: 0,
            MemberTier.SILENT_MEMBER: 0,
            MemberTier.HIGH_RISK: 0
        }
        
        tier_details: Dict[MemberTier, List[Dict]] = {
            MemberTier.CORE_LEADER: [],
            MemberTier.HIGH_POTENTIAL: [],
            MemberTier.ACTIVE_ENGAGED: [],
            MemberTier.NORMAL_MEMBER: [],
            MemberTier.SILENT_MEMBER: [],
            MemberTier.HIGH_RISK: []
        }
        
        for member in active_members:
            tier = self._determine_member_tier(member, club_name)
            tiers[tier] += 1
            
            interest_match = calculate_interest_match_score(club_name, member.interest_tags)
            tier_details[tier].append({
                'grade': member.grade,
                'join_days': member.days_since_join(self.reference_date),
                'activity_count': member.activity_count,
                'is_leader': member.is_leader,
                'interest_match_score': interest_match['match_score'],
                'signup_source': member.signup_source
            })
        
        return tiers, tier_details
    
    def _determine_member_tier(self, member: Member, club_name: str) -> MemberTier:
        days_since_join = member.days_since_join(self.reference_date)
        days_since_activity = member.days_since_last_activity(self.reference_date)
        interest_match = calculate_interest_match_score(club_name, member.interest_tags)
        
        is_new_member = days_since_join <= 180
        is_freshman = member.grade == 1
        has_high_activity = member.activity_count >= 3
        has_very_high_activity = member.activity_count >= 6
        has_recent_activity = days_since_activity is not None and days_since_activity <= 30
        has_some_activity = days_since_activity is not None and days_since_activity <= 60
        no_activity = member.activity_count == 0
        long_inactive = days_since_activity is None or days_since_activity > 90
        very_long_inactive = days_since_activity is None or days_since_activity > 120
        high_interest_match = interest_match['match_score'] >= 50
        low_interest_match = interest_match['match_score'] < 30
        
        if member.is_leader:
            if has_very_high_activity and has_recent_activity:
                return MemberTier.CORE_LEADER
            elif has_high_activity:
                return MemberTier.ACTIVE_ENGAGED
        
        if is_new_member and is_freshman:
            if has_high_activity and high_interest_match:
                return MemberTier.HIGH_POTENTIAL
        
        if has_very_high_activity and has_recent_activity and high_interest_match:
            if not member.is_leader:
                return MemberTier.ACTIVE_ENGAGED
        
        if has_high_activity and has_some_activity:
            return MemberTier.ACTIVE_ENGAGED
        
        if member.activity_count >= 2 and has_some_activity:
            return MemberTier.NORMAL_MEMBER
        
        if no_activity and long_inactive:
            if low_interest_match or very_long_inactive:
                return MemberTier.HIGH_RISK
            return MemberTier.SILENT_MEMBER
        
        if member.activity_count == 1 and long_inactive:
            return MemberTier.SILENT_MEMBER
        
        if days_since_activity and days_since_activity > 60:
            if member.activity_count <= 1:
                return MemberTier.SILENT_MEMBER
        
        return MemberTier.NORMAL_MEMBER
    
    def _analyze_grade_distribution(self, members: List[Member]) -> Dict[int, int]:
        grade_counts = Counter(m.grade for m in members)
        return dict(sorted(grade_counts.items()))
    
    def _calculate_leader_ratio(self, active_members: List[Member]) -> float:
        if not active_members:
            return 0.0
        leader_count = len([m for m in active_members if m.is_leader])
        return round((leader_count / len(active_members)) * 100, 2)
    
    def _analyze_interests(self, members: List[Member]) -> Tuple[float, List[str]]:
        all_tags = []
        for member in members:
            all_tags.extend(member.interest_tags)
        
        if not all_tags:
            return 0.0, []
        
        tag_counts = Counter(all_tags)
        total_tags = len(all_tags)
        unique_tags = len(tag_counts)
        
        if unique_tags <= 1:
            diversity = 0.0
        else:
            proportions = [count / total_tags for count in tag_counts.values()]
            shannon = -sum(p * math.log(p) if p > 0 else 0 for p in proportions)
            max_shannon = math.log(unique_tags)
            diversity = shannon / max_shannon if max_shannon > 0 else 0.0
        
        top_tags = [tag for tag, _ in tag_counts.most_common(5)]
        
        return round(diversity, 2), top_tags
    
    def _analyze_interest_match(self, active_members: List[Member], club_name: str) -> Dict[str, Any]:
        if not active_members:
            return {}
        
        match_scores = []
        primary_match_counts = []
        high_match_count = 0
        low_match_count = 0
        
        for member in active_members:
            match_result = calculate_interest_match_score(club_name, member.interest_tags)
            match_scores.append(match_result['match_score'])
            primary_match_counts.append(match_result['primary_match_count'])
            
            if match_result['match_score'] >= 60:
                high_match_count += 1
            elif match_result['match_score'] < 30:
                low_match_count += 1
        
        avg_match_score = sum(match_scores) / len(match_scores) if match_scores else 0.0
        avg_primary_match = sum(primary_match_counts) / len(primary_match_counts) if primary_match_counts else 0.0
        
        high_match_ratio = high_match_count / len(active_members) if active_members else 0.0
        low_match_ratio = low_match_count / len(active_members) if active_members else 0.0
        
        primary_tags = get_club_primary_tags(club_name)
        core_tags = get_club_core_tags(club_name)
        
        return {
            'avg_match_score': round(avg_match_score, 2),
            'avg_primary_match_count': round(avg_primary_match, 2),
            'high_match_count': high_match_count,
            'high_match_ratio': round(high_match_ratio * 100, 2),
            'low_match_count': low_match_count,
            'low_match_ratio': round(low_match_ratio * 100, 2),
            'club_primary_tags': list(primary_tags),
            'club_core_tags': list(core_tags)
        }
    
    def _analyze_gpa_distribution(self, members: List[Member]) -> Dict[str, int]:
        gpa_counts = Counter(m.gpa_range for m in members)
        return dict(gpa_counts)
    
    def _generate_recommendations(self, activity_score: float, risk_level: RiskLevel,
                                   channel_quality: Dict[str, Dict[str, Any]],
                                   member_tiers: Dict[MemberTier, int],
                                   grade_dist: Dict[int, int], leader_ratio: float,
                                   interest_diversity: float, top_interests: List[str],
                                   interest_match_metrics: Dict[str, Any],
                                   club_name: str) -> List[str]:
        recommendations = []
        
        if activity_score < 50:
            recommendations.append("整体活跃度偏低，建议增加活动频率和吸引力")
        elif activity_score < 70:
            recommendations.append("活跃度中等，可以考虑优化活动形式提高参与度")
        else:
            recommendations.append("活跃度表现良好，继续保持并探索创新活动形式")
        
        if risk_level == RiskLevel.HIGH:
            recommendations.append("⚠️ 流失风险高！需要立即关注，建议开展成员关怀活动")
        elif risk_level == RiskLevel.MEDIUM:
            recommendations.append("存在一定流失风险，建议提前干预，了解成员需求")
        
        if channel_quality:
            sorted_channels = sorted(
                channel_quality.items(), 
                key=lambda x: x[1]['quality_score'], 
                reverse=True
            )
            if sorted_channels:
                best_channel = sorted_channels[0]
                if best_channel[1]['quality_score'] > 70:
                    recommendations.append(
                        f"渠道 '{best_channel[0]}' 质量优秀（留存率{best_channel[1]['retention_rate']}%），建议增加该渠道的招新投入"
                    )
                
                if len(sorted_channels) >= 2:
                    worst_channel = sorted_channels[-1]
                    if worst_channel[1]['quality_score'] < 40:
                        recommendations.append(
                            f"渠道 '{worst_channel[0]}' 质量较差（留存率{worst_channel[1]['retention_rate']}%），建议评估是否继续投入或改进招新策略"
                        )
        
        total_active = sum(member_tiers.values())
        if total_active > 0:
            high_risk_ratio = member_tiers[MemberTier.HIGH_RISK] / total_active
            if high_risk_ratio > 0.15:
                recommendations.append(
                    f"高流失风险成员比例较高（{high_risk_ratio*100:.1f}%），建议重点关注这部分成员，了解流失原因并进行针对性挽留"
                )
            
            silent_ratio = member_tiers[MemberTier.SILENT_MEMBER] / total_active
            if silent_ratio > 0.25:
                recommendations.append(
                    f"沉默成员比例较高（{silent_ratio*100:.1f}%），建议通过个性化活动唤醒，可结合兴趣标签推送相关活动"
                )
            
            high_potential = member_tiers[MemberTier.HIGH_POTENTIAL]
            if high_potential > 0:
                recommendations.append(
                    f"发现 {high_potential} 名高潜力新成员，建议重点培养，可指定导师进行一对一指导"
                )
            
            core_ratio = member_tiers[MemberTier.CORE_LEADER] / total_active
            if core_ratio < 0.05:
                recommendations.append("核心骨干成员储备不足，建议从活跃参与成员中选拔培养骨干")
        
        if leader_ratio < 10:
            recommendations.append("干事比例偏低，建议完善干事选拔和培养机制，可从高潜力成员中选拔")
        
        if interest_match_metrics:
            low_match_ratio = interest_match_metrics.get('low_match_ratio', 0)
            if low_match_ratio > 0.3:
                club_tags = interest_match_metrics.get('club_primary_tags', [])
                recommendations.append(
                    f"兴趣标签低匹配度成员比例较高（{low_match_ratio}%），社团核心标签为{', '.join(club_tags)[:30] if club_tags else '未配置'}，建议在招新时更明确社团定位，吸引兴趣匹配的成员"
                )
            
            avg_match = interest_match_metrics.get('avg_match_score', 0)
            if avg_match < 40:
                recommendations.append(
                    f"整体兴趣匹配度偏低（平均{avg_match}分），建议：1）招新时明确社团活动内容；2）针对现有成员兴趣调整活动主题"
                )
        
        if grade_dist:
            grade_4 = grade_dist.get(4, 0)
            grade_1 = grade_dist.get(1, 0)
            total_grades = sum(grade_dist.values())
            
            if total_grades > 0:
                grade_4_ratio = grade_4 / total_grades
                if grade_4_ratio > 0.3:
                    recommendations.append(
                        f"四年级成员比例较高（{grade_4_ratio*100:.1f}%），建议提前规划骨干传承，培养低年级成员接班"
                    )
                
                if grade_1 < 5 and total_grades > 20:
                    recommendations.append(
                        "一年级新成员储备不足，建议加强新生招新宣传，吸引更多新鲜血液"
                    )
        
        if not recommendations:
            recommendations.append("社团运营状况良好，继续保持现有策略并关注成员需求变化")
        
        return recommendations
    
    def _collect_detailed_metrics(self, all_members: List[Member], 
                                   active_members: List[Member],
                                   activity_score: float, risk_score: float) -> Dict[str, Any]:
        metrics = {}
        
        if all_members:
            metrics['churn_rate'] = round(
                (len([m for m in all_members if m.has_left]) / len(all_members)) * 100, 2
            )
        
        if active_members:
            avg_join_days = sum(m.days_since_join(self.reference_date) for m in active_members) / len(active_members)
            metrics['avg_membership_days'] = round(avg_join_days, 1)
            
            avg_activities = sum(m.activity_count for m in active_members) / len(active_members)
            metrics['avg_activity_count'] = round(avg_activities, 2)
            
            active_with_recent = [m for m in active_members if m.days_since_last_activity(self.reference_date) is not None]
            if active_with_recent:
                avg_days_since_activity = sum(
                    m.days_since_last_activity(self.reference_date) or 0 
                    for m in active_with_recent
                ) / len(active_with_recent)
                metrics['avg_days_since_last_activity'] = round(avg_days_since_activity, 1)
        
        return metrics
    
    def _is_inactive(self, member: Member) -> bool:
        if member.has_left:
            return False
        days_since = member.days_since_last_activity(self.reference_date)
        if days_since is None:
            return True
        return days_since > 60 or member.activity_count == 0
    
    def _get_quality_rating(self, score: float) -> str:
        if score >= 0.7:
            return "优秀"
        elif score >= 0.5:
            return "良好"
        elif score >= 0.3:
            return "一般"
        else:
            return "较差"

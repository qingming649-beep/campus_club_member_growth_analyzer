import random
from datetime import datetime, timedelta
from typing import List, Tuple
import csv
import io

from models import Member, get_club_primary_tags, CLUB_CORE_TAGS


class TestDataGenerator:
    CLUBS = [
        "计算机协会",
        "音乐社",
        "篮球协会",
        "文学社",
        "科技创新协会",
        "志愿者协会",
        "舞蹈社",
        "摄影协会"
    ]
    
    SIGNUP_SOURCES = [
        "线下招新",
        "线上宣传",
        "朋友推荐",
        "社团活动",
        "班级宣传",
        "社交媒体",
        "学校官网"
    ]
    
    ALL_INTEREST_TAGS = [
        "编程", "音乐", "运动", "文学", "科技", "志愿",
        "舞蹈", "摄影", "设计", "创业", "学术", "社交",
        "游戏", "电影", "旅行", "美食", "健身", "艺术",
        "竞赛", "算法", "开发", "AI", "人工智能", "机器人",
        "演奏", "歌唱", "创作", "编曲", "表演", "编舞",
        "美学", "篮球", "团队", "竞技", "阅读", "诗词",
        "发明", "创新", "公益", "服务", "奉献", "爱心"
    ]
    
    GPA_RANGES = [
        "3.5-4.0",
        "3.0-3.5",
        "2.5-3.0",
        "2.0-2.5",
        "2.0以下"
    ]
    
    CSV_FORMAT_DOC = """
================================================================================
                            CSV 文件格式说明
================================================================================

【列说明】
1. 社团名称     : 字符串，如"计算机协会"、"音乐社"
2. 成员年级     : 整数，1-4 表示大一到大四
3. 加入时间     : 日期格式，YYYY-MM-DD，如"2025-09-01"
4. 参加活动次数 : 整数，>= 0
5. 是否担任干事 : 字符串，"是" 或 "否"
6. 最近一次活动时间 : 日期格式，YYYY-MM-DD，可为空
7. 是否退社     : 字符串，"是" 或 "否"
8. 报名来源     : 字符串，如"线下招新"、"线上宣传"等
9. 兴趣标签     : 多个标签用英文逗号分隔，建议用引号包裹
                 格式示例: "编程,科技,竞赛" 或 编程,科技,竞赛
10.学期绩点区间 : 字符串，如"3.0-3.5"、"3.5-4.0"

【兴趣标签格式特别说明】
- 如果标签中包含逗号（实际很少见），必须用双引号包裹整个字段
- 推荐做法：始终用双引号包裹兴趣标签字段
- 正确示例: "编程,科技,竞赛"
- 如果不使用引号，请确保标签名称中不含逗号

【社团与核心标签对应关系】
- 计算机协会:      编程、科技、竞赛、算法、开发、AI、人工智能
- 音乐社:          音乐、演奏、歌唱、创作、编曲
- 篮球协会:        运动、篮球、健身、竞赛
- 文学社:          文学、写作、阅读、创作、诗词
- 科技创新协会:    科技、创新、发明、竞赛、创业、机器人
- 志愿者协会:      志愿、公益、服务、奉献、爱心
- 舞蹈社:          舞蹈、表演、艺术、编舞
- 摄影协会:        摄影、艺术、设计、旅行、美学

【示例数据行】
计算机协会,1,2025-09-15,8,是,2026-04-20,否,线上宣传,"编程,科技,竞赛",3.0-3.5
音乐社,2,2024-09-10,5,否,2026-03-15,否,线下招新,"音乐,歌唱,表演",3.5-4.0
篮球协会,1,2025-09-01,12,否,2026-04-25,否,社团活动,"运动,篮球,健身",2.5-3.0

================================================================================
"""
    
    def __init__(self, seed: int = None):
        if seed is not None:
            random.seed(seed)
        self.reference_date = datetime.now()
    
    def generate_members(self, count: int = 200, 
                         include_interest_bias: bool = True) -> List[Member]:
        members = []
        
        club_weights = self._generate_club_weights()
        
        for _ in range(count):
            member = self._generate_single_member(club_weights, include_interest_bias)
            members.append(member)
        
        return members
    
    def _generate_club_weights(self) -> dict:
        weights = {}
        total_weight = 0
        
        for club in self.CLUBS:
            weight = random.randint(1, 10)
            weights[club] = weight
            total_weight += weight
        
        for club in weights:
            weights[club] /= total_weight
        
        return weights
    
    def _generate_single_member(self, club_weights: dict, 
                                 include_interest_bias: bool) -> Member:
        clubs = list(club_weights.keys())
        weights = list(club_weights.values())
        club_name = random.choices(clubs, weights=weights, k=1)[0]
        
        grade = random.randint(1, 4)
        
        join_days_ago = random.randint(30, 365 * grade)
        join_date = self.reference_date - timedelta(days=join_days_ago)
        
        activity_count = self._generate_activity_count(club_name)
        
        is_leader = random.random() < 0.15
        
        if activity_count > 0:
            max_days_since_activity = min(join_days_ago, 120)
            days_since_activity = random.randint(0, max_days_since_activity)
            last_activity_date = self.reference_date - timedelta(days=days_since_activity)
        else:
            last_activity_date = None
        
        has_left = self._generate_has_left(activity_count, is_leader, join_days_ago)
        
        signup_source = self._generate_signup_source(club_name)
        
        interest_tags = self._generate_interest_tags(club_name, include_interest_bias)
        
        gpa_range = random.choices(
            self.GPA_RANGES,
            weights=[0.2, 0.35, 0.25, 0.15, 0.05],
            k=1
        )[0]
        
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
    
    def _generate_interest_tags(self, club_name: str, 
                                 include_interest_bias: bool) -> List[str]:
        num_tags = random.randint(1, 4)
        
        if not include_interest_bias:
            return random.sample(self.ALL_INTEREST_TAGS, min(num_tags, len(self.ALL_INTEREST_TAGS)))
        
        primary_tags = list(get_club_primary_tags(club_name))
        club_config = CLUB_CORE_TAGS.get(club_name, {})
        secondary_tags = list(club_config.get('secondary_tags', []))
        
        tags = []
        bias_ratio = random.random()
        
        if bias_ratio < 0.6 and primary_tags:
            num_primary = random.randint(1, min(num_tags, len(primary_tags)))
            tags.extend(random.sample(primary_tags, num_primary))
            
            remaining = num_tags - num_primary
            if remaining > 0 and secondary_tags:
                num_secondary = random.randint(0, min(remaining, len(secondary_tags)))
                if num_secondary > 0:
                    tags.extend(random.sample(secondary_tags, num_secondary))
                    remaining -= num_secondary
            
            if remaining > 0:
                other_tags = [t for t in self.ALL_INTEREST_TAGS if t not in tags]
                if other_tags and remaining > 0:
                    tags.extend(random.sample(other_tags, min(remaining, len(other_tags))))
        
        elif bias_ratio < 0.85 and secondary_tags:
            num_secondary = random.randint(1, min(num_tags, len(secondary_tags)))
            tags.extend(random.sample(secondary_tags, num_secondary))
            
            remaining = num_tags - num_secondary
            if remaining > 0:
                other_tags = [t for t in self.ALL_INTEREST_TAGS if t not in tags]
                if other_tags:
                    tags.extend(random.sample(other_tags, min(remaining, len(other_tags))))
        
        else:
            tags = random.sample(self.ALL_INTEREST_TAGS, min(num_tags, len(self.ALL_INTEREST_TAGS)))
        
        return list(set(tags))
    
    def _generate_activity_count(self, club_name: str) -> int:
        club_activity_bias = {
            "计算机协会": random.randint(0, 8),
            "音乐社": random.randint(1, 10),
            "篮球协会": random.randint(2, 12),
            "文学社": random.randint(0, 6),
            "科技创新协会": random.randint(1, 9),
            "志愿者协会": random.randint(3, 15),
            "舞蹈社": random.randint(2, 11),
            "摄影协会": random.randint(1, 8)
        }
        return club_activity_bias.get(club_name, random.randint(0, 8))
    
    def _generate_has_left(self, activity_count: int, is_leader: bool, join_days: int) -> bool:
        if is_leader:
            return random.random() < 0.05
        
        if activity_count == 0:
            if join_days > 180:
                return random.random() < 0.7
            else:
                return random.random() < 0.4
        
        if activity_count >= 5:
            return random.random() < 0.1
        
        if join_days > 300:
            return random.random() < 0.3
        
        return random.random() < 0.15
    
    def _generate_signup_source(self, club_name: str) -> str:
        source_bias = {
            "计算机协会": {"线上宣传": 0.3, "社交媒体": 0.2},
            "音乐社": {"线下招新": 0.3, "朋友推荐": 0.2},
            "篮球协会": {"线下招新": 0.35, "社团活动": 0.2},
            "文学社": {"线上宣传": 0.25, "班级宣传": 0.2},
            "科技创新协会": {"线上宣传": 0.3, "学校官网": 0.2},
            "志愿者协会": {"班级宣传": 0.3, "朋友推荐": 0.2},
            "舞蹈社": {"线下招新": 0.3, "社团活动": 0.25},
            "摄影协会": {"社交媒体": 0.3, "线上宣传": 0.2}
        }
        
        biases = source_bias.get(club_name, {})
        sources = list(self.SIGNUP_SOURCES)
        weights = []
        
        for source in sources:
            if source in biases:
                weights.append(biases[source])
            else:
                weights.append(0.05)
        
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
        
        return random.choices(sources, weights=weights, k=1)[0]
    
    def export_to_csv(self, members: List[Member], filename: str, 
                      quote_interest_tags: bool = True) -> None:
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
            writer.writerow([
                '社团名称', '成员年级', '加入时间', '参加活动次数',
                '是否担任干事', '最近一次活动时间', '是否退社',
                '报名来源', '兴趣标签', '学期绩点区间'
            ])
            
            for member in members:
                interest_str = ','.join(member.interest_tags)
                
                writer.writerow([
                    member.club_name,
                    member.grade,
                    member.join_date.strftime('%Y-%m-%d'),
                    member.activity_count,
                    '是' if member.is_leader else '否',
                    member.last_activity_date.strftime('%Y-%m-%d') if member.last_activity_date else '',
                    '是' if member.has_left else '否',
                    member.signup_source,
                    interest_str,
                    member.gpa_range
                ])
    
    def import_from_csv(self, filename: str) -> List[Member]:
        members = []
        
        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                last_activity_str = row.get('最近一次活动时间', '')
                last_activity_date = None
                if last_activity_str:
                    try:
                        last_activity_date = datetime.strptime(last_activity_str, '%Y-%m-%d')
                    except ValueError:
                        pass
                
                interest_str = row.get('兴趣标签', '')
                interest_tags = self._parse_interest_tags(interest_str)
                
                member = Member(
                    club_name=row['社团名称'],
                    grade=int(row['成员年级']),
                    join_date=datetime.strptime(row['加入时间'], '%Y-%m-%d'),
                    activity_count=int(row['参加活动次数']),
                    is_leader=row['是否担任干事'] == '是',
                    last_activity_date=last_activity_date,
                    has_left=row['是否退社'] == '是',
                    signup_source=row['报名来源'],
                    interest_tags=interest_tags,
                    gpa_range=row['学期绩点区间']
                )
                members.append(member)
        
        return members
    
    def _parse_interest_tags(self, interest_str: str) -> List[str]:
        interest_str = interest_str.strip()
        
        if interest_str.startswith('"') and interest_str.endswith('"'):
            interest_str = interest_str[1:-1]
        elif interest_str.startswith("'") and interest_str.endswith("'"):
            interest_str = interest_str[1:-1]
        
        if not interest_str:
            return []
        
        tags = [tag.strip() for tag in interest_str.split(',') if tag.strip()]
        
        return tags
    
    def print_csv_format_doc(self) -> None:
        print(self.CSV_FORMAT_DOC)
    
    def create_sample_csv_with_format(self, filename: str, 
                                        include_high_match: bool = True,
                                        include_low_match: bool = True,
                                        include_inactive: bool = True) -> Tuple[List[Member], str]:
        members = []
        
        if include_high_match:
            for _ in range(10):
                member = self._create_specific_member(
                    club_name="计算机协会",
                    grade=1,
                    join_days_ago=60,
                    activity_count=5,
                    is_leader=False,
                    last_activity_days=10,
                    has_left=False,
                    signup_source="朋友推荐",
                    interest_tags=["编程", "科技", "竞赛"],
                    gpa_range="3.5-4.0"
                )
                members.append(member)
        
        if include_low_match:
            for _ in range(5):
                member = self._create_specific_member(
                    club_name="计算机协会",
                    grade=2,
                    join_days_ago=120,
                    activity_count=1,
                    is_leader=False,
                    last_activity_days=80,
                    has_left=False,
                    signup_source="社交媒体",
                    interest_tags=["音乐", "舞蹈", "美食"],
                    gpa_range="2.5-3.0"
                )
                members.append(member)
        
        if include_inactive:
            for _ in range(3):
                member = self._create_specific_member(
                    club_name="计算机协会",
                    grade=3,
                    join_days_ago=200,
                    activity_count=0,
                    is_leader=False,
                    last_activity_days=None,
                    has_left=False,
                    signup_source="线下招新",
                    interest_tags=["游戏", "电影"],
                    gpa_range="2.0-2.5"
                )
                members.append(member)
        
        self.export_to_csv(members, filename)
        
        info = f"""
已创建样本 CSV 文件: {filename}
包含:
- {10 if include_high_match else 0} 个高匹配度成员 (兴趣标签与社团核心匹配)
- {5 if include_low_match else 0} 个低匹配度成员 (兴趣标签与社团核心不匹配)
- {3 if include_inactive else 0} 个不活跃成员 (0次活动, 长时间未参与)
"""
        
        return members, info
    
    def _create_specific_member(self, club_name: str, grade: int, 
                                 join_days_ago: int, activity_count: int,
                                 is_leader: bool, last_activity_days: int,
                                 has_left: bool, signup_source: str,
                                 interest_tags: List[str], gpa_range: str) -> Member:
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


if __name__ == '__main__':
    generator = TestDataGenerator(seed=42)
    
    print("=" * 80)
    print("CSV 格式说明:")
    print("=" * 80)
    generator.print_csv_format_doc()
    
    print("\n" + "=" * 80)
    print("生成测试数据...")
    print("=" * 80)
    
    members = generator.generate_members(count=300, include_interest_bias=True)
    generator.export_to_csv(members, 'test_members.csv')
    print(f"已生成 {len(members)} 条测试数据，保存到 test_members.csv")
    
    print("\n" + "=" * 80)
    print("创建验证样本数据...")
    print("=" * 80)
    
    sample_members, info = generator.create_sample_csv_with_format(
        'validation_sample.csv',
        include_high_match=True,
        include_low_match=True,
        include_inactive=True
    )
    print(info)

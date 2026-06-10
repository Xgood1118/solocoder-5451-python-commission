from datetime import date
from typing import List, Dict
from app.models.agent import Agent
from app.models.policy import Policy
from app.config import (
    get_performance_bonus_rate,
    QUARTERLY_CONTEST_TOP_PERCENT,
    QUARTERLY_CONTEST_BONUS_RATE,
    AGENT_LEVELS,
)


class BonusCalculator:
    @staticmethod
    def calculate_performance_bonus(
        annual_fyp: float,
    ) -> Dict:
        rate = get_performance_bonus_rate(annual_fyp)
        bonus = annual_fyp * rate

        return {
            'annual_fyp': annual_fyp,
            'rate': rate,
            'bonus': round(bonus, 2),
            'type': 'performance',
        }

    @staticmethod
    def calculate_management_allowance(
        manager: Agent,
        team_member_commissions: List[Dict],
    ) -> Dict:
        if not manager.is_manager:
            return {
                'allowance': 0.0,
                'team_size': 0,
                'rate': 0.0,
                'reason': '非管理职级',
            }

        level_info = manager.level_info
        allowance_tiers = level_info.get('allowance_tiers', [])
        team_size = len(team_member_commissions)

        rate = 0.0
        for tier in allowance_tiers:
            if team_size <= tier['max_team_size']:
                rate = tier['rate']
                break

        team_total_commission = sum(
            c.get('gross_commission', 0) for c in team_member_commissions
        )
        allowance = team_total_commission * rate

        return {
            'allowance': round(allowance, 2),
            'team_size': team_size,
            'rate': rate,
            'team_total_commission': round(team_total_commission, 2),
            'type': 'management',
        }

    @staticmethod
    def calculate_quarterly_contest_bonus(
        agent_fyp_rankings: List[Dict],
    ) -> Dict[str, float]:
        if not agent_fyp_rankings:
            return {}

        sorted_rankings = sorted(
            agent_fyp_rankings,
            key=lambda x: x.get('fyp', 0),
            reverse=True,
        )

        top_count = max(1, int(len(sorted_rankings) * QUARTERLY_CONTEST_TOP_PERCENT))
        bonuses = {}

        for i, ranking in enumerate(sorted_rankings):
            if i < top_count:
                fyp = ranking.get('fyp', 0)
                bonus = fyp * QUARTERLY_CONTEST_BONUS_RATE
                bonuses[ranking['agent_id']] = round(bonus, 2)
            else:
                break

        return bonuses

    @staticmethod
    def calculate_promotion_bonus(
        agent: Agent,
        annual_fyp: float,
    ) -> Dict:
        current_level = agent.level
        current_level_order = AGENT_LEVELS[current_level]['level']

        next_level = None
        for level_key, level_info in AGENT_LEVELS.items():
            if level_info['level'] == current_level_order + 1:
                next_level = level_key
                break

        if not next_level:
            return {
                'bonus': 0.0,
                'promoted': False,
                'next_level': None,
                'reason': '已达最高等级',
            }

        threshold = AGENT_LEVELS[next_level]['fyp_threshold']
        promoted = annual_fyp >= threshold

        if promoted:
            bonus = annual_fyp * 0.02
        else:
            bonus = 0.0

        return {
            'bonus': round(bonus, 2),
            'promoted': promoted,
            'next_level': next_level,
            'threshold': threshold,
            'annual_fyp': annual_fyp,
            'type': 'promotion',
        }

    @staticmethod
    def calculate_all_bonuses(
        agent: Agent,
        annual_fyp: float,
        team_member_commissions: List[Dict] = None,
    ) -> Dict:
        team_member_commissions = team_member_commissions or []

        performance_bonus = BonusCalculator.calculate_performance_bonus(annual_fyp)
        management_allowance = BonusCalculator.calculate_management_allowance(
            agent, team_member_commissions
        )
        promotion_bonus = BonusCalculator.calculate_promotion_bonus(agent, annual_fyp)

        total_bonus = (
            performance_bonus['bonus']
            + management_allowance['allowance']
            + promotion_bonus['bonus']
        )

        return {
            'performance_bonus': performance_bonus,
            'management_allowance': management_allowance,
            'promotion_bonus': promotion_bonus,
            'quarterly_contest_bonus': 0.0,
            'total_bonus': round(total_bonus, 2),
        }

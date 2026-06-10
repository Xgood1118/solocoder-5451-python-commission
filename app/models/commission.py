from datetime import date
from typing import Dict, List, Tuple
from app.models.agent import Agent
from app.models.policy import Policy
from app.config import (
    get_ryc_rate,
    FYC_RATES_BY_PRODUCT,
)


class CommissionCalculator:
    @staticmethod
    def calculate_fyc(
        policy: Policy,
        agent: Agent,
        calc_date: date,
    ) -> Dict:
        policy_year = policy.get_policy_year(calc_date)
        if policy_year > 1:
            return {
                'fyc': 0.0,
                'policy_year': policy_year,
                'reason': '非首年保单',
            }

        if agent.has_fyc_been_paid(policy.policy_id):
            return {
                'fyc': 0.0,
                'policy_year': policy_year,
                'reason': 'FYC已发放',
            }

        if policy.is_surrendered:
            return {
                'fyc': 0.0,
                'policy_year': policy_year,
                'reason': '保单已退保',
            }

        base_rate = policy.base_fyc_rate
        level_multiplier = agent.level_info.get('fyc_multiplier', 1.0)
        fyc = policy.premium * base_rate * level_multiplier

        return {
            'fyc': round(fyc, 2),
            'base_rate': base_rate,
            'level_multiplier': level_multiplier,
            'premium': policy.premium,
            'policy_year': policy_year,
            'product_type': policy.product_type,
            'product_name': FYC_RATES_BY_PRODUCT[policy.product_type]['name'],
        }

    @staticmethod
    def calculate_ryc(
        policy: Policy,
        agent: Agent,
        calc_date: date,
    ) -> Dict:
        policy_year = policy.get_policy_year(calc_date)

        if policy_year <= 1:
            return {
                'ryc': 0.0,
                'policy_year': policy_year,
                'reason': '首年无续期佣金',
            }

        if policy.is_surrendered:
            surrender_date = policy.surrender_date
            if surrender_date and surrender_date <= calc_date:
                return {
                    'ryc': 0.0,
                    'policy_year': policy_year,
                    'reason': '保单已退保',
                }

        base_rate = get_ryc_rate(policy_year)
        level_multiplier = agent.level_info.get('ryc_multiplier', 1.0)
        ryc = policy.premium * base_rate * level_multiplier

        return {
            'ryc': round(ryc, 2),
            'base_rate': base_rate,
            'level_multiplier': level_multiplier,
            'premium': policy.premium,
            'policy_year': policy_year,
        }

    @staticmethod
    def calculate_policy_commission(
        policy: Policy,
        agent: Agent,
        calc_date: date,
    ) -> Dict:
        fyc_result = CommissionCalculator.calculate_fyc(policy, agent, calc_date)
        ryc_result = CommissionCalculator.calculate_ryc(policy, agent, calc_date)

        total = fyc_result.get('fyc', 0) + ryc_result.get('ryc', 0)

        return {
            'policy_id': policy.policy_id,
            'product_name': policy.product_name,
            'product_type': policy.product_type,
            'premium': policy.premium,
            'fyc': fyc_result.get('fyc', 0),
            'ryc': ryc_result.get('ryc', 0),
            'policy_year': fyc_result.get('policy_year', 1),
            'fyc_detail': fyc_result,
            'ryc_detail': ryc_result,
            'total_commission': round(total, 2),
        }

    @staticmethod
    def calculate_agent_commission(
        agent: Agent,
        policies: List[Policy],
        calc_date: date,
    ) -> Dict:
        policy_commissions = []
        total_fyc = 0.0
        total_ryc = 0.0
        total_fyp = 0.0

        for policy in policies:
            if policy.agent_id != agent.agent_id:
                continue

            result = CommissionCalculator.calculate_policy_commission(
                policy, agent, calc_date
            )
            policy_commissions.append(result)
            total_fyc += result['fyc']
            total_ryc += result['ryc']

            if result['policy_year'] <= 1 and not policy.is_surrendered:
                total_fyp += policy.fyp

        return {
            'agent_id': agent.agent_id,
            'agent_name': agent.name,
            'level': agent.level,
            'level_name': agent.level_info['name'],
            'policy_commissions': policy_commissions,
            'total_fyc': round(total_fyc, 2),
            'total_ryc': round(total_ryc, 2),
            'total_base_commission': round(total_fyc + total_ryc, 2),
            'month_fyp': round(total_fyp, 2),
            'policy_count': len(policy_commissions),
        }

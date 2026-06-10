import pandas as pd
from datetime import date
from typing import List, Dict
from app.models.agent import Agent, agent_repository
from app.models.policy import Policy, policy_repository
from app.models.commission import CommissionCalculator
from app.models.bonus import BonusCalculator
from app.models.deduction import DeductionCalculator
from app.services.audit import audit_log
from app.config import AGENT_LEVELS


class MonthlyCalculator:
    def __init__(self, year: int, month: int):
        self.year = year
        self.month = month
        self.calc_date = date(year, month, 1)
        self.results: Dict[str, Dict] = {}

    def calculate_all(self) -> Dict:
        policy_repository.deduplicate()

        agents = agent_repository.list_active()
        policies = policy_repository.list_effective_in_month(self.year, self.month)
        surrendered_policies = policy_repository.list_surrendered_in_month(self.year, self.month)

        policy_df = pd.DataFrame([p.to_dict() for p in policies])
        surrendered_df = pd.DataFrame([p.to_dict() for p in surrendered_policies])

        agent_commissions = {}
        for agent in agents:
            agent_policies = [p for p in policies if p.agent_id == agent.agent_id]
            commission_result = CommissionCalculator.calculate_agent_commission(
                agent, agent_policies, self.calc_date
            )
            agent_commissions[agent.agent_id] = commission_result

            for pc in commission_result['policy_commissions']:
                if pc['fyc'] > 0:
                    agent.mark_fyc_paid(pc['policy_id'])

        surrender_recoveries_by_agent: Dict[str, List] = {}
        for policy in surrendered_policies:
            agent_id = policy.agent_id
            agent = agent_repository.get(agent_id)
            if not agent:
                continue

            fyc_paid = 0.0
            if agent_id in agent_commissions:
                for pc in agent_commissions[agent_id]['policy_commissions']:
                    if pc['policy_id'] == policy.policy_id:
                        fyc_paid = pc['fyc']
                        break

            recovery = DeductionCalculator.calculate_surrender_recovery(
                policy, fyc_paid, self.calc_date
            )
            if agent_id not in surrender_recoveries_by_agent:
                surrender_recoveries_by_agent[agent_id] = []
            surrender_recoveries_by_agent[agent_id].append(recovery)

        fyp_rankings = []
        for agent_id, comm in agent_commissions.items():
            agent = agent_repository.get(agent_id)
            if agent:
                agent.annual_fyp += comm['month_fyp']
                agent.cumulative_fyp += comm['month_fyp']
                fyp_rankings.append({
                    'agent_id': agent_id,
                    'fyp': agent.annual_fyp,
                })

        quarterly_bonuses = BonusCalculator.calculate_quarterly_contest_bonus(fyp_rankings)

        final_results = {}
        for agent in agents:
            agent_id = agent.agent_id
            commission = agent_commissions.get(agent_id, {})

            team_members = agent_repository.get_team_members(agent_id)
            team_member_commissions = []
            for member in team_members:
                if member.agent_id in agent_commissions:
                    team_member_commissions.append({
                        'gross_commission': agent_commissions[member.agent_id].get(
                            'total_base_commission', 0
                        ),
                    })

            bonuses = BonusCalculator.calculate_all_bonuses(
                agent,
                agent.annual_fyp,
                team_member_commissions,
            )

            if agent_id in quarterly_bonuses:
                bonuses['quarterly_contest_bonus'] = quarterly_bonuses[agent_id]
                bonuses['total_bonus'] += quarterly_bonuses[agent_id]
                bonuses['total_bonus'] = round(bonuses['total_bonus'], 2)

            agent_policies = [p for p in policies if p.agent_id == agent_id]
            surrender_recoveries = surrender_recoveries_by_agent.get(agent_id, [])

            deductions = DeductionCalculator.calculate_all_deductions(
                agent, agent_policies, surrender_recoveries, self.year, self.month
            )

            gross_commission = commission.get('total_base_commission', 0) + bonuses['total_bonus']
            net_commission = gross_commission - deductions['total_deductions']
            net_commission = max(0, net_commission)

            result = {
                'agent_id': agent_id,
                'agent_name': agent.name,
                'level': agent.level,
                'level_name': agent.level_info['name'],
                'year': self.year,
                'month': self.month,
                'commission': commission,
                'bonuses': bonuses,
                'deductions': deductions,
                'gross_commission': round(gross_commission, 2),
                'total_deductions': deductions['total_deductions'],
                'net_commission': round(net_commission, 2),
                'annual_fyp': round(agent.annual_fyp, 2),
                'cumulative_fyp': round(agent.cumulative_fyp, 2),
            }

            final_results[agent_id] = result
            self._check_promotion(agent)

        self.results = final_results
        return final_results

    def _check_promotion(self, agent: Agent):
        current_level_order = agent.level_info['level']
        for level_key, level_info in sorted(
            AGENT_LEVELS.items(), key=lambda x: x[1]['level']
        ):
            if level_info['level'] > current_level_order:
                if agent.annual_fyp >= level_info['fyp_threshold']:
                    old_level = agent.level
                    agent.change_level(level_key, '年度FYP达标晋升', 'system')
                    audit_log.record_level_change(
                        agent.agent_id, old_level, level_key,
                        '年度FYP达标晋升', 'system'
                    )
                    current_level_order = level_info['level']
                else:
                    break

    def get_agent_result(self, agent_id: str) -> Dict:
        return self.results.get(agent_id, {})

    def get_summary(self) -> Dict:
        if not self.results:
            return {}

        total_gross = sum(r['gross_commission'] for r in self.results.values())
        total_net = sum(r['net_commission'] for r in self.results.values())
        total_deductions = sum(r['total_deductions'] for r in self.results.values())

        return {
            'year': self.year,
            'month': self.month,
            'agent_count': len(self.results),
            'total_gross_commission': round(total_gross, 2),
            'total_net_commission': round(total_net, 2),
            'total_deductions': round(total_deductions, 2),
            'average_net_commission': round(total_net / len(self.results), 2) if self.results else 0,
        }

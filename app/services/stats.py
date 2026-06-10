import pandas as pd
from datetime import date, datetime
from typing import Dict, List, Optional
from app.models.agent import agent_repository
from app.models.policy import policy_repository
from app.services.statement import statement_service
from app.config import AGENT_LEVELS, CHURN_ZERO_POLICY_MONTHS


class StatsService:
    def get_monthly_stats(self, year: int, month: int) -> Dict:
        agents = agent_repository.list_active()
        agent_ids = [a.agent_id for a in agents]

        commissions = []
        for agent_id in agent_ids:
            stmt = statement_service.get_statement(agent_id, year, month)
            if stmt:
                commissions.append(stmt)

        if not commissions:
            return {
                'year': year,
                'month': month,
                'agent_count': 0,
                'total_gross': 0,
                'total_net': 0,
                'average_net': 0,
            }

        df = pd.DataFrame(commissions)

        distribution = self._get_commission_distribution(df)
        promotion_rate = self._get_promotion_rate(df, agents)
        churn_rate = self._get_churn_rate(year, month)

        return {
            'year': year,
            'month': month,
            'agent_count': len(commissions),
            'total_gross_commission': round(df['gross_commission'].sum(), 2),
            'total_net_commission': round(df['net_commission'].sum(), 2),
            'average_net_commission': round(df['net_commission'].mean(), 2),
            'median_net_commission': round(df['net_commission'].median(), 2),
            'max_net_commission': round(df['net_commission'].max(), 2),
            'min_net_commission': round(df['net_commission'].min(), 2),
            'commission_distribution': distribution,
            'promotion_rate': promotion_rate,
            'churn_rate': churn_rate,
        }

    def _get_commission_distribution(self, df: pd.DataFrame) -> List[Dict]:
        if df.empty:
            return []

        bins = [0, 1000, 3000, 5000, 10000, 20000, 50000, 100000, float('inf')]
        labels = [
            '0-1000', '1000-3000', '3000-5000', '5000-10000',
            '10000-20000', '20000-50000', '50000-100000', '100000+'
        ]

        df['commission_bracket'] = pd.cut(
            df['net_commission'],
            bins=bins,
            labels=labels,
            right=False,
        )

        distribution = df.groupby('commission_bracket', observed=True).size().reset_index(name='count')
        distribution['percentage'] = (
            distribution['count'] / len(df) * 100
        ).round(2)

        return [
            {'bracket': row['commission_bracket'], 'count': row['count'], 'percentage': row['percentage']}
            for _, row in distribution.iterrows()
        ]

    def _get_promotion_rate(self, df: pd.DataFrame, agents: list) -> Dict:
        total_active = len(agents)
        if total_active == 0:
            return {'rate': 0, 'eligible_count': 0, 'total_count': 0}

        eligible_count = 0
        for agent in agents:
            current_level_order = agent.level_info['level']
            for level_key, level_info in sorted(
                AGENT_LEVELS.items(), key=lambda x: x[1]['level']
            ):
                if level_info['level'] == current_level_order + 1:
                    if agent.annual_fyp >= level_info['fyp_threshold']:
                        eligible_count += 1
                    break

        return {
            'rate': round(eligible_count / total_active * 100, 2),
            'eligible_count': eligible_count,
            'total_count': total_active,
        }

    def _get_churn_rate(self, year: int, month: int) -> Dict:
        all_agents = agent_repository.list_all()
        total_count = len(all_agents)

        if total_count == 0:
            return {'rate': 0, 'churn_count': 0, 'total_count': 0}

        churn_count = 0
        churn_agents = []

        for agent in all_agents:
            zero_policy_months = 0
            for i in range(CHURN_ZERO_POLICY_MONTHS):
                check_date = date(year, month, 1)
                from dateutil.relativedelta import relativedelta
                check_date = check_date - relativedelta(months=i)
                y, m = check_date.year, check_date.month

                stmt = statement_service.get_statement(agent.agent_id, y, m)
                if stmt:
                    policy_count = stmt.get('commission', {}).get('policy_count', 0)
                    if policy_count == 0:
                        zero_policy_months += 1
                else:
                    if agent.is_active:
                        zero_policy_months += 1

            if zero_policy_months >= CHURN_ZERO_POLICY_MONTHS:
                churn_count += 1
                churn_agents.append(agent.agent_id)

        return {
            'rate': round(churn_count / total_count * 100, 2),
            'churn_count': churn_count,
            'total_count': total_count,
            'churn_agents': churn_agents,
        }

    def get_level_distribution(self) -> List[Dict]:
        agents = agent_repository.list_active()
        level_counts = {}

        for agent in agents:
            level = agent.level
            if level not in level_counts:
                level_counts[level] = 0
            level_counts[level] += 1

        result = []
        for level_key, level_info in sorted(AGENT_LEVELS.items(), key=lambda x: x[1]['level']):
            count = level_counts.get(level_key, 0)
            result.append({
                'level': level_key,
                'level_name': level_info['name'],
                'count': count,
                'percentage': round(count / len(agents) * 100, 2) if agents else 0,
            })

        return result

    def get_product_summary(self, year: int, month: int) -> List[Dict]:
        policies = policy_repository.list_effective_in_month(year, month)

        if not policies:
            return []

        df = pd.DataFrame([p.to_dict() for p in policies])
        summary = df.groupby('product_type').agg(
            policy_count=('policy_id', 'count'),
            total_premium=('premium', 'sum'),
            total_fyp=('fyp', 'sum'),
        ).reset_index()

        result = []
        for _, row in summary.iterrows():
            product_type = row['product_type']
            from app.config import FYC_RATES_BY_PRODUCT
            product_info = FYC_RATES_BY_PRODUCT.get(product_type, {})
            result.append({
                'product_type': product_type,
                'product_name': product_info.get('name', product_type),
                'policy_count': int(row['policy_count']),
                'total_premium': round(row['total_premium'], 2),
                'total_fyp': round(row['total_fyp'], 2),
            })

        return result


stats_service = StatsService()

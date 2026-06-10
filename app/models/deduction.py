from datetime import date
from typing import List, Dict
from app.models.agent import Agent
from app.models.policy import Policy
from app.config import (
    get_surrender_recovery,
    COMPLAINT_FINE_RANGE,
    VIOLATION_FINE,
)


class DeductionCalculator:
    @staticmethod
    def calculate_surrender_recovery(
        policy: Policy,
        fyc_paid: float,
        calc_date: date,
    ) -> Dict:
        if not policy.is_surrendered or not policy.surrender_date:
            return {
                'recovery': 0.0,
                'fyc_recovery': 0.0,
                'ryc_recovery': 0.0,
                'reason': '保单未退保',
            }

        days_since_effective = policy.get_days_since_effective(policy.surrender_date)
        rule = get_surrender_recovery(days_since_effective)

        fyc_recovery = fyc_paid * rule['fyc_recovery_ratio']
        ryc_recovery = 0.0

        if rule['ryc_cutoff']:
            ryc_recovery = 0.0

        total_recovery = fyc_recovery + ryc_recovery

        return {
            'recovery': round(total_recovery, 2),
            'fyc_recovery': round(fyc_recovery, 2),
            'ryc_recovery': round(ryc_recovery, 2),
            'days_since_effective': days_since_effective,
            'rule_name': rule['rule_name'],
            'fyc_recovery_ratio': rule['fyc_recovery_ratio'],
            'policy_id': policy.policy_id,
            'type': 'surrender',
        }

    @staticmethod
    def calculate_complaint_fines(
        policies: List[Policy],
        year: int,
        month: int,
    ) -> Dict:
        total_fine = 0.0
        complaint_details = []

        for policy in policies:
            for complaint in policy.complaints:
                complaint_date = date.fromisoformat(complaint['date'])
                if complaint_date.year == year and complaint_date.month == month:
                    fine = complaint['fine_amount']
                    total_fine += fine
                    complaint_details.append({
                        'policy_id': policy.policy_id,
                        'date': complaint['date'],
                        'fine_amount': fine,
                        'reason': complaint.get('reason', ''),
                        'type': 'complaint',
                    })

        return {
            'total_fine': round(total_fine, 2),
            'complaint_count': len(complaint_details),
            'details': complaint_details,
        }

    @staticmethod
    def calculate_violation_fines(
        policies: List[Policy],
        year: int,
        month: int,
    ) -> Dict:
        total_fine = 0.0
        violation_details = []

        for policy in policies:
            for violation in policy.violations:
                violation_date = date.fromisoformat(violation['date'])
                if violation_date.year == year and violation_date.month == month:
                    fine = violation['fine_amount']
                    total_fine += fine
                    violation_details.append({
                        'policy_id': policy.policy_id,
                        'date': violation['date'],
                        'fine_amount': fine,
                        'reason': violation.get('reason', ''),
                        'type': 'violation',
                    })

        return {
            'total_fine': round(total_fine, 2),
            'violation_count': len(violation_details),
            'details': violation_details,
        }

    @staticmethod
    def calculate_all_deductions(
        agent: Agent,
        policies: List[Policy],
        surrender_recoveries: List[Dict],
        year: int,
        month: int,
    ) -> Dict:
        complaint_result = DeductionCalculator.calculate_complaint_fines(
            policies, year, month
        )
        violation_result = DeductionCalculator.calculate_violation_fines(
            policies, year, month
        )

        total_surrender_recovery = sum(
            r.get('recovery', 0) for r in surrender_recoveries
        )

        total_deductions = (
            total_surrender_recovery
            + complaint_result['total_fine']
            + violation_result['total_fine']
        )

        return {
            'surrender_recovery': round(total_surrender_recovery, 2),
            'surrender_details': surrender_recoveries,
            'complaint_fines': complaint_result['total_fine'],
            'complaint_details': complaint_result['details'],
            'complaint_count': complaint_result['complaint_count'],
            'violation_fines': violation_result['total_fine'],
            'violation_details': violation_result['details'],
            'violation_count': violation_result['violation_count'],
            'total_deductions': round(total_deductions, 2),
        }

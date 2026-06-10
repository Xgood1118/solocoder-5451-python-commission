from datetime import date, datetime
from typing import Optional, List, Dict
from dateutil.relativedelta import relativedelta
from app.config import FYC_RATES_BY_PRODUCT


class Policy:
    def __init__(
        self,
        policy_id: str,
        agent_id: str,
        product_type: str,
        product_name: str,
        premium: float,
        effective_date: date,
        policy_term_years: int = 20,
        is_surrendered: bool = False,
        surrender_date: Optional[date] = None,
    ):
        if product_type not in FYC_RATES_BY_PRODUCT:
            raise ValueError(f'无效险种: {product_type}')
        self.policy_id = policy_id
        self.agent_id = agent_id
        self.product_type = product_type
        self.product_name = product_name
        self.premium = premium
        self.effective_date = effective_date
        self.policy_term_years = policy_term_years
        self.is_surrendered = is_surrendered
        self.surrender_date = surrender_date
        self.complaints: List[Dict] = []
        self.violations: List[Dict] = []

    @property
    def fyp(self) -> float:
        return self.premium

    @property
    def product_info(self) -> dict:
        return FYC_RATES_BY_PRODUCT.get(self.product_type, {})

    @property
    def base_fyc_rate(self) -> float:
        return self.product_info.get('rate', 0.0)

    def get_policy_year(self, calc_date: date) -> int:
        delta = relativedelta(calc_date, self.effective_date)
        return delta.years + 1

    def get_days_since_effective(self, calc_date: date) -> int:
        return (calc_date - self.effective_date).days

    def is_effective_in_month(self, year: int, month: int) -> bool:
        if self.is_surrendered and self.surrender_date:
            if self.surrender_date.year < year or (
                self.surrender_date.year == year and self.surrender_date.month < month
            ):
                return False
        if self.effective_date.year > year or (
            self.effective_date.year == year and self.effective_date.month > month
        ):
            return False
        return True

    def surrender(self, surrender_date: date):
        self.is_surrendered = True
        self.surrender_date = surrender_date

    def add_complaint(self, complaint_date: date, fine_amount: float, reason: str = ''):
        self.complaints.append({
            'date': complaint_date.isoformat(),
            'fine_amount': fine_amount,
            'reason': reason,
        })

    def add_violation(self, violation_date: date, fine_amount: float, reason: str = ''):
        self.violations.append({
            'date': violation_date.isoformat(),
            'fine_amount': fine_amount,
            'reason': reason,
        })

    def to_dict(self) -> dict:
        return {
            'policy_id': self.policy_id,
            'agent_id': self.agent_id,
            'product_type': self.product_type,
            'product_name': self.product_name,
            'premium': self.premium,
            'fyp': self.fyp,
            'effective_date': self.effective_date.isoformat(),
            'policy_term_years': self.policy_term_years,
            'is_surrendered': self.is_surrendered,
            'surrender_date': self.surrender_date.isoformat() if self.surrender_date else None,
            'complaints': self.complaints,
            'violations': self.violations,
        }


class PolicyRepository:
    def __init__(self):
        self._policies: Dict[str, Policy] = {}
        self._business_keys: set = set()

    def _get_business_key(self, policy: Policy) -> tuple:
        return (
            policy.agent_id,
            policy.product_type,
            policy.effective_date.isoformat(),
            policy.premium,
        )

    def add(self, policy: Policy) -> bool:
        business_key = self._get_business_key(policy)
        if business_key in self._business_keys:
            return False

        if policy.policy_id in self._policies:
            return False

        self._policies[policy.policy_id] = policy
        self._business_keys.add(business_key)
        return True

    def get(self, policy_id: str) -> Optional[Policy]:
        return self._policies.get(policy_id)

    def list_all(self) -> List[Policy]:
        return list(self._policies.values())

    def list_by_agent(self, agent_id: str) -> List[Policy]:
        return [p for p in self._policies.values() if p.agent_id == agent_id]

    def list_active(self) -> List[Policy]:
        return [p for p in self._policies.values() if not p.is_surrendered]

    def list_effective_in_month(self, year: int, month: int) -> List[Policy]:
        return [p for p in self._policies.values() if p.is_effective_in_month(year, month)]

    def list_surrendered_in_month(self, year: int, month: int) -> List[Policy]:
        result = []
        for p in self._policies.values():
            if p.is_surrendered and p.surrender_date:
                if p.surrender_date.year == year and p.surrender_date.month == month:
                    result.append(p)
        return result

    def to_dict(self) -> dict:
        return {pid: p.to_dict() for pid, p in self._policies.items()}

    def count(self) -> int:
        return len(self._policies)

    def deduplicate(self):
        seen = set()
        to_remove = []
        for pid, policy in self._policies.items():
            key = (policy.agent_id, policy.product_type, policy.effective_date.isoformat(), policy.premium)
            if key in seen:
                to_remove.append(pid)
            else:
                seen.add(key)
        for pid in to_remove:
            del self._policies[pid]
        return len(to_remove)


policy_repository = PolicyRepository()

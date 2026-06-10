from datetime import date, datetime
from typing import Optional, List, Dict
from app.config import AGENT_LEVELS


class Agent:
    def __init__(
        self,
        agent_id: str,
        name: str,
        level: str = 'probation',
        email: Optional[str] = None,
        phone: Optional[str] = None,
        hire_date: Optional[date] = None,
        manager_id: Optional[str] = None,
        is_active: bool = True,
        leave_date: Optional[date] = None,
    ):
        self.agent_id = agent_id
        self.name = name
        self.level = level
        self.email = email
        self.phone = phone
        self.hire_date = hire_date or date.today()
        self.manager_id = manager_id
        self.is_active = is_active
        self.leave_date = leave_date
        self.team_member_ids: List[str] = []
        self.level_history: List[Dict] = []
        self.cumulative_fyp: float = 0.0
        self.annual_fyp: float = 0.0
        self.fyc_paid_policies: set = set()

    @property
    def level_info(self) -> dict:
        return AGENT_LEVELS.get(self.level, AGENT_LEVELS['probation'])

    @property
    def is_manager(self) -> bool:
        return self.level_info.get('is_manager', False)

    def to_dict(self) -> dict:
        return {
            'agent_id': self.agent_id,
            'name': self.name,
            'level': self.level,
            'level_name': self.level_info['name'],
            'email': self.email,
            'phone': self.phone,
            'hire_date': self.hire_date.isoformat() if self.hire_date else None,
            'manager_id': self.manager_id,
            'is_active': self.is_active,
            'leave_date': self.leave_date.isoformat() if self.leave_date else None,
            'team_member_ids': self.team_member_ids,
            'cumulative_fyp': self.cumulative_fyp,
            'annual_fyp': self.annual_fyp,
        }

    def add_team_member(self, member_id: str):
        if member_id not in self.team_member_ids:
            self.team_member_ids.append(member_id)

    def remove_team_member(self, member_id: str):
        if member_id in self.team_member_ids:
            self.team_member_ids.remove(member_id)

    def change_level(self, new_level: str, reason: str, operator: str = 'system'):
        if new_level not in AGENT_LEVELS:
            raise ValueError(f'无效等级: {new_level}')
        old_level = self.level
        if old_level == new_level:
            return
        self.level_history.append({
            'timestamp': datetime.now().isoformat(),
            'old_level': old_level,
            'new_level': new_level,
            'reason': reason,
            'operator': operator,
        })
        self.level = new_level

    def mark_fyc_paid(self, policy_id: str):
        self.fyc_paid_policies.add(policy_id)

    def has_fyc_been_paid(self, policy_id: str) -> bool:
        return policy_id in self.fyc_paid_policies


class AgentRepository:
    def __init__(self):
        self._agents: Dict[str, Agent] = {}

    def add(self, agent: Agent):
        self._agents[agent.agent_id] = agent
        if agent.manager_id:
            manager = self._agents.get(agent.manager_id)
            if manager:
                manager.add_team_member(agent.agent_id)

    def get(self, agent_id: str) -> Optional[Agent]:
        return self._agents.get(agent_id)

    def list_all(self) -> List[Agent]:
        return list(self._agents.values())

    def list_active(self) -> List[Agent]:
        return [a for a in self._agents.values() if a.is_active]

    def list_managers(self) -> List[Agent]:
        return [a for a in self._agents.values() if a.is_manager and a.is_active]

    def get_team_members(self, manager_id: str) -> List[Agent]:
        manager = self.get(manager_id)
        if not manager:
            return []
        return [self.get(mid) for mid in manager.team_member_ids if self.get(mid)]

    def to_dict(self) -> dict:
        return {aid: a.to_dict() for aid, a in self._agents.items()}

    def count(self) -> int:
        return len(self._agents)


agent_repository = AgentRepository()

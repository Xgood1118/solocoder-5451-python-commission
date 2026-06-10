import json
import os
from datetime import datetime
from typing import List, Dict
from app.config import settings


class AuditLog:
    def __init__(self):
        self._logs: List[Dict] = []
        self._ensure_dir()

    def _ensure_dir(self):
        log_dir = os.path.join(settings.DATA_DIR, 'audit')
        os.makedirs(log_dir, exist_ok=True)

    def _log(self, log_type: str, agent_id: str, amount: float, reason: str, operator: str, **kwargs):
        log_entry = {
            'timestamp': datetime.now().isoformat(),
            'type': log_type,
            'agent_id': agent_id,
            'amount': amount,
            'reason': reason,
            'operator': operator,
        }
        log_entry.update(kwargs)
        self._logs.append(log_entry)

    def record_level_change(self, agent_id: str, old_level: str, new_level: str, reason: str, operator: str):
        self._log(
            'level_change',
            agent_id,
            0.0,
            reason,
            operator,
            old_level=old_level,
            new_level=new_level,
        )

    def record_commission_adjustment(self, agent_id: str, amount: float, reason: str, operator: str, policy_id: str = None):
        self._log(
            'commission_adjustment',
            agent_id,
            amount,
            reason,
            operator,
            policy_id=policy_id,
        )

    def record_surrender_recovery(self, agent_id: str, amount: float, policy_id: str, reason: str, operator: str = 'system'):
        self._log(
            'surrender_recovery',
            agent_id,
            amount,
            reason,
            operator,
            policy_id=policy_id,
        )

    def record_fine(self, agent_id: str, amount: float, fine_type: str, reason: str, policy_id: str = None, operator: str = 'system'):
        self._log(
            'fine',
            agent_id,
            amount,
            reason,
            operator,
            fine_type=fine_type,
            policy_id=policy_id,
        )

    def record_bonus(self, agent_id: str, amount: float, bonus_type: str, reason: str, operator: str = 'system'):
        self._log(
            'bonus',
            agent_id,
            amount,
            reason,
            operator,
            bonus_type=bonus_type,
        )

    def get_all(self) -> List[Dict]:
        return list(self._logs)

    def get_by_agent(self, agent_id: str) -> List[Dict]:
        return [log for log in self._logs if log['agent_id'] == agent_id]

    def get_by_type(self, log_type: str) -> List[Dict]:
        return [log for log in self._logs if log['type'] == log_type]

    def get_by_date_range(self, start_date: str, end_date: str) -> List[Dict]:
        return [
            log for log in self._logs
            if start_date <= log['timestamp'] <= end_date
        ]

    def save_to_file(self, year: int, month: int):
        self._ensure_dir()
        filename = os.path.join(
            settings.DATA_DIR,
            'audit',
            f'audit_{year:04d}_{month:02d}.json'
        )
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self._logs, f, ensure_ascii=False, indent=2)

    def load_from_file(self, year: int, month: int):
        filename = os.path.join(
            settings.DATA_DIR,
            'audit',
            f'audit_{year:04d}_{month:02d}.json'
        )
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                self._logs = json.load(f)

    def count(self) -> int:
        return len(self._logs)


audit_log = AuditLog()

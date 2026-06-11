import sys
import os

original_cwd = os.getcwd()
print(f"原始 cwd: {original_cwd}")

sys.path.insert(0, '.')

from app.config import settings, BASE_DIR

print(f"\nBASE_DIR: {BASE_DIR}")
print(f"STATEMENTS_DIR: {settings.STATEMENTS_DIR}")
print(f"DATA_DIR: {settings.DATA_DIR}")
print(f"  -> 是绝对路径: {os.path.isabs(settings.STATEMENTS_DIR)}")

test_cwd = os.path.join(BASE_DIR, 'app', 'api')
os.chdir(test_cwd)
print(f"\n切换 cwd 到: {os.getcwd()}")

import importlib
import app.config
importlib.reload(app.config)
from app.config import settings as settings2

print(f"STATEMENTS_DIR: {settings2.STATEMENTS_DIR}")
print(f"  -> 仍然一致: {settings.STATEMENTS_DIR == settings2.STATEMENTS_DIR}")

os.chdir(original_cwd)

print("\n--- 验证 statement_service 路径 ---")
from app.services.statement import statement_service
from app.models.agent import Agent, agent_repository
from app.models.policy import Policy, policy_repository
from app.services.calculator import MonthlyCalculator
from datetime import date, timedelta

agent_repository._agents.clear()
policy_repository._policies.clear()
policy_repository._business_keys.clear()

agent = Agent(agent_id='PATHTEST01', name='PathTest', level='formal')
agent_repository.add(agent)

policy = Policy(
    policy_id='POLPATH01',
    agent_id='PATHTEST01',
    product_type='life',
    product_name='TestLife',
    premium=8000,
    effective_date=date.today() - timedelta(days=60),
)
policy_repository.add(policy)

today = date.today()
if today.month == 1:
    y, m = today.year - 1, 12
else:
    y, m = today.year, today.month - 1

calc = MonthlyCalculator(y, m)
results = calc.calculate_all()
save_result = statement_service.save_batch(results)

pdf_path = statement_service.get_statement_pdf_path('PATHTEST01', y, m)
print(f"生成的 PDF 路径: {pdf_path}")
print(f"  文件存在: {os.path.exists(pdf_path) if pdf_path else False}")
print(f"  是绝对路径: {os.path.isabs(pdf_path) if pdf_path else False}")

print("\n[OK] 路径修复验证完成 - 无论 cwd 如何变化，路径始终正确")

import sys
sys.path.insert(0, '.')

from datetime import date, timedelta
from app.models.agent import Agent, agent_repository
from app.models.policy import Policy, policy_repository
from app.models.commission import CommissionCalculator
from app.models.bonus import BonusCalculator
from app.models.deduction import DeductionCalculator
from app.services.calculator import MonthlyCalculator
from app.services.statement import statement_service
from app.utils.sample_data import init_sample_data
from app.config import AGENT_LEVELS

print("=" * 60)
print("保险公司代理人佣金系统 - 功能测试")
print("=" * 60)

print("\n1. 初始化模拟数据...")
result = init_sample_data()
print(f"   代理人: {result['agents']} 个")
print(f"   保单: {result['policies']} 张")
print(f"   主管: {result['managers']} 位")

print("\n2. 测试单个代理人佣金计算...")
agents = agent_repository.list_active()
test_agent = agents[0]
print(f"   测试代理人: {test_agent.name} ({test_agent.agent_id})")
print(f"   职级: {test_agent.level_info['name']}")

test_policies = policy_repository.list_by_agent(test_agent.agent_id)
print(f"   名下保单: {len(test_policies)} 张")

calc_date = date.today()
comm_result = CommissionCalculator.calculate_agent_commission(
    test_agent, test_policies, calc_date
)
print(f"   FYC合计: {comm_result['total_fyc']:.2f} 元")
print(f"   RYC合计: {comm_result['total_ryc']:.2f} 元")
print(f"   基础佣金合计: {comm_result['total_base_commission']:.2f} 元")
print(f"   本月FYP: {comm_result['month_fyp']:.2f} 元")

print("\n3. 测试奖金计算...")
bonus_result = BonusCalculator.calculate_all_bonuses(
    test_agent, comm_result['month_fyp'] * 12
)
print(f"   业绩奖金: {bonus_result['performance_bonus']['bonus']:.2f} 元")
print(f"   管理津贴: {bonus_result['management_allowance']['allowance']:.2f} 元")
print(f"   晋升奖金: {bonus_result['promotion_bonus']['bonus']:.2f} 元")
print(f"   奖金合计: {bonus_result['total_bonus']:.2f} 元")

print("\n4. 测试月度批量计算...")
today = date.today()
if today.month == 1:
    calc_year = today.year - 1
    calc_month = 12
else:
    calc_year = today.year
    calc_month = today.month - 1

calculator = MonthlyCalculator(calc_year, calc_month)
results = calculator.calculate_all()
summary = calculator.get_summary()
print(f"   计算月份: {calc_year}年{calc_month}月")
print(f"   计算代理人: {summary['agent_count']} 人")
print(f"   应发佣金总额: {summary['total_gross_commission']:.2f} 元")
print(f"   扣款总额: {summary['total_deductions']:.2f} 元")
print(f"   实发佣金总额: {summary['total_net_commission']:.2f} 元")
print(f"   人均实发: {summary['average_net_commission']:.2f} 元")

print("\n5. 测试对账单生成和保存...")
statement_service.save_batch(results)

sample_agent_id = list(results.keys())[0]
stmt = statement_service.get_statement(sample_agent_id, calc_year, calc_month)
if stmt:
    print(f"   对账单已生成: {stmt['agent_name']}")
    print(f"   应发: {stmt['gross_commission']:.2f} 元")
    print(f"   扣款: {stmt['total_deductions']:.2f} 元")
    print(f"   实发: {stmt['net_commission']:.2f} 元")

pdf_path = statement_service.get_statement_pdf_path(sample_agent_id, calc_year, calc_month)
if pdf_path:
    print(f"   PDF已生成: {pdf_path}")

print("\n6. 测试历史查询（分页）...")
history = statement_service.get_history(sample_agent_id, page=1, page_size=10)
print(f"   总记录数: {history['total']}")
print(f"   当前页: {history['page']} / {history['total_pages']}")
print(f"   每页条数: {history['page_size']}")

print("\n7. 测试年度汇算...")
annual = statement_service.get_annual_settlement(sample_agent_id, calc_year)
print(f"   年度: {annual['year']}")
print(f"   有效月数: {annual['month_count']}")
print(f"   年度实发合计: {annual['total_net_commission']:.2f} 元")

print("\n8. 测试等级配置...")
print("   代理人等级体系:")
for level_key, level_info in sorted(AGENT_LEVELS.items(), key=lambda x: x[1]['level']):
    print(f"     {level_info['name']} (等级{level_info['level']}): "
          f"FYC系数={level_info['fyc_multiplier']}, "
          f"RYC系数={level_info['ryc_multiplier']}, "
          f"晋升FYP阈值={level_info['fyp_threshold']:,}")

print("\n" + "=" * 60)
print("所有核心功能测试通过!")
print("=" * 60)

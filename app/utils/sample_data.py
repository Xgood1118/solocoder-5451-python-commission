from datetime import date, timedelta
import random
from app.models.agent import Agent, agent_repository
from app.models.policy import Policy, policy_repository
from app.config import FYC_RATES_BY_PRODUCT, AGENT_LEVELS


def init_sample_data():
    agent_repository._agents.clear()
    policy_repository._policies.clear()

    first_names = ['张', '李', '王', '刘', '陈', '杨', '黄', '赵', '周', '吴',
                   '徐', '孙', '马', '朱', '胡', '郭', '何', '高', '林', '罗']
    last_names = ['伟', '芳', '娜', '敏', '静', '丽', '强', '磊', '军', '洋',
                  '勇', '艳', '杰', '娟', '涛', '明', '超', '秀英', '霞', '平']

    product_types = list(FYC_RATES_BY_PRODUCT.keys())
    product_names = {
        'accident': ['安心意外险', '畅行无忧险', '全年综合意外险'],
        'life': ['幸福终身寿险', '祥瑞定期寿险', '爱家守护寿险'],
        'health': ['康健重疾险', '守护健康险', '安心百万医疗险'],
        'annuity': ['金色年华年金险', '锦绣前程教育金', '颐养天年年金'],
    }

    levels = list(AGENT_LEVELS.keys())

    agents = []
    for i in range(1, 51):
        agent_id = f'AGT{i:04d}'
        name = random.choice(first_names) + random.choice(last_names)
        level = random.choices(levels, weights=[0.1, 0.3, 0.25, 0.2, 0.1, 0.05])[0]

        hire_year = 2020 + random.randint(0, 4)
        hire_month = random.randint(1, 12)
        hire_day = random.randint(1, 28)
        hire_date = date(hire_year, hire_month, hire_day)

        manager_id = None

        email = f'agent{i:04d}@example.com'
        phone = f'138{random.randint(10000000, 99999999)}'

        agent = Agent(
            agent_id=agent_id,
            name=name,
            level=level,
            email=email,
            phone=phone,
            hire_date=hire_date,
            manager_id=manager_id,
        )
        agents.append(agent)
        agent_repository.add(agent)

    managers = [a for a in agents if a.is_manager]
    non_managers = [a for a in agents if not a.is_manager]

    for agent in non_managers:
        if random.random() < 0.7 and managers:
            manager = random.choice(managers)
            agent.manager_id = manager.agent_id
            manager.add_team_member(agent.agent_id)

    today = date.today()
    policy_count = 0

    for agent in agents:
        num_policies = random.randint(5, 30)

        for _ in range(num_policies):
            product_type = random.choice(product_types)
            product_name = random.choice(product_names[product_type])

            if product_type == 'accident':
                premium = random.choice([100, 200, 300, 500, 800, 1000])
            elif product_type == 'health':
                premium = random.choice([2000, 3000, 5000, 8000, 10000])
            elif product_type == 'life':
                premium = random.choice([3000, 5000, 8000, 10000, 15000, 20000])
            else:
                premium = random.choice([5000, 10000, 20000, 30000, 50000])

            months_ago = random.randint(0, 60)
            effective_date = today - timedelta(days=months_ago * 30)
            effective_date = date(effective_date.year, effective_date.month, 1)

            policy_term = random.choice([10, 15, 20, 30])

            is_surrendered = False
            surrender_date = None
            if random.random() < 0.1 and months_ago > 1:
                is_surrendered = True
                surrender_months = random.randint(1, months_ago)
                surrender_date = today - timedelta(days=surrender_months * 30)

            policy_id = f'POL{policy_count:06d}'
            policy_count += 1

            policy = Policy(
                policy_id=policy_id,
                agent_id=agent.agent_id,
                product_type=product_type,
                product_name=product_name,
                premium=premium,
                effective_date=effective_date,
                policy_term_years=policy_term,
                is_surrendered=is_surrendered,
                surrender_date=surrender_date,
            )

            if random.random() < 0.05:
                fine = random.choice([200, 500, 1000, 2000])
                complaint_date = today - timedelta(days=random.randint(1, 30))
                policy.add_complaint(complaint_date, fine, '客户服务投诉')

            if random.random() < 0.02:
                violation_date = today - timedelta(days=random.randint(1, 30))
                policy.add_violation(violation_date, 5000, '违规销售行为')

            policy_repository.add(policy)

    return {
        'agents': agent_repository.count(),
        'policies': policy_repository.count(),
        'managers': len([a for a in agents if a.is_manager]),
    }

import os
from dotenv import load_dotenv
from datetime import date

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(os.path.join(BASE_DIR, '.env'))


def _resolve_path(path_value: str) -> str:
    if os.path.isabs(path_value):
        return path_value
    return os.path.abspath(os.path.join(BASE_DIR, path_value))


class Settings:
    FLASK_PORT = int(os.getenv('FLASK_PORT', 7000))
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')

    SMTP_HOST = os.getenv('SMTP_HOST', 'localhost')
    SMTP_PORT = int(os.getenv('SMTP_PORT', 25))
    SMTP_USER = os.getenv('SMTP_USER', '')
    SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
    SMTP_FROM = os.getenv('SMTP_FROM', 'noreply@insurance.com')

    STATEMENTS_DIR = _resolve_path(os.getenv('STATEMENTS_DIR', 'statements'))
    DATA_DIR = _resolve_path(os.getenv('DATA_DIR', 'data'))

    DEFAULT_COMPUTE_MONTH = None


settings = Settings()


AGENT_LEVELS = {
    'probation': {
        'name': '试用',
        'level': 1,
        'fyc_multiplier': 0.8,
        'ryc_multiplier': 0.8,
        'fyp_threshold': 0,
        'is_manager': False,
    },
    'formal': {
        'name': '正式',
        'level': 2,
        'fyc_multiplier': 1.0,
        'ryc_multiplier': 1.0,
        'fyp_threshold': 30000,
        'is_manager': False,
    },
    'senior': {
        'name': '资深',
        'level': 3,
        'fyc_multiplier': 1.15,
        'ryc_multiplier': 1.1,
        'fyp_threshold': 100000,
        'is_manager': False,
    },
    'supervisor': {
        'name': '主管',
        'level': 4,
        'fyc_multiplier': 1.3,
        'ryc_multiplier': 1.2,
        'fyp_threshold': 300000,
        'is_manager': True,
        'allowance_tiers': [
            {'max_team_size': 5, 'rate': 0.02},
            {'max_team_size': 20, 'rate': 0.03},
            {'max_team_size': 9999, 'rate': 0.05},
        ],
    },
    'senior_supervisor': {
        'name': '高级主管',
        'level': 5,
        'fyc_multiplier': 1.5,
        'ryc_multiplier': 1.3,
        'fyp_threshold': 800000,
        'is_manager': True,
        'allowance_tiers': [
            {'max_team_size': 5, 'rate': 0.03},
            {'max_team_size': 20, 'rate': 0.04},
            {'max_team_size': 9999, 'rate': 0.06},
        ],
    },
    'director': {
        'name': '总监',
        'level': 6,
        'fyc_multiplier': 1.8,
        'ryc_multiplier': 1.5,
        'fyp_threshold': 2000000,
        'is_manager': True,
        'allowance_tiers': [
            {'max_team_size': 5, 'rate': 0.04},
            {'max_team_size': 20, 'rate': 0.05},
            {'max_team_size': 9999, 'rate': 0.07},
        ],
    },
}


FYC_RATES_BY_PRODUCT = {
    'accident': {'name': '意外险', 'rate': 0.20},
    'life': {'name': '寿险', 'rate': 0.25},
    'health': {'name': '健康险', 'rate': 0.30},
    'annuity': {'name': '年金险', 'rate': 0.35},
}


RYC_SCHEDULE = [
    {'year': 1, 'rate': 0.0, 'note': '首年无续期佣金'},
    {'year': 2, 'rate': 0.08, 'note': '第二年'},
    {'year': 3, 'rate': 0.05, 'note': '第三年'},
    {'year': 4, 'rate': 0.05, 'note': '第四年'},
    {'year': 5, 'rate': 0.05, 'note': '第五年'},
    {'year': 6, 'rate': 0.02, 'note': '第六年及以后'},
]


def get_ryc_rate(policy_year: int) -> float:
    if policy_year <= 1:
        return 0.0
    for tier in reversed(RYC_SCHEDULE):
        if policy_year >= tier['year']:
            return tier['rate']
    return RYC_SCHEDULE[-1]['rate']


PERFORMANCE_BONUS_TIERS = [
    {'fyp_threshold': 50000, 'rate': 0.05, 'name': '5万档'},
    {'fyp_threshold': 100000, 'rate': 0.08, 'name': '10万档'},
    {'fyp_threshold': 200000, 'rate': 0.12, 'name': '20万档'},
]


def get_performance_bonus_rate(annual_fyp: float) -> float:
    rate = 0.0
    for tier in PERFORMANCE_BONUS_TIERS:
        if annual_fyp >= tier['fyp_threshold']:
            rate = tier['rate']
    return rate


SURRENDER_RECOVERY_RULES = [
    {'days_threshold': 15, 'fyc_recovery_ratio': 1.0, 'ryc_cutoff': True, 'name': '15天内'},
    {'days_threshold': 90, 'fyc_recovery_ratio': 0.5, 'ryc_cutoff': True, 'name': '15-90天'},
    {'days_threshold': 99999, 'fyc_recovery_ratio': 0.0, 'ryc_cutoff': True, 'name': '90天以上'},
]


def get_surrender_recovery(days_since_effective: int) -> dict:
    for rule in SURRENDER_RECOVERY_RULES:
        if days_since_effective <= rule['days_threshold']:
            return {
                'fyc_recovery_ratio': rule['fyc_recovery_ratio'],
                'ryc_cutoff': rule['ryc_cutoff'],
                'rule_name': rule['name'],
            }
    return {
        'fyc_recovery_ratio': 0.0,
        'ryc_cutoff': True,
        'rule_name': '超期',
    }


COMPLAINT_FINE_RANGE = {
    'min': 200,
    'max': 2000,
    'default': 500,
}


VIOLATION_FINE = 5000


QUARTERLY_CONTEST_TOP_PERCENT = 0.1
QUARTERLY_CONTEST_BONUS_RATE = 0.03


CHURN_ZERO_POLICY_MONTHS = 3


DEFAULT_PAGE_SIZE = 12
MAX_PAGE_SIZE = 60


CHINESE_FONT_PATHS = [
    'C:/Windows/Fonts/msyh.ttc',
    'C:/Windows/Fonts/simhei.ttf',
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    '/System/Library/Fonts/PingFang.ttc',
]

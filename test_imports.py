import sys
sys.path.insert(0, '.')

print("Step 1: Import config...")
from app.config import AGENT_LEVELS
print("  OK")

print("Step 2: Import agent model...")
from app.models.agent import Agent, agent_repository
print("  OK")

print("Step 3: Import policy model...")
from app.models.policy import Policy, policy_repository
print("  OK")

print("Step 4: Import commission...")
from app.models.commission import CommissionCalculator
print("  OK")

print("Step 5: Import bonus...")
from app.models.bonus import BonusCalculator
print("  OK")

print("Step 6: Import deduction...")
from app.models.deduction import DeductionCalculator
print("  OK")

print("Step 7: Import sample_data...")
from app.utils.sample_data import init_sample_data
print("  OK")

print("\nAll imports successful!")

from typing import Set
from module import Module


class ModuleCalculator:
    def __init__(self, modules: Set[Module], target: float):
        self.modules = modules
        self.total_credits = sum(module.credits for module in modules)
        self.target_grade = float(target)

    def graded_totals(self):
        points = credits = 0.0
        for module in self.modules:
            points += module.calculate_overall_grade() * module.credits
            credits += module.credits * sum(
                test.weight for test in module.tests if not test.is_incomplete()
            )
        return points, credits

    def calculate(self) -> None:
        points, credits = self.graded_totals()
        remaining = self.total_credits - credits
        if remaining <= 1e-9:
            print("No credits remaining.")
            return
        required = (self.target_grade * self.total_credits - points) / remaining
        print(f"Required average on remaining work: {required:.2f}%")

    def calculate_overall_grade(self) -> float | None:
        points, credits = self.graded_totals()
        return points / credits if credits else None

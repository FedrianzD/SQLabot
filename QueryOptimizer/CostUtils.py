from typing import Optional 
from StorageManager.classes import Statistic
from Nodes import ConditionNode, ConditionLeaf, ConditionOperator

class CostUtils:
    
    @staticmethod
    def estimate_selectivity(condition: ConditionNode, stats: Statistic) -> float:
        try:
            if isinstance(condition, ConditionLeaf):
                condition_str = condition.condition
                
                # EQUALITY condition
                if '=' in condition_str:
                    # For equality, try to use number of distinct values
                    attr = CostUtils._extract_attribute(condition_str)
                    if attr:
                        distinct_vals = stats.V_a_r.get(attr, stats.n_r)
                        return 1.0 / max(1, distinct_vals)
                    return 1.0 / stats.n_r
                    
                # RANGE condition
                return 0.5
                
            if isinstance(condition, ConditionOperator):
                left_sel = CostUtils.estimate_selectivity(condition.left, stats)
                right_sel = CostUtils.estimate_selectivity(condition.right, stats)
                
                # Conjunctive use P(A AND B) = P(A) * P(B)
                if condition.operator == "AND":
                    return left_sel * right_sel
                
                # Disjunctive use P(A OR B) = P(A) + P(B) - P(A) * P(B)
                if condition.operator == "OR":
                    return left_sel + right_sel - (left_sel * right_sel)
                    
            return 1.0

        except Exception as e:
            print(f"Error estimating selectivity: {e}")
            return 1.0

    @staticmethod
    def estimate_matching_records(stats: Statistic, selectivity: float) -> int:
        return max(1, int(stats.n_r * selectivity))

    @staticmethod
    def estimate_matching_blocks(stats: Statistic, selectivity: float) -> int:
        return max(1, int(stats.b_r * selectivity))

    @staticmethod
    def estimate_join_size(left_stats: Statistic, right_stats: Statistic, 
                          left_attr: str, right_attr: str) -> int:
        try:
            # Strip table aliases from attributes if present
            left_attr = left_attr.split('.')[-1]
            right_attr = right_attr.split('.')[-1]
            
            # Get distinct values for join attributes
            left_distinct = left_stats.V_a_r.get(left_attr, left_stats.n_r)
            right_distinct = right_stats.V_a_r.get(right_attr, right_stats.n_r)
            
            # Use smaller number of distinct values for estimate
            distinct_vals = min(left_distinct, right_distinct)
            
            # Join size estimate = (size of left * size of right) / distinct values 
            return max(1, int((left_stats.n_r * right_stats.n_r) / max(1, distinct_vals)))
            
        except Exception as e:
            print(f"Error estimating join size: {e}")
            return max(1, min(left_stats.n_r * right_stats.n_r, 
                            max(left_stats.n_r, right_stats.n_r)))

    # It will return "id" for "e.id = 1"
    @staticmethod
    def _extract_attribute(condition: str) -> Optional[str]:
        try:
            parts = condition.split()
            if not parts:
                return None
            
            attr = parts[0]
            return attr.split('.')[-1] if '.' in attr else attr

        except Exception:
            return None
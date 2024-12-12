import math
from typing import Dict, List
from CostTypes import SizeEstimate
from StorageManager.classes import StorageEngine, Statistic
from QueryTree import QueryTree
from Nodes import ConditionNode, ConditionLeaf, ConditionOperator

class SizeEstimator:
    def __init__(self, storage_engine: StorageEngine):
        self.storage_engine = storage_engine
        self.stats_cache: Dict[str, Statistic] = {}
        self.block_size = 4096
        self.index_entry_size = 40
        
    def get_table_stats(self, table: str) -> Statistic:
        if table not in self.stats_cache:
            self.stats_cache[table] = self.storage_engine.get_stats(table)
        return self.stats_cache[table]

    def estimate_selection_size(self, node: QueryTree, stats: Statistic) -> SizeEstimate:
        if isinstance(node.val, ConditionNode):
            return self._estimate_complex_condition_size(node.val, stats)
        
        condition = str(node.val).lower()
        attr = self._extract_attribute(condition)
        n_r = stats.n_r
        
        if "=" in condition:
            if self._is_key_attribute(attr, stats):
                n_r = 1
            else:
                distinct_vals = stats.V_a_r.get(attr, stats.n_r)
                n_r = math.ceil(stats.n_r / distinct_vals)
        elif any(op in condition for op in [">", "<", ">=", "<="]):
            n_r = math.ceil(stats.n_r / 2)
        
        b_r = math.ceil(n_r / stats.f_r)
        return SizeEstimate(n_r, b_r, stats.l_r, stats.V_a_r)

    def estimate_join_size(self, left_stats: Statistic, right_stats: Statistic, 
                         join_attrs: List[str]) -> SizeEstimate:
        if len(join_attrs) != 2:
            return SizeEstimate(0, 0, 0, {})
            
        left_attr, right_attr = join_attrs
        
        left_distinct = left_stats.V_a_r.get(left_attr, left_stats.n_r)
        right_distinct = right_stats.V_a_r.get(right_attr, right_stats.n_r)
        
        n_r = (left_stats.n_r * right_stats.n_r) // max(left_distinct, right_distinct)
        l_r = left_stats.l_r + right_stats.l_r
        f_r = self.block_size // l_r
        b_r = math.ceil(n_r / f_r)
        
        distinct_values = {**left_stats.V_a_r, **right_stats.V_a_r}
        
        return SizeEstimate(n_r, b_r, l_r, distinct_values)

    def _estimate_complex_condition_size(self, condition: ConditionNode, 
                                      stats: Statistic) -> SizeEstimate:
        if isinstance(condition, ConditionLeaf):
            return self.estimate_selection_size(
                QueryTree("SELECT", condition.condition, [], None), 
                stats
            )
            
        if isinstance(condition, ConditionOperator):
            left_est = self._estimate_complex_condition_size(condition.left, stats)
            right_est = self._estimate_complex_condition_size(condition.right, stats)
            
            if condition.operator == "AND":
                n_r = stats.n_r * (left_est.n_r * right_est.n_r) // (stats.n_r ** 2)
            else:  # OR
                n_r = stats.n_r * (1-(1-left_est.n_r/stats.n_r)*(1-right_est.n_r/stats.n_r))
            
            b_r = math.ceil(n_r / stats.f_r)
            return SizeEstimate(n_r, b_r, stats.l_r, stats.V_a_r)
            
        return SizeEstimate(stats.n_r, stats.b_r, stats.l_r, stats.V_a_r)

    def _extract_attribute(self, condition: str) -> str:
        if not condition:
            return ""
        parts = condition.split()
        if not parts:
            return ""
        return parts[0].split('.')[-1]

    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        return stats.V_a_r.get(attr, 0) == stats.n_r
from typing import Union
from StorageManager.classes import Statistic 
from .Nodes import ConditionNode, ConditionLeaf, ConditionOperator

class CostUtils:
    DEFAULT_EQUALITY_SELECTIVITY = 1.0 / 10  # 10% for equality 

    DEFAULT_RANGE_SELECTIVITY = 0.5  # 50% for range queries

    @staticmethod
    def estimate_equality_selectivity(stats: Statistic, is_key: bool) -> float:
        try:
            if is_key and stats.n_r > 0:
                return 1.0 / stats.n_r
            return CostUtils.DEFAULT_EQUALITY_SELECTIVITY

        except Exception as e:
            print(f"Error estimating equality selectivity: {e}")
            return CostUtils.DEFAULT_EQUALITY_SELECTIVITY
        
    @staticmethod
    def estimate_range_selectivity(stats: Statistic, is_key:bool) -> float:
        try:
            if is_key and stats.n_r > 0:
                return 1.0 / stats.n_r
            return CostUtils.DEFAULT_RANGE_SELECTIVITY

        except Exception as e:
            print(f"Error estimating range selectivity: {e}")
            return CostUtils.DEFAULT_RANGE_SELECT
    
    @staticmethod
    def estimate_condition_selectivity(condition: Union[str, ConditionNode], 
                                     stats: Statistic) -> float:
        try:
            if isinstance(condition, ConditionLeaf):
                # Equality condition using 1/n_r
                if '=' in condition.condition:
                    attr = CostUtils._extract_attribute(condition.condition)
                    if CostUtils._is_key_attribute(attr, stats):
                        return 1.0 / stats.n_r
                    return CostUtils.DEFAULT_EQUALITY_SELECTIVITY
                
                # Range condition
                return CostUtils.DEFAULT_RANGE_SELECTIVITY
                
            if isinstance(condition, ConditionOperator):
                left_sel = CostUtils.estimate_condition_selectivity(condition.left, stats)
                right_sel = CostUtils.estimate_condition_selectivity(condition.right, stats)
                
                # Conjunctive using P(AB) = P(A) * P(B)
                if condition.operator == "AND":
                    return left_sel * right_sel
                
                # Disjunctive using P(AB) = P(A) + P(B) - P(A) * P(B)
                if condition.operator == "OR":
                    return left_sel + right_sel - (left_sel * right_sel)
                    
            return 1.0

        except Exception as e:
            print(f"Error estimating condition selectivity: {e}")
            return 1.0

    @staticmethod
    def estimate_join_selectivity(left_stats: Statistic, 
                                right_stats: Statistic, 
                                join_attrs: list) -> float:
        try:
            if len(join_attrs) != 2:
                return 1.0
                
            left_attr = join_attrs[0].split('.')[-1]
            right_attr = join_attrs[1].split('.')[-1]

            # Use distinct value counts to estimate join selectivity
            left_distinct = left_stats.V_a_r.get(left_attr, left_stats.n_r) 
            right_distinct = right_stats.V_a_r.get(right_attr, right_stats.n_r)

            # If either is a key, use 1/max(V(A,R), V(A,S))
            if CostUtils._is_key_attribute(left_attr, left_stats) or \
               CostUtils._is_key_attribute(right_attr, right_stats):
                return 1.0 / max(left_distinct, right_distinct)
            
            # Otherwise use 1/average(V(A,R), V(A,S))  
            return 2.0 / (left_distinct + right_distinct)

        except Exception as e:
            print(f"Error estimating join selectivity: {e}")
            return 1.0
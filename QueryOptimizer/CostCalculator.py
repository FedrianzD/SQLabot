import math
from typing import Optional
from .CostTypes import IndexType, SelectionType, JoinMethod
from StorageManager.classes import Statistic
from .CostUtils import CostUtils

class CostCalculator:
    def __init__(self):
        self.t_s = 0  # Seek time (ms)
        self.t_t = 1  # Transfer time per block (ms)
        self.M = 100  # Memory size in blocks
        self.bb = 10  # Blocking buffer size
        self.n = 102  # B+ tree entries per node

    def calculate_selection_cost(self, selection_type: SelectionType,
                               stats: Statistic,
                               index_type: Optional[IndexType] = None,
                               is_key: Optional[bool] = False) -> float:
        try:
            if index_type is None:
                index_type = IndexType.NONE

            matching_records = CostUtils.estimate_equality_selectivity(stats=stats, is_key=is_key)
            matching_blocks = CostUtils.estimate_range_selectivity(stats=stats, is_key=is_key)
                
            # Hash Index Cases    
            if index_type == IndexType.HASH:
                if selection_type in (SelectionType.PRIMARY_KEY_EQUALITY, 
                                    SelectionType.SECONDARY_KEY_EQUALITY):
                    return 2 * (self.t_t + self.t_s)
                    
                if selection_type in (SelectionType.PRIMARY_NONKEY_EQUALITY,
                                    SelectionType.SECONDARY_NONKEY_EQUALITY):
                    return (matching_records + 1) * (self.t_t + self.t_s)
                    
            # B+ Tree Index Cases
            elif index_type == IndexType.TREE:
                btree_height = self._calculate_btree_height(stats.n_r)
                
                if selection_type in (SelectionType.PRIMARY_KEY_EQUALITY,  
                                    SelectionType.SECONDARY_KEY_EQUALITY):
                    return (btree_height + 1) * (self.t_t + self.t_s)
                
                if selection_type == SelectionType.PRIMARY_NONKEY_EQUALITY:
                    return ((btree_height * (self.t_t + self.t_s)) + 
                           (matching_blocks * self.t_t) + self.t_s)
                
                if selection_type == SelectionType.SECONDARY_NONKEY_EQUALITY:
                    factor = matching_records if not is_key else 1
                    return (btree_height + factor) * (self.t_t + self.t_s)
                
                if selection_type == SelectionType.PRIMARY_RANGE:
                    return ((btree_height * (self.t_t + self.t_s)) + 
                           (matching_blocks * self.t_t))
                    
                if selection_type == SelectionType.SECONDARY_RANGE:
                    return ((btree_height * (self.t_t + self.t_s)) + 
                           (matching_records * (self.t_t + self.t_s)))

            # Full Table Scan
            factor = stats.b_r//2 if is_key else stats.b_r

            return (factor * self.t_t) + self.t_s

        except Exception as e:
            print(f"Error calculating selection cost: {e}")
            return float('inf')

    def calculate_join_cost(self, join_method: JoinMethod,
                          left_stats: Statistic, right_stats: Statistic,
                          index_type: Optional[IndexType] = None) -> float:
        try:
            if join_method == JoinMethod.BLOCK_NESTED_LOOP:
                return self.calculate_block_nested_loop_join_cost(left_stats, right_stats)
            
            if join_method == JoinMethod.HASH_JOIN:
                return self.calculate_hash_join_cost(left_stats, right_stats)
            
            if join_method == JoinMethod.INDEXED_NESTED_LOOP:
                return self.calculate_indexed_nested_loop_join_cost(
                    left_stats, right_stats, index_type or IndexType.NONE)
            
            return self.calculate_nested_loop_join_cost(left_stats, right_stats)

        except Exception as e:
            print(f"Error calculating join cost: {e}")
            return float('inf')

    # Only hash join cause merge join cost was too expensive requires sorting first
    def calculate_sort_cost(self, stats: Statistic) -> float:
        try:
            if stats.b_r <= self.M:
                return (stats.b_r * self.t_t) + self.t_s
                
            runs = math.ceil(stats.b_r / self.M)
            num_passes = math.ceil(math.log(runs, math.ceil(self.M/self.bb)-1))
            
            transfer_cost = (2 * num_passes + 1) * stats.b_r * self.t_t
            seek_cost = ((2 * num_passes - 1) * (stats.b_r / self.bb) + 
                         2 * math.ceil(stats.b_r / self.M)) * self.t_s
                     
            return transfer_cost + seek_cost

        except Exception as e:
            print(f"Error calculating sort cost: {e}")
            return float('inf')
    
    def calculate_nested_loop_join_cost(self, left_stats: Statistic, 
                                      right_stats: Statistic) -> float:
        return ((left_stats.n_r * right_stats.b_r + left_stats.b_r) * self.t_t + 
                (left_stats.n_r + left_stats.b_r) * self.t_s)

    def calculate_block_nested_loop_join_cost(self, left_stats: Statistic, 
                                            right_stats: Statistic) -> float:
        blocks_per_chunk = self.M - 2
        num_chunks = math.ceil(left_stats.b_r / blocks_per_chunk)
        
        return ((num_chunks * right_stats.b_r + left_stats.b_r) * self.t_t + 
                2 * num_chunks * self.t_s)

    def calculate_hash_join_cost(self, left_stats: Statistic, 
                               right_stats: Statistic) -> float:
        build_cost = 3 * left_stats.b_r * self.t_t
        probe_cost = 3 * right_stats.b_r * self.t_t
        seek_cost = 2 * (left_stats.b_r / self.bb + right_stats.b_r / self.bb) * self.t_s
        return build_cost + probe_cost + seek_cost
    
    def calculate_indexed_nested_loop_join_cost(self, left_stats: Statistic,
                                              right_stats: Statistic,
                                              index_type: IndexType) -> float:
        try:
            if index_type == IndexType.HASH:
                lookup_cost = 2 * (self.t_t + self.t_s)
            elif index_type == IndexType.TREE:
                tree_height = self._calculate_btree_height(right_stats.n_r)
                lookup_cost = (tree_height + 1) * (self.t_t + self.t_s)
            else:
                return float('inf')

            # Cost includes scanning left relation and index lookups for each tuple
            return (left_stats.b_r * (self.t_t + self.t_s) + 
                   left_stats.n_r * lookup_cost)

        except Exception as e:
            print(f"Error calculating indexed nested loop join cost: {e}")
            return float('inf')
            
    def _calculate_btree_height(self, num_records: int) -> int:
        if num_records <= 1:
            return 1
        n_half = self.n // 2
        return max(1, math.ceil(math.log(num_records, n_half)))
    
    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        return stats.V_a_r.get(attr, 0) == stats.n_r
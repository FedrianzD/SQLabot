import math
from typing import Optional
from CostTypes import IndexType, SelectionType
from StorageManager.classes import Statistic
class CostCalculator:
    
    def __init__(self):
        self.t_s = 1  # Seek time (ms)
        self.t_t = 0  # Transfer time per block (ms)
        self.M = 100  # Memory size in blocks
        self.bb = 10  # Blocking buffer size
        self.n = 102  # B+ tree entries per node

    def calculate_selection_cost(self, selection_type: SelectionType,
                               stats: Statistic,
                               index_type: Optional[IndexType] = None) -> float:
        if index_type is None:
            index_type = IndexType.NONE

        matching_records = stats.n_r // 10
        matching_blocks = stats.b_r // 10
            
        # Hash Index Cases    
        if index_type == IndexType.HASH:
            if selection_type in [SelectionType.PRIMARY_KEY_EQUALITY, 
                                SelectionType.SECONDARY_KEY_EQUALITY]:
                return 2 * (self.t_t + self.t_s)
                
            elif selection_type in [SelectionType.PRIMARY_NONKEY_EQUALITY,
                                  SelectionType.SECONDARY_NONKEY_EQUALITY]:
                return (self.t_t + self.t_s) + matching_records * (self.t_t + self.t_s)
                
        # B+ Tree Index Cases
        elif index_type == IndexType.TREE:
            btree_height = self._calculate_btree_height(stats.n_r)
            
            if selection_type in [SelectionType.PRIMARY_KEY_EQUALITY, 
                                SelectionType.SECONDARY_KEY_EQUALITY]:
                return (btree_height + 1) * (self.t_t + self.t_s)
            
            elif selection_type == SelectionType.PRIMARY_NONKEY_EQUALITY:
                return (btree_height * (self.t_t + self.t_s)) + \
                       matching_blocks * self.t_t + self.t_s
            
            elif selection_type == SelectionType.SECONDARY_NONKEY_EQUALITY:
                return (btree_height * (self.t_t + self.t_s)) + \
                       matching_records * (self.t_t + self.t_s)
            
            elif selection_type == SelectionType.PRIMARY_RANGE:
                return (btree_height * (self.t_t + self.t_s)) + \
                       matching_blocks * self.t_t
                
            elif selection_type == SelectionType.SECONDARY_RANGE:
                return (btree_height * (self.t_t + self.t_s)) + \
                       matching_records * (self.t_t + self.t_s)
                
        # Full Table Scan
        return stats.b_r * self.t_t + self.t_s

    def calculate_nested_loop_join_cost(self, left_stats: Statistic, 
                                      right_stats: Statistic) -> float:
        return (left_stats.n_r * right_stats.b_r * self.t_t + left_stats.b_r) + \
               (left_stats.n_r + left_stats.b_r) * self.t_s

    def calculate_block_nested_loop_join_cost(self, left_stats: Statistic, 
                                            right_stats: Statistic) -> float:
        blocks_per_chunk = self.M - 2
        num_chunks = math.ceil(left_stats.b_r / blocks_per_chunk)
        
        return ((num_chunks * right_stats.b_r + left_stats.b_r) * self.t_t) + \
               (2 * num_chunks * self.t_s)

    def calculate_hash_join_cost(self, left_stats: Statistic, 
                               right_stats: Statistic) -> float:
        build_cost = 3 * left_stats.b_r * self.t_t
        probe_cost = 3 * right_stats.b_r * self.t_t
        seek_cost = 2 * (left_stats.b_r / self.bb + right_stats.b_r / self.bb) * self.t_s
        return build_cost + probe_cost + seek_cost

    def calculate_sort_cost(self, stats: Statistic) -> float:
        if stats.b_r <= self.M:
            return stats.b_r * self.t_t + self.t_s
            
        runs = math.ceil(stats.b_r / self.M)
        num_passes = math.ceil(math.log(runs, math.ceil(self.M/self.bb)-1))
        
        transfer_cost = (2 * num_passes + 1) * stats.b_r * self.t_t
        seek_cost = ((2 * num_passes - 1) * (stats.b_r / self.bb) + \
                     2 * math.ceil(stats.b_r / self.M)) * self.t_s
                 
        return transfer_cost + seek_cost

    def _calculate_btree_height(self, num_records: int) -> int:
        if num_records == 0:
            return 1
        n_half = self.n // 2
        return math.ceil(math.log(num_records, n_half))
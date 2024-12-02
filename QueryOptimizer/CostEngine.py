from typing import Dict, Optional
from enum import Enum
from QueryTree import QueryTree
from StorageManager.classes import StorageEngine, Statistic
from CostEngine import NodeType
import math

class IndexType(Enum):
    NONE = "NONE"
    HASH = "HASH"
    TREE = "TREE"

class SelectionType(Enum):
    PRIMARY_KEY_EQUALITY = "PRIMARY_KEY_EQUALITY" 
    PRIMARY_NONKEY_EQUALITY = "PRIMARY_NONKEY_EQUALITY" 
    SECONDARY_KEY_EQUALITY = "SECONDARY_KEY_EQUALITY" 
    SECONDARY_NONKEY_EQUALITY = "SECONDARY_NONKEY_EQUALITY"
    PRIMARY_RANGE = "PRIMARY_RANGE"
    SECONDARY_RANGE = "SECONDARY_RANGE"
    FILE_SCAN = "FILE_SCAN"

class JoinMethod(Enum):
    NESTED_LOOP = "NESTED_LOOP"
    BLOCK_NESTED_LOOP = "BLOCK_NESTED_LOOP" 
    INDEXED_NESTED_LOOP = "INDEXED_NESTED_LOOP"
    MERGE_JOIN = "MERGE_JOIN"
    HASH_JOIN = "HASH_JOIN"


class CostEngine:
    def __init__(self):
        self.storage_engine = StorageEngine()
        # This cache to prevent repeated calls to get_stats
        self.stats_cache: Dict[str, Statistic] = {}
        
        # Based on class material 
        self.t_s = 0  
        self.t_t = 1  
        self.M = 3
        self.bb = 3 

        # Common case real world values
        self.block_size = 4096 
        self.index_entry_size = 40
        self.n = self.block_size // self.index_entry_size
        
    def get_stats(self, table: str) -> Statistic:
        if table not in self.stats_cache:
            self.stats_cache[table] = self.storage_engine.get_stats(table)
        return self.stats_cache[table]

    def _calculate_btree_height(self, num_records: int) -> int:
        """
        Calculate height of B+ tree 
        formula: logn/2(K) where:
        - n is the number of entries per node (/entry_size)
        - K is the number of records
        """
        if num_records == 0:
            return 1
            
        n_half = self.n // 2
        
        height = math.ceil(math.log(num_records, n_half))
        return height

    # SELECTION COST
    def calculate_selection_cost(self,
                                selection_type: SelectionType,
                                stats: Statistic,
                                index_type: Optional[IndexType] = None,
                                ) -> float:
        if index_type is None:
            index_type = IndexType.NONE

        matching_records = 2
        matching_blocks = 2
        range_blocks = 2
            
            
        # Handle Hash
        if index_type == IndexType.HASH:
            # equality
            if selection_type in [SelectionType.PRIMARY_KEY_EQUALITY, 
                                SelectionType.SECONDARY_KEY_EQUALITY]:
                # 2 are from bucket and data
                return 2 * (self.t_t + self.t_s)
            
            # non equality
            elif selection_type in [SelectionType.PRIMARY_NONKEY_EQUALITY,
                                  SelectionType.SECONDARY_NONKEY_EQUALITY]:
                # matching records for bucket and data
                return (self.t_t + self.t_s) + matching_records * (self.t_t + self.t_s)
                
                
        # Handle B+ Tree
        if index_type == IndexType.TREE:
            btree_height = self._calculate_btree_height(stats.n_r)
            
            # Primary and Secondary Key Equality
            if selection_type in [SelectionType.PRIMARY_KEY_EQUALITY, SelectionType.SECONDARY_KEY_EQUALITY]:
                return (btree_height + 1) * (self.t_t + self.t_s)
            
            # Primary Nonkey Equality
            elif selection_type == SelectionType.PRIMARY_NONKEY_EQUALITY:
                return (btree_height * (self.t_t + self.t_s)) + matching_blocks * self.t_t + self.t_s
            
            # Secondary Nonkey Equality
            elif selection_type == SelectionType.SECONDARY_NONKEY_EQUALITY:
                return (btree_height * (self.t_t + self.t_s)) + matching_records * (self.t_t + self.t_s)
            
            # Primary Range
            elif selection_type == SelectionType.PRIMARY_RANGE:
                return (btree_height * (self.t_t + self.t_s)) + range_blocks * self.t_t
                
            elif selection_type == SelectionType.SECONDARY_RANGE:
                return (btree_height * (self.t_t + self.t_s)) + matching_records * (self.t_t + self.t_s)
                
        return stats.b_r * self.t_t + self.t_s 


    def _determine_selection_type(self, node: QueryTree, has_index: bool, is_key: bool, is_primary: bool ) -> SelectionType:
        if not has_index:
            return SelectionType.FILE_SCAN
            
        condition = node.val.lower() if node.val else ""
        is_equality = "=" in condition
        is_range = any(op in condition for op in [">", "<", ">=", "<="]) 
        
        if is_equality:
            if is_primary:
                return SelectionType.PRIMARY_KEY_EQUALITY if is_key else SelectionType.PRIMARY_NONKEY_EQUALITY
            else:
                return SelectionType.SECONDARY_KEY_EQUALITY if is_key else SelectionType.SECONDARY_NONKEY_EQUALITY
        elif is_range:
            return SelectionType.PRIMARY_RANGE if is_primary else SelectionType.SECONDARY_RANGE
            
        return SelectionType.FILE_SCAN

    
    # JOIN COST
    def calculate_join_cost(self,
                          join_method: JoinMethod,
                          outer_stats: Statistic,
                          inner_stats: Statistic,
                          index_type: Optional[IndexType] = None,
                          ) -> float:
      
        # Block nested loop join
        if join_method == JoinMethod.BLOCK_NESTED_LOOP:
            return self._block_nested_loop_join_cost(outer_stats, inner_stats)
            
        # Index nested loop join
        elif join_method == JoinMethod.INDEXED_NESTED_LOOP:
            if index_type is None:
                raise ValueError("Index type required for indexed nested loop join")
            return self._indexed_nested_loop_join_cost(outer_stats, inner_stats, index_type)
            
        # Merge join
        elif join_method == JoinMethod.MERGE_JOIN:
            return self._merge_join_cost(outer_stats, inner_stats)
            
        # Hash join
        elif join_method == JoinMethod.HASH_JOIN:
            return self._hash_join_cost(outer_stats, inner_stats)
            
        return self._nested_loop_join_cost(outer_stats, inner_stats)


    def _nested_loop_join_cost(self, outer_stats: Statistic, inner_stats: Statistic) -> float:
        return (outer_stats.n_r * inner_stats.b_r * self.t_t) + \
               (outer_stats.n_r + outer_stats.b_r) * self.t_s

    def _block_nested_loop_join_cost(self, outer_stats: Statistic, inner_stats: Statistic) -> float:
        blocks_per_chunk = self.M - 2 
        num_chunks = math.ceil(outer_stats.b_r / blocks_per_chunk)
        return (num_chunks * inner_stats.b_r * self.t_t) + \
               (2 * num_chunks * self.t_s) + \
               outer_stats.b_r * self.t_t 

    def _indexed_nested_loop_join_cost(self, outer_stats: Statistic, inner_stats: Statistic, index_type: IndexType) -> float:
        if index_type == IndexType.TREE:
            height = self._calculate_btree_height(inner_stats.n_r)
            cost_per_lookup = (height + 1) * (self.t_t + self.t_s)
        elif index_type == IndexType.HASH:
            cost_per_lookup = 2 * (self.t_t + self.t_s)
        else:
            raise ValueError("Invalid index type for indexed nested loop join")
            
        return outer_stats.b_r * self.t_t + outer_stats.b_r * self.t_s + \
               outer_stats.n_r * cost_per_lookup

    # Minor case will use this cause this join only best for sorted data
    def _merge_join_cost(self, outer_stats: Statistic, inner_stats: Statistic) -> float:
        sort_cost_r = self._external_sort_cost(outer_stats)
        sort_cost_s = self._external_sort_cost(inner_stats)
        
        merge_cost = (outer_stats.b_r + inner_stats.b_r) * self.t_t + \
                    (outer_stats.b_r/self.bb + inner_stats.b_r/self.bb) * self.t_s
                    
        return sort_cost_r + sort_cost_s + merge_cost

    # Sort cost
    def _external_sort_cost(self, stats: Statistic) -> float:
        if stats.b_r <= self.M:
            return stats.b_r * self.t_t + self.t_s 
            
        runs = math.ceil(stats.b_r / self.M)
        num_passes = math.ceil(math.log(runs, self.M-1))
        
        return 2 * stats.b_r * num_passes * self.t_t + \
               2 * math.ceil(stats.b_r/self.bb) * num_passes * self.t_s
    
   
    def determine_best_join_method(self,
                             outer_stats: Statistic,
                             inner_stats: Statistic,
                             index_type: Optional[IndexType] = None) -> JoinMethod:
 
        costs = []
        
        costs.append((JoinMethod.NESTED_LOOP, 
                    self._nested_loop_join_cost(outer_stats, inner_stats)))
        costs.append((JoinMethod.BLOCK_NESTED_LOOP,
                    self._block_nested_loop_join_cost(outer_stats, inner_stats)))
                    
        if index_type:
            costs.append((JoinMethod.INDEXED_NESTED_LOOP,
                        self._indexed_nested_loop_join_cost(outer_stats, inner_stats, index_type)))
        
        # For large relation to be honest it better if use hash join or merge join but

        # Merge join must make sure that data is sorted, and to make the data sorted we need to sort it first and it will cost more
        # Hash join only effective for case where memory is big enough and that join need 2 phase that make overhead

        # Return method with minimum cost
        return min(costs, key=lambda x: x[1])[0]
    

    # Single 
    def _calculate_operation_cost(self, node: QueryTree) -> float:
        node_type = NodeType(node.type)
        if node_type == NodeType.SELECT:
            return self._calculate_select_node_cost(node)

        elif node_type == NodeType.JOIN:
            return self._calculate_join_node_cost(node)


        elif node_type == NodeType.ORDER_BY:
            return self._calculate_sort_cost(node)

        elif node_type == NodeType.UPDATE:
            return self._calculate_update_cost(node)

        return 0

    def _calculate_select_node_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
        
        table_node = node.childs[0]
        if table_node.type != NodeType.TABLE.value:
            return 0

        stats = self.get_stats(table_node.val)
        
        has_index = False 
        is_key = False   
        is_primary = False
        
        selection_type = self._determine_selection_type(
            node, has_index, is_key, is_primary)
            
        return self.calculate_selection_cost(
            selection_type=selection_type,
            stats=stats,
            index_type=IndexType.NONE 
        )

    def _calculate_join_node_cost(self, node: QueryTree) -> float:
        if len(node.childs) != 2:
            return 0

        left_stats = self._get_table_stats(node.childs[0])
        right_stats = self._get_table_stats(node.childs[1])
        
        if not (left_stats and right_stats):
            return 0

        index_type = None 
        join_method = self.determine_best_join_method(
            outer_stats=left_stats,
            inner_stats=right_stats,
            index_type=index_type
        )

        return self.calculate_join_cost(
            join_method=join_method,
            outer_stats=left_stats,
            inner_stats=right_stats,
            index_type=index_type
        )

    def _calculate_sort_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        return self._external_sort_cost(stats)

    def _calculate_update_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        return 2 * stats.b_r * self.t_t + 2 * self.t_s
    
    def _get_table_stats(self, node: QueryTree) -> Optional[Statistic]:
        if node.type == NodeType.TABLE.value:
            return self.get_stats(node.val)
        elif node.childs:
            return self._get_table_stats(node.childs[0])
        return None
    
    def get_cost(self, query_tree: QueryTree) -> float:
       
        if not query_tree:
            return 0

        child_costs = sum(self.get_cost(child) for child in query_tree.childs)
        
        operation_cost = self._calculate_operation_cost(query_tree)
        
        return child_costs + operation_cost

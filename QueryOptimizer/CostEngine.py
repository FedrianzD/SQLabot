from typing import Dict, Optional, List, Set, Tuple
from enum import Enum
from QueryTree import QueryTree
from StorageManager.classes import StorageEngine, Statistic
from Nodes import NodeType, ConditionNode, ConditionLeaf, ConditionOperator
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

class SizeEstimate:
    def __init__(self, n_r: int, b_r: int, l_r: int = 0, distinct_values: Dict[str, int] = None):
        self.n_r = n_r  # Number of tuples
        self.b_r = b_r  # Number of blocks
        self.l_r = l_r  # Record length
        self.distinct_values = distinct_values or {}  # V(A,R) for attributes

class CostEngine:
    def __init__(self):
        self.storage_engine = StorageEngine()
        # To prevent multiple calls to storage engine
        self.stats_cache: Dict[str, Statistic] = {}
        
        self.t_s = 1  # Seek time (ms)
        self.t_t = 0.1  # Transfer time per block (ms)
        self.M = 100   # Memory size in blocks
        self.bb = 10   # Blocking buffer size
        
        # Storage parameters for index calculations
        self.block_size = 4096  # Block size in bytes
        self.index_entry_size = 40
        self.n = self.block_size // self.index_entry_size

    # Get table statistics from cache or storage engine
    def __get_stats(self, table: str) -> Statistic:
        if table not in self.stats_cache:
            self.stats_cache[table] = self.storage_engine.__get_stats(table)
        return self.stats_cache[table]


    # ! ESTIMATION SECTION 
    # DONE CHECKING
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
        return math.ceil(math.log(num_records, n_half))

    # Estimate selection size 
    # DONE CHECKING
    def estimate_selection_size(self, node: QueryTree, stats: Statistic) -> SizeEstimate:
        # Conjunction, disjunction, and negation conditions
        # TODO: Update this method after the ConditionNode implementation
        if isinstance(node.val, ConditionNode):
            return self._estimate_complex_condition_size(node.val, stats)
        
        condition = str(node.val).lower()
        # TODO: Better handling to get the attribute
        attr = self._extract_attribute(condition)
        
        # Equality
        if "=" in condition:
            if self._is_key_attribute(attr, stats):
                n_r = 1
            # Non key case
            else:
                distinct_vals = stats.V_a_r.get(attr, stats.n_r)
                n_r = math.ceil(stats.n_r / distinct_vals)
                
        # Range
        else:
            # Only implement absence of statistical information c as a simple case
            if any(op in condition for op in [">", "<", ">=", "<="]):
                n_r = math.ceil(stats.n_r / 2)
        
        b_r = math.ceil(n_r / stats.f_r)
        return SizeEstimate(n_r, b_r, stats.l_r, stats.V_a_r)

    # DONE CHECKING 
    # Estimate private selection for complex conditions conjunction and disjunction
    # TODO: Update this method after the ConditionNode implementation
    def _estimate_complex_condition_size(self, condition: ConditionNode, stats: Statistic) -> SizeEstimate:
        # Estimate size for complex conditions (AND/OR)
        if isinstance(condition, ConditionLeaf):
            return self.estimate_selection_size(
                QueryTree("SELECT", condition.condition, [], None), 
                stats
            )
            
        if isinstance(condition, ConditionOperator):
            left_est = self._estimate_complex_condition_size(condition.left, stats)
            right_est = self._estimate_complex_condition_size(condition.right, stats)
            
            # Parsing make sure that join only 2 nodes
            if condition.operator == "AND":
                n_r = stats.n_r * (left_est.n_r * right_est.n_r) // stats.n_r ** 2
            else:  # OR
                # Add probabilities minus intersection
                n_r = stats.n_r * (1-(1-left_est.n_r/stats.n_r)*(1-right_est.n_r/stats.n_r))
            
            b_r = math.ceil(n_r / stats.f_r)
            return SizeEstimate(n_r, b_r, stats.l_r, stats.V_a_r)

    # DONE CHECKING
    # Estimate join size
    def estimate_join_size(self, left_stats: Statistic, right_stats: Statistic, 
                          join_attrs: List[str]) -> SizeEstimate:
        left_attr, right_attr = join_attrs
        
        # Cause we dont know key and foreign key, we choose the common case that non key value of A
        left_distinct = left_stats.V_a_r.get(left_attr, left_stats.n_r)
        right_distinct = right_stats.V_a_r.get(right_attr, right_stats.n_r)
            
        n_r = (left_stats.n_r * right_stats.n_r) // max(left_distinct, right_distinct)
        
        l_r = left_stats.l_r + right_stats.l_r
        f_r = self.block_size // l_r
        b_r = math.ceil(n_r / f_r)
        
        distinct_values = {**left_stats.V_a_r, **right_stats.V_a_r}
        
        return SizeEstimate(n_r, b_r, l_r, distinct_values)


    # !  COST SECTION

    # * JOIN COST SECTION

    # DONE CHECKING
    def _calculate_join_node_cost(self, node: QueryTree) -> float:
        # Make sure the node has 2 children
        if len(node.childs) != 2:
            return 0

        left_stats = self._get_table_stats(node.childs[0])
        right_stats = self._get_table_stats(node.childs[1])
        
        if not (left_stats and right_stats):
            return 0

        join_attrs = self._extract_join_attributes(str(node.val))
        has_index = self._has_index_for_join(join_attrs)
        index_type = IndexType.HASH if has_index else None
        
        join_method = self.determine_best_join_method(
            left_stats=left_stats,
            right_stats=right_stats,
            index_type=index_type
        )

        return self.calculate_join_cost(
            join_method=join_method,
            left_stats=left_stats,
            right_stats=right_stats,
            index_type=index_type
        )

    # DONE CHECKING
    def calculate_join_cost(self, join_method: JoinMethod,
                          left_stats: Statistic, right_stats: Statistic,
                          index_type: Optional[IndexType] = None) -> float:
        
        if join_method == JoinMethod.NESTED_LOOP:
            return self._nested_loop_join_cost(left_stats, right_stats)
            
        elif join_method == JoinMethod.BLOCK_NESTED_LOOP:
            return self._block_nested_loop_join_cost(left_stats, right_stats)
            
        elif join_method == JoinMethod.INDEXED_NESTED_LOOP:
            if not index_type:
                raise ValueError("Index type required for indexed nested loop join")
            return self._indexed_nested_loop_join_cost(left_stats, right_stats, index_type)
            
        elif join_method == JoinMethod.MERGE_JOIN:
            return self._merge_join_cost(left_stats, right_stats)
            
        elif join_method == JoinMethod.HASH_JOIN:
            return self._hash_join_cost(left_stats, right_stats)
            
        raise ValueError(f"Unsupported join method: {join_method}")

    # DONE CHECKING
    def _nested_loop_join_cost(self, left_stats: Statistic, right_stats: Statistic) -> float:
        return (left_stats.n_r * right_stats.b_r * self.t_t + left_stats.b_r) + \
                 (left_stats.n_r + left_stats.b_r) * self.t_s

    # DONE CHECKING
    def _block_nested_loop_join_cost(self, left_stats: Statistic, right_stats: Statistic) -> float:
        blocks_per_chunk = self.M - 2
        num_chunks = math.ceil(left_stats.b_r / blocks_per_chunk)
        
        return ((num_chunks * right_stats.b_r + left_stats.b_r ) * self.t_t) + \
                 (2 * num_chunks * self.t_s) 
    
    # Based on processor rquirement this method not implemented
    # DONE CHECKING
    def _indexed_nested_loop_join_cost(self, left_stats: Statistic, 
                                     right_stats: Statistic, 
                                     index_type: IndexType) -> float:
        if index_type == IndexType.TREE:
            height = self._calculate_btree_height(right_stats.n_r)
            cost_per_lookup = (height + 1) * (self.t_t + self.t_s)
        elif index_type == IndexType.HASH:
            cost_per_lookup = 2 * (self.t_t + self.t_s)
        else:
            raise ValueError("Invalid index type")
            
        return (left_stats.b_r * (self.tt + self.t_s) + left_stats.n_r * cost_per_lookup)
    
    # This method will rarely used because of the cost too much expensive
    # DONE CHECKING
    def _merge_join_cost(self, left_stats: Statistic, right_stats: Statistic) -> float:
        sort_cost_r = self._external_sort_cost(left_stats)
        sort_cost_s = self._external_sort_cost(right_stats)
        
        merge_cost = (left_stats.b_r + right_stats.b_r) * self.t_t + \
                    (left_stats.b_r/self.bb + right_stats.b_r/self.bb) * self.t_s
                    
        return sort_cost_r + sort_cost_s + merge_cost

    # DONE CHECKING
    def _hash_join_cost(self, left_stats: Statistic, right_stats: Statistic) -> float:
        # Calculate cost for hash join
        build_cost = 3 * left_stats.b_r * self.t_t
        probe_cost = 3 * right_stats.b_r * self.t_t

        """
        formula of n_h 
        n_h = right_stats.b_r/M * fudge_factor
        in real world system cause M is much larger than bs then the n_h will be neglected
        """
        n_h = 0  # Number of partitions

        partition_cost = 4* n_h
        
        
        seek_cost = 2 * (left_stats.b_r / self.bb + right_stats.b_r / self.bb) * self.t_s
        
        return build_cost + probe_cost + seek_cost + partition_cost

    # DONE CHECKING
    def determine_best_join_method(self, left_stats: Statistic, 
                                 right_stats: Statistic,
                                 index_type: Optional[IndexType] = None) -> JoinMethod:
        
        # TODO: must discuss again what join will be used
        costs = [
            (JoinMethod.NESTED_LOOP, 
             self._nested_loop_join_cost(left_stats, right_stats)),
            # (JoinMethod.BLOCK_NESTED_LOOP,
            #  self._block_nested_loop_join_cost(left_stats, right_stats)),
            # (JoinMethod.MERGE_JOIN,
            #  self._merge_join_cost(left_stats, right_stats)),
            (JoinMethod.HASH_JOIN,
             self._hash_join_cost(left_stats, right_stats))
        ]
        
        # if index_type:
        #     costs.append(
        #         (JoinMethod.INDEXED_NESTED_LOOP,
        #          self._indexed_nested_loop_join_cost(left_stats, right_stats, index_type))
        #     )
        
        return min(costs, key=lambda x: x[1])[0]


    #* PROJECTION COST SECTION (ASSUME PIPELINE)
    # DONE CHECKING
    def _calculate_projection_cost(self, node: QueryTree) -> float:
        return 0

    #* SORT COST SECTION
    # DONE CHECKING
    def _calculate_sort_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        return self._external_sort_cost(stats)

    # DONE CHECKING
    def _external_sort_cost(self, stats: Statistic) -> float:
        if stats.b_r <= self.M:
            return stats.b_r * self.t_t + self.t_s 
            
        # Number of sorted runs
        # br/M
        runs = math.ceil(stats.b_r / self.M)
        
        # Number of merge passes needed
        # log(M//(bb-1))(br/M)
        num_passes = math.ceil(math.log(runs, math.ceil(self.M/self.bb)-1))
        
        cost_transfer = (2 * num_passes + 1) * stats.b_r * self.t_t

        seek_transfer =( (2 * num_passes -1) * (stats.b_r / self.bb) + 2 *  math.ceil(stats.b_r / self.M)) * self.t_s
                 
        return cost_transfer + seek_transfer


    #* SELECT COST SECTION
    # DONE CHECKING
    def calculate_select_node_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
        
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        has_index = self._has_index(node)
        is_key = self._is_key_attribute(self._extract_attribute(str(node.val)), stats)
        selection_type = self._determine_selection_type(node, has_index, is_key)
        
        # TODO: Replace index_type to consider the hash index
        return(self.calculate_selection_cost(
            selection_type=selection_type,
            stats=stats,
            index_type= IndexType.TREE if has_index else IndexType.NONE
        ))
    

    def _determine_selection_type(self, node: QueryTree, 
                                has_index: bool, 
                                is_key: bool) -> SelectionType:
        if not has_index:
            return SelectionType.FILE_SCAN
            
        condition = str(node.val).lower() if node.val else ""
        is_equality = "=" in condition
        is_range = any(op in condition for op in [">", "<", ">=", "<="]) 
        
        if is_equality:
            if is_key:
                return SelectionType.PRIMARY_KEY_EQUALITY
            else:
                return SelectionType.PRIMARY_NONKEY_EQUALITY
        elif is_range:
            if is_key:
                return SelectionType.PRIMARY_RANGE
            else:
                return SelectionType.SECONDARY_RANGE
            
        return SelectionType.FILE_SCAN


    # ! MAIN COST ENGINE SECTION
    # DONE CHECKING
    def get_cost(self, query_tree: QueryTree) -> float:
        # Calculate total cost of query plan
        if not query_tree:
            return 0

        operation_cost = self._calculate_operation_cost(query_tree)
        child_costs = sum(self.get_cost(child) for child in query_tree.childs)
        
        return operation_cost + child_costs


    def _calculate_operation_cost(self, node: QueryTree) -> float:
        node_type = NodeType(node.type)
        
        if node_type == NodeType.SELECT:
            return self.calculate_select_node_cost(node)
        elif node_type == NodeType.JOIN:
            return self._calculate_join_node_cost(node)
        elif node_type == NodeType.PROJECT:
            return self._calculate_projection_cost(node)
        elif node_type == NodeType.ORDER_BY:
            return self._calculate_sort_cost(node)
        elif node_type == NodeType.UPDATE:
            return self._calculate_update_cost(node)
        
        return 0

    def calculate_selection_cost(self,
                               selection_type: SelectionType,
                               stats: Statistic,
                               index_type: Optional[IndexType] = None) -> float:
        # Calculate cost of selection operation
        if index_type is None:
            index_type = IndexType.NONE

        matching_records = stats.n_r // 10  # Assume 10% selectivity
        matching_blocks = stats.b_r // 10
            
        # Hash Index Cases    
        if index_type == IndexType.HASH:
            if selection_type in [SelectionType.PRIMARY_KEY_EQUALITY, 
                                SelectionType.SECONDARY_KEY_EQUALITY]:
                return 2 * (self.t_t + self.t_s)  # One for bucket, one for data
                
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

    def _calculate_update_cost(self, node: QueryTree) -> float:
        # Calculate cost of update operation
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        io_cost = 2 * stats.b_r * self.t_t + 2 * self.t_s
        
        return io_cost 

    # ! HELPERS
    def _extract_attribute(self, condition: str) -> str:
        # Extract attribute name from condition
        if not condition:
            return ""
        parts = condition.split()
        return parts[0].split('.')[-1]

    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        # Distinct values equal to number of records
        return stats.V_a_r.get(attr, 0) == stats.n_r

    def _has_index(self, node: QueryTree) -> bool:
        return False 

    def _get_table_stats(self, node: QueryTree) -> Optional[Statistic]:
        # Get statistics for a table node
        if node.type == NodeType.TABLE.value:
            return self.__get_stats(node.val)
        elif node.childs:
            return self._get_table_stats(node.childs[0])
        return None
        
    def _get_table_name(self, node: QueryTree) -> Optional[str]:
        # Get table name from node or its children
        if node.type == NodeType.TABLE.value:
            return node.val
        elif node.childs:
            return self._get_table_name(node.childs[0])
        return None

    def _extract_join_attributes(self, join_condition: str) -> List[str]:
        # Extract join attributes from condition
        if not join_condition or '=' not in join_condition:
            return []
            
        sides = join_condition.split('=')
        return [side.strip() for side in sides]

    # TODO: Discuss more with the team
    def _has_index_for_join(self, join_attrs: List[str]) -> bool:
        return False
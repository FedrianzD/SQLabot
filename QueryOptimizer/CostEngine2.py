from typing import Optional, List
from CostTypes import IndexType, JoinMethod, SelectionType
from SizeEstimator import SizeEstimator
from CostCalculator import CostCalculator
from StorageManager.classes import StorageEngine, Statistic  
from QueryTree import QueryTree
from Nodes import NodeType


class CostEngine:
    
    def __init__(self):
        self.storage_engine = StorageEngine()
        self.size_estimator = SizeEstimator(self.storage_engine)
        self.cost_calculator = CostCalculator()
        
    def get_cost(self, query_tree: QueryTree) -> float:
        if not query_tree:
            return 0
            
        operation_cost = self._calculate_operation_cost(query_tree)
        child_costs = sum(self.get_cost(child) for child in query_tree.childs)
        
        return operation_cost + child_costs
        
    def _calculate_operation_cost(self, node: QueryTree) -> float:
        node_type = NodeType(node.type)
        
        if node_type == NodeType.SELECT:
            return self._calculate_select_cost(node)
        elif node_type == NodeType.JOIN:
            return self._calculate_join_cost(node)
        elif node_type == NodeType.PROJECT:
            return 0  # Pipelined
        elif node_type == NodeType.ORDER_BY:
            return self._calculate_sort_cost(node)
        elif node_type == NodeType.UPDATE:
            return self._calculate_update_cost(node)
            
        return 0

    def _calculate_select_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
        
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        has_index = self._has_index(node)
        is_key = self._is_key_attribute(self._extract_attribute(str(node.val)), stats)
        selection_type = self._determine_selection_type(node, has_index, is_key)
        
        return self.cost_calculator.calculate_selection_cost(
            selection_type=selection_type,
            stats=stats,
            index_type=IndexType.TREE if has_index else IndexType.NONE
        )

    def _calculate_join_cost(self, node: QueryTree) -> float:
        if len(node.childs) != 2:
            return 0

        left_stats = self._get_table_stats(node.childs[0])
        right_stats = self._get_table_stats(node.childs[1])
        
        if not (left_stats and right_stats):
            return 0

        join_attrs = self._extract_join_attributes(str(node.val))
        has_index = self._has_index_for_join(join_attrs)
        join_method = self._determine_best_join_method(
            left_stats=left_stats,
            right_stats=right_stats,
            index_type=IndexType.HASH if has_index else None
        )

        return self._calculate_join_method_cost(
            join_method=join_method,
            left_stats=left_stats,
            right_stats=right_stats,
            index_type=IndexType.HASH if has_index else None
        )

    def _calculate_join_method_cost(self, join_method: JoinMethod,
                                  left_stats: Statistic, 
                                  right_stats: Statistic,
                                  index_type: Optional[IndexType] = None) -> float:
        if join_method == JoinMethod.NESTED_LOOP:
            return self.cost_calculator.calculate_nested_loop_join_cost(
                left_stats, right_stats
            )
        elif join_method == JoinMethod.BLOCK_NESTED_LOOP:
            return self.cost_calculator.calculate_block_nested_loop_join_cost(
                left_stats, right_stats
            )
        elif join_method == JoinMethod.HASH_JOIN:
            return self.cost_calculator.calculate_hash_join_cost(
                left_stats, right_stats
            )
        elif join_method == JoinMethod.MERGE_JOIN:
            return self.cost_calculator.calculate_sort_cost(left_stats) + \
                   self.cost_calculator.calculate_sort_cost(right_stats) + \
                   (left_stats.b_r + right_stats.b_r) * self.cost_calculator.t_t + \
                   (left_stats.b_r/self.cost_calculator.bb + 
                    right_stats.b_r/self.cost_calculator.bb) * self.cost_calculator.t_s
                    
        raise ValueError(f"Unsupported join method: {join_method}")

    def _calculate_sort_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        return self.cost_calculator.calculate_sort_cost(stats)

    def _calculate_update_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        return 2 * stats.b_r * self.cost_calculator.t_t + 2 * self.cost_calculator.t_s

    def _determine_best_join_method(self, left_stats: Statistic, 
                                  right_stats: Statistic,
                                  index_type: Optional[IndexType] = None) -> JoinMethod:
        costs = [
            (JoinMethod.NESTED_LOOP, 
             self.cost_calculator.calculate_nested_loop_join_cost(left_stats, right_stats)),
            (JoinMethod.HASH_JOIN,
             self.cost_calculator.calculate_hash_join_cost(left_stats, right_stats))
        ]
        
        if self.cost_calculator.M >= min(left_stats.b_r, right_stats.b_r):
            costs.append(
                (JoinMethod.BLOCK_NESTED_LOOP,
                 self.cost_calculator.calculate_block_nested_loop_join_cost(
                     left_stats, right_stats))
            )
            
        if index_type:
            costs.append(
                (JoinMethod.INDEXED_NESTED_LOOP, float('inf'))  # Not implemented
            )
            
        return min(costs, key=lambda x: x[1])[0]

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

    def _get_table_stats(self, node: QueryTree) -> Optional[Statistic]:
        if node.type == NodeType.TABLE.value:
            return self.size_estimator.get_table_stats(node.val)
        elif node.childs:
            return self._get_table_stats(node.childs[0])
        return None

    def _has_index(self, node: QueryTree) -> bool:
        # Currently always returns False - would need to integrate with storage engine
        return False

    def _has_index_for_join(self, join_attrs: List[str]) -> bool:
        # Currently always returns False - would need to integrate with storage engine
        return False

    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        return stats.V_a_r.get(attr, 0) == stats.n_r

    def _extract_attribute(self, condition: str) -> str:
        if not condition:
            return ""
        parts = condition.split()
        return parts[0].split('.')[-1]

    def _extract_join_attributes(self, join_condition: str) -> List[str]:
        if not join_condition or '=' not in join_condition:
            return []
            
        sides = join_condition.split('=')
        return [side.strip() for side in sides]
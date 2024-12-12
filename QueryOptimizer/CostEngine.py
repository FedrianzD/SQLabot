from typing import Optional, List, Dict, Tuple, Union
from CostTypes import IndexType, JoinMethod, SelectionType
from SizeEstimator import SizeEstimator
from CostCalculator import CostCalculator
from StorageManager.classes import StorageEngine, Statistic  
from QueryTree import QueryTree
from Nodes import NodeType, ConditionNode, ConditionLeaf, ConditionOperator

class CostEngine:
    def __init__(self):
        self.storage_engine = StorageEngine()
        self.size_estimator = SizeEstimator(self.storage_engine)
        self.cost_calculator = CostCalculator()
        self._stats_cache: Dict[str, Statistic] = {}


    # ! THIS FUNCTION IS THE CORE THAT WILL BE CALLED
    def get_cost(self, query_tree: QueryTree) -> float:
        try:
            if not query_tree:
                return 0
                
            operation_cost = self._calculate_operation_cost(query_tree)
            child_costs = sum(self.get_cost(child) for child in query_tree.childs)
            
            return operation_cost + child_costs

        except Exception as e:
            print(f"Error calculating query cost: {e}")
            return float('inf')

    # Calculate single operation cost
    def _calculate_operation_cost(self, node: QueryTree) -> float:
        try:
            if node.type == NodeType.SELECT.value:
                return self._calculate_select_cost(node)
            elif node.type == NodeType.JOIN.value:
                return self._calculate_join_cost(node)
            elif node.type == NodeType.PROJECT.value:
                return 0  # Pipelined
            elif node.type == NodeType.ORDER_BY.value:
                return self._calculate_sort_cost(node)
            elif node.type == NodeType.UPDATE.value:
                return self._calculate_update_cost(node)
            return 0

        except Exception as e:
            print(f"Error calculating operation cost: {e}")
            return float('inf')

    
    def _calculate_select_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
        
        stats = self._get_table_stats(node.childs[0])
        if not stats:
            return 0
            
        if isinstance(node.val, ConditionNode):
            return self._calculate_condition_tree_cost(node.val, stats)
        
        # For this case actually not will pass here, cause ConditionNode will be always use in SELECT AND JOIN
        else:
            condition = str(node.val)
            has_index = self._has_index(node)
            is_key = self._is_key_attribute(self._extract_attribute(condition), stats)
            selection_type = self._determine_selection_type(condition, has_index, is_key)
            
            return self.cost_calculator.calculate_selection_cost(
                selection_type=selection_type,
                stats=stats,
                index_type=IndexType.TREE if has_index else IndexType.NONE,
                is_key=is_key
            )

    def _calculate_condition_tree_cost(self, condition: ConditionNode, stats: Statistic) -> float:
        try:
            if isinstance(condition, ConditionLeaf):
                condition_str = condition.condition
                has_index = self._has_index_for_condition(condition_str)
                is_key = self._is_key_attribute(self._extract_attribute(condition_str), stats)
                selection_type = self._determine_selection_type(condition_str, has_index, is_key)
                
                return self.cost_calculator.calculate_selection_cost(
                    selection_type=selection_type,
                    stats=stats,
                    index_type=IndexType.TREE if has_index else IndexType.NONE,
                    is_key=is_key
                )
                
            if isinstance(condition, ConditionOperator):
                left_cost = self._calculate_condition_tree_cost(condition.left, stats)
                right_cost = self._calculate_condition_tree_cost(condition.right, stats)
                
                # Using A7 rule for disjunctive: Select a combination of i and algorithms A1 through A7
                if condition.operator == "AND":
                    selectivity = self._estimate_condition_selectivity(condition, stats)
                    min_cost = min(left_cost, right_cost)
                    remaining_cost = selectivity * stats.b_r * self.cost_calculator.t_t
                    return min_cost + remaining_cost
                
                elif condition.operator == "OR":
                    merge_cost = stats.b_r * self.cost_calculator.t_t
                    return left_cost + right_cost + merge_cost
                    
            return stats.b_r * self.cost_calculator.t_t + self.cost_calculator.t_s
            
        except Exception as e:
            print(f"Error calculating condition tree cost: {e}")
            return float('inf')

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
        
        return self.cost_calculator.calculate_join_cost(
            join_method=join_method,
            left_stats=left_stats,
            right_stats=right_stats,
            index_type=IndexType.HASH if has_index else None
        )

    def _determine_selection_type(self, condition: str, has_index: bool, is_key: bool) -> SelectionType:
        try:
            if not has_index:
                return SelectionType.FILE_SCAN
                
            is_equality = "=" in condition
            is_range = any(op in condition for op in [">", "<", ">=", "<="]) 
            
            if is_equality:
                if is_key:
                    return SelectionType.PRIMARY_KEY_EQUALITY
                return SelectionType.PRIMARY_NONKEY_EQUALITY
            elif is_range:
                if is_key:
                    return SelectionType.PRIMARY_RANGE
                return SelectionType.SECONDARY_RANGE
                
            return SelectionType.FILE_SCAN
            
        except Exception as e:
            print(f"Error determining selection type: {e}")
            return SelectionType.FILE_SCAN

    def _determine_best_join_method(self, left_stats: Statistic, 
                                  right_stats: Statistic,
                                  index_type: Optional[IndexType] = None) -> JoinMethod:
        try:
            costs = [
                (JoinMethod.NESTED_LOOP, 
                 self.cost_calculator.calculate_nested_loop_join_cost(left_stats, right_stats)),
                (JoinMethod.HASH_JOIN,
                 self.cost_calculator.calculate_hash_join_cost(left_stats, right_stats))
            ]
            
            # Only consider block nested loop if memory constraints allow
            if self.cost_calculator.M >= min(left_stats.b_r, right_stats.b_r):
                costs.append(
                    (JoinMethod.BLOCK_NESTED_LOOP,
                     self.cost_calculator.calculate_block_nested_loop_join_cost(
                         left_stats, right_stats))
                )
            
            # Consider indexed nested loop if index is available
            if index_type:
                costs.append(
                    (JoinMethod.INDEXED_NESTED_LOOP, 
                     self.cost_calculator.calculate_indexed_nested_loop_join_cost(
                         left_stats, right_stats, index_type))
                )

            print(f"selecting join method: {min(costs, key=lambda x: x[1])[0]}")
            
            return min(costs, key=lambda x: x[1])[0]

        except Exception as e:
            print(f"Error determining best join method: {e}")
            return JoinMethod.NESTED_LOOP  # Default to basic nested loop join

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
        
        if isinstance(node.val, ConditionNode):
            select_cost = self._calculate_condition_tree_cost(node.val, stats)
            return select_cost + (2 * stats.b_r * self.cost_calculator.t_t + 2 * self.cost_calculator.t_s)

        return 2 * stats.b_r * self.cost_calculator.t_t + 2 * self.cost_calculator.t_s

    def _estimate_condition_selectivity(self, condition: ConditionNode, stats: Statistic) -> float:
        try:
            if isinstance(condition, ConditionLeaf):
                if '=' in condition.condition:
                    return 1.0 / stats.n_r
                return 0.5
                
            if isinstance(condition, ConditionOperator):
                left_sel = self._estimate_condition_selectivity(condition.left, stats)
                right_sel = self._estimate_condition_selectivity(condition.right, stats)
                
                if condition.operator == "AND":
                    return left_sel * right_sel
                if condition.operator == "OR":
                    return left_sel + right_sel - (left_sel * right_sel)
                    
            return 1.0

        except Exception as e:
            print(f"Error estimating condition selectivity: {e}")
            return 1.0

    def _get_table_stats(self, node: QueryTree) -> Optional[Statistic]:
        if node.type == NodeType.TABLE.value:
            if node.val not in self._stats_cache:
                self._stats_cache[node.val] = self.size_estimator.get_table_stats(node.val)
            return self._stats_cache[node.val]
        elif node.childs:
            return self._get_table_stats(node.childs[0])
        return None

    def _has_index(self, node: QueryTree) -> bool:
        # TODO: Integrate with storage engine for real index checking
        return False

    def _has_index_for_join(self, join_attrs: List[str]) -> bool:
        # TODO: Integrate with storage engine for real index checking
        return False

    def _has_index_for_condition(self, condition: str) -> bool:
        # TODO: Integrate with storage engine for real index checking
        return False

    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        return stats.V_a_r.get(attr, 0) == stats.n_r

    def _extract_attribute(self, condition: str) -> str:
        if not condition:
            return ""
        parts = condition.split()
        if not parts:
            return ""
        return parts[0].split('.')[-1]

    def _extract_join_attributes(self, join_condition: str) -> List[str]:
        if not join_condition or '=' not in join_condition:
            return []
            
        try:
            sides = join_condition.split('=')
            return [side.strip() for side in sides]
        except:
            return []

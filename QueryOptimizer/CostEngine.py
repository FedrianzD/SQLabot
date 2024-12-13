from typing import Optional, List, Dict, Union
from CostTypes import IndexType, JoinMethod, SelectionType, SizeEstimate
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

    # ! THIS IS MAIN FUNCTION WILL BE CALLED
    def get_cost(self, query_tree: QueryTree) -> float:
        try:
            if not query_tree:
                return 0
                
            operation_cost = self._calculate_operation_cost(query_tree)
            child_costs = sum(self.get_cost(child) for child in query_tree.childs)
            
            return operation_cost + child_costs

        except Exception as e:
            print(f"Error calculating query cost: {e}")
            return 0

    # * Single Cost Calculation
    def _calculate_operation_cost(self, node: QueryTree) -> float:
        try:
            if node.type == NodeType.SELECT.value:
                return self._calculate_select_cost(node)
            elif node.type == NodeType.JOIN.value:
                return self._calculate_join_cost(node)
            elif node.type == NodeType.PROJECT.value:
                return 0
            elif node.type == NodeType.ORDER_BY.value:
                return self._calculate_sort_cost(node)
            elif node.type == NodeType.UPDATE.value:
                return self._calculate_update_cost(node)
            return 0

        except Exception as e:
            print(f"Error calculating operation cost: {e}")
            return 0

    # * SELECT COST
    def _calculate_select_cost(self, node: QueryTree) -> float:
        if not node.childs:
            print("No child nodes for SELECT")
            return 0
        
        # Calculate size based on child statistics
        child_stats = getattr(node.childs[0], 'size_estimate', 
                            self._get_table_stats(node.childs[0]))
        if not child_stats:
            print("No statistics available for SELECT")
            return 0
        
        # Calculate current node size estimate
        size_estimate = self.size_estimator.estimate_selection_size(node, child_stats)

        node.size_estimate = size_estimate
            
        if isinstance(node.val, ConditionNode):
            return self._calculate_condition_tree_cost(node.val, child_stats)
        # Actually this else condition never hit because the node.val on SELECT is always a ConditionNode
        else:
            condition = str(node.val)
            has_index = self._has_index(node)
            is_key = self._is_key_attribute(self._extract_attribute_from_condition(condition), child_stats)
            selection_type = self._determine_selection_type(condition, has_index, is_key)
            print(f"\nSelected selection type: {selection_type}")
            return self.cost_calculator.calculate_selection_cost(
                selection_type=selection_type,
                stats=child_stats,
                index_type=IndexType.TREE if has_index else IndexType.NONE,
                is_key=is_key
            )

    # Select cost calculation for complex query
    def _calculate_condition_tree_cost(self, condition: ConditionNode, stats: Statistic) -> float:
        try:
            # Leaf condition eg: c.id > 100
            if isinstance(condition, ConditionLeaf):
                condition_str = condition.condition
                has_index = self._has_index_for_condition(condition_str)
                is_key = self._is_key_attribute(self._extract_attribute_from_condition(condition_str), stats)
                selection_type = self._determine_selection_type(condition_str, has_index, is_key)
                print(f"\nSelected selection type: {selection_type}")
                
                cost = self.cost_calculator.calculate_selection_cost(
                    selection_type=selection_type,
                    stats=stats,
                    index_type=IndexType.TREE if has_index else IndexType.NONE,
                    is_key=is_key
                )
                return cost
            
            # Operator condition eg: AND have two nodes left and right, each node that is ConditionLeaf
            if isinstance(condition, ConditionOperator):
                left_cost = self._calculate_condition_tree_cost(condition.left, stats)
                right_cost = self._calculate_condition_tree_cost(condition.right, stats)
                
                # Conjunctive (using algorithms A1 (full scan) through A7)
                if condition.operator == "AND":
                    selectivity = self._estimate_condition_selectivity(condition, stats)
                    min_cost = min(left_cost, right_cost)
                    remaining_cost = selectivity * stats.b_r * self.cost_calculator.t_t + self.cost_calculator.t_s
                    return min_cost + remaining_cost
                
                # Disjunctive (also)
                elif condition.operator == "OR":
                    merge_cost = stats.b_r * self.cost_calculator.t_t + self.cost_calculator.t_s
                    return left_cost + right_cost + merge_cost
                    
            return stats.b_r * self.cost_calculator.t_t + self.cost_calculator.t_s
            
        except Exception as e:
            print(f"Error calculating condition tree cost: {e}")
            return 0
        
        
    # * JOIN COST
    def _calculate_join_cost(self, node: QueryTree) -> float:
        if len(node.childs) != 2:
            print("Invalid number of children for JOIN")
            return 0
        
        # Calculate the cost based on child statistics
        left_stats = getattr(node.childs[0], 'size_estimate', 
                        self._get_table_stats(node.childs[0]))
        right_stats = getattr(node.childs[1], 'size_estimate', 
                        self._get_table_stats(node.childs[1]))
        
        if not (left_stats and right_stats):
            print("Missing statistics for JOIN")
            return 0

        # Handle complex join conditions
        if isinstance(node.val, ConditionNode):
            join_cost = self._calculate_condition_tree_cost_for_join(
                node.val, left_stats, right_stats
            )

        # Actually this else condition never hit because the node.val on JOIN is always a ConditionNode
        else:
            join_attrs = self._extract_join_attributes(node.val)
            size_estimate = self.size_estimator.estimate_join_size(
                left_stats, right_stats, join_attrs
            )
            node.size_estimate = size_estimate

            has_index = self._has_index_for_join(join_attrs)
            join_method = self._determine_best_join_method(
                left_stats=left_stats,
                right_stats=right_stats,
                index_type=IndexType.HASH if has_index else None
            )
            
            join_cost = self.cost_calculator.calculate_join_cost(
                join_method=join_method,
                left_stats=left_stats,
                right_stats=right_stats,
                index_type=IndexType.HASH if has_index else None
            )

        return join_cost

    # TODO: Still need to clarify how calculate this case 
    def _calculate_condition_tree_cost_for_join(self, condition: ConditionNode, 
                                            left_stats: Statistic, 
                                            right_stats: Statistic) -> float:
        try:
            # Leaf condition eg: e.id = j.id
            if isinstance(condition, ConditionLeaf):
                join_attrs = self._extract_join_attributes(condition)
         
                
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
            
            # Operator condition eg: AND have two nodes left and right, each node that is ConditionLeaf
            if isinstance(condition, ConditionOperator):
                left_cost = self._calculate_condition_tree_cost_for_join(
                    condition.left, left_stats, right_stats
                )
                right_cost = self._calculate_condition_tree_cost_for_join(
                    condition.right, left_stats, right_stats
                )
                
                if condition.operator == "AND":
                    selectivity = self._estimate_condition_selectivity(condition, left_stats)
                    min_cost = min(left_cost, right_cost)
                    remaining_cost = selectivity * (left_stats.b_r + right_stats.b_r) * self.cost_calculator.t_t
                    return min_cost + remaining_cost
                
                elif condition.operator == "OR":
                    merge_cost = (left_stats.b_r + right_stats.b_r) * self.cost_calculator.t_t
                    return left_cost + right_cost + merge_cost
                        
            return (left_stats.b_r + right_stats.b_r) * self.cost_calculator.t_t + self.cost_calculator.t_s
                
        except Exception as e:
            print(f"Error calculating join condition tree cost: {e}")
            return 0

    # * UPDATE COST
    def _calculate_update_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
                
        stats = getattr(node.childs[0], 'size_estimate', 
                    self._get_table_stats(node.childs[0]))
        if not stats:
            return 0
            
        # Calculate selection cost for conditions
        condition_cost = 0
        if isinstance(node.val, ConditionNode):
            condition_cost = self._calculate_condition_tree_cost(node.val, stats)

        affected_blocks = stats.b_r
        if hasattr(node, 'size_estimate'):
            affected_blocks = node.size_estimate.b_r

        write_cost = 2 * affected_blocks * self.cost_calculator.t_t + 2 * self.cost_calculator.t_s
        
        return condition_cost + write_cost

    # * SORT COST
    def _calculate_sort_cost(self, node: QueryTree) -> float:
        if not node.childs:
            return 0
            
        stats = getattr(node.childs[0], 'size_estimate', 
                     self._get_table_stats(node.childs[0]))
        if not stats:
            return 0
            
        return self.cost_calculator.calculate_sort_cost(stats)

    # Selection type determination based on condition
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

    # Join method determination based on minimum cost
    def _determine_best_join_method(self, left_stats: Statistic, 
                                  right_stats: Statistic,
                                  index_type: Optional[IndexType] = None) -> JoinMethod:
        try:
            costs = []
            
            nl_cost = self.cost_calculator.calculate_nested_loop_join_cost(left_stats, right_stats)
            costs.append((JoinMethod.NESTED_LOOP, nl_cost))
            
            hash_cost = self.cost_calculator.calculate_hash_join_cost(left_stats, right_stats)
            costs.append((JoinMethod.HASH_JOIN, hash_cost))
            
            # Block Nested Loop Join is possible only if M >= min(B(R), B(S))
            if self.cost_calculator.M >= min(left_stats.b_r, right_stats.b_r):
                bnl_cost = self.cost_calculator.calculate_block_nested_loop_join_cost(
                    left_stats, right_stats
                )
                costs.append((JoinMethod.BLOCK_NESTED_LOOP, bnl_cost))
            
            if index_type:
                inl_cost = self.cost_calculator.calculate_indexed_nested_loop_join_cost(
                    left_stats, right_stats, index_type
                )
                costs.append((JoinMethod.INDEXED_NESTED_LOOP, inl_cost))
            
            best_method, best_cost = min(costs, key=lambda x: x[1])
            print(f"\nSelected join method: {best_method} with cost {best_cost}")
            return best_method

        except Exception as e:
            print(f"Error determining best join method: {e}")
            return JoinMethod.NESTED_LOOP

    # TODO: If want to replace, get the real value of matching records (n_r)
    def _estimate_condition_selectivity(self, condition: ConditionNode, stats: Statistic) -> float:
        try:
            if isinstance(condition, ConditionLeaf):
                # Using P(A) = 1/n_r for equality condition
                if '=' in condition.condition:
                    return 1.0 / stats.n_r
                
                # Using 1/2 from slide material class 
                return 0.5
                
            if isinstance(condition, ConditionOperator):
                left_sel = self._estimate_condition_selectivity(condition.left, stats)
                right_sel = self._estimate_condition_selectivity(condition.right, stats)
                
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

    # It will return ['e.id', 'j.id'] for 'e.id = j.id' (it will only use to get stats from estimator)
    def _extract_join_attributes(self, join_condition: Union[str, ConditionLeaf]) -> List[str]:
        try:
            if isinstance(join_condition, ConditionLeaf):
                condition_str = join_condition.condition
            else:
                condition_str = str(join_condition)

            operators = ['<=', '>=', '!=', '<>', '=', '<', '>']
        
            used_operator = None
            condition_parts = []
            
            for op in operators:
                if op in condition_str:
                    used_operator = op
                    condition_parts = condition_str.split(op)
                    break
                    
            if not used_operator or not condition_parts:
                print("No valid operator found in join condition")
                return []
                
            attrs = [part.strip() for part in condition_parts]
            return attrs

        except Exception as e:
            print(f"Error extracting join attributes: {e}")
            return []

    # It will return eg: 'id' for 'e.id > 100'
    def _extract_attribute_from_condition(self, condition: str) -> str:
        try:
            if not condition:
                return ""
            parts = condition.split()
            if not parts:
                return ""
            
            attr_name = parts[0]
            if '.' in attr_name:
                return attr_name.split('.')[-1]
            
            return attr_name

        except Exception as e:
            print(f"Error extracting attribute: {e}")
            return ""

    # Get the statistics fro cache or from storage engine
    def _get_table_stats(self, node: QueryTree) -> Optional[Statistic]:
        if node.type == NodeType.TABLE.value:
            if node.val not in self._stats_cache:
                self._stats_cache[node.val] = self.size_estimator.get_table_stats(node.val)
            return self._stats_cache[node.val]
        elif node.childs:
            return self._get_table_stats(node.childs[0])
        return None

    def _has_index(self, node: QueryTree) -> bool:
        return False

    def _has_index_for_join(self, join_attrs: List[str]) -> bool:
        return False  # TODO: Integrate with storage engine

    def _has_index_for_condition(self, condition: str) -> bool:
        return False  # TODO: Integrate with storage engine

    def _is_key_attribute(self, attr: str, stats: Statistic) -> bool:
        try:
            if '.' in attr:
                attr = attr.split('.')[-1]
            return stats.V_a_r.get(attr, 0) == stats.n_r
            
        except Exception as e:
            print(f"Error checking key attribute: {e}")
            return False

    def _log_operation_details(self, operation: str, 
                             input_stats: Optional[Statistic] = None,
                             output_estimate: Optional[SizeEstimate] = None) -> None:
        print(f"\n{operation} Operation Details:")
        if input_stats:
            print(f"Input - records: {input_stats.n_r}, blocks: {input_stats.b_r}")
        if output_estimate:
            print(f"Output estimate - records: {output_estimate.n_r}, "
                  f"blocks: {output_estimate.b_r}")

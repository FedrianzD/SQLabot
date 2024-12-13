from .QueryTree import QueryTree
from .ParsedQuery import ParsedQuery

from .Nodes import ConditionNode, ConditionLeaf, ConditionOperator, NodeType
from .CostEngine import CostEngine


class RuleEngine:
    def __init__(self, cost_engine: CostEngine):
        self.cost_engine = cost_engine

    # Selection operations are commutative
    def swap_selection(self, tree: QueryTree) -> QueryTree:
        if (tree.type != NodeType.SELECT.value or 
            not tree.childs or 
            tree.childs[0].type != NodeType.SELECT.value):
            return tree


        parent_condition = tree.val
        child_condition = tree.childs[0].val


        new_parent = QueryTree(NodeType.SELECT.value, child_condition, [], tree.parent)
        new_child = QueryTree(NodeType.SELECT.value, parent_condition, [], new_parent)
     
        new_child.add_child(tree.childs[0].childs[0])
        new_parent.add_child(new_child)

        return new_parent


    # Selections can be combined with Cartesian products and theta joins.
    def combine_selection_with_join(self, tree: QueryTree) -> QueryTree:
       
        if tree.type != NodeType.SELECT.value or tree.childs[0].type != NodeType.CARTESIAN_PRODUCT.value:
            return tree

    
        conditions = []
        if isinstance(tree.val, ConditionNode):
            conditions.append(tree.val)

        if conditions:
         
            combined_condition = conditions[0]
            for condition in conditions[1:]:
                combined_condition = ConditionOperator('AND', combined_condition, condition)

            new_join = QueryTree(NodeType.JOIN.value, combined_condition, [], tree.parent)
            
        
            cartesian = tree.childs[0]
            for child in cartesian.childs:
                child.parent = new_join
                new_join.add_child(child)

            return new_join

        return tree
        
    #  join operations are associative:
    def restructure_join(self, tree: QueryTree) -> QueryTree:
        if tree.type != NodeType.JOIN.value:
            return tree

        if (len(tree.childs) == 2 and 
            tree.childs[0].type == NodeType.JOIN.value):
            
            
            join1 = tree
            join2 = tree.childs[0]
            A = join2.childs[0]  
            B = join2.childs[1]  
            C = join1.childs[1]  

          
            new_inner_join = QueryTree(NodeType.JOIN.value, join1.val, [], None)
            new_inner_join.add_child(A)
            new_inner_join.add_child(C)

           
            new_outer_join = QueryTree(NodeType.JOIN.value, join2.val, [], tree.parent)
            new_outer_join.add_child(new_inner_join)
            new_outer_join.add_child(B)

            if tree.parent:
                for i, child in enumerate(tree.parent.childs):
                    if child == tree:
                        tree.parent.childs[i] = new_outer_join
                        break

            return new_outer_join
        tree.print_tree()
        return tree
        

  # Theta-join operations (and natural joins) are commutative

    def swap_join(self, tree: QueryTree) -> QueryTree:
        if tree.type != NodeType.JOIN.value:
            return tree
        tree.childs[0],  tree.childs[1] = tree.childs[1],  tree.childs[0]
        return tree
    

    #  Theta joins are associative 
    def restructure_theta_join(self, tree: QueryTree) -> QueryTree:
        if tree.type != NodeType.JOIN.value:
            return tree
                
        left_child = tree.childs[0] if len(tree.childs) > 0 else None
        if not left_child or left_child.type != NodeType.JOIN.value:
            return tree

        E1 = left_child.childs[0]  
        while E1.type == NodeType.SELECT.value:
            E1 = E1.childs[0]
        E1_top = left_child.childs[0] 

        E2 = left_child.childs[1]  
        while E2.type == NodeType.SELECT.value:
            E2 = E2.childs[0]
        E2_top = left_child.childs[1]  

        E3 = tree.childs[1]  
        while E3.type == NodeType.SELECT.value:
            E3 = E3.childs[0]
        E3_top = tree.childs[1]  

        
        cond1 = left_child.val   
        cond12 = tree.val          

      
        new_right_join = QueryTree(NodeType.JOIN.value, cond12, [], None)
        new_right_join.add_child(E2_top) 
        new_right_join.add_child(E3_top)  

        new_root_join = QueryTree(NodeType.JOIN.value, cond1, [], tree.parent)
        new_root_join.add_child(E1_top) 
        new_root_join.add_child(new_right_join)

        if tree.parent:
            for i, child in enumerate(tree.parent.childs):
                if child == tree:
                    tree.parent.childs[i] = new_root_join
                    break
        
        return new_root_join
    


    def _extract_attributes_from_condition(self, condition: str) -> list:
        tokens = condition.split()
        return [token for token in tokens if '.' in token]

    def _condition_involves_only_tables(self, condition: ConditionNode, tables: list) -> bool:
        if isinstance(condition, ConditionLeaf):
            
            attributes = self._extract_attributes_from_condition(condition.condition)
            return all(any(attr.startswith(f"{table}.") for table in tables) 
                    for attr in attributes if '.' in attr)
        elif isinstance(condition, ConditionOperator):
            return (self._condition_involves_only_tables(condition.left, tables) and 
                    self._condition_involves_only_tables(condition.right, tables))
        return False

    def _get_tables_from_subtree(self, node: QueryTree) -> list:
        tables = []
        if node.type == NodeType.TABLE.value:
            tables.append(node.val)
        for child in node.childs:
            tables.extend(self._get_tables_from_subtree(child))
        return tables

    def push_selection_into_join(self, tree: QueryTree) -> QueryTree:
        if tree.type != NodeType.SELECT.value:
            return tree
        
        if len(tree.childs) != 1 or tree.childs[0].type != NodeType.JOIN.value:
            return tree

        join_node = tree.childs[0]
        selection_condition = tree.val
        pushed_conditions = set()

        
        conditions = self._split_and_conditions(selection_condition)
        
        # Sort conditions by level (leaf nodes first)
        conditions.sort(key=lambda x: self._get_condition_depth(x))
        
        for condition in conditions:
            if condition in pushed_conditions:
                continue
                
            left_tables = self._get_tables_from_subtree(join_node.childs[0])
            right_tables = self._get_tables_from_subtree(join_node.childs[1])
            
            left_only = self._condition_involves_only_tables(condition, left_tables)
            right_only = self._condition_involves_only_tables(condition, right_tables)
            
            if left_only or right_only:
                target_child = join_node.childs[0] if left_only else join_node.childs[1]
                pushed_conditions.add(condition)
                
               
                new_select = QueryTree(NodeType.SELECT.value, condition, [], None)
                
                if target_child.type == NodeType.SELECT.value:
                    # Check if condition not already pushed to lower level
                    if not self._condition_exists_in_select(condition, target_child.val):
                        existing_condition = target_child.val
                        combined_condition = ConditionOperator('AND', existing_condition, condition)
                        target_child.val = combined_condition
                else:
                    new_select.add_child(target_child)
                    if left_only:
                        join_node.childs[0] = new_select
                    else:
                        join_node.childs[1] = new_select
        
        # Remove original SELECT if all conditions were pushed
        remaining_conditions = [c for c in conditions if c not in pushed_conditions]
        if not remaining_conditions:
            join_node.parent = tree.parent
            return join_node
        
        # Update original SELECT with remaining conditions
        if len(remaining_conditions) == 1:
            tree.val = remaining_conditions[0]
        else:
            tree.val = self._combine_conditions(remaining_conditions)
                
        return tree

    def _get_condition_depth(self, condition: ConditionNode) -> int:
        """Get depth of condition node. Leaf nodes have depth 0."""
        if isinstance(condition, ConditionLeaf):
            return 0
        return 1 + max(self._get_condition_depth(condition.left), 
                    self._get_condition_depth(condition.right))

    def _combine_conditions(self, conditions: list) -> ConditionNode:
        """Combine multiple conditions with AND operators"""
        if not conditions:
            return None
        result = conditions[0]
        for condition in conditions[1:]:
            result = ConditionOperator('AND', result, condition)
        return result

    def _split_and_conditions(self, condition: ConditionNode) -> list:
        if isinstance(condition, ConditionOperator) and condition.operator == 'AND':
            return self._split_and_conditions(condition.left) + self._split_and_conditions(condition.right)
        return [condition]


    def _condition_exists_in_select(self, condition: ConditionNode, select_condition: ConditionNode) -> bool:
        if condition == select_condition:
            return True
        if isinstance(select_condition, ConditionOperator) and select_condition.operator == 'AND':
            return (self._condition_exists_in_select(condition, select_condition.left) or 
                    self._condition_exists_in_select(condition, select_condition.right))
        return False



    def push_projection(self, tree: QueryTree) -> QueryTree:
        if tree.type != NodeType.PROJECT.value or not tree.childs:
            return tree

        child_node = tree.childs[0]

       
        required_attrs = self._collect_required_attributes(child_node)


        projection_attrs = set(self._parse_projection_attributes(tree.val))

     
        if not required_attrs.issubset(projection_attrs):
            return tree  

       
        if child_node.type == NodeType.JOIN.value:
    
            left_tables = self._get_tables_from_subtree(child_node.childs[0])
            right_tables = self._get_tables_from_subtree(child_node.childs[1])

            left_attrs = set()
            right_attrs = set()

            for attr in projection_attrs:
                if '.' not in attr:
                    return tree  
                table = attr.split('.')[0]
                if table in left_tables:
                    left_attrs.add(attr)
                elif table in right_tables:
                    right_attrs.add(attr)

          
            for attr in required_attrs:
                table = attr.split('.')[0]
                if table in left_tables:
                    left_attrs.add(attr)
                elif table in right_tables:
                    right_attrs.add(attr)


            left_proj = QueryTree(NodeType.PROJECT.value, ", ".join(sorted(left_attrs)), [], child_node)
            left_proj.add_child(child_node.childs[0])
            child_node.childs[0] = left_proj

            right_proj = QueryTree(NodeType.PROJECT.value, ", ".join(sorted(right_attrs)), [], child_node)
            right_proj.add_child(child_node.childs[1])
            child_node.childs[1] = right_proj

           
            return child_node

        elif child_node.type == NodeType.SELECT.value or child_node.type == NodeType.TABLE.value:
           
            child_node_with_proj = QueryTree(NodeType.PROJECT.value, tree.val, [], tree.parent)
            child_node_with_proj.add_child(child_node)
            return child_node_with_proj

        return tree 

    def _collect_required_attributes(self, node: QueryTree) -> set:
        """Collect all attributes used in conditions in the subtree rooted at node."""
        required_attrs = set()

        if node.type == NodeType.SELECT.value or node.type == NodeType.JOIN.value:
            condition_attrs = self._get_condition_attributes(node.val)
            required_attrs.update(condition_attrs)

        for child in node.childs:
            required_attrs.update(self._collect_required_attributes(child))

        return required_attrs

    def _get_condition_attributes(self, condition: ConditionNode) -> set:
        """Extract attributes used in a condition."""
        if isinstance(condition, ConditionLeaf):
            return set(self._extract_attributes_from_condition(condition.condition))
        elif isinstance(condition, ConditionOperator):
            left_attrs = self._get_condition_attributes(condition.left)
            right_attrs = self._get_condition_attributes(condition.right)
            return left_attrs.union(right_attrs)
        return set()

    def _extract_attributes_from_condition(self, condition_str: str) -> list:
        """Extract attributes from a condition string."""
        tokens = condition_str.replace('(', ' ').replace(')', ' ').split()
        operators = {'=', '<', '>', '<=', '>=', '<>', 'AND', 'OR', 'NOT'}
        attributes = [token for token in tokens if '.' in token and token not in operators]
        return attributes

    def _parse_projection_attributes(self, projection_val) -> list:
        """Parse projection attributes from the projection node value"""
        if isinstance(projection_val, list):
            return projection_val
        elif isinstance(projection_val, str):
            return [attr.strip() for attr in projection_val.split(',')]
        return []

    def _get_join_condition_attributes(self, condition: ConditionNode) -> list:
        """Extract attributes used in join conditions"""
        if isinstance(condition, ConditionLeaf):
            return self._extract_attributes_from_condition(condition.condition)
        elif isinstance(condition, ConditionOperator):
            left_attrs = self._get_join_condition_attributes(condition.left)
            right_attrs = self._get_join_condition_attributes(condition.right)
            return list(set(left_attrs + right_attrs))
        return []
    
    def push_join_condition(self, tree: QueryTree) -> QueryTree:
        """
        Push conditions from JOIN nodes down to their children when possible.
        Example: 
        JOIN(employee.id = department.id AND employee.salary > 50000)
        becomes
        JOIN(employee.id = department.id)
            SELECT(salary > 50000)
                TABLE(employee)
            TABLE(department)
        """
        if tree.type != NodeType.JOIN.value:
            return tree
            
        if not isinstance(tree.val, ConditionNode):
            return tree

        
        conditions = self._split_and_conditions(tree.val)
        

        join_conditions = [] 
        left_conditions = []  
        right_conditions = []
        
        
        left_tables = self._get_tables_from_subtree(tree.childs[0])
        right_tables = self._get_tables_from_subtree(tree.childs[1])
        

        for condition in conditions:
            left_only = self._condition_involves_only_tables(condition, left_tables)
            right_only = self._condition_involves_only_tables(condition, right_tables)
            
            if left_only:
                left_conditions.append(condition)
            elif right_only:
                right_conditions.append(condition)
            else:
                join_conditions.append(condition)

        if not left_conditions and not right_conditions:
            return tree

        if join_conditions:
            if len(join_conditions) == 1:
                tree.val = join_conditions[0]
            else:
                tree.val = self._combine_conditions(join_conditions)
        

        if left_conditions:
            left_condition = left_conditions[0] if len(left_conditions) == 1 else self._combine_conditions(left_conditions)
            new_left_select = QueryTree(NodeType.SELECT.value, left_condition, [], None)
            new_left_select.add_child(tree.childs[0])
            tree.childs[0] = new_left_select
        

        if right_conditions:
            right_condition = right_conditions[0] if len(right_conditions) == 1 else self._combine_conditions(right_conditions)
            new_right_select = QueryTree(NodeType.SELECT.value, right_condition, [], None)
            new_right_select.add_child(tree.childs[1])
            tree.childs[1] = new_right_select
        
        return tree

    def apply_first_rules(self, tree: QueryTree) -> QueryTree:
        tree = self.combine_selection_with_join(tree)
        tree = self.push_selection_into_join(tree)
        tree = self.push_join_condition(tree)

        for i in range(len(tree.childs)):
            tree.childs[i] = self.apply_first_rules(tree.childs[i])
        
        return tree
    


    # def apply_rules(self, tree: QueryTree) -> QueryTree:
        
    #     # tree = self.combine_selection_with_join(tree)
    #     # tree = self.restructure_join(tree)
    #     # tree = self.restructure_theta_join(tree)
    #     # tree = self.push_selection_into_join(tree)
    #     tree = self.push_projection(tree)
    #     tree = self.get_best_5_rule(tree)
    #     tree = self.get_best_6b_rule(tree)
    #     # tambah lagi disini atau diatasya 


    #     for i in range(len(tree.childs)):
    #         tree.childs[i] = self.apply_first_rules(tree.childs[i])

    #     return tree

    def apply_rules(self, tree: QueryTree) -> QueryTree:
        if not tree:
            return tree

        tree = self.apply_selection_rules(tree)
        
        tree = self.apply_join_rules(tree)
        
        tree = self.apply_projection_rules(tree)

        for i in range(len(tree.childs)):
            tree.childs[i] = self.apply_rules(tree.childs[i])

        return tree

    def apply_selection_rules(self, tree: QueryTree) -> QueryTree:
        if not tree:
            return tree

        tree = self.push_selection_into_join(tree)
        
        tree = self.push_join_condition(tree)
        
        tree = self.combine_selection_with_join(tree)

        return tree

    def apply_join_rules(self, tree: QueryTree) -> QueryTree:
        if not tree:
            return tree

        
        tree = self.restructure_theta_join(tree)
        
        # Rule 5 and 6b
        if tree.type == NodeType.JOIN.value:
            swapped_tree = self.swap_join(tree)
            if self.cost_engine.get_cost(swapped_tree) < self.cost_engine.get_cost(tree):
                tree = swapped_tree
            new_tree = self.restructure_join(tree)
            if self.cost_engine.get_cost(new_tree) < self.cost_engine.get_cost(tree):
                tree = new_tree

        return tree

    def apply_projection_rules(self, tree: QueryTree) -> QueryTree:
        if not tree:
            return tree

        tree = self.push_projection(tree)

        return tree

from QueryTree import QueryTree
import ParsedQuery
from Nodes import ConditionNode, ConditionLeaf, ConditionOperator, NodeType
from ParseEngine import ParseEngine
class RuleEngine:

    # Conjunctive selection operations can be deconstructed into a sequence of individual selections

    def deconstruct_selection(self, select: QueryTree) -> QueryTree:
        if select.type != "SELECT":
            return select

        conditions = select.val.split(" AND ")
        new_tree = QueryTree("SELECT", conditions[0], select.childs, select.parent)

        current_node = new_tree
        for condition in conditions[1:]:
            new_select = QueryTree("SELECT", condition, current_node.childs, current_node)
            current_node.childs = [new_select]
            current_node = new_select

        return new_tree

    # Selection operations are commutative

    def swap_selection(self, select_parent: QueryTree) -> QueryTree:
        if select_parent.type != "SELECT" or not select_parent.childs or select_parent.childs[0].type != "SELECT":
            return select_parent

        select_child = select_parent.childs[0]

        select_parent.childs = select_child.childs
        for child in select_child.childs:
            child.parent = select_parent

        select_child.childs = [select_parent]
        select_child.parent = select_parent.parent

        if select_parent.parent:
            for i, child in enumerate(select_parent.parent.childs):
                if child == select_parent:
                    select_parent.parent.childs[i] = select_child
                    break

        select_parent.parent = select_child

        return select_child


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
        
    #  Natural join operations are associative:

    def restructure_natural_join(self, tree: QueryTree) -> QueryTree:

        if tree.type != "NESTED-LOOP-JOIN" or tree.val != "natural":
            return tree


        if (len(tree.childs) == 2 and 
            tree.childs[0].type == "NESTED-LOOP-JOIN" and 
            tree.childs[0].val == "natural"):
            
           
            join1 = tree
            join2 = tree.childs[0]
            A = join2.childs[0]  
            B = join2.childs[1]  
            C = join1.childs[1]  
            
        
            new_right_join = QueryTree("NESTED-LOOP-JOIN", "natural", [], None)
            new_right_join.add_child(B)
            new_right_join.add_child(C)
            
            new_root_join = QueryTree("NESTED-LOOP-JOIN", "natural", [], tree.parent)
            new_root_join.add_child(A)
            new_root_join.add_child(new_right_join)
            
         
            if tree.parent:
                for i, child in enumerate(tree.parent.childs):
                    if child == tree:
                        tree.parent.childs[i] = new_root_join
                        break
            
            return new_root_join
            
        return tree    
    


    # The projection operation distributes over the theta join operation

    def push_projection_through_join(self, tree: QueryTree) -> QueryTree:

        if tree.type != "PROJECT":
            return tree
            
        join_node = tree.childs[0] if tree.childs else None
        if not join_node or join_node.type != "NESTED-LOOP-JOIN":
            return tree
            
       
        proj_attrs = [attr.strip() for attr in tree.val.split(",")]
        

        left_attrs = []
        right_attrs = []
        
        for attr in proj_attrs:
            if "." in attr:
                relation, column = attr.split(".")

                if relation == join_node.childs[0].val:  
                    left_attrs.append(attr)
                elif relation == join_node.childs[1].val:  
                    right_attrs.append(attr)
        

        if not (left_attrs or right_attrs):
            return tree
            

        if left_attrs:
            left_proj = QueryTree("PROJECT", ", ".join(left_attrs), [], None)
            left_proj.add_child(join_node.childs[0])
            join_node.childs[0] = left_proj
            
        if right_attrs:
            right_proj = QueryTree("PROJECT", ", ".join(right_attrs), [], None)
            right_proj.add_child(join_node.childs[1])
            join_node.childs[1] = right_proj
        
        return tree

  # Theta-join operations (and natural joins) are commutative

    def swap_join(self, tree: QueryTree) -> QueryTree:
        if tree.type != "NESTED-LOOP-JOIN":
            return tree
        tree.childs[0],  tree.childs[1] = tree.childs[1],  tree.childs[0]
        return tree
    

     #  Theta joins are associative 
    def restructure_theta_join(self, tree: QueryTree) -> QueryTree:
        
        if tree.type != "NESTED-LOOP-JOIN":
            return tree
            
        
        left_child = tree.childs[0] if len(tree.childs) > 0 else None
        if not left_child or left_child.type != "NESTED-LOOP-JOIN":
            return tree


        E1 = left_child.childs[0]  
        while E1.type == "SELECT":
            E1 = E1.childs[0]
        E1_top = left_child.childs[0] 
        

        E2 = left_child.childs[1]  
        while E2.type == "SELECT":
            E2 = E2.childs[0]
        E2_top = left_child.childs[1]  
        
     
        E3 = tree.childs[1]  
        while E3.type == "SELECT":
            E3 = E3.childs[0]
        E3_top = tree.childs[1]  
        
        cond1 = left_child.val   
        cond12 = tree.val          


        new_right_join = QueryTree("NESTED-LOOP-JOIN", cond12, [], None)
        new_right_join.add_child(E2_top) 
        new_right_join.add_child(E3_top)  

       
        new_root_join = QueryTree("NESTED-LOOP-JOIN", cond1, [], tree.parent)
        new_root_join.add_child(E1_top) 
        new_root_join.add_child(new_right_join)
    
        if tree.parent:
            for i, child in enumerate(tree.parent.childs):
                if child == tree:
                    tree.parent.childs[i] = new_root_join
                    break
        
        return new_root_join
        


    def apply_rules(self, tree: QueryTree) -> QueryTree:
        
        tree = self.combine_selection_with_join(tree)
        # tambah lagi disini atau diatasya 


        for i in range(len(tree.childs)):
            tree.childs[i] = self.apply_rules(tree.childs[i])
        
        return tree



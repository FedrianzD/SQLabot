from typing import Optional, Dict
from StorageManager.classes import StorageEngine, Statistic
from QueryOptimizer.ParseEngine import ParseEngine
from QueryOptimizer.CostEngine import CostEngine
from QueryOptimizer.RuleEngine import RuleEngine
from QueryOptimizer.QueryTree import QueryTree
from QueryOptimizer.ParsedQuery import ParsedQuery

class Optimizer:
    def __init__(self, storage_engine: Optional[StorageEngine] = None, stats_cache: Optional[Dict[str, Statistic]] = None):
        self.storage_engine = storage_engine or StorageEngine()
        self.stats_cache = stats_cache or {}
        
        self.parse_engine = ParseEngine()
        self.cost_engine = CostEngine(storage_engine=self.storage_engine, stats_cache=self.stats_cache)
        self.rule_engine = RuleEngine(self.cost_engine)

    def optimize_query(self, query: str) -> Optional[ParsedQuery]:
        try:
            parsed_query = self.parse_engine.parse_query(query)
            if not parsed_query:
                return None

            optimized_tree = self.rule_engine.apply_rules(parsed_query.query_tree)
            optimized_tree.print_tree()
            return ParsedQuery(query,optimized_tree)

        except Exception as e:
            print(f"Error during query optimization: {e}")
            return None
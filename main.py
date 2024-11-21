import QueryOptimizer.classes
import QueryProcessor.classes

class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor.classes.QueryProcessor()
        self.queryOptimizer = QueryOptimizer.classes.OptimizationEngine()
    def run(self):
        query = input("Enter query: ")
        result = self.queryProcessor.execute_query(query, self.queryOptimizer)
        return result
    
if __name__ == "__main__":
    sqlabot = SQLabot()
    result = sqlabot.run()
from QueryOptimizer.ParseEngine import ParseEngine
from QueryProcessor.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        self.queryOptimizer = ParseEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.storageManager = StorageEngine("data.dat")

    def run(self):
        query = input("Enter query: ")
        result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager, self.storageManager)
        return result
    
if __name__ == "__main__":
    sqlabot = SQLabot()
    result = sqlabot.run()
    for data in result.data.data:
        print(data)
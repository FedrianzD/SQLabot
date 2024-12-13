from QueryOptimizer.ParseEngine import ParseEngine
from QueryProcessor.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
from FailureRecovery.classes import *
class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        self.queryOptimizer = ParseEngine()
        storageEngine = StorageEngine()
        self.storageManager = storageEngine
        self.failureRecovery = FailureRecovery(storage_manager_engine=storageEngine)
        self.concurrencyControlManager = ConcurrencyControlManager(self.failureRecovery)

    def run(self):
        query = input("Enter query: ")
        if query.lower().startswith("begin transaction;"):
            commit = False

            while not commit:
                query += input()

                if query.lower().endswith("commit;"):
                    commit = True
    
        result = self.queryProcessor.execute_query(query, self.queryOptimizer, self.concurrencyControlManager, self.storageManager)
        return result
    
if __name__ == "__main__":
    sqlabot = SQLabot()
    result = sqlabot.run()
    for data in result:
        for data in data.data.data:
            print(data)
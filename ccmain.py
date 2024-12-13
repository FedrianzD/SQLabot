# Ini buat file testing nya anak CC Manager (KOMPONEN LAIN JANGAN PAKE)
# from QueryProcessor.classes import *
# from QueryOptimizer.classes import *
# from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
import threading
import time
import random


@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count


class SQLabot:
    def __init__(self):
        # self.queryProcessor = QueryProcessor()
        # self.queryOptimizer = OptimizationEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.threads = []  # Shared list of threads
        self.finished = 0

    def run_rows(self, rows: Rows):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        for i, row in enumerate(rows.data):
            action = random.choice([Action.READ, Action.WRITE])
            print(
                f"Transaction ID: {transaction_id}, Row ID: {row.id}, Action: {action}"
            )
            response = self.concurrencyControlManager.validate_object(
                row, transaction_id, action
            )

            time.sleep(1)

            # print(response)

            if not response.allowed:
                print(
                    f"Transaction {transaction_id} denied access to row {row.id} for {action.name}"
                )
                # Restart transaction in a new thread
                new_transaction_thread = threading.Thread(
                    target=self.run_rows, args=(Rows([row], 1),)
                )
                self.threads.append(new_transaction_thread)
                new_transaction_thread.start()
                return  # Exit the current transaction

        if response.allowed:
            print(f"Transaction {transaction_id} completed successfully")
            with self.concurrencyControlManager.lock:
                if transaction_id in self.concurrencyControlManager.transactions:
                    self.concurrencyControlManager.end_transaction(transaction_id)
            self.finished += 1


if __name__ == "__main__":
    rowss = [
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
        Rows(
            [
                Row(id=1, data={"name": "John Doe"}),
                Row(id=2, data={"name": "Jane Doe"}),
            ],
            2,
        ),
        Rows([Row(id=1, data={"name": "Alice"}), Row(id=2, data={"name": "Bob"})], 2),
        Rows(
            [Row(id=5, data={"name": "Charlie"}), Row(id=6, data={"name": "David"})], 2
        ),
    ]

    # Iterate all rows concurrently
    sqlabot = SQLabot()
    for rows in rowss:
        thread = threading.Thread(target=sqlabot.run_rows, args=(rows,))
        sqlabot.threads.append(thread)
        thread.start()

    # Wait for all threads to finish
    for thread in sqlabot.threads:
        thread.join()

    print("finished: ", sqlabot.finished)
    print("expected: ", len(rowss))

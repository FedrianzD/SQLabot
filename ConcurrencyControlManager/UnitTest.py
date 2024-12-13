# Ini buat file testing nya anak CC Manager (KOMPONEN LAIN JANGAN PAKE)
import sys
import os

# Add the parent directory to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from QueryProcessor.classes import *
from StorageManager.classes import *
from ConcurrencyControlManager.classes import *
import threading
import time


class SQLabot:
    def __init__(self):
        self.queryProcessor = QueryProcessor()
        # self.queryOptimizer = OptimizationEngine()
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.threads = []  # Shared list of threads
        self.finished = 0

    def run_rows(self, rows: Rows, actions):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        for i, row in enumerate(rows.data):
            action = actions[i]  # Use the action from the provided actions list
            print(
                f"Transaction ID: {transaction_id}, Row ID: {row.id}, Action: {action}"
            )
            response = self.concurrencyControlManager.validate_object(
                row, transaction_id, Action[action]
            )

            time.sleep(1)

            if not response.allowed:
                print(
                    f"Transaction {transaction_id} denied access to row {row.id} for {action}"
                )
                # Restart transaction in a new thread
                new_transaction_thread = threading.Thread(
                    target=self.run_rows, args=(Rows([row], 1), [action])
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
    # # Test case 1 ==> Berhasil, serial T1 diikuti T2
    # rowss = [
    #     Rows(
    #         [
    #             Row(id=1, data={"name": "A"}),
    #             Row(id=2, data={"name": "B"}),
    #             Row(id=2, data={"name": "B"}),
    #         ],
    #         3,
    #     ),
    #     Rows(
    #         [
    #             Row(id=1, data={"name": "A"}),
    #             Row(id=2, data={"name": "B"}),
    #             Row(id=1, data={"name": "A"}),
    #         ],
    #         3,
    #     ),
    # ]

    # actionss = [
    #     ["READ", "READ", "WRITE"],
    #     ["READ", "READ", "WRITE"],
    # ]

    # # Test case 2 ==> Gagal, Rollback T2 dan T3
    # rowss = [
    #     Rows(
    #         [
    #             Row(id=3, data={"name": "Y"}),
    #             Row(id=2, data={"name": "X"}),
    #         ],
    #         2,
    #     ),
    #     Rows(
    #         [
    #             Row(id=3, data={"name": "Y"}),
    #             Row(id=4, data={"name": "Z"}),
    #         ],
    #         2,
    #     ),
    #     Rows(
    #         [
    #             Row(id=3, data={"name": "Y"}),
    #             Row(id=4, data={"name": "Z"}),
    #             Row(id=1, data={"name": "W"}),
    #         ],
    #         3,
    #     ),
    #     Rows(
    #         [
    #             Row(id=1, data={"name": "W"}),
    #         ],
    #         1,
    #     ),
    #     Rows(
    #         [
    #             Row(id=2, data={"name": "X"}),
    #             Row(id=4, data={"name": "Z"}),
    #             Row(id=3, data={"name": "Y"}),
    #             Row(id=4, data={"name": "Z"}),
    #         ],
    #         4,
    #     ),
    # ]

    # actionss = [
    #     ["READ", "READ"],
    #     ["READ", "READ"],
    #     ["WRITE", "WRITE", "WRITE"],
    #     ["READ"],
    #     ["READ", "READ", "WRITE", "WRITE"],
    # ]

    # Test case 3 ==> Deadlock
    rowss = [
        Rows(
            [
                Row(id=2, data={"name": "B"}),
                Row(id=2, data={"name": "B"}),
                Row(id=1, data={"name": "A"}),

            ],
            3,
        ),
        Rows(
            [
                Row(id=1, data={"name": "A"}),
                Row(id=2, data={"name": "B"}),
            ],
            2,
        ),
    ]

    actionss = [
        ["READ", "WRITE", "WRITE"],
        ["READ", "READ"],
    ]

    # # Test case 4 ==> Berhasil kalo pake timestamp-based
    # rowss = [
    #     Rows(
    #         [
    #             Row(id=2, data={"name": "B"}),
    #             Row(id=1, data={"name": "A"}),
    #         ],
    #         2,
    #     ),
    #     Rows(
    #         [
    #             Row(id=2, data={"name": "B"}),
    #             Row(id=2, data={"name": "B"}),
    #             Row(id=1, data={"name": "A"}),
    #             Row(id=1, data={"name": "A"}),
    #         ],
    #         4,
    #     ),
    # ]

    # actionss = [
    #     ["READ", "READ"],
    #     ["READ", "WRITE", "READ", "WRITE"],
    # ]

    # Iterate over all rows concurrently with their corresponding actions
    sqlabot = SQLabot()
    for rows, actions in zip(rowss, actionss):  # Pair rows with their actions
        thread = threading.Thread(target=sqlabot.run_rows, args=(rows, actions))
        sqlabot.threads.append(thread)
        thread.start()

    # Wait for all threads to finish
    for thread in sqlabot.threads:
        thread.join()

    print("finished: ", sqlabot.finished)
    print("expected: ", len(rowss))
import time, threading
from classes import ConcurrencyControlManager, Row, Action, Protocol
from dataclasses import dataclass


@dataclass
class Rows:
    def __init__(self, data, rows_count):
        self.data = data
        self.rows_count = rows_count


class SQLabot:
    def __init__(self):
        self.concurrencyControlManager = ConcurrencyControlManager()
        self.threads = []
        self.finished = 0

    def run_rows(self, rows):
        transaction_id = self.concurrencyControlManager.begin_transaction()
        for row, action in zip(rows.data, rows.actions):
            action_enum = Action.READ if action == "R" else Action.WRITE
            response = self.concurrencyControlManager.validate_object(
                row, transaction_id, action=action_enum
            )
            print("Transaction ID: ", transaction_id)
            print(response)
            time.sleep(1)

        self.concurrencyControlManager.end_transaction(transaction_id)


if __name__ == "__main__":
    rows1 = Rows(
        data=[Row(id=1, data={"name": "B"}), Row(id=5, data={"name": "A"})],
        actions=["R", "W"],
    )

    rows2 = Rows(
        data=[
            Row(id=2, data={"name": "B"}),
            Row(id=4, data={"name": "B"}),
            Row(id=6, data={"name": "A"}),
            Row(id=7, data={"name": "A"}),
        ],
        actions=["R", "W", "R", "W"],
    )

    # Instantiate SQLabot and run transactions
    sqlabot = SQLabot()
    threads = []
    for rows in [rows1, rows2]:
        thread = threading.Thread(target=sqlabot.run_rows, args=(rows,))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

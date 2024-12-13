# failure recovery main (only for testing, will be deleted later)

import threading
from FailureRecovery.classes import LogEntry, FailureRecovery, ActionEnum
from typing import List

def log_writer(log_manager, log_id):
    log = LogEntry(transaction_id=log_id, action=ActionEnum.UPDATE)
    log_manager.write_log(log)
    print(f"Log {log_id} written.")

if __name__ == "__main__":
    log_manager = FailureRecovery(log_file="logs.dat", max_log_buffer_size=0)
    threads: List[threading.Thread] = []
    for i in range(10):
        t = threading.Thread(target=log_writer, args=(log_manager, i))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    print("All logs written.")
    print(log_manager.load_log_buffer())

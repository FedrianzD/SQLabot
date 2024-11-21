from typing import List, Optional
import os
import pickle

class Condition:
    """
    Condition dipakai untuk menandakan kondisi apa yang digunakan untuk memilih data\n
    Misal jika SELECT * FROM x WHERE x.a > 50, Conditionnya ">"\n
    Kalau tidak ada kondisi (mau select semuanya) atau mau insert, 'op'nya pake Condition.none
    """
    def __init__(self, col: str, op: str, operand: str|int):
        self.column = col
        if op in Condition.allowedOps:
            self.operator = op
        else:
            self.operator = Condition.none
        self.operand = operand
    
    allowedOps = ['=', '<>', '>', '>=', '<', '<=', 'nop']
    none = 'nop'
    

class DataWrite:
    """
    DataWrite dipakai untuk mengupdate atau menginsert data\n
    Kalau mau insert, new_valnya None, dan pastikan column dan new_val yang terkait urutannya sama\n
    NOTE: cuma bisa insert ke satu table (sementara beda dengan spek)
    """
    def __init__(self, table: str, column: List[str], condition: List[Condition], new_val: any | None):
        self.table = table
        self.column = column
        self.condition = condition
        self.new_val = new_val

class StorageEngine:
    def read_database():
        try:
            f = open('../data.dat', 'rb')
        except IOError:
            fd = os.open('../data.dat', os.O_RDWR | os.O_CREAT)
            f = os.fdopen(fd, 'rb') 
        db = pickle.load(f)
        f.close()
        return db;

    def save_database(db: dict):
        try:
            f = open('../data.dat', 'wb')
        except IOError:
            fd = os.open('../data.dat', os.O_RDWR | os.O_CREAT)
            f = os.fdopen(fd, 'wb') 
        pickle.dump(db, f)
        f.flush()
        os.fsync(f.fileno())
        f.close()
        print("Database written to disk")

    def write_block(data_write: DataWrite):
        db = StorageEngine.read_database()
        if (data_write.new_val is None): # Insert
            for table in db:
                if (table == data_write.table.lower()):
                    newrow = {}
                    for i in range(len(data_write.column)):
                        newrow[data_write.column[i]] = data_write.new_val[i]
                    db.table.rows.append(newrow)
from typing import List, Optional
import os
import pickle
import hashlib
from typing import List, Dict, Union, TypeVar, Generic
# import FailureRecovery

T = TypeVar('T')

# Masih akan banyak revisi, nanti akan perblock dan di-handle oleh storage manager

class Condition:
    """
    Condition dipakai untuk menandakan kondisi apa yang digunakan untuk memilih data\n
    Misal jika SELECT * FROM x WHERE x.a > 50, pakai Condition(a, '>', 50)
    """
    def __init__(self, col: str, op: str, operand: str|int):
        self.column = col
        if op in Condition.allowedOps:
            self.operator = op
        self.operand = operand
    
    allowedOps = ['=', '<>', '>', '>=', '<', '<=']
    

class DataWrite:
    """
    DataWrite dipakai untuk mengupdate atau menginsert data\n
    Kalau mau insert, ```condition``` nya ```None```, dan pastikan column dan new_val yang terkait urutannya sama\n
    NOTE: cuma bisa insert/update ke satu table (sementara beda dengan spek)
    """
    def __init__(self, table: str, column: List[str], condition: Optional[List[Condition]], new_val: List[any]):
        self.table = table
        self.column = column
        self.condition = condition
        self.new_val = new_val

class DataRetrieval:
    """
    DataRetrieval dipakai untuk parameter membaca data\n
    """
    def __init__(self, table: List[str], column: List[str], conditions: List[Condition]):
        self.table = table
        self.column = column
        self.conditions = conditions

class Row:
    """
    Row merepresentasikan 1 record\n
    """
    def __init__(self, data: Dict[str, Union[int, float, str]]):
        self.data = data        

class DataDeletion:
    """
    Kelas data deletion berfungsi untuk menyimpan informasi untuk proses delete
    """
    def __init__(self, table: str, conditions: List[Condition]):
        self.table = table
        self.conditions = conditions
    
    def _get_table_name(self)->str:
        """Mendapatkan nama tabel"""
        return self.table
    
    def _get_conditions(self)->str:
        """Mendapatkan list of conditions"""
        return self.conditions
    

class Statistic:
    def __init__(self, n_r: int, b_r: int, l_r: int, f_r: int, V_a_r: Dict[str, int]):
        self.n_r = n_r
        self.b_r = b_r
        self.l_r = l_r
        self.f_r = f_r
        self.V_a_r = V_a_r

class StorageEngine:
    # Static variable
    type_emptyval = {
        'int': int(),
        'float': float(),
        'char': str(),
        'varchar': str()
    }
    BLOCK_SIZE = 4096 
    ALLOCATION_TABLE_SIZE = 1024
    NUM_BUCKETS = 8
    
    def __init__(self, path_data: str = "data.dat"):
        self.path_data = path_data
        self.metadata = self._get_block(self.path_data, 1)
        # Temporarily commented out to fix infinite loop issue
        # self.get_stats("student")
        # self.get_stats("course")
        # self.get_stats("attends")

    def get_metadata(self):
        return self.metadata
    
    def get_primary_keys(self, table_name: str):
        primary_keys = [
            column[0] for column in self.metadata[table_name]['columns'] if 'PK' == column[2]
        ]

        if not primary_keys:
            raise ValueError(f"No primary key defined for table '{table_name}'.")

        return primary_keys
    
    def get_path_data(self):
        return self.path_data

    def read_block(self, data_retrieval: DataRetrieval) -> List[Row]:
        table_name = data_retrieval.table[0]

        column_names = [col[0] for col in self.metadata[table_name]['columns']]

        indexed_columns = [col for col, _ in self.metadata.get(table_name, {}).get('column_index', {}).items()]
        indexed_conditions = [
            condition for condition in data_retrieval.conditions if condition.column in indexed_columns
        ]

        remaining_conditions = [
            condition for condition in data_retrieval.conditions if condition not in indexed_conditions
        ]

        rows = []
        # if indexed_conditions:
        #     for condition in indexed_conditions:
        #         index_rows = self._get_rows_using_index(
        #             table_name=table_name,
        #             column_name=condition.column,
        #             conditions=[condition]
        #         )
        #         rows.extend(index_rows)
        # else:
        #     rows = self._get_all_table_rows(self.path_data, table_name)
        # Skip index usage and always use table scans
        rows = self._get_all_table_rows(self.path_data, table_name)
        remaining_conditions = data_retrieval.conditions
        columns_idx_map = self._column_interpreter(table_name)

        res = []
        for row in rows:
            if self._evaluate(table_name, remaining_conditions, row):
                if len(data_retrieval.column) > 0:
                    col_indices = [columns_idx_map[col] for col in data_retrieval.column]
                    row_dict = {col: row[idx] for col, idx in zip(data_retrieval.column, col_indices)}
                else:
                    column_names = [col[0] for col in self.metadata[table_name]['columns']]
                    row_dict = {col: row[idx] for idx, col in enumerate(column_names)}
                
                res.append(Row(row_dict))

        return res
    
    # def _save_buffer(self, failure: FailureRecovery):
    #     for table_name, rows in failure.buffer.items():
    #         if (table_name != "metadata" and table_name != "index"):
    #             serialized_table = pickle.dumps(rows)
    #             start_block = self._allocate_block('data.dat')
    #             self._write_block('data.dat', start_block, serialized_table)
    #             failure.buffer["metadata"][table_name]['start_block'] = start_block
    #             print(f"Table '{table_name}' written to block {start_block}.")

    # # Write updated metadata to block 1
    #     serialized_metadata = pickle.dumps(failure.buffer["metadata"])
    #     self._write_block('data.dat', 1, serialized_metadata)

    #     print("Database written to disk") # for testing purposes
    
    def _evaluate(self, table_name: str, conditions: List[Condition], row: tuple) -> bool:
        """
        Evaluate akan mengevaluasi kondisi pada row apakah memenuhi list of condition yang diminta
        """
        columns_idx_map = self._column_interpreter(table_name)
        passing = True
        for cond in conditions:
            # Get the index of the column in the row
            col_idx = columns_idx_map[cond.column]
            column_type = self.metadata[table_name]["columns"][col_idx][1]
            
            # Convert operand to appropriate type based on column type
            if column_type == "int":
                cond.operand = int(cond.operand)
            elif column_type == "float":
                cond.operand = float(cond.operand)
            # varchar and other string types remain as strings
            
            value = row[col_idx]
            if cond.operator == '=':
                passing = passing and (value == cond.operand)
            elif cond.operator == '<>':
                passing = passing and (value != cond.operand)
            elif cond.operator == '>':
                passing = passing and (value > cond.operand)
            elif cond.operator == '>=':
                passing = passing and (value >= cond.operand)
            elif cond.operator == '<':
                passing = passing and (value < cond.operand)
            elif cond.operator == '<=':
                passing = passing and (value <= cond.operand)

            # Exit early if a condition fails
            if not passing:
                break

        return passing
        
    def get_all_primary_values(self, table, keys):
        return set([tuple([row[key] for key in keys]) for row in table])

    def write_block(self, data_write: DataWrite):
        #ambil SEMUA value di table
        block_num = self.metadata[data_write.table]["start_block"]
        db = self._get_block("data.dat", block_num)
        while (self._get_next_block("data.dat", block_num) != -1):
            block_num = self._get_next_block("data.dat", block_num)
            db2 = self._get_block("data.dat", block_num)
            if (db2):
                db.append(db2)
        affected_rows = 0
        tablecols = [item[0] for item in self.metadata[data_write.table]['columns']]
        primary_keys = [item[0] for item in self.metadata[data_write.table]['columns'] if item[2] == 'PK']
        primary_idx = [i for i, item in enumerate(self.metadata[data_write.table]['columns']) if item[2] == 'PK']
        new_blocks = 0
        if (data_write.condition is None): # insert
            newrow = {}

            # proses Primary Key constraint
            if (not set(primary_keys).issubset(set(data_write.column))): # Primary Key tidak diisi
                print("The primary key has to be set")
                return 0
    
            primary_values = self.get_all_primary_values(db, primary_idx)
            primary_tobe_inserted = [data_write.new_val[data_write.column.index(key)] for key in primary_keys]
            if (primary_tobe_inserted in primary_values): # duplicate value
                print("The primary key has to be unique")
                return 0
            
            # formatting data for insert
            for i in range (len(tablecols)):
                try:
                    j = data_write.column.index(tablecols[i])
                    newrow[i] = data_write.new_val[j]
                except:
                    newrow[tablecols[i]] = self.type_emptyval[self.metadata[data_write.table]['columns'][i][1][:7]]

            # Serialize the current block + new item to check size
            temp_block = self._get_block("data.dat", block_num).append(newrow)
            serialized_block = pickle.dumps(temp_block)
            serialized_size = len(serialized_block)

            if serialized_size <= StorageEngine.BLOCK_SIZE:
                self._set_block("data.dat", block_num, temp_block)
            else:
                free_num = self._get_free_block("data.dat")
                self._allocate_block("data.dat", free_num, block_num)
                self._set_block("data.dat", free_num, newrow)
                new_blocks += 1
            affected_rows += 1;
            self._update_stats(data_write.table, 1, new_blocks)
        
        else: # update
            newtable = [tuple() for i in range (len(db))]
            primary_tobe_changed = [item for item in primary_keys if item in data_write.column]
            primary_values = self.get_all_primary_values(db, primary_idx)
            block_num = self.metadata[data_write.table]["start_block"]
            start_idx = 0
            new_blocks = 0
            for i in range (len(db)):
                try:
                    newtable[i] = db[i]
                    if (self._evaluate(data_write.table, data_write.condition, db[i])):
                        # proses Primary Key constraint hanya jika ada primary key yang akan diubah
                        if (primary_tobe_changed):
                            new_keys = tuple([data_write.new_val[data_write.column.index(primary_keys[k])] if primary_keys[k] in primary_tobe_changed else primary_values[i][k] for k in range(len(primary_keys))])
                            if (new_keys in primary_values):
                                print("The primary key has to be unique")
                                return 0
                            
                        for j in range(len(data_write.column)):
                            if (data_write.column[j] in tablecols):
                                new_tuple = list(newtable[i])
                                new_tuple[tablecols.index(data_write.column[j])] = data_write.new_val[j]
                                newtable[i] = tuple(new_tuple)
                        
                        affected_rows += 1
                        
                    # Serialize the current block + new item to check size
                    temp_block = newtable[start_idx:]
                    serialized_block = pickle.dumps(temp_block)
                    serialized_size = len(serialized_block)

                    if serialized_size > StorageEngine.BLOCK_SIZE:
                        temp_block = newtable[start_idx:i]
                        self._set_block("data.dat", block_num, temp_block)
                        free_num = self._get_next_block("data.dat", block_num)
                        if (free_num == -1):
                            free_num = self._get_free_block("data.dat")
                            self._allocate_block("data.dat", free_num, block_num)
                        block_num = free_num
                        start_idx = i
                        new_blocks += 1

                    # if ("column_index" in self.metadata[data_write.table].keys()):
                    #     self._update_index(data_write.table, self.metadata[data_write.table]["column_index"].keys(), block_num, i, db[i], newtable[i])
                except:
                    print("Wrong operators")
                    return 0           
            self._set_block("data.dat", block_num, newtable[start_idx:])
            self._update_stats(data_write.table, 0, new_blocks)
            serialized_data = self._read_block("data.dat", 2)
            deserialized_data = pickle.loads(serialized_data)
            print(deserialized_data)
        return affected_rows
    
    def delete_block(self, data_deletion: DataDeletion) -> int:
        """
        Proses menghapus data record yang memenuhi kondisi pada conditions
        """
        table_name = data_deletion._get_table_name()
        current_block = self.metadata[table_name]["start_block"]
        deleted_count = 0
        while(True):
            rows = self._get_block(self.path_data, current_block)
            fullfilled_conditions = [index for index, row in enumerate(rows) if self._evaluate(table_name, data_deletion._get_conditions(), row)]
            for i in fullfilled_conditions:
                deleted_count+=1
                rows[i] = rows[len(rows)-1]
                rows.pop()
            
            self._set_block(self.path_data, current_block, rows)
            
            next_block = self._get_next_block(self.path_data, current_block)
            if(next_block == -1):
                break
        
        if("column_index" in self.metadata[table_name]):
            for col_index in self.metadata[table_name]["column_index"]:
                self.set_index(table_name, col_index, "hash")
            


        return deleted_count


    def set_index(self, table: str, column_name: str, index_type: str = "hash"):
        if table not in self.metadata:
            raise ValueError(f"Table '{table}' does not exist in metadata.")

        table_metadata = self.metadata[table]
        column_idx = next((i for i, col in enumerate(table_metadata['columns']) if col[0] == column_name), None)

        if column_idx is None:
            raise ValueError(f"Column '{column_name}' does not exist in table '{table}'.")

        # Check if the column already has an index
        if 'column_index' in table_metadata and column_name in table_metadata['column_index']:
            print(f"Index already exists for column '{column_name}' in table '{table}'.")
            return

        # Add index information to metadata
        if 'column_index' not in table_metadata:
            table_metadata['column_index'] = {}
        table_metadata['column_index'][column_name] = index_type

        self._set_block(self.path_data, 1, table_metadata)
        self.metadata[table] = table_metadata

        # Create the index
        index_filename = self.__get_index_file_name(table, column_name)

        self._initialize_file(index_filename)

        current_block = table_metadata['start_block']
        column_data = []

        while current_block != -1:
            block_data = self._get_block(self.path_data, current_block)
            for row_index, row in enumerate(block_data):
                column_data.append((current_block, row_index, row[column_idx]))
            current_block = self._get_next_block(self.path_data, current_block)
        
        hash_bucket_blocks = self._create_index_buckets(column_data)

        print(hash_bucket_blocks)
        for key, bucket in hash_bucket_blocks.items():
            previous_block = None
        
            if bucket:
                for block in bucket:
                    self._allocate_block(index_filename, key + 1, previous_block if previous_block else None)
                    
                    self._set_block(index_filename, key + 1, block)
                    
                    previous_block = key + 1

        return
        
    def get_stats(self, table: str):
        # statistics disimpen langsung di dalem metadata
        if ((table + "_stats") in self.metadata.keys()):
            return self.metadata[table+"_stats"]

        else:
            type_sizes = {
            'int': 4,
            'float': 4,
            'char': 1,
            'varchar': lambda n: n
            }
            tabledata = self._get_block("StorageManager/data.dat", self.metadata[table]["start_block"])
            n_r = self.metadata[table]["row_count"]
            b_r = 1
            cur_block = self.metadata[table]["start_block"]
            next_block = self._get_next_block("StorageManager/data.dat", cur_block)
            while(next_block != -1):
                  b_r +=1
                  cur_block = next_block
                  next_block = self._get_next_block("StorageManager/data.dat", cur_block)

            total_length = 0
            for row in tabledata:
                for col, value in zip(self.metadata[table]["columns"], row):
                    col_name, col_type, col_info = col
                    if col_type.startswith('varchar'):
                        max_length = int(col_type.split('(')[1].strip(')'))
                        total_length += type_sizes['varchar'](len(value) if isinstance(value, str) else max_length)
                    elif col_type in type_sizes:
                        total_length += type_sizes[col_type]
            l_r = total_length // n_r
            f_r = n_r // b_r
            column_distinct_vals = {column[0]: set() for column in self.metadata[table]["columns"]}

            for row in tabledata:
                for i, column in enumerate(self.metadata[table]["columns"]):
                    column_name = column[0]
                    value = row[i]
                    if value is not None:
                        column_distinct_vals[column_name].add(value)
            V_a_r = {column: len(values) for column, values in column_distinct_vals.items()}
            self.metadata[table+"_stats"] = Statistic(n_r, b_r, l_r, f_r, V_a_r)

            return Statistic(n_r, b_r, l_r, f_r, V_a_r)

    def _update_stats(self, table: str, added_rows: int, added_blocks: int):
        type_sizes = {
            'int': 4,
            'float': 4,
            'char': 1,
            'varchar': lambda n: n
        }
        self.metadata[table]["row_count"] += added_rows
        tabledata = self._get_block("StorageManager/data.dat", self.metadata[table]["start_block"])
        n_r = self.metadata[table]["row_count"]
        old_b_r = self.metadata[table +"_stats"].b_r
        b_r = old_b_r + added_blocks
        total_length = 0
        for row in tabledata:
            for col, value in zip(self.metadata[table]["columns"], row):
                col_name, col_type, col_info = col
                if col_type.startswith('varchar'):
                    max_length = int(col_type.split('(')[1].strip(')'))
                    total_length += type_sizes['varchar'](len(value) if isinstance(value, str) else max_length)
                elif col_type in type_sizes:
                    total_length += type_sizes[col_type]
        l_r = total_length // n_r
        f_r = n_r // b_r


    def _initialize_file(self, file_name):
        with open(file_name, 'wb') as file:
            file.truncate(0)

        self._write_block(file_name, 0, b'\xFF\xFF\xFF\xFF'+ b'\x00\x00\x00\x00' * (StorageEngine.ALLOCATION_TABLE_SIZE - 1))

    def _get_block(self, file_name:str, block_number):
        """
        Membaca block dari buffer bila ada, jika tidak akan _read_block()
        """
        # mekanisme read block dari file
        serialized_data = self._read_block(file_name, block_number)
        if not serialized_data:
            return []

        deserialized_data = pickle.loads(serialized_data)
        
        return deserialized_data

    def _set_block(self, file_name: str, block_number, data):
        """
        Mengupdate nilai suatu block. Harus include logic interaksi ke buffer di dalam sini
        """
        return self._write_block(file_name, block_number, pickle.dumps(data))

    def _read_block(self, file_name: str, block_number):
        """
        Membaca file database diFILE_PATHsecara per block. Block 0 itu buat metadata jadi gaperlu dibaca kalo mau cari data doang
        """
        with open(file_name, "rb") as file:
            file.seek(block_number*StorageEngine.BLOCK_SIZE)
            data = file.read(StorageEngine.BLOCK_SIZE)
            return data
        
    def _write_block(self, file_name: str, block_number, data):
        """
        Menulis satu block ke file database diFILE_PATH Datanya gaperlu sepanjang satu block soalnya bakal dicek disini
        """
        with open(file_name, "r+b") as file:
            overflow = False
            current_size = file.seek(0,2)
            write_start_point = block_number * StorageEngine.BLOCK_SIZE
            if (current_size < write_start_point):
                padding = b'\x00' * (write_start_point - current_size)
                file.write(padding)
            file.seek(block_number*StorageEngine.BLOCK_SIZE)
            if (len(data) > StorageEngine.BLOCK_SIZE): # kalo kelebihan dipotong...?
                data = data[:StorageEngine.BLOCK_SIZE]
                overflow = True
            elif len(data) < StorageEngine.BLOCK_SIZE: # kalo kurang di-pad
                data = data.ljust(StorageEngine.BLOCK_SIZE, b'\x00') 
            data = file.write(data)
            if (overflow):
                next_block = self._get_free_block(file_name)
                self._allocate_block(file_name, next_block, block_number)
                self._write_block(file_name, next_block, data[StorageEngine.BLOCK_SIZE:])
            file.flush() 
            os.fsync(file.fileno()) # biar atomic(?)
            file.close()
            return data

    def _get_free_block(self, file_name: str):
        """ Finds the first free block in the FAT table (block 0). """
        fat_block = self._read_block(file_name, 0)

        # block 1 and 1 is reserved. Skipped.
        for i in range(StorageEngine.BLOCK_SIZE // 4):
            if fat_block[i * 4:i * 4 + 4] == b'\x00\x00\x00\x00':
                return i
        return None

    def _allocate_block(self, file_name: str, current_block: int,  prev_block: int = None):
        """ Allocates a free block and returns its block number.
            If prev_block is provided, updates its entry in the FAT table. """
        
        allocation_block = self._read_block(file_name, 0)
        allocation_block = allocation_block[:current_block * 4] + b'\xFF\xFF\xFF\xFF' + allocation_block[(current_block + 1) * 4:]

        if prev_block is not None:
            # Update the previous block to point to this new block
            allocation_block = allocation_block[:prev_block * 4] + (current_block).to_bytes(4, 'little') + allocation_block[(prev_block + 1) * 4:]
        
        self._write_block(file_name, 0, allocation_block)
        
        return

    def _get_next_block(self, file_name:str, current_number_block: int):
        """
        Untuk mendapatkan number of next block, kalau tidak ada maka return -1
        """
        allocation_block = self._read_block(file_name,0)
        start_idx = current_number_block * 4
        end_idx = start_idx + 4
        if start_idx + 4 > len(allocation_block):
            return -1
        block_bytes = allocation_block[start_idx:end_idx]
        if block_bytes != b'\xff\xff\xff\xff' and block_bytes != b'\x00\x00\x00\x00':
            next_block = int.from_bytes(block_bytes, byteorder='little')
            if next_block > 0:  # Valid block number
                return next_block
        return -1

    def _column_interpreter(self, table_name: str) -> Dict[str, int]:
        """
        Untuk mendapatkan map yang berisi, keys: column dan value: indeks kolom
        """
        columns = {el[0]:index for(index,el) in enumerate (self.metadata[table_name]["columns"])}
        return columns

    def _get_all_table_rows(self, file_name: str, table_name: str):
        """
        Mendapatkan seluruh row yang ada pada tabel
        """
        start_block = self.metadata[table_name]["start_block"]
        rows = self._get_block(file_name, start_block)
        if not isinstance(rows, list):
            rows = []
            
        current_block = start_block
        next_block = self._get_next_block(file_name, current_block)
        visited_blocks = {current_block}  # Prevent infinite loops
        
        while next_block != -1 and next_block not in visited_blocks:
            visited_blocks.add(next_block)
            block_rows = self._get_block(file_name, next_block)
            if isinstance(block_rows, list):
                rows.extend(block_rows)  # Use extend instead of append
            current_block = next_block
            next_block = self._get_next_block(file_name, current_block)
            
        return rows
        
    def __get_index_file_name(self, table_name, column_name):
        return f"StorageManager/{table_name}-index-{column_name}.dat"

    def _create_index_buckets(self, column_data):
        hash_buckets = {i: [] for i in range(StorageEngine.NUM_BUCKETS)}

        for block, row_index, value in column_data:
            hash_key = self._hash(value) % StorageEngine.NUM_BUCKETS
            hash_buckets[hash_key].append((value, block, row_index))
            
        blocks_dict = {}
        for key, bucket in hash_buckets.items():
            bucket_blocks = []
            current_block = []

            for item in bucket:
                # Serialize the current block + new item to check size
                temp_block = current_block + [item]
                serialized_block = pickle.dumps(temp_block)
                serialized_size = len(serialized_block)

                if serialized_size <= StorageEngine.BLOCK_SIZE:
                    # Add the item to the current block
                    current_block.append(item)
                else:
                    # Save the current block and start a new one
                    if current_block:
                        bucket_blocks.append(current_block)
                    current_block = [item]

            # Add the last block (if not empty)
            if current_block:
                bucket_blocks.append(current_block)

            # Add the bucket's blocks to the result dictionary
            blocks_dict[key] = bucket_blocks

        return blocks_dict

    def _insert_index(self, table_name: str, column_name: str, block_num: int, row_idx: int, value):
        """
        Insert one row to the index
        """
        file_name = self.__get_index_file_name(table_name, column_name)

        bucket = self._hash(value)
        current_block = bucket + 1

        new_entry = (value, block_num, row_idx)

        while current_block != -1:
            rows = self._get_block(file_name, current_block)

            # Check if the current block has enough space
            temp_rows = rows + [new_entry]
            if len(pickle.dumps(temp_rows)) <= StorageEngine.BLOCK_SIZE:
                # if has enough space
                rows.append(new_entry)
                self._set_block(file_name, current_block, rows)
                return

            next_block = self._get_next_block(file_name, current_block)
            if next_block == -1:
                break
            current_block = next_block

        # If no suitable block was found, allocate a new block
        new_block = self._get_free_block(file_name)
        self._allocate_block(file_name, new_block, current_block)
        self._set_block(file_name, new_block, [new_entry])
    
    def _get_rows_using_index(self, table_name: str, column_name: str, conditions: List[Condition]):
        """
        This conditions input must only contain Condition object that have the same column as the specified column_name
        Returns: the row pairs that satisfy the conditions
        """
        file_name = self.__get_index_file_name(table_name, column_name)

        rows_block_num_and_row_idx = {}

        current_block = 1 
        while (current_block != -1):
            rows = self._get_block(file_name, current_block)

            for row in rows:
                if self._evaluate(table_name, conditions, row):
                    block_num = row[1]
                    row_idx = row[2]
                    if block_num not in rows_block_num_and_row_idx:
                        rows_block_num_and_row_idx[block_num] = []
                    rows_block_num_and_row_idx[block_num].append(row_idx)

            current_block = self._get_next_block(file_name, current_block)

        results = []
        for block_num, row_indices in rows_block_num_and_row_idx.items():
            block_rows = self._get_block(self.path_data, block_num)
            for row_idx in row_indices:
                results.append(block_rows[row_idx])

        return results


    def _search_index(self, table_name: str, column_name: str, value):
        file_name = self.__get_index_file_name(table_name, column_name)

        bucket = self._hash(value)
        next_block = bucket + 1

        result = []
        while (next_block != -1):
            current_block = next_block
            rows = self._get_block(file_name, current_block)

            for row in rows:
                if (row[0] == value):
                    result += self._get_block(self.path_data, row[1])[row[2]]
                
            next_block = self._get_next_block(file_name, current_block)

        return result
    
    def _update_index(self, table_name: str, column_name: str, block_num: int, row_idx: int, old_value, new_value):
        self._delete_index(table_name, column_name, block_num, row_idx, old_value)
        self._insert_index(table_name, column_name, block_num, row_idx, new_value)

    def _delete_index(self, table_name: str, column_name: str, block_num: int, row_idx: int, value):
        file_name = self.__get_index_file_name(table_name, column_name)

        old_bucket = self._hash(value)
        next_block = old_bucket + 1

        while next_block != -1:
            current_block = next_block
            rows = self._get_block(file_name, current_block)

            for i, row in enumerate(rows):
                b, r = row[1], row[2]

                if (b == block_num and r == row_idx):
                    rows.pop(i)

                    self._set_block(file_name, current_block, rows)

                    return
                
            next_block = self._get_next_block(file_name, current_block)        

    def _hash(self, key):
        key_str = str(key)
        hash_object = hashlib.sha256(key_str.encode('utf-8'))
        hash_value = int(hash_object.hexdigest(), 16)

        # Map the hash value to a bucket
        return hash_value % StorageEngine.NUM_BUCKETS
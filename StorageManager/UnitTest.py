import json
import os
import unittest
from classes import StorageEngine, DataRetrieval, DataWrite, Condition, DataDeletion
import pickle

metadata = {
    'student': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['fullname', 'varchar(50)', 'none'], 
            ['gpa', 'float', 'none']
        ],
        'column_index': {
            'student_id': 'hash'
        },
        'start_block': None,
        'row_count': 3
    },
    'course': {
        'columns': [
            ['course_id', 'int', 'PK'], 
            ['year', 'int', 'none'],
            ['coursename', 'varchar(50)', 'none'], 
            ['description', 'varchar(500)', 'none']
        ],
        'start_block': None,
        'row_count': 3
    },
    'attends': {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['course_id', 'int', 'PK']
        ],
        'start_block': None ,
        'row_count': 7
    }
}

data = {
    'student': [
        (1, 'Hiyori Tomoe', 3.5),
        (2, 'Natsume Sakasaki', 3.9),
        (3, 'Daikichi', 2.0)
    ],
    'course': [
        (1, 2024, 'Kalkulus 1A', 'lorem ipsum'),
        (2, 2020, 'Dasar Ilmu Sihir 2', 'dolor sit amet'),
        (3, 2021, 'Sistem Basis Data', 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa')
    ],
    'attends': [
        (1, 3),
        (2, 2),
        (3, 1),
        (2, 1),
        (1, 1),
        (1, 2),
        (3, 3)
    ]
}

tc1 = """{
    "course_id": 1,
    "coursename": "Kalkulus 1A",
    "year": 2024
}
{
    "course_id": 2,
    "coursename": "Dasar Ilmu Sihir 2",
    "year": 2020
}
{
    "course_id": 3,
    "coursename": "Sistem Basis Data",
    "year": 2021
}"""

tc2="""{
    "course_id": 1,
    "coursename": "Kalkulus 1A",
    "year": 2024
}
{
    "course_id": 3,
    "coursename": "Sistem Basis Data",
    "year": 2021
}"""

class TestStorageManager(unittest.TestCase):
    def setUp(self):
        self.file_path = "StorageManager/data.dat"
        self.engine =  StorageEngine(self.file_path)

    def test_1_seed(self):
        """Seeding proccess..."""
        if os.path.exists(self.file_path):
            print(f"File '{self.file_path}' ditemukan.")
            with open(self.file_path, 'wb') as file:
                file.truncate(0)
        else:
            print(f"File '{self.file_path}' tidak ditemukan. Membuat file baru.")
            with open(self.file_path, "w") as file:
                print(f"File '{self.file_path}' telah dibuat.")
        
        self.engine._initialize_file(self.file_path)

        # allocate for metadata
        start_block = self.engine._allocate_block(self.file_path, 1)
        
        # Allocate and write data for each table
        for table_name, rows in data.items():
            serialized_table = pickle.dumps(rows)
            block_num = self.engine._get_free_block(self.file_path)
            self.engine._allocate_block(self.file_path, block_num)
            self.engine._write_block(self.file_path, block_num, serialized_table)
            
            metadata[table_name]['start_block'] = block_num
            print(f"Table '{table_name}' written to block {metadata[table_name]['start_block']}.")

        # Write updated metadata to block 1
        serialized_metadata = pickle.dumps(metadata)
        print(metadata)
        self.engine._write_block(self.file_path, 1, serialized_metadata)

        print("\nReading and printing data from blocks:")
        for table_name, table_metadata in metadata.items():
            start_block = table_metadata.get('start_block')
            if start_block is not None:
                serialized_data = self.engine._read_block(self.file_path, start_block)
                deserialized_data = pickle.loads(serialized_data)
                json_output = json.dumps(deserialized_data, indent=4)

                print(f"\nData for table '{table_name}' from block {start_block}:")
                print(json_output)
            else:
                print(f"Table '{table_name}' does not have a start block.")        

    def test_2_write_block(self):
        """write block proccess..."""
        cond = Condition("course_id", "=", 3)
        dw = DataWrite('course', ['course_id', 'year', 'coursename', 'description'], [cond], [16, 2024, 'Test4', 'loremipsumdolotsitamer'])
        a_rows = self.engine.write_block(dw)
        serialized_data = self.engine._read_block(self.file_path, 3)
        deserialized_data = pickle.loads(serialized_data)
        print(deserialized_data)
        self.assertEqual(a_rows,1)

    def test_3_read_block(self):
        """read block proccess..."""
        # dr = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[Condition("year", "<", 2021), Condition("course_id", ">", 0)])
        dr = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[])
        db = self.engine.read_block(dr)
        res = ""
        for index, el in enumerate (db):
            json_output = json.dumps(el.data, indent=4)
            res += (json_output)
            print(res)
            if(index!=len(db)-1):
                res += "\n"
        self.assertEqual(res, tc1)

    def test_4_delete_block(self):
        """delete block proccess..."""
        dd = DataDeletion('course', [Condition("year", "<", 2021)])
        self.assertEqual(self.engine.delete_block(dd), 1)
        dv = DataRetrieval(['course'], ['course_id', 'coursename', 'year'],[])
        db = self.engine.read_block(dv)
        res = ""
        for index, el in enumerate (db):
            json_output = json.dumps(el.data, indent=4)
            res += (json_output)
            if(index!=len(db)-1):
                res += "\n"
        self.assertEqual(res, tc2)
        

    def test_5_set_index(self):
        ...
    def test_6_get_stats(self):
        ...

if __name__ == "__main__":
    unittest.main()

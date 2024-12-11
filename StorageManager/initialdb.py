db = {
    'student' : {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['fullname', 'varchar(50)', 'none'], 
            ['gpa', 'float', 'none'] 
        ],
        'rows' : [
            {'student_id': 1, 'fullname': 'Hiyori Tomoe', 'gpa': 3.5},
            {'student_id': 2, 'fullname': 'Natsume Sakasaki', 'gpa': 3.9},
            {'student_id': 3, 'fullname': 'Daikichi', 'gpa': float(2)}
        ]
    },
    'course' : {
        'columns': [
            ['course_id', 'int', 'PK'], 
            ['year', 'int', 'none'],
            ['coursename', 'varchar(50)', 'none'], 
            ['description', 'varchar(500)', 'none'] 
        ],
        'rows' : [
            {'course_id': 1, 'year': 2024, 'coursename': 'Kalkulus 1A', 'description': 'lorem ipsum'},
            {'course_id': 2, 'year': 2020,'coursename': 'Dasar Ilmu Sihir 2', 'description': 'dolor sit amet'},
            {'course_id': 3, 'year': 2021,'coursename': 'Sistem Basis Data', 'description': 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'}
        ]
    },
    'attends' : {
        'columns': [
            ['student_id', 'int', 'PK'], 
            ['course_id', 'int', 'PK'], 
        ],
        'rows' : [
            {'student_id': 1, 'course_id': 3},
            {'student_id': 2, 'course_id': 2},
            {'student_id': 3, 'course_id': 1},
            {'student_id': 2, 'course_id': 1},
            {'student_id': 1, 'course_id': 1},
            {'student_id': 1, 'course_id': 2},
            {'student_id': 3, 'course_id': 3},
        ]
    }
}
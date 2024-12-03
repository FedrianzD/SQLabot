def deserialize(db):
    res = ""
    for key in db:
        res += f"TABLE {key}\n"
        for col in db[key]["columns"]:
            res += f"COLUMN {key} {col[0]} {col[1]} {col[2]}\n"
        for row in db[key]["rows"]:
            res += f"{key}"
            for val in list(row.values()):
                res += f";{val}"
            res += "\n"
    return(res)

def serialize(data):
    db = {}
    for line in data.split('\n'):
        parsed = line.split()
        if (len(parsed) > 0):
            if (parsed[0] == "TABLE"):
                db[parsed[1]] = {"columns": [], "rows": []}
            elif (parsed[0] == "COLUMN"):
                db[parsed[1]]["columns"].append([parsed[2], parsed[3], parsed[4]])
            else:
                parsed = line.split(';')
                row = {}
                for i in range(1,len(parsed)):
                    col = db[parsed[0]]["columns"][i-1][0]
                    valtype = db[parsed[0]]["columns"][i-1][1][:7]
                    if (valtype == "int"):
                        value = int(parsed[i])
                    elif (valtype == "float"):
                        value = float(parsed[i])
                    else:
                        value = parsed[i]
                    row[col] = value
                db[parsed[0]]["rows"].append(row)
    return(db)

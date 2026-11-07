import json
import sqlite3

def prepare_gold_results():
    with open("eval/questions.json") as file:
        questions = json.load(file)

    conn = sqlite3.connect("data/original/Chinook.sqlite")
    gold_results = {}
    for question in questions:
        if question["gold_sql"] is None:
            continue

        cursor = conn.execute(question["gold_sql"])
        column_names = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        num_rows = len(rows)

        gold_results[question["id"]] = {
            "column_names": column_names,
            "rows": rows,
            "num_rows": num_rows,
        }

    with open("eval/gold_results.json", "w") as file:
        json.dump(gold_results, file)


if __name__ == "__main__":
    prepare_gold_results()
import config
from psycopg2.extras import RealDictCursor


def one_row(sql, params):
    conn = config.connect(cursor_factory=RealDictCursor)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def all_rows(sql, params):
    conn = config.connect(cursor_factory=RealDictCursor)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def insert(sql, params):
    conn = config.connect(cursor_factory=RealDictCursor)
    cur = conn.cursor()
    cur.execute(sql, params)
    new_id = cur.fetchone()["id"]
    conn.commit()
    conn.close()
    return new_id


def find_user_by_name(name):
    return one_row("SELECT * FROM users WHERE name = %s", (name,))


def find_user_by_id(user_id):
    return one_row("SELECT * FROM users WHERE id = %s", (user_id,))


def create_user(name, password_hash):
    sql = "INSERT INTO users (name, password_hash) VALUES (%s, %s) RETURNING id"
    return insert(sql, (name, password_hash))


def create_category(name, user_id):
    sql = "INSERT INTO categories (name, user_id) VALUES (%s, %s) RETURNING id"
    return insert(sql, (name, user_id))


def get_categories_by_user(user_id):
    sql = "SELECT id, name FROM categories WHERE user_id = %s ORDER BY name"
    return all_rows(sql, (user_id,))


def category_belongs_to_user(category_id, user_id):
    sql = "SELECT id FROM categories WHERE id = %s AND user_id = %s"
    row = one_row(sql, (category_id, user_id))
    return row is not None


def create_operation(date, sum_rub, user_id, type_operation, category_id):
    sql = (
        "INSERT INTO operations (date, sum, user_id, type_operation, category_id) "
        "VALUES (%s, %s, %s, %s, %s) RETURNING id"
    )
    params = (date, sum_rub, user_id, type_operation, category_id)
    return insert(sql, params)


def get_operations_by_user(user_id):
    sql = (
        "SELECT id, date, sum, type_operation FROM operations "
        "WHERE user_id = %s ORDER BY date DESC, id DESC"
    )
    return all_rows(sql, (user_id,))

from database import get_connection
from werkzeug.security import check_password_hash


def verify_login(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    )

    user = cursor.fetchone()
    conn.close()

    if user and check_password_hash(user[2], password):
        return {
            "user_id": user[0],
            "username": user[1],
            "role": user[3]
        }

    return None

import sqlite3, os
p = r'C:\Users\Md. Robin Hossain\Downloads\ecommerce_chatbot\ecommerce_chatbot\db.sqlite3'
print('path', p)
print('exists=', os.path.exists(p))
try:
    conn = sqlite3.connect(p)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cur.fetchall()
    print('tables=', tables)
    conn.close()
except Exception as e:
    print('error:', e)

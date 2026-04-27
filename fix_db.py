# fix_db.py
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import sqlite3

basedir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(basedir, 'supermarket.db')

print("数据库路径:", db_path)
print("数据库存在:", os.path.exists(db_path))

# 直接使用sqlite3连接
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 检查product表的字段
cursor.execute("PRAGMA table_info(product)")
columns = cursor.fetchall()
print("\nproduct表当前字段:")
for col in columns:
    print(f"  {col[1]}: {col[2]}")

# 检查是否有stock_alert_threshold字段
has_alert = any(col[1] == 'stock_alert_threshold' for col in columns)
print(f"\n是否有stock_alert_threshold字段: {has_alert}")

if not has_alert:
    print("\n正在添加stock_alert_threshold字段...")
    try:
        cursor.execute("ALTER TABLE product ADD COLUMN stock_alert_threshold INTEGER DEFAULT 10")
        conn.commit()
        print("添加成功!")
    except Exception as e:
        print(f"添加失败: {e}")

# 再次检查
cursor.execute("PRAGMA table_info(product)")
columns = cursor.fetchall()
print("\nproduct表更新后的字段:")
for col in columns:
    print(f"  {col[1]}: {col[2]}")

conn.close()
print("\n数据库修复完成!")

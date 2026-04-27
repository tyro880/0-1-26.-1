# migrate_db.py
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import sqlite3

basedir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(basedir, 'supermarket.db')

print("=" * 60)
print("数据库迁移脚本")
print("=" * 60)

# 直接使用sqlite3连接
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. 检查并添加stock_alert_threshold字段
print("\n[1] 检查product表字段...")
cursor.execute("PRAGMA table_info(product)")
columns = cursor.fetchall()
col_names = [col[1] for col in columns]

print(f"   当前字段: {col_names}")

if 'stock_alert_threshold' not in col_names:
    print("   正在添加 stock_alert_threshold 字段...")
    cursor.execute("ALTER TABLE product ADD COLUMN stock_alert_threshold INTEGER DEFAULT 10")
    conn.commit()
    print("   ✅ 添加成功!")
else:
    print("   ✅ stock_alert_threshold 字段已存在")

# 2. 检查并创建新表
print("\n[2] 检查并创建新表...")

# 获取所有表名
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"   当前表: {tables}")

# 创建stock_history表
if 'stock_history' not in tables:
    print("   正在创建 stock_history 表...")
    cursor.execute("""
        CREATE TABLE stock_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            change_type VARCHAR(20) NOT NULL,
            reference_id INTEGER,
            supplier VARCHAR(100),
            remark VARCHAR(200),
            created_at DATETIME,
            FOREIGN KEY (product_id) REFERENCES product (id)
        )
    """)
    conn.commit()
    print("   ✅ stock_history 表创建成功!")
else:
    print("   ✅ stock_history 表已存在")

# 创建purchase_order表
if 'purchase_order' not in tables:
    print("   正在创建 purchase_order 表...")
    cursor.execute("""
        CREATE TABLE purchase_order (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_no VARCHAR(20) NOT NULL UNIQUE,
            supplier VARCHAR(100) NOT NULL,
            total_quantity INTEGER DEFAULT 0,
            created_at DATETIME
        )
    """)
    conn.commit()
    print("   ✅ purchase_order 表创建成功!")
else:
    print("   ✅ purchase_order 表已存在")

# 创建purchase_item表
if 'purchase_item' not in tables:
    print("   正在创建 purchase_item 表...")
    cursor.execute("""
        CREATE TABLE purchase_item (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            purchase_order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            cost_price FLOAT NOT NULL,
            FOREIGN KEY (purchase_order_id) REFERENCES purchase_order (id),
            FOREIGN KEY (product_id) REFERENCES product (id)
        )
    """)
    conn.commit()
    print("   ✅ purchase_item 表创建成功!")
else:
    print("   ✅ purchase_item 表已存在")

# 3. 验证所有表
print("\n[3] 验证数据库结构...")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"   所有表: {tables}")

# 4. 更新现有产品的stock_alert_threshold为默认值10
print("\n[4] 更新现有产品的库存预警阈值...")
cursor.execute("UPDATE product SET stock_alert_threshold = 10 WHERE stock_alert_threshold IS NULL")
conn.commit()
print(f"   ✅ 已更新 {cursor.rowcount} 条记录")

conn.close()

print("\n" + "=" * 60)
print("数据库迁移完成!")
print("=" * 60)

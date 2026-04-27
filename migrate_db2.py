# migrate_db2.py
import sys
import os
import sqlite3

basedir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(basedir, 'supermarket.db')

print("=" * 60)
print("Database Migration Script")
print("=" * 60)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. Check product table
print("\n[1] Checking product table columns...")
cursor.execute("PRAGMA table_info(product)")
columns = cursor.fetchall()
col_names = [col[1] for col in columns]
print(f"   Current columns: {col_names}")

# Check if stock_alert_threshold exists
if 'stock_alert_threshold' not in col_names:
    print("   Adding stock_alert_threshold column...")
    cursor.execute("ALTER TABLE product ADD COLUMN stock_alert_threshold INTEGER DEFAULT 10")
    conn.commit()
    print("   Done!")
else:
    print("   stock_alert_threshold column already exists")

# 2. Check and create new tables
print("\n[2] Checking and creating new tables...")

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"   Current tables: {tables}")

# Create stock_history
if 'stock_history' not in tables:
    print("   Creating stock_history table...")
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
    print("   Done!")
else:
    print("   stock_history table already exists")

# Create purchase_order
if 'purchase_order' not in tables:
    print("   Creating purchase_order table...")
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
    print("   Done!")
else:
    print("   purchase_order table already exists")

# Create purchase_item
if 'purchase_item' not in tables:
    print("   Creating purchase_item table...")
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
    print("   Done!")
else:
    print("   purchase_item table already exists")

# 3. Update existing products
print("\n[3] Updating stock_alert_threshold for existing products...")
cursor.execute("UPDATE product SET stock_alert_threshold = 10 WHERE stock_alert_threshold IS NULL")
conn.commit()
print(f"   Updated {cursor.rowcount} records")

# 4. Verify
print("\n[4] Verifying database structure...")
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print(f"   All tables: {tables}")

cursor.execute("PRAGMA table_info(product)")
columns = cursor.fetchall()
col_names = [col[1] for col in columns]
print(f"   product columns: {col_names}")

conn.close()

print("\n" + "=" * 60)
print("Database migration completed!")
print("=" * 60)

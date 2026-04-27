# test_server.py
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

basedir = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'supermarket.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

print("数据库路径:", os.path.join(basedir, 'supermarket.db'))
print("数据库存在:", os.path.exists(os.path.join(basedir, 'supermarket.db')))

with app.app_context():
    inspector = db.inspect(db.engine)
    tables = inspector.get_table_names()
    print('\n数据库表:', tables)
    
    if 'product' in tables:
        columns = [col['name'] for col in inspector.get_columns('product')]
        print('product表字段:', columns)

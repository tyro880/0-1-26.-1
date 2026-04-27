from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# 创建Flask应用
app = Flask(__name__)
app.secret_key = 'supermarket_secret_key_2024'

# 配置数据库 - 使用SQLite
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'supermarket.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ==================== 数据库模型定义 ====================

class Category(db.Model):
    """商品分类表"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    products = db.relationship('Product', backref='category_obj', lazy=True)


class Product(db.Model):
    """商品表"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    barcode = db.Column(db.String(50), unique=True)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=True)  # 关联供应商
    cost_price = db.Column(db.Float, nullable=False)  # 进价
    sale_price = db.Column(db.Float, nullable=False)  # 售价
    member_price = db.Column(db.Float, nullable=True)  # 会员价（可为空，为空时用售价）
    stock = db.Column(db.Integer, default=0)           # 库存
    stock_alert_threshold = db.Column(db.Integer, default=10)  # 库存预警值，默认10件
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    stock_history = db.relationship('StockHistory', backref='product', lazy=True)
    supplier = db.relationship('Supplier', backref='products', lazy=True)  # 关联供应商关系

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'barcode': self.barcode,
            'category': self.category_obj.name if self.category_obj else '',
            'cost_price': self.cost_price,
            'sale_price': self.sale_price,
            'member_price': self.member_price,
            'stock': self.stock,
            'stock_alert_threshold': self.stock_alert_threshold
        }
    
    def get_member_price(self):
        """获取会员价，如果没有设置会员价则返回售价"""
        return self.member_price if self.member_price and self.member_price > 0 else self.sale_price
    
    def is_low_stock(self):
        """检查是否库存不足（低于预警值）"""
        return self.stock < self.stock_alert_threshold


class StockHistory(db.Model):
    """库存变动记录表"""
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)  # 变动数量（正数为增加，负数为减少）
    change_type = db.Column(db.String(20), nullable=False)  # 类型：sale（销售出库）、purchase（采购入库）、adjust（库存调整）
    reference_id = db.Column(db.Integer, nullable=True)  # 关联ID（订单ID或采购单ID）
    supplier = db.Column(db.String(100), nullable=True)  # 供应商（采购入库时记录）
    remark = db.Column(db.String(200), nullable=True)  # 备注
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else '',
            'quantity': self.quantity,
            'change_type': self.change_type,
            'change_type_name': '销售出库' if self.change_type == 'sale' else '采购入库' if self.change_type == 'purchase' else '库存调整',
            'supplier': self.supplier,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }


class Supplier(db.Model):
    """供应商表"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)  # 供应商名称
    contact_person = db.Column(db.String(50), nullable=True)  # 联系人
    phone = db.Column(db.String(20), nullable=True)  # 联系电话
    address = db.Column(db.String(200), nullable=True)  # 地址
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    purchase_orders = db.relationship('PurchaseOrder', backref='supplier_ref', lazy=True)


class PurchaseOrder(db.Model):
    """采购单表"""
    id = db.Column(db.Integer, primary_key=True)
    purchase_no = db.Column(db.String(20), unique=True, nullable=False)
    supplier = db.Column(db.String(100), nullable=False)  # 供应商名称（始终有值，用于显示和记录）
    supplier_id = db.Column(db.Integer, db.ForeignKey('supplier.id'), nullable=True)  # 关联供应商ID（可选，用于关联已注册的供应商）
    total_quantity = db.Column(db.Integer, default=0)  # 总数量
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    items = db.relationship('PurchaseItem', backref='purchase_order', lazy=True)


class PurchaseItem(db.Model):
    """采购单明细表"""
    id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(db.Integer, db.ForeignKey('purchase_order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)  # 采购数量
    cost_price = db.Column(db.Float, nullable=False)  # 采购时的进价
    
    product_ref = db.relationship('Product', backref='purchase_items', lazy=True)


class Member(db.Model):
    """会员表"""
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(11), unique=True, nullable=False)  # 手机号（11位）
    name = db.Column(db.String(50), nullable=False)                  # 姓名
    points = db.Column(db.Integer, default=0)                        # 积分余额
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    orders = db.relationship('Order', backref='member', lazy=True)
    points_history = db.relationship('PointsHistory', backref='member', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'phone': self.phone,
            'name': self.name,
            'points': self.points,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }


class PointsHistory(db.Model):
    """积分变动记录表"""
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=True)  # 关联的订单
    points_change = db.Column(db.Integer, nullable=False)  # 积分数值（正数为增加，负数为减少）
    points_type = db.Column(db.String(20), nullable=False)  # 类型：earn（获得）、use（使用）
    description = db.Column(db.String(200), nullable=True)   # 描述
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    """订单主表"""
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(20), unique=True, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)  # 总金额（原价）
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=True)  # 关联会员
    is_member_order = db.Column(db.Boolean, default=False)  # 是否会员订单
    member_price_total = db.Column(db.Float, nullable=True)  # 会员价总金额
    points_earned = db.Column(db.Integer, default=0)  # 获得的积分
    points_used = db.Column(db.Integer, default=0)  # 使用的积分
    discount_amount = db.Column(db.Float, default=0)  # 积分抵扣金额
    paid_amount = db.Column(db.Float, nullable=False, default=0)  # 实付金额
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True)
    points_history = db.relationship('PointsHistory', backref='order', lazy=True)


class OrderItem(db.Model):
    """订单明细表"""
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)  # 销售价
    member_price = db.Column(db.Float, nullable=True)  # 会员价
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)  # 小计（按销售价）
    member_subtotal = db.Column(db.Float, nullable=True)  # 会员价小计


# ==================== 上下文处理器 ====================

@app.context_processor
def inject_now():
    """向所有模板注入当前时间"""
    return {'now': datetime.now()}


# ==================== 辅助函数 ====================

def generate_order_no():
    """生成订单号：YYYYMMDDHHMMSS+4位随机数"""
    import random
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_num = str(random.randint(1000, 9999))
    return f'SO{timestamp}{random_num}'


def generate_purchase_no():
    """生成采购单号：YYYYMMDDHHMMSS+4位随机数"""
    import random
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_num = str(random.randint(1000, 9999))
    return f'PO{timestamp}{random_num}'


def insert_default_suppliers():
    """插入默认供应商数据（如果不存在）"""
    default_suppliers = [
        {'name': '可口可乐经销商', 'contact_person': '张经理', 'phone': '13800138001'},
        {'name': '百事食品供应商', 'contact_person': '李经理', 'phone': '13800138002'},
        {'name': '农夫山泉总代理', 'contact_person': '王经理', 'phone': '13800138003'},
        {'name': '联合利华经销商', 'contact_person': '赵经理', 'phone': '13800138004'},
        {'name': '本地农产品批发市场', 'contact_person': '刘经理', 'phone': '13800138005'},
    ]
    
    for sup in default_suppliers:
        if not Supplier.query.filter_by(name=sup['name']).first():
            supplier = Supplier(
                name=sup['name'],
                contact_person=sup['contact_person'],
                phone=sup['phone']
            )
            db.session.add(supplier)


def migrate_database():
    """数据库迁移：添加新字段和新表"""
    with app.app_context():
        inspector = db.inspect(db.engine)
        
        # 检查product表是否有stock_alert_threshold字段
        columns = [col['name'] for col in inspector.get_columns('product')]
        if 'stock_alert_threshold' not in columns:
            try:
                db.engine.execute('ALTER TABLE product ADD COLUMN stock_alert_threshold INTEGER DEFAULT 10')
                print('已添加字段: product.stock_alert_threshold')
            except Exception as e:
                print(f'添加字段失败: {e}')
        
        # 检查product表是否有supplier_id字段
        if 'supplier_id' not in columns:
            try:
                db.engine.execute('ALTER TABLE product ADD COLUMN supplier_id INTEGER')
                print('已添加字段: product.supplier_id')
            except Exception as e:
                print(f'添加字段失败: {e}')
        
        # 检查purchase_order表是否存在
        table_names = inspector.get_table_names()
        if 'purchase_order' in table_names:
            # 检查purchase_order表是否有supplier_id字段
            po_columns = [col['name'] for col in inspector.get_columns('purchase_order')]
            if 'supplier_id' not in po_columns:
                try:
                    db.engine.execute('ALTER TABLE purchase_order ADD COLUMN supplier_id INTEGER')
                    print('已添加字段: purchase_order.supplier_id')
                except Exception as e:
                    print(f'添加字段失败: {e}')
        
        # 创建缺失的表
        db.create_all()
        
        # 插入默认供应商数据（如果不存在）
        insert_default_suppliers()
        db.session.commit()
        print('已添加默认供应商数据！')
        
        print('数据库迁移完成！')


def init_database():
    """初始化数据库，创建表并插入测试数据"""
    # 先删除旧的数据库文件（如果存在）
    db_path = os.path.join(basedir, 'supermarket.db')
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # 创建所有表
    with app.app_context():
        db.create_all()
        
        # 插入分类数据
        categories = [
            '饮料', '零食', '日用品', '水果', '蔬菜',
            '肉类', '乳制品', '调味品', '烟酒', '冷冻食品'
        ]
        for cat_name in categories:
            if not Category.query.filter_by(name=cat_name).first():
                category = Category(name=cat_name)
                db.session.add(category)
        
        db.session.commit()
        
        # 插入默认供应商数据
        insert_default_suppliers()
        db.session.commit()
        
        # 获取分类ID映射
        category_map = {cat.name: cat.id for cat in Category.query.all()}
        
        # 插入20条测试商品数据（添加会员价）
        test_products = [
            # 饮料类 (id=1)
            {'name': '可口可乐', 'barcode': '6901939621103', 'category': '饮料', 'cost_price': 2.5, 'sale_price': 3.0, 'member_price': 2.8, 'stock': 50},
            {'name': '百事可乐', 'barcode': '6920459950180', 'category': '饮料', 'cost_price': 2.5, 'sale_price': 3.0, 'member_price': 2.8, 'stock': 45},
            {'name': '农夫山泉', 'barcode': '6921168509256', 'category': '饮料', 'cost_price': 1.2, 'sale_price': 2.0, 'member_price': 1.8, 'stock': 100},
            {'name': '娃哈哈AD钙奶', 'barcode': '6902083888045', 'category': '饮料', 'cost_price': 3.0, 'sale_price': 4.5, 'member_price': 4.2, 'stock': 5},  # 库存不足
            
            # 零食类 (id=2)
            {'name': '乐事薯片原味', 'barcode': '6924743919320', 'category': '零食', 'cost_price': 5.0, 'sale_price': 8.5, 'member_price': 7.9, 'stock': 30},
            {'name': '奥利奥饼干', 'barcode': '6901668002471', 'category': '零食', 'cost_price': 8.0, 'sale_price': 12.5, 'member_price': 11.8, 'stock': 25},
            {'name': '康师傅红烧牛肉面', 'barcode': '6920459950357', 'category': '零食', 'cost_price': 3.5, 'sale_price': 5.0, 'member_price': 4.8, 'stock': 8},  # 库存不足
            {'name': '德芙巧克力', 'barcode': '6923644266684', 'category': '零食', 'cost_price': 25.0, 'sale_price': 39.9, 'member_price': 38.5, 'stock': 15},
            
            # 日用品类 (id=3)
            {'name': '海飞丝洗发水', 'barcode': '6903148047905', 'category': '日用品', 'cost_price': 20.0, 'sale_price': 35.0, 'member_price': 32.0, 'stock': 20},
            {'name': '舒肤佳香皂', 'barcode': '6903148083859', 'category': '日用品', 'cost_price': 4.0, 'sale_price': 7.5, 'member_price': 6.9, 'stock': 40},
            {'name': '清风抽纸', 'barcode': '6922868280669', 'category': '日用品', 'cost_price': 8.0, 'sale_price': 15.0, 'member_price': 13.9, 'stock': 60},
            {'name': '高露洁牙膏', 'barcode': '6920354812345', 'category': '日用品', 'cost_price': 6.0, 'sale_price': 10.0, 'member_price': 9.5, 'stock': 35},
            
            # 水果类 (id=4)
            {'name': '红富士苹果', 'barcode': '6901234567890', 'category': '水果', 'cost_price': 3.0, 'sale_price': 6.5, 'member_price': 5.9, 'stock': 100},
            {'name': '香蕉', 'barcode': '6901234567891', 'category': '水果', 'cost_price': 2.0, 'sale_price': 4.5, 'member_price': 4.2, 'stock': 50},
            {'name': '进口车厘子', 'barcode': '6901234567892', 'category': '水果', 'cost_price': 40.0, 'sale_price': 68.0, 'member_price': 65.0, 'stock': 3},  # 库存不足
            
            # 蔬菜类 (id=5)
            {'name': '西红柿', 'barcode': '6901234567893', 'category': '蔬菜', 'cost_price': 1.5, 'sale_price': 3.5, 'member_price': 3.2, 'stock': 80},
            {'name': '黄瓜', 'barcode': '6901234567894', 'category': '蔬菜', 'cost_price': 1.2, 'sale_price': 2.8, 'member_price': 2.5, 'stock': 60},
            {'name': '土豆', 'barcode': '6901234567895', 'category': '蔬菜', 'cost_price': 0.8, 'sale_price': 2.0, 'member_price': 1.8, 'stock': 100},
            
            # 肉类 (id=6)
            {'name': '五花肉', 'barcode': '6901234567896', 'category': '肉类', 'cost_price': 25.0, 'sale_price': 38.0, 'member_price': 36.0, 'stock': 20},
            {'name': '鸡胸肉', 'barcode': '6901234567897', 'category': '肉类', 'cost_price': 12.0, 'sale_price': 22.0, 'member_price': 20.5, 'stock': 7},  # 库存不足
        ]
        
        for prod in test_products:
            category_id = category_map.get(prod['category'])
            if category_id:
                product = Product(
                    name=prod['name'],
                    barcode=prod['barcode'],
                    category_id=category_id,
                    cost_price=prod['cost_price'],
                    sale_price=prod['sale_price'],
                    member_price=prod.get('member_price'),
                    stock=prod['stock']
                )
                db.session.add(product)
        
        # 插入一些测试订单数据
        import random
        
        # 创建3个测试订单
        test_orders_data = [
            {'date': datetime(2026, 4, 25, 10, 30), 'items': [(1, 2), (5, 1)]},  # 可乐2瓶, 乐事1包
            {'date': datetime(2026, 4, 25, 14, 20), 'items': [(3, 3), (8, 1)]},  # 农夫山泉3瓶, 德芙1盒
            {'date': datetime(2026, 4, 26, 9, 15), 'items': [(2, 1), (6, 2), (10, 1)]},  # 百事1瓶, 奥利奥2盒, 舒肤佳1块
        ]
        
        for order_data in test_orders_data:
            order_no = generate_order_no()
            total_amount = 0
            order_items = []
            
            # 计算总金额
            for product_id, qty in order_data['items']:
                product = Product.query.get(product_id)
                if product:
                    subtotal = product.sale_price * qty
                    total_amount += subtotal
                    order_items.append({
                        'product_id': product_id,
                        'product_name': product.name,
                        'price': product.sale_price,
                        'quantity': qty,
                        'subtotal': subtotal
                    })
            
            # 创建订单
            order = Order(
                order_no=order_no,
                total_amount=total_amount,
                created_at=order_data['date']
            )
            db.session.add(order)
            db.session.flush()  # 获取订单ID
            
            # 创建订单明细
            for item in order_items:
                order_item = OrderItem(
                    order_id=order.id,
                    product_id=item['product_id'],
                    product_name=item['product_name'],
                    price=item['price'],
                    quantity=item['quantity'],
                    subtotal=item['subtotal']
                )
                db.session.add(order_item)
        
        db.session.commit()
        print("数据库初始化完成！已创建表并插入20条测试商品数据和3条测试订单数据。")


# ==================== 路由定义 ====================

@app.route('/')
def index():
    """首页仪表盘"""
    today = datetime.now().date()
    today_start = datetime(today.year, today.month, today.day)
    
    # 今日销售额
    today_orders = Order.query.filter(Order.created_at >= today_start).all()
    today_sales = sum(order.total_amount for order in today_orders)
    today_order_count = len(today_orders)
    
    # 今日新增会员数
    today_new_members = Member.query.filter(Member.created_at >= today_start).count()
    
    # 会员消费占比
    total_sales = sum(order.total_amount for order in today_orders)
    member_orders = [o for o in today_orders if o.is_member_order]
    member_sales = sum(order.total_amount for order in member_orders)
    member_ratio = (member_sales / total_sales * 100) if total_sales > 0 else 0
    
    # 今日进货金额
    today_purchase_orders = db.session.query(
        PurchaseOrder, PurchaseItem
    ).join(
        PurchaseItem, PurchaseOrder.id == PurchaseItem.purchase_order_id
    ).filter(
        PurchaseOrder.created_at >= today_start
    ).all()
    
    today_purchase_amount = sum(
        item.quantity * item.cost_price 
        for order, item in today_purchase_orders
    )
    
    # 当前库存总成本（按当前商品的成本价计算）
    all_products = Product.query.all()
    total_stock_cost = sum(p.stock * p.cost_price for p in all_products)
    
    # 库存不足的商品 (库存 < 预警值)
    low_stock_products = [p for p in all_products if p.is_low_stock()]
    
    return render_template('index.html', 
                         today_sales=today_sales,
                         today_order_count=today_order_count,
                         today_new_members=today_new_members,
                         member_ratio=member_ratio,
                         today_purchase_amount=today_purchase_amount,
                         total_stock_cost=total_stock_cost,
                         low_stock_products=low_stock_products)


@app.route('/members')
def members():
    """会员管理页面"""
    search_query = request.args.get('search', '').strip()
    
    query = Member.query
    
    if search_query:
        query = query.filter(
            db.or_(
                Member.name.contains(search_query),
                Member.phone.contains(search_query)
            )
        )
    
    members_list = query.order_by(Member.created_at.desc()).all()
    
    return render_template('members.html',
                         members=members_list,
                         search_query=search_query)


@app.route('/members/add', methods=['POST'])
def add_member():
    """添加会员"""
    phone = request.form.get('phone', '').strip()
    name = request.form.get('name', '').strip()
    
    # 验证手机号
    if not phone or len(phone) != 11 or not phone.isdigit():
        flash('请输入有效的11位手机号！', 'danger')
        return redirect(url_for('members'))
    
    if not name:
        flash('请输入姓名！', 'danger')
        return redirect(url_for('members'))
    
    # 检查手机号是否已存在
    if Member.query.filter_by(phone=phone).first():
        flash('该手机号已注册为会员！', 'danger')
        return redirect(url_for('members'))
    
    member = Member(phone=phone, name=name)
    db.session.add(member)
    db.session.commit()
    
    flash(f'会员 {name} 添加成功！', 'success')
    return redirect(url_for('members'))


@app.route('/members/<int:id>')
def member_detail(id):
    """会员详情页"""
    member = Member.query.get_or_404(id)
    
    # 获取会员的订单记录
    orders = Order.query.filter_by(member_id=id).order_by(Order.created_at.desc()).all()
    
    # 处理订单列表 - 转换为简单字典，避免 SQLAlchemy 对象问题
    order_list = []
    for order in orders:
        # 处理订单项 - 转换为简单字典
        items_list = []
        for item in order.items:
            items_list.append({
                'product_name': item.product_name,
                'price': item.price,
                'member_price': item.member_price,
                'quantity': item.quantity,
                'subtotal': item.subtotal,
                'member_subtotal': item.member_subtotal
            })
        
        total_quantity = sum(item['quantity'] for item in items_list)
        order_list.append({
            'id': order.id,
            'order_no': order.order_no,
            'total_amount': float(order.total_amount) if order.total_amount else 0.0,
            'is_member_order': bool(order.is_member_order),
            'member_price_total': float(order.member_price_total) if order.member_price_total else None,
            'paid_amount': float(order.paid_amount) if order.paid_amount else 0.0,
            'points_earned': int(order.points_earned) if order.points_earned else 0,
            'points_used': int(order.points_used) if order.points_used else 0,
            'discount_amount': float(order.discount_amount) if order.discount_amount else 0.0,
            'created_at': order.created_at,
            'order_items': items_list,  # 转换后的字典列表
            'total_quantity': total_quantity,
            'item_count': len(items_list)
        })
    
    # 获取积分变动记录 - 转换为简单字典
    points_history_query = PointsHistory.query.filter_by(member_id=id).order_by(PointsHistory.created_at.desc()).all()
    points_history = []
    for ph in points_history_query:
        points_history.append({
            'id': ph.id,
            'member_id': ph.member_id,
            'order_id': ph.order_id,
            'points_change': int(ph.points_change) if ph.points_change else 0,
            'points_type': ph.points_type,
            'description': ph.description,
            'created_at': ph.created_at
        })
    
    # 统计数据
    total_orders = len(orders)
    total_spent = sum(float(order.paid_amount) for order in orders) if orders else 0.0
    
    # 统计积分
    total_points_earned = 0
    total_points_used = 0
    for ph in points_history:
        if ph['points_type'] == 'earn':
            total_points_earned += ph['points_change']
        else:
            total_points_used += abs(ph['points_change'])
    
    # 会员信息转换为简单字典
    member_dict = {
        'id': member.id,
        'phone': member.phone,
        'name': member.name,
        'points': int(member.points) if member.points else 0,
        'created_at': member.created_at
    }
    
    return render_template('member_detail.html',
                         member=member_dict,
                         orders=order_list,
                         points_history=points_history,
                         total_orders=total_orders,
                         total_spent=total_spent,
                         total_points_earned=total_points_earned,
                         total_points_used=total_points_used)


@app.route('/api/member/<phone>')
def get_member_by_phone(phone):
    """根据手机号查询会员（API接口）"""
    member = Member.query.filter_by(phone=phone).first()
    if member:
        return jsonify({
            'success': True, 
            'member': {
                'id': member.id,
                'phone': member.phone,
                'name': member.name,
                'points': member.points
            }
        })
    return jsonify({'success': False, 'message': '未找到该会员'})


@app.route('/products')
def products():
    """商品管理页面"""
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '')
    
    query = Product.query
    
    if search_query:
        query = query.filter(
            db.or_(
                Product.name.contains(search_query),
                Product.barcode.contains(search_query)
            )
        )
    
    if category_filter:
        query = query.filter(Product.category_id == int(category_filter))
    
    products_list = query.all()
    categories = Category.query.all()
    
    return render_template('products.html', 
                         products=products_list,
                         categories=categories,
                         search_query=search_query,
                         category_filter=category_filter)


@app.route('/products/add', methods=['GET', 'POST'])
def add_product():
    """添加商品"""
    if request.method == 'POST':
        name = request.form['name']
        barcode = request.form['barcode']
        category_id = request.form['category_id']
        supplier_id_str = request.form.get('supplier_id', '').strip()
        supplier_id = int(supplier_id_str) if supplier_id_str else None
        cost_price = float(request.form['cost_price'])
        sale_price = float(request.form['sale_price'])
        member_price_str = request.form.get('member_price', '').strip()
        member_price = float(member_price_str) if member_price_str else None
        stock = int(request.form['stock'])
        stock_alert_threshold = int(request.form.get('stock_alert_threshold', 10))
        
        # 检查条码是否已存在
        if Product.query.filter_by(barcode=barcode).first():
            flash('该条码已存在！', 'danger')
            return redirect(url_for('add_product'))
        
        product = Product(
            name=name,
            barcode=barcode,
            category_id=category_id,
            supplier_id=supplier_id,
            cost_price=cost_price,
            sale_price=sale_price,
            member_price=member_price,
            stock=stock,
            stock_alert_threshold=stock_alert_threshold
        )
        db.session.add(product)
        db.session.commit()
        flash('商品添加成功！', 'success')
        return redirect(url_for('products'))
    
    categories = Category.query.all()
    suppliers = Supplier.query.order_by(Supplier.name).all()
    return render_template('product_form.html', categories=categories, suppliers=suppliers, product=None)


@app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    """编辑商品"""
    product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        product.name = request.form['name']
        barcode = request.form['barcode']
        product.category_id = request.form['category_id']
        supplier_id_str = request.form.get('supplier_id', '').strip()
        product.supplier_id = int(supplier_id_str) if supplier_id_str else None
        product.cost_price = float(request.form['cost_price'])
        product.sale_price = float(request.form['sale_price'])
        
        # 会员价处理
        member_price_str = request.form.get('member_price', '').strip()
        product.member_price = float(member_price_str) if member_price_str else None
        
        product.stock = int(request.form['stock'])
        product.stock_alert_threshold = int(request.form.get('stock_alert_threshold', 10))
        
        # 检查条码是否已被其他商品使用
        existing = Product.query.filter_by(barcode=barcode).first()
        if existing and existing.id != product.id:
            flash('该条码已被其他商品使用！', 'danger')
            return redirect(url_for('edit_product', id=id))
        
        product.barcode = barcode
        db.session.commit()
        flash('商品更新成功！', 'success')
        return redirect(url_for('products'))
    
    categories = Category.query.all()
    suppliers = Supplier.query.order_by(Supplier.name).all()
    return render_template('product_form.html', categories=categories, suppliers=suppliers, product=product)


@app.route('/products/delete/<int:id>', methods=['POST'])
def delete_product(id):
    """删除商品"""
    product = Product.query.get_or_404(id)
    try:
        db.session.delete(product)
        db.session.commit()
        flash('商品删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash('删除失败，该商品可能有关联订单！', 'danger')
    return redirect(url_for('products'))


@app.route('/checkout')
def checkout():
    """收银台页面"""
    search_query = request.args.get('search', '').strip()
    category_filter = request.args.get('category', '')
    
    query = Product.query
    
    if search_query:
        query = query.filter(
            db.or_(
                Product.name.contains(search_query),
                Product.barcode.contains(search_query)
            )
        )
    
    if category_filter:
        query = query.filter(Product.category_id == int(category_filter))
    
    products_list = query.all()
    categories = Category.query.all()
    
    return render_template('checkout.html',
                         products=products_list,
                         categories=categories,
                         search_query=search_query,
                         category_filter=category_filter)


@app.route('/api/product/<barcode>')
def get_product_by_barcode(barcode):
    """根据条码获取商品信息（API接口）"""
    product = Product.query.filter_by(barcode=barcode).first()
    if product:
        return jsonify({'success': True, 'product': product.to_dict()})
    return jsonify({'success': False, 'message': '商品未找到'})


@app.route('/api/process_order', methods=['POST'])
def process_order():
    """处理订单结账（API接口）"""
    try:
        data = request.get_json()
        cart_items = data.get('items', [])
        member_id = data.get('member_id')
        use_points = data.get('use_points', False)
        points_to_use = data.get('points_to_use', 0)
        
        if not cart_items:
            return jsonify({'success': False, 'message': '购物车为空'})
        
        # 验证会员
        member = None
        if member_id:
            member = Member.query.get(member_id)
            if not member:
                return jsonify({'success': False, 'message': '会员不存在'})
        
        # 验证库存并计算总金额
        total_amount = 0  # 原价总金额
        member_price_total = 0  # 会员价总金额
        order_items = []
        
        for item in cart_items:
            product = Product.query.get(item['id'])
            if not product:
                return jsonify({'success': False, 'message': f'商品ID {item["id"]} 不存在'})
            
            if product.stock < item['quantity']:
                return jsonify({'success': False, 'message': f'{product.name} 库存不足，当前库存：{product.stock}'})
            
            subtotal = product.sale_price * item['quantity']
            member_subtotal = product.get_member_price() * item['quantity']
            
            total_amount += subtotal
            if member:
                member_price_total += member_subtotal
            
            order_items.append({
                'product': product,
                'quantity': item['quantity'],
                'subtotal': subtotal,
                'member_subtotal': member_subtotal,
                'member_price': product.get_member_price()
            })
        
        # 计算实际应付金额
        if member:
            # 会员订单，使用会员价
            base_amount = member_price_total
        else:
            # 非会员订单，使用原价
            base_amount = total_amount
        
        # 处理积分抵扣
        discount_amount = 0
        actual_points_used = 0
        points_earned = 0
        
        if member and use_points and points_to_use > 0:
            # 验证积分是否足够
            if points_to_use > member.points:
                return jsonify({'success': False, 'message': f'积分不足，当前积分：{member.points}'})
            
            # 最多抵掉订单金额的30%
            max_discount = base_amount * 0.3
            max_points_allowed = int(max_discount * 100)  # 100积分=1元
            
            if points_to_use > max_points_allowed:
                return jsonify({'success': False, 'message': f'最多只能抵扣 {max_points_allowed} 积分（订单金额的30%）'})
            
            # 计算抵扣金额
            discount_amount = points_to_use / 100  # 100积分=1元
            actual_points_used = points_to_use
        
        # 计算实付金额和获得的积分
        paid_amount = round(base_amount - discount_amount, 2)
        
        # 实付金额按1:1累积积分（只对会员）
        if member:
            points_earned = int(paid_amount)  # 实付金额取整，1元=1积分
        
        # 创建订单
        order_no = generate_order_no()
        order = Order(
            order_no=order_no,
            total_amount=total_amount,
            member_id=member_id,
            is_member_order=(member is not None),
            member_price_total=member_price_total if member else None,
            points_earned=points_earned,
            points_used=actual_points_used,
            discount_amount=discount_amount,
            paid_amount=paid_amount
        )
        db.session.add(order)
        db.session.flush()  # 获取订单ID
        
        # 创建订单明细并扣减库存
        sold_out_products = []  # 记录售罄的商品
        for item in order_items:
            product = item['product']
            quantity = item['quantity']
            
            # 扣减库存
            product.stock -= quantity
            
            # 检查是否售罄（库存刚好扣到0）
            if product.stock == 0:
                sold_out_products.append(product.name)
            
            # 记录订单明细
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                price=product.sale_price,
                member_price=item['member_price'] if member else None,
                quantity=quantity,
                subtotal=item['subtotal'],
                member_subtotal=item['member_subtotal'] if member else None
            )
            db.session.add(order_item)
            
            # 记录库存变动（销售出库）
            stock_history = StockHistory(
                product_id=product.id,
                quantity=-quantity,
                change_type='sale',
                reference_id=order.id,
                remark=f'销售出库，订单号：{order_no}'
            )
            db.session.add(stock_history)
        
        # 更新会员积分
        if member:
            # 扣除使用的积分
            if actual_points_used > 0:
                member.points -= actual_points_used
                # 记录积分变动历史
                points_history_use = PointsHistory(
                    member_id=member.id,
                    order_id=order.id,
                    points_change=-actual_points_used,
                    points_type='use',
                    description=f'订单 {order_no} 积分抵扣 {actual_points_used} 积分，抵扣 ¥{discount_amount}'
                )
                db.session.add(points_history_use)
            
            # 增加获得的积分
            if points_earned > 0:
                member.points += points_earned
                # 记录积分变动历史
                points_history_earn = PointsHistory(
                    member_id=member.id,
                    order_id=order.id,
                    points_change=points_earned,
                    points_type='earn',
                    description=f'订单 {order_no} 消费获得 {points_earned} 积分'
                )
                db.session.add(points_history_earn)
        
        db.session.commit()
        
        # 准备返回数据
        response_data = {
            'success': True,
            'order_no': order_no,
            'total_amount': total_amount,
            'paid_amount': paid_amount
        }
        
        if member:
            response_data.update({
                'is_member_order': True,
                'member_price_total': member_price_total,
                'points_earned': points_earned,
                'points_used': actual_points_used,
                'discount_amount': discount_amount,
                'remaining_points': member.points
            })
        
        # 添加售罄商品提示
        if sold_out_products:
            response_data['sold_out_products'] = sold_out_products
            response_data['sold_out_message'] = '、'.join(sold_out_products) + ' 已售罄'
        
        return jsonify(response_data)
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})


@app.route('/sales')
def sales():
    """销售记录页面"""
    # 按时间倒序显示所有订单
    orders = Order.query.order_by(Order.created_at.desc()).all()
    
    # 为每个订单加载明细，并计算订单商品总数
    order_list = []
    all_items = []  # 收集所有订单项用于统计
    
    for order in orders:
        # 计算每个订单的商品总数
        total_quantity = sum(item.quantity for item in order.items)
        # 收集所有订单项
        all_items.extend(order.items)
        
        # 获取会员信息
        member_info = None
        if order.member:
            member_info = {
                'id': order.member.id,
                'name': order.member.name,
                'phone': order.member.phone
            }
        
        order_list.append({
            'id': order.id,
            'order_no': order.order_no,
            'total_amount': order.total_amount,
            'is_member_order': order.is_member_order,
            'member_price_total': order.member_price_total,
            'paid_amount': order.paid_amount,
            'points_used': order.points_used,
            'discount_amount': order.discount_amount,
            'member': member_info,
            'created_at': order.created_at,
            'items': order.items,
            'total_quantity': total_quantity,
            'item_count': len(order.items)
        })
    
    # 计算统计数据
    total_sales = sum(order['total_amount'] for order in order_list)
    total_orders = len(order_list)
    total_quantity = sum(item.quantity for item in all_items)
    # 计算售出商品种类数（去重）
    unique_products = set()
    for item in all_items:
        unique_products.add(item.product_name)
    total_types = len(unique_products)
    
    # 计算客单价
    avg_order_value = total_sales / total_orders if total_orders > 0 else 0
    
    return render_template('sales.html', 
                         orders=order_list,
                         total_sales=total_sales,
                         total_orders=total_orders,
                         total_quantity=total_quantity,
                         total_types=total_types,
                         avg_order_value=avg_order_value)


@app.route('/purchase')
def purchase():
    """采购入库页面"""
    # 获取所有库存不足的商品
    all_products = Product.query.all()
    low_stock_products = [p for p in all_products if p.is_low_stock()]
    
    # 获取所有供应商
    suppliers = Supplier.query.order_by(Supplier.name).all()
    
    # 获取选中的商品ID（如果有）
    selected_ids = request.args.getlist('select')
    selected_ids = [int(id) for id in selected_ids if id.isdigit()]
    
    return render_template('purchase.html',
                         low_stock_products=low_stock_products,
                         all_products=all_products,
                         suppliers=suppliers,
                         selected_ids=selected_ids)


@app.route('/api/process_purchase', methods=['POST'])
def process_purchase():
    """处理采购入库（API接口）"""
    try:
        data = request.get_json()
        items = data.get('items', [])
        supplier_id = data.get('supplier_id')
        supplier_name = data.get('supplier_name', '').strip()
        
        if not items:
            return jsonify({'success': False, 'message': '请选择要采购的商品'})
        
        # 处理供应商信息
        supplier_obj = None
        final_supplier_name = ''
        final_supplier_id = None
        
        # 优先使用已选择的供应商（通过 ID）
        if supplier_id:
            supplier_obj = Supplier.query.get(supplier_id)
            if supplier_obj:
                # 找到了已注册的供应商，使用其名称和 ID
                final_supplier_name = supplier_obj.name
                final_supplier_id = supplier_obj.id
        
        # 如果没有选择已注册的供应商，使用手动输入的名称
        if not final_supplier_name:
            final_supplier_name = supplier_name
        
        # 验证必须有供应商名称
        if not final_supplier_name:
            return jsonify({'success': False, 'message': '请选择或输入供应商名称'})
        
        # 验证所有采购项都有成本价
        for item in items:
            if 'cost_price' not in item or item['cost_price'] <= 0:
                return jsonify({'success': False, 'message': '请为所有商品填写有效的进货单价'})
        
        # 生成采购单号
        purchase_no = generate_purchase_no()
        
        # 创建采购单
        total_quantity = sum(item['quantity'] for item in items)
        purchase_order = PurchaseOrder(
            purchase_no=purchase_no,
            supplier=final_supplier_name,  # 确保始终有值
            supplier_id=final_supplier_id,  # 已注册供应商才有 ID，临时供应商为 NULL
            total_quantity=total_quantity
        )
        db.session.add(purchase_order)
        db.session.flush()  # 获取采购单ID
        
        # 处理每个采购项
        for item in items:
            product = Product.query.get(item['id'])
            if not product:
                continue
            
            quantity = item['quantity']
            if quantity <= 0:
                continue
            
            # 获取本次采购的成本价（优先使用用户输入的，否则使用商品当前成本价）
            cost_price = item.get('cost_price', product.cost_price)
            
            # 增加库存
            product.stock += quantity
            
            # 创建采购明细
            purchase_item = PurchaseItem(
                purchase_order_id=purchase_order.id,
                product_id=product.id,
                quantity=quantity,
                cost_price=cost_price
            )
            db.session.add(purchase_item)
            
            # 记录库存变动
            stock_history = StockHistory(
                product_id=product.id,
                quantity=quantity,
                change_type='purchase',
                reference_id=purchase_order.id,
                supplier=final_supplier_name,
                remark=f'采购入库，采购单号：{purchase_no}'
            )
            db.session.add(stock_history)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'purchase_no': purchase_no,
            'supplier': final_supplier_name,
            'total_quantity': total_quantity,
            'message': f'采购入库成功！采购单号：{purchase_no}'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/product/<int:id>/stock_history')
def get_product_stock_history(id):
    """获取商品的库存变动记录（API接口）"""
    product = Product.query.get_or_404(id)
    
    # 获取库存变动记录
    stock_history = StockHistory.query.filter_by(product_id=id).order_by(StockHistory.created_at.desc()).all()
    
    # 转换为字典列表
    history_list = [h.to_dict() for h in stock_history]
    
    return jsonify({
        'success': True,
        'product': {
            'id': product.id,
            'name': product.name,
            'barcode': product.barcode,
            'stock': product.stock,
            'stock_alert_threshold': product.stock_alert_threshold,
            'cost_price': product.cost_price,
            'sale_price': product.sale_price,
            'member_price': product.member_price
        },
        'history': history_list
    })


# ==================== 供应商管理路由 ====================

@app.route('/suppliers')
def suppliers():
    """供应商管理页面"""
    search_query = request.args.get('search', '').strip()
    
    query = Supplier.query
    
    if search_query:
        query = query.filter(
            db.or_(
                Supplier.name.contains(search_query),
                Supplier.contact_person.contains(search_query),
                Supplier.phone.contains(search_query)
            )
        )
    
    suppliers_list = query.order_by(Supplier.created_at.desc()).all()
    
    return render_template('suppliers.html',
                         suppliers=suppliers_list,
                         search_query=search_query)


@app.route('/suppliers/add', methods=['POST'])
def add_supplier():
    """添加供应商"""
    name = request.form.get('name', '').strip()
    contact_person = request.form.get('contact_person', '').strip()
    phone = request.form.get('phone', '').strip()
    address = request.form.get('address', '').strip()
    
    if not name:
        flash('供应商名称不能为空！', 'danger')
        return redirect(url_for('suppliers'))
    
    # 检查名称是否已存在
    if Supplier.query.filter_by(name=name).first():
        flash('该供应商名称已存在！', 'danger')
        return redirect(url_for('suppliers'))
    
    supplier = Supplier(
        name=name,
        contact_person=contact_person,
        phone=phone,
        address=address
    )
    db.session.add(supplier)
    db.session.commit()
    
    flash(f'供应商 {name} 添加成功！', 'success')
    return redirect(url_for('suppliers'))


@app.route('/suppliers/edit/<int:id>', methods=['POST'])
def edit_supplier(id):
    """编辑供应商"""
    supplier = Supplier.query.get_or_404(id)
    
    name = request.form.get('name', '').strip()
    contact_person = request.form.get('contact_person', '').strip()
    phone = request.form.get('phone', '').strip()
    address = request.form.get('address', '').strip()
    
    if not name:
        flash('供应商名称不能为空！', 'danger')
        return redirect(url_for('suppliers'))
    
    # 检查名称是否已被其他供应商使用
    existing = Supplier.query.filter_by(name=name).first()
    if existing and existing.id != supplier.id:
        flash('该供应商名称已存在！', 'danger')
        return redirect(url_for('suppliers'))
    
    supplier.name = name
    supplier.contact_person = contact_person
    supplier.phone = phone
    supplier.address = address
    
    db.session.commit()
    flash(f'供应商 {name} 更新成功！', 'success')
    return redirect(url_for('suppliers'))


@app.route('/suppliers/delete/<int:id>', methods=['POST'])
def delete_supplier(id):
    """删除供应商"""
    supplier = Supplier.query.get_or_404(id)
    
    # 检查是否有关联的商品
    has_products = Product.query.filter_by(supplier_id=id).first()
    if has_products:
        flash('删除失败：该供应商有关联的商品，请先解除关联！', 'danger')
        return redirect(url_for('suppliers'))
    
    # 检查是否有关联的采购单
    has_purchases = PurchaseOrder.query.filter_by(supplier_id=id).first()
    if has_purchases:
        flash('删除失败：该供应商有关联的采购记录！', 'danger')
        return redirect(url_for('suppliers'))
    
    try:
        db.session.delete(supplier)
        db.session.commit()
        flash(f'供应商 {supplier.name} 删除成功！', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'删除失败：{str(e)}', 'danger')
    
    return redirect(url_for('suppliers'))


@app.route('/api/suppliers')
def get_suppliers_api():
    """获取供应商列表（API接口）"""
    suppliers = Supplier.query.order_by(Supplier.name).all()
    supplier_list = [{
        'id': s.id,
        'name': s.name,
        'contact_person': s.contact_person,
        'phone': s.phone,
        'address': s.address
    } for s in suppliers]
    
    return jsonify({
        'success': True,
        'suppliers': supplier_list
    })


@app.route('/api/product/<int:id>/purchase_history')
def get_product_purchase_history(id):
    """获取商品的进货记录（API接口）"""
    product = Product.query.get_or_404(id)
    
    # 查询采购记录，关联采购单获取供应商和时间
    purchase_items = db.session.query(
        PurchaseItem,
        PurchaseOrder
    ).join(
        PurchaseOrder, PurchaseItem.purchase_order_id == PurchaseOrder.id
    ).filter(
        PurchaseItem.product_id == id
    ).order_by(
        PurchaseOrder.created_at.desc()
    ).all()
    
    # 转换为字典列表
    history_list = []
    for item, order in purchase_items:
        history_list.append({
            'id': item.id,
            'purchase_no': order.purchase_no,
            'supplier': order.supplier,
            'quantity': item.quantity,
            'cost_price': item.cost_price,
            'total_cost': item.quantity * item.cost_price,
            'created_at': order.created_at.strftime('%Y-%m-%d %H:%M:%S') if order.created_at else ''
        })
    
    return jsonify({
        'success': True,
        'product': {
            'id': product.id,
            'name': product.name,
            'barcode': product.barcode,
            'stock': product.stock,
            'cost_price': product.cost_price
        },
        'history': history_list
    })


# ==================== 程序入口 ====================

if __name__ == '__main__':
    # 检查数据库是否存在，不存在则初始化，存在则迁移
    db_path = os.path.join(basedir, 'supermarket.db')
    if not os.path.exists(db_path):
        with app.app_context():
            init_database()
    else:
        migrate_database()
    
    print("\n" + "="*50)
    print("超市收银管理系统已启动！")
    print("访问地址：http://127.0.0.1:5000")
    print("="*50 + "\n")
    
    app.run(debug=True, port=5000)

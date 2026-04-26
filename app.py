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
    cost_price = db.Column(db.Float, nullable=False)  # 进价
    sale_price = db.Column(db.Float, nullable=False)  # 售价
    stock = db.Column(db.Integer, default=0)           # 库存
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'barcode': self.barcode,
            'category': self.category_obj.name if self.category_obj else '',
            'cost_price': self.cost_price,
            'sale_price': self.sale_price,
            'stock': self.stock
        }


class Order(db.Model):
    """订单主表"""
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(20), unique=True, nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', lazy=True)


class OrderItem(db.Model):
    """订单明细表"""
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)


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
        
        # 获取分类ID映射
        category_map = {cat.name: cat.id for cat in Category.query.all()}
        
        # 插入20条测试商品数据
        test_products = [
            # 饮料类 (id=1)
            {'name': '可口可乐', 'barcode': '6901939621103', 'category': '饮料', 'cost_price': 2.5, 'sale_price': 3.0, 'stock': 50},
            {'name': '百事可乐', 'barcode': '6920459950180', 'category': '饮料', 'cost_price': 2.5, 'sale_price': 3.0, 'stock': 45},
            {'name': '农夫山泉', 'barcode': '6921168509256', 'category': '饮料', 'cost_price': 1.2, 'sale_price': 2.0, 'stock': 100},
            {'name': '娃哈哈AD钙奶', 'barcode': '6902083888045', 'category': '饮料', 'cost_price': 3.0, 'sale_price': 4.5, 'stock': 5},  # 库存不足
            
            # 零食类 (id=2)
            {'name': '乐事薯片原味', 'barcode': '6924743919320', 'category': '零食', 'cost_price': 5.0, 'sale_price': 8.5, 'stock': 30},
            {'name': '奥利奥饼干', 'barcode': '6901668002471', 'category': '零食', 'cost_price': 8.0, 'sale_price': 12.5, 'stock': 25},
            {'name': '康师傅红烧牛肉面', 'barcode': '6920459950357', 'category': '零食', 'cost_price': 3.5, 'sale_price': 5.0, 'stock': 8},  # 库存不足
            {'name': '德芙巧克力', 'barcode': '6923644266684', 'category': '零食', 'cost_price': 25.0, 'sale_price': 39.9, 'stock': 15},
            
            # 日用品类 (id=3)
            {'name': '海飞丝洗发水', 'barcode': '6903148047905', 'category': '日用品', 'cost_price': 20.0, 'sale_price': 35.0, 'stock': 20},
            {'name': '舒肤佳香皂', 'barcode': '6903148083859', 'category': '日用品', 'cost_price': 4.0, 'sale_price': 7.5, 'stock': 40},
            {'name': '清风抽纸', 'barcode': '6922868280669', 'category': '日用品', 'cost_price': 8.0, 'sale_price': 15.0, 'stock': 60},
            {'name': '高露洁牙膏', 'barcode': '6920354812345', 'category': '日用品', 'cost_price': 6.0, 'sale_price': 10.0, 'stock': 35},
            
            # 水果类 (id=4)
            {'name': '红富士苹果', 'barcode': '6901234567890', 'category': '水果', 'cost_price': 3.0, 'sale_price': 6.5, 'stock': 100},
            {'name': '香蕉', 'barcode': '6901234567891', 'category': '水果', 'cost_price': 2.0, 'sale_price': 4.5, 'stock': 50},
            {'name': '进口车厘子', 'barcode': '6901234567892', 'category': '水果', 'cost_price': 40.0, 'sale_price': 68.0, 'stock': 3},  # 库存不足
            
            # 蔬菜类 (id=5)
            {'name': '西红柿', 'barcode': '6901234567893', 'category': '蔬菜', 'cost_price': 1.5, 'sale_price': 3.5, 'stock': 80},
            {'name': '黄瓜', 'barcode': '6901234567894', 'category': '蔬菜', 'cost_price': 1.2, 'sale_price': 2.8, 'stock': 60},
            {'name': '土豆', 'barcode': '6901234567895', 'category': '蔬菜', 'cost_price': 0.8, 'sale_price': 2.0, 'stock': 100},
            
            # 肉类 (id=6)
            {'name': '五花肉', 'barcode': '6901234567896', 'category': '肉类', 'cost_price': 25.0, 'sale_price': 38.0, 'stock': 20},
            {'name': '鸡胸肉', 'barcode': '6901234567897', 'category': '肉类', 'cost_price': 12.0, 'sale_price': 22.0, 'stock': 7},  # 库存不足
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
    
    # 库存不足的商品 (库存 < 10)
    low_stock_products = Product.query.filter(Product.stock < 10).all()
    
    return render_template('index.html', 
                         today_sales=today_sales,
                         today_order_count=today_order_count,
                         low_stock_products=low_stock_products)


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
        cost_price = float(request.form['cost_price'])
        sale_price = float(request.form['sale_price'])
        stock = int(request.form['stock'])
        
        # 检查条码是否已存在
        if Product.query.filter_by(barcode=barcode).first():
            flash('该条码已存在！', 'danger')
            return redirect(url_for('add_product'))
        
        product = Product(
            name=name,
            barcode=barcode,
            category_id=category_id,
            cost_price=cost_price,
            sale_price=sale_price,
            stock=stock
        )
        db.session.add(product)
        db.session.commit()
        flash('商品添加成功！', 'success')
        return redirect(url_for('products'))
    
    categories = Category.query.all()
    return render_template('product_form.html', categories=categories, product=None)


@app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
def edit_product(id):
    """编辑商品"""
    product = Product.query.get_or_404(id)
    
    if request.method == 'POST':
        product.name = request.form['name']
        barcode = request.form['barcode']
        product.category_id = request.form['category_id']
        product.cost_price = float(request.form['cost_price'])
        product.sale_price = float(request.form['sale_price'])
        product.stock = int(request.form['stock'])
        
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
    return render_template('product_form.html', categories=categories, product=product)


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
        
        if not cart_items:
            return jsonify({'success': False, 'message': '购物车为空'})
        
        # 验证库存并计算总金额
        total_amount = 0
        order_items = []
        
        for item in cart_items:
            product = Product.query.get(item['id'])
            if not product:
                return jsonify({'success': False, 'message': f'商品ID {item["id"]} 不存在'})
            
            if product.stock < item['quantity']:
                return jsonify({'success': False, 'message': f'{product.name} 库存不足，当前库存：{product.stock}'})
            
            subtotal = product.sale_price * item['quantity']
            total_amount += subtotal
            order_items.append({
                'product': product,
                'quantity': item['quantity'],
                'subtotal': subtotal
            })
        
        # 创建订单
        order_no = generate_order_no()
        order = Order(order_no=order_no, total_amount=total_amount)
        db.session.add(order)
        db.session.flush()  # 获取订单ID
        
        # 创建订单明细并扣减库存
        for item in order_items:
            product = item['product']
            quantity = item['quantity']
            
            # 扣减库存
            product.stock -= quantity
            
            # 记录订单明细
            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                price=product.sale_price,
                quantity=quantity,
                subtotal=item['subtotal']
            )
            db.session.add(order_item)
        
        db.session.commit()
        return jsonify({
            'success': True, 
            'order_no': order_no,
            'total_amount': total_amount
        })
        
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
        
        order_list.append({
            'id': order.id,
            'order_no': order.order_no,
            'total_amount': order.total_amount,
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


# ==================== 程序入口 ====================

if __name__ == '__main__':
    # 检查数据库是否存在，不存在则初始化
    db_path = os.path.join(basedir, 'supermarket.db')
    if not os.path.exists(db_path):
        with app.app_context():
            init_database()
    
    print("\n" + "="*50)
    print("超市收银管理系统已启动！")
    print("访问地址：http://127.0.0.1:5000")
    print("="*50 + "\n")
    
    app.run(debug=True, port=5000)

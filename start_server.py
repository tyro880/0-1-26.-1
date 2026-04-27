# start_server.py
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("Starting server...")
print("Directory:", os.path.dirname(os.path.abspath(__file__)))

# 尝试导入app
try:
    from app import app
    print("App imported successfully!")
    
    # 检查数据库
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'supermarket.db')
    print("Database exists:", os.path.exists(db_path))
    
    print("\n" + "="*50)
    print("超市收银管理系统已启动！")
    print("访问地址：http://127.0.0.1:5000")
    print("="*50 + "\n")
    
    # 运行服务器（不使用debug模式，避免重新加载）
    app.run(debug=False, port=5000, use_reloader=False)
    
except Exception as e:
    print("Error:", e)
    import traceback
    traceback.print_exc()

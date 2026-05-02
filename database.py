import sqlite3
import os

def init_database():
    db_path = 'farm_game.db'
    
    if os.path.exists(db_path):
        os.remove(db_path)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS player (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        coins INTEGER DEFAULT 100,
        grid_size INTEGER DEFAULT 3
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS crops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        seed_price INTEGER NOT NULL,
        sell_price INTEGER NOT NULL,
        grow_time INTEGER NOT NULL,
        stages INTEGER NOT NULL
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        type TEXT NOT NULL,
        price INTEGER NOT NULL,
        description TEXT
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_type TEXT NOT NULL,
        item_name TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        UNIQUE(item_type, item_name)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS farm_grid (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        x INTEGER NOT NULL,
        y INTEGER NOT NULL,
        crop_name TEXT,
        current_stage INTEGER DEFAULT 0,
        watered INTEGER DEFAULT 0,
        has_weed INTEGER DEFAULT 0,
        grow_start_time REAL,
        UNIQUE(x, y)
    )
    ''')
    
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS warehouse (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        crop_name TEXT UNIQUE NOT NULL,
        quantity INTEGER NOT NULL
    )
    ''')
    
    cursor.execute('INSERT INTO player (coins, grid_size) VALUES (100, 3)')
    
    crops = [
        ('wheat', 10, 30, 30, 4),
        ('corn', 20, 60, 60, 5),
        ('tomato', 15, 45, 45, 4),
        ('carrot', 12, 35, 35, 4),
        ('potato', 18, 50, 50, 5)
    ]
    cursor.executemany('''
    INSERT INTO crops (name, seed_price, sell_price, grow_time, stages)
    VALUES (?, ?, ?, ?, ?)
    ''', crops)
    
    items = [
        ('fertilizer', 'tool', 25, '加速作物生长'),
        ('herbicide', 'tool', 15, '清除杂草'),
        ('watering_can', 'tool', 0, '浇水工具')
    ]
    cursor.executemany('''
    INSERT INTO items (name, type, price, description)
    VALUES (?, ?, ?, ?)
    ''', items)
    
    cursor.executemany('''
    INSERT INTO inventory (item_type, item_name, quantity)
    VALUES (?, ?, ?)
    ''', [
        ('seed', 'wheat', 5),
        ('seed', 'corn', 3),
        ('tool', 'fertilizer', 2),
        ('tool', 'herbicide', 2)
    ])
    
    for x in range(3):
        for y in range(3):
            cursor.execute('''
            INSERT INTO farm_grid (x, y, crop_name, current_stage, watered, has_weed)
            VALUES (?, ?, NULL, 0, 0, 0)
            ''', (x, y))
    
    conn.commit()
    conn.close()
    print("数据库初始化完成！")

if __name__ == '__main__':
    init_database()

import pygame
import sqlite3
import time
import os
import sys

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
TILE_SIZE = 80
GRID_OFFSET_X = 100
GRID_OFFSET_Y = 100
TOOLBAR_HEIGHT = 100
TOP_BAR_HEIGHT = 60

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREEN = (34, 139, 34)
BROWN = (139, 69, 19)
LIGHT_BROWN = (205, 133, 63)
DARK_GREEN = (0, 100, 0)
YELLOW = (255, 215, 0)
GRAY = (169, 169, 169)
BLUE = (0, 0, 255)
RED = (255, 0, 0)
ORANGE = (255, 165, 0)
LIGHT_GRAY = (211, 211, 211)
DARK_GRAY = (105, 105, 105)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("像素农场模拟")
clock = pygame.time.Clock()

NAME_TRANSLATIONS = {
    'wheat': '小麦',
    'corn': '玉米',
    'tomato': '番茄',
    'carrot': '胡萝卜',
    'potato': '土豆',
    'fertilizer': '肥料',
    'herbicide': '除草剂',
    'watering_can': '浇水壶'
}

def get_chinese_font(size):
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
    ]
    
    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                return pygame.font.Font(font_path, size)
            except:
                continue
    
    return pygame.font.Font(None, size)

class GameDatabase:
    def __init__(self):
        self.db_path = 'farm_game.db'
        self.ensure_db_exists()
    
    def ensure_db_exists(self):
        if not os.path.exists(self.db_path):
            self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        conn = self.get_connection()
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
    
    def get_player_data(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT coins, grid_size FROM player WHERE id = 1')
        result = cursor.fetchone()
        conn.close()
        return result
    
    def update_coins(self, amount):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE player SET coins = coins + ? WHERE id = 1', (amount,))
        conn.commit()
        conn.close()
    
    def get_grid_size(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT grid_size FROM player WHERE id = 1')
        result = cursor.fetchone()[0]
        conn.close()
        return result
    
    def expand_grid(self):
        current_size = self.get_grid_size()
        if current_size >= 6:
            return False
        
        cost = current_size * 100
        coins = self.get_player_data()[0]
        
        if coins < cost:
            return False
        
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE player SET coins = coins - ?, grid_size = grid_size + 1 WHERE id = 1', (cost,))
        
        new_size = current_size + 1
        for x in range(new_size):
            for y in range(new_size):
                if x >= current_size or y >= current_size:
                    cursor.execute('''
                    INSERT OR IGNORE INTO farm_grid (x, y, crop_name, current_stage, watered, has_weed)
                    VALUES (?, ?, NULL, 0, 0, 0)
                    ''', (x, y))
        
        conn.commit()
        conn.close()
        return True
    
    def get_all_crops(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name, seed_price, sell_price, grow_time, stages FROM crops')
        result = cursor.fetchall()
        conn.close()
        return result
    
    def get_crop_info(self, crop_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name, seed_price, sell_price, grow_time, stages FROM crops WHERE name = ?', (crop_name,))
        result = cursor.fetchone()
        conn.close()
        return result
    
    def get_inventory(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT item_type, item_name, quantity FROM inventory')
        result = cursor.fetchall()
        conn.close()
        return result
    
    def get_inventory_item(self, item_type, item_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT quantity FROM inventory WHERE item_type = ? AND item_name = ?', (item_type, item_name))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else 0
    
    def update_inventory(self, item_type, item_name, amount):
        conn = self.get_connection()
        cursor = conn.cursor()
        current = self.get_inventory_item(item_type, item_name)
        
        if current + amount < 0:
            conn.close()
            return False
        
        if current == 0 and amount > 0:
            cursor.execute('''
            INSERT INTO inventory (item_type, item_name, quantity)
            VALUES (?, ?, ?)
            ''', (item_type, item_name, amount))
        else:
            cursor.execute('''
            UPDATE inventory SET quantity = quantity + ?
            WHERE item_type = ? AND item_name = ?
            ''', (amount, item_type, item_name))
        
        conn.commit()
        conn.close()
        return True
    
    def get_farm_grid(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
        SELECT x, y, crop_name, current_stage, watered, has_weed, grow_start_time
        FROM farm_grid
        ''')
        result = cursor.fetchall()
        conn.close()
        return result
    
    def update_farm_tile(self, x, y, **kwargs):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        valid_keys = ['crop_name', 'current_stage', 'watered', 'has_weed', 'grow_start_time']
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in valid_keys:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if updates:
            values.extend([x, y])
            query = f"UPDATE farm_grid SET {', '.join(updates)} WHERE x = ? AND y = ?"
            cursor.execute(query, values)
            conn.commit()
        
        conn.close()
    
    def get_warehouse(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT crop_name, quantity FROM warehouse')
        result = cursor.fetchall()
        conn.close()
        return result
    
    def add_to_warehouse(self, crop_name, quantity):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT quantity FROM warehouse WHERE crop_name = ?', (crop_name,))
        result = cursor.fetchone()
        
        if result:
            cursor.execute('UPDATE warehouse SET quantity = quantity + ? WHERE crop_name = ?', (quantity, crop_name))
        else:
            cursor.execute('INSERT INTO warehouse (crop_name, quantity) VALUES (?, ?)', (crop_name, quantity))
        
        conn.commit()
        conn.close()
    
    def sell_crop(self, crop_name):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT quantity FROM warehouse WHERE crop_name = ?', (crop_name,))
        result = cursor.fetchone()
        
        if not result or result[0] <= 0:
            conn.close()
            return False
        
        crop_info = self.get_crop_info(crop_name)
        if not crop_info:
            conn.close()
            return False
        
        sell_price = crop_info[2]
        quantity = result[0]
        total_earnings = sell_price * quantity
        
        cursor.execute('UPDATE player SET coins = coins + ? WHERE id = 1', (total_earnings,))
        cursor.execute('DELETE FROM warehouse WHERE crop_name = ?', (crop_name,))
        
        conn.commit()
        conn.close()
        return total_earnings

class FarmGame:
    def __init__(self):
        self.db = GameDatabase()
        self.running = True
        self.selected_tool = 'watering_can'
        self.selected_seed = None
        self.current_page = 'main'
        self.font = get_chinese_font(36)
        self.small_font = get_chinese_font(24)
        self.buttons = []
        self.toolbar_buttons = []
        self.shop_items = []
        self.warehouse_items = []
        self.seeds_page_items = []
        self.tools_page_items = []
        self.animation_time = 0
        self.last_update = time.time()
        self.message = ""
        self.message_timer = 0
        
        self.refresh_game_data()
        self.setup_buttons()
    
    def get_translated_name(self, name):
        return NAME_TRANSLATIONS.get(name, name)
    
    def refresh_game_data(self):
        player_data = self.db.get_player_data()
        self.coins = player_data[0]
        self.grid_size = player_data[1]
        self.inventory = self.db.get_inventory()
        self.farm_grid = self.db.get_farm_grid()
        self.crops = self.db.get_all_crops()
        self.warehouse = self.db.get_warehouse()
    
    def setup_buttons(self):
        self.toolbar_buttons = [
            {'rect': pygame.Rect(50, SCREEN_HEIGHT - TOOLBAR_HEIGHT + 20, 80, 60), 'text': '种子', 'action': 'show_seeds', 'color': GREEN},
            {'rect': pygame.Rect(150, SCREEN_HEIGHT - TOOLBAR_HEIGHT + 20, 80, 60), 'text': '道具', 'action': 'show_tools', 'color': ORANGE},
            {'rect': pygame.Rect(250, SCREEN_HEIGHT - TOOLBAR_HEIGHT + 20, 80, 60), 'text': '商店', 'action': 'show_shop', 'color': YELLOW},
            {'rect': pygame.Rect(350, SCREEN_HEIGHT - TOOLBAR_HEIGHT + 20, 80, 60), 'text': '仓库', 'action': 'show_warehouse', 'color': BROWN},
            {'rect': pygame.Rect(450, SCREEN_HEIGHT - TOOLBAR_HEIGHT + 20, 80, 60), 'text': '扩建', 'action': 'expand', 'color': RED},
        ]
        
        self.buttons = [
            {'rect': pygame.Rect(SCREEN_WIDTH - 150, 20, 120, 40), 'text': '返回', 'action': 'back', 'color': GRAY, 'page': 'all'},
        ]
    
    def show_message(self, msg):
        self.message = msg
        self.message_timer = 180
    
    def draw_text(self, text, x, y, color=BLACK, font=None):
        if font is None:
            font = self.font
        text_surface = font.render(text, True, color)
        screen.blit(text_surface, (x, y))
    
    def draw_button(self, button, mouse_pos):
        color = button['color']
        if button['rect'].collidepoint(mouse_pos):
            color = tuple(min(c + 30, 255) for c in color)
        
        pygame.draw.rect(screen, color, button['rect'])
        pygame.draw.rect(screen, BLACK, button['rect'], 2)
        
        text_surface = self.small_font.render(button['text'], True, BLACK)
        text_rect = text_surface.get_rect(center=button['rect'].center)
        screen.blit(text_surface, text_rect)
    
    def draw_top_bar(self):
        pygame.draw.rect(screen, LIGHT_GRAY, (0, 0, SCREEN_WIDTH, TOP_BAR_HEIGHT))
        pygame.draw.line(screen, BLACK, (0, TOP_BAR_HEIGHT), (SCREEN_WIDTH, TOP_BAR_HEIGHT), 2)
        
        self.draw_text(f"金币: {self.coins}", 20, 15, YELLOW)
        
        if self.selected_seed:
            seed_quantity = self.db.get_inventory_item('seed', self.selected_seed)
            translated_seed = self.get_translated_name(self.selected_seed)
            self.draw_text(f"当前种子: {translated_seed} x{seed_quantity}", 200, 15, GREEN)
        elif self.selected_tool:
            translated_tool = self.get_translated_name(self.selected_tool)
            self.draw_text(f"当前工具: {translated_tool}", 200, 15, ORANGE)
        
        if self.message_timer > 0:
            self.draw_text(self.message, SCREEN_WIDTH // 2 - len(self.message) * 8, 15, RED)
            self.message_timer -= 1
    
    def draw_toolbar(self, mouse_pos):
        pygame.draw.rect(screen, DARK_GRAY, (0, SCREEN_HEIGHT - TOOLBAR_HEIGHT, SCREEN_WIDTH, TOOLBAR_HEIGHT))
        pygame.draw.line(screen, BLACK, (0, SCREEN_HEIGHT - TOOLBAR_HEIGHT), (SCREEN_WIDTH, SCREEN_HEIGHT - TOOLBAR_HEIGHT), 2)
        
        for button in self.toolbar_buttons:
            self.draw_button(button, mouse_pos)
    
    def draw_farm_grid(self, mouse_pos):
        grid_width = self.grid_size * TILE_SIZE
        grid_height = self.grid_size * TILE_SIZE
        start_x = GRID_OFFSET_X
        start_y = GRID_OFFSET_Y
        
        for x in range(self.grid_size):
            for y in range(self.grid_size):
                tile_rect = pygame.Rect(
                    start_x + x * TILE_SIZE,
                    start_y + y * TILE_SIZE,
                    TILE_SIZE,
                    TILE_SIZE
                )
                
                tile_data = None
                for tile in self.farm_grid:
                    if tile[0] == x and tile[1] == y:
                        tile_data = tile
                        break
                
                if tile_rect.collidepoint(mouse_pos):
                    pygame.draw.rect(screen, (255, 255, 200), tile_rect)
                else:
                    pygame.draw.rect(screen, BROWN, tile_rect)
                
                pygame.draw.rect(screen, BLACK, tile_rect, 2)
                
                if tile_data:
                    crop_name = tile_data[2]
                    current_stage = tile_data[3]
                    watered = tile_data[4]
                    has_weed = tile_data[5]
                    grow_start_time = tile_data[6]
                    
                    if watered:
                        pygame.draw.rect(screen, (100, 150, 200), tile_rect.inflate(-10, -10))
                    
                    if has_weed:
                        weed_text = self.small_font.render("杂草", True, GREEN)
                        screen.blit(weed_text, (tile_rect.centerx - 20, tile_rect.centery - 10))
                    
                    if crop_name:
                        crop_info = self.db.get_crop_info(crop_name)
                        if crop_info:
                            stages = crop_info[4]
                            grow_time = crop_info[3]
                            
                            if grow_start_time:
                                elapsed = time.time() - grow_start_time
                                progress = min(elapsed / grow_time, 1.0)
                                current_stage = int(progress * (stages - 1))
                            
                            stage_colors = [
                                (144, 238, 144),
                                (100, 200, 100),
                                (50, 180, 50),
                                (34, 139, 34),
                                (0, 100, 0)
                            ]
                            
                            stage_color = stage_colors[min(current_stage, len(stage_colors) - 1)]
                            
                            crop_rect = pygame.Rect(
                                tile_rect.centerx - 15,
                                tile_rect.centery - 15,
                                30,
                                30
                            )
                            pygame.draw.ellipse(screen, stage_color, crop_rect)
                            
                            if current_stage >= stages - 1:
                                harvest_text = self.small_font.render("收获", True, YELLOW)
                                screen.blit(harvest_text, (tile_rect.centerx - 20, tile_rect.centery + 20))
    
    def draw_shop_page(self, mouse_pos):
        self.draw_text("商店", SCREEN_WIDTH // 2 - 50, 80, BLACK)
        
        y_offset = 130
        self.shop_items = []
        
        self.draw_text("种子:", 100, y_offset, GREEN)
        y_offset += 40
        
        for crop in self.crops:
            name, seed_price, sell_price, _, _ = crop
            translated_name = self.get_translated_name(name)
            item_rect = pygame.Rect(120, y_offset, 200, 40)
            
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (200, 255, 200), item_rect)
            else:
                pygame.draw.rect(screen, LIGHT_GRAY, item_rect)
            pygame.draw.rect(screen, BLACK, item_rect, 1)
            
            self.draw_text(f"{translated_name}: 种子{seed_price}金币", item_rect.x + 10, item_rect.y + 10, BLACK, self.small_font)
            
            buy_button = pygame.Rect(item_rect.right + 10, y_offset, 60, 40)
            if buy_button.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (150, 255, 150), buy_button)
            else:
                pygame.draw.rect(screen, GREEN, buy_button)
            pygame.draw.rect(screen, BLACK, buy_button, 1)
            self.draw_text("购买", buy_button.x + 10, buy_button.y + 10, BLACK, self.small_font)
            
            self.shop_items.append({
                'rect': item_rect,
                'buy_rect': buy_button,
                'type': 'seed',
                'name': name,
                'price': seed_price
            })
            
            y_offset += 50
        
        y_offset = 130
        self.draw_text("道具:", 450, y_offset, ORANGE)
        y_offset += 40
        
        tools = [
            {'name': 'fertilizer', 'price': 25, 'desc': '加速生长'},
            {'name': 'herbicide', 'price': 15, 'desc': '清除杂草'}
        ]
        
        for tool in tools:
            translated_name = self.get_translated_name(tool['name'])
            item_rect = pygame.Rect(470, y_offset, 200, 40)
            
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (255, 220, 180), item_rect)
            else:
                pygame.draw.rect(screen, LIGHT_GRAY, item_rect)
            pygame.draw.rect(screen, BLACK, item_rect, 1)
            
            self.draw_text(f"{translated_name}: {tool['price']}金币", item_rect.x + 10, item_rect.y + 10, BLACK, self.small_font)
            
            buy_button = pygame.Rect(item_rect.right + 10, y_offset, 60, 40)
            if buy_button.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (255, 200, 150), buy_button)
            else:
                pygame.draw.rect(screen, ORANGE, buy_button)
            pygame.draw.rect(screen, BLACK, buy_button, 1)
            self.draw_text("购买", buy_button.x + 10, buy_button.y + 10, BLACK, self.small_font)
            
            self.shop_items.append({
                'rect': item_rect,
                'buy_rect': buy_button,
                'type': 'tool',
                'name': tool['name'],
                'price': tool['price']
            })
            
            y_offset += 50
    
    def draw_warehouse_page(self, mouse_pos):
        self.draw_text("仓库", SCREEN_WIDTH // 2 - 50, 80, BLACK)
        
        if not self.warehouse:
            self.draw_text("仓库是空的！", SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2, GRAY)
            return
        
        y_offset = 130
        self.warehouse_items = []
        
        for crop_name, quantity in self.warehouse:
            if quantity <= 0:
                continue
            
            crop_info = self.db.get_crop_info(crop_name)
            if not crop_info:
                continue
            
            translated_name = self.get_translated_name(crop_name)
            sell_price = crop_info[2]
            total_value = sell_price * quantity
            
            item_rect = pygame.Rect(200, y_offset, 300, 50)
            
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (200, 200, 255), item_rect)
            else:
                pygame.draw.rect(screen, LIGHT_GRAY, item_rect)
            pygame.draw.rect(screen, BLACK, item_rect, 2)
            
            self.draw_text(f"{translated_name} x{quantity}", item_rect.x + 20, item_rect.y + 5, BLACK, self.small_font)
            self.draw_text(f"单价: {sell_price} 总价值: {total_value}", item_rect.x + 20, item_rect.y + 25, BLACK, self.small_font)
            
            sell_button = pygame.Rect(item_rect.right + 20, y_offset, 80, 50)
            if sell_button.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (150, 255, 150), sell_button)
            else:
                pygame.draw.rect(screen, GREEN, sell_button)
            pygame.draw.rect(screen, BLACK, sell_button, 2)
            self.draw_text("出售", sell_button.x + 20, sell_button.y + 15, BLACK)
            
            self.warehouse_items.append({
                'rect': item_rect,
                'sell_rect': sell_button,
                'crop_name': crop_name,
                'total_value': total_value
            })
            
            y_offset += 70
    
    def draw_seeds_page(self, mouse_pos):
        self.draw_text("选择种子", SCREEN_WIDTH // 2 - 60, 80, BLACK)
        
        seed_items = [item for item in self.inventory if item[0] == 'seed']
        
        if not seed_items:
            self.draw_text("背包里没有种子！", SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2, GRAY)
            return
        
        y_offset = 130
        self.seeds_page_items = []
        
        for item_type, item_name, quantity in seed_items:
            if quantity <= 0:
                continue
            
            translated_name = self.get_translated_name(item_name)
            item_rect = pygame.Rect(250, y_offset, 300, 60)
            
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (200, 255, 200), item_rect)
            else:
                pygame.draw.rect(screen, LIGHT_GRAY, item_rect)
            pygame.draw.rect(screen, BLACK, item_rect, 2)
            
            if self.selected_seed == item_name:
                pygame.draw.rect(screen, YELLOW, item_rect, 4)
            
            self.draw_text(f"{translated_name} x{quantity}", item_rect.x + 20, item_rect.y + 15, BLACK)
            
            self.seeds_page_items.append({
                'rect': item_rect,
                'type': 'select_seed',
                'name': item_name
            })
            
            y_offset += 80
    
    def draw_tools_page(self, mouse_pos):
        self.draw_text("选择道具", SCREEN_WIDTH // 2 - 60, 80, BLACK)
        
        tool_items = [item for item in self.inventory if item[0] == 'tool']
        
        y_offset = 130
        self.tools_page_items = []
        
        watering_rect = pygame.Rect(250, y_offset, 300, 60)
        if watering_rect.collidepoint(mouse_pos):
            pygame.draw.rect(screen, (180, 220, 255), watering_rect)
        else:
            pygame.draw.rect(screen, LIGHT_GRAY, watering_rect)
        pygame.draw.rect(screen, BLACK, watering_rect, 2)
        
        if self.selected_tool == 'watering_can':
            pygame.draw.rect(screen, YELLOW, watering_rect, 4)
        
        self.draw_text("浇水壶 (无限)", watering_rect.x + 20, watering_rect.y + 15, BLACK)
        
        self.tools_page_items.append({
            'rect': watering_rect,
            'type': 'select_tool',
            'name': 'watering_can'
        })
        
        y_offset += 80
        
        for item_type, item_name, quantity in tool_items:
            if quantity <= 0:
                continue
            
            translated_name = self.get_translated_name(item_name)
            item_rect = pygame.Rect(250, y_offset, 300, 60)
            
            if item_rect.collidepoint(mouse_pos):
                pygame.draw.rect(screen, (255, 220, 180), item_rect)
            else:
                pygame.draw.rect(screen, LIGHT_GRAY, item_rect)
            pygame.draw.rect(screen, BLACK, item_rect, 2)
            
            if self.selected_tool == item_name:
                pygame.draw.rect(screen, YELLOW, item_rect, 4)
            
            self.draw_text(f"{translated_name} x{quantity}", item_rect.x + 20, item_rect.y + 15, BLACK)
            
            self.tools_page_items.append({
                'rect': item_rect,
                'type': 'select_tool',
                'name': item_name
            })
            
            y_offset += 80
    
    def handle_click(self, mouse_pos):
        try:
            for button in self.buttons:
                if button['rect'].collidepoint(mouse_pos):
                    if button['action'] == 'back':
                        self.current_page = 'main'
                        self.refresh_game_data()
                    return
            
            if self.current_page == 'main':
                for button in self.toolbar_buttons:
                    if button['rect'].collidepoint(mouse_pos):
                        action = button['action']
                        if action == 'show_seeds':
                            self.current_page = 'seeds'
                            self.seeds_page_items = []
                        elif action == 'show_tools':
                            self.current_page = 'tools'
                            self.tools_page_items = []
                        elif action == 'show_shop':
                            self.current_page = 'shop'
                            self.shop_items = []
                        elif action == 'show_warehouse':
                            self.current_page = 'warehouse'
                            self.warehouse_items = []
                        elif action == 'expand':
                            cost = self.grid_size * 100
                            if self.grid_size >= 6:
                                self.show_message("农场已达到最大规模！")
                            elif self.coins < cost:
                                self.show_message(f"金币不足！需要 {cost} 金币")
                            else:
                                if self.db.expand_grid():
                                    self.show_message(f"农场扩建成功！花费 {cost} 金币")
                                    self.refresh_game_data()
                        return
                
                grid_width = self.grid_size * TILE_SIZE
                grid_height = self.grid_size * TILE_SIZE
                start_x = GRID_OFFSET_X
                start_y = GRID_OFFSET_Y
                
                if (start_x <= mouse_pos[0] <= start_x + grid_width and
                    start_y <= mouse_pos[1] <= start_y + grid_height):
                    
                    tile_x = (mouse_pos[0] - start_x) // TILE_SIZE
                    tile_y = (mouse_pos[1] - start_y) // TILE_SIZE
                    
                    tile_data = None
                    for tile in self.farm_grid:
                        if tile[0] == tile_x and tile[1] == tile_y:
                            tile_data = tile
                            break
                    
                    if tile_data:
                        crop_name = tile_data[2]
                        current_stage = tile_data[3]
                        watered = tile_data[4]
                        has_weed = tile_data[5]
                        grow_start_time = tile_data[6]
                        
                        is_mature = False
                        if crop_name and grow_start_time:
                            crop_info = self.db.get_crop_info(crop_name)
                            if crop_info:
                                stages = crop_info[4]
                                grow_time = crop_info[3]
                                elapsed = time.time() - grow_start_time
                                progress = min(elapsed / grow_time, 1.0)
                                actual_stage = int(progress * (stages - 1))
                                if actual_stage >= stages - 1:
                                    is_mature = True
                        
                        if is_mature and crop_name:
                            crop_info = self.db.get_crop_info(crop_name)
                            if crop_info:
                                self.db.add_to_warehouse(crop_name, 1)
                                self.db.update_farm_tile(
                                    tile_x, tile_y,
                                    crop_name=None,
                                    current_stage=0,
                                    watered=0,
                                    grow_start_time=None
                                )
                                translated_crop = self.get_translated_name(crop_name)
                                self.show_message(f"收获了 {translated_crop}！已存入仓库")
                                self.refresh_game_data()
                            return
                        
                        if self.selected_seed and not crop_name:
                            seed_quantity = self.db.get_inventory_item('seed', self.selected_seed)
                            if seed_quantity > 0:
                                self.db.update_inventory('seed', self.selected_seed, -1)
                                self.db.update_farm_tile(
                                    tile_x, tile_y,
                                    crop_name=self.selected_seed,
                                    current_stage=0,
                                    grow_start_time=time.time()
                                )
                                translated_seed = self.get_translated_name(self.selected_seed)
                                self.show_message(f"播种了 {translated_seed}！")
                                self.refresh_game_data()
                            else:
                                translated_seed = self.get_translated_name(self.selected_seed)
                                self.show_message(f"{translated_seed} 种子不足！")
                        
                        elif self.selected_tool == 'watering_can':
                            if crop_name and not watered:
                                self.db.update_farm_tile(tile_x, tile_y, watered=1)
                                self.show_message("浇水成功！")
                                self.refresh_game_data()
                            elif not crop_name:
                                self.show_message("这块地还没有种植作物！")
                        
                        elif self.selected_tool == 'fertilizer':
                            if crop_name:
                                fert_quantity = self.db.get_inventory_item('tool', 'fertilizer')
                                if fert_quantity > 0:
                                    self.db.update_inventory('tool', 'fertilizer', -1)
                                    if grow_start_time:
                                        crop_info = self.db.get_crop_info(crop_name)
                                        if crop_info:
                                            grow_time = crop_info[3]
                                            new_start_time = grow_start_time - (grow_time * 0.3)
                                            self.db.update_farm_tile(tile_x, tile_y, grow_start_time=new_start_time)
                                    self.show_message("使用肥料，生长加速！")
                                    self.refresh_game_data()
                                else:
                                    self.show_message("肥料不足！")
                            else:
                                self.show_message("这块地还没有种植作物！")
                        
                        elif self.selected_tool == 'herbicide':
                            if has_weed:
                                herb_quantity = self.db.get_inventory_item('tool', 'herbicide')
                                if herb_quantity > 0:
                                    self.db.update_inventory('tool', 'herbicide', -1)
                                    self.db.update_farm_tile(tile_x, tile_y, has_weed=0)
                                    self.show_message("清除杂草成功！")
                                    self.refresh_game_data()
                                else:
                                    self.show_message("除草剂不足！")
                            else:
                                self.show_message("这块地没有杂草！")
                        
                        elif crop_name:
                            crop_info = self.db.get_crop_info(crop_name)
                            if crop_info:
                                stages = crop_info[4]
                                grow_time = crop_info[3]
                                
                                actual_stage = 0
                                if grow_start_time:
                                    elapsed = time.time() - grow_start_time
                                    progress = min(elapsed / grow_time, 1.0)
                                    actual_stage = int(progress * (stages - 1))
                                
                                if actual_stage >= stages - 1:
                                    self.db.add_to_warehouse(crop_name, 1)
                                    self.db.update_farm_tile(
                                        tile_x, tile_y,
                                        crop_name=None,
                                        current_stage=0,
                                        watered=0,
                                        grow_start_time=None
                                    )
                                    translated_crop = self.get_translated_name(crop_name)
                                    self.show_message(f"收获了 {translated_crop}！已存入仓库")
                                    self.refresh_game_data()
                                else:
                                    translated_crop = self.get_translated_name(crop_name)
                                    self.show_message(f"{translated_crop} 还未成熟...")
            
            elif self.current_page == 'shop':
                if not self.shop_items:
                    self.show_message("请稍候，商品正在加载...")
                    return
                
                for item in self.shop_items:
                    if item and item.get('buy_rect') and item['buy_rect'].collidepoint(mouse_pos):
                        if self.coins >= item.get('price', 0):
                            item_type = item.get('type', 'seed')
                            item_name = item.get('name', '')
                            if item_name:
                                self.db.update_coins(-item['price'])
                                self.db.update_inventory(item_type, item_name, 1)
                                translated_name = self.get_translated_name(item_name)
                                self.show_message(f"购买了 {translated_name}！")
                                self.refresh_game_data()
                        else:
                            self.show_message("金币不足！")
            
            elif self.current_page == 'warehouse':
                if not self.warehouse_items:
                    return
                
                for item in self.warehouse_items:
                    if item and item.get('sell_rect') and item['sell_rect'].collidepoint(mouse_pos):
                        crop_name = item.get('crop_name', '')
                        if crop_name:
                            earnings = self.db.sell_crop(crop_name)
                            if earnings:
                                self.show_message(f"出售成功！获得 {earnings} 金币")
                                self.refresh_game_data()
            
            elif self.current_page == 'seeds':
                if not self.seeds_page_items:
                    return
                
                for item in self.seeds_page_items:
                    if item and item.get('type') == 'select_seed' and item.get('rect') and item['rect'].collidepoint(mouse_pos):
                        item_name = item.get('name', '')
                        if item_name:
                            self.selected_seed = item_name
                            self.selected_tool = None
                            translated_name = self.get_translated_name(item_name)
                            self.show_message(f"选择了种子: {translated_name}")
                            self.current_page = 'main'
            
            elif self.current_page == 'tools':
                if not self.tools_page_items:
                    return
                
                for item in self.tools_page_items:
                    if item and item.get('type') == 'select_tool' and item.get('rect') and item['rect'].collidepoint(mouse_pos):
                        item_name = item.get('name', '')
                        if item_name:
                            self.selected_tool = item_name
                            self.selected_seed = None
                            translated_name = self.get_translated_name(item_name)
                            self.show_message(f"选择了工具: {translated_name}")
                            self.current_page = 'main'
        
        except Exception as e:
            self.show_message(f"操作出错: {str(e)[:30]}")
            print(f"Error in handle_click: {e}")
    
    def update(self):
        current_time = time.time()
        if current_time - self.last_update > 1.0:
            self.last_update = current_time
            self.refresh_game_data()
            
            for tile in self.farm_grid:
                if not tile[2]:
                    import random
                    if random.random() < 0.05:
                        self.db.update_farm_tile(tile[0], tile[1], has_weed=1)
    
    def draw(self, mouse_pos):
        screen.fill((135, 206, 235))
        
        self.draw_top_bar()
        
        if self.current_page == 'main':
            self.draw_farm_grid(mouse_pos)
            self.draw_toolbar(mouse_pos)
        else:
            for button in self.buttons:
                if button['page'] == 'all':
                    self.draw_button(button, mouse_pos)
            
            if self.current_page == 'shop':
                self.draw_shop_page(mouse_pos)
            elif self.current_page == 'warehouse':
                self.draw_warehouse_page(mouse_pos)
            elif self.current_page == 'seeds':
                self.draw_seeds_page(mouse_pos)
            elif self.current_page == 'tools':
                self.draw_tools_page(mouse_pos)
        
        pygame.display.flip()
    
    def run(self):
        while self.running:
            mouse_pos = pygame.mouse.get_pos()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        self.handle_click(mouse_pos)
            
            self.update()
            self.draw(mouse_pos)
            clock.tick(60)
        
        pygame.quit()

if __name__ == '__main__':
    game = FarmGame()
    game.run()

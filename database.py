import sqlite3
import json
from datetime import datetime, timedelta
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'fitness.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Profiles Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS profiles (
        user_id INTEGER PRIMARY KEY,
        age INTEGER NOT NULL,
        gender INTEGER NOT NULL, -- 0: Male, 1: Female
        height INTEGER NOT NULL, -- cm
        weight INTEGER NOT NULL, -- kg
        activity_level INTEGER NOT NULL, -- 0: Sedentary, 1: Light, 2: Moderate, 3: Active, 4: Very Active
        goal INTEGER NOT NULL, -- 0: Lose, 1: Gain, 2: Maintain
        bmi REAL NOT NULL,
        fitness_score REAL DEFAULT 50.0,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    ''')
    
    # Recommendations Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS recommendations (
        user_id INTEGER PRIMARY KEY,
        calories INTEGER NOT NULL,
        protein INTEGER NOT NULL,
        carbs INTEGER NOT NULL,
        fat INTEGER NOT NULL,
        workout_frequency INTEGER NOT NULL,
        workout_intensity TEXT NOT NULL,
        workout_plan TEXT NOT NULL, -- JSON string
        nutrition_plan TEXT NOT NULL, -- JSON string
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    ''')
    
    # Daily Logs Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS daily_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        date TEXT NOT NULL, -- YYYY-MM-DD
        weight REAL,
        calories_consumed INTEGER,
        water_consumed INTEGER, -- ml
        workouts_completed INTEGER DEFAULT 0, -- 0 or 1
        notes TEXT,
        UNIQUE(user_id, date),
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    ''')
    
    conn.commit()
    conn.close()
    print("Database tables initialized successfully!")

# User functions
def register_user(username, email, password_hash):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid
        return user_id
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_user_by_username(username):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user

def get_user_by_id(user_id):
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user

# Profile functions
def save_profile(user_id, age, gender, height, weight, activity_level, goal):
    bmi = round(weight / ((height / 100) ** 2), 1)
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
    INSERT INTO profiles (user_id, age, gender, height, weight, activity_level, goal, bmi, updated_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(user_id) DO UPDATE SET
        age = excluded.age,
        gender = excluded.gender,
        height = excluded.height,
        weight = excluded.weight,
        activity_level = excluded.activity_level,
        goal = excluded.goal,
        bmi = excluded.bmi,
        updated_at = CURRENT_TIMESTAMP
    ''', (user_id, age, gender, height, weight, activity_level, goal, bmi))
    
    conn.commit()
    conn.close()
    return bmi

def get_profile(user_id):
    conn = get_db_connection()
    profile = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return profile

# Recommendation functions
def save_recommendation(user_id, recs):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
    INSERT INTO recommendations (user_id, calories, protein, carbs, fat, workout_frequency, workout_intensity, workout_plan, nutrition_plan, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(user_id) DO UPDATE SET
        calories = excluded.calories,
        protein = excluded.protein,
        carbs = excluded.carbs,
        fat = excluded.fat,
        workout_frequency = excluded.workout_frequency,
        workout_intensity = excluded.workout_intensity,
        workout_plan = excluded.workout_plan,
        nutrition_plan = excluded.nutrition_plan,
        created_at = CURRENT_TIMESTAMP
    ''', (
        user_id, 
        recs['calories'], 
        recs['protein'], 
        recs['carbs'], 
        recs['fat'], 
        recs['workout_frequency'], 
        recs['workout_intensity'],
        json.dumps(recs['workout_plan']),
        json.dumps(recs['nutrition_plan'])
    ))
    
    conn.commit()
    conn.close()

def get_recommendation(user_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM recommendations WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    if row:
        res = dict(row)
        res['workout_plan'] = json.loads(res['workout_plan'])
        res['nutrition_plan'] = json.loads(res['nutrition_plan'])
        return res
    return None

# Logging functions
def log_daily_stats(user_id, date, weight=None, calories_consumed=None, water_consumed=None, workouts_completed=None, notes=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # We select current values if some arguments are omitted to support partial updates
    existing = cursor.execute("SELECT * FROM daily_logs WHERE user_id = ? AND date = ?", (user_id, date)).fetchone()
    
    if existing:
        w = weight if weight is not None else existing['weight']
        c = calories_consumed if calories_consumed is not None else existing['calories_consumed']
        wt = water_consumed if water_consumed is not None else existing['water_consumed']
        wo = workouts_completed if workouts_completed is not None else existing['workouts_completed']
        n = notes if notes is not None else existing['notes']
        
        cursor.execute('''
        UPDATE daily_logs 
        SET weight = ?, calories_consumed = ?, water_consumed = ?, workouts_completed = ?, notes = ?
        WHERE user_id = ? AND date = ?
        ''', (w, c, wt, wo, n, user_id, date))
    else:
        cursor.execute('''
        INSERT INTO daily_logs (user_id, date, weight, calories_consumed, water_consumed, workouts_completed, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, date, weight, calories_consumed, water_consumed, workouts_completed or 0, notes))
        
    conn.commit()
    conn.close()
    
    # Recalculate and update the Fitness Score
    update_fitness_score(user_id)

def get_logs_for_analytics(user_id, limit=30):
    conn = get_db_connection()
    # Sort logs ascendingly by date to plot nicely in charts
    logs = conn.execute('''
    SELECT * FROM daily_logs 
    WHERE user_id = ? 
    ORDER BY date DESC 
    LIMIT ?
    ''', (user_id, limit)).fetchall()
    conn.close()
    # Return chronologically sorted (ascending)
    return [dict(log) for log in reversed(logs)]

def update_fitness_score(user_id):
    """
    Dynamically calculates a fitness score (0-100) based on logging compliance:
    - Base score: 40 points
    - Logging consistency (last 7 days): up to 15 points
    - Calorie target compliance (within 15% range of recommended): up to 15 points
    - Hydration target compliance (average > 2000ml): up to 15 points
    - Workout compliance (workouts logged match frequency/intensity): up to 15 points
    """
    conn = get_db_connection()
    
    profile = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
    recs = conn.execute("SELECT * FROM recommendations WHERE user_id = ?", (user_id,)).fetchone()
    
    if not profile or not recs:
        conn.close()
        return 50.0 # default
        
    # Get last 7 days of logs
    today = datetime.now().date()
    date_list = [(today - timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
    
    placeholders = ','.join('?' for _ in date_list)
    query = f"SELECT * FROM daily_logs WHERE user_id = ? AND date IN ({placeholders})"
    logs = conn.execute(query, [user_id] + date_list).fetchall()
    
    logged_days = len(logs)
    
    # 1. Consistency Score (Max 15)
    consistency_points = min(15, logged_days * 2.2) # logging 7 days gives ~15 points
    
    # 2. Calorie Compliance (Max 15)
    cal_points = 0
    if logged_days > 0:
        target_cal = recs['calories']
        cal_deviations = []
        for log in logs:
            c = log['calories_consumed']
            if c:
                dev = abs(c - target_cal) / target_cal
                cal_deviations.append(dev)
        if cal_deviations:
            avg_deviation = sum(cal_deviations) / len(cal_deviations)
            if avg_deviation <= 0.10: # within 10%
                cal_points = 15
            elif avg_deviation <= 0.20: # within 20%
                cal_points = 10
            elif avg_deviation <= 0.30: # within 30%
                cal_points = 5
                
    # 3. Water Intake Compliance (Max 15)
    water_points = 0
    if logged_days > 0:
        avg_water = sum((log['water_consumed'] or 0) for log in logs) / logged_days
        if avg_water >= 2500:
            water_points = 15
        elif avg_water >= 1500:
            water_points = 10
        elif avg_water >= 1000:
            water_points = 5
            
    # 4. Workout Target Compliance (Max 15)
    workout_points = 0
    if logged_days > 0:
        workouts_completed = sum((log['workouts_completed'] or 0) for log in logs)
        target_freq = recs['workout_frequency']
        # target_freq is weekly, workouts_completed is sum in last 7 days
        compliance_ratio = workouts_completed / target_freq if target_freq > 0 else 1
        workout_points = min(15, round(compliance_ratio * 15))

    fitness_score = 40.0 + consistency_points + cal_points + water_points + workout_points
    fitness_score = round(min(100.0, max(0.0, fitness_score)), 1)
    
    # Save the updated score
    conn.execute(
        "UPDATE profiles SET fitness_score = ? WHERE user_id = ?",
        (fitness_score, user_id)
    )
    conn.commit()
    conn.close()
    
    return fitness_score

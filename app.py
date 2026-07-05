from flask import Flask, request, jsonify, session, render_template
from werkzeug.security import generate_password_hash, check_password_hash
import database as db
from ml_engine import MLEngine
import subprocess
import os
import sys
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Initialize database
db.init_db()

# Initialize ML Engine
ml_engine = MLEngine()

# Helper decorator for API authentication
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Unauthorized. Please login.'}), 410
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def home():
    return render_template('index.html')

# Auth API endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not username or not email or not password:
        return jsonify({'error': 'All fields are required.'}), 400

    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters long.'}), 400

    password_hash = generate_password_hash(password)
    user_id = db.register_user(username, email, password_hash)

    if user_id is None:
        return jsonify({'error': 'Username or Email already exists.'}), 400

    session['user_id'] = user_id
    session['username'] = username
    return jsonify({'success': 'User registered successfully', 'user_id': user_id, 'username': username})

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password are required.'}), 400

    user = db.get_user_by_username(username)
    if user is None or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Invalid credentials.'}), 401

    session['user_id'] = user['id']
    session['username'] = user['username']
    return jsonify({'success': 'Login successful', 'user_id': user['id'], 'username': user['username']})

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': 'Logged out successfully'})

@app.route('/api/auth/me', methods=['GET'])
def get_me():
    if 'user_id' in session:
        return jsonify({
            'logged_in': True,
            'user_id': session['user_id'],
            'username': session['username']
        })
    return jsonify({'logged_in': False})

# Health Profile and Recommendations API
@app.route('/api/profile', methods=['GET', 'POST'])
@login_required
def profile_api():
    user_id = session['user_id']
    
    if request.method == 'POST':
        data = request.get_json() or {}
        try:
            age = int(data.get('age'))
            gender = int(data.get('gender'))
            height = int(data.get('height'))
            weight = int(data.get('weight'))
            activity_level = int(data.get('activity_level'))
            goal = int(data.get('goal'))
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid inputs. Please check your data types.'}), 400
            
        if age <= 0 or height <= 0 or weight <= 0:
            return jsonify({'error': 'Measurements must be greater than zero.'}), 400
            
        # Save or update profile in DB and calculate BMI
        bmi = db.save_profile(user_id, age, gender, height, weight, activity_level, goal)
        
        # Prepare data for ML recommendation
        profile_data = {
            'age': age,
            'gender': gender,
            'height': height,
            'weight': weight,
            'activity_level': activity_level,
            'goal': goal,
            'bmi': bmi
        }
        
        # Run ML engine prediction
        recs = ml_engine.predict(profile_data)
        
        # Save recommendations to database
        db.save_recommendation(user_id, recs)
        
        # Update fitness score
        fitness_score = db.update_fitness_score(user_id)
        
        return jsonify({
            'success': 'Profile updated and recommendations generated',
            'profile': {
                'age': age,
                'gender': gender,
                'height': height,
                'weight': weight,
                'activity_level': activity_level,
                'goal': goal,
                'bmi': bmi,
                'fitness_score': fitness_score
            },
            'recommendations': recs
        })
        
    else: # GET
        profile_row = db.get_profile(user_id)
        if not profile_row:
            return jsonify({'profile': None, 'recommendations': None})
            
        profile = dict(profile_row)
        recs = db.get_recommendation(user_id)
        
        return jsonify({
            'profile': profile,
            'recommendations': recs
        })

# Daily Logs API
@app.route('/api/logs', methods=['GET', 'POST'])
@login_required
def logs_api():
    user_id = session['user_id']
    
    if request.method == 'POST':
        data = request.get_json() or {}
        date_str = data.get('date') or datetime.now().strftime('%Y-%m-%d')
        
        # Extract inputs, default to None if not sent (supports partial logs)
        weight = data.get('weight')
        calories_consumed = data.get('calories_consumed')
        water_consumed = data.get('water_consumed')
        workouts_completed = data.get('workouts_completed')
        notes = data.get('notes', '').strip()
        
        try:
            weight = float(weight) if weight is not None and weight != '' else None
            calories_consumed = int(calories_consumed) if calories_consumed is not None and calories_consumed != '' else None
            water_consumed = int(water_consumed) if water_consumed is not None and water_consumed != '' else None
            workouts_completed = int(workouts_completed) if workouts_completed is not None and workouts_completed != '' else None
        except ValueError:
            return jsonify({'error': 'Invalid numeric values for log entry.'}), 400
            
        db.log_daily_stats(
            user_id=user_id,
            date=date_str,
            weight=weight,
            calories_consumed=calories_consumed,
            water_consumed=water_consumed,
            workouts_completed=workouts_completed,
            notes=notes
        )
        
        # Get updated fitness score
        fitness_score = db.update_fitness_score(user_id)
        
        return jsonify({
            'success': 'Daily log updated successfully',
            'fitness_score': fitness_score
        })
        
    else: # GET
        limit = request.args.get('limit', 7, type=int)
        logs = db.get_logs_for_analytics(user_id, limit=limit)
        
        # Fetch targets for comparison
        recs = db.get_recommendation(user_id)
        target_calories = recs['calories'] if recs else 2000
        target_water = 2500 # standard
        
        # Add summary stats
        summary = {
            'avg_calories': 0,
            'avg_water': 0,
            'last_weight': 0,
            'workouts_logged': 0
        }
        
        if logs:
            cals = [l['calories_consumed'] for l in logs if l['calories_consumed'] is not None]
            waters = [l['water_consumed'] for l in logs if l['water_consumed'] is not None]
            weights = [l['weight'] for l in logs if l['weight'] is not None]
            workouts = [l['workouts_completed'] for l in logs if l['workouts_completed'] is not None]
            
            summary['avg_calories'] = round(sum(cals) / len(cals)) if cals else 0
            summary['avg_water'] = round(sum(waters) / len(waters)) if waters else 0
            summary['last_weight'] = weights[-1] if weights else (db.get_profile(user_id)['weight'] if db.get_profile(user_id) else 0)
            summary['workouts_logged'] = sum(workouts) if workouts else 0

        return jsonify({
            'logs': logs,
            'target_calories': target_calories,
            'target_water': target_water,
            'summary': summary
        })

# Dynamic Model Re-training Endpoint
@app.route('/api/ml/train', methods=['POST'])
@login_required
def train_ml():
    try:
        script_path = os.path.join(os.path.dirname(__file__), 'train_model.py')
        result = subprocess.run([sys.executable, script_path], capture_output=True, text=True)
        if result.returncode == 0:
            # Reload models
            ml_engine.load_models()
            return jsonify({'success': 'ML Models trained successfully!', 'output': result.stdout})
        else:
            return jsonify({'error': 'Training script failed', 'details': result.stderr}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Ensure templates and static folders exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    app.run(host='0.0.0.0', port=5000, debug=True)

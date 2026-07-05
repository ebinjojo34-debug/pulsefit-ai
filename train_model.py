import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
import joblib
import os

# Create directory to store models if it doesn't exist
os.makedirs('models', exist_ok=True)

# 1. Generate Synthetic Data
np.random.seed(42)
num_samples = 1500

# Features
ages = np.random.randint(18, 70, size=num_samples)
genders = np.random.choice([0, 1], size=num_samples) # 0: Male, 1: Female

# Heights in cm (correlated with gender)
heights = np.where(genders == 0, 
                   np.random.normal(176, 7, size=num_samples), 
                   np.random.normal(162, 6, size=num_samples)).astype(int)

# Weights in kg (correlated with gender and height)
weights = np.where(genders == 0,
                   np.random.normal(82, 12, size=num_samples),
                   np.random.normal(68, 10, size=num_samples)).astype(int)

# Activity level (0: sedentary, 1: light, 2: moderate, 3: active, 4: very_active)
activity_levels = np.random.choice([0, 1, 2, 3, 4], size=num_samples, p=[0.2, 0.3, 0.3, 0.15, 0.05])

# Goals (0: lose_weight, 1: gain_muscle, 2: maintain)
goals = np.random.choice([0, 1, 2], size=num_samples, p=[0.4, 0.4, 0.2])

# Calculate BMI
bmis = np.round(weights / ((heights / 100) ** 2), 1)

# Generate Labels based on physical formulas
target_calories = []
protein_g = []
carb_g = []
fat_g = []
workout_frequency = []
workout_intensity = []

activity_multipliers = {0: 1.2, 1: 1.375, 2: 1.55, 3: 1.725, 4: 1.9}

for i in range(num_samples):
    # Mifflin-St Jeor Formula for BMR
    if genders[i] == 0:
        bmr = 10 * weights[i] + 6.25 * heights[i] - 5 * ages[i] + 5
    else:
        bmr = 10 * weights[i] + 6.25 * heights[i] - 5 * ages[i] - 161
        
    tdee = bmr * activity_multipliers[activity_levels[i]]
    
    # Adjust for goal
    if goals[i] == 0: # lose weight
        cal = tdee - 500
        cal = max(cal, 1200) # Safety floor
        # Higher protein to preserve lean mass during deficit
        prot = 2.2 * weights[i]
        fat = (cal * 0.25) / 9
    elif goals[i] == 1: # gain muscle
        cal = tdee + 300
        prot = 2.0 * weights[i]
        fat = (cal * 0.25) / 9
    else: # maintain
        cal = tdee
        prot = 1.6 * weights[i]
        fat = (cal * 0.30) / 9
        
    # Carbs fill the remainder
    carb = (cal - (prot * 4 + fat * 9)) / 4
    if carb < 50: # Ensure minimum carbs
        carb = 50
        cal = prot * 4 + fat * 9 + carb * 4
        
    # Add minor noise to make it realistic for ML
    cal_noise = np.random.normal(0, 30)
    cal += cal_noise
    prot += np.random.normal(0, 5)
    carb += np.random.normal(0, 8)
    fat += np.random.normal(0, 3)
    
    # Cap values
    cal = round(max(cal, 1000))
    prot = round(max(prot, 40))
    carb = round(max(carb, 50))
    fat = round(max(fat, 30))
    
    target_calories.append(cal)
    protein_g.append(prot)
    carb_g.append(carb)
    fat_g.append(fat)
    
    # Workout frequency (3-6 days/week)
    freq = 3
    if activity_levels[i] >= 3:
        freq = np.random.choice([5, 6])
    elif activity_levels[i] == 2:
        freq = np.random.choice([4, 5])
    elif activity_levels[i] == 1:
        freq = np.random.choice([3, 4])
    else:
        freq = 3
        
    if goals[i] == 1 and freq < 4: # muscle gain benefits from frequency
        freq += 1
        
    workout_frequency.append(freq)
    
    # Workout intensity (0: Low, 1: Medium, 2: High)
    if ages[i] > 55 or bmis[i] > 33 or activity_levels[i] == 0:
        intensity = 0 # Low
    elif ages[i] < 35 and activity_levels[i] >= 3 and bmis[i] < 28:
        intensity = 2 # High
    else:
        intensity = 1 # Medium
        
    workout_intensity.append(intensity)

# 2. Train Models
df = pd.DataFrame({
    'age': ages,
    'gender': genders,
    'height': heights,
    'weight': weights,
    'activity_level': activity_levels,
    'goal': goals,
    'bmi': bmis,
    'target_calories': target_calories,
    'protein_g': protein_g,
    'carb_g': carb_g,
    'fat_g': fat_g,
    'workout_frequency': workout_frequency,
    'workout_intensity': workout_intensity
})

X = df[['age', 'gender', 'height', 'weight', 'activity_level', 'goal', 'bmi']]
y_nutrition = df[['target_calories', 'protein_g', 'carb_g', 'fat_g']]
y_workout = df[['workout_frequency', 'workout_intensity']]

# Nutrition Model (Multi-output Regression)
X_train_n, X_test_n, y_train_n, y_test_n = train_test_split(X, y_nutrition, test_size=0.2, random_state=42)
nutrition_model = Pipeline([
    ('scaler', StandardScaler()),
    ('regressor', RandomForestRegressor(n_estimators=100, random_state=42))
])
nutrition_model.fit(X_train_n, y_train_n)

# Workout Model (Multi-output Classification or Separate Classifiers)
# We train separate classifiers for frequency and intensity
X_train_w, X_test_w, y_train_w, y_test_w = train_test_split(X, y_workout, test_size=0.2, random_state=42)

workout_freq_model = Pipeline([
    ('scaler', StandardScaler()),
    ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
])
workout_freq_model.fit(X_train_w, y_train_w['workout_frequency'])

workout_int_model = Pipeline([
    ('scaler', StandardScaler()),
    ('classifier', RandomForestClassifier(n_estimators=100, random_state=42))
])
workout_int_model.fit(X_train_w, y_train_w['workout_intensity'])

# Save models
joblib.dump(nutrition_model, 'models/nutrition_model.joblib')
joblib.dump(workout_freq_model, 'models/workout_freq_model.joblib')
joblib.dump(workout_int_model, 'models/workout_int_model.joblib')

print("Models successfully trained and saved in 'models/' directory!")
print(f"Data shape: {df.shape}")
print(f"Nutrition Model Train Score: {nutrition_model.score(X_train_n, y_train_n):.4f}")
print(f"Nutrition Model Test Score: {nutrition_model.score(X_test_n, y_test_n):.4f}")

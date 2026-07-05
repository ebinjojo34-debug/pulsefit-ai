import joblib
import pandas as pd
import numpy as np
import os

# Paths to saved models
NUTRITION_MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'nutrition_model.joblib')
FREQ_MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'workout_freq_model.joblib')
INTENSITY_MODEL_PATH = os.path.join(os.path.dirname(__file__), 'models', 'workout_int_model.joblib')

class MLEngine:
    def __init__(self):
        self.nutrition_model = None
        self.freq_model = None
        self.intensity_model = None
        self.load_models()

    def load_models(self):
        try:
            if os.path.exists(NUTRITION_MODEL_PATH):
                self.nutrition_model = joblib.load(NUTRITION_MODEL_PATH)
            if os.path.exists(FREQ_MODEL_PATH):
                self.freq_model = joblib.load(FREQ_MODEL_PATH)
            if os.path.exists(INTENSITY_MODEL_PATH):
                self.intensity_model = joblib.load(INTENSITY_MODEL_PATH)
        except Exception as e:
            print(f"Error loading models: {e}")

    def is_trained(self):
        return self.nutrition_model is not None and self.freq_model is not None and self.intensity_model is not None

    def predict(self, profile):
        """
        profile: dict with keys:
            - age (int)
            - gender (int) (0: Male, 1: Female)
            - height (int) (cm)
            - weight (int) (kg)
            - activity_level (int) (0-4)
            - goal (int) (0: Lose weight, 1: Gain muscle, 2: Maintain)
            - bmi (float)
        """
        if not self.is_trained():
            # Return rule-based fallback if models are not trained yet
            return self._fallback_recommendation(profile)

        # Prepare input data matching feature names
        features = pd.DataFrame([{
            'age': profile['age'],
            'gender': profile['gender'],
            'height': profile['height'],
            'weight': profile['weight'],
            'activity_level': profile['activity_level'],
            'goal': profile['goal'],
            'bmi': profile['bmi']
        }])

        try:
            # Predict nutrition targets
            nutr_preds = self.nutrition_model.predict(features)[0]
            calories = int(round(nutr_preds[0]))
            protein = int(round(nutr_preds[1]))
            carbs = int(round(nutr_preds[2]))
            fat = int(round(nutr_preds[3]))

            # Predict workout targets
            freq = int(self.freq_model.predict(features)[0])
            intensity_val = int(self.intensity_model.predict(features)[0])
            
            intensity_map = {0: 'Low', 1: 'Medium', 2: 'High'}
            intensity = intensity_map.get(intensity_val, 'Medium')

            # Build full recommendations plans
            workout_plan = self._generate_workout_plan(profile['goal'], freq, intensity)
            nutrition_plan = self._generate_nutrition_plan(profile['goal'], calories, protein, carbs, fat)

            return {
                'calories': calories,
                'protein': protein,
                'carbs': carbs,
                'fat': fat,
                'workout_frequency': freq,
                'workout_intensity': intensity,
                'workout_plan': workout_plan,
                'nutrition_plan': nutrition_plan
            }
        except Exception as e:
            print(f"Prediction error: {e}. Falling back...")
            return self._fallback_recommendation(profile)

    def _fallback_recommendation(self, profile):
        # Traditional Mifflin-St Jeor math
        weight, height, age, gender = profile['weight'], profile['height'], profile['age'], profile['gender']
        if gender == 0:
            bmr = 10 * weight + 6.25 * height - 5 * age + 5
        else:
            bmr = 10 * weight + 6.25 * height - 5 * age - 161

        activity_multipliers = {0: 1.2, 1: 1.375, 2: 1.55, 3: 1.725, 4: 1.9}
        mult = activity_multipliers.get(profile['activity_level'], 1.2)
        tdee = bmr * mult

        goal = profile['goal']
        if goal == 0: # Lose
            calories = max(1200, int(tdee - 500))
            protein = int(2.0 * weight)
            fat = int((calories * 0.25) / 9)
        elif goal == 1: # Gain
            calories = int(tdee + 300)
            protein = int(2.2 * weight)
            fat = int((calories * 0.25) / 9)
        else: # Maintain
            calories = int(tdee)
            protein = int(1.6 * weight)
            fat = int((calories * 0.30) / 9)

        carbs = int((calories - (protein * 4 + fat * 9)) / 4)
        carbs = max(50, carbs)

        freq = 3 + (profile['activity_level'] // 2)
        if goal == 1:
            freq = max(4, freq)
            
        intensity = 'Medium'
        if profile['age'] > 55 or profile['bmi'] > 33:
            intensity = 'Low'
        elif profile['age'] < 35 and profile['activity_level'] >= 3:
            intensity = 'High'

        return {
            'calories': calories,
            'protein': protein,
            'carbs': carbs,
            'fat': fat,
            'workout_frequency': freq,
            'workout_intensity': intensity,
            'workout_plan': self._generate_workout_plan(goal, freq, intensity),
            'nutrition_plan': self._generate_nutrition_plan(goal, calories, protein, carbs, fat)
        }

    def _generate_workout_plan(self, goal, freq, intensity):
        plans = {
            # Goal: Lose weight (0)
            0: {
                'Low': [
                    {"day": "Day 1", "type": "Steady-State Cardio", "duration": "30 mins", "exercises": ["Brisk walking or light cycling (Zone 2)", "Deep core activation (Planks, bird-dogs)"]},
                    {"day": "Day 2", "type": "Rest", "duration": "-", "exercises": ["Stretching / Mobility flow"]},
                    {"day": "Day 3", "type": "Full Body Resistance", "duration": "40 mins", "exercises": ["Bodyweight squats (3x12)", "Wall push-ups (3x10)", "Dumbbell rows (3x12)", "Glute bridges (3x15)"]},
                    {"day": "Day 4", "type": "Rest", "duration": "-", "exercises": ["Rest and recovery"]},
                    {"day": "Day 5", "type": "LISS Cardio & Core", "duration": "35 mins", "exercises": ["Incline walking or swimming (Zone 2)", "Abdominal crunches (3x15)", "Side plank holds"]}
                ],
                'Medium': [
                    {"day": "Day 1", "type": "HIIT & Cardio", "duration": "30 mins", "exercises": ["Interval sprints (30s sprint/60s walk x 10)", "Jumping jacks", "Kettlebell swings (4x15)"]},
                    {"day": "Day 2", "type": "Upper Body Strength", "duration": "45 mins", "exercises": ["Dumbbell bench press (3x10)", "Lat pulldowns (3x12)", "Shoulder press (3x10)", "Bicep curls & tricep extensions"]},
                    {"day": "Day 3", "type": "Rest", "duration": "-", "exercises": ["Rest / Active Recovery Walk"]},
                    {"day": "Day 4", "type": "Lower Body Strength", "duration": "45 mins", "exercises": ["Goblet squats (3x12)", "Romanian deadlifts (3x10)", "Walking lunges (3x12 steps)", "Calf raises"]},
                    {"day": "Day 5", "type": "Full Body Metabolic Circuit", "duration": "40 mins", "exercises": ["Burpees (4x10)", "Push-ups (4x12)", "Plank-to-pushups (4x10)", "Mountain climbers (4x30s)"]}
                ],
                'High': [
                    {"day": "Day 1", "type": "High Intensity Interval Sprinting", "duration": "30 mins", "exercises": ["Hill sprints or rowing intervals", "Medicine ball slams (4x15)", "Box jumps (3x10)"]},
                    {"day": "Day 2", "type": "Push Strength Day", "duration": "50 mins", "exercises": ["Barbell bench press (4x8)", "Overhead press (4x8)", "Incline DB press (3x10)", "Tricep dips (3x12)"]},
                    {"day": "Day 3", "type": "Pull Strength Day", "duration": "50 mins", "exercises": ["Deadlifts (4x5)", "Barbell rows (4x8)", "Pull-ups (4x max reps)", "Face pulls (3x15)", "Hammer curls"]},
                    {"day": "Day 4", "type": "Rest & Stretch", "duration": "-", "exercises": ["Dynamic yoga flow / active foam rolling"]},
                    {"day": "Day 5", "type": "Legs Hypertrophy", "duration": "60 mins", "exercises": ["Barbell back squats (4x8)", "Leg press (3x12)", "Bulgarian split squats (3x10 each)", "Lying leg curls (3x12)"]},
                    {"day": "Day 6", "type": "Metabolic Conditioning (MetCon)", "duration": "40 mins", "exercises": ["Crossfit style AMRAP: 5 pullups, 10 pushups, 15 squats in 20 minutes", "500m row time-trial"]}
                ]
            },
            # Goal: Gain Muscle (1)
            1: {
                'Low': [
                    {"day": "Day 1", "type": "Full Body Strength", "duration": "45 mins", "exercises": ["DB Goblet Squats (3x10)", "DB Chest Press (3x10)", "Lat Pulldown (3x12)", "Leg Press (3x12)"]},
                    {"day": "Day 2", "type": "Rest", "duration": "-", "exercises": ["Mobility / Foam Rolling"]},
                    {"day": "Day 3", "type": "Full Body Strength", "duration": "45 mins", "exercises": ["Romanian Deadlifts (3x10)", "DB Shoulder Press (3x10)", "Seated Cable Rows (3x12)", "Calf Raises (3x15)"]},
                    {"day": "Day 4", "type": "Rest", "duration": "-", "exercises": ["Rest"]},
                    {"day": "Day 5", "type": "Upper Body Focus", "duration": "45 mins", "exercises": ["Push-ups (3x12)", "DB Incline Flies (3x12)", "Bicep Curls (3x10)", "Tricep Pushdowns (3x12)"]}
                ],
                'Medium': [
                    {"day": "Day 1", "type": "Upper Body Push", "duration": "50 mins", "exercises": ["Flat DB Press (4x10)", "Seated DB Shoulder Press (3x10)", "Incline DB Flyes (3x12)", "Cable Tricep Extensions (3x12)"]},
                    {"day": "Day 2", "type": "Upper Body Pull", "duration": "50 mins", "exercises": ["Lat Pulldowns (4x10)", "Seated Cable Rows (3x12)", "DB Shrugs (3x12)", "Barbell Bicep Curls (3x10)"]},
                    {"day": "Day 3", "type": "Rest Day", "duration": "-", "exercises": ["Rest / Stretching"]},
                    {"day": "Day 4", "type": "Lower Body (Legs/Core)", "duration": "50 mins", "exercises": ["Squats (Barbell or DB) (4x8)", "Romanian Deadlifts (4x10)", "Leg Extensions (3x12)", "Hanging Knee Raises (3x15)"]},
                    {"day": "Day 5", "type": "Weakness/Arm Hypertrophy", "duration": "45 mins", "exercises": ["Close grip bench press (3x10)", "Preacher curls (3x12)", "Lateral raises (4x15)", "Cable face pulls (3x15)"]}
                ],
                'High': [
                    {"day": "Day 1", "type": "Push (Chest/Shoulders/Triceps)", "duration": "60 mins", "exercises": ["Barbell Bench Press (4x6-8)", "Overhead Barbell Press (4x8)", "Incline DB Press (3x10)", "Lateral Raises (4x12)", "Tricep Overhead Extensions (3x10)"]},
                    {"day": "Day 2", "type": "Pull (Back/Biceps)", "duration": "60 mins", "exercises": ["Deadlifts (4x5)", "Weighted Pull-ups (4x8)", "Bent-Over Rows (3x10)", "Face Pulls (3x15)", "Incline DB Bicep Curls (3x12)"]},
                    {"day": "Day 3", "type": "Legs (Quads/Hamstrings/Calves)", "duration": "60 mins", "exercises": ["Barbell Squats (4x6-8)", "Romanian Deadlifts (4x8)", "Leg Press (3x12)", "Lying Leg Curls (3x12)", "Standing Calf Raises (4x15)"]},
                    {"day": "Day 4", "type": "Rest Day", "duration": "-", "exercises": ["Deep stretching / active recovery"]},
                    {"day": "Day 5", "type": "Upper Body Hypertrophy", "duration": "60 mins", "exercises": ["Incline Barbell Bench (4x10)", "Chest Supported Rows (4x10)", "Dumbbell Lateral Raises (4x15)", "Hammer Curls (3x12)", "Tricep Rope Pushdowns (3x12)"]},
                    {"day": "Day 6", "type": "Legs Hypertrophy & Abs", "duration": "50 mins", "exercises": ["Bulgarian Split Squats (3x10 each)", "Leg Extensions (3x15)", "Seated Calf Raises (3x15)", "Ab Rollouts (3x12)", "Cable Crunches (3x15)"]}
                ]
            },
            # Goal: Maintain (2)
            2: {
                'Low': [
                    {"day": "Day 1", "type": "Full Body Mobility & Strength", "duration": "40 mins", "exercises": ["Bodyweight squats (3x15)", "Knee pushups (3x12)", "Stretching routine (15 mins)", "Bird-dogs (3x10)"]},
                    {"day": "Day 2", "type": "Steady Cardio", "duration": "30 mins", "exercises": ["Cycling or brisk walk"]},
                    {"day": "Day 3", "type": "Rest & Recovery", "duration": "-", "exercises": ["Rest"]},
                    {"day": "Day 4", "type": "Full Body Resistance", "duration": "40 mins", "exercises": ["DB Rows (3x12)", "Glute bridges (3x15)", "Plank holds (3x45s)", "DB curls (3x12)"]}
                ],
                'Medium': [
                    {"day": "Day 1", "type": "Upper Body Conditioning", "duration": "45 mins", "exercises": ["Pushups (3x15)", "Pullups or pulldowns (3x10)", "DB Overhead Press (3x10)", "Dumbbell curls (3x12)"]},
                    {"day": "Day 2", "type": "Steady Cardio (Zone 2)", "duration": "40 mins", "exercises": ["Running, swimming or rowing (Moderate pace)"]},
                    {"day": "Day 3", "type": "Rest", "duration": "-", "exercises": ["Stretching & Foam rolling"]},
                    {"day": "Day 4", "type": "Lower Body & Core", "duration": "45 mins", "exercises": ["Goblet squats (3x12)", "Romanian Deadlifts (3x10)", "Planks & Side planks", "Calf raises (3x15)"]},
                    {"day": "Day 5", "type": "Active Recovery Yoga", "duration": "30 mins", "exercises": ["Vinyasa flow yoga for core and balance"]}
                ],
                'High': [
                    {"day": "Day 1", "type": "Full Body Strength", "duration": "60 mins", "exercises": ["Barbell Squats (4x8)", "Bench Press (4x8)", "Pendlay Rows (4x8)", "Plank (3x60s)"]},
                    {"day": "Day 2", "type": "Aerobic Capacity", "duration": "45 mins", "exercises": ["5k Run (tempo pace)", "Core stabilization circuit"]},
                    {"day": "Day 3", "type": "Push/Pull Conditioning", "duration": "50 mins", "exercises": ["Overhead press (3x10)", "Chinups (3x max)", "Dips (3x12)", "DB Bicep curls (3x12)"]},
                    {"day": "Day 4", "type": "Rest", "duration": "-", "exercises": ["Yoga / Stretching"]},
                    {"day": "Day 5", "type": "HIIT and Athletic Conditioning", "duration": "40 mins", "exercises": ["Burpees, thrusters, and kettlebell swings (5 rounds)", "300m rowing sprints"]}
                ]
            }
        }
        
        # Filter workout plan based on the frequency
        full_plan = plans[goal][intensity]
        
        # Select first 'freq' days from full_plan. If freq is larger than full_plan length, we loop or adjust
        res_plan = []
        days_added = 0
        
        # We make sure to insert Rest days intelligently if needed
        # Just slice/match the days
        for i, item in enumerate(full_plan):
            if days_added >= freq and item['type'] != "Rest":
                # Skip extra active days
                continue
            res_plan.append(item)
            if item['type'] != "Rest":
                days_added += 1
                
        return res_plan

    def _generate_nutrition_plan(self, goal, calories, protein, carbs, fat):
        meal_templates = {
            0: { # Weight Loss
                "Breakfast": "Egg white omelette with spinach, tomatoes, and 1 slice of whole-grain toast. Green tea.",
                "Lunch": "Grilled chicken breast salad with mixed greens, cucumbers, olives, and light vinaigrette dressing.",
                "Snack": "Greek yogurt (0% fat) with a handful of blueberries and 10 almonds.",
                "Dinner": "Baked salmon fillet with steamed broccoli and half a cup of quinoa."
            },
            1: { # Muscle Gain
                "Breakfast": "3 whole eggs scrambled with spinach, 1 cup of oatmeal topped with banana slices and honey, 1 glass of milk.",
                "Lunch": "Lean ground beef stir-fry with mixed vegetables, brown rice, and olive oil.",
                "Snack": "Protein shake with whey, oats, peanut butter, and almond milk.",
                "Dinner": "Grilled chicken thighs with sweet potato mash and roasted asparagus."
            },
            2: { # Maintain
                "Breakfast": "2 eggs, 2 slices of whole wheat toast with sliced avocado, and a cup of black coffee.",
                "Lunch": "Turkey breast sandwich with avocado, lettuce, tomatoes, and a side of mixed fruit.",
                "Snack": "An apple with 2 tablespoons of peanut butter.",
                "Dinner": "Baked cod or chicken, large sweet potato, and sautéed green beans."
            }
        }

        # Calculate macro percentages
        total_cals = (protein * 4) + (carbs * 4) + (fat * 9)
        prot_pct = round(((protein * 4) / total_cals) * 100) if total_cals > 0 else 30
        carb_pct = round(((carbs * 4) / total_cals) * 100) if total_cals > 0 else 40
        fat_pct = round(((fat * 9) / total_cals) * 100) if total_cals > 0 else 30

        return {
            "suggested_meals": meal_templates[goal],
            "protein_pct": prot_pct,
            "carb_pct": carb_pct,
            "fat_pct": fat_pct
        }

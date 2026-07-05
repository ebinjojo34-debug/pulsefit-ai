// State variables
let currentUser = null;
let currentProfile = null;
let currentRecommendations = null;
let weightChart = null;
let caloriesChart = null;

// On document load
document.addEventListener('DOMContentLoaded', () => {
    checkAuthState();
    lucide.createIcons();
});

// Check if user is logged in
async function checkAuthState() {
    try {
        const response = await fetch('/api/auth/me');
        const data = await response.json();
        
        if (data.logged_in) {
            currentUser = { username: data.username, user_id: data.user_id };
            updateNavbarState(true);
            await loadProfile();
        } else {
            currentUser = null;
            updateNavbarState(false);
            showSection('auth');
        }
    } catch (err) {
        console.error('Error checking auth state:', err);
        showSection('auth');
    }
}

// Update Navbar buttons based on Auth State
function updateNavbarState(isLoggedIn) {
    const navActions = document.getElementById('nav-actions');
    if (isLoggedIn && currentUser) {
        navActions.innerHTML = `
            <div class="user-tag">
                <i data-lucide="user"></i>
                <span>${currentUser.username}</span>
            </div>
            <button class="btn btn-outline" onclick="handleLogout()">
                <i data-lucide="log-out"></i> Sign Out
            </button>
        `;
    } else {
        navActions.innerHTML = `
            <button class="btn btn-outline" onclick="switchAuthTab('login')">Sign In</button>
            <button class="btn btn-primary" onclick="switchAuthTab('register')">Get Started</button>
        `;
    }
    lucide.createIcons();
}

// Navigation sections toggle
function showSection(section) {
    const authSec = document.getElementById('auth-section');
    const dashSec = document.getElementById('dashboard-section');
    
    if (section === 'auth') {
        authSec.classList.remove('hidden');
        dashSec.classList.add('hidden');
    } else {
        authSec.classList.add('hidden');
        dashSec.classList.remove('hidden');
    }
}

// Toggle login/register tabs
function switchAuthTab(tab) {
    const tabLogin = document.getElementById('tab-login');
    const tabRegister = document.getElementById('tab-register');
    const formLogin = document.getElementById('login-form');
    const formRegister = document.getElementById('register-form');
    
    // Clear error messages
    document.getElementById('login-error').classList.add('hidden');
    document.getElementById('reg-error').classList.add('hidden');
    
    if (tab === 'login') {
        tabLogin.classList.add('active');
        tabRegister.classList.remove('active');
        formLogin.classList.remove('hidden');
        formRegister.classList.add('hidden');
    } else {
        tabLogin.classList.remove('active');
        tabRegister.classList.add('active');
        formLogin.classList.add('hidden');
        formRegister.classList.remove('hidden');
    }
}

// Form Handlers: Auth
async function handleLogin(e) {
    e.preventDefault();
    const usernameInput = document.getElementById('login-username').value;
    const passwordInput = document.getElementById('login-password').value;
    const errorDiv = document.getElementById('login-error');
    
    errorDiv.classList.add('hidden');
    
    try {
        const response = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: usernameInput, password: passwordInput })
        });
        const data = await response.json();
        
        if (response.ok) {
            currentUser = { username: data.username, user_id: data.user_id };
            updateNavbarState(true);
            await loadProfile();
        } else {
            errorDiv.textContent = data.error || 'Login failed. Please check credentials.';
            errorDiv.classList.remove('hidden');
        }
    } catch (err) {
        errorDiv.textContent = 'Server connection error.';
        errorDiv.classList.remove('hidden');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const usernameInput = document.getElementById('reg-username').value;
    const emailInput = document.getElementById('reg-email').value;
    const passwordInput = document.getElementById('reg-password').value;
    const errorDiv = document.getElementById('reg-error');
    
    errorDiv.classList.add('hidden');
    
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: usernameInput, email: emailInput, password: passwordInput })
        });
        const data = await response.json();
        
        if (response.ok) {
            currentUser = { username: data.username, user_id: data.user_id };
            updateNavbarState(true);
            await loadProfile();
        } else {
            errorDiv.textContent = data.error || 'Registration failed.';
            errorDiv.classList.remove('hidden');
        }
    } catch (err) {
        errorDiv.textContent = 'Server connection error.';
        errorDiv.classList.remove('hidden');
    }
}

async function handleLogout() {
    try {
        await fetch('/api/auth/logout', { method: 'POST' });
        currentUser = null;
        currentProfile = null;
        currentRecommendations = null;
        updateNavbarState(false);
        showSection('auth');
    } catch (err) {
        console.error('Logout error:', err);
    }
}

// Fetch Profile and Recommendations
async function loadProfile() {
    showSection('dashboard');
    const profileSetup = document.getElementById('profile-setup-card');
    const activeDashboard = document.getElementById('active-dashboard');
    
    try {
        const response = await fetch('/api/profile');
        const data = await response.json();
        
        if (data.profile) {
            currentProfile = data.profile;
            currentRecommendations = data.recommendations;
            
            profileSetup.classList.add('hidden');
            activeDashboard.classList.remove('hidden');
            
            renderDashboard();
            await loadAnalytics();
        } else {
            // Profile is not set up yet
            profileSetup.classList.remove('hidden');
            activeDashboard.classList.add('hidden');
        }
    } catch (err) {
        console.error('Error loading profile:', err);
    }
}

// Render Dashboard Data
function renderDashboard() {
    if (!currentProfile || !currentRecommendations) return;
    
    // Banner details
    document.getElementById('banner-username').textContent = `Hi, ${currentUser.username}!`;
    
    const goalsMap = { 0: 'Weight Loss Focus', 1: 'Muscle Hypertrophy', 2: 'Health Maintenance' };
    document.getElementById('banner-goal-display').textContent = goalsMap[currentProfile.goal] || 'Fitness Program';
    
    const bmiVal = currentProfile.bmi;
    document.getElementById('banner-bmi-value').textContent = bmiVal;
    
    const bmiBadge = document.getElementById('banner-bmi-badge');
    if (bmiVal < 18.5) {
        bmiBadge.textContent = 'Underweight';
        bmiBadge.className = 'badge badge-warning';
    } else if (bmiVal < 25) {
        bmiBadge.textContent = 'Normal';
        bmiBadge.className = 'badge badge-normal';
    } else if (bmiVal < 30) {
        bmiBadge.textContent = 'Overweight';
        bmiBadge.className = 'badge badge-warning';
    } else {
        bmiBadge.textContent = 'Obese';
        bmiBadge.className = 'badge badge-warning';
    }
    
    document.getElementById('banner-hw-value').textContent = `${currentProfile.height} cm / ${currentProfile.weight} kg`;
    document.getElementById('banner-score-value').textContent = Math.round(currentProfile.fitness_score);
    
    // Nutrition section
    document.getElementById('rec-calories').textContent = currentRecommendations.calories;
    document.getElementById('rec-protein').textContent = `${currentRecommendations.protein}g`;
    document.getElementById('rec-carbs').textContent = `${currentRecommendations.carbs}g`;
    document.getElementById('rec-fat').textContent = `${currentRecommendations.fat}g`;
    
    const macros = currentRecommendations.nutrition_plan;
    document.getElementById('pct-protein').textContent = `${macros.protein_pct}%`;
    document.getElementById('pct-protein-bar').style.width = `${macros.protein_pct}%`;
    document.getElementById('pct-carbs').textContent = `${macros.carb_pct}%`;
    document.getElementById('pct-carbs-bar').style.width = `${macros.carb_pct}%`;
    document.getElementById('pct-fat').textContent = `${macros.fat_pct}%`;
    document.getElementById('pct-fat-bar').style.width = `${macros.fat_pct}%`;
    
    // Suggested Meals
    const meals = macros.suggested_meals;
    document.getElementById('meal-breakfast').textContent = meals.Breakfast;
    document.getElementById('meal-lunch').textContent = meals.Lunch;
    document.getElementById('meal-snack').textContent = meals.Snack;
    document.getElementById('meal-dinner').textContent = meals.Dinner;
    
    // Workout details
    document.getElementById('rec-intensity').textContent = currentRecommendations.workout_intensity;
    document.getElementById('rec-frequency').textContent = currentRecommendations.workout_frequency;
    
    const workoutDays = currentRecommendations.workout_plan;
    const daysContainer = document.getElementById('workout-days-list');
    daysContainer.innerHTML = '';
    
    workoutDays.forEach(day => {
        const card = document.createElement('div');
        card.className = 'workout-day-card';
        
        let exercisesHTML = '';
        day.exercises.forEach(ex => {
            exercisesHTML += `<li>${ex}</li>`;
        });
        
        card.innerHTML = `
            <div class="workout-day-header">
                <span class="day-badge">${day.day}</span>
                <span class="workout-type accent-text">${day.type}</span>
                <span class="workout-duration">${day.duration}</span>
            </div>
            <ul class="workout-exercises">
                ${exercisesHTML}
            </ul>
        `;
        daysContainer.appendChild(card);
    });
}

// Form Handlers: Health Profile Form
async function handleProfileSubmit(e) {
    e.preventDefault();
    const age = document.getElementById('prof-age').value;
    const gender = document.getElementById('prof-gender').value;
    const height = document.getElementById('prof-height').value;
    const weight = document.getElementById('prof-weight').value;
    const activity = document.getElementById('prof-activity').value;
    const goal = document.getElementById('prof-goal').value;
    
    const errorDiv = document.getElementById('profile-error');
    errorDiv.classList.add('hidden');
    
    try {
        const response = await fetch('/api/profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                age: age,
                gender: gender,
                height: height,
                weight: weight,
                activity_level: activity,
                goal: goal
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            currentProfile = data.profile;
            currentRecommendations = data.recommendations;
            document.getElementById('profile-setup-card').classList.add('hidden');
            document.getElementById('active-dashboard').classList.remove('hidden');
            renderDashboard();
            await loadAnalytics();
        } else {
            errorDiv.textContent = data.error || 'Failed to save health profile.';
            errorDiv.classList.remove('hidden');
        }
    } catch (err) {
        errorDiv.textContent = 'Server connection error.';
        errorDiv.classList.remove('hidden');
    }
}

// Edit Health Profile (Re-opens form)
function openProfileEdit() {
    if (!currentProfile) return;
    
    document.getElementById('prof-age').value = currentProfile.age;
    document.getElementById('prof-gender').value = currentProfile.gender;
    document.getElementById('prof-height').value = currentProfile.height;
    document.getElementById('prof-weight').value = currentProfile.weight;
    document.getElementById('prof-activity').value = currentProfile.activity_level;
    document.getElementById('prof-goal').value = currentProfile.goal;
    
    document.getElementById('profile-setup-card').classList.remove('hidden');
    document.getElementById('active-dashboard').classList.add('hidden');
    
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// Log Daily Stats
async function handleLogSubmit(e) {
    e.preventDefault();
    const weight = document.getElementById('log-weight').value;
    const calories = document.getElementById('log-calories').value;
    const water = document.getElementById('log-water').value;
    const workout = document.getElementById('log-workout').checked ? 1 : 0;
    const notes = document.getElementById('log-notes').value;
    
    const successDiv = document.getElementById('log-success');
    const errorDiv = document.getElementById('log-error');
    
    successDiv.classList.add('hidden');
    errorDiv.classList.add('hidden');
    
    try {
        const response = await fetch('/api/logs', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                weight: weight,
                calories_consumed: calories,
                water_consumed: water,
                workouts_completed: workout,
                notes: notes,
                date: new Date().toISOString().split('T')[0] // today's date YYYY-MM-DD
            })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            successDiv.textContent = 'Daily stats logged successfully!';
            successDiv.classList.remove('hidden');
            
            // Clear log fields
            document.getElementById('log-weight').value = '';
            document.getElementById('log-calories').value = '';
            document.getElementById('log-water').value = '';
            document.getElementById('log-workout').checked = false;
            document.getElementById('log-notes').value = '';
            
            // Reload banner fitness score & analytics charts
            currentProfile.fitness_score = data.fitness_score;
            document.getElementById('banner-score-value').textContent = Math.round(data.fitness_score);
            await loadAnalytics();
            
            setTimeout(() => successDiv.classList.add('hidden'), 4000);
        } else {
            errorDiv.textContent = data.error || 'Failed to save log.';
            errorDiv.classList.remove('hidden');
        }
    } catch (err) {
        errorDiv.textContent = 'Server connection error.';
        errorDiv.classList.remove('hidden');
    }
}

// Fetch Analytics Logs and Render Charts
async function loadAnalytics() {
    try {
        const response = await fetch('/api/logs?limit=7');
        const data = await response.json();
        
        renderCharts(data.logs, data.target_calories);
    } catch (err) {
        console.error('Error loading analytics:', err);
    }
}

// Initialize / Update Charts
function renderCharts(logs, targetCalories) {
    // If no logs, show some empty placeholder chart or hide
    const dates = logs.map(l => {
        const d = new Date(l.date);
        return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
    });
    
    const weights = logs.map(l => l.weight);
    const calories = logs.map(l => l.calories_consumed);
    
    // Weight Chart (Line)
    const ctxWeight = document.getElementById('weightChart').getContext('2d');
    if (weightChart) weightChart.destroy();
    
    // Filter out null weights for clean line display
    const weightData = logs.map(l => l.weight || (currentProfile ? currentProfile.weight : null));
    
    weightChart = new Chart(ctxWeight, {
        type: 'line',
        data: {
            labels: dates.length > 0 ? dates : ['No Logs Yet'],
            datasets: [{
                label: 'Weight Tracker (kg)',
                data: weightData.length > 0 ? weightData : [currentProfile ? currentProfile.weight : 70],
                borderColor: '#00f2fe',
                backgroundColor: 'rgba(0, 242, 254, 0.1)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#00f2fe',
                pointRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#ffffff', font: { family: 'Outfit' } } }
            },
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#a3aed0' } },
                x: { grid: { display: false }, ticks: { color: '#a3aed0' } }
            }
        }
    });

    // Calories Chart (Bar + Target line)
    const ctxCal = document.getElementById('caloriesChart').getContext('2d');
    if (caloriesChart) caloriesChart.destroy();
    
    const calData = calories.map(c => c || 0);
    const targetLine = Array(dates.length > 0 ? dates.length : 1).fill(targetCalories);

    caloriesChart = new Chart(ctxCal, {
        type: 'bar',
        data: {
            labels: dates.length > 0 ? dates : ['No Logs Yet'],
            datasets: [
                {
                    label: 'Calories Consumed (kcal)',
                    data: calData.length > 0 ? calData : [0],
                    backgroundColor: 'rgba(185, 39, 252, 0.65)',
                    borderColor: '#b927fc',
                    borderWidth: 1,
                    borderRadius: 6
                },
                {
                    label: 'Target Limit',
                    data: targetLine,
                    type: 'line',
                    borderColor: '#05cd99',
                    borderWidth: 2,
                    borderDash: [5, 5],
                    fill: false,
                    pointRadius: 0
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#ffffff', font: { family: 'Outfit' } } }
            },
            scales: {
                y: { grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#a3aed0' } },
                x: { grid: { display: false }, ticks: { color: '#a3aed0' } }
            }
        }
    });
}

// Trigger ML Re-training
async function triggerMLTraining() {
    const statusDiv = document.getElementById('ml-status-msg');
    const retrainBtn = document.querySelector('.btn-ml-retrain');
    
    statusDiv.textContent = 'Retraining models on physical dataset... Please wait.';
    statusDiv.classList.remove('hidden');
    retrainBtn.disabled = true;
    
    try {
        const response = await fetch('/api/ml/train', { method: 'POST' });
        const data = await response.json();
        
        if (response.ok) {
            statusDiv.textContent = 'Success! Machine Learning recommendations updated and reloaded.';
            // Reload profile recommendations
            await loadProfile();
        } else {
            statusDiv.textContent = `Error: ${data.error || 'Training failed.'}`;
        }
    } catch (err) {
        statusDiv.textContent = 'Server error running pipeline.';
    } finally {
        retrainBtn.disabled = false;
        setTimeout(() => statusDiv.classList.add('hidden'), 5000);
    }
}

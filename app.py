"""
EcoWell - Health and Wellness Application
Main application file with integrated health tracking, diet planning, and AI assistance
"""

# ================= STANDARD LIBRARY IMPORTS =================
from datetime import datetime, timedelta
import os
import json
import re
import random
import traceback

# ================= THIRD-PARTY IMPORTS =================
from flask import Flask, render_template, redirect, url_for, request, jsonify, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
import requests
import google.generativeai as genai
from dotenv import load_dotenv

# ================= LOCAL IMPORTS =================
from services import google_fit_service

# ================= INITIALIZATION =================
# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)

# ================= APP CONFIGURATION =================
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'supersecretkey')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['SESSION_PERMANENT'] = True

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.session_protection = "strong"

# ================= GEMINI CONFIGURATION =================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    GEMINI_API_KEY = "AIzaSyBWb3dpgfrFRL2VX8gWb0TDz_bRbi9OCv0"
    print("WARNING: Using hardcoded API key. Move to .env file for security!")

genai.configure(api_key=GEMINI_API_KEY)

# ================= DATABASE MODELS =================

class User(UserMixin, db.Model):
    """User model for authentication and profile information"""
    __tablename__ = 'user'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    mobile = db.Column(db.String(20))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    weight = db.Column(db.Float)
    height = db.Column(db.Float)
    disease = db.Column(db.String(200))
    reward_points = db.Column(db.Integer, default=0)


class Activity(db.Model):
    """Activity model for tracking steps, distance, sleep, and calories"""
    __tablename__ = 'activity'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    steps = db.Column(db.Integer)
    distance = db.Column(db.Float, default=0)
    sleep_hours = db.Column(db.Float)
    calories_burnt = db.Column(db.Integer)
    date = db.Column(db.DateTime, default=datetime.utcnow)


class Diet(db.Model):
    """Diet model for tracking individual meals"""
    __tablename__ = 'diet'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    meal_name = db.Column(db.String(100))
    quantity = db.Column(db.Float)
    calories = db.Column(db.Float)
    date = db.Column(db.DateTime, default=datetime.utcnow)


class DietMenu(db.Model):
    """DietMenu model for daily meal plans"""
    __tablename__ = 'diet_menu'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.Date, default=lambda: datetime.now().date())
    
    breakfast_name = db.Column(db.String(200))
    breakfast_quantity = db.Column(db.String(100))
    breakfast_calories = db.Column(db.Integer)
    
    lunch_name = db.Column(db.String(200))
    lunch_quantity = db.Column(db.String(100))
    lunch_calories = db.Column(db.Integer)
    
    snacks_name = db.Column(db.String(200))
    snacks_quantity = db.Column(db.String(100))
    snacks_calories = db.Column(db.Integer)
    
    dinner_name = db.Column(db.String(200))
    dinner_quantity = db.Column(db.String(100))
    dinner_calories = db.Column(db.Integer)
    
    total_calories = db.Column(db.Integer)
    advice = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class DietFeedback(db.Model):
    """DietFeedback model for user feedback on meal plans"""
    __tablename__ = 'diet_feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    date = db.Column(db.Date, default=lambda: datetime.now().date())
    followed_menu = db.Column(db.Boolean)
    custom_meal = db.Column(db.String(200), nullable=True)
    custom_calories = db.Column(db.Integer, nullable=True)
    points_earned = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    """Load user for Flask-Login"""
    return User.query.get(int(user_id))


# ================= HELPER FUNCTIONS =================

def calculate_meal_calories(meal_name, quantity):
    """
    Calculate approximate calories for a meal based on common foods
    
    Args:
        meal_name (str): Name of the meal
        quantity (float): Quantity multiplier
    
    Returns:
        int: Estimated calories
    """
    common_foods = {
        'rice': 130, 'chicken': 165, 'biryani': 250, 'pizza': 266, 'burger': 295,
        'salad': 100, 'pasta': 220, 'egg': 155, 'fish': 200, 'paneer': 320
    }
    
    meal_lower = meal_name.lower()
    
    for food, cal in common_foods.items():
        if food in meal_lower:
            return int(cal * quantity)
    
    return int(quantity * 250)


def generate_daily_menu(user_id):
    """
    Generate a daily diet menu for a user
    
    Args:
        user_id (int): User ID
    
    Returns:
        DietMenu: Generated menu object
    """
    user = User.query.get(user_id)
    today = datetime.now().date()
    
    existing = DietMenu.query.filter_by(
        user_id=user_id,
        date=today
    ).first()
    
    if existing:
        return existing
    
    menu = DietMenu(
        user_id=user_id,
        date=today,
        breakfast_name="Vegetable Omelette",
        breakfast_quantity="2 eggs",
        breakfast_calories=300,
        lunch_name="Brown Rice with Dal",
        lunch_quantity="1 bowl",
        lunch_calories=400,
        snacks_name="Mixed Nuts",
        snacks_quantity="handful",
        snacks_calories=150,
        dinner_name="Grilled Paneer",
        dinner_quantity="1 serving",
        dinner_calories=350,
        total_calories=1200,
        advice="Stay hydrated"
    )
    
    db.session.add(menu)
    db.session.commit()
    return menu


# ================= TEST AND DEBUG ROUTES =================

@app.route('/test')
def test():
    """Simple test route to verify application is running"""
    return "Flask is working! EcoWell app is running."


@app.route('/ping')
def ping():
    """Ping route for health checks"""
    return "pong"


@app.route('/debug-session')
def debug_session():
    """Debug route to inspect session data"""
    return jsonify({
        'session_keys': list(session.keys()),
        'user_logged_in': current_user.is_authenticated,
        'user_id': current_user.id if current_user.is_authenticated else None,
        'user_name': current_user.name if current_user.is_authenticated else None
    })


@app.route('/check-users')
def check_users():
    """Debug route to list all users"""
    users = User.query.all()
    user_list = [{'id': u.id, 'name': u.name, 'email': u.email} for u in users]
    return jsonify({'count': len(users), 'users': user_list})


@app.route('/create-test-user')
def create_test_user():
    """Create a test user for development"""
    if not User.query.filter_by(email='test@test.com').first():
        user = User(
            name='Test User',
            email='test@test.com',
            password='password123',
            weight=70,
            height=170,
            disease='None',
            reward_points=0
        )
        db.session.add(user)
        db.session.commit()
        return "✅ Test user created! Email: test@test.com, Password: password123"
    return "❌ Test user already exists"


@app.route('/debug-oauth')
def debug_oauth():
    """Debug OAuth configuration"""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    
    info = {
        "client_id_exists": client_id is not None,
        "client_id_length": len(client_id) if client_id else 0,
        "client_id_preview": client_id[:10] + "..." if client_id and len(client_id) > 10 else "None",
        "client_secret_exists": client_secret is not None,
        "client_secret_length": len(client_secret) if client_secret else 0,
        "fit_state_in_session": 'fit_state' in session,
        "fit_credentials_in_session": 'fit_credentials' in session
    }
    
    try:
        flow = google_fit_service.get_flow()
        info["flow_created"] = flow is not None
        if flow:
            info["redirect_uri"] = flow.redirect_uri
    except Exception as e:
        info["flow_error"] = str(e)
    
    return jsonify(info)


@app.route('/debug-fit')
@login_required
def debug_fit():
    """Debug Google Fit connection status"""
    credentials = google_fit_service.get_credentials_from_session()
    return jsonify({
        'connected': credentials is not None,
        'session_credentials': 'fit_credentials' in session
    })


@app.route('/debug-real-fit-data')
@login_required
def debug_real_fit_data():
    """See exactly what Google Fit returns"""
    try:
        credentials = google_fit_service.get_credentials_from_session()
        if not credentials:
            return jsonify({'error': 'Not connected to Google Fit', 'connected': False})
        
        # Try both methods to get steps data
        result = {
            'connected': True,
            'methods': {}
        }
        
        # Method 1: Using the service's get_steps_data method
        try:
            steps_data = google_fit_service.get_steps_data(days=7)
            result['methods']['get_steps_data'] = {
                'success': True,
                'data': steps_data
            }
        except Exception as e:
            result['methods']['get_steps_data'] = {
                'success': False,
                'error': str(e)
            }
        
        # Method 2: Direct API call
        try:
            service = google_fit_service.get_fit_service()
            if service:
                end_time = datetime.now()
                start_time = end_time - timedelta(days=7)
                
                end_nanos = int(end_time.timestamp() * 1e9)
                start_nanos = int(start_time.timestamp() * 1e9)
                
                dataset_id = f"{start_nanos}-{end_nanos}"
                
                # Try different data sources
                data_sources = [
                    'derived:com.google.step_count.delta:com.google.android.gms:estimated_steps',
                    'derived:com.google.step_count.delta:com.google.android.gms:merge_step_deltas',
                    'derived:com.google.step_count.cumulative:com.google.android.gms:estimated_steps',
                    'com.google.step_count.cumulative'
                ]
                
                for source in data_sources:
                    try:
                        response = service.users().dataSources().datasets().get(
                            userId='me',
                            dataSourceId=source,
                            datasetId=dataset_id
                        ).execute()
                        
                        # Group by day and sum
                        daily_steps = {}
                        for point in response.get('point', []):
                            point_time = datetime.fromtimestamp(int(point['startTimeNanos']) / 1e9)
                            date = point_time.strftime('%Y-%m-%d')
                            
                            steps = 0
                            for value in point.get('value', []):
                                steps += value.get('intVal', 0)
                            
                            if date in daily_steps:
                                daily_steps[date] += steps
                            else:
                                daily_steps[date] = steps
                        
                        if daily_steps:
                            result['methods'][f'direct_api_{source}'] = {
                                'success': True,
                                'data': [{'date': d, 'steps': s} for d, s in daily_steps.items()]
                            }
                            break
                    except Exception as e:
                        continue
        except Exception as e:
            result['direct_api_error'] = str(e)
        
        return jsonify(result)
        
    except Exception as e:
        return jsonify({'error': str(e), 'connected': False})


@app.route('/debug-activity-data')
@login_required
def debug_activity_data():
    """Debug route to see activity data"""
    activities = Activity.query.filter_by(user_id=current_user.id).order_by(Activity.date.desc()).all()
    activity_list = [{
        'date': a.date.strftime('%Y-%m-%d'),
        'steps': a.steps,
        'calories': a.calories_burnt
    } for a in activities]
    return jsonify({
        'count': len(activities),
        'activities': activity_list
    })


@app.route('/clear-all-data')
@login_required
def clear_all_data():
    """Clear ALL activity data for current user"""
    try:
        count = Activity.query.filter_by(user_id=current_user.id).count()
        Activity.query.filter_by(user_id=current_user.id).delete(synchronize_session=False)
        db.session.commit()
        flash(f'✅ Cleared {count} records!', 'success')
    except Exception as e:
        flash(f'❌ Error: {str(e)}', 'danger')
    
    return redirect(url_for('activity'))


@app.route('/add-test-data')
@login_required
def add_test_data():
    """Add fresh test data for the last 7 days"""
    try:
        today = datetime.now().date()
        
        # Create 7 days of test data with different step counts
        test_steps = [7045, 8200, 9300, 10500, 7600, 8900, 12300]
        
        added = 0
        for day_offset in range(7):
            test_date = today - timedelta(days=day_offset)
            steps = test_steps[day_offset]
            
            # Delete existing entry for this date
            Activity.query.filter(
                Activity.user_id == current_user.id,
                db.func.date(Activity.date) == test_date
            ).delete(synchronize_session=False)
            
            # Add new entry
            activity = Activity(
                user_id=current_user.id,
                steps=steps,
                calories_burnt=int(steps * 0.04),
                sleep_hours=0,
                date=datetime(test_date.year, test_date.month, test_date.day)
            )
            db.session.add(activity)
            added += 1
        
        db.session.commit()
        flash(f'✅ Added {added} days of test data!', 'success')
        
    except Exception as e:
        flash(f'❌ Error: {str(e)}', 'danger')
    
    return redirect(url_for('activity'))


@app.route('/fit/fix-sync')
@login_required
def fix_sync():
    """Fix Google Fit sync issues"""
    try:
        credentials = google_fit_service.get_credentials_from_session()
        if not credentials:
            flash('❌ Not connected to Google Fit', 'danger')
            return redirect(url_for('activity'))
        
        # Clear existing session data
        if 'fit_credentials' in session:
            session.pop('fit_credentials')
        
        # Re-authenticate
        auth_url = google_fit_service.get_authorization_url()
        flash('Please reconnect to Google Fit', 'info')
        return redirect(auth_url)
        
    except Exception as e:
        flash(f'❌ Error: {str(e)}', 'danger')
        return redirect(url_for('activity'))


# ================= MAIN AUTHENTICATION ROUTES =================

@app.route('/')
def home():
    """Home page redirects to login"""
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration route"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        if User.query.filter_by(email=request.form['email']).first():
            flash("Email already registered", "danger")
            return redirect(url_for('register'))

        user = User(
            name=request.form['name'],
            mobile=request.form['mobile'],
            email=request.form['email'],
            password=request.form['password'],
            weight=float(request.form['weight']),
            height=float(request.form['height']),
            disease=request.form['disease']
        )

        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('Registration successful!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login route"""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.password == password:
            login_user(user, remember=True)
            session.permanent = True
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password', 'danger')
            return redirect(url_for('login'))
    
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """User logout route"""
    logout_user()
    session.clear()
    flash("Logged out successfully", "success")
    return redirect(url_for('login'))


# ================= DASHBOARD AND OVERVIEW ROUTES =================

@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard showing user health summary"""
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    
    today_activity = Activity.query.filter_by(user_id=current_user.id)\
                                   .filter(db.func.date(Activity.date) == today)\
                                   .first()
    
    yesterday_activity = Activity.query.filter_by(user_id=current_user.id)\
                                       .filter(db.func.date(Activity.date) == yesterday)\
                                       .first()
    
    if today_activity:
        today_steps = today_activity.steps
        today_calories = today_activity.calories_burnt
    elif yesterday_activity:
        today_steps = yesterday_activity.steps
        today_calories = yesterday_activity.calories_burnt
    else:
        today_steps = 0
        today_calories = 0
    
    recent_activities = Activity.query.filter_by(user_id=current_user.id)\
                                   .order_by(Activity.date.desc())\
                                   .limit(5).all()
    
    recent_meals = Diet.query.filter_by(user_id=current_user.id)\
                           .order_by(Diet.date.desc())\
                           .limit(5).all()
    
    seven_days_ago = datetime.now() - timedelta(days=7)
    weekly_activities = Activity.query.filter_by(user_id=current_user.id)\
                                      .filter(Activity.date >= seven_days_ago)\
                                      .all()
    
    weekly_total = sum(a.steps for a in weekly_activities)
    
    all_activities = Activity.query.filter_by(user_id=current_user.id).all()
    if all_activities:
        avg_sleep = sum(a.sleep_hours for a in all_activities) / len(all_activities)
    else:
        avg_sleep = 0
    
    return render_template('dashboard.html',
                         user=current_user,
                         today_steps=today_steps,
                         today_calories=today_calories,
                         recent_activities=recent_activities,
                         recent_meals=recent_meals,
                         weekly_total=weekly_total,
                         avg_sleep=round(avg_sleep, 1))


@app.route('/overview')
@login_required
def overview():
    """Overview page with health metrics"""
    recent_activities = Activity.query.filter_by(user_id=current_user.id)\
                                   .order_by(Activity.date.desc())\
                                   .limit(5).all()
    
    recent_meals = Diet.query.filter_by(user_id=current_user.id)\
                           .order_by(Diet.date.desc())\
                           .limit(5).all()
    
    all_activities = Activity.query.filter_by(user_id=current_user.id).all()
    if all_activities:
        avg_steps = sum(a.steps for a in all_activities) / len(all_activities)
        avg_sleep = sum(a.sleep_hours for a in all_activities) / len(all_activities)
    else:
        avg_steps = 0
        avg_sleep = 0
    
    today = datetime.now().date()
    today_activity = Activity.query.filter_by(user_id=current_user.id)\
                                   .filter(db.func.date(Activity.date) == today)\
                                   .first()
    
    today_steps = today_activity.steps if today_activity else 0
    
    return render_template('overview.html',
                         recent_activities=recent_activities,
                         recent_meals=recent_meals,
                         avg_steps=round(avg_steps),
                         avg_sleep=round(avg_sleep, 1),
                         today_steps=today_steps,
                         user=current_user)


# ================= ACTIVITY AND GOOGLE FIT ROUTES =================

@app.route('/activity')
@login_required
def activity():
    """Activity tracking page"""
    # Get current time for template
    now = datetime.now()
    today = now.date()
    
    # Get ALL activities for history
    activities_list = Activity.query.filter_by(user_id=current_user.id)\
                               .order_by(Activity.date.desc()).all()
    
    # Find today's activity by comparing dates
    today_activity = None
    for act in activities_list:
        db_date = act.date.date() if hasattr(act.date, 'date') else act.date
        if db_date == today:
            today_activity = act
            break
    
    if today_activity:
        today_steps = today_activity.steps
        today_calories = today_activity.calories_burnt
        today_distance = round(today_steps * 0.0008, 2)
    else:
        today_steps = 0
        today_calories = 0
        today_distance = 0
    
    # Count total activities
    total_activities = len(activities_list)
    
    return render_template('activity.html',
                         activities=activities_list,
                         today_steps=today_steps,
                         today_calories=today_calories,
                         today_distance=today_distance,
                         total_activities=total_activities,
                         now=now)


@app.route('/fit/connect')
@login_required
def fit_connect():
    """Connect to Google Fit"""
    try:
        auth_url = google_fit_service.get_authorization_url()
        if auth_url:
            return redirect(auth_url)
        else:
            flash('Error getting authorization URL', 'danger')
            return redirect(url_for('activity'))
    except Exception as e:
        flash(f'Error: {str(e)}', 'danger')
        return redirect(url_for('activity'))


@app.route('/fit/callback')
@login_required
def fit_callback():
    """OAuth callback for Google Fit"""
    code = request.args.get('code')
    state = request.args.get('state')
    
    if state != session.get('fit_state'):
        flash('Invalid state parameter', 'danger')
        return redirect(url_for('activity'))
    
    if not code:
        flash('Authorization failed', 'danger')
        return redirect(url_for('activity'))
    
    try:
        google_fit_service.fetch_token(code)
        flash('✅ Successfully connected to Google Fit!', 'success')
    except Exception as e:
        flash(f'❌ Error: {str(e)}', 'danger')
        print(f"Error: {e}")
    
    return redirect(url_for('activity'))


@app.route('/fit/status')
@login_required
def fit_status():
    """Check Google Fit connection status"""
    credentials = google_fit_service.get_credentials_from_session()
    return jsonify({'connected': credentials is not None})


@app.route('/fit/disconnect')
@login_required
def fit_disconnect():
    """Disconnect from Google Fit"""
    google_fit_service.revoke_access()
    flash('Disconnected from Google Fit', 'info')
    return redirect(url_for('activity'))


@app.route('/fit/sync-today')
@login_required
def fit_sync_today():
    """Sync today's steps from Google Fit - FIXED VERSION"""
    try:
        # Check if connected to Google Fit
        credentials = google_fit_service.get_credentials_from_session()
        if not credentials:
            flash('❌ Not connected to Google Fit. Please connect first.', 'danger')
            return redirect(url_for('activity'))
        
        flash('Syncing Google Fit data...', 'info')
        
        # Get steps data for the last 7 days
        steps_data = google_fit_service.get_steps_data(days=7)
        
        if not steps_data:
            # Try direct API approach
            try:
                service = google_fit_service.get_fit_service()
                if service:
                    end_time = datetime.now()
                    start_time = end_time - timedelta(days=7)
                    
                    end_nanos = int(end_time.timestamp() * 1e9)
                    start_nanos = int(start_time.timestamp() * 1e9)
                    
                    dataset_id = f"{start_nanos}-{end_nanos}"
                    
                    # Try different data sources
                    data_sources = [
                        'derived:com.google.step_count.delta:com.google.android.gms:estimated_steps',
                        'derived:com.google.step_count.delta:com.google.android.gms:merge_step_deltas'
                    ]
                    
                    daily_steps = {}
                    
                    for source in data_sources:
                        try:
                            response = service.users().dataSources().datasets().get(
                                userId='me',
                                dataSourceId=source,
                                datasetId=dataset_id
                            ).execute()
                            
                            for point in response.get('point', []):
                                point_time = datetime.fromtimestamp(int(point['startTimeNanos']) / 1e9)
                                date = point_time.strftime('%Y-%m-%d')
                                
                                steps = 0
                                for value in point.get('value', []):
                                    steps += value.get('intVal', 0)
                                
                                if date in daily_steps:
                                    daily_steps[date] += steps
                                else:
                                    daily_steps[date] = steps
                            
                            if daily_steps:
                                break
                        except:
                            continue
                    
                    if daily_steps:
                        steps_data = [{'date': d, 'steps': s} for d, s in daily_steps.items()]
            except Exception as e:
                print(f"Direct API error: {e}")
        
        if not steps_data:
            flash('No data available from Google Fit. Make sure you have steps data in your Google Fit account.', 'warning')
            return redirect(url_for('activity'))
        
        # Get today's date
        today = datetime.now().date()
        today_str = today.strftime('%Y-%m-%d')
        
        # Process each day's data
        synced_count = 0
        for item in steps_data:
            try:
                item_date = datetime.strptime(item['date'], '%Y-%m-%d').date()
                steps = item['steps']
                
                if steps > 0:
                    # Delete existing entry for this date
                    Activity.query.filter(
                        Activity.user_id == current_user.id,
                        db.func.date(Activity.date) == item_date
                    ).delete(synchronize_session=False)
                    
                    # Create new entry
                    activity = Activity(
                        user_id=current_user.id,
                        steps=steps,
                        calories_burnt=int(steps * 0.04),  # Approximate calories
                        sleep_hours=0,  # Sleep not available from steps data
                        date=datetime(item_date.year, item_date.month, item_date.day)
                    )
                    db.session.add(activity)
                    synced_count += 1
            except Exception as e:
                print(f"Error processing item {item}: {e}")
                continue
        
        if synced_count > 0:
            db.session.commit()
            
            # Find today's steps specifically
            today_steps = 0
            for item in steps_data:
                if item['date'] == today_str:
                    today_steps = item['steps']
                    break
            
            flash(f'✅ Synced {synced_count} days of activity! Today: {today_steps} steps', 'success')
        else:
            flash('No steps data found in Google Fit', 'warning')
        
    except Exception as e:
        db.session.rollback()
        flash(f'❌ Error syncing: {str(e)}', 'danger')
        print(f"Sync error: {traceback.format_exc()}")
    
    return redirect(url_for('activity'))


@app.route('/fit/sync-all')
@login_required
def fit_sync_all():
    """Sync ALL available steps data from Google Fit"""
    try:
        credentials = google_fit_service.get_credentials_from_session()
        if not credentials:
            flash('❌ Not connected to Google Fit', 'danger')
            return redirect(url_for('activity'))
        
        flash('Syncing all Google Fit data...', 'info')
        
        # Get steps data for the last 30 days
        steps_data = google_fit_service.get_steps_data(days=30)
        
        if not steps_data:
            flash('No data from Google Fit', 'warning')
            return redirect(url_for('activity'))
        
        # Process each day's data
        synced_count = 0
        for item in steps_data:
            try:
                item_date = datetime.strptime(item['date'], '%Y-%m-%d').date()
                steps = item['steps']
                
                if steps > 0:
                    # Delete existing entry for this date
                    Activity.query.filter(
                        Activity.user_id == current_user.id,
                        db.func.date(Activity.date) == item_date
                    ).delete(synchronize_session=False)
                    
                    # Create new entry
                    activity = Activity(
                        user_id=current_user.id,
                        steps=steps,
                        calories_burnt=int(steps * 0.04),
                        sleep_hours=0,
                        date=datetime(item_date.year, item_date.month, item_date.day)
                    )
                    db.session.add(activity)
                    synced_count += 1
            except Exception as e:
                print(f"Error processing item {item}: {e}")
                continue
        
        if synced_count > 0:
            db.session.commit()
            flash(f'✅ Synced {synced_count} days of activity data!', 'success')
        else:
            flash('No steps data found in Google Fit', 'warning')
        
    except Exception as e:
        db.session.rollback()
        flash(f'❌ Error: {str(e)}', 'danger')
    
    return redirect(url_for('activity'))


@app.route('/fit/test')
@login_required
def fit_test():
    """Test Google Fit connection"""
    try:
        credentials = google_fit_service.get_credentials_from_session()
        if not credentials:
            return "❌ Not connected to Google Fit"
        
        steps_data = google_fit_service.get_steps_data(days=7)
        return jsonify({
            'connected': True,
            'data': steps_data
        })
    except Exception as e:
        return jsonify({'error': str(e), 'connected': False})


# ================= DIET AND NUTRITION ROUTES =================

@app.route('/diet', methods=['GET', 'POST'])
@login_required
def diet():
    """Diet planning and tracking page"""
    today = datetime.now().date()
    
    today_menu = DietMenu.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if not today_menu:
        today_menu = generate_daily_menu(current_user.id)
    
    today_feedback = DietFeedback.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    recent_menus = DietMenu.query.filter_by(user_id=current_user.id)\
                                .filter(DietMenu.date < today)\
                                .order_by(DietMenu.date.desc())\
                                .limit(7).all()
    
    now = datetime.now()
    tomorrow = today + timedelta(days=1)
    midnight = datetime.combine(tomorrow, datetime.min.time())
    time_until_change = midnight - now
    hours_until = time_until_change.seconds // 3600
    minutes_until = (time_until_change.seconds % 3600) // 60
    
    return render_template('diet.html',
                         today_menu=today_menu,
                         today_feedback=today_feedback,
                         recent_menus=recent_menus,
                         hours_until=hours_until,
                         minutes_until=minutes_until,
                         today_date=today.strftime('%A, %B %d, %Y'))


@app.route('/diet/feedback', methods=['POST'])
@login_required
def diet_feedback():
    """Handle diet feedback from users"""
    data = request.json
    followed = data.get('followed')
    today = datetime.now().date()
    
    existing = DietFeedback.query.filter_by(
        user_id=current_user.id,
        date=today
    ).first()
    
    if existing:
        return jsonify({'error': 'Already gave feedback today'}), 400
    
    if followed:
        feedback = DietFeedback(
            user_id=current_user.id,
            date=today,
            followed_menu=True,
            points_earned=1
        )
        current_user.reward_points += 1
        db.session.add(feedback)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Great job! +1 reward point',
            'points': current_user.reward_points
        })
    else:
        return jsonify({
            'success': True,
            'needs_log': True,
            'message': 'Please tell us what you ate today'
        })


@app.route('/diet/log-meal', methods=['POST'])
@login_required
def diet_log_meal():
    """Log custom meals when user didn't follow the menu"""
    data = request.json
    meal_name = data.get('meal_name')
    quantity = float(data.get('quantity', 1))
    
    if not meal_name:
        return jsonify({'success': False, 'message': 'Please enter a meal name'}), 400
    
    calories = calculate_meal_calories(meal_name, quantity)
    today = datetime.now().date()
    
    diet_entry = Diet(
        user_id=current_user.id,
        meal_name=meal_name,
        quantity=quantity,
        calories=calories,
        date=datetime.now()
    )
    
    feedback = DietFeedback(
        user_id=current_user.id,
        date=today,
        followed_menu=False,
        custom_meal=meal_name,
        custom_calories=calories,
        points_earned=-1
    )
    
    current_user.reward_points = max(0, current_user.reward_points - 1)
    
    db.session.add(diet_entry)
    db.session.add(feedback)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Meal logged! {calories} calories. -1 reward point',
        'calories': calories,
        'points': current_user.reward_points
    })


# ================= AQI (AIR QUALITY) ROUTE =================

@app.route('/aqi')
@login_required
def aqi():
    """Air Quality Index page with real-time data"""
    try:
        lat = request.args.get('lat', '28.7041')
        lon = request.args.get('lon', '77.1025')
        city = request.args.get('city', 'Delhi')
        
        api_key = "2b246bb728612fa4e520fc82dff1a3e2"
        
        aqi_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={api_key}"
        weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        
        aqi_response = requests.get(aqi_url, timeout=10)
        weather_response = requests.get(weather_url, timeout=10)
        
        if aqi_response.status_code == 200 and weather_response.status_code == 200:
            aqi_data = aqi_response.json()
            weather_data = weather_response.json()
            
            owm_aqi = aqi_data['list'][0]['main']['aqi']
            components = aqi_data['list'][0]['components']
            
            pm25 = components.get('pm2_5', 0)
            
            # Convert to US AQI scale
            if pm25 <= 12.0:
                us_aqi = int((50 - 0) / (12.0 - 0) * (pm25 - 0) + 0)
            elif pm25 <= 35.4:
                us_aqi = int((100 - 51) / (35.4 - 12.1) * (pm25 - 12.1) + 51)
            elif pm25 <= 55.4:
                us_aqi = int((150 - 101) / (55.4 - 35.5) * (pm25 - 35.5) + 101)
            elif pm25 <= 150.4:
                us_aqi = int((200 - 151) / (150.4 - 55.5) * (pm25 - 55.5) + 151)
            elif pm25 <= 250.4:
                us_aqi = int((300 - 201) / (250.4 - 150.5) * (pm25 - 150.5) + 201)
            else:
                us_aqi = min(500, int((500 - 301) / (500.4 - 250.5) * (pm25 - 250.5) + 301))
            
            # Determine AQI category
            if us_aqi <= 50:
                aqi_info = {"name": "Good", "color": "success", "icon": "😊", 
                           "message": "Air quality is satisfactory. Perfect for outdoor activities!"}
            elif us_aqi <= 100:
                aqi_info = {"name": "Moderate", "color": "info", "icon": "🙂",
                           "message": "Air quality is acceptable. Some pollutants may affect sensitive people."}
            elif us_aqi <= 150:
                aqi_info = {"name": "Unhealthy for Sensitive Groups", "color": "warning", "icon": "😐",
                           "message": "Members of sensitive groups may experience health effects."}
            elif us_aqi <= 200:
                aqi_info = {"name": "Unhealthy", "color": "orange", "icon": "😷",
                           "message": "Everyone may begin to experience health effects."}
            elif us_aqi <= 300:
                aqi_info = {"name": "Very Unhealthy", "color": "danger", "icon": "🚫",
                           "message": "Health warnings of emergency conditions."}
            else:
                aqi_info = {"name": "Hazardous", "color": "danger", "icon": "⚠️",
                           "message": "Health alert: everyone may experience serious health effects."}
            
            location = weather_data.get('name', city)
            if weather_data.get('sys', {}).get('country'):
                location += f", {weather_data['sys']['country']}"
            
            temperature = weather_data['main']['temp']
            humidity = weather_data['main']['humidity']
            
            pollutants = [
                {"name": "PM2.5", "value": components.get('pm2_5', 0), "unit": "µg/m³", "limit": 35},
                {"name": "PM10", "value": components.get('pm10', 0), "unit": "µg/m³", "limit": 50},
                {"name": "O₃", "value": components.get('o3', 0), "unit": "µg/m³", "limit": 100},
                {"name": "NO₂", "value": components.get('no2', 0), "unit": "µg/m³", "limit": 40},
                {"name": "SO₂", "value": components.get('so2', 0), "unit": "µg/m³", "limit": 20},
                {"name": "CO", "value": components.get('co', 0), "unit": "µg/m³", "limit": 4000}
            ]
            
            return render_template('aqi.html',
                                 aqi_value=us_aqi,
                                 aqi_info=aqi_info,
                                 location=location,
                                 temperature=round(temperature),
                                 humidity=humidity,
                                 pollutants=pollutants,
                                 lat=lat,
                                 lon=lon,
                                 error=None)
        else:
            # Fallback to sample data
            return render_template('aqi.html',
                                 aqi_value=164,
                                 aqi_info={"name": "Unhealthy", "color": "orange", "icon": "😷",
                                          "message": "Everyone may begin to experience health effects."},
                                 location="Delhi, IN",
                                 temperature=28,
                                 humidity=65,
                                 pollutants=[
                                     {"name": "PM2.5", "value": 85, "unit": "µg/m³", "limit": 35},
                                     {"name": "PM10", "value": 120, "unit": "µg/m³", "limit": 50},
                                     {"name": "O₃", "value": 80, "unit": "µg/m³", "limit": 100},
                                     {"name": "NO₂", "value": 45, "unit": "µg/m³", "limit": 40},
                                     {"name": "SO₂", "value": 18, "unit": "µg/m³", "limit": 20},
                                     {"name": "CO", "value": 450, "unit": "µg/m³", "limit": 4000}
                                 ],
                                 lat=lat,
                                 lon=lon,
                                 error="Using sample data")
    except Exception as e:
        print(f"AQI Error: {e}")
        # Fallback to sample data on error
        return render_template('aqi.html',
                             aqi_value=164,
                             aqi_info={"name": "Unhealthy", "color": "orange", "icon": "😷",
                                      "message": "Everyone may begin to experience health effects."},
                             location="Delhi, IN",
                             temperature=28,
                             humidity=65,
                             pollutants=[
                                 {"name": "PM2.5", "value": 85, "unit": "µg/m³", "limit": 35},
                                 {"name": "PM10", "value": 120, "unit": "µg/m³", "limit": 50},
                                 {"name": "O₃", "value": 80, "unit": "µg/m³", "limit": 100},
                                 {"name": "NO₂", "value": 45, "unit": "µg/m³", "limit": 40},
                                 {"name": "SO₂", "value": 18, "unit": "µg/m³", "limit": 20},
                                 {"name": "CO", "value": 450, "unit": "µg/m³", "limit": 4000}
                             ],
                             lat=lat,
                             lon=lon,
                             error="Unable to fetch data")


# ================= AI ASSISTANT ROUTES =================

@app.route('/assistant')
@login_required
def assistant():
    """AI health assistant page"""
    now = datetime.now()
    return render_template('assistant.html', now=now)


@app.route('/chat', methods=['POST'])
@login_required
def chat():
    """Chat endpoint for AI assistant"""
    try:
        user_message = request.json.get('message')
        if not user_message:
            return jsonify({"reply": "Please provide a message."}), 400

        prompt = f"You are a health assistant. Answer: {user_message}"

        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        
        if response and hasattr(response, 'text'):
            return jsonify({"reply": response.text})
        else:
            return jsonify({"reply": "I couldn't generate a response."}), 500

    except Exception as e:
        return jsonify({"reply": f"Error: {str(e)}"}), 500


# ================= HELP AND SUPPORT ROUTES =================

@app.route('/help')
@login_required
def help():
    """Help and support page"""
    return render_template('help.html')


@app.route('/help-chat', methods=['POST'])
@login_required
def help_chat():
    """Chat endpoint for help/support"""
    try:
        user_message = request.json.get('message')
        prompt = f"You are a support assistant. Answer: {user_message}"
        
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(prompt)
        
        return jsonify({"reply": response.text if hasattr(response, 'text') else "OK"})
    except Exception as e:
        return jsonify({"reply": f"Error: {e}"})


# ================= PROFILE AND REWARDS ROUTES =================

@app.route('/profile')
@login_required
def profile():
    """User profile page"""
    return render_template('profile.html', user=current_user)


@app.route('/rewards')
@login_required
def rewards():
    """Rewards page showing user points"""
    return render_template('rewards.html', points=current_user.reward_points)


@app.route('/premium')
@login_required
def premium():
    """Premium features page"""
    return render_template('premium.html')


# ================= ERROR HANDLERS =================

@app.errorhandler(404)
def not_found_error(error):
    """Handle 404 errors"""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    db.session.rollback()
    return render_template('500.html'), 500


# ================= APPLICATION ENTRY POINT =================
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        print("✅ Database tables created!")
        
        if not User.query.filter_by(email='test@test.com').first():
            test_user = User(
                name='Test User',
                email='test@test.com',
                password='password123',
                weight=70,
                height=170,
                disease='None',
                reward_points=0
            )
            db.session.add(test_user)
            db.session.commit()
            print("✅ Test user created automatically!")
    
    print("\n" + "="*60)
    print("🔥 ECOWELL APPLICATION STARTED SUCCESSFULLY! 🔥")
    print("="*60)
    print("\n📱 OPEN THESE URLS:")
    print("   • Home Page:  http://127.0.0.1:5000")
    print("   • Test Page:  http://127.0.0.1:5000/test")
    print("\n🔑 LOGIN WITH:")
    print("   • Email: test@test.com")      
    print("   • Password: password123")
    print("\n🚀 Server starting... Press CTRL+C to stop")
    print("="*60 + "\n")
    
    app.run(debug=True, host='127.0.0.1', port=5000)
# services/google_fit_service.py
import os
import datetime
import requests
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from flask import session, url_for

# Scopes required for Google Fit
SCOPES = [
    'https://www.googleapis.com/auth/fitness.activity.read',
    'https://www.googleapis.com/auth/fitness.location.read',
    'https://www.googleapis.com/auth/fitness.body.read'
]

def get_flow():
    """Create OAuth flow instance with credentials from .env"""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    
    if not client_id or not client_secret:
        print("❌ Google OAuth credentials not found in .env file")
        return None
    
    # Get the redirect URI
    redirect_uri = url_for('fit_callback', _external=True)
    
    client_config = {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri]
        }
    }
    
    flow = Flow.from_client_config(
        client_config,
        scopes=SCOPES,
        redirect_uri=redirect_uri
    )
    return flow

def get_authorization_url():
    """Generate Google Fit authorization URL"""
    flow = get_flow()
    if not flow:
        return None
    
    auth_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true',
        prompt='consent'
    )
    session['fit_state'] = state
    session.modified = True
    return auth_url

def fetch_token(code):
    """Exchange authorization code for tokens"""
    flow = get_flow()
    if not flow:
        return None
    
    flow.fetch_token(code=code)
    credentials = flow.credentials
    
    session['fit_credentials'] = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }
    session.modified = True
    return credentials

def get_credentials_from_session():
    """Reconstruct credentials from session data"""
    if 'fit_credentials' not in session:
        return None
    
    cred_data = session['fit_credentials']
    
    try:
        credentials = Credentials(
            token=cred_data['token'],
            refresh_token=cred_data['refresh_token'],
            token_uri=cred_data['token_uri'],
            client_id=cred_data['client_id'],
            client_secret=cred_data['client_secret'],
            scopes=cred_data['scopes']
        )
        
        # Refresh if expired
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
            session['fit_credentials']['token'] = credentials.token
            session.modified = True
        
        return credentials
    except Exception as e:
        print(f"❌ Error creating credentials: {e}")
        return None

def get_fit_service():
    """Build and return Google Fit service"""
    credentials = get_credentials_from_session()
    if not credentials:
        return None
    return build('fitness', 'v1', credentials=credentials, cache_discovery=False)

def get_steps_data(days=7):
    """Get steps data from Google Fit (returns UTC dates)"""
    service = get_fit_service()
    if not service:
        print("❌ No service available")
        return None
    
    end_time = datetime.datetime.now()
    start_time = end_time - datetime.timedelta(days=days)
    
    end_nanos = int(end_time.timestamp() * 1e9)
    start_nanos = int(start_time.timestamp() * 1e9)
    
    try:
        # Use dataset API for most accurate data
        dataset_id = f"{start_nanos}-{end_nanos}"
        response = service.users().dataSources().datasets().get(
            userId='me',
            dataSourceId='derived:com.google.step_count.delta:com.google.android.gms:estimated_steps',
            datasetId=dataset_id
        ).execute()
        
        # Dictionary to store daily totals
        daily_totals = {}
        
        # Process EACH individual step point
        for point in response.get('point', []):
            # Convert nanoseconds to datetime (UTC)
            point_time = datetime.datetime.fromtimestamp(int(point['startTimeNanos']) / 1e9)
            date = point_time.strftime('%Y-%m-%d')
            
            # Get steps for this point
            steps = 0
            for value in point.get('value', []):
                steps += value.get('intVal', 0)
            
            # Add to daily total
            if date in daily_totals:
                daily_totals[date] += steps
            else:
                daily_totals[date] = steps
        
        # Convert to list format
        steps_data = [{'date': d, 'steps': s} for d, s in daily_totals.items() if s > 0]
        steps_data.sort(key=lambda x: x['date'])
        
        return steps_data
        
    except Exception as e:
        print(f"❌ Error getting steps: {e}")
        return None

def get_steps_today():
    """Simplified function to get today's steps only"""
    data = get_steps_data(days=1)
    if data and len(data) > 0:
        return data[0]['steps']
    return 0

def revoke_access():
    """Revoke Google Fit access"""
    if 'fit_credentials' in session:
        session.pop('fit_credentials')
    if 'fit_state' in session:
        session.pop('fit_state')
    session.modified = True

from app import app, db, User, Activity
from services import google_fit_service
from datetime import datetime
import time

with app.app_context():
    test_user = User.query.filter_by(email='test@test.com').first()
    
    print("\n" + "="*70)
    print("DIRECTLY CALLING get_steps_data()")
    print("="*70)
    
    start = time.time()
    try:
        result = google_fit_service.get_steps_data(days=1)
        elapsed = time.time() - start
        
        print(f"\n[RESULT] Data received: {result}")
        print(f"[RESULT] Total time: {elapsed:.2f}s")
        
        if result:
            for item in result:
                print(f"[RESULT] {item['date']}: {item['steps']} steps")
        else:
            print("[RESULT] No data returned from Google Fit")
            
    except Exception as e:
        elapsed = time.time() - start
        print(f"[ERROR] {e}")
        print(f"[ERROR] Time before error: {elapsed:.2f}s")
        import traceback
        traceback.print_exc()

print("\n" + "="*70)

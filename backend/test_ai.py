"""Quick test for AI task generation"""
import os
from dotenv import load_dotenv
load_dotenv()

key = os.getenv("GEMINI_API_KEY")
print(f"Key length: {len(key) if key else 0}")
print(f"Key starts with: {key[:10] if key else 'NONE'}")

from services.ai_service import generate_smart_tasks, client
print(f"Client ready: {bool(client)}")

if client:
    print("\nTesting task generation for '30 günde Python öğren' with 30 days...")
    try:
        tasks = generate_smart_tasks(
            goal_title="30 günde Python öğren",
            total_days=30,
            description="Sıfırdan Python programlama dilini öğrenmek istiyorum."
        )
        print(f"\nGenerated {len(tasks)} tasks:")
        for i, t in enumerate(tasks[:10]):
            print(f"  {i+1}. {t}")
        if len(tasks) > 10:
            print(f"  ... and {len(tasks)-10} more tasks")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
else:
    print("No client - API key missing or invalid")

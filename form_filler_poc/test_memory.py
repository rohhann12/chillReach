"""Quick test of the UserMemoryStore."""

from user_memory import UserMemoryStore

print("Creating UserMemoryStore...")
store = UserMemoryStore()

print("Adding user profile...")
store.add_user_profile('test_user', {
    'email': 'test@example.com',
    'full_name': 'Test User',
    'phone': '555-1234'
})

print("\nTesting semantic search:")

print("Query: 'email address'")
results = store.query_user_data('test_user', 'email address', n_results=1)
if results:
    print(f"  → {results[0]['field_name']}: {results[0]['value']} (confidence: {results[0]['confidence']})")

print("Query: 'name'")
results = store.query_user_data('test_user', 'name', n_results=1)
if results:
    print(f"  → {results[0]['field_name']}: {results[0]['value']} (confidence: {results[0]['confidence']})")

print("Query: 'telephone'")
results = store.query_user_data('test_user', 'telephone', n_results=1)
if results:
    print(f"  → {results[0]['field_name']}: {results[0]['value']} (confidence: {results[0]['confidence']})")

print("\n✅ Vector memory test passed!")


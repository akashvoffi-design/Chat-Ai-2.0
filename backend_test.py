import requests
import sys
import json
from datetime import datetime

class ChatbotAPITester:
    def __init__(self, base_url="https://chatwise-36.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
        
        result = {
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {name}")
        if details:
            print(f"    Details: {details}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            details = f"Status: {response.status_code}"
            
            if not success:
                details += f" (Expected: {expected_status})"
                try:
                    error_data = response.json()
                    details += f", Response: {error_data}"
                except:
                    details += f", Response: {response.text[:200]}"
            
            self.log_test(name, success, details)
            
            if success:
                try:
                    return response.json()
                except:
                    return {}
            return None

        except Exception as e:
            self.log_test(name, False, f"Error: {str(e)}")
            return None

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_register_user(self, username, password):
        """Test user registration"""
        data = {"username": username, "password": password}
        response = self.run_test("User Registration", "POST", "auth/register", 200, data)
        
        if response and 'token' in response and 'user' in response:
            self.token = response['token']
            self.user = response['user']
            return True
        return False

    def test_register_duplicate_user(self, username, password):
        """Test duplicate user registration (should fail)"""
        data = {"username": username, "password": password}
        return self.run_test("Duplicate User Registration", "POST", "auth/register", 400, data)

    def test_login_user(self, username, password):
        """Test user login"""
        data = {"username": username, "password": password}
        response = self.run_test("User Login", "POST", "auth/login", 200, data)
        
        if response and 'token' in response and 'user' in response:
            self.token = response['token']
            self.user = response['user']
            return True
        return False

    def test_login_invalid_credentials(self):
        """Test login with invalid credentials"""
        data = {"username": "nonexistent", "password": "wrongpass"}
        return self.run_test("Invalid Login", "POST", "auth/login", 401, data)

    def test_get_conversations(self):
        """Test getting conversations"""
        response = self.run_test("Get Conversations", "GET", "conversations", 200)
        return response if response is not None else []

    def test_send_message_new_conversation(self, message):
        """Test sending message to create new conversation"""
        data = {"message": message}
        response = self.run_test("Send Message (New Conversation)", "POST", "chat", 200, data)
        
        if response and 'conversation_id' in response and 'message' in response:
            return response['conversation_id']
        return None

    def test_send_message_existing_conversation(self, conversation_id, message):
        """Test sending message to existing conversation"""
        data = {"conversation_id": conversation_id, "message": message}
        response = self.run_test("Send Message (Existing Conversation)", "POST", "chat", 200, data)
        return response is not None

    def test_get_messages(self, conversation_id):
        """Test getting messages from conversation"""
        response = self.run_test("Get Messages", "GET", f"conversations/{conversation_id}/messages", 200)
        return response if response is not None else []

    def test_delete_conversation(self, conversation_id):
        """Test deleting conversation"""
        return self.run_test("Delete Conversation", "DELETE", f"conversations/{conversation_id}", 200)

    def test_unauthorized_access(self):
        """Test accessing protected endpoints without token"""
        # Temporarily remove token
        temp_token = self.token
        self.token = None
        
        result = self.run_test("Unauthorized Access", "GET", "conversations", 401)
        
        # Restore token
        self.token = temp_token
        return result

def main():
    print("🚀 Starting Chatbot API Tests")
    print("=" * 50)
    
    tester = ChatbotAPITester()
    test_username = f"testuser_{datetime.now().strftime('%H%M%S')}"
    test_password = "TestPass123!"
    
    # Test 1: Root endpoint
    tester.test_root_endpoint()
    
    # Test 2: User registration
    if not tester.test_register_user(test_username, test_password):
        print("❌ Registration failed, stopping tests")
        return 1
    
    # Test 3: Duplicate registration (should fail)
    tester.test_register_duplicate_user(test_username, test_password)
    
    # Test 4: Login with valid credentials
    if not tester.test_login_user(test_username, test_password):
        print("❌ Login failed, stopping tests")
        return 1
    
    # Test 5: Login with invalid credentials
    tester.test_login_invalid_credentials()
    
    # Test 6: Unauthorized access
    tester.test_unauthorized_access()
    
    # Test 7: Get conversations (should be empty initially)
    conversations = tester.test_get_conversations()
    
    # Test 8: Send first message (creates new conversation)
    conversation_id = tester.test_send_message_new_conversation("Hello, this is a test message!")
    if not conversation_id:
        print("❌ Failed to create conversation, stopping chat tests")
        return 1
    
    # Test 9: Send second message to existing conversation
    tester.test_send_message_existing_conversation(conversation_id, "This is a follow-up message.")
    
    # Test 10: Get messages from conversation
    messages = tester.test_get_messages(conversation_id)
    
    # Test 11: Get conversations again (should have our new conversation)
    updated_conversations = tester.test_get_conversations()
    
    # Test 12: Delete conversation
    tester.test_delete_conversation(conversation_id)
    
    # Print final results
    print("\n" + "=" * 50)
    print("📊 TEST SUMMARY")
    print("=" * 50)
    print(f"Total Tests: {tester.tests_run}")
    print(f"Passed: {tester.tests_passed}")
    print(f"Failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    # Save detailed results
    with open('/app/backend_test_results.json', 'w') as f:
        json.dump({
            'summary': {
                'total_tests': tester.tests_run,
                'passed_tests': tester.tests_passed,
                'failed_tests': tester.tests_run - tester.tests_passed,
                'success_rate': (tester.tests_passed/tester.tests_run)*100
            },
            'test_results': tester.test_results
        }, f, indent=2)
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())
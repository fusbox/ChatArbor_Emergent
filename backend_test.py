#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime
from typing import Dict, Any, Optional

class RAGJobPortalTester:
    def __init__(self, base_url="https://talentrag-bot.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = "test_session_1763051970722"  # From MongoDB setup
        self.user_id = "test-user-1763051970722"
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.session_token}'
        }
        self.cookies = {'session_token': self.session_token}
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            status = "✅ PASS"
        else:
            status = "❌ FAIL"
        
        result = f"{status} - {name}"
        if details:
            result += f" | {details}"
        
        print(result)
        self.test_results.append({
            "name": name,
            "success": success,
            "details": details
        })
        return success

    def make_request(self, method: str, endpoint: str, data: Dict = None, files: Dict = None) -> tuple[bool, Dict]:
        """Make HTTP request and return success status and response data"""
        url = f"{self.api_url}/{endpoint}"
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=self.headers, cookies=self.cookies)
            elif method == 'POST':
                if files:
                    # Remove Content-Type for file uploads
                    headers = {k: v for k, v in self.headers.items() if k != 'Content-Type'}
                    response = requests.post(url, headers=headers, cookies=self.cookies, files=files)
                else:
                    response = requests.post(url, headers=self.headers, cookies=self.cookies, json=data)
            elif method == 'PUT':
                response = requests.put(url, headers=self.headers, cookies=self.cookies, json=data)
            elif method == 'DELETE':
                response = requests.delete(url, headers=self.headers, cookies=self.cookies)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            if response.status_code in [200, 201]:
                try:
                    return True, response.json()
                except:
                    return True, {"message": "Success"}
            else:
                return False, {
                    "status_code": response.status_code,
                    "error": response.text[:200]
                }

        except Exception as e:
            return False, {"error": str(e)}

    def test_auth_endpoints(self):
        """Test authentication endpoints"""
        print("\n🔐 Testing Authentication Endpoints...")
        
        # Test /auth/me
        success, data = self.make_request('GET', 'auth/me')
        self.log_test("GET /auth/me", success, 
                     f"User: {data.get('name', 'Unknown')}" if success else data.get('error', ''))
        
        # Test logout (but don't actually logout)
        # success, data = self.make_request('POST', 'auth/logout')
        # self.log_test("POST /auth/logout", success, data.get('message', ''))

    def test_chat_endpoints(self):
        """Test chat functionality"""
        print("\n💬 Testing Chat Endpoints...")
        
        # Test chat message
        chat_data = {"message": "What software engineering jobs are available?"}
        success, data = self.make_request('POST', 'chat', chat_data)
        message_id = data.get('message_id') if success else None
        self.log_test("POST /chat", success, 
                     f"Response length: {len(data.get('message', ''))}" if success else data.get('error', ''))
        
        # Wait a bit for the message to be saved
        time.sleep(1)
        
        # Test chat history
        success, data = self.make_request('GET', 'chat/history')
        self.log_test("GET /chat/history", success, 
                     f"Messages: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))
        
        return message_id

    def test_job_endpoints(self):
        """Test job listing endpoints"""
        print("\n💼 Testing Job Endpoints...")
        
        # Test get jobs (public endpoint)
        success, data = self.make_request('GET', 'jobs')
        self.log_test("GET /jobs", success, 
                     f"Jobs found: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))
        
        # Test create job
        job_data = {
            "title": "Senior Python Developer",
            "company": "Test Company",
            "location": "Remote",
            "description": "We are looking for a senior Python developer with FastAPI experience.",
            "requirements": ["Python 3.8+", "FastAPI", "MongoDB", "5+ years experience"],
            "salary_range": "$120,000 - $150,000",
            "job_type": "Full-time"
        }
        success, data = self.make_request('POST', 'jobs', job_data)
        job_id = data.get('id') if success else None
        self.log_test("POST /jobs", success, 
                     f"Job ID: {job_id}" if success else data.get('error', ''))
        
        # Test delete job
        if job_id:
            success, data = self.make_request('DELETE', f'jobs/{job_id}')
            self.log_test("DELETE /jobs/{id}", success, data.get('message', ''))
        
        return job_id

    def test_prompt_endpoints(self):
        """Test prompt management endpoints"""
        print("\n📝 Testing Prompt Endpoints...")
        
        # Test get prompts
        success, data = self.make_request('GET', 'prompts')
        self.log_test("GET /prompts", success, 
                     f"Prompts: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))
        
        # Test create prompt
        prompt_data = {
            "name": "Test Prompt",
            "content": "You are a helpful job portal assistant for testing purposes.",
            "is_active": False
        }
        success, data = self.make_request('POST', 'prompts', prompt_data)
        prompt_id = data.get('id') if success else None
        self.log_test("POST /prompts", success, 
                     f"Prompt ID: {prompt_id}" if success else data.get('error', ''))
        
        # Test update prompt (activate)
        if prompt_id:
            update_data = {"is_active": True}
            success, data = self.make_request('PUT', f'prompts/{prompt_id}', update_data)
            self.log_test("PUT /prompts/{id}", success, data.get('message', ''))
            
            # Test delete prompt
            success, data = self.make_request('DELETE', f'prompts/{prompt_id}')
            self.log_test("DELETE /prompts/{id}", success, data.get('message', ''))
        
        return prompt_id

    def test_document_endpoints(self):
        """Test document upload endpoints"""
        print("\n📄 Testing Document Endpoints...")
        
        # Test get documents
        success, data = self.make_request('GET', 'documents')
        self.log_test("GET /documents", success, 
                     f"Documents: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))
        
        # Test document upload (create a simple text file)
        test_content = "This is a test document for RAG context. It contains information about software engineering best practices and job requirements."
        files = {'file': ('test_document.txt', test_content, 'text/plain')}
        success, data = self.make_request('POST', 'documents/upload', files=files)
        doc_id = data.get('id') if success else None
        self.log_test("POST /documents/upload", success, 
                     f"Document ID: {doc_id}" if success else data.get('error', ''))
        
        # Test delete document
        if doc_id:
            success, data = self.make_request('DELETE', f'documents/{doc_id}')
            self.log_test("DELETE /documents/{id}", success, data.get('message', ''))
        
        return doc_id

    def test_feedback_endpoints(self, message_id: Optional[str]):
        """Test feedback endpoints"""
        print("\n⭐ Testing Feedback Endpoints...")
        
        # Test submit feedback
        if message_id:
            feedback_data = {
                "message_id": message_id,
                "rating": 5,
                "comment": "Great response! Very helpful."
            }
            success, data = self.make_request('POST', 'feedback', feedback_data)
            self.log_test("POST /feedback", success, data.get('message', ''))
        else:
            self.log_test("POST /feedback", False, "No message_id available")
        
        # Test get feedback
        success, data = self.make_request('GET', 'feedback')
        self.log_test("GET /feedback", success, 
                     f"Feedback entries: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))

    def test_admin_endpoints(self):
        """Test admin endpoints"""
        print("\n👑 Testing Admin Endpoints...")
        
        # Test analytics
        success, data = self.make_request('GET', 'admin/analytics')
        self.log_test("GET /admin/analytics", success, 
                     f"Users: {data.get('total_users', 0)}, Chats: {data.get('total_chats', 0)}" if success else data.get('error', ''))
        
        # Test chat logs
        success, data = self.make_request('GET', 'admin/chat-logs')
        self.log_test("GET /admin/chat-logs", success, 
                     f"Chat logs: {len(data) if isinstance(data, list) else 0}" if success else data.get('error', ''))

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting RAG Job Portal Backend API Tests")
        print(f"Base URL: {self.base_url}")
        print(f"Test User: {self.user_id}")
        print("=" * 60)
        
        # Run test suites
        self.test_auth_endpoints()
        message_id = self.test_chat_endpoints()
        self.test_job_endpoints()
        self.test_prompt_endpoints()
        self.test_document_endpoints()
        self.test_feedback_endpoints(message_id)
        self.test_admin_endpoints()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    tester = RAGJobPortalTester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())
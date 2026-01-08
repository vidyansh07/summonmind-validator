"""
Test script for SummonMind Backend Screening Assignment.
Runs validation tests against the running server using sample JSON files.
"""

import json
import requests
import sys
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
VALIDATE_ENDPOINT = f"{BASE_URL}/validate"
SAMPLES_DIR = Path(__file__).parent / "samples"


def load_sample(filename: str) -> dict:
    """Load a sample JSON file."""
    filepath = SAMPLES_DIR / filename
    if not filepath.exists():
        print(f"❌ Sample file not found: {filepath}")
        sys.exit(1)
    
    with open(filepath, 'r') as f:
        return json.load(f)


def test_valid_payload():
    """Test with a valid payload that should pass all validations."""
    print("\n" + "="*60)
    print("TEST 1: Valid Payload")
    print("="*60)
    
    payload = load_sample("valid.json")
    
    print("\n📤 Request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(VALIDATE_ENDPOINT, json=payload)
        
        print(f"\n📥 Response Status: {response.status_code}")
        print("\nResponse Body:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 200:
            data = response.json()
            if "validatedData" in data:
                print("\n✅ TEST PASSED: Valid payload accepted")
                print(f"   - Full name resolved: {data['validatedData'].get('fullName')}")
                print(f"   - Greeting resolved: {data['validatedData'].get('greeting')}")
                return True
            else:
                print("\n❌ TEST FAILED: Expected 'validatedData' in response")
                return False
        else:
            print("\n❌ TEST FAILED: Expected status 200")
            return False
            
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server. Is it running?")
        print("   Run: python main.py")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False


def test_invalid_payload():
    """Test with an invalid payload that should fail validation."""
    print("\n" + "="*60)
    print("TEST 2: Invalid Payload (Type Mismatch)")
    print("="*60)
    
    payload = load_sample("invalid.json")
    
    print("\n📤 Request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(VALIDATE_ENDPOINT, json=payload)
        
        print(f"\n📥 Response Status: {response.status_code}")
        print("\nResponse Body:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 400:
            data = response.json()
            if "detail" in data and ("errors" in data["detail"] or "error" in data["detail"]):
                print("\n✅ TEST PASSED: Invalid payload rejected with errors")
                errors = data["detail"].get("errors", [data["detail"].get("error")])
                for error in errors:
                    print(f"   - {error}")
                return True
            else:
                print("\n❌ TEST FAILED: Expected error details in response")
                return False
        else:
            print("\n❌ TEST FAILED: Expected status 400")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False


def test_missing_field():
    """Test with missing required field."""
    print("\n" + "="*60)
    print("TEST 3: Missing Required Field")
    print("="*60)
    
    payload = {
        "schema": {
            "firstName": "string",
            "lastName": "string",
            "age": "number"
        },
        "data": {
            "firstName": "Alice"
            # Missing lastName and age
        },
        "rules": []
    }
    
    print("\n📤 Request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(VALIDATE_ENDPOINT, json=payload)
        
        print(f"\n📥 Response Status: {response.status_code}")
        print("\nResponse Body:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 400:
            print("\n✅ TEST PASSED: Missing fields detected")
            return True
        else:
            print("\n❌ TEST FAILED: Expected status 400")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False


def test_rule_failure():
    """Test with data that fails a rule."""
    print("\n" + "="*60)
    print("TEST 4: Rule Validation Failure")
    print("="*60)
    
    payload = {
        "schema": {
            "age": "number"
        },
        "data": {
            "age": 16
        },
        "rules": [
            {
                "field": "age",
                "condition": "value >= 18",
                "message": "Must be 18 or older"
            }
        ]
    }
    
    print("\n📤 Request:")
    print(json.dumps(payload, indent=2))
    
    try:
        response = requests.post(VALIDATE_ENDPOINT, json=payload)
        
        print(f"\n📥 Response Status: {response.status_code}")
        print("\nResponse Body:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 400:
            data = response.json()
            if "detail" in data and "errors" in data["detail"]:
                errors = data["detail"]["errors"]
                if any("18 or older" in error for error in errors):
                    print("\n✅ TEST PASSED: Rule failure detected correctly")
                    return True
            print("\n❌ TEST FAILED: Expected specific rule error message")
            return False
        else:
            print("\n❌ TEST FAILED: Expected status 400")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False


def test_server_health():
    """Test if server is running."""
    print("\n" + "="*60)
    print("TEST 0: Server Health Check")
    print("="*60)
    
    try:
        response = requests.get(BASE_URL)
        
        print(f"📥 Response Status: {response.status_code}")
        print("\nResponse Body:")
        print(json.dumps(response.json(), indent=2))
        
        if response.status_code == 200:
            print("\n✅ Server is running")
            return True
        else:
            print("\n❌ Server returned unexpected status")
            return False
            
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server")
        print("   Please start the server: python main.py")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        return False


def main():
    """Run all tests."""
    print("\n" + "🚀 "*20)
    print("SummonMind Backend Screening Assignment - Test Suite")
    print("🚀 "*20)
    
    results = []
    
    # Run tests
    results.append(("Server Health", test_server_health()))
    results.append(("Valid Payload", test_valid_payload()))
    results.append(("Invalid Payload", test_invalid_payload()))
    results.append(("Missing Field", test_missing_field()))
    results.append(("Rule Failure", test_rule_failure()))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print("\n" + "-"*60)
    print(f"Results: {passed}/{total} tests passed")
    print("-"*60)
    
    if passed == total:
        print("\n🎉 All tests passed! 🎉")
        sys.exit(0)
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        sys.exit(1)


if __name__ == "__main__":
    main()

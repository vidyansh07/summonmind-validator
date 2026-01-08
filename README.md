# SummonMind Backend Screening Assignment

A lightweight Python service for validating JSON data against dynamic schemas and executing declarative rules.

## Tech Stack

- **Python 3.9+**
- **FastAPI** - Modern web framework for building APIs
- **Pydantic** - Data validation using Python type annotations
- **Uvicorn** - ASGI server for running FastAPI

## Features

- ✅ **Type Validation** - Validates fields against `string`, `number`, `boolean` types
- ✅ **Computed Fields** - Resolves template strings like `{{firstName}} {{lastName}}`
- ✅ **Depth Guard** - Prevents infinite recursion (max 5 levels)
- ✅ **Rule Evaluation** - Executes declarative conditions (e.g., `value >= 18`)

## Setup

### 1. Clone or Navigate to the Repository

```bash
cd c:\Assignment
```

### 2. Create a Virtual Environment (Recommended)

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

## Running the Service

Start the server with:

```bash
python main.py
```

Or using uvicorn directly:

```bash
uvicorn main:app --reload
```

The service will be available at: `http://localhost:8000`

## API Documentation

Once running, visit:
- **Interactive API Docs**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

## Usage Examples

### Valid Request

```bash
curl -X POST "http://localhost:8000/validate" ^
  -H "Content-Type: application/json" ^
  -d "{\"schema\": {\"firstName\": \"string\", \"lastName\": \"string\", \"age\": \"number\", \"fullName\": \"string\"}, \"data\": {\"firstName\": \"John\", \"lastName\": \"Doe\", \"age\": 25, \"fullName\": \"{{firstName}} {{lastName}}\"}, \"rules\": [{\"field\": \"age\", \"condition\": \"value >= 18\", \"message\": \"Must be 18 or older\"}]}"
```

**Expected Response:**
```json
{
  "validatedData": {
    "firstName": "John",
    "lastName": "Doe",
    "age": 25,
    "fullName": "John Doe"
  }
}
```

### Invalid Request (Type Mismatch)

```bash
curl -X POST "http://localhost:8000/validate" ^
  -H "Content-Type: application/json" ^
  -d "{\"schema\": {\"firstName\": \"string\", \"age\": \"number\"}, \"data\": {\"firstName\": \"John\", \"age\": \"not-a-number\"}, \"rules\": []}"
```

**Expected Response:**
```json
{
  "detail": {
    "errors": [
      "Field 'age' should be of type 'number'"
    ]
  }
}
```

### Invalid Request (Rule Failure)

```bash
curl -X POST "http://localhost:8000/validate" ^
  -H "Content-Type: application/json" ^
  -d "{\"schema\": {\"age\": \"number\"}, \"data\": {\"age\": 16}, \"rules\": [{\"field\": \"age\", \"condition\": \"value >= 18\", \"message\": \"Must be 18 or older\"}]}"
```

**Expected Response:**
```json
{
  "detail": {
    "errors": [
      "Must be 18 or older"
    ]
  }
}
```

## Testing

Run the automated test script:

```bash
python test_assignment.py
```

This script tests both valid and invalid scenarios using the sample JSON files.

## Project Structure

```
c:\Assignment\
├── main.py                  # Core application logic
├── requirements.txt         # Python dependencies
├── README.md               # This file
├── ARCHITECTURE.md         # Design documentation
├── test_assignment.py      # Automated test script
└── samples/
    ├── valid.json          # Valid test payload
    └── invalid.json        # Invalid test payload
```

## Stopping the Service

Press `Ctrl+C` in the terminal where the service is running.

## Development Notes

- The service uses Python's `eval()` for rule evaluation (documented as acceptable for this screening assignment)
- Depth guard prevents infinite recursion in computed field resolution
- All validation errors are returned with HTTP 400 status code
- The service is single-file (`main.py`) for simplicity as requested

## Health Check

```bash
curl http://localhost:8000/
```

**Response:**
```json
{
  "service": "SummonMind Validator",
  "status": "running",
  "endpoints": ["/validate"]
}
```

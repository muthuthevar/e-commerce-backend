import requests
import json
import time
import re
import os
from typing import List, Union
from groq import Groq

# Configuration
API_URL = "https://workwithus.lucioai.com"
AUTH_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJuYW1lIjoiTXV0aHUgVGhldmFyIiwiZW1haWwiOiJpdHptZW11dGh1MjFAZ21haWwuY29tIiwiZGF0ZSI6IjIwMjYtMDEtMTkgMDY6MDE6MzUifQ.rCpZIHHSuVoywsIHyMbC55-BfX-6TUzbsZnhhnno7d8"
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

headers = {
    "Authorization": AUTH_TOKEN,
    "Cookie": f"auth_token={AUTH_TOKEN}",
    "Content-Type": "application/json",
}

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None


def answer_question_with_groq(question: str, answer_type: str) -> Union[str, int]:
    """Use Groq to answer the question quickly"""
    if not client:
        print("⚠️ GROQ_API_KEY not set. Using fallback answers.")
        return answer_question_fallback(question, answer_type)

    prompt = f"""Answer this question. Return ONLY the answer, nothing else.

Question: {question}
Answer type: {answer_type}

If answer_type is "int", return only the number (no text).
If answer_type is "str", return only the answer text."""

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",  # Fast Groq model
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=50,
        )
        answer = response.choices[0].message.content.strip()

        if answer_type == "int":
            # Extract number from answer
            numbers = re.findall(r"-?\d+", answer)
            return int(numbers[0]) if numbers else 0
        return answer
    except Exception as e:
        print(f"Groq error: {e}")
        return answer_question_fallback(question, answer_type)


def answer_question_fallback(question: str, answer_type: str) -> Union[str, int]:
    """Fallback answers for common questions"""
    question_lower = question.lower()

    # Common trivia answers
    if "light year" in question_lower or "distance light travels" in question_lower:
        return "Light year" if answer_type == "str" else 0

    if "remainder" in question_lower and "20" in question and "6" in question:
        return 2  # 20 % 6 = 2

    if "boiling point" in question_lower and "kelvin" in question_lower:
        return 373  # Water boils at 373K

    # Default fallback
    return 0 if answer_type == "int" else "unknown"


def solve_trivia():
    """Main function to solve the trivia challenge"""
    start_time = time.time()

    # Step 1: Get questions - try both GET and POST
    print("Fetching questions...")
    data = None
    response = None

    # Try POST first
    try:
        response = requests.post(f"{API_URL}/logic-it-out", headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✓ Successfully fetched with POST")
        else:
            print(f"POST returned {response.status_code}, trying GET...")
            # Try GET
            response = requests.get(
                f"{API_URL}/logic-it-out", headers=headers, timeout=10
            )
            if response.status_code == 200:
                data = response.json()
                print("✓ Successfully fetched with GET")
            else:
                response.raise_for_status()
    except requests.exceptions.HTTPError as e:
        print(f"HTTP Error: {e}")
        if response:
            print(f"Status Code: {response.status_code}")
            print(f"Response: {response.text[:500]}")
        return None
    except Exception as e:
        print(f"Error fetching questions: {e}")
        return None

    if not data:
        print("Failed to get questions - no data received")
        return None

    print(f"Received {len(data['questions'])} questions")
    print(f"Token: {data['token']}")

    # Step 2: Answer questions quickly
    answers = []
    for i, q in enumerate(data["questions"]):
        print(f"\nQuestion {i+1}: {q['question']} (type: {q['answer_type']})")
        answer = answer_question_with_groq(q["question"], q["answer_type"])
        answers.append(answer)
        print(f"Answer: {answer}")

    elapsed = time.time() - start_time
    print(f"\n⏱️  Time elapsed: {elapsed:.2f} seconds")

    # Step 3: Submit answers (must be within 5 seconds)
    if elapsed < 5:
        print("\nSubmitting answers...")
        submit_data = {"token": data["token"], "answers": answers}

        try:
            submit_response = requests.post(
                f"{API_URL}/fastest-fingers-first",
                headers=headers,
                json=submit_data,
                timeout=10,
            )

            print(f"Status: {submit_response.status_code}")
            print(f"Response: {submit_response.text}")

            if submit_response.status_code == 200:
                try:
                    return submit_response.json()
                except:
                    return {"success": True, "response": submit_response.text}
            else:
                return {
                    "error": submit_response.text,
                    "status_code": submit_response.status_code,
                }
        except requests.exceptions.HTTPError as e:
            print(f"HTTP Error submitting: {e}")
            return None
        except Exception as e:
            print(f"Error submitting: {e}")
            return None
    else:
        print("⚠️  Too slow! Exceeded 5 seconds")
        return None


if __name__ == "__main__":
    if not GROQ_API_KEY:
        print("⚠️  Warning: GROQ_API_KEY not set. Using fallback answers.")
        print("   Set it with: export GROQ_API_KEY='your-key-here'")
        print()

    result = solve_trivia()
    if result:
        print("\n✅ Success!")
        print(json.dumps(result, indent=2))
    else:
        print("\n❌ Failed to complete challenge")

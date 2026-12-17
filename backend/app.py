
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import requests
import os
import time

load_dotenv()

app = Flask(__name__)
CORS(app)

API_KEY = os.getenv("OPENROUTER_API_KEY")

API_URL = "https://openrouter.ai/api/v1/chat/completions"

@app.route("/generate-plan", methods=["POST"])
def generate_plan():

    start_time = time.time()

    try:
        if not API_KEY:
            return jsonify({
                "error": "OpenRouter API key is missing."
            }), 500

        data = request.get_json(silent=True) or {}

        destination = data.get("destination")
        budget = data.get("budget")
        days = data.get("days")

        if not destination or not budget or not days:
            return jsonify({
                "error": "Destination, budget and days are required."
            }), 400

        prompt = f"""
Create a practical {days}-day travel itinerary for {destination},
India, within a total budget of ₹{budget}.

Include:

1. Short destination introduction.
2. Day-wise morning, afternoon and evening activities.
3. Famous tourist attractions.
4. Local food recommendations.
5. Budget hotels and hostels.
6. Approximate budget breakdown.
7. Local transport options.
8. Shopping places and famous items.
9. Safety and travel tips.
10. Best photography and sunset spots.

Make the itinerary realistic, easy to understand,
well-organized with headings and bullet points.

Respect the total budget and avoid repeating activities.
Mention when prices are approximate.
"""

        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "openrouter/free",
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": 1800,
                "temperature": 0.7
            },
            timeout=(10, 90)
        )

        elapsed = round(time.time() - start_time, 2)

        print(f"AI API response time: {elapsed} seconds")

        try:
            result = response.json()
        except ValueError:
            return jsonify({
                "error": "Invalid response received from AI provider."
            }), 502

        if response.status_code != 200:
            error_message = result.get("error", {}).get(
                "message", "AI provider request failed."
            )

            return jsonify({
                "error": error_message
            }), 502

        choices = result.get("choices", [])

        if not choices:
            return jsonify({
                "error": "No AI response received."
            }), 502

        plan = choices[0].get("message", {}).get("content", "")

        if not plan:
            return jsonify({
                "error": "AI returned an empty travel plan."
            }), 502

        return jsonify({
            "plan": plan,
            "response_time": elapsed
        })

    except requests.exceptions.Timeout:
        return jsonify({
            "error": "AI response is taking too long. Please try again."
        }), 504

    except requests.exceptions.RequestException as e:
        return jsonify({
            "error": f"API connection failed: {str(e)}"
        }), 502

    except Exception as e:
        print("Backend error:", str(e))

        return jsonify({
            "error": "Something went wrong while generating your plan."
        }), 500


if __name__ == "__main__":
    app.run(debug=True)

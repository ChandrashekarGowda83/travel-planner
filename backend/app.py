
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import requests
import os
import time

# ----------------------------------
# CONFIGURATION
# ----------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

app = Flask(__name__)
CORS(app)

API_KEY = os.getenv("OPENROUTER_API_KEY")

API_URL = "https://openrouter.ai/api/v1/chat/completions"

MODEL = "nvidia/nemotron-3.5-super-vl:free"


# ----------------------------------
# TEST BACKEND
# ----------------------------------

@app.route("/test", methods=["GET"])
def test():
    return jsonify({
        "message": "MY TRAVEL PLANNER BACKEND IS RUNNING"
    })


# ----------------------------------
# GENERATE TRAVEL PLAN
# ----------------------------------

@app.route("/generate-plan", methods=["POST"])
def generate_plan():

    print("GENERATE PLAN API CALLED!", flush=True)

    start_time = time.time()

    try:

        # Check API key
        if not API_KEY:
            return jsonify({
                "error": "OpenRouter API key is missing."
            }), 500

        # Get frontend data
        data = request.get_json(silent=True) or {}

        destination = data.get("destination")
        budget = data.get("budget")
        days = data.get("days")

        if not destination or not budget or not days:
            return jsonify({
                "error": "Destination, budget and days are required."
            }), 400

        # ----------------------------------
        # AI PROMPT
        # ----------------------------------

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

Do not generate empty bullet points.
Do not use "-" or "--" as placeholders.
Every activity must contain a real place name
or a meaningful travel activity.
If information is unavailable, skip that item.
Never create a Maps button for empty text.
"""

        # ----------------------------------
        # OPENROUTER API REQUEST
        # ----------------------------------

        response = requests.post(
            API_URL,

            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json"
            },

            json={
                "model": MODEL,

                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],

                "max_tokens": 2500,

                "reasoning": {
                    "enabled": False
                },

                "temperature": 0.7
            },

            timeout=(10, 90)
        )

        elapsed = round(time.time() - start_time, 2)

        print("HTTP Status:", response.status_code, flush=True)

        # ----------------------------------
        # READ API RESPONSE
        # ----------------------------------

        try:
            result = response.json()

        except ValueError:
            print("Invalid JSON response from AI provider.", flush=True)

            return jsonify({
                "error": "Invalid response received from AI provider."
            }), 502

        print("Selected Model:", result.get("model"), flush=True)

        print(
            "API Response Time:",
            elapsed,
            "seconds",
            flush=True
        )

        # ----------------------------------
        # CHECK API ERRORS
        # ----------------------------------

        if response.status_code != 200:

            error_message = result.get("error", {}).get(
                "message",
                "AI provider request failed."
            )

            print("OpenRouter Error:", error_message, flush=True)

            return jsonify({
                "error": error_message
            }), 502

        # ----------------------------------
        # EXTRACT AI RESPONSE
        # ----------------------------------

        choices = result.get("choices", [])

        if not choices:

            return jsonify({
                "error": "No AI response received."
            }), 502

        choice = choices[0]

        message = choice.get("message", {})

        plan = message.get("content", "")

        # Handle list-based content responses
        if isinstance(plan, list):

            plan = "\n".join(
                item.get("text", "")
                for item in plan
                if isinstance(item, dict)
                and item.get("text")
            )

        # ----------------------------------
        # CHECK EMPTY AI RESPONSE
        # ----------------------------------

        if not isinstance(plan, str) or not plan.strip():

            finish_reason = choice.get("finish_reason")

            usage = result.get("usage", {})

            print("Empty AI Response!", flush=True)
            print("Finish Reason:", finish_reason, flush=True)
            print("Usage:", usage, flush=True)

            return jsonify({
                "error": "AI could not generate the final travel plan. Please try again."
            }), 502

        # ----------------------------------
        # SUCCESS RESPONSE
        # ----------------------------------

        print("Travel plan generated successfully!", flush=True)

        return jsonify({
            "plan": plan,
            "response_time": elapsed
        }), 200

    # ----------------------------------
    # ERROR HANDLING
    # ----------------------------------

    except requests.exceptions.Timeout:

        return jsonify({
            "error": "AI response is taking too long. Please try again."
        }), 504

    except requests.exceptions.RequestException as e:

        print("API Connection Error:", str(e), flush=True)

        return jsonify({
            "error": "API connection failed. Please try again."
        }), 502

    except Exception as e:

        print("Backend Error:", str(e), flush=True)

        return jsonify({
            "error": "Something went wrong while generating your plan."
        }), 500


# ----------------------------------
# START FLASK SERVER
# ----------------------------------

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )

import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.gemini_provider import GeminiProvider
from demo_weather_agent.agent import DemoReActAgent
from demo_weather_agent.tools import get_weather, recommend_outfit

# Configured tools list
demo_tools = [
    {
        "name": "get_weather",
        "description": "Retrieves weather info (temperature, rain). Format: get_weather(location: str)",
        "func": get_weather
    },
    {
        "name": "recommend_outfit",
        "description": "Recommends outfit. Format: recommend_outfit(temperature: float, condition: str). IMPORTANT: The temperature argument MUST be in Fahrenheit.",
        "func": recommend_outfit
    }
]

def main():
    load_dotenv(override=True)
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("DEFAULT_MODEL", "gemini-2.5-flash")
    
    provider = GeminiProvider(model_name=model_name, api_key=api_key)
    agent = DemoReActAgent(llm=provider, tools=demo_tools, max_steps=5)
    
    # Query Hanoi - which has a mock condition of "Heavy Rain, 18°C"
    # With a weak prompt, the agent will likely guess or bypass weather retrieval
    query = "I am going out in Hanoi today. What should I wear?"
    
    print("\n=== RUNNING FAILURE DEMO ===")
    print("This demo uses a weak system prompt. Observe how the agent fails to check the weather")
    print("and guesses the outfit directly, showing why the final answer is a lie.")
    print("=" * 60)
    
    agent.run(query, weak_prompt=True)

if __name__ == "__main__":
    main()

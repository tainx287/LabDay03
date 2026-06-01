# Tools for Weather & Outfit Agent Demo

def get_weather(location: str) -> str:
    """
    Retrieves the current weather conditions and temperature for a given location.
    Argument format: get_weather(location: str)
    """
    loc_lower = location.strip().lower()
    
    # Mock data
    weather_db = {
        "hanoi": "Condition: Heavy Rain, Temperature: 18°C",
        "saigon": "Condition: Sunny, Temperature: 35°C",
        "hcm": "Condition: Sunny, Temperature: 35°C",
        "danang": "Condition: Cloudy, Temperature: 25°C"
    }
    
    for key, val in weather_db.items():
        if key in loc_lower:
            return f"Weather in {location.strip()}: {val}."
    return f"Location '{location}' not found in weather service. Defaulting to: Condition: Fair, Temperature: 22°C."


def recommend_outfit(temperature: float, condition: str) -> str:
    """
    Recommends an outfit based on temperature (in Celsius) and weather condition.
    Argument format: recommend_outfit(temperature: float, condition: str)
    """
    temp = float(temperature)
    cond_lower = condition.strip().lower()
    
    if temp < 20:
        outfit = "Wear a warm coat, scarf, and long pants."
        if "rain" in cond_lower:
            outfit += " Don't forget an umbrella or rain jacket!"
    elif 20 <= temp < 30:
        outfit = "Wear a comfortable T-shirt and light trousers."
        if "rain" in cond_lower:
            outfit += " Bring an umbrella just in case."
    else:
        outfit = "Wear light, breathable clothes, shorts, and sunglasses."
        
    return f"Outfit Recommendation for {temp}°C and {condition}: {outfit}"

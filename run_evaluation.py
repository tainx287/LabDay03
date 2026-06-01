import os
import sys
import json
import time
from dotenv import load_dotenv

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Add src to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.core.gemini_provider import GeminiProvider
from src.core.openai_provider import OpenAIProvider
from src.agent.agent import ReActAgent
from src.tools import tools_list
from src.telemetry.logger import logger
from src.telemetry.metrics import tracker

# Define test cases
test_cases = [
    {
        "id": "TC_01",
        "name": "Simple Q&A",
        "query": "What is the capital of Vietnam?",
        "expected_hint": "Hanoi"
    },
    {
        "id": "TC_02",
        "name": "Stock Inquiry",
        "query": "How many iPhones do we have in stock and what is the unit price?",
        "expected_hint": "10 units available. Price per unit: $999.00"
    },
    {
        "id": "TC_03",
        "name": "Discount Application",
        "query": "Is code 'WINNER' a valid discount coupon and how much off does it give?",
        "expected_hint": "10% off"
    },
    {
        "id": "TC_04",
        "name": "Shipping Cost",
        "query": "How much does it cost to ship a 2.5kg package to Hanoi?",
        "expected_hint": "Shipping cost to Hanoi for 2.5kg is $10.00"
    },
    {
        "id": "TC_05",
        "name": "Multi-Step Shopping Calculation",
        "query": "I want to buy 2 iPhones using discount coupon code 'WINNER' and ship them to Hanoi. The package weight is 2.5kg. What is the total cost including tax in Vietnam (VN)?",
        "expected_hint": "Calculation steps: 2 iPhones * 999 = 1998. Apply 10% discount = 1798.2. Add shipping of 10.0 = 1808.2. Add 10% tax in VN on 1808.2 = 180.82. Total = 1989.02"
    }
]

def load_provider():
    load_dotenv(override=True)
    provider_name = os.getenv("DEFAULT_PROVIDER", "google").lower()
    model_name = os.getenv("DEFAULT_MODEL", "gemini-1.5-flash")
    
    if provider_name == "google":
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment or .env file.")
        print(f"Initializing Gemini Provider with model: {model_name}...")
        return GeminiProvider(model_name=model_name, api_key=api_key)
    elif provider_name == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment or .env file.")
        print(f"Initializing OpenAI Provider with model: {model_name}...")
        return OpenAIProvider(model_name=model_name, api_key=api_key)
    else:
        raise ValueError(f"Provider {provider_name} not supported or set up for this evaluation.")

def run_chatbot_baseline(provider, query: str) -> dict:
    print(f"Running Baseline Chatbot on: '{query}'")
    start_time = time.time()
    
    system_prompt = "You are a helpful assistant. You do NOT have access to real-time tools, so answer to the best of your knowledge."
    response = provider.generate(query, system_prompt=system_prompt)
    
    end_time = time.time()
    duration_ms = int((end_time - start_time) * 1000)
    
    # Track metrics
    tracker.track_request(
        provider=response.get("provider", "unknown"),
        model=provider.model_name,
        usage=response.get("usage", {}),
        latency_ms=response.get("latency_ms", duration_ms)
    )
    
    return {
        "content": response.get("content", ""),
        "latency_ms": duration_ms,
        "tokens": response.get("usage", {}).get("total_tokens", 0)
    }

def run_react_agent(agent, query: str) -> dict:
    print(f"Running ReAct Agent on: '{query}'")
    start_time = time.time()
    
    tracker_initial_len = len(tracker.session_metrics)
    
    response_content = agent.run(query)
    
    end_time = time.time()
    duration_ms = int((end_time - start_time) * 1000)
    
    # Calculate sum of tokens and steps from new session metrics
    new_metrics = tracker.session_metrics[tracker_initial_len:]
    total_tokens = sum(m.get("total_tokens", 0) for m in new_metrics)
    steps = len(new_metrics)
    
    return {
        "content": response_content,
        "latency_ms": duration_ms,
        "tokens": total_tokens,
        "steps": steps
    }

def main():
    try:
        provider = load_provider()
    except Exception as e:
        print(f"❌ Initialization Error: {e}")
        return
        
    agent = ReActAgent(llm=provider, tools=tools_list, max_steps=6)
    
    results = []
    
    print("\n" + "="*50)
    print("STARTING EVALUATION (Chatbot vs ReAct Agent)")
    print("="*50 + "\n")
    
    for case in test_cases:
        print(f"\n--- Case {case['id']}: {case['name']} ---")
        print(f"Query: {case['query']}")
        
        # Run Baseline
        cb_res = run_chatbot_baseline(provider, case['query'])
        print(f"Baseline Chatbot finished in {cb_res['latency_ms']}ms using {cb_res['tokens']} tokens.")
        
        # Run ReAct
        agent_res = run_react_agent(agent, case['query'])
        print(f"ReAct Agent finished in {agent_res['latency_ms']}ms using {agent_res['tokens']} tokens in {agent_res['steps']} steps.")
        
        results.append({
            "id": case["id"],
            "name": case["name"],
            "query": case["query"],
            "expected_hint": case["expected_hint"],
            "chatbot": {
                "answer": cb_res["content"],
                "latency_ms": cb_res["latency_ms"],
                "tokens": cb_res["tokens"]
            },
            "agent": {
                "answer": agent_res["content"],
                "latency_ms": agent_res["latency_ms"],
                "tokens": agent_res["tokens"],
                "steps": agent_res["steps"]
            }
        })
        
    # Generate Evaluation Report markdown
    report_md = "# Evaluation Report: Chatbot vs ReAct Agent\n\n"
    report_md += f"**Evaluation Model**: `{provider.model_name}`\n"
    report_md += f"**Date/Time**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    report_md += "## Detailed Test Cases Comparison\n\n"
    
    for r in results:
        report_md += f"### {r['id']}: {r['name']}\n"
        report_md += f"**Prompt**: *\"{r['query']}\"*\n\n"
        report_md += f"**Expected outcome hint**: `{r['expected_hint']}`\n\n"
        
        report_md += "#### 🤖 Baseline Chatbot Response\n"
        report_md += f"```text\n{r['chatbot']['answer']}\n```\n"
        report_md += f"- **Latency**: {r['chatbot']['latency_ms']}ms\n"
        report_md += f"- **Tokens**: {r['chatbot']['tokens']}\n\n"
        
        report_md += "#### 🧠 ReAct Agent Response\n"
        report_md += f"```text\n{r['agent']['answer']}\n```\n"
        report_md += f"- **Latency**: {r['agent']['latency_ms']}ms\n"
        report_md += f"- **Tokens**: {r['agent']['tokens']}\n"
        report_md += f"- **Steps**: {r['agent']['steps']}\n\n"
        report_md += "---\n\n"
        
    # Summary Table
    report_md += "## Summary Metrics Comparison\n\n"
    report_md += "| Case ID | Name | Chatbot Latency | Chatbot Tokens | Agent Latency | Agent Tokens | Agent Steps | Winner |\n"
    report_md += "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
    
    for r in results:
        # Simple heuristic to check winner
        # If Case 1 (General Q&A), Chatbot wins due to latency/tokens.
        # If Case 2-5 (needs tools), Agent wins because Chatbot doesn't have tools.
        winner = "Agent"
        if r["id"] == "TC_01":
            winner = "Chatbot (Efficiency)"
        elif "Invalid" in r["agent"]["answer"] or "Error" in r["agent"]["answer"]:
            winner = "Chatbot (Failure)"
            
        report_md += f"| {r['id']} | {r['name']} | {r['chatbot']['latency_ms']}ms | {r['chatbot']['tokens']} | {r['agent']['latency_ms']}ms | {r['agent']['tokens']} | {r['agent']['steps']} | **{winner}** |\n"
        
    # Save report
    os.makedirs("report/group_report", exist_ok=True)
    report_file_path = "report/group_report/EVALUATION_SUMMARY.md"
    with open(report_file_path, "w", encoding="utf-8") as f:
        f.write(report_md)
        
    print("\n" + "="*50)
    print(f"EVALUATION COMPLETE! Report saved to {report_file_path}")
    print("="*50 + "\n")
    
    # Print the markdown table in terminal
    print(report_md)

if __name__ == "__main__":
    main()
